# Store Intelligence System

> Purplle Tech Challenge 2026 — Computer Vision & Analytics Platform

In-store analytics powered by a five-camera network, a FastAPI backend, and a CV detection pipeline. Each camera stream is processed independently; metrics are computed from aggregated zone-level events stored in a shared SQLite database.

---

## Architecture

```mermaid
flowchart TB
    subgraph Cameras["Independent Camera Streams"]
        CAM1["CAM1 — Skincare"]
        CAM2["CAM2 — Makeup"]
        CAM3["CAM3 — Entrance"]
        CAM4["CAM4 — Staff Room"]
        CAM5["CAM5 — Billing"]
    end

    subgraph Pipeline["CV Pipeline — one PipelineRunner per camera"]
        DET["PersonDetector\n(YOLOv8)"]
        TRK["ByteTracker\n(per-camera track IDs)"]
        ZM["Zone Mapper"]
        EM["EventEmitter"]
        PR1["PipelineRunner\n(CAM1)"]
        PR2["PipelineRunner\n(CAM2)"]
        PR3["PipelineRunner\n(CAM3–CAM5)"]
    end

    subgraph Storage["Shared SQLite Database"]
        DB[("detection_events")]
    end

    subgraph API["FastAPI Backend"]
        EV["POST /api/v1/events"]
        MET["GET /api/v1/metrics/*"]
        FUN["GET /api/v1/funnel/*"]
    end

    subgraph UI["Dashboard"]
        DASH["GET /\n(Bootstrap + Chart.js)"]
    end

    CAM1 --> PR1
    CAM2 --> PR2
    CAM3 & CAM4 & CAM5 --> PR3

    PR1 & PR2 & PR3 --> DET --> TRK --> ZM --> EM
    EM --> DB

    DB --> MET & FUN
    DB --> EV
    MET & FUN --> DASH
```

**Data flow:** CAM1–CAM5 are processed **independently** — each camera gets its own `PipelineRunner` with an isolated tracker. There is **no cross-camera person re-identification**; track IDs are scoped to a single camera run and are not linked across streams.

Each stream is processed frame-by-frame through detection → tracking → zone mapping. Business events (`enter`, `exit`, `dwell`) from all cameras are persisted to a **shared** SQLite database. The FastAPI layer computes zone-level metrics at query time. The dashboard polls the API every 10 seconds.

> **Important limitation:** Funnel and transition metrics are **aggregated zone-level analytics** derived from stored events. They do **not** represent verified movement of the same physical person from one camera to another.

---

## Current Scope & Limitations

| Topic | Current behaviour |
|-------|-------------------|
| **Camera processing** | CAM1–CAM5 videos processed **independently**; one `PipelineRunner` per camera |
| **Cross-camera identity** | **Not implemented** — no person re-identification across cameras |
| **Funnel metrics** | Zone-based aggregates (`COUNT(DISTINCT track_id)` per zone); **not** a verified customer journey |
| **Transitions** | Inferred from ENTER events per `track_id`; must not be read as CAM3 → CAM1 → CAM5 tracking |
| **Heatmap** | **Not implemented** — dashboard shows a placeholder only |
| **Anomaly detection** | **Not implemented** — no mounted `/api/v1/anomaly` endpoints |
| **Pipeline → API** | Batch pipeline writes via `EventService` to SQLite; HTTP ingest is optional |
| **Database** | SQLite only; PostgreSQL is a future scalability option |

---

## Key Features (Implemented)

- YOLOv8 person detection (`PersonDetector`)
- ByteTrack multi-object tracking (`ByteTracker`, per-camera)
- ENTER / EXIT / DWELL event generation with exit grace period
- Multi-camera batch processing (`run_pipeline.py`)
- Shared SQLite event store
- FastAPI analytics APIs (footfall, dwell, occupancy, conversion, funnel)
- Retail intelligence dashboard at `GET /`

---

## Camera Layout

| Camera | Zone            | Role                            |
| ------ | --------------- | ------------------------------- |
| CAM1   | Skincare area   | Zone engagement, dwell time     |
| CAM2   | Makeup area     | Zone engagement, dwell time     |
| CAM3   | Entrance        | Footfall counting, funnel entry |
| CAM4   | Staff room      | Staff area monitoring           |
| CAM5   | Billing counter | Conversion-related zone events  |

