"""Test PersonDetector and ByteTracker on multiple frames."""
import cv2
from pathlib import Path

from pipeline.detectors.person_detector import PersonDetector
from pipeline.trackers.byte_tracker import ByteTracker


# Initialize detector and tracker
detector = PersonDetector()
tracker = ByteTracker(max_age=30, min_hits=3)

# Load video
video_path = Path("data/videos/CAM 1.mp4")
cap = cv2.VideoCapture(str(video_path))

if not cap.isOpened():
    print(f"Error: Could not open video {video_path}")
    exit(1)

# Process first 30 frames
last_frame = None
frame_count = 0

while frame_count < 30:
    ret, frame = cap.read()
    if not ret:
        break

    frame_count += 1
    last_frame = frame.copy()

    # Detect people in frame
    detections = detector.detect(frame)

    # Update tracker
    tracks = tracker.update(detections)

    # Print frame info
    print(f"Frame {frame_count}:")
    if tracks:
        for track in tracks:
            print(f"  Track ID {track.track_id}")
    else:
        print("  (no confirmed tracks)")

    # Draw track IDs and bounding boxes
    h, w = frame.shape[:2]
    for track in tracks:
        x_norm, y_norm, w_norm, h_norm = track.bbox
        x1 = int(x_norm * w)
        y1 = int(y_norm * h)
        x2 = int((x_norm + w_norm) * w)
        y2 = int((y_norm + h_norm) * h)

        # Draw rectangle
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

        # Draw track ID
        cv2.putText(
            frame,
            f"ID: {track.track_id}",
            (x1, y1 - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2,
        )

cap.release()

# Save final frame
if last_frame is not None:
    output_dir = Path("outputs")
    output_dir.mkdir(exist_ok=True)
    cv2.imwrite(str(output_dir / "tracker_test.jpg"), frame)
    print(f"\nOutput saved to outputs/tracker_test.jpg")
