"""
BaseTracker — abstract interface all multi-object trackers must implement.
"""
from abc import ABC, abstractmethod
from typing import List

from pipeline.detectors.base import Detection


class Track:
    """Represents the current state of a tracked object."""

    def __init__(self, track_id: str, bbox, confidence: float) -> None:
        self.track_id = track_id
        self.bbox = bbox
        self.confidence = confidence


class BaseTracker(ABC):
    """Abstract base class for multi-object trackers."""

    @abstractmethod
    def update(self, detections: List[Detection]) -> List[Track]:
        """Update the tracker with new detections and return active tracks."""
        ...
