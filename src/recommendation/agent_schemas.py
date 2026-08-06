from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from src.profiles.schema import StructuredAgentInput


PROFILE_PRESETS = ("elderly", "child", "respiratory_patient")


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=8_000)


class AgentChatRequest(BaseModel):
    message: str = Field(max_length=4_000)
    station: str = Field(default="Central/Western", max_length=64)
    profile: Literal["elderly", "child", "respiratory_patient"] = "elderly"
    user_name: str = Field(default="", max_length=80)
    age_group: str = Field(default="adult", max_length=32)
    sensitive_group: str = Field(default="general public", max_length=64)
    roadside_exposure: bool = False
    health_conditions: str = Field(default="", max_length=500)
    activity_level: str = Field(default="moderate", max_length=32)
    language: str = Field(default="en", max_length=32)
    planned_activity: str = Field(default="", max_length=300)
    activity_duration: str = Field(default="", max_length=80)
    symptoms_or_concerns: str = Field(default="", max_length=500)
    needs_mask_guidance: bool = False
    needs_indoor_alternative: bool = False
    extra_notes: str = Field(default="", max_length=1_500)
    history: list[ChatMessage] = Field(default_factory=list, max_length=32)


class AgentChatResponse(BaseModel):
    reply: str
    used_live_data: bool
    data_source: str
    fetch_failures: list[str] = Field(default_factory=list)
    status_message: str | None = None
    structured_input: StructuredAgentInput
