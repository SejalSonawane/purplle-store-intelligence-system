"""
ORM model: TrackSession

Represents the lifecycle of a single person track across one or more zones.

Columns:
  id            — auto-increment primary key
  track_id      — unique track identifier (from the tracker)
  entry_camera  — first camera that detected this track
  exit_camera   — last camera that saw this track (nullable until exit)
  entry_time    — UTC timestamp of first detection
  exit_time     — UTC timestamp of last detection (nullable)
  dwell_seconds — total dwell time in seconds (computed on exit)
  zones_visited — JSON array of zone names visited in order
"""
from sqlalchemy import Column, DateTime, Float, Integer, String, Text
from sqlalchemy.sql import func

from app.db.base import Base


class TrackSession(Base):
    __tablename__ = "track_sessions"

    id = Column(Integer, primary_key=True, index=True)
    track_id = Column(String(64), nullable=False, unique=True, index=True)
    entry_camera = Column(String(10), nullable=True)
    exit_camera = Column(String(10), nullable=True)
    entry_time = Column(DateTime(timezone=True), server_default=func.now())
    exit_time = Column(DateTime(timezone=True), nullable=True)
    dwell_seconds = Column(Float, nullable=True)
    zones_visited = Column(Text, nullable=True)  # JSON array string