---

## Project Structure

```
Purplle-Challenge/
├── app/                          # FastAPI application
│   ├── api/v1/                   # events, metrics, funnel routers
│   ├── core/                     # Config, constants
│   ├── db/                       # SQLAlchemy async session & init
│   ├── models/                   # DetectionEvent ORM model
│   ├── schemas/                  # Pydantic models
│   ├── services/                 # EventService (persistence)
│   └── main.py                   # App factory, dashboard route
├── dashboard/                    # Jinja2 + Bootstrap + Chart.js
├── pipeline/                     # CV pipeline (YOLOv8 + ByteTrack)
├── data/videos/                  # Camera video files
├── run_pipeline.py               # Multi-camera entry point
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── README.md
├── DESIGN.md
└── CHOICES.md
```

---

## Quick Start

### Local development

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Place camera videos in data/videos/
#    CAM 1.mp4 … CAM 5.mp4  (one file per camera)

# 4. Start the API (auto-creates SQLite DB on first run)
uvicorn app.main:app --reload --port 8000

# 5. Open the dashboard
#    http://localhost:8000/

# 6. In a second terminal, run the CV pipeline
python run_pipeline.py
```

### Dashboard

**URL:** [http://localhost:8000/](http://localhost:8000/)

Displays KPI cards, zone occupancy, zone funnel chart, dwell analysis, camera status panel, and auto-refreshes every 10 seconds.

### Pipeline execution

```bash
python run_pipeline.py
```

Runs sequentially through CAM1–CAM5. Each camera gets a fresh `PipelineRunner` with its own tracker. Events are written to the shared SQLite database.

### Multi-camera processing

| Camera | Video file              | Zone       |
| ------ | ----------------------- | ---------- |
| CAM1   | `data/videos/CAM 1.mp4` | skincare   |
| CAM2   | `data/videos/CAM 2.mp4` | makeup     |
| CAM3   | `data/videos/CAM 3.mp4` | entrance   |
| CAM4   | `data/videos/CAM 4.mp4` | staff_room |
| CAM5   | `data/videos/CAM 5.mp4` | billing    |

- **Independent streams:** Separate `PipelineRunner` per camera; tracker state does not carry over.
- **No cross-camera re-ID:** Same person on CAM3 and CAM1 is not linked automatically.
- **Shared storage:** All events land in one `detection_events` table.
- **Aggregated analytics:** APIs compute zone-level metrics from the combined log.

Zone assignment: `bbox_to_zone(camera_id, bbox)` + `CAMERA_ZONE_MAP` in `app/core/constants.py`.

### Docker

Docker configuration is included (`Dockerfile`, `docker-compose.yml`):

```bash
docker compose up --build
# API expected at http://localhost:8000
# Dashboard expected at http://localhost:8000/
```

> **Note:** Docker files are provided for containerised deployment. Verify the image includes `dashboard/` static assets and that `DATABASE_URL` matches the mounted volume. Local Docker validation may not have been performed in every environment.

---

## Dashboard Screenshots

Screenshots of the dashboard are available in `docs/screenshots/`.

| View      | File                                       | Description                              |
| --------- | ------------------------------------------ | ---------------------------------------- |
| Overview  | `docs/screenshots/dashboard-overview.png`  | KPI cards, zone tiles, and camera status |
| Funnel    | `docs/screenshots/dashboard-funnel.png`    | Zone funnel chart                        |
| Occupancy | `docs/screenshots/dashboard-occupancy.png` | Zone occupancy bar chart                 |
| Dwell     | `docs/screenshots/dashboard-dwell.png`     | Average dwell time per zone              |

**To capture:**

1. `uvicorn app.main:app --reload --port 8000`
2. `python run_pipeline.py`
3. Open [http://localhost:8000/](http://localhost:8000/) and save PNGs to `docs/screenshots/`

---

## API Endpoints

All endpoints below are **implemented and mounted**.

| Method | Path                         | Description                                       |
| ------ | ---------------------------- | ------------------------------------------------- |
| GET    | `/`                          | Store Intelligence dashboard                      |
| POST   | `/api/v1/events/`            | Ingest a detection event                          |
| GET    | `/api/v1/metrics/footfall`   | Total ENTER event count                           |
| GET    | `/api/v1/metrics/dwell`      | Average dwell duration per zone (seconds)         |
| GET    | `/api/v1/metrics/conversion` | Zone-level conversion metrics                     |
| GET    | `/api/v1/metrics/occupancy`  | Current zone occupancy (ENTER − EXIT)             |
| GET    | `/api/v1/metrics/zones`      | Total event count per zone                        |
| GET    | `/api/v1/funnel/`            | Zone-level funnel counts (distinct track IDs)     |
| GET    | `/api/v1/funnel/transitions` | Inferred zone transition counts from ENTER events |
| GET    | `/health`                    | Health check                                      |

OpenAPI docs: [http://localhost:8000/docs](http://localhost:8000/docs)

### Funnel metrics (limitations)

See [Current Scope & Limitations](#current-scope--limitations). Funnel and transition endpoints provide zone-level aggregates, not verified cross-camera journeys.

### API response examples

**Footfall** — `GET /api/v1/metrics/footfall`

```json
{ "total_visitors": 384 }
```

**Occupancy** — `GET /api/v1/metrics/occupancy`

```json
{ "zones": { "billing": 1, "entrance": 5, "makeup": 8, "skincare": 10 } }
```

**Conversion** — `GET /api/v1/metrics/conversion`

```json
{ "total_visitors": 384, "purchasers": 53, "conversion_rate": 13.8 }
```

**Dwell** — `GET /api/v1/metrics/dwell`

```json
{ "skincare": 24.6, "makeup": 20.6, "entrance": 20.6, "billing": 16.7 }
```

**Funnel** — `GET /api/v1/funnel/`

```json
{
  "entered": 167,
  "visited_skincare": 25,
  "visited_makeup": 96,
  "reached_billing": 25,
  "conversion_rate": 14.97
}
```

**Transitions** — `GET /api/v1/funnel/transitions`

```json
{
  "entrance->skincare": 12,
  "entrance->makeup": 4,
  "skincare->billing": 3,
  "makeup->billing": 1
}
```

**Event ingestion** — `POST /api/v1/events/`

```json
{
  "camera_id": "CAM3",
  "track_id": "42",
  "event_type": "enter",
  "confidence": 0.91,
  "bbox": { "x": 0.12, "y": 0.34, "w": 0.08, "h": 0.22 }
}
```

---

## Future Enhancements

**Not implemented** in the current release:

| Enhancement                               | Status |
| ----------------------------------------- | ------ |
| **Heatmap analytics**                     | Planned `GET /api/v1/heatmap/{camera_id}`; dashboard placeholder only |
| **Anomaly detection**                     | Planned `GET /api/v1/anomaly/`; stub code not mounted |
| **Cross-camera person re-identification** | Required for true end-to-end visitor journeys |
| **Queue analytics**                       | Billing queue depth and wait times |
| **Staff utilization analytics**           | CAM4 staff-area patterns |
| **Real-time RTSP camera support**         | Live streams instead of video files |
| **PostgreSQL**                            | Production database upgrade |

---

## Configuration

| Variable                      | Default                             | Description                                 |
| ----------------------------- | ----------------------------------- | ------------------------------------------- |
| `DATABASE_URL`                | `sqlite:///./store_intelligence.db` | SQLAlchemy connection string                |
| `DEBUG`                       | `false`                             | Verbose SQL logging                         |
| `LOITERING_THRESHOLD_SECONDS` | `120`                               | Reserved for future anomaly detection       |
| `OVERCROWD_THRESHOLD_COUNT`   | `20`                                | Reserved for future overcrowding alerts     |

Pipeline tuning (`run_pipeline.py`):

| Setting                   | Default | Description                                      |
| ------------------------- | ------- | ------------------------------------------------ |
| `dwell_threshold_seconds` | `10`    | Seconds in zone before DWELL fires               |
| `exit_grace_frames`       | `30`    | Frames absent before EXIT (tolerates track loss) |
| `confidence_threshold`    | `0.5`   | YOLO detection confidence cutoff                 |

---
## License

This project was developed as part of the Purplle Tech Challenge 2026 and is shared for evaluation purposes.
