"""Shared fetcher primitives.

All feeds go through a single httpx.Client so TCP + TLS connections are
pooled and keep-alive is honored, instead of opening a fresh socket per
call. Tests monkeypatch the module-level `client` attribute.
"""
from __future__ import annotations

from dataclasses import dataclass

import httpx


DEFAULT_TIMEOUT = 20.0


@dataclass(frozen=True)
class FetchResult:
    source: str
    content: str


# Module-level client — safe for concurrent use across threads.
client: httpx.Client = httpx.Client(timeout=DEFAULT_TIMEOUT)


def fetch_text(url: str, timeout: float = DEFAULT_TIMEOUT) -> FetchResult:
    response = client.get(url, timeout=timeout)
    response.raise_for_status()
    return FetchResult(source=url, content=response.text)
