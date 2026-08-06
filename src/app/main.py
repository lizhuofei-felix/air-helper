from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from src.app.config import get_settings
from src.app.logging_config import configure_logging
from src.app.routes.agent import router as agent_router
from src.app.routes.dashboard import router as dashboard_router
from src.app.routes.health import router as health_router
from src.app.routes.recommendation import router as recommendation_router


configure_logging()
logger = logging.getLogger(__name__)

settings = get_settings()
app = FastAPI(title=settings.app_title)

static_dir = Path(settings.static_dir)
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=static_dir), name="static")
else:
    logger.warning("Static directory missing at %s; /static will 404", static_dir)


@app.exception_handler(Exception)
async def _unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    # Log full traceback server-side; return a generic message to the caller
    # so upstream error text (URLs, stack frames, headers) never leaks.
    logger.exception("Unhandled exception during %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error. See backend logs for details."},
    )


app.include_router(health_router)
app.include_router(dashboard_router)
app.include_router(recommendation_router)
app.include_router(agent_router)
