from __future__ import annotations

import json
import logging
import threading
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

from src.app.config import get_settings
from src.data_pipeline.services.live_contexts import build_live_station_contexts
from src.data_pipeline.services.refresh_data import (
    SOURCE_LABELS,
    RefreshBundle,
    refresh_all_sources,
)
from src.domain.advisory import StationContext


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RepositoryLoadStatus:
    source: str
    failures: list[str] = field(default_factory=list)
    message: str | None = None
    source_timestamp: str | None = None


@dataclass(frozen=True)
class RepositorySnapshot:
    contexts: list[StationContext]
    status: RepositoryLoadStatus


class StationRepository:
    def __init__(self, fixture_path: Path, use_live_data: bool = True) -> None:
        self.fixture_path = fixture_path
        self.use_live_data = use_live_data
        self._cached_snapshot: RepositorySnapshot | None = None
        self._cached_at: datetime | None = None
        self._refresh_lock = threading.Lock()

    def _load_fixture_contexts(self) -> list[StationContext]:
        payload = json.loads(self.fixture_path.read_text(encoding="utf-8"))
        return [StationContext.model_validate(item) for item in payload["stations"]]

    def _build_snapshot(self) -> RepositorySnapshot:
        if not self.use_live_data:
            fixture_contexts = self._load_fixture_contexts()
            return RepositorySnapshot(
                contexts=fixture_contexts,
                status=RepositoryLoadStatus(
                    source="fixture",
                    failures=[],
                    message="Fixture data mode is active.",
                    source_timestamp=_first_timestamp(fixture_contexts),
                ),
            )

        bundle, contexts, parse_error = self._try_live_load()
        has_usable_data = any(
            context.air_quality.current_aqhi is not None for context in contexts
        )

        if has_usable_data:
            if bundle.failures:
                # Live data usable but some feeds missing — surface them so the
                # UI can warn about partial coverage while still showing live values.
                return RepositorySnapshot(
                    contexts=contexts,
                    status=RepositoryLoadStatus(
                        source="live",
                        failures=bundle.failure_labels,
                        message=(
                            "Live feeds loaded with partial coverage. "
                            "Some sources are missing — see failed items."
                        ),
                    ),
                )
            logger.info("Loaded station contexts from live feeds")
            return RepositorySnapshot(
                contexts=contexts,
                status=RepositoryLoadStatus(
                    source="live",
                    failures=[],
                    message="Live official feeds loaded successfully.",
                ),
            )

        failure_labels = bundle.failure_labels or list(SOURCE_LABELS.values())
        if parse_error is not None:
            logger.warning(
                "Live feed load produced no contexts (parse error: %s); "
                "falling back to fixture",
                parse_error,
            )
            fallback_message = (
                "Live feeds could not be parsed. Fixture data is being shown for stability."
            )
        else:
            logger.warning("Live feed load returned no contexts; falling back to fixture")
            fallback_message = (
                "Some live feeds failed to load. Fixture data is being shown for stability."
            )
        fixture_contexts = self._load_fixture_contexts()
        return RepositorySnapshot(
            contexts=fixture_contexts,
            status=RepositoryLoadStatus(
                source="fixture",
                failures=failure_labels,
                message=fallback_message,
                source_timestamp=_first_timestamp(fixture_contexts),
            ),
        )

    def _try_live_load(self) -> tuple[RefreshBundle, list[StationContext], Exception | None]:
        bundle = refresh_all_sources()
        try:
            contexts = build_live_station_contexts(bundle)
            return bundle, contexts, None
        except Exception as exc:  # noqa: BLE001 — parse failure is recoverable via fixture
            return bundle, [], exc

    def get_snapshot(self) -> RepositorySnapshot:
        cached = self._read_cached()
        if cached is not None:
            return cached

        # Single-flight refresh: serialize concurrent misses so we only run the
        # 8-source refresh once per TTL, not once per waiting request.
        with self._refresh_lock:
            cached = self._read_cached()
            if cached is not None:
                return cached

            snapshot = self._build_snapshot()
            self._cached_snapshot = snapshot
            self._cached_at = datetime.now(timezone.utc)
            return snapshot

    def _read_cached(self) -> RepositorySnapshot | None:
        if self._cached_snapshot is None or self._cached_at is None:
            return None
        ttl = timedelta(seconds=get_settings().repository_cache_ttl_seconds)
        if datetime.now(timezone.utc) - self._cached_at >= ttl:
            return None
        return self._cached_snapshot

    def list_station_contexts(self) -> list[StationContext]:
        return self.get_snapshot().contexts

    def get_station_context(self, station_name: str) -> StationContext:
        for context in self.get_snapshot().contexts:
            if context.station_name == station_name:
                return context
        raise KeyError(f"Unknown station: {station_name}")


@lru_cache(maxsize=1)
def build_default_repository() -> StationRepository:
    settings = get_settings()
    fixture_path = settings.data_dir / "fixtures" / "station_contexts.json"
    return StationRepository(fixture_path=fixture_path, use_live_data=True)


def _first_timestamp(contexts: list[StationContext]) -> str | None:
    for context in contexts:
        ts = context.air_quality.source_timestamp or context.weather.source_timestamp
        if ts:
            return ts
    return None
