"""
Router: GET /api/v1/funnel — customer journey funnel analysis.

Funnel stages (camera-based):
  CAM3 (Entrance) → CAM1 (Skincare) | CAM2 (Makeup) → CAM5 (Billing)

Endpoints:
  - overall funnel drop-off rates
  - per-zone entry/exit transitions
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import EventType
from app.db.session import get_db
from app.models.event import DetectionEvent
from app.schemas.funnel import JourneyFunnelResponse

router = APIRouter(prefix="/funnel", tags=["funnel"])


@router.get("/", response_model=JourneyFunnelResponse)
async def get_funnel(db: AsyncSession = Depends(get_db)) -> JourneyFunnelResponse:
    """Return customer journey funnel metrics.

    Tracks visitor progression through store zones:
    Entrance → Skincare | Makeup → Billing Counter

    Args:
        db: Database session (injected).

    Returns:
        JourneyFunnelResponse with funnel stage counts and conversion rate.

    Raises:
        500: Database query failure.
    """
    try:
        # Count unique visitors who entered (one per track_id, not per event row)
        entered_stmt = select(func.count(func.distinct(DetectionEvent.track_id))).where(
            DetectionEvent.event_type == EventType.ENTER,
            DetectionEvent.track_id.isnot(None),
        )
        entered_result = await db.execute(entered_stmt)
        entered = entered_result.scalar() or 0

        # Count unique visitors who visited skincare (any event type in zone)
        skincare_stmt = select(func.count(func.distinct(DetectionEvent.track_id))).where(
            DetectionEvent.zone == "skincare",
            DetectionEvent.track_id.isnot(None),
        )
        skincare_result = await db.execute(skincare_stmt)
        visited_skincare = skincare_result.scalar() or 0

        # Count unique visitors who visited makeup
        makeup_stmt = select(func.count(func.distinct(DetectionEvent.track_id))).where(
            DetectionEvent.zone == "makeup",
            DetectionEvent.track_id.isnot(None),
        )
        makeup_result = await db.execute(makeup_stmt)
        visited_makeup = makeup_result.scalar() or 0

        # Count unique visitors who reached billing
        billing_stmt = select(func.count(func.distinct(DetectionEvent.track_id))).where(
            DetectionEvent.zone == "billing",
            DetectionEvent.track_id.isnot(None),
        )
        billing_result = await db.execute(billing_stmt)
        reached_billing = billing_result.scalar() or 0

        # Calculate conversion rate, handle divide-by-zero
        conversion_rate = (
            (reached_billing / entered * 100) if entered > 0 else 0.0
        )

        return JourneyFunnelResponse(
            entered=entered,
            visited_skincare=visited_skincare,
            visited_makeup=visited_makeup,
            reached_billing=reached_billing,
            conversion_rate=conversion_rate,
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch funnel metrics",
        )


@router.get("/transitions")
async def get_transitions(db: AsyncSession = Depends(get_db)) -> dict:
    """Return zone-to-zone transition counts derived from visitor journeys.

    Builds one ordered path per track_id from ENTER events, collapses
    consecutive duplicate zones, then counts adjacent zone pairs across
    all visitors (e.g. ``entrance->skincare``).

    Args:
        db: Database session (injected).

    Returns:
        Dict mapping transition keys (``from->to``) to visitor counts.

    Raises:
        500: Database query failure.
    """
    try:
        # Step 1: Load ENTER events only — each marks a zone entry for a visitor.
        stmt = (
            select(DetectionEvent.track_id, DetectionEvent.zone)
            .where(
                DetectionEvent.event_type == EventType.ENTER,
                DetectionEvent.track_id.isnot(None),
            )
            .order_by(DetectionEvent.track_id, DetectionEvent.timestamp)
        )
        result = await db.execute(stmt)
        rows = result.fetchall()

        # Step 2: Group rows by track_id; SQL order preserves chronological zone visits.
        journeys: dict[str, list[str]] = {}
        for track_id, zone in rows:
            journeys.setdefault(track_id, []).append(zone)

        # Step 3–4: Collapse consecutive duplicates, then emit adjacent-pair transitions.
        transition_counts: dict[str, int] = {}
        for zones in journeys.values():
            collapsed: list[str] = []
            for zone in zones:
                if not collapsed or collapsed[-1] != zone:
                    collapsed.append(zone)

            for i in range(len(collapsed) - 1):
                key = f"{collapsed[i]}->{collapsed[i + 1]}"
                transition_counts[key] = transition_counts.get(key, 0) + 1

        return transition_counts
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch transition metrics",
        )
