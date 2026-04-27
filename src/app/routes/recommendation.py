from __future__ import annotations

from fastapi import APIRouter, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

from src.app.config import get_settings
from src.profiles.schema import ProfileLoader
from src.recommendation.formatter import build_recommendation
from src.storage.repository import build_default_repository


router = APIRouter()
templates = Jinja2Templates(directory=str(get_settings().templates_dir))


@router.get("/api/recommendation", response_class=JSONResponse)
def recommendation_api(
    station: str = Query(default="Central/Western"),
    profile: str = Query(default="elderly"),
) -> JSONResponse:
    repository = build_default_repository()
    profile_loader = ProfileLoader()
    snapshot = repository.get_snapshot()
    context = next((item for item in snapshot.contexts if item.station_name == station), snapshot.contexts[0])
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
    station: str = Query(default="Central/Western"),
    profile: str = Query(default="elderly"),
) -> HTMLResponse:
    repository = build_default_repository()
    profile_loader = ProfileLoader()
    snapshot = repository.get_snapshot()
    context = next((item for item in snapshot.contexts if item.station_name == station), snapshot.contexts[0])
    loaded_profile = profile_loader.load(profile)
    advisory = build_recommendation(context, loaded_profile)
    return templates.TemplateResponse(
        request,
        "recommendation.html",
        {
            "title": "Recommendation",
            "context": context,
            "load_status": snapshot.status,
            "profile": loaded_profile,
            "advisory": advisory,
        },
    )
