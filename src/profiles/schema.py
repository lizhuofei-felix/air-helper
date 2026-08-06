from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field


class UserProfile(BaseModel):
    name: str
    station: str
    roadside_exposure: bool
    health_conditions: list[str] = Field(default_factory=list)
    activity_level: str
    language: str = "en"


class UserInitializationPackage(BaseModel):
    name: str
    station: str
    roadside_exposure: bool
    health_conditions: list[str] = Field(default_factory=list)
    activity_level: str
    language: str = "en"
    age_group: str = "adult"
    sensitive_group: str = "general public"


class DailyRequestPackage(BaseModel):
    question: str
    planned_activity: str = ""
    activity_duration: str = ""
    symptoms_or_concerns: str = ""
    needs_mask_guidance: bool = False
    needs_indoor_alternative: bool = False
    extra_notes: str = ""


class StructuredAgentInput(BaseModel):
    initialization_package: UserInitializationPackage
    daily_request_package: DailyRequestPackage


class ProfileLoader:
    def __init__(self, defaults_dir: Path | None = None) -> None:
        self.defaults_dir = defaults_dir or Path(__file__).resolve().parent / "defaults"

    def load(self, profile_name: str) -> UserProfile:
        # Cache keyed on the concrete path so multiple ProfileLoader instances
        # pointing at different directories don't cross-contaminate.
        return _load_profile_cached(self.defaults_dir, profile_name)


@lru_cache(maxsize=None)
def _load_profile_cached(defaults_dir: Path, profile_name: str) -> UserProfile:
    profile_path = defaults_dir / f"{profile_name}.md"
    if not profile_path.exists():
        raise FileNotFoundError(f"Unknown profile preset: {profile_name}")
    return _parse_markdown(profile_path.read_text(encoding="utf-8"))


def _parse_markdown(content: str) -> UserProfile:
    data: dict[str, str] = {}
    for line in content.splitlines():
        if not line.startswith("- "):
            continue
        key, _, value = line[2:].partition(":")
        data[key.strip()] = value.strip()

    conditions = [
        item.strip()
        for item in data.get("health_conditions", "").split(",")
        if item.strip()
    ]
    return UserProfile(
        name=data.get("name", "Unknown profile"),
        station=data.get("station", "Central/Western"),
        roadside_exposure=data.get("roadside_exposure", "false").lower() == "true",
        health_conditions=conditions,
        activity_level=data.get("activity_level", "moderate"),
        language=data.get("language", "en"),
    )


def build_initialization_package(
    *,
    name: str,
    station: str,
    roadside_exposure: bool,
    health_conditions: list[str],
    activity_level: str,
    language: str,
    age_group: str,
    sensitive_group: str,
) -> UserInitializationPackage:
    return UserInitializationPackage(
        name=name.strip() or "Anonymous user",
        station=station,
        roadside_exposure=roadside_exposure,
        health_conditions=[item.strip() for item in health_conditions if item.strip()],
        activity_level=activity_level,
        language=language,
        age_group=age_group,
        sensitive_group=sensitive_group,
    )


def build_daily_request_package(
    *,
    question: str,
    planned_activity: str,
    activity_duration: str,
    symptoms_or_concerns: str,
    needs_mask_guidance: bool,
    needs_indoor_alternative: bool,
    extra_notes: str,
) -> DailyRequestPackage:
    return DailyRequestPackage(
        question=question.strip(),
        planned_activity=planned_activity.strip(),
        activity_duration=activity_duration.strip(),
        symptoms_or_concerns=symptoms_or_concerns.strip(),
        needs_mask_guidance=needs_mask_guidance,
        needs_indoor_alternative=needs_indoor_alternative,
        extra_notes=extra_notes.strip(),
    )
