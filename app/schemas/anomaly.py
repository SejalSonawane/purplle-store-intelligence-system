"""
Pydantic schemas for anomaly API responses.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class AnomalyResponse(BaseModel):
    id: int
    camera_id: str
    anomaly_code: str
    severity: str
    description: Optional[str]
    detected_at: datetime
    resolved_at: Optional[datetime]

    class Config:
        from_attributes = True
