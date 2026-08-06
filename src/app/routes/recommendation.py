from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

from src.app.config import get_settings
from src.domain.advisory import StationContext
from src.profiles.schema import ProfileLoader
from src.recommendation.formatter import build_recommendation
from src.storage.repository import RepositorySnapshot, build_default_repository


ProfileName = Literal["elderly", "child", "respiratory_patient"]

router = APIRouter()
templates = Jinja2Templates(directory=str(get_settings().templates_dir))


def _pick_station(snapshot: RepositorySnapshot, station: str) -> StationContext:
    for item in snapshot.contexts:
        if item.station_name == station:
            return item
    raise HTTPException(status_code=404, detail=f"Unknown station: {station}")


@router.get("/api/recommendation", response_class=JSONResponse)
def recommendation_api(
    station: str = Query(default="Central/Western", max_length=64),
    profile: ProfileName = Query(default="elderly"),
) -> JSONResponse:
    repository = build_default_repository()
    profile_loader = ProfileLoader()
    snapshot = repository.get_snapshot()
    context = _pick_station(snapshot, station)
    loaded_profile = profile_loader.load(profile)
    advisory = build_recommendation(context, loaded_profile)
    payload = advisory.model_dump(mode="json")
    payload["data_source"] = snapshot.status.source
    payload["fetch_failures"] = snapshot.status.failures
    payload["status_message"] = snapshot.status.message
    return JSONResponse(content=payload)


@router.get("/recommendation", response_class=HTMLResponse)
def recommendation_page(
    request: Request,
    station: str = Query(default="Central/Western", max_length=64),
    profile: ProfileName = Query(default="elderly"),
) -> HTMLResponse:
    repository = build_default_repository()
    profile_loader = ProfileLoader()
    snapshot = repository.get_snapshot()
    context = _pick_station(snapshot, station)
    loaded_profile = profile_loader.load(profile)
    advisory = build_recommendation(context, loaded_profile)
    return templates.TemplateResponse(
        request,
        "recommendation.html",
        {
            "title": "Recommendation",
            "context": context,
            "load_status": snapshot.status,
            "fallback_as_of": snapshot.status.source_timestamp,
            "profile": loaded_profile,
            "advisory": advisory,
        },
    )
