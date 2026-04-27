from __future__ import annotations

from pydantic import BaseModel

from src.domain.air_quality import AirQualitySnapshot
from src.domain.weather import WeatherSnapshot


class StationContext(BaseModel):
    station_name: str
    air_quality: AirQualitySnapshot
    weather: WeatherSnapshot
