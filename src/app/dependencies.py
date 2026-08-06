"""FastAPI dependency providers used by route handlers.

Route modules used to construct a new Jinja2Templates and ProfileLoader for
every request. These helpers turn all of them into process-lifetime singletons
so handlers stop doing constructor work per hit.
"""
from __future__ import annotations

from functools import lru_cache

from fastapi.templating import Jinja2Templates

from src.app.config import get_settings
from src.profiles.schema import ProfileLoader
from src.storage.repository import StationRepository, build_default_repository


@lru_cache(maxsize=1)
def get_templates() -> Jinja2Templates:
    return Jinja2Templates(directory=str(get_settings().templates_dir))


@lru_cache(maxsize=1)
def get_profile_loader() -> ProfileLoader:
    return ProfileLoader()


def get_repository() -> StationRepository:
    # build_default_repository is already lru_cached; this alias exists so route
    # handlers depend on the DI provider rather than the underlying module.
    return build_default_repository()
