from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Callable

from src.data_pipeline.fetchers.aqhi import fetch_aqhi_history, fetch_current_aqhi
from src.data_pipeline.fetchers.pollutants import fetch_pollutants_history
from src.data_pipeline.fetchers.weather import (
    fetch_current_weather,
    fetch_humidity,
    fetch_rainfall,
    fetch_temperature,
    fetch_wind,
)


logger = logging.getLogger(__name__)


SOURCE_LABELS: dict[str, str] = {
    "current_aqhi": "current AQHI",
    "aqhi_history": "24-hour AQHI history",
    "pollutants_history": "24-hour pollutant concentrations",
    "current_weather": "current weather report",
    "rainfall": "past-hour rainfall",
    "temperature": "regional temperature",
    "humidity": "regional humidity",
    "wind": "regional wind",
}


@dataclass(frozen=True)
class RefreshBundle:
    current_aqhi: str | None = None
    aqhi_history: str | None = None
    pollutants_history: str | None = None
    current_weather: str | None = None
    rainfall: str | None = None
    temperature: str | None = None
    humidity: str | None = None
    wind: str | None = None
    failures: dict[str, str] = field(default_factory=dict)

    @property
    def failure_labels(self) -> list[str]:
        return [SOURCE_LABELS.get(key, key) for key in self.failures]


_FETCHERS: dict[str, Callable[[], object]] = {
    "current_aqhi": fetch_current_aqhi,
    "aqhi_history": fetch_aqhi_history,
    "pollutants_history": fetch_pollutants_history,
    "current_weather": fetch_current_weather,
    "rainfall": fetch_rainfall,
    "temperature": fetch_temperature,
    "humidity": fetch_humidity,
    "wind": fetch_wind,
}


def refresh_all_sources() -> RefreshBundle:
    """Fetch every live feed in parallel; capture per-source failures instead of raising."""
    contents: dict[str, str | None] = {name: None for name in _FETCHERS}
    failures: dict[str, str] = {}

    def _run(name: str) -> None:
        fetcher = _FETCHERS[name]
        try:
            contents[name] = fetcher().content
        except Exception as exc:  # noqa: BLE001 — captured per-source for reporting
            failures[name] = f"{type(exc).__name__}: {exc}"
            logger.warning("Live feed %s failed: %s", name, exc)

    with ThreadPoolExecutor(max_workers=len(_FETCHERS)) as pool:
        list(pool.map(_run, _FETCHERS.keys()))

    return RefreshBundle(**contents, failures=failures)
