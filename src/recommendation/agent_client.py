from __future__ import annotations

import logging

import httpx

from src.app.config import get_settings
from src.domain.advisory import StationContext
from src.profiles.schema import StructuredAgentInput, UserProfile
from src.recommendation.agent_schemas import ChatMessage


logger = logging.getLogger(__name__)


SYSTEM_PROMPT = """You are a Hong Kong environmental health assistant.
Answer in a helpful, practical, concise way.
Use the provided AQHI, pollutant, weather, and user profile context.
Do not invent live data that is missing.
If the user asks about safety, explain the environmental evidence and suggest prudent actions.
"""


def _build_language_instruction(language: str) -> str:
    normalized = language.strip().lower()
    if normalized == "bilingual":
        return (
            "Language requirement: reply bilingually in English and Traditional Chinese. "
            "Every substantive point must include both languages, with English first and "
            "Traditional Chinese immediately after it. Use clear paired labels such as "
            "'English:' and '繁體中文:'. Do not answer in only one language."
        )
    if normalized in {"zh", "zh-hk", "tc", "traditional_chinese"}:
        return (
            "Language requirement: reply in Traditional Chinese suitable for Hong Kong users. "
            "Use English only for standard pollutant abbreviations such as AQHI, PM2.5, PM10, NO2, and O3."
        )
    return "Language requirement: reply in English."


def build_agent_reply(
    user_message: str,
    context: StationContext,
    profile: UserProfile,
    structured_input: StructuredAgentInput,
    history: list[ChatMessage],
    fetch_failures: list[str],
    status_message: str | None,
) -> str:
    settings = get_settings()
    api_key = settings.effective_openrouter_api_key
    if not api_key:
        return _fallback_no_key_message(fetch_failures, status_message)

    try:
        payload = {
            "model": settings.effective_openrouter_model,
            "messages": _build_messages(
                user_message,
                context,
                profile,
                structured_input,
                history,
                fetch_failures,
                status_message,
            ),
        }
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": settings.effective_openrouter_site_url,
            "X-Title": settings.effective_openrouter_app_name,
        }
        response = httpx.post(
            f"{settings.effective_openrouter_base_url.rstrip('/')}/chat/completions",
            json=payload,
            headers=headers,
            timeout=45.0,
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception as exc:
        logger.warning("OpenRouter chat request failed: %s", exc)
        return _fallback_runtime_message(fetch_failures, status_message)


def _build_messages(
    user_message: str,
    context: StationContext,
    profile: UserProfile,
    structured_input: StructuredAgentInput,
    history: list[ChatMessage],
    fetch_failures: list[str],
    status_message: str | None,
) -> list[dict[str, str]]:
    messages: list[dict[str, str]] = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.append(
        {
            "role": "system",
            "content": _build_language_instruction(profile.language),
        }
    )
    messages.append(
        {
            "role": "system",
            "content": _build_context_block(
                context,
                profile,
                structured_input,
                fetch_failures,
                status_message,
            ),
        }
    )
    for message in history[-8:]:
        if message.role in {"user", "assistant"}:
            messages.append({"role": message.role, "content": message.content})
    messages.append({"role": "user", "content": user_message})
    return messages


def _build_context_block(
    context: StationContext,
    profile: UserProfile,
    structured_input: StructuredAgentInput,
    fetch_failures: list[str],
    status_message: str | None,
) -> str:
    pollutants = ", ".join(
        f"{name.upper()}: {value}"
        for name, value in context.air_quality.pollutant_summary.items()
        if value is not None
    ) or "No pollutant summary available"
    failure_text = ", ".join(fetch_failures) if fetch_failures else "None"
    initialization = structured_input.initialization_package
    daily = structured_input.daily_request_package
    return (
        f"Station: {context.station_name}\n"
        f"Current AQHI: {context.air_quality.current_aqhi}\n"
        f"Risk level: {context.air_quality.risk_level}\n"
        f"Trend: {context.air_quality.aqhi_trend}\n"
        f"Pollutants: {pollutants}\n"
        f"Temperature: {context.weather.temperature_c} C\n"
        f"Humidity: {context.weather.humidity_pct}%\n"
        f"Rainfall: {context.weather.rainfall_mm} mm\n"
        f"Wind speed: {context.weather.wind_speed_kmh} km/h\n"
        f"Wind direction: {context.weather.wind_direction}\n"
        f"Profile: {profile.name}; activity level {profile.activity_level}; "
        f"health conditions {', '.join(profile.health_conditions) or 'none'}; "
        f"roadside exposure {profile.roadside_exposure}; language {profile.language}\n"
        "Initialization package:\n"
        f"- name: {initialization.name}\n"
        f"- age_group: {initialization.age_group}\n"
        f"- sensitive_group: {initialization.sensitive_group}\n"
        f"- station: {initialization.station}\n"
        f"- roadside_exposure: {initialization.roadside_exposure}\n"
        f"- health_conditions: {', '.join(initialization.health_conditions) or 'none'}\n"
        f"- activity_level: {initialization.activity_level}\n"
        f"- language: {initialization.language}\n"
        "Daily request package:\n"
        f"- question: {daily.question}\n"
        f"- planned_activity: {daily.planned_activity or 'not specified'}\n"
        f"- activity_duration: {daily.activity_duration or 'not specified'}\n"
        f"- symptoms_or_concerns: {daily.symptoms_or_concerns or 'none'}\n"
        f"- needs_mask_guidance: {daily.needs_mask_guidance}\n"
        f"- needs_indoor_alternative: {daily.needs_indoor_alternative}\n"
        f"- extra_notes: {daily.extra_notes or 'none'}\n"
        f"Live data status: {status_message or 'No status message'}\n"
        f"Failed live feeds: {failure_text}"
    )


def _fallback_no_key_message(fetch_failures: list[str], status_message: str | None) -> str:
    suffix = ""
    if fetch_failures:
        suffix = (
            "\n\nLive data warning: "
            + (status_message or "Some live feeds failed.")
            + "\nFailed items: "
            + ", ".join(fetch_failures)
        )
    return (
        "OpenRouter is not configured yet. Add your key to `openrouter.txt` in the project root, "
        "then restart the backend to enable the interactive LLM agent."
        + suffix
    )


def _fallback_runtime_message(fetch_failures: list[str], status_message: str | None) -> str:
    suffix = ""
    if fetch_failures:
        suffix = (
            "\n\nLive data warning: "
            + (status_message or "Some live feeds failed.")
            + "\nFailed items: "
            + ", ".join(fetch_failures)
        )
    return (
        "The agent request could not reach OpenRouter. Check your API key, network access, "
        "or model configuration in `openrouter.txt` and try again."
        + suffix
    )
