"""
Custom exception classes for the Store Intelligence System.
"""


class StoreIntelligenceError(Exception):
    """Base exception."""


class CameraNotFoundError(StoreIntelligenceError):
    """Raised when an unknown camera_id is referenced."""


class EventValidationError(StoreIntelligenceError):
    """Raised when an ingested event fails validation."""


class AnomalyDetectionError(StoreIntelligenceError):
    """Raised when anomaly detection encounters an unrecoverable error."""
