"""
Pydantic schemas for detection event ingestion and responses.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class BoundingBox(BaseModel):
    x: float = Field(..., ge=0.0, le=1.0, description="Top-left x, normalised 0-1")
    y: float = Field(..., ge=0.0, le=1.0, description="Top-left y, normalised 0-1")
    w: float = Field(..., ge=0.0, le=1.0, description="Width, normalised 0-1")
    h: float = Field(..., ge=0.0, le=1.0, description="Height, normalised 0-1")


class EventCreate(BaseModel):
    camera_id: str = Field(..., description="Source camera identifier, e.g. CAM1")
    track_id: Optional[str] = Field(None, description="Tracker-assigned unique ID")
    event_type: str = Field(..., description="enter | exit | dwell | detection")
    timestamp: Optional[datetime] = Field(None, description="UTC timestamp; defaults to now")
    bbox: Optional[BoundingBox] = None
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    meta: Optional[dict] = None


class EventResponse(BaseModel):
    id: int
    camera_id: str
    track_id: Optional[str]
    event_type: str
    zone: str
    timestamp: datetime
    confidence: Optional[float]

    class Config:
        from_attributes = True
