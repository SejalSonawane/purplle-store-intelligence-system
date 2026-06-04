"""
PipelineRunner

Orchestrates frame ingestion → detection → tracking → event emission
for one or more camera streams.

Usage:
    runner = PipelineRunner(config)
    await runner.start()
"""
import cv2
from pathlib import Path

from app.db.session import AsyncSessionLocal
from app.services.event_service import EventService
from pipeline.detectors.person_detector import PersonDetector
from pipeline.trackers.byte_tracker import ByteTracker
from pipeline.emitter import EventEmitter
from pipeline.utils.zone_mapper import bbox_to_zone


class PipelineRunner:
    """Top-level orchestrator for the CV detection pipeline."""

    def __init__(self, config: dict) -> None:
        """Initialize pipeline runner.

        Args:
            config: Dictionary with keys:
                - video_path: Path to video file
                - camera_id: Camera identifier (e.g., "CAM1")
                - model_name: YOLO model name (default: "yolov8n")
                - confidence_threshold: Detection confidence (default: 0.5)
                - dwell_threshold_seconds: Time in zone to trigger dwell (default: 10)
        """
        self.config = config
        self.video_path = config.get("video_path", "data/videos/CAM 1.mp4")
        self.camera_id = config.get("camera_id", "CAM1")
        self.dwell_threshold_seconds = config.get("dwell_threshold_seconds", 10)
        self.detector = PersonDetector(
            model_name=config.get("model_name", "yolov8n"),
            confidence_threshold=config.get("confidence_threshold", 0.5),
        )
        self.tracker = ByteTracker(
            max_age=30,
            min_hits=3,
            exit_grace_frames=config.get("exit_grace_frames", 30),
        )
        self.emitter = EventEmitter()
        self.running = False

    async def start(self) -> None:
        """Start processing the video stream."""
        self.running = True

        video_path = Path(self.video_path)
        if not video_path.exists():
            print(f"Error: Video file not found: {video_path}")
            return

        print(f"\nStarting pipeline for {self.camera_id} — {video_path}")

        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            print(f"Error: Could not open video {video_path}")
            return

        # Get video FPS for dwell time calculation
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0

        async with AsyncSessionLocal() as db:
            event_service = EventService(db)
            frame_count = 0

            while self.running:
                ret, frame = cap.read()
                if not ret:
                    break

                frame_count += 1
                await self.process_frame(self.camera_id, frame, event_service, frame_count, fps)

            cap.release()
            print(f"Processing complete for {self.camera_id}. Processed {frame_count} frames.")

    async def stop(self) -> None:
        """Gracefully stop processing."""
        self.running = False

    async def process_frame(self, camera_id: str, frame, event_service: EventService, frame_number: int, fps: float):
        """Process a single frame through detect → track → emit → ingest.

        Args:
            camera_id: Camera identifier
            frame: OpenCV frame (numpy array)
            event_service: EventService for persisting events
            frame_number: Current frame number
            fps: Video frames per second
        """
        # Detect people in frame
        detections = self.detector.detect(frame)

        # Update tracker with detections (pass frame_number for dwell tracking)
        tracks = self.tracker.update(detections, frame_number=frame_number)

        # Emit and persist business events for each confirmed track
        for track in tracks:
            current_zone = bbox_to_zone(camera_id, track.bbox)
            events_to_emit = self.tracker.update_zone_state(
                track_id=track.track_id,
                current_zone=current_zone,
                frame_number=frame_number,
                fps=fps,
                dwell_threshold_seconds=self.dwell_threshold_seconds,
                bbox=track.bbox,
                confidence=track.confidence,
            )

            await self._persist_events(
                camera_id, track.track_id, track.bbox, track.confidence,
                events_to_emit, event_service,
            )

        # Emit exit events for tracks that left the frame
        for track_id, event_type, zone, bbox, confidence in self.tracker.collect_stale_exit_events(frame_number):
            await self._persist_events(
                camera_id, track_id, bbox, confidence,
                [(event_type, zone)], event_service,
            )

    async def _persist_events(
        self,
        camera_id: str,
        track_id: str,
        bbox,
        confidence: float,
        events_to_emit: list,
        event_service: EventService,
    ) -> None:
        """Emit and persist a batch of business events for one track."""
        for event_type, zone in events_to_emit:
            event = await self.emitter.emit(
                camera_id=camera_id,
                track_id=track_id,
                event_type=event_type,
                bbox=bbox,
                confidence=confidence,
            )

            saved_event = await event_service.ingest(event)
            print(
                f"{event_type.upper()} | {saved_event.camera_id} | "
                f"Track {saved_event.track_id} | Zone: {zone}"
            )
