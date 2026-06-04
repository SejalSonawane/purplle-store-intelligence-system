"""
PersonDetector — detects people in a camera frame.

Wraps a YOLO-family model (configurable) and returns bounding boxes
for the 'person' class only.
"""
from typing import List

import cv2
from ultralytics import YOLO

from pipeline.detectors.base import BaseDetector, Detection


class PersonDetector(BaseDetector):
    """Detects persons using a YOLO-style object detection model."""

    PERSON_CLASS_ID = 0

    def __init__(self, model_name: str = "yolov8n", confidence_threshold: float = 0.5) -> None:
        self.model_name = model_name
        self.confidence_threshold = confidence_threshold
        self.model = None
        self.load_model()

    def load_model(self) -> None:
        """Load YOLO model weights."""
        self.model = YOLO(f"{self.model_name}.pt")

    def detect(self, frame) -> List[Detection]:
        """Return person detections for the given frame."""
        if self.model is None:
            return []

        results = self.model(frame, conf=self.confidence_threshold, verbose=False)
        detections = []

        for result in results:
            for box in result.boxes:
                if int(box.cls[0]) == self.PERSON_CLASS_ID:
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    confidence = float(box.conf[0])

                    # Normalize coordinates to 0-1 range
                    h, w = frame.shape[:2]
                    bbox = (x1 / w, y1 / h, (x2 - x1) / w, (y2 - y1) / h)

                    detection = Detection(
                        bbox=bbox,
                        confidence=confidence,
                        class_id=self.PERSON_CLASS_ID,
                        class_name="person",
                    )
                    detections.append(detection)

        return detections
