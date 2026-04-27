from __future__ import annotations

from fastapi.testclient import TestClient

from src.app.main import app
from src.domain.advisory import StationContext
from src.domain.air_quality import AirQualitySnapshot
from src.domain.weather import WeatherSnapshot


client = TestClient(app)


def test_health_route():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_dashboard_route_renders_fixture_context():
    response = client.get("/dashboard")
    assert response.status_code == 200
    assert "Station Dashboard" in response.text
    assert "Central/Western" in response.text
    assert "Live data fallback active" in response.text


def test_recommendation_routes_render():
    page = client.get("/recommendation?station=Causeway%20Bay&profile=respiratory_patient")
    api = client.get("/api/recommendation?station=Causeway%20Bay&profile=respiratory_patient")

    assert page.status_code == 200
    assert "Reduce prolonged outdoor activity" in page.text
    assert "Live data fallback active" in page.text
    assert api.status_code == 200
    assert api.json()["risk_level"] == "High"
    assert api.json()["data_source"] in {"live", "fixture"}
    assert "fetch_failures" in api.json()


def test_dashboard_route_renders_live_repository_context(monkeypatch):
    from src.storage.repository import RepositoryLoadStatus, RepositorySnapshot

    class FakeRepository:
        def get_snapshot(self):
            return RepositorySnapshot(
                contexts=[
                    StationContext(
                        station_name="Live Station",
                        air_quality=AirQualitySnapshot(
                            station_name="Live Station",
                            current_aqhi=4,
                            risk_level="Moderate",
                            aqhi_trend="improving",
                        ),
                        weather=WeatherSnapshot(
                            station_name="Live Station",
                            temperature_c=23.5,
                            humidity_pct=68.0,
                            rainfall_mm=0.0,
                            wind_speed_kmh=12.0,
                        ),
                    )
                ],
                status=RepositoryLoadStatus(
                    source="live",
                    failures=[],
                    message="Live official feeds loaded successfully.",
                ),
            )

    monkeypatch.setattr("src.app.routes.dashboard.build_default_repository", lambda: FakeRepository())

    response = client.get("/dashboard")

    assert response.status_code == 200
    assert "Live Station" in response.text
    assert "Live data fallback active" not in response.text
