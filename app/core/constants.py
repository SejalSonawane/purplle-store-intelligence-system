"""
Project-wide constants — camera IDs, zone names, event types, anomaly codes.
"""

# --- Camera identifiers -------------------------------------------------------
CAMERA_IDS = ["CAM1", "CAM2", "CAM3", "CAM4", "CAM5"]

CAMERA_ZONE_MAP = {
    "CAM1": "skincare",
    "CAM2": "makeup",
    "CAM3": "entrance",
    "CAM4": "staff_room",
    "CAM5": "billing",
}

# --- Event types --------------------------------------------------------------
class EventType:
    ENTER = "enter"
    EXIT = "exit"
    DWELL = "dwell"
    DETECTION = "detection"


# --- Anomaly codes ------------------------------------------------------------
class AnomalyCode:
    LOITERING = "loitering"
    OVERCROWDING = "overcrowding"
    STAFF_ABSENT = "staff_absent"
    SUSPICIOUS_PATTERN = "suspicious_pattern"
