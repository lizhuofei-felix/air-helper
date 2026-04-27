from __future__ import annotations

from pydantic import BaseModel, Field


class RecommendationOutput(BaseModel):
    headline: str
    risk_level: str
    summary: str
    recommended_actions: list[str] = Field(default_factory=list)
    avoidance_actions: list[str] = Field(default_factory=list)
    rationale: str
    evidence_points: list[str] = Field(default_factory=list)
    language: str = "en"
