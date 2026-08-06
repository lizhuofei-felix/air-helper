from __future__ import annotations

from src.domain.advisory import StationContext
from src.domain.air_quality import AirQualitySnapshot
from src.domain.weather import WeatherSnapshot


def test_health_route(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_dashboard_route_renders_fixture_context(client):
    response = client.get("/dashboard")
    assert response.status_code == 200
    assert "Station Dashboard" in response.text
    assert "Central/Western" in response.text
    assert "Live data fallback active" in response.text
    # Banner should surface the fixture timestamp so users don't confuse stale data with live.
    assert "Fixture snapshot as of" in response.text


def test_recommendation_routes_render(client):
    page = client.get("/recommendation?station=Causeway%20Bay&profile=respiratory_patient")
    api = client.get("/api/recommendation?station=Causeway%20Bay&profile=respiratory_patient")

    assert page.status_code == 200
    assert "Reduce prolonged outdoor activity" in page.text
    assert "Live data fallback active" in page.text
    assert api.status_code == 200
    assert api.json()["risk_level"] == "High"
    assert api.json()["data_source"] in {"live", "fixture"}
    assert "fetch_failures" in api.json()


def test_recommendation_unknown_station_returns_404(client):
    response = client.get("/api/recommendation?station=Atlantis&profile=elderly")
    assert response.status_code == 404
    assert "Unknown station" in response.json()["detail"]


def test_recommendation_unknown_profile_returns_422(client):
    # Literal-typed query param → FastAPI returns 422 with a validation error.
    response = client.get("/api/recommendation?station=Central/Western&profile=../../etc/passwd")
    assert response.status_code == 422


def test_dashboard_route_renders_live_repository_context(client):
    from src.app.dependencies import get_repository
    from src.app.main import app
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

    app.dependency_overrides[get_repository] = lambda: FakeRepository()
    try:
        response = client.get("/dashboard")
    finally:
        app.dependency_overrides.pop(get_repository, None)

    assert response.status_code == 200
    assert "Live Station" in response.text
    assert "Live data fallback active" not in response.text
