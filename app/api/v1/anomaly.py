"""
Router: GET /api/v1/anomaly — detected behavioural anomalies.

Anomaly types tracked:
  - Loitering (dwell time > threshold)
  - Overcrowding (zone count > capacity)
  - Unattended items / staff absence (CAM4 staff room)
  - Suspicious movement patterns
"""
from fastapi import APIRouter

router = APIRouter(prefix="/anomaly", tags=["anomaly"])


@router.get("/")
async def list_anomalies():
    """Return all logged anomaly events with severity and context."""
    ...


@router.get("/{anomaly_id}")
async def get_anomaly(anomaly_id: int):
    """Return detail for a single anomaly event."""
    ...
