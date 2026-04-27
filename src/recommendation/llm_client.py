from __future__ import annotations

from src.domain.advisory import StationContext
from src.profiles.schema import UserProfile
from src.recommendation.schemas import RecommendationOutput


def generate_advisory(context: StationContext, profile: UserProfile) -> RecommendationOutput:
    aqhi = context.air_quality.current_aqhi or 0
    risk_level = context.air_quality.risk_level or "unknown"

    if aqhi >= 7:
        headline = "Reduce prolonged outdoor activity"
        summary = (
            f"The AQHI at {context.station_name} is elevated for sensitive groups. "
            "Outdoor exertion should be reduced and symptoms should be monitored."
        )
        recommended = [
            "Prefer indoor activity with good ventilation.",
            "Keep quick-relief medication available if prescribed.",
            "Check the dashboard again before extended outdoor trips.",
        ]
        avoidance = [
            "Avoid roadside exercise during peak traffic hours.",
            "Avoid prolonged strenuous activity outdoors.",
        ]
    elif aqhi >= 4:
        headline = "Plan activities with caution"
        summary = (
            f"Air quality at {context.station_name} is moderate. "
            "Sensitive users can go out, but should watch symptoms and reduce exertion if needed."
        )
        recommended = [
            "Choose lower-intensity outdoor activity.",
            "Schedule breaks and watch for breathing discomfort.",
            "Use the evidence card to compare weather and pollution context.",
        ]
        avoidance = [
            "Avoid extended heavy exercise near busy roads.",
        ]
    else:
        headline = "Conditions are relatively favorable"
        summary = (
            f"Current air quality at {context.station_name} is relatively favorable. "
            "Normal activity is acceptable for most users, while sensitive groups should still self-monitor."
        )
        recommended = [
            "Proceed with planned activity while monitoring symptoms.",
            "Stay hydrated and review changes if the trend worsens later.",
        ]
        avoidance = [
            "Do not ignore sudden respiratory discomfort.",
        ]

    evidence = [
        f"AQHI: {context.air_quality.current_aqhi or 'N/A'} ({risk_level})",
        f"Trend: {context.air_quality.aqhi_trend or 'stable'}",
        f"Temperature: {context.weather.temperature_c or 'N/A'} C",
        f"Humidity: {context.weather.humidity_pct or 'N/A'}%",
        f"Rainfall: {context.weather.rainfall_mm or 'N/A'} mm",
    ]

    if profile.roadside_exposure:
        recommended.append("Prefer routes away from heavy roadside traffic when possible.")

    rationale = (
        "The advice combines current AQHI risk, recent direction of change, "
        "weather conditions, and the user profile's vulnerability factors."
    )

    return RecommendationOutput(
        headline=headline,
        risk_level=risk_level,
        summary=summary,
        recommended_actions=recommended,
        avoidance_actions=avoidance,
        rationale=rationale,
        evidence_points=evidence,
        language=profile.language,
    )
