"""
Service: FunnelService

Constructs customer journey funnels from track session data.

Default funnel:
  Stage 1 — CAM3 Entrance
  Stage 2 — CAM1 Skincare  |  CAM2 Makeup
  Stage 3 — CAM5 Billing
"""
from app.db.session import AsyncSession


class FunnelService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_funnel(self, window_minutes: int = 1440):
        """Calculate stage-level visitor counts and drop-off rates."""
        ...

    async def get_transitions(self):
        """Count zone-to-zone movement transitions."""
        ...
