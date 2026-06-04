"""
Pydantic schemas for funnel API responses.
"""
from __future__ import annotations

from datetime import datetime
from typing import List

from pydantic import BaseModel


class FunnelStage(BaseModel):
    stage: int
    zone: str
    camera_id: str
    visitors: int
    drop_off_pct: float


class FunnelResponse(BaseModel):
    period_start: datetime
    period_end: datetime
    stages: List[FunnelStage]


class ZoneTransition(BaseModel):
    from_zone: str
    to_zone: str
    count: int


class JourneyFunnelResponse(BaseModel):
    entered: int
    visited_skincare: int
    visited_makeup: int
    reached_billing: int
    conversion_rate: float
