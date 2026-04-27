from __future__ import annotations

from dataclasses import dataclass

import httpx


CURRENT_AQHI_URL = "https://www.aqhi.gov.hk/epd/ddata/html/out/aqhi_ind_rss_Eng.xml"
AQHI_24H_URL = "https://www.aqhi.gov.hk/epd/ddata/html/out/24aqhi_Eng.xml"


@dataclass(frozen=True)
class FetchResult:
    source: str
    content: str


def _fetch_text(url: str, timeout: float = 20.0) -> FetchResult:
    response = httpx.get(url, timeout=timeout)
    response.raise_for_status()
    return FetchResult(source=url, content=response.text)


def fetch_current_aqhi() -> FetchResult:
    return _fetch_text(CURRENT_AQHI_URL)


def fetch_aqhi_history() -> FetchResult:
    return _fetch_text(AQHI_24H_URL)
