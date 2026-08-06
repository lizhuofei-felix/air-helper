from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

from src.app.config import get_settings
from src.data_pipeline.services.live_contexts import build_live_station_contexts
from src.domain.advisory import StationContext


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RepositoryLoadStatus:
    source: str
    failures: list[str] = field(default_factory=list)
    message: str | None = None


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

    def _load_fixture_contexts(self) -> list[StationContext]:
        payload = json.loads(self.fixture_path.read_text(encoding="utf-8"))
        return [StationContext.model_validate(item) for item in payload["stations"]]

    def _build_snapshot(self) -> RepositorySnapshot:
        if self.use_live_data:
            try:
                contexts = build_live_station_contexts()
                if contexts:
                    logger.info("Loaded station contexts from live feeds")
                    return RepositorySnapshot(
                        contexts=contexts,
                        status=RepositoryLoadStatus(
                            source="live",
                            failures=[],
                            message="Live official feeds loaded successfully.",
                        ),
                    )
                logger.warning("Live feed load returned no contexts; falling back to fixture data")
                return RepositorySnapshot(
                    contexts=self._load_fixture_contexts(),
                    status=RepositoryLoadStatus(
                        source="fixture",
                        failures=["all live station contexts"],
                        message="Live feeds returned no usable station contexts. Fixture data is being shown.",
                    ),
                )
            except Exception as exc:
                logger.warning("Live feed load failed; falling back to fixture data: %s", exc)
                return RepositorySnapshot(
                    contexts=self._load_fixture_contexts(),
                    status=RepositoryLoadStatus(
                        source="fixture",
                        failures=_infer_failures_from_exception(exc),
                        message="Some live feeds failed to load. Fixture data is being shown for stability.",
                    ),
                )
        return RepositorySnapshot(
            contexts=self._load_fixture_contexts(),
            status=RepositoryLoadStatus(
                source="fixture",
                failures=[],
                message="Fixture data mode is active.",
            ),
        )

    def get_snapshot(self) -> RepositorySnapshot:
        if self._cached_snapshot is not None and self._cached_at is not None:
            ttl = timedelta(seconds=get_settings().repository_cache_ttl_seconds)
            if datetime.now(timezone.utc) - self._cached_at < ttl:
                return self._cached_snapshot

        snapshot = self._build_snapshot()
        self._cached_snapshot = snapshot
        self._cached_at = datetime.now(timezone.utc)
        return snapshot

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


def _infer_failures_from_exception(exc: Exception) -> list[str]:
    message = str(exc).lower()
    inferred: list[str] = []

    if "aqhi" in message:
        inferred.extend(
            [
                "current AQHI",
                "24-hour AQHI history",
                "24-hour pollutant concentrations",
            ]
        )
    if "weather" in message:
        inferred.append("current weather report")
    if "rain" in message:
        inferred.append("past-hour rainfall")
    if "humidity" in message:
        inferred.append("regional humidity")
    if "temperature" in message:
        inferred.append("regional temperature")
    if "wind" in message:
        inferred.append("regional wind")

    if inferred:
        return list(dict.fromkeys(inferred))

    return [
        "current AQHI",
        "24-hour AQHI history",
        "24-hour pollutant concentrations",
        "current weather report",
        "past-hour rainfall",
        "regional temperature",
        "regional humidity",
        "regional wind",
    ]
