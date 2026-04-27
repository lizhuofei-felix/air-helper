from __future__ import annotations

from src.domain.advisory import StationContext
from src.profiles.schema import UserProfile


def build_prompt(context: StationContext, profile: UserProfile) -> str:
    return (
        "You are a Hong Kong environmental health assistant. "
        f"Station: {context.station_name}. "
        f"Current AQHI: {context.air_quality.current_aqhi}. "
        f"Risk level: {context.air_quality.risk_level}. "
        f"Trend: {context.air_quality.aqhi_trend}. "
        f"Temperature: {context.weather.temperature_c} C. "
        f"Humidity: {context.weather.humidity_pct}%. "
        f"Rainfall: {context.weather.rainfall_mm} mm. "
        f"Wind speed: {context.weather.wind_speed_kmh} km/h. "
        f"User profile: {profile.name}; activity level {profile.activity_level}; "
        f"health conditions {', '.join(profile.health_conditions) or 'none'}; "
        f"roadside exposure {profile.roadside_exposure}. "
        "Return a cautious health summary with practical actions and rationale."
    )
