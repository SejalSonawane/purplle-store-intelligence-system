import asyncio
from pathlib import Path

from app.core.constants import CAMERA_IDS
from pipeline.runner import PipelineRunner

BASE_CONFIG = {
    "model_name": "yolov8n",
    "confidence_threshold": 0.5,
    "dwell_threshold_seconds": 10,
    "exit_grace_frames": 30,
}

VIDEO_DIR = Path("data/videos")


def camera_video_path(camera_id: str) -> Path:
    """Map CAM1..CAM5 to ``data/videos/CAM 1.mp4`` style filenames."""
    camera_number = camera_id.replace("CAM", "")
    return VIDEO_DIR / f"CAM {camera_number}.mp4"


# Process every store camera; zone is resolved from camera_id inside PipelineRunner.
CAMERA_STREAMS = [
    {"camera_id": camera_id, "video_path": str(camera_video_path(camera_id))}
    for camera_id in CAMERA_IDS
]


async def main() -> None:
    """Run the CV pipeline sequentially for each camera video."""
    for stream in CAMERA_STREAMS:
        config = {**BASE_CONFIG, **stream}
        runner = PipelineRunner(config)
        await runner.start()


if __name__ == "__main__":
    asyncio.run(main())
