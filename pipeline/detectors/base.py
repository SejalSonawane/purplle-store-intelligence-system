"""
BaseDetector — abstract interface all detectors must implement.
"""
from abc import ABC, abstractmethod
from typing import List


class Detection:
    """Lightweight data class for a single object detection result."""

    def __init__(self, bbox, confidence: float, class_id: int, class_name: str) -> None:
        self.bbox = bbox                  # (x, y, w, h) normalised
        self.confidence = confidence
        self.class_id = class_id
        self.class_name = class_name


class BaseDetector(ABC):
    """Abstract base class for all object detectors."""

    @abstractmethod
    def detect(self, frame) -> List[Detection]:
        """Run inference on a single frame and return detections."""
        ...

    @abstractmethod
    def load_model(self) -> None:
        """Load model weights into memory."""
        ...
