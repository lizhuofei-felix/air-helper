from __future__ import annotations

from src.domain.advisory import StationContext
from src.domain.air_quality import AirQualitySnapshot
from src.domain.weather import WeatherSnapshot
from src.profiles.schema import ProfileLoader
from src.recommendation.formatter import build_recommendation
from src.storage.repository import build_default_repository


def test_profile_loader_reads_markdown_defaults():
    profile = ProfileLoader().load("elderly")
    assert profile.name == "Elderly Resident"
    assert profile.station == "Central/Western"
    assert profile.language == "en"


def test_recommendation_matches_output_contract():
    repository = build_default_repository()
    profile = ProfileLoader().load("respiratory_patient")
    advisory = build_recommendation(
        repository.get_station_context("Causeway Bay"),
        profile,
    )

    assert advisory.headline
    assert advisory.risk_level == "High"
    assert advisory.summary
    assert advisory.recommended_actions
    assert advisory.avoidance_actions
    assert advisory.rationale
    assert advisory.evidence_points
    assert advisory.language == "en"


def test_recommendation_degrades_gracefully_with_partial_data():
    profile = ProfileLoader().load("elderly")
    context = StationContext(
        station_name="Fallback Station",
        air_quality=AirQualitySnapshot(
            station_name="Fallback Station",
            current_aqhi=None,
            risk_level=None,
            aqhi_trend=None,
        ),
        weather=WeatherSnapshot(
            station_name="Fallback Station",
            rainfall_mm=None,
            temperature_c=None,
            humidity_pct=None,
            wind_speed_kmh=None,
        ),
    )

    advisory = build_recommendation(context, profile)

    assert advisory.headline
    assert advisory.summary
    assert advisory.evidence_points
