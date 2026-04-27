from __future__ import annotations

from src.domain.advisory import StationContext
from src.domain.air_quality import AirQualitySnapshot
from src.domain.weather import WeatherSnapshot


def merge_station_context(
    station_name: str,
    air_quality: AirQualitySnapshot,
    weather: WeatherSnapshot,
) -> StationContext:
    return StationContext(
        station_name=station_name,
        air_quality=air_quality,
        weather=weather,
    )
