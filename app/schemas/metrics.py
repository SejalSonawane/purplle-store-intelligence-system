"""
Pydantic schemas for metrics API responses.
"""
from __future__ import annotations

from datetime import datetime
from typing import Dict, List

from pydantic import BaseModel


class FootfallBucket(BaseModel):
    zone: str
    bucket_start: datetime
    bucket_end: datetime
    count: int


class DwellStats(BaseModel):
    zone: str
    avg_seconds: float
    median_seconds: float
    p95_seconds: float
    sample_size: int


class ConversionRate(BaseModel):
    period_start: datetime
    period_end: datetime
    total_entries: int
    reached_billing: int
    rate_pct: float


class OccupancyPoint(BaseModel):
    zone: str
    timestamp: datetime
    count: int


class ConversionResponse(BaseModel):
    total_visitors: int
    purchasers: int
    conversion_rate: float


class OccupancyResponse(BaseModel):
    zones: Dict[str, int]


class ZonesResponse(BaseModel):
    zones: Dict[str, int]
