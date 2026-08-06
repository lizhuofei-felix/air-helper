from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

from src.app.dependencies import get_profile_loader, get_repository, get_templates
from src.profiles.schema import (
    ProfileLoader,
    StructuredAgentInput,
    UserProfile,
    build_daily_request_package,
    build_initialization_package,
)
from src.recommendation.agent_client import build_agent_reply
from src.recommendation.agent_schemas import (
    PROFILE_PRESETS,
    AgentChatRequest,
    AgentChatResponse,
)
from src.recommendation.model_status import get_model_health_status
from src.storage.repository import StationRepository


router = APIRouter()


@router.get("/agent", response_class=HTMLResponse)
def agent_page(
    request: Request,
    repository: StationRepository = Depends(get_repository),
    profile_loader: ProfileLoader = Depends(get_profile_loader),
    templates: Jinja2Templates = Depends(get_templates),
) -> HTMLResponse:
    snapshot = repository.get_snapshot()
    model_status = get_model_health_status()
    return templates.TemplateResponse(
        request,
        "agent.html",
        {
            "title": "Agent",
            "stations": snapshot.contexts,
            "profiles": list(PROFILE_PRESETS),
            "default_profile": profile_loader.load("elderly"),
            "load_status": snapshot.status,
            "fallback_as_of": snapshot.status.source_timestamp,
            "openrouter_status": model_status,
        },
    )


@router.get("/api/agent/model-status", response_class=JSONResponse)
def agent_model_status() -> JSONResponse:
    status = get_model_health_status()
    return JSONResponse(
        content={
            "api_key_loaded": status.api_key_loaded,
            "model": status.model,
            "base_url": status.base_url,
            "app_name": status.app_name,
            "state": status.state,
            "summary": status.summary,
            "detail": status.detail,
            "checked_at": status.checked_at,
        }
    )


@router.post("/api/agent/chat", response_class=JSONResponse)
def agent_chat(
    payload: AgentChatRequest,
    repository: StationRepository = Depends(get_repository),
    profile_loader: ProfileLoader = Depends(get_profile_loader),
) -> JSONResponse:
    snapshot = repository.get_snapshot()
    context = next(
        (item for item in snapshot.contexts if item.station_name == payload.station),
        None,
    )
    if context is None:
        raise HTTPException(status_code=404, detail=f"Unknown station: {payload.station}")
    profile = _build_user_profile(payload, profile_loader)
    structured_input = StructuredAgentInput(
        initialization_package=build_initialization_package(
            name=payload.user_name or profile.name,
            station=payload.station,
            roadside_exposure=payload.roadside_exposure,
            health_conditions=_split_conditions(payload.health_conditions) or profile.health_conditions,
            activity_level=payload.activity_level,
            language=payload.language,
            age_group=payload.age_group,
            sensitive_group=payload.sensitive_group,
        ),
        daily_request_package=build_daily_request_package(
            question=payload.message,
            planned_activity=payload.planned_activity,
            activity_duration=payload.activity_duration,
            symptoms_or_concerns=payload.symptoms_or_concerns,
            needs_mask_guidance=payload.needs_mask_guidance,
            needs_indoor_alternative=payload.needs_indoor_alternative,
            extra_notes=payload.extra_notes,
        ),
    )
    reply = build_agent_reply(
        user_message=payload.message,
        context=context,
        profile=profile,
        structured_input=structured_input,
        history=payload.history,
        fetch_failures=snapshot.status.failures,
        status_message=snapshot.status.message,
    )
    response = AgentChatResponse(
        reply=reply,
        used_live_data=snapshot.status.source == "live",
        data_source=snapshot.status.source,
        fetch_failures=snapshot.status.failures,
        status_message=snapshot.status.message,
        structured_input=structured_input,
    )
    return JSONResponse(content=response.model_dump(mode="json"))


def _build_user_profile(payload: AgentChatRequest, profile_loader: ProfileLoader) -> UserProfile:
    preset = profile_loader.load(payload.profile)
    custom_conditions = _split_conditions(payload.health_conditions)
    return UserProfile(
        name=payload.user_name.strip() or preset.name,
        station=payload.station,
        roadside_exposure=payload.roadside_exposure,
        health_conditions=custom_conditions or preset.health_conditions,
        activity_level=payload.activity_level or preset.activity_level,
        language=payload.language or preset.language,
    )


def _split_conditions(raw: str) -> list[str]:
    return [item.strip() for item in raw.split(",") if item.strip()]
