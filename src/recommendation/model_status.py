from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from threading import Lock

import httpx

from src.app.config import get_settings


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ModelHealthStatus:
    api_key_loaded: bool
    model: str
    base_url: str
    app_name: str
    state: str
    summary: str
    detail: str | None
    checked_at: str | None


_status_lock = Lock()
_cached_status: ModelHealthStatus | None = None
_cached_at_monotonic: float | None = None


def get_model_health_status(force_refresh: bool = False) -> ModelHealthStatus:
    settings = get_settings()
    if not settings.effective_openrouter_api_key:
        return ModelHealthStatus(
            api_key_loaded=False,
            model=settings.effective_openrouter_model,
            base_url=settings.effective_openrouter_base_url,
            app_name=settings.effective_openrouter_app_name,
            state="missing_key",
            summary="Key missing",
            detail="Add OPENROUTER_API_KEY to openrouter.txt and restart the backend.",
            checked_at=None,
        )

    ttl_seconds = max(settings.openrouter_status_ttl_seconds, 5)

    if not force_refresh:
        cached = _read_cached_status(settings, ttl_seconds)
        if cached is not None:
            return cached

    # Probe outside the lock so slow OpenRouter round-trips don't serialize
    # every concurrent /api/agent/model-status caller behind one another.
    probed = _probe_model_status()
    now_monotonic = datetime.now().astimezone().timestamp()

    global _cached_status, _cached_at_monotonic
    with _status_lock:
        _cached_status = probed
        _cached_at_monotonic = now_monotonic
    return probed


def _read_cached_status(settings, ttl_seconds: float) -> ModelHealthStatus | None:
    with _status_lock:
        if _cached_status is None or _cached_at_monotonic is None:
            return None
        now_monotonic = datetime.now().astimezone().timestamp()
        if now_monotonic - _cached_at_monotonic >= ttl_seconds:
            return None
        if (
            _cached_status.model != settings.effective_openrouter_model
            or _cached_status.base_url != settings.effective_openrouter_base_url
        ):
            return None
        return _cached_status


def _probe_model_status() -> ModelHealthStatus:
    settings = get_settings()
    checked_at = datetime.now().astimezone().isoformat(timespec="seconds")
    try:
        response = httpx.get(
            f"{settings.effective_openrouter_base_url.rstrip('/')}/models",
            headers={
                "Authorization": f"Bearer {settings.effective_openrouter_api_key}",
                "HTTP-Referer": settings.effective_openrouter_site_url,
                "X-Title": settings.effective_openrouter_app_name,
            },
            timeout=20.0,
        )
        response.raise_for_status()
        payload = response.json()
        model_ids = {
            item.get("id")
            for item in payload.get("data", [])
            if isinstance(item, dict) and item.get("id")
        }
        if settings.effective_openrouter_model in model_ids:
            return ModelHealthStatus(
                api_key_loaded=True,
                model=settings.effective_openrouter_model,
                base_url=settings.effective_openrouter_base_url,
                app_name=settings.effective_openrouter_app_name,
                state="available",
                summary="Model available",
                detail="OpenRouter returned the configured model in the model catalog.",
                checked_at=checked_at,
            )
        return ModelHealthStatus(
            api_key_loaded=True,
            model=settings.effective_openrouter_model,
            base_url=settings.effective_openrouter_base_url,
            app_name=settings.effective_openrouter_app_name,
            state="model_not_listed",
            summary="Model not listed",
            detail="OpenRouter was reachable, but the configured model was not returned by /models.",
            checked_at=checked_at,
        )
    except httpx.HTTPStatusError as exc:
        logger.warning("OpenRouter status probe returned HTTP error: %s", exc)
        return ModelHealthStatus(
            api_key_loaded=True,
            model=settings.effective_openrouter_model,
            base_url=settings.effective_openrouter_base_url,
            app_name=settings.effective_openrouter_app_name,
            state="request_failed",
            summary="Check failed",
            detail=(
                f"OpenRouter returned HTTP {exc.response.status_code}. "
                "See backend logs for details."
            ),
            checked_at=checked_at,
        )
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("OpenRouter status probe failed: %s", exc)
        return ModelHealthStatus(
            api_key_loaded=True,
            model=settings.effective_openrouter_model,
            base_url=settings.effective_openrouter_base_url,
            app_name=settings.effective_openrouter_app_name,
            state="request_failed",
            summary="Check failed",
            detail="OpenRouter probe could not complete. See backend logs for details.",
            checked_at=checked_at,
        )
