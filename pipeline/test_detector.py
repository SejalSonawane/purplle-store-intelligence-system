"""Test PersonDetector on a single frame from CCTV video."""
import cv2
from pathlib import Path

from pipeline.detectors.person_detector import PersonDetector


# Load first frame from video
video_path = Path("data/videos/CAM 1.mp4")
cap = cv2.VideoCapture(str(video_path))
ret, frame = cap.read()
cap.release()

if not ret:
    print("Error: Could not read frame")
    exit(1)

# Create detector and run inference
detector = PersonDetector()
detections = detector.detect(frame)

# Print results
print(f"Number of detections: {len(detections)}")
for i, det in enumerate(detections):
    print(f"  Detection {i + 1}: confidence={det.confidence:.3f}, bbox={det.bbox}")

# Draw bounding boxes on frame
h, w = frame.shape[:2]
for det in detections:
    x_norm, y_norm, w_norm, h_norm = det.bbox
    x1 = int(x_norm * w)
    y1 = int(y_norm * h)
    x2 = int((x_norm + w_norm) * w)
    y2 = int((y_norm + h_norm) * h)
    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
    cv2.putText(frame, f"{det.confidence:.2f}", (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

# Save output image
output_dir = Path("outputs")
output_dir.mkdir(exist_ok=True)
cv2.imwrite(str(output_dir / "detection_test.jpg"), frame)
print(f"\nOutput saved to outputs/detection_test.jpg")
