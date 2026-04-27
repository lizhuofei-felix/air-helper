from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from src.app.config import get_settings
from src.app.routes.agent import router as agent_router
from src.app.routes.dashboard import router as dashboard_router
from src.app.routes.health import router as health_router
from src.app.routes.recommendation import router as recommendation_router


settings = get_settings()
app = FastAPI(title=settings.app_title)

static_dir = Path(settings.static_dir)
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

app.include_router(health_router)
app.include_router(dashboard_router)
app.include_router(recommendation_router)
app.include_router(agent_router)
