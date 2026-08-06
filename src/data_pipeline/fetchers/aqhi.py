from __future__ import annotations

from src.data_pipeline.fetchers._base import FetchResult, fetch_text


CURRENT_AQHI_URL = "https://www.aqhi.gov.hk/epd/ddata/html/out/aqhi_ind_rss_Eng.xml"
AQHI_24H_URL = "https://www.aqhi.gov.hk/epd/ddata/html/out/24aqhi_Eng.xml"


def fetch_current_aqhi() -> FetchResult:
    return fetch_text(CURRENT_AQHI_URL)


def fetch_aqhi_history() -> FetchResult:
    return fetch_text(AQHI_24H_URL)
