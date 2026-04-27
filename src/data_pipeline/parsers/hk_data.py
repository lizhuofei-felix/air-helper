from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from src.data_pipeline.parsers.csv_parser import parse_csv_text
from src.data_pipeline.parsers.json_parser import parse_json_text


@dataclass(frozen=True)
class CurrentAQHIRow:
    station_name: str
    current_aqhi: int | None
    risk_level: str | None
    timestamp: str | None = None


@dataclass(frozen=True)
class AQHIHistoryRow:
    station_name: str
    aqhi_values: list[int]


@dataclass(frozen=True)
class PollutantSummaryRow:
    station_name: str
    pollutant_summary: dict[str, float | None]


KNOWN_STATIONS = [
    "Central/Western",
    "Eastern",
    "Southern",
    "Kwun Tong",
    "Sham Shui Po",
    "Kwai Chung",
    "Tsuen Wan",
    "Tung Chung",
    "Tap Mun",
    "Yuen Long",
    "Tuen Mun",
    "Tai Po",
    "Sha Tin",
    "North",
    "Causeway Bay",
    "Mong Kok",
]


AQHI_REGEX = re.compile(r"\bAQHI\b[^0-9]*(\d+)", re.IGNORECASE)
RISK_REGEX = re.compile(
    r"\b(?:risk|health\s*risk)\b[^A-Za-z]*([A-Za-z ]+)",
    re.IGNORECASE,
)


def parse_current_aqhi_feed(xml_text: str) -> list[CurrentAQHIRow]:
    root = ET.fromstring(xml_text)
    rows: list[CurrentAQHIRow] = []

    for item in root.iter():
        tag = _strip_namespace(item.tag)
        if tag not in {"item", "entry", "station"}:
            continue
        row = _parse_current_aqhi_item(item)
        if row:
            rows.append(row)

    if rows:
        return _dedupe_current_rows(rows)

    # Fallback for flatter XML where station records are not wrapped by <item>.
    candidates = _extract_record_dicts(root)
    for candidate in candidates:
        station_name = _extract_station_name(candidate)
        aqhi_text = _candidate_value(candidate, "aqhi", "value")
        risk_level = _candidate_value(candidate, "healthrisk", "risk", "risklevel")
        if station_name and aqhi_text:
            rows.append(
                CurrentAQHIRow(
                    station_name=station_name,
                    current_aqhi=_to_int(aqhi_text),
                    risk_level=risk_level,
                )
            )
    return _dedupe_current_rows(rows)


def parse_aqhi_history_feed(xml_text: str) -> list[AQHIHistoryRow]:
    root = ET.fromstring(xml_text)
    station_values: dict[str, list[int]] = {}
    for candidate in _extract_record_dicts(root):
        station_name = _extract_station_name(candidate)
        aqhi_text = _candidate_value(candidate, "aqhi", "value")
        aqhi_value = _to_int(aqhi_text)
        if aqhi_value is None:
            aqhi_value = _extract_aqhi_from_text(candidate.get("description")) or _extract_aqhi_from_text(candidate.get("title"))
        if station_name and aqhi_value is not None:
            station_values.setdefault(station_name, []).append(aqhi_value)
    return [
        AQHIHistoryRow(station_name=station, aqhi_values=values)
        for station, values in station_values.items()
    ]


def parse_pollutants_feed(xml_text: str) -> list[PollutantSummaryRow]:
    root = ET.fromstring(xml_text)
    station_pollutants: dict[str, dict[str, float | None]] = {}

    for candidate in _extract_record_dicts(root):
        station_name = _extract_station_name(candidate)
        if not station_name:
            continue

        summary = station_pollutants.setdefault(station_name, {})
        for key, value in candidate.items():
            pollutant = _normalize_pollutant_name(key)
            if pollutant is None:
                continue
            summary[pollutant] = _to_float(value)

    return [
        PollutantSummaryRow(station_name=station, pollutant_summary=summary)
        for station, summary in station_pollutants.items()
    ]


