from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from src.app.dependencies import get_repository, get_templates
from src.storage.repository import StationRepository


router = APIRouter()


@router.get("/", response_class=HTMLResponse)
@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(
    request: Request,
    repository: StationRepository = Depends(get_repository),
    templates: Jinja2Templates = Depends(get_templates),
) -> HTMLResponse:
    snapshot = repository.get_snapshot()
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {
            "stations": snapshot.contexts,
            "load_status": snapshot.status,
            "fallback_as_of": snapshot.status.source_timestamp,
            "title": "Dashboard",
        },
    )
