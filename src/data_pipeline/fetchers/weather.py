from __future__ import annotations

from dataclasses import dataclass

import httpx


CURRENT_WEATHER_URL = (
    "https://data.weather.gov.hk/weatherAPI/opendata/weather.php"
    "?dataType=rhrread&lang=en"
)
RAINFALL_URL = (
    "https://data.weather.gov.hk/weatherAPI/opendata/hourlyRainfall.php?lang=en"
)
TEMPERATURE_URL = (
    "https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/"
    "latest_1min_temperature.csv"
)
HUMIDITY_URL = (
    "https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/"
    "latest_1min_humidity.csv"
)
WIND_URL = (
    "https://data.weather.gov.hk/weatherAPI/hko_data/regional-weather/"
    "latest_10min_wind.csv"
)


@dataclass(frozen=True)
class FetchResult:
    source: str
    content: str


def _fetch(url: str, timeout: float = 20.0) -> FetchResult:
    response = httpx.get(url, timeout=timeout)
    response.raise_for_status()
    return FetchResult(source=url, content=response.text)


def fetch_current_weather() -> FetchResult:
    return _fetch(CURRENT_WEATHER_URL)


def fetch_rainfall() -> FetchResult:
    return _fetch(RAINFALL_URL)


def fetch_temperature() -> FetchResult:
    return _fetch(TEMPERATURE_URL)


def fetch_humidity() -> FetchResult:
    return _fetch(HUMIDITY_URL)


def fetch_wind() -> FetchResult:
    return _fetch(WIND_URL)
