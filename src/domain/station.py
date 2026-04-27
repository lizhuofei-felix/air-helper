from __future__ import annotations

from pydantic import BaseModel


class MonitoringStation(BaseModel):
    name: str
    district: str | None = None
    roadside: bool = False
