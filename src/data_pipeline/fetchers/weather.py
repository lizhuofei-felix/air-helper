from __future__ import annotations

from src.data_pipeline.fetchers._base import FetchResult, fetch_text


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


def fetch_current_weather() -> FetchResult:
    return fetch_text(CURRENT_WEATHER_URL)


def fetch_rainfall() -> FetchResult:
    return fetch_text(RAINFALL_URL)


def fetch_temperature() -> FetchResult:
    return fetch_text(TEMPERATURE_URL)


def fetch_humidity() -> FetchResult:
    return fetch_text(HUMIDITY_URL)


def fetch_wind() -> FetchResult:
    return fetch_text(WIND_URL)
