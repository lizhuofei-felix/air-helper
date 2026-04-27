from __future__ import annotations

from pydantic import BaseModel


class WeatherSnapshot(BaseModel):
    station_name: str
    rainfall_mm: float | None = None
    temperature_c: float | None = None
    humidity_pct: float | None = None
    wind_speed_kmh: float | None = None
    wind_direction: str | None = None
    gust_kmh: float | None = None
    source_timestamp: str | None = None
