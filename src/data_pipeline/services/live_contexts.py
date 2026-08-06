from __future__ import annotations

import logging

from src.data_pipeline.normalizers.merged_context import merge_station_context
from src.data_pipeline.normalizers.station_model import derive_trend, normalize_air_quality
from src.data_pipeline.normalizers.weather_model import normalize_weather
from src.data_pipeline.parsers.hk_data import (
    extract_citywide_rainfall,
    extract_citywide_humidity,
    extract_citywide_temperature,
    extract_rainfall_map_from_current_weather,
    parse_aqhi_history_feed,
    parse_current_aqhi_feed,
    parse_current_weather_feed,
    parse_humidity_feed,
    parse_pollutants_feed,
    parse_rainfall_feed,
    parse_temperature_feed,
    parse_wind_feed,
)
from src.data_pipeline.services.refresh_data import RefreshBundle, refresh_all_sources
from src.domain.advisory import StationContext


logger = logging.getLogger(__name__)

STATION_WEATHER_ALIASES: dict[str, dict[str, list[str]]] = {
    "Central/Western": {
        "rainfall": [
            "Central & Western District",
            "Central and Western District",
            "Hong Kong Observatory",
            "The Peak",
            "Magazine Gap",
        ],
        "regional": ["Hong Kong Observatory", "Hong Kong Park", "The Peak", "Central Pier"],
    },
    "Eastern": {
        "rainfall": ["Eastern District", "Shau Kei Wan"],
        "regional": ["Shau Kei Wan", "Sai Wan Ho", "Hong Kong Park"],
    },
    "Southern": {
        "rainfall": ["Southern District", "Wong Chuk Hang", "Stanley"],
        "regional": ["Wong Chuk Hang", "Stanley", "Aberdeen"],
    },
    "Kwun Tong": {
        "rainfall": ["Kwun Tong", "Tseung Kwan O"],
        "regional": ["Kwun Tong", "Tseung Kwan O", "Sai Kung"],
    },
    "Sham Shui Po": {
        "rainfall": ["Sham Shui Po"],
        "regional": ["Sham Shui Po", "Cheung Sha Wan", "King's Park"],
    },
    "Kwai Chung": {
        "rainfall": ["Kwai Tsing", "Cheung Ching", "Tsuen Wan Ho Koon"],
        "regional": ["Kwai Chung", "Tsuen Wan Ho Koon", "Tsing Yi"],
    },
    "Tsuen Wan": {
        "rainfall": ["Tsuen Wan", "Tsuen Wan Ho Koon"],
        "regional": ["Tsuen Wan Ho Koon", "Tsuen Wan Shing Mun Valley", "Tsing Yi"],
    },
    "Tung Chung": {
        "rainfall": ["Islands District", "Hong Kong International Airport", "Ngong Ping"],
        "regional": ["Tung Chung", "Chek Lap Kok", "Lau Fau Shan"],
    },
    "Tap Mun": {
        "rainfall": ["Sai Kung", "Pak Tam Chung", "Kau Sai Chau", "Waglan Island"],
        "regional": ["Tap Mun", "Sai Kung", "Waglan Island"],
    },
    "Yuen Long": {
        "rainfall": ["Yuen Long", "Lau Fau Shan", "Wetland Park", "Shui Pin Wai", "Shek Kong"],
        "regional": ["Yuen Long Park", "Lau Fau Shan", "Sheung Shui"],
    },
    "Tuen Mun": {
        "rainfall": ["Tuen Mun"],
        "regional": ["Tuen Mun", "Lau Fau Shan", "Tsing Yi"],
    },
    "Tai Po": {
        "rainfall": ["Tai Po", "Tai Mei Tuk", "Tai Po Market"],
        "regional": ["Tai Po", "Tai Mei Tuk", "Sha Tin"],
    },
    "Sha Tin": {
        "rainfall": ["Sha Tin"],
        "regional": ["Sha Tin", "Tai Po", "King's Park"],
    },
    "North": {
        "rainfall": ["North District", "Ta Kwu Ling", "Sheung Shui"],
        "regional": ["Sheung Shui", "Ta Kwu Ling", "Sha Tau Kok"],
    },
    "Causeway Bay": {
        "rainfall": ["Wan Chai", "Happy Valley"],
        "regional": ["Happy Valley", "Hong Kong Park", "Shau Kei Wan"],
    },
    "Mong Kok": {
        "rainfall": ["Yau Tsim Mong", "King's Park", "Kai Tak", "Broadcast Drive", "San Po Kong"],
        "regional": ["King's Park", "Happy Valley", "Hong Kong Observatory"],
    },
}


