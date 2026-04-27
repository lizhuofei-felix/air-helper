from __future__ import annotations

from dataclasses import dataclass

import httpx


POLLUTANTS_24H_URL = "https://www.aqhi.gov.hk/epd/ddata/html/out/24pc_Eng.xml"


@dataclass(frozen=True)
class FetchResult:
    source: str
    content: str


def fetch_pollutants_history(timeout: float = 20.0) -> FetchResult:
    response = httpx.get(POLLUTANTS_24H_URL, timeout=timeout)
    response.raise_for_status()
    return FetchResult(source=POLLUTANTS_24H_URL, content=response.text)
