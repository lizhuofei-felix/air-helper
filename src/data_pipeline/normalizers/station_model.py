from __future__ import annotations

from collections.abc import Iterable

from src.domain.air_quality import AirQualitySnapshot


def normalize_air_quality(
    station_name: str,
    current_aqhi: int | None,
    risk_level: str | None,
    trend: str | None,
    pollutant_summary: dict[str, float | None],
    timestamp: str | None = None,
) -> AirQualitySnapshot:
    return AirQualitySnapshot(
        station_name=station_name,
        current_aqhi=current_aqhi,
        risk_level=risk_level,
        aqhi_trend=trend,
        pollutant_summary=pollutant_summary,
        source_timestamp=timestamp,
    )


def derive_trend(series: Iterable[int]) -> str:
    values = [value for value in series if value is not None]
    if len(values) < 2:
        return "stable"
    if values[-1] > values[0]:
        return "worsening"
    if values[-1] < values[0]:
        return "improving"
    return "stable"
