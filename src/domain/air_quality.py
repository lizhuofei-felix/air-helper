from __future__ import annotations

from pydantic import BaseModel, Field


class AirQualitySnapshot(BaseModel):
    station_name: str
    current_aqhi: int | None = None
    risk_level: str | None = None
    aqhi_trend: str | None = None
    pollutant_summary: dict[str, float | None] = Field(default_factory=dict)
    source_timestamp: str | None = None
