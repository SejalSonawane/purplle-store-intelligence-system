"""
Service: MetricsService

Computes aggregate store metrics from persisted detection events.
"""
from app.db.session import AsyncSession


class MetricsService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_footfall(self, zone: str = None, window_minutes: int = 60):
        """Compute footfall counts per zone per time bucket."""
        ...

    async def get_dwell_time(self, zone: str = None):
        """Compute dwell-time statistics per zone."""
        ...

    async def get_conversion_rate(self, window_minutes: int = 1440):
        """Compute entrance-to-billing conversion rate."""
        ...

    async def get_occupancy(self, zone: str = None):
        """Return current and historical occupancy per zone."""
        ...
