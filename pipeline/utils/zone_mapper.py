"""
Zone geometry utilities.

Maps bounding-box centroids to named zones within a camera frame.
"""
from app.core.constants import CAMERA_ZONE_MAP


def centroid(bbox) -> tuple:
    """Return (cx, cy) from a (x, y, w, h) bounding box.

    Args:
        bbox: Tuple of (x, y, w, h) where:
            - x, y: top-left corner (normalized 0-1)
            - w, h: width and height (normalized 0-1)

    Returns:
        Tuple of (cx, cy) representing center point (normalized 0-1)
    """
    x, y, w, h = bbox
    cx = x + w / 2
    cy = y + h / 2
    return (cx, cy)


def bbox_to_zone(camera_id: str, bbox) -> str:
    """Map a bounding box to a zone name for a given camera.

    Currently maps based on camera_id only.
    In Phase 2, will include fine-grained geometry-based zone detection.

    Args:
        camera_id: Camera identifier (e.g., "CAM1", "CAM2")
        bbox: Tuple of (x, y, w, h) bounding box (unused in Phase 1)

    Returns:
        Zone name (e.g., "skincare", "makeup", "entrance", "staff_room", "billing")
    """
    return CAMERA_ZONE_MAP.get(camera_id, "unknown")
