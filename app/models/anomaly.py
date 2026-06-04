"""
ORM model: AnomalyLog

Persists flagged anomaly events produced by the anomaly detection service.

Columns:
  id            — auto-increment primary key
  camera_id     — camera that triggered the anomaly
  anomaly_code  — anomaly type identifier (see constants.AnomalyCode)
  severity      — low | medium | high | critical
  description   — human-readable description
  detected_at   — UTC timestamp of detection
  resolved_at   — UTC timestamp when anomaly was cleared (nullable)
  meta          — JSON blob for raw evidence / context
"""
from sqlalchemy import Column, DateTime, Integer, String, Text
from sqlalchemy.sql import func

from app.db.base import Base


class AnomalyLog(Base):
    __tablename__ = "anomaly_logs"

    id = Column(Integer, primary_key=True, index=True)
    camera_id = Column(String(10), nullable=False, index=True)
    anomaly_code = Column(String(50), nullable=False, index=True)
    severity = Column(String(10), nullable=False, default="medium")
    description = Column(Text, nullable=True)
    detected_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    meta = Column(Text, nullable=True)  # JSON string
