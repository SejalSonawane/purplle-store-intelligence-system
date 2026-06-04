"""
Service: AnomalyService

Evaluates detection events against configurable rules and persists anomalies.
"""
from app.db.session import AsyncSession


class AnomalyService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def evaluate(self, camera_id: str):
        """Run all anomaly rules for the given camera and persist findings."""
        ...

    async def list_anomalies(self, camera_id: str = None, resolved: bool = None):
        """Query persisted anomaly log with optional filters."""
        ...

    async def get_anomaly(self, anomaly_id: int):
        """Retrieve a single anomaly record by primary key."""
        ...
