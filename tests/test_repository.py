from __future__ import annotations

from pathlib import Path

from src.storage.repository import StationRepository
from tests._bundles import FIXTURE_BUNDLE, all_failed_bundle


def test_repository_uses_live_data_when_available(monkeypatch):
    monkeypatch.setattr(
        "src.storage.repository.refresh_all_sources", lambda: FIXTURE_BUNDLE
    )
    fixture_path = Path("data/fixtures/station_contexts.json")
    repository = StationRepository(fixture_path=fixture_path, use_live_data=True)

    contexts = repository.list_station_contexts()

    assert contexts[0].station_name == "Central/Western"
    assert contexts[0].air_quality.current_aqhi == 5


def test_repository_falls_back_to_fixture_when_live_load_fails(monkeypatch):
    monkeypatch.setattr("src.storage.repository.refresh_all_sources", all_failed_bundle)
    fixture_path = Path("data/fixtures/station_contexts.json")
    repository = StationRepository(fixture_path=fixture_path, use_live_data=True)

    snapshot = repository.get_snapshot()

    assert len(snapshot.contexts) >= 1
    assert snapshot.contexts[0].station_name == "Central/Western"
    assert snapshot.status.source == "fixture"
    assert "current AQHI" in snapshot.status.failures
    assert "past-hour rainfall" in snapshot.status.failures
    # Banner should show the fixture snapshot's timestamp so users see the staleness.
    assert snapshot.status.source_timestamp is not None


def test_fixture_repository_contains_full_dashboard_station_set():
    fixture_path = Path("data/fixtures/station_contexts.json")
    repository = StationRepository(fixture_path=fixture_path, use_live_data=False)

    contexts = repository.list_station_contexts()

    assert len(contexts) >= 16
    assert "Mong Kok" in {context.station_name for context in contexts}


def test_repository_snapshot_is_cached_between_calls(monkeypatch):
    calls = {"count": 0}

    def fake_refresh():
        calls["count"] += 1
        return FIXTURE_BUNDLE

    monkeypatch.setattr("src.storage.repository.refresh_all_sources", fake_refresh)
    fixture_path = Path("data/fixtures/station_contexts.json")
    repository = StationRepository(fixture_path=fixture_path, use_live_data=True)

    first = repository.get_snapshot()
    second = repository.get_snapshot()

    assert first.contexts[0].station_name == "Central/Western"
    assert second.contexts[0].station_name == "Central/Western"
    assert calls["count"] == 1


def test_repository_single_flight_under_concurrent_misses(monkeypatch):
    """Two concurrent get_snapshot() calls on a cold cache trigger only one refresh."""
    import threading
    import time

    call_count = {"n": 0}

    def slow_refresh():
        call_count["n"] += 1
        time.sleep(0.1)
        return FIXTURE_BUNDLE

    monkeypatch.setattr("src.storage.repository.refresh_all_sources", slow_refresh)
    fixture_path = Path("data/fixtures/station_contexts.json")
    repository = StationRepository(fixture_path=fixture_path, use_live_data=True)

    results = []
    threads = [
        threading.Thread(target=lambda: results.append(repository.get_snapshot()))
        for _ in range(5)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(results) == 5
    assert call_count["n"] == 1
