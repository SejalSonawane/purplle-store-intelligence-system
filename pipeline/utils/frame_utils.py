"""
Frame pre-processing utilities.

Resize, normalise, and convert frames before passing to detectors.
"""


def resize_frame(frame, target_width: int = 640, target_height: int = 640):
    """Resize frame to target dimensions preserving aspect ratio."""
    ...


def normalise_frame(frame):
    """Normalise pixel values to [0, 1] float32."""
    ...


def bgr_to_rgb(frame):
    """Convert OpenCV BGR frame to RGB."""
    ...
