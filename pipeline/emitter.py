"""
EventEmitter

Converts pipeline detections into structured EventCreate payloads and
forwards them to the FastAPI ingestion endpoint or directly to the
EventService.
"""
from datetime import datetime, timezone

from app.schemas.event import BoundingBox, EventCreate


CAMERA_ZONE_MAP = {
    "CAM1": "skincare",
    "CAM2": "makeup",
    "CAM3": "entrance",
    "CAM4": "staff_room",
    "CAM5": "billing",
}


class EventEmitter:
    """Translates raw detections into API-compatible events."""

    async def emit(
        self, camera_id: str, track_id: str, event_type: str, bbox, confidence: float
    ) -> EventCreate:
        """Build and dispatch an EventCreate payload.

        Args:
            camera_id: Camera identifier (e.g., "CAM1")
            track_id: Tracker-assigned unique ID
            event_type: Type of event (enter, exit, dwell, detection)
            bbox: Tuple of (x, y, w, h) normalized coordinates
            confidence: Detection confidence 0.0-1.0

        Returns:
            EventCreate object with all fields populated
        """
        x, y, w, h = bbox
        bbox_obj = BoundingBox(x=x, y=y, w=w, h=h)

        zone = CAMERA_ZONE_MAP.get(camera_id)
        meta = {"zone": zone} if zone else None

        event = EventCreate(
            camera_id=camera_id,
            track_id=track_id,
            event_type=event_type,
            timestamp=datetime.now(timezone.utc),
            bbox=bbox_obj,
            confidence=confidence,
            meta=meta,
        )

        return event
