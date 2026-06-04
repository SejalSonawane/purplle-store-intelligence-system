"""
Service: EventService

Handles validation, zone-mapping, and persistence of ingested detection events.
"""
import json

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import DetectionEvent
from app.schemas.event import EventCreate
from pipeline.emitter import CAMERA_ZONE_MAP


class EventService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def ingest(self, payload: EventCreate) -> DetectionEvent:
        """Validate, enrich, and persist a detection event.

        Args:
            payload: EventCreate schema with detection data

        Returns:
            Saved DetectionEvent ORM object
        """
        zone = CAMERA_ZONE_MAP.get(payload.camera_id, "unknown")

        bbox_x = payload.bbox.x if payload.bbox else None
        bbox_y = payload.bbox.y if payload.bbox else None
        bbox_w = payload.bbox.w if payload.bbox else None
        bbox_h = payload.bbox.h if payload.bbox else None

        meta_str = json.dumps(payload.meta) if payload.meta else None

        event = DetectionEvent(
            camera_id=payload.camera_id,
            track_id=payload.track_id,
            event_type=payload.event_type,
            zone=zone,
            timestamp=payload.timestamp,
            bbox_x=bbox_x,
            bbox_y=bbox_y,
            bbox_w=bbox_w,
            bbox_h=bbox_h,
            confidence=payload.confidence,
            meta=meta_str,
        )

        self.db.add(event)
        await self.db.commit()
        await self.db.refresh(event)

        return event
