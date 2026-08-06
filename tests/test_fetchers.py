from __future__ import annotations

from src.data_pipeline.fetchers import _base
from src.data_pipeline.fetchers.aqhi import (
    AQHI_24H_URL,
    CURRENT_AQHI_URL,
    fetch_aqhi_history,
    fetch_current_aqhi,
)
from src.data_pipeline.fetchers.pollutants import POLLUTANTS_24H_URL, fetch_pollutants_history
from src.data_pipeline.fetchers.weather import (
    CURRENT_WEATHER_URL,
    HUMIDITY_URL,
    RAINFALL_URL,
    TEMPERATURE_URL,
    WIND_URL,
    fetch_current_weather,
    fetch_humidity,
    fetch_rainfall,
    fetch_temperature,
    fetch_wind,
)


class DummyResponse:
    def __init__(self, text: str = "payload") -> None:
        self.text = text

    def raise_for_status(self) -> None:
        return None


class DummyClient:
    def __init__(self) -> None:
        self.called_urls: list[str] = []

    def get(self, url: str, timeout: float) -> DummyResponse:
        self.called_urls.append(url)
        return DummyResponse()


def test_fetchers_use_expected_urls_through_shared_client(monkeypatch):
    dummy = DummyClient()
    monkeypatch.setattr(_base, "client", dummy)

    assert fetch_current_aqhi().source == CURRENT_AQHI_URL
    assert fetch_aqhi_history().source == AQHI_24H_URL
    assert fetch_pollutants_history().source == POLLUTANTS_24H_URL
    assert fetch_current_weather().source == CURRENT_WEATHER_URL
    assert fetch_rainfall().source == RAINFALL_URL
    assert fetch_temperature().source == TEMPERATURE_URL
    assert fetch_humidity().source == HUMIDITY_URL
    assert fetch_wind().source == WIND_URL
    assert len(dummy.called_urls) == 8
