from __future__ import annotations

from src.domain.weather import WeatherSnapshot


def normalize_weather(
    station_name: str,
    rainfall_mm: float | None,
    temperature_c: float | None,
    humidity_pct: float | None,
    wind_speed_kmh: float | None,
    wind_direction: str | None = None,
    gust_kmh: float | None = None,
    timestamp: str | None = None,
) -> WeatherSnapshot:
    return WeatherSnapshot(
        station_name=station_name,
        rainfall_mm=rainfall_mm,
        temperature_c=temperature_c,
        humidity_pct=humidity_pct,
        wind_speed_kmh=wind_speed_kmh,
        wind_direction=wind_direction,
        gust_kmh=gust_kmh,
        source_timestamp=timestamp,
    )
