from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from src.app.config import get_settings
from src.storage.repository import build_default_repository


router = APIRouter()
templates = Jinja2Templates(directory=str(get_settings().templates_dir))


@router.get("/", response_class=HTMLResponse)
@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request) -> HTMLResponse:
    repository = build_default_repository()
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