def parse_current_weather_feed(json_text: str) -> dict[str, object]:
    payload = parse_json_text(json_text)
    return {
        "update_time": payload.get("updateTime"),
        "temperature": payload.get("temperature", {}),
        "humidity": payload.get("humidity", {}),
        "rainfall": payload.get("rainfall", {}),
    }


def parse_rainfall_feed(json_text: str) -> dict[str, float]:
    payload = parse_json_text(json_text)
    rainfall = payload.get("hourlyRainfall") or payload.get("rainfall") or {}
    if isinstance(rainfall, list):
        items = rainfall
    elif isinstance(rainfall, dict):
        items = rainfall.get("data") or []
    else:
        items = []
    results: dict[str, float] = {}
    for item in items or []:
        if not isinstance(item, dict):
            continue
        place = item.get("place") or item.get("district") or item.get("automaticWeatherStation")
        value = _first_present_numeric(item, "max", "value", "rainfall", "monthlyRainfall")
        if place and value is not None:
            results[place] = value
    return results


def parse_temperature_feed(csv_text: str) -> dict[str, float]:
    return _parse_regional_value_csv(csv_text)


def parse_humidity_feed(csv_text: str) -> dict[str, float]:
    return _parse_regional_value_csv(csv_text)


def parse_wind_feed(csv_text: str) -> dict[str, dict[str, float | str | None]]:
    rows = parse_csv_text(csv_text)
    results: dict[str, dict[str, float | str | None]] = {}
    for row in rows:
        place = row.get("Automatic Weather Station") or row.get("station") or row.get("Place")
        if not place:
            continue
        results[place] = {
            "wind_direction": row.get("10-Minute Mean Wind Direction")
            or row.get("wind_direction")
            or row.get("Direction"),
            "wind_speed_kmh": _to_float(
                row.get("10-Minute Mean Speed(km/hour)")
                or row.get("wind_speed")
                or row.get("Speed")
            ),
            "gust_kmh": _to_float(
                row.get("10-Minute Maximum Gust(km/hour)")
                or row.get("gust")
                or row.get("Gust")
            ),
        }
    return results


def extract_citywide_temperature(weather_payload: dict[str, object]) -> float | None:
    return _extract_first_weather_value(weather_payload.get("temperature"))


def extract_citywide_humidity(weather_payload: dict[str, object]) -> float | None:
    return _extract_first_weather_value(weather_payload.get("humidity"))


def extract_citywide_rainfall(weather_payload: dict[str, object]) -> float | None:
    return _extract_first_weather_value(weather_payload.get("rainfall"))


def extract_rainfall_map_from_current_weather(weather_payload: dict[str, object]) -> dict[str, float]:
    weather_section = weather_payload.get("rainfall")
    if not isinstance(weather_section, dict):
        return {}
    items = weather_section.get("data")
    if not isinstance(items, list):
        return {}

    results: dict[str, float] = {}
    for item in items:
        if not isinstance(item, dict):
            continue
        place = item.get("place")
        value = _first_present_numeric(item, "max", "value", "rainfall")
        if place and value is not None:
            results[place] = value
    return results


def _extract_first_weather_value(weather_section: object) -> float | None:
    if not isinstance(weather_section, dict):
        return None
    items = weather_section.get("data")
    if not isinstance(items, list):
        return None
    for item in items:
        if not isinstance(item, dict):
            continue
        value = _first_present_numeric(item, "value", "max", "rainfall")
        if value is not None:
            return value
    return None


def _parse_regional_value_csv(csv_text: str) -> dict[str, float]:
    rows = parse_csv_text(csv_text)
    results: dict[str, float] = {}
    for row in rows:
        place = row.get("Automatic Weather Station") or row.get("station") or row.get("Place")
        value = _to_float(row.get("Air Temperature(degree Celsius)") or row.get("Relative Humidity(percent)") or row.get("value"))
        if place and value is not None:
            results[place] = value
    return results


