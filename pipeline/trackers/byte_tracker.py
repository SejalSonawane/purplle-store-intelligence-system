"""
ByteTracker (or SORT-compatible) adapter.

Wraps a lightweight IoU-based multi-object tracker to assign persistent
track IDs across frames.
"""
from dataclasses import dataclass
from typing import List, Optional, Tuple

import numpy as np
import supervision as sv

from app.core.constants import EventType
from pipeline.detectors.base import Detection
from pipeline.trackers.base import BaseTracker, Track


@dataclass
class TrackZoneState:
    """Per-track zone lifecycle state for business event emission."""

    current_zone: Optional[str] = None
    zone_entry_frame: Optional[int] = None
    dwell_emitted: bool = False
    last_bbox: Optional[tuple] = None
    last_confidence: float = 0.0
    last_seen_frame: int = 0


class ByteTracker(BaseTracker):
    """IoU-based multi-object tracker (ByteTrack / SORT variant)."""

    def __init__(
        self,
        max_age: int = 30,
        min_hits: int = 3,
        iou_threshold: float = 0.3,
        exit_grace_frames: int = 30,
    ) -> None:
        """Initialize ByteTracker.

        Args:
            max_age: Maximum frames to keep track without detections.
            min_hits: Minimum detections before confirming track.
            iou_threshold: IoU threshold for matching detections to tracks.
            exit_grace_frames: Frames absent before emitting EXIT (temporary loss tolerated).
        """
        self.tracker = sv.ByteTrack()
        self.min_hits = min_hits
        self.iou_threshold = iou_threshold
        self.exit_grace_frames = exit_grace_frames
        self.track_hits: dict[str, int] = {}
        self.track_states: dict[str, TrackZoneState] = {}
        self.track_first_seen: dict[str, int] = {}
        self.active_tracker_ids: set[str] = set()

    def update(self, detections: List[Detection], frame_number: int = 0) -> List[Track]:
        """Associate detections to existing tracks; return confirmed tracks.

        Args:
            detections: List of Detection objects from the detector.
            frame_number: Current frame number for dwell time calculation.

        Returns:
            List of Track objects with assigned track IDs and state.
        """
        if not detections:
            self.tracker.update_with_detections(sv.Detections.empty())
            self.active_tracker_ids = set()
            return []

        # Convert Detection objects to supervision Detections
        xyxy = np.array([
            [
                det.bbox[0] * 1920,  # x_norm * frame_width (assuming 1920)
                det.bbox[1] * 1080,  # y_norm * frame_height (assuming 1080)
                (det.bbox[0] + det.bbox[2]) * 1920,
                (det.bbox[1] + det.bbox[3]) * 1080,
            ]
            for det in detections
        ])

        confidence = np.array([det.confidence for det in detections])

        sv_detections = sv.Detections(
            xyxy=xyxy,
            confidence=confidence,
            class_id=np.array([det.class_id for det in detections]),
        )

        # Update tracker
        tracked = self.tracker.update_with_detections(sv_detections)

        seen_track_ids: set[str] = set()

        # Convert back to Track objects
        tracks = []
        for i, track_id in enumerate(tracked.tracker_id):
            if track_id is None:
                continue

            track_key = str(int(track_id))
            seen_track_ids.add(track_key)
            if track_key not in self.track_hits:
                self.track_hits[track_key] = 0
            self.track_hits[track_key] += 1

            # Only return confirmed tracks
            if self.track_hits[track_key] >= self.min_hits:
                if track_key not in self.track_first_seen:
                    self.track_first_seen[track_key] = frame_number

                x1, y1, x2, y2 = tracked.xyxy[i]
                bbox = (x1 / 1920, y1 / 1080, (x2 - x1) / 1920, (y2 - y1) / 1080)
                confidence = float(tracked.confidence[i])

                track = Track(
                    track_id=track_key,
                    bbox=bbox,
                    confidence=confidence,
                )
                tracks.append(track)

        self.active_tracker_ids = seen_track_ids
        return tracks

    def update_zone_state(
        self,
        track_id: str,
        current_zone: str,
        frame_number: int,
        fps: float,
        dwell_threshold_seconds: float,
        bbox: tuple,
        confidence: float,
    ) -> List[Tuple[str, str]]:
        """Update zone lifecycle state and return business events to emit.

        Emits enter/exit on zone transitions and dwell once per zone visit.
        Does not emit frame-level detection events.

        Args:
            track_id: Confirmed tracker ID (string).
            current_zone: Zone mapped from the current bounding box.
            frame_number: Current video frame index (1-based).
            fps: Video frames per second for dwell timing.
            dwell_threshold_seconds: Seconds in zone before dwell fires.
            bbox: Latest normalized bounding box for this track.
            confidence: Latest detection confidence for this track.

        Returns:
            List of (event_type, zone) tuples to persist.
        """
        state = self.track_states.setdefault(track_id, TrackZoneState())
        state.last_bbox = bbox
        state.last_confidence = confidence
        state.last_seen_frame = frame_number

        events: List[Tuple[str, str]] = []

        if state.current_zone is None:
            events.append((EventType.ENTER, current_zone))
            state.current_zone = current_zone
            state.zone_entry_frame = frame_number
            state.dwell_emitted = False
        elif state.current_zone != current_zone:
            events.append((EventType.EXIT, state.current_zone))
            events.append((EventType.ENTER, current_zone))
            state.current_zone = current_zone
            state.zone_entry_frame = frame_number
            state.dwell_emitted = False
        elif not state.dwell_emitted and state.zone_entry_frame is not None and fps > 0:
            time_in_zone = (frame_number - state.zone_entry_frame) / fps
            if time_in_zone >= dwell_threshold_seconds:
                events.append((EventType.DWELL, current_zone))
                state.dwell_emitted = True

        return events

    def collect_stale_exit_events(self, current_frame: int) -> List[Tuple[str, str, str, tuple, float]]:
        """Emit exit events for confirmed tracks absent longer than the grace period.

        Temporary detector/tracker loss within ``exit_grace_frames`` does not
        emit EXIT; zone state is preserved so the same visit continues on reappear.

        Returns:
            List of (track_id, event_type, zone, bbox, confidence) tuples.
        """
        events: List[Tuple[str, str, str, tuple, float]] = []
        stale_ids = [
            track_id
            for track_id in self.track_states
            if track_id not in self.active_tracker_ids
            and current_frame - self.track_states[track_id].last_seen_frame > self.exit_grace_frames
        ]

        for track_id in stale_ids:
            self.track_hits.pop(track_id, None)
            self.track_first_seen.pop(track_id, None)

            state = self.track_states.pop(track_id, None)
            if state and state.current_zone is not None:
                bbox = state.last_bbox or (0.0, 0.0, 0.0, 0.0)
                events.append(
                    (track_id, EventType.EXIT, state.current_zone, bbox, state.last_confidence)
                )

        return events
