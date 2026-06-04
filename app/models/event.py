"""
ORM model: DetectionEvent

Represents a single detection emitted by the CV pipeline for one camera frame.

Columns:
  id            — auto-increment primary key
  camera_id     — source camera (CAM1-CAM5)
  track_id      — unique person/object track identifier
  event_type    — enter | exit | dwell | detection
  zone          — mapped zone name (derived from camera_id)
  timestamp     — UTC ISO-8601 timestamp of the event
  bbox_x        — bounding-box top-left x (normalised 0-1)
  bbox_y        — bounding-box top-left y (normalised 0-1)
  bbox_w        — bounding-box width (normalised 0-1)
  bbox_h        — bounding-box height (normalised 0-1)
  confidence    — detection confidence score (0.0 – 1.0)
  meta          — JSON blob for extra pipeline metadata
"""
from sqlalchemy import Column, DateTime, Float, Integer, String, Text
from sqlalchemy.sql import func

from app.db.base import Base


class DetectionEvent(Base):
    __tablename__ = "detection_events"

    id = Column(Integer, primary_key=True, index=True)
    camera_id = Column(String(10), nullable=False, index=True)
    track_id = Column(String(64), nullable=True, index=True)
    event_type = Column(String(20), nullable=False)
    zone = Column(String(50), nullable=False)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    bbox_x = Column(Float, nullable=True)
    bbox_y = Column(Float, nullable=True)
    bbox_w = Column(Float, nullable=True)
    bbox_h = Column(Float, nullable=True)
    confidence = Column(Float, nullable=True)
    meta = Column(Text, nullable=True)  # JSON string