def _parse_current_aqhi_item(item: ET.Element) -> CurrentAQHIRow | None:
    text_map = _element_text_map(item)
    station_name = _extract_station_name(text_map)
    description = text_map.get("description", "")
    aqhi = _to_int(text_map.get("aqhi")) or _extract_aqhi_from_text(description)
    risk_level = text_map.get("healthrisk") or text_map.get("risklevel") or _extract_risk_from_text(description)

    if station_name and aqhi is not None:
        return CurrentAQHIRow(
            station_name=station_name,
            current_aqhi=aqhi,
            risk_level=risk_level,
            timestamp=text_map.get("pubdate") or text_map.get("updatetime"),
        )

    title = text_map.get("title")
    return None


def _extract_record_dicts(root: ET.Element) -> list[dict[str, str]]:
    candidates: list[dict[str, str]] = []
    for node in root.iter():
        text_map = _element_text_map(node)
        if len(text_map) >= 2:
            candidates.append(text_map)
    return candidates


def _element_text_map(node: ET.Element) -> dict[str, str]:
    result: dict[str, str] = {}
    for child in node:
        tag = _strip_namespace(child.tag).lower().replace("-", "").replace("_", "")
        text = (child.text or "").strip()
        if text:
            result[tag] = text
    return result


def _candidate_value(candidate: dict[str, str], *keys: str) -> str | None:
    for key in keys:
        value = candidate.get(key)
        if value:
            return value
    return None


def _extract_station_name(candidate: dict[str, str]) -> str | None:
    direct = _candidate_value(candidate, "station", "stationname", "name")
    if direct:
        normalized = _normalize_station_name(direct)
        if normalized:
            return normalized

    for key in ("title", "description", "summary"):
        text = candidate.get(key)
        if not text:
            continue
        normalized = _normalize_station_name(text)
        if normalized:
            return normalized
    return None


def _extract_aqhi_from_text(text: str | None) -> int | None:
    if not text:
        return None
    match = AQHI_REGEX.search(text)
    if match:
        return _to_int(match.group(1))
    plus_match = re.search(r"\b10\+\b", text)
    if plus_match:
        return 10
    return None


def _extract_risk_from_text(text: str | None) -> str | None:
    if not text:
        return None
    match = RISK_REGEX.search(text)
    if match:
        return re.sub(r"^is\s+", "", match.group(1).strip(), flags=re.IGNORECASE).title()
    lowered = text.lower()
    for risk in ["serious", "very high", "high", "moderate", "low"]:
        if risk in lowered:
            return risk.title()
    return None


def _normalize_pollutant_name(raw_key: str) -> str | None:
    key = raw_key.lower()
    if key in {"station", "stationname", "title", "name", "date", "time", "hour"}:
        return None
    normalized = re.sub(r"[^a-z0-9]", "", key)
    mapping = {
        "pm25": "pm25",
        "pm10": "pm10",
        "no2": "no2",
        "o3": "o3",
        "so2": "so2",
        "co": "co",
    }
    return mapping.get(normalized)


def _normalize_station_name(raw: str) -> str | None:
    text = raw.strip()
    if not text:
        return None

    for station in KNOWN_STATIONS:
        if station.lower() in text.lower():
            return station

    text = re.sub(r"\s+aqhi.*$", "", text, flags=re.IGNORECASE).strip()
    text = re.sub(r"\s+air quality.*$", "", text, flags=re.IGNORECASE).strip()
    for station in KNOWN_STATIONS:
        if station.lower() == text.lower():
            return station
    return text if len(text) < 40 else None


def _dedupe_current_rows(rows: list[CurrentAQHIRow]) -> list[CurrentAQHIRow]:
    deduped: dict[str, CurrentAQHIRow] = {}
    for row in rows:
        deduped[row.station_name] = row
    return list(deduped.values())


def _to_int(value: object) -> int | None:
    if value is None:
        return None
    try:
        return int(float(str(value).strip()))
    except (TypeError, ValueError):
        return None


def _to_float(value: object) -> float | None:
    if value is None:
        return None
    raw = str(value).strip()
    if not raw or raw == "N/A":
        return None
    raw = raw.replace(",", "")
    try:
        return float(raw)
    except ValueError:
        return None


def _first_present_numeric(item: dict[str, object], *keys: str) -> float | None:
    for key in keys:
        if key in item:
            value = _to_float(item.get(key))
            if value is not None:
                return value
    return None


def _strip_namespace(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]
