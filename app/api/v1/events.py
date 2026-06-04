"""
Router: POST /api/v1/events — ingest raw camera events.
"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import CAMERA_ZONE_MAP, EventType
from app.db.session import get_db
from app.models.event import DetectionEvent
from app.schemas.event import EventCreate, EventResponse

router = APIRouter(prefix="/events", tags=["events"])


@router.post("/", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def ingest_event(
    event: EventCreate,
    db: AsyncSession = Depends(get_db),
) -> EventResponse:
    """Receive a detection event from a camera and persist it.

    Validates the event, maps camera to zone, and stores in database.

    Args:
        event: Detection event from CV pipeline.
        db: Database session (injected).

    Returns:
        EventResponse with persisted event details.

    Raises:
        400: Invalid camera_id or event_type.
        500: Database persistence failure.
    """
    # Validate camera_id
    if event.camera_id not in CAMERA_ZONE_MAP:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown camera_id: {event.camera_id}. Valid: {list(CAMERA_ZONE_MAP.keys())}",
        )

    # Validate event_type
    valid_event_types = [EventType.ENTER, EventType.EXIT, EventType.DWELL, EventType.DETECTION]
    if event.event_type not in valid_event_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid event_type: {event.event_type}. Valid: {valid_event_types}",
        )

    # Map camera to zone
    zone = CAMERA_ZONE_MAP[event.camera_id]

    # Use server time if timestamp not provided
    timestamp = event.timestamp or datetime.utcnow()

    # Create ORM model from request
    db_event = DetectionEvent(
        camera_id=event.camera_id,
        track_id=event.track_id,
        event_type=event.event_type,
        zone=zone,
        timestamp=timestamp,
        bbox_x=event.bbox.x if event.bbox else None,
        bbox_y=event.bbox.y if event.bbox else None,
        bbox_w=event.bbox.w if event.bbox else None,
        bbox_h=event.bbox.h if event.bbox else None,
        confidence=event.confidence,
        meta=event.meta,
    )

    try:
        db.add(db_event)
        await db.commit()
        await db.refresh(db_event)
        return EventResponse.from_orm(db_event)
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to persist event to database",
        )