def build_live_station_contexts(bundle: RefreshBundle | None = None) -> list[StationContext]:
    bundle = bundle or refresh_all_sources()
    current_rows = parse_current_aqhi_feed(bundle.current_aqhi) if bundle.current_aqhi else []
    history_rows = parse_aqhi_history_feed(bundle.aqhi_history) if bundle.aqhi_history else []
    pollutant_rows = (
        parse_pollutants_feed(bundle.pollutants_history) if bundle.pollutants_history else []
    )
    current_weather = (
        parse_current_weather_feed(bundle.current_weather) if bundle.current_weather else {}
    )
    rainfall_map: dict[str, float] = {}
    if current_weather:
        rainfall_map.update(extract_rainfall_map_from_current_weather(current_weather))
    if bundle.rainfall:
        rainfall_map.update(parse_rainfall_feed(bundle.rainfall))
    temperature_map = parse_temperature_feed(bundle.temperature) if bundle.temperature else {}
    humidity_map = parse_humidity_feed(bundle.humidity) if bundle.humidity else {}
    wind_map = parse_wind_feed(bundle.wind) if bundle.wind else {}

    history_lookup = {row.station_name: row.aqhi_values for row in history_rows}
    pollutant_lookup = {row.station_name: row.pollutant_summary for row in pollutant_rows}
    default_temperature = extract_citywide_temperature(current_weather)
    default_humidity = extract_citywide_humidity(current_weather)
    default_rainfall = extract_citywide_rainfall(current_weather)
    default_wind = _first_available_wind(wind_map)

    station_names = _initial_station_set(current_rows, history_lookup, pollutant_lookup)
    contexts: list[StationContext] = []

    for station_name in station_names:
        current = next((row for row in current_rows if row.station_name == station_name), None)
        history_values = history_lookup.get(station_name, [])
        trend = derive_trend(history_values)
        pollutant_summary = pollutant_lookup.get(station_name, {})
        rainfall = _first_matching_value(
            rainfall_map,
            STATION_WEATHER_ALIASES.get(station_name, {}).get("rainfall", []),
            default_rainfall,
        )
        regional_aliases = STATION_WEATHER_ALIASES.get(station_name, {}).get("regional", [])
        temperature = _first_matching_value(temperature_map, regional_aliases, default_temperature)
        humidity = _first_matching_value(humidity_map, regional_aliases, default_humidity)
        wind = _first_matching_dict(wind_map, regional_aliases, default_wind)
        current_aqhi = _resolve_current_aqhi(current, history_values)

        air_quality = normalize_air_quality(
            station_name=station_name,
            current_aqhi=current_aqhi,
            risk_level=_resolve_risk_level(current.risk_level if current else None, current_aqhi),
            trend=trend,
            pollutant_summary=pollutant_summary,
            timestamp=current.timestamp if current else None,
        )
        weather = normalize_weather(
            station_name=station_name,
            rainfall_mm=rainfall,
            temperature_c=temperature,
            humidity_pct=humidity,
            wind_speed_kmh=_coerce_float(wind.get("wind_speed_kmh")),
            wind_direction=_coerce_str(wind.get("wind_direction")),
            gust_kmh=_coerce_float(wind.get("gust_kmh")),
            timestamp=_coerce_str(current_weather.get("update_time")),
        )
        contexts.append(merge_station_context(station_name, air_quality, weather))

    logger.info("Built %s live station contexts", len(contexts))
    return contexts


def _initial_station_set(
    current_rows,
    history_lookup: dict[str, list[int]],
    pollutant_lookup: dict[str, dict[str, float | None]],
) -> list[str]:
    preferred = list(STATION_WEATHER_ALIASES.keys())
    available_current = {row.station_name for row in current_rows}
    available_history = {station for station, values in history_lookup.items() if values}
    stations = [
        station
        for station in preferred
        if station in available_current or station in available_history or station in pollutant_lookup
    ]
    if stations:
        return stations
    return preferred


def _first_matching_value(
    values: dict[str, float],
    aliases: list[str],
    default: float | None = None,
) -> float | None:
    normalized = {_normalize_name(key): value for key, value in values.items()}
    for alias in aliases:
        match = normalized.get(_normalize_name(alias))
        if match is not None:
            return match
    return default


def _first_matching_dict(
    values: dict[str, dict[str, float | str | None]],
    aliases: list[str],
    default: dict[str, float | str | None],
) -> dict[str, float | str | None]:
    normalized = {_normalize_name(key): value for key, value in values.items()}
    for alias in aliases:
        match = normalized.get(_normalize_name(alias))
        if match is not None:
            return match
    return default


def _normalize_name(value: str) -> str:
    return "".join(char.lower() for char in value if char.isalnum())


def _coerce_float(value: object) -> float | None:
    if isinstance(value, (int, float)):
        return float(value)
    return None


def _coerce_str(value: object) -> str | None:
    return value if isinstance(value, str) else None


def _resolve_current_aqhi(current, history_values: list[int]) -> int | None:
    if current and current.current_aqhi is not None:
        return current.current_aqhi
    if history_values:
        return history_values[-1]
    return None


def _resolve_risk_level(risk_level: str | None, current_aqhi: int | None) -> str | None:
    if risk_level:
        return risk_level
    if current_aqhi is None:
        return None
    if current_aqhi <= 3:
        return "Low"
    if current_aqhi <= 6:
        return "Moderate"
    if current_aqhi == 7:
        return "High"
    if current_aqhi <= 10:
        return "Very High"
    return "Serious"


def _first_available_wind(
    wind_map: dict[str, dict[str, float | str | None]],
) -> dict[str, float | str | None]:
    for value in wind_map.values():
        if value.get("wind_speed_kmh") is not None or value.get("wind_direction") is not None:
            return value
    return {}
