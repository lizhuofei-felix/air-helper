from __future__ import annotations

from src.data_pipeline.fetchers._base import FetchResult, fetch_text


POLLUTANTS_24H_URL = "https://www.aqhi.gov.hk/epd/ddata/html/out/24pc_Eng.xml"


def fetch_pollutants_history() -> FetchResult:
    return fetch_text(POLLUTANTS_24H_URL)
