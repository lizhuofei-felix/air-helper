from __future__ import annotations

from fastapi.testclient import TestClient

from src.app.main import app
from src.domain.advisory import StationContext
from src.domain.air_quality import AirQualitySnapshot
from src.domain.weather import WeatherSnapshot
from src.profiles.schema import (
    StructuredAgentInput,
    UserInitializationPackage,
    DailyRequestPackage,
    UserProfile,
)
from src.recommendation.agent_client import _build_messages
from src.recommendation.agent_schemas import ChatMessage
from src.recommendation.model_status import ModelHealthStatus


client = TestClient(app)


def test_agent_page_renders():
    response = client.get("/agent")
    assert response.status_code == 200
    assert "Interactive LLM Agent" in response.text
    assert "OpenRouter" in response.text
    assert "Initialization Package" in response.text
    assert "Structured Package Preview" in response.text
    assert "key loaded" in response.text or "key missing" in response.text
    assert "Model:" in response.text
    assert "Status:" in response.text


def test_agent_chat_returns_configuration_message_without_key():
    response = client.post(
        "/api/agent/chat",
        json={
            "message": "Can I go outside now?",
            "station": "Central/Western",
            "profile": "elderly",
            "user_name": "Ms Chan",
            "age_group": "elderly",
            "sensitive_group": "older adult",
            "roadside_exposure": False,
            "health_conditions": "asthma, hypertension",
            "activity_level": "low",
            "language": "en",
            "planned_activity": "morning walk",
            "activity_duration": "30 minutes",
            "symptoms_or_concerns": "shortness of breath",
            "needs_mask_guidance": True,
            "needs_indoor_alternative": True,
            "extra_notes": "prefers sheltered areas",
            "history": [],
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert (
        "OpenRouter is not configured yet" in payload["reply"]
        or "could not reach OpenRouter" in payload["reply"]
    )
    assert "data_source" in payload
    assert payload["structured_input"]["initialization_package"]["name"] == "Ms Chan"
    assert payload["structured_input"]["daily_request_package"]["planned_activity"] == "morning walk"


def test_agent_model_status_endpoint(monkeypatch):
    def fake_status(force_refresh: bool = False):
        return ModelHealthStatus(
            api_key_loaded=True,
            model="openai/gpt-4.1-mini",
            base_url="https://openrouter.ai/api/v1",
            app_name="HK Environmental Health Assistant",
            state="available",
            summary="Model available",
            detail="Probe succeeded.",
            checked_at="2026-04-01T13:30:00+08:00",
        )

    monkeypatch.setattr("src.app.routes.agent.get_model_health_status", fake_status)

    response = client.get("/api/agent/model-status")
    assert response.status_code == 200
    payload = response.json()
    assert payload["state"] == "available"
    assert payload["summary"] == "Model available"
    assert payload["checked_at"] == "2026-04-01T13:30:00+08:00"


def test_agent_messages_include_strong_bilingual_instruction():
    context = StationContext(
        station_name="Central/Western",
        air_quality=AirQualitySnapshot(
            station_name="Central/Western",
            current_aqhi=5,
            risk_level="Moderate",
            aqhi_trend="stable",
            pollutant_summary={"pm25": 18.0},
        ),
        weather=WeatherSnapshot(
            station_name="Central/Western",
            temperature_c=26.0,
            humidity_pct=78,
            rainfall_mm=0.0,
            wind_speed_kmh=12.0,
            wind_direction="East",
        ),
    )
    profile = UserProfile(
        name="Ms Chan",
        station="Central/Western",
        roadside_exposure=False,
        health_conditions=["asthma"],
        activity_level="low",
        language="bilingual",
    )
    structured_input = StructuredAgentInput(
        initialization_package=UserInitializationPackage(
            name="Ms Chan",
            station="Central/Western",
            roadside_exposure=False,
            health_conditions=["asthma"],
            activity_level="low",
            language="bilingual",
            age_group="elderly",
            sensitive_group="older adult",
        ),
        daily_request_package=DailyRequestPackage(
            question="Can I walk outside?",
            planned_activity="walk",
            activity_duration="30 minutes",
            symptoms_or_concerns="none",
        ),
    )

    messages = _build_messages(
        "Can I walk outside?",
        context,
        profile,
        structured_input,
        [ChatMessage(role="assistant", content="Previous reply")],
        [],
        None,
    )

    language_message = messages[1]["content"]
    assert "reply bilingually in English and Traditional Chinese" in language_message
    assert "Every substantive point must include both languages" in language_message
    assert "Do not answer in only one language" in language_message
