from __future__ import annotations

from pydantic import BaseModel, Field

from src.profiles.schema import StructuredAgentInput


class ChatMessage(BaseModel):
    role: str
    content: str


class AgentChatRequest(BaseModel):
    message: str
    station: str = "Central/Western"
    profile: str = "elderly"
    user_name: str = ""
    age_group: str = "adult"
    sensitive_group: str = "general public"
    roadside_exposure: bool = False
    health_conditions: str = ""
    activity_level: str = "moderate"
    language: str = "en"
    planned_activity: str = ""
    activity_duration: str = ""
    symptoms_or_concerns: str = ""
    needs_mask_guidance: bool = False
    needs_indoor_alternative: bool = False
    extra_notes: str = ""
    history: list[ChatMessage] = Field(default_factory=list)


class AgentChatResponse(BaseModel):
    reply: str
    used_live_data: bool
    data_source: str
    fetch_failures: list[str] = Field(default_factory=list)
    status_message: str | None = None
    structured_input: StructuredAgentInput
