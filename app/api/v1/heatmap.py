"""
Router: GET /api/v1/heatmap — spatial density heatmap data.

Returns grid-level density scores derived from bounding-box centroids
aggregated over a requested time window.  Consumers render the data
client-side (e.g. Leaflet / D3 / Plotly heatmap layer).
"""
from fastapi import APIRouter

router = APIRouter(prefix="/heatmap", tags=["heatmap"])


@router.get("/{camera_id}")
async def get_heatmap(camera_id: str):
    """Return heatmap grid data for a specific camera zone."""
    ...
