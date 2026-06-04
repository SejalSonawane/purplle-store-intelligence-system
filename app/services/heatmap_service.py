"""
Service: HeatmapService

Aggregates bounding-box centroid positions into a spatial density grid.
"""
from app.db.session import AsyncSession


class HeatmapService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_heatmap(
        self,
        camera_id: str,
        grid_cols: int = 20,
        grid_rows: int = 20,
        window_minutes: int = 60,
    ):
        """Build a density grid for the requested camera and time window."""
        ...
