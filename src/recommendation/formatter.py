from __future__ import annotations

from src.domain.advisory import StationContext
from src.profiles.schema import UserProfile
from src.recommendation.llm_client import generate_advisory


def build_recommendation(context: StationContext, profile: UserProfile):
    return generate_advisory(context, profile)
