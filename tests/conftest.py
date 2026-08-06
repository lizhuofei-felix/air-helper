"""Pytest fixtures shared by all tests.

Two problems the earlier tests had that this fixes:

1. Live-data tests assumed the network was unreachable so refresh_all_sources
   raised, producing the fixture fallback banner. On a machine that CAN reach
   the HK feeds, those tests silently fail. We now stub refresh_all_sources
   by default so every test starts with "all live feeds failed" — deterministic
   fallback path. Individual tests can override the stub.

2. Several module-level caches (build_default_repository lru_cache,
   ProfileLoader cache, model_status cached probe) leaked state between tests.
   An autouse fixture clears them before AND after each test.
"""
from __future__ import annotations

from typing import Iterator

import pytest
from fastapi.testclient import TestClient

from src.app.main import app
from src.profiles.schema import _load_profile_cached
from src.recommendation import model_status
from src.storage.repository import build_default_repository
from tests._bundles import all_failed_bundle


@pytest.fixture(autouse=True)
def _reset_module_caches() -> Iterator[None]:
    _clear_all()
    yield
    _clear_all()


def _clear_all() -> None:
    build_default_repository.cache_clear()
    _load_profile_cached.cache_clear()
    model_status._cached_status = None
    model_status._cached_at_monotonic = None


@pytest.fixture(autouse=True)
def _stub_live_refresh(monkeypatch: pytest.MonkeyPatch) -> None:
    """Default: no network. Override per-test by re-patching either symbol."""
    monkeypatch.setattr(
        "src.storage.repository.refresh_all_sources",
        all_failed_bundle,
    )
    monkeypatch.setattr(
        "src.data_pipeline.services.refresh_data.refresh_all_sources",
        all_failed_bundle,
    )


@pytest.fixture(autouse=True)
def _stub_model_status(monkeypatch: pytest.MonkeyPatch) -> None:
    """Prevent tests from probing OpenRouter over the real network."""
    def _stub(force_refresh: bool = False) -> model_status.ModelHealthStatus:
        return model_status.ModelHealthStatus(
            api_key_loaded=False,
            model="openai/gpt-4.1-mini",
            base_url="https://openrouter.ai/api/v1",
            app_name="HK Environmental Health Assistant",
            state="missing_key",
            summary="Key missing",
            detail="Stubbed by test conftest.",
            checked_at=None,
        )

    # Patch every import site so route handlers pick up the stub regardless of
    # which name they bound to at import time.
    monkeypatch.setattr("src.recommendation.model_status.get_model_health_status", _stub)
    monkeypatch.setattr("src.app.routes.agent.get_model_health_status", _stub)


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)
