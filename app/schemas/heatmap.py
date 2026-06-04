"""
Pydantic schemas for heatmap API responses.
"""
from __future__ import annotations

from typing import List

from pydantic import BaseModel


class HeatmapCell(BaseModel):
    grid_x: int
    grid_y: int
    density: float  # normalised 0.0 – 1.0


class HeatmapResponse(BaseModel):
    camera_id: str
    zone: str
    grid_cols: int
    grid_rows: int
    cells: List[HeatmapCell]
