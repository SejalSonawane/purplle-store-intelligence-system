"""
Router: GET /api/v1/metrics — aggregate store-level metrics.

Metrics exposed:
  - footfall per zone per time window
  - dwell time statistics
  - conversion rate (entrance → billing)
  - zone occupancy over time
"""
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from app.core.constants import EventType
from app.db.session import get_db
from app.models.event import DetectionEvent
from app.schemas.metrics import ConversionResponse, OccupancyResponse, ZonesResponse

router = APIRouter(prefix="/metrics", tags=["metrics"])


class FootfallResponse(BaseModel):
    total_visitors: int


@router.get("/footfall", response_model=FootfallResponse)
async def get_footfall(db: AsyncSession = Depends(get_db)) -> FootfallResponse:
    """Return total visitor footfall count (all 'enter' events).

    Queries the detection_events table and counts all events where
    event_type = 'enter', representing total store visits.

    Args:
        db: Database session (injected).

    Returns:
        FootfallResponse with total_visitors count.

    Raises:
        500: Database query failure.
    """
    try:
        stmt = select(func.count(DetectionEvent.id)).where(
            DetectionEvent.event_type == EventType.ENTER
        )
        result = await db.execute(stmt)
        count = result.scalar() or 0
        return FootfallResponse(total_visitors=count)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch footfall metrics",
        )


@router.get("/dwell")
async def get_dwell_time(db: AsyncSession = Depends(get_db)) -> dict[str, float]:
    """Return average dwell duration in seconds per zone.

    Uses DWELL events paired with the most recent preceding ENTER for the
    same track_id and zone. Duration = dwell.timestamp - enter.timestamp.

    Args:
        db: Database session (injected).

    Returns:
        Dict mapping zone name to average dwell seconds, e.g.
        ``{"skincare": 12.5, "makeup": 8.2}``.

    Raises:
        500: Database query failure.
    """
    try:
        enter_stmt = (
            select(DetectionEvent.track_id, DetectionEvent.zone, DetectionEvent.timestamp)
            .where(
                DetectionEvent.event_type == EventType.ENTER,
                DetectionEvent.track_id.isnot(None),
            )
            .order_by(DetectionEvent.timestamp)
        )
        enter_rows = (await db.execute(enter_stmt)).all()

        # Index ENTER timestamps by (track_id, zone) for pairing with DWELL rows.
        enters_by_visit: dict[tuple[str, str], list] = defaultdict(list)
        for track_id, zone, timestamp in enter_rows:
            enters_by_visit[(track_id, zone)].append(timestamp)

        dwell_stmt = select(
            DetectionEvent.track_id,
            DetectionEvent.zone,
            DetectionEvent.timestamp,
        ).where(
            DetectionEvent.event_type == EventType.DWELL,
            DetectionEvent.track_id.isnot(None),
        )
        dwell_rows = (await db.execute(dwell_stmt)).all()

        durations_by_zone: dict[str, list[float]] = defaultdict(list)
        for track_id, zone, dwell_ts in dwell_rows:
            enter_times = enters_by_visit.get((track_id, zone), [])
            prior_enters = [ts for ts in enter_times if ts <= dwell_ts]
            if not prior_enters:
                continue

            enter_ts = max(prior_enters)
            duration_seconds = (dwell_ts - enter_ts).total_seconds()
            if duration_seconds >= 0:
                durations_by_zone[zone].append(duration_seconds)

        return {
            zone: round(sum(values) / len(values), 1)
            for zone, values in durations_by_zone.items()
            if values
        }
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch dwell metrics",
        )


@router.get("/conversion", response_model=ConversionResponse)
async def get_conversion_rate(db: AsyncSession = Depends(get_db)) -> ConversionResponse:
    """Return conversion rate (total_visitors → purchasers).

    Conversion Rate = (Purchasers ÷ Total Visitors) × 100

    Definitions:
      - Total Visitors: Count of 'enter' events
      - Purchasers: Count of events at CAM5 (billing counter)

    Args:
        db: Database session (injected).

    Returns:
        ConversionResponse with visitor count, purchaser count, and conversion rate %.

    Raises:
        500: Database query failure.
    """
    try:
        # Count total visitors (enter events)
        visitors_stmt = select(func.count(DetectionEvent.id)).where(
            DetectionEvent.event_type == EventType.ENTER
        )
        visitors_result = await db.execute(visitors_stmt)
        total_visitors = visitors_result.scalar() or 0

        # Count purchasers (events at billing counter CAM5)
        purchasers_stmt = select(func.count(DetectionEvent.id)).where(
            DetectionEvent.camera_id == "CAM5"
        )
        purchasers_result = await db.execute(purchasers_stmt)
        purchasers = purchasers_result.scalar() or 0

        # Calculate conversion rate, handle divide-by-zero
        conversion_rate = (
            (purchasers / total_visitors * 100) if total_visitors > 0 else 0.0
        )

        return ConversionResponse(
            total_visitors=total_visitors,
            purchasers=purchasers,
            conversion_rate=conversion_rate,
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch conversion metrics",
        )


@router.get("/occupancy", response_model=OccupancyResponse)
async def get_occupancy(db: AsyncSession = Depends(get_db)) -> OccupancyResponse:
    """Return current occupancy by zone.

    Groups all detection events by zone and counts records,
    representing the current number of people in each zone.

    Args:
        db: Database session (injected).

    Returns:
        OccupancyResponse with zone occupancy counts.

    Raises:
        500: Database query failure.
    """
    try:
        stmt = (
            select(
                DetectionEvent.zone,
                func.sum(
                    case(
                        (DetectionEvent.event_type == EventType.ENTER, 1),
                        (DetectionEvent.event_type == EventType.EXIT, -1),
                        else_=0,
                    )
                ),
            )
            .group_by(DetectionEvent.zone)
        )
        result = await db.execute(stmt)
        rows = result.all()

        zones_occupancy = {zone: max(int(count or 0), 0) for zone, count in rows}

        return OccupancyResponse(zones=zones_occupancy)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch occupancy metrics",
        )


@router.get("/zones", response_model=ZonesResponse)
async def get_zones(db: AsyncSession = Depends(get_db)) -> ZonesResponse:
    """Return total event count per zone.

    Groups all detection events by zone and counts total records,
    representing the cumulative number of detection events per zone.

    Args:
        db: Database session (injected).

    Returns:
        ZonesResponse with total event counts per zone.

    Raises:
        500: Database query failure.
    """
    try:
        stmt = (
            select(DetectionEvent.zone, func.count(DetectionEvent.id))
            .group_by(DetectionEvent.zone)
        )
        result = await db.execute(stmt)
        rows = result.all()

        zones_events = {zone: count for zone, count in rows}

        return ZonesResponse(zones=zones_events)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch zones metrics",
        )
