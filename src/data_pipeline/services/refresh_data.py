from __future__ import annotations

from dataclasses import dataclass

from src.data_pipeline.fetchers.aqhi import fetch_aqhi_history, fetch_current_aqhi
from src.data_pipeline.fetchers.pollutants import fetch_pollutants_history
from src.data_pipeline.fetchers.weather import (
    fetch_current_weather,
    fetch_humidity,
    fetch_rainfall,
    fetch_temperature,
    fetch_wind,
)


@dataclass(frozen=True)
class RefreshBundle:
    current_aqhi: str
    aqhi_history: str
    pollutants_history: str
    current_weather: str
    rainfall: str
    temperature: str
    humidity: str
    wind: str


def refresh_all_sources() -> RefreshBundle:
    return RefreshBundle(
        current_aqhi=fetch_current_aqhi().content,
        aqhi_history=fetch_aqhi_history().content,
        pollutants_history=fetch_pollutants_history().content,
        current_weather=fetch_current_weather().content,
        rainfall=fetch_rainfall().content,
        temperature=fetch_temperature().content,
        humidity=fetch_humidity().content,
        wind=fetch_wind().content,
    )
