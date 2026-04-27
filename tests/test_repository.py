from __future__ import annotations

from pathlib import Path

from src.data_pipeline.services.refresh_data import RefreshBundle
from src.storage.repository import StationRepository


def test_repository_uses_live_data_when_available(monkeypatch):
    def fake_build_live_station_contexts():
        bundle = RefreshBundle(
            current_aqhi="""
            <rss><channel>
              <item><title>Central/Western</title><aqhi>5</aqhi><health_risk>Moderate</health_risk></item>
            </channel></rss>
            """,
            aqhi_history="""
            <aqhi_history>
              <record><station>Central/Western</station><aqhi>3</aqhi></record>
              <record><station>Central/Western</station><aqhi>5</aqhi></record>
            </aqhi_history>
            """,
            pollutants_history="""
            <pollutants>
              <record><station>Central/Western</station><pm25>18.2</pm25><no2>44.0</no2></record>
            </pollutants>
            """,
            current_weather='{"updateTime":"2026-04-01T10:00:00+08:00","temperature":{"data":[{"place":"Hong Kong Observatory","value":24.8}]},"humidity":{"data":[{"place":"Hong Kong Observatory","value":71}]}}',
            rainfall='{"hourlyRainfall":{"data":[{"place":"Central & Western District","max":0.0}]}}',
            temperature="Automatic Weather Station,Air Temperature(degree Celsius)\nHong Kong Observatory,24.8\n",
            humidity="Automatic Weather Station,Relative Humidity(percent)\nHong Kong Observatory,71\n",
            wind="Automatic Weather Station,10-Minute Mean Wind Direction,10-Minute Mean Speed(km/hour),10-Minute Maximum Gust(km/hour)\nHong Kong Observatory,E,13.4,21\n",
        )
        from src.data_pipeline.services.live_contexts import build_live_station_contexts

        return build_live_station_contexts(bundle)

    monkeypatch.setattr(
        "src.storage.repository.build_live_station_contexts",
        fake_build_live_station_contexts,
    )
    fixture_path = Path("data/fixtures/station_contexts.json")
    repository = StationRepository(fixture_path=fixture_path, use_live_data=True)

    contexts = repository.list_station_contexts()

    assert contexts[0].station_name == "Central/Western"
    assert contexts[0].air_quality.current_aqhi == 5


def test_repository_falls_back_to_fixture_when_live_load_fails(monkeypatch):
    monkeypatch.setattr(
        "src.storage.repository.build_live_station_contexts",
        lambda: (_ for _ in ()).throw(RuntimeError("boom")),
    )
    fixture_path = Path("data/fixtures/station_contexts.json")
    repository = StationRepository(fixture_path=fixture_path, use_live_data=True)

    snapshot = repository.get_snapshot()

    assert len(snapshot.contexts) >= 1
    assert snapshot.contexts[0].station_name == "Central/Western"
    assert snapshot.status.source == "fixture"
    assert "current AQHI" in snapshot.status.failures


def test_fixture_repository_contains_full_dashboard_station_set():
    fixture_path = Path("data/fixtures/station_contexts.json")
    repository = StationRepository(fixture_path=fixture_path, use_live_data=False)

    contexts = repository.list_station_contexts()

    assert len(contexts) >= 16
    assert "Mong Kok" in {context.station_name for context in contexts}


def test_repository_snapshot_is_cached_between_calls(monkeypatch):
    calls = {"count": 0}

    def fake_build_live_station_contexts():
        calls["count"] += 1
        bundle = RefreshBundle(
            current_aqhi="""
            <rss><channel>
              <item><title>Central/Western</title><aqhi>5</aqhi><health_risk>Moderate</health_risk></item>
            </channel></rss>
            """,
            aqhi_history="""
            <aqhi_history>
              <record><station>Central/Western</station><aqhi>3</aqhi></record>
              <record><station>Central/Western</station><aqhi>5</aqhi></record>
            </aqhi_history>
            """,
            pollutants_history="""
            <pollutants>
              <record><station>Central/Western</station><pm25>18.2</pm25><no2>44.0</no2></record>
            </pollutants>
            """,
            current_weather='{"updateTime":"2026-04-01T10:00:00+08:00","temperature":{"data":[{"place":"Hong Kong Observatory","value":24.8}]},"humidity":{"data":[{"place":"Hong Kong Observatory","value":71}]}}',
            rainfall='{"hourlyRainfall":{"data":[{"place":"Central & Western District","max":0.0}]}}',
            temperature="Automatic Weather Station,Air Temperature(degree Celsius)\nHong Kong Observatory,24.8\n",
            humidity="Automatic Weather Station,Relative Humidity(percent)\nHong Kong Observatory,71\n",
            wind="Automatic Weather Station,10-Minute Mean Wind Direction,10-Minute Mean Speed(km/hour),10-Minute Maximum Gust(km/hour)\nHong Kong Observatory,E,13.4,21\n",
        )
        from src.data_pipeline.services.live_contexts import build_live_station_contexts

        return build_live_station_contexts(bundle)

    monkeypatch.setattr(
        "src.storage.repository.build_live_station_contexts",
        fake_build_live_station_contexts,
    )
    fixture_path = Path("data/fixtures/station_contexts.json")
    repository = StationRepository(fixture_path=fixture_path, use_live_data=True)

    first = repository.get_snapshot()
    second = repository.get_snapshot()

    assert first.contexts[0].station_name == "Central/Western"
    assert second.contexts[0].station_name == "Central/Western"
    assert calls["count"] == 1
