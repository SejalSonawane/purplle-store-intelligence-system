"""
Export all DetectionEvent rows from SQLite to a JSONL event log.

Output format matches data/sample_events.jsonl (one JSON object per line).
Does not modify APIs or the database.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

# Allow running as: python scripts/export_event_log.py
_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from sqlalchemy import select

from app.db.session import AsyncSessionLocal
from app.models.event import DetectionEvent

DEFAULT_OUTPUT = Path("data/event_log.jsonl")


def event_to_record(event: DetectionEvent) -> dict:
    """Map ORM row to JSONL record matching sample_events.jsonl schema."""
    bbox = None
    if event.bbox_x is not None and event.bbox_y is not None:
        bbox = {
            "x": event.bbox_x,
            "y": event.bbox_y,
            "w": event.bbox_w,
            "h": event.bbox_h,
        }

    meta = None
    if event.meta:
        try:
            meta = json.loads(event.meta)
        except json.JSONDecodeError:
            meta = {"raw": event.meta}

    timestamp = event.timestamp
    if isinstance(timestamp, datetime):
        ts_value = timestamp.isoformat()
    else:
        ts_value = str(timestamp)

    return {
        "event_id": event.id,
        "camera_id": event.camera_id,
        "track_id": event.track_id,
        "event_type": event.event_type,
        "zone": event.zone,
        "timestamp": ts_value,
        "bbox": bbox,
        "confidence": event.confidence,
        "meta": meta,
    }


async def export_events(output_path: Path) -> int:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    count = 0

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(DetectionEvent).order_by(DetectionEvent.timestamp, DetectionEvent.id)
        )
        events = result.scalars().all()

        with output_path.open("w", encoding="utf-8") as outfile:
            for event in events:
                record = event_to_record(event)
                outfile.write(json.dumps(record, ensure_ascii=False) + "\n")
                count += 1

    return count


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Export detection_events table to JSONL event log",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"Output JSONL path (default: {DEFAULT_OUTPUT})",
    )
    args = parser.parse_args()

    total = asyncio.run(export_events(args.output))
    print(f"Exported {total} events to {args.output.resolve()}")


if __name__ == "__main__":
    main()
