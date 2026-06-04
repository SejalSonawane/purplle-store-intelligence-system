# Store Intelligence System — Architecture & Design

## Overview

The **Store Intelligence System** is a computer-vision-powered analytics platform for retail stores. It processes pre-recorded camera videos through a CV pipeline, persists business events to SQLite, exposes metrics via a FastAPI REST API, and visualizes results in a Bootstrap/Chart.js dashboard.

**Current scope:** Five camera streams processed **independently** (no cross-camera person re-identification). Analytics are computed from an aggregated event log at query time.

---

## System Architecture

### 1. Ingestion Tier (CV Pipeline)

**Role:** Frame-by-frame person detection and tracking from video files (one stream per camera).

**Implemented components:**

| Component | Implementation | Purpose |
|-----------|----------------|---------|
| Detector | `PersonDetector` (YOLOv8 via Ultralytics) | Person bounding boxes per frame |
| Tracker | `ByteTracker` (supervision `ByteTrack`) | Per-camera track IDs across frames |
| Zone mapper | `bbox_to_zone(camera_id, bbox)` | Maps each camera to a fixed zone name |
| Emitter | `EventEmitter` | Builds `EventCreate` payloads |
| Orchestrator | `PipelineRunner` + `run_pipeline.py` | One runner instance per camera (CAM1–CAM5) |

**Business events emitted:** `enter`, `exit`, `dwell` (plus optional `detection` via API).

**Persistence:** The pipeline writes directly to SQLite through `EventService.ingest()` — it does **not** call `POST /api/v1/events` during normal `run_pipeline.py` execution. The HTTP ingest endpoint exists for external clients and testing.

**Limitation:** Track IDs reset between camera runs. The same physical person is **not** linked across CAM1, CAM2, CAM3, etc.

---

### 2. Event Storage (Database)

**Role:** Durable, queryable event log.

**Technology (current):**

- **SQLite** with async I/O via `aiosqlite`
- **Primary table:** `detection_events` (`id`, `camera_id`, `track_id`, `event_type`, `zone`, `timestamp`, bbox fields, `confidence`, `meta`)

**Future scalability option:** PostgreSQL can replace SQLite by changing `DATABASE_URL`; SQLAlchemy abstracts the driver. PostgreSQL is **not** configured or running in the current project.

**Design choice:** Single-table event log; metrics (footfall, dwell, occupancy, funnel) are derived at query time in API route handlers.

---

### 3. API Tier (FastAPI)

**Role:** REST endpoints for event ingestion and metric retrieval.

**Implemented and mounted endpoints:**

| Endpoint | Method | Role |
|----------|--------|------|
| `/` | GET | Dashboard (Jinja2 + static assets) |
| `/api/v1/events/` | POST | Ingest a detection event |
| `/api/v1/metrics/footfall` | GET | Total ENTER event count |
| `/api/v1/metrics/dwell` | GET | Average dwell seconds per zone |
| `/api/v1/metrics/conversion` | GET | Conversion metrics from event log |
| `/api/v1/metrics/occupancy` | GET | Zone occupancy (ENTER − EXIT) |
| `/api/v1/metrics/zones` | GET | Total event count per zone |
| `/api/v1/funnel/` | GET | Zone-level funnel counts |
| `/api/v1/funnel/transitions` | GET | Inferred zone transitions from ENTER events |
| `/health` | GET | Health check |

**Not mounted (future):** `/api/v1/heatmap/{camera_id}`, `/api/v1/anomaly/` — stub files exist but are not registered in `app/api/v1/router.py`.

**Authentication:** None (challenge / trusted-network assumption).

---

### 4. Business Logic

**Currently used:**

- **EventService** (`app/services/event_service.py`) — validates and persists events (used by pipeline and `POST /events`).

**Logic location:** Footfall, dwell, conversion, occupancy, and funnel queries are implemented **inline** in `app/api/v1/metrics.py` and `app/api/v1/funnel.py`, not in separate service classes.

**Stub classes (not wired):** `MetricsService`, `FunnelService` contain placeholder methods only.

**Future enhancements (not implemented):**

- **HeatmapService** — spatial density grids per camera
- **AnomalyService** — rule-based loitering, overcrowding, staff-absence alerts

---

### 5. Dashboard Frontend

**Role:** Operational view of store metrics.

**Stack:** HTML templates (`dashboard/templates/index.html`), Bootstrap 5, Chart.js, static JS (`dashboard/static/js/dashboard.js`).

**Served by:** FastAPI at `GET /` with `StaticFiles` mounted at `/static`.

**Data source:** Polls implemented API endpoints every 10 seconds (footfall, occupancy, conversion, dwell, funnel).

**Placeholder:** Heatmap panel is UI-only; no live heatmap API.

---

## Data Flow

```
[Video file per camera: CAM 1.mp4 … CAM 5.mp4]
       ↓
[PipelineRunner]  (one instance per camera, sequential in run_pipeline.py)
       ↓
[PersonDetector — YOLOv8] → person bounding boxes
       ↓
[ByteTracker] → per-camera track IDs
       ↓
[Zone mapper] → zone from camera_id
       ↓
[EventEmitter] → EventCreate
       ↓
[EventService.ingest] → SQLite detection_events
       ↓
[FastAPI metrics / funnel routes] → aggregate at query time
       ↓
[Dashboard] → Chart.js visualizations
```

---

## Funnel & Transition Analytics (Limitations)

`/api/v1/funnel/` and `/api/v1/funnel/transitions` produce **zone-level aggregated analytics**:

- Funnel counts use `COUNT(DISTINCT track_id)` filtered by zone and event type.
- Transitions are inferred from ordered ENTER events per `track_id`, with consecutive duplicate zones collapsed.

These metrics must **not** be interpreted as verified customer journeys across cameras. Without cross-camera re-identification, a transition such as `entrance->skincare` does not prove the same person moved between CAM3 and CAM1.

---

## Key Design Decisions

### Event-centric model

All business logic derives from an append-only `detection_events` log. Metrics are computed on demand from stored events.

**Benefits:** Flexible recomputation, full audit trail, simple schema.

### Normalised zone mapping

Each event stores `camera_id` and `zone` (from `CAMERA_ZONE_MAP`). Queries and dashboards use human-readable zone names.

### Independent camera processing

Each camera video is processed with a fresh tracker. Events from all cameras share one database, enabling zone-level aggregation without per-person global identity.

---

## Deployment Model

### Local development

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
python run_pipeline.py    # separate terminal
```

- API & dashboard: http://localhost:8000/
- OpenAPI docs: http://localhost:8000/docs

### Docker

`Dockerfile` and `docker-compose.yml` are included for containerised deployment. Verify that `dashboard/` is copied into the image and that the database volume path matches `DATABASE_URL` before production use. Local Docker validation may not have been performed for every submission environment.

**Current compose:** Single `api` service only — no PostgreSQL service is defined.

---

## Error Handling

### Input validation (implemented)

`POST /api/v1/events/` validates:

- `camera_id` against `CAMERA_ZONE_MAP`
- `event_type` against allowed values
- Bounding box and confidence ranges via Pydantic

### Database errors

Failed persistence returns HTTP 500 with rollback. Pipeline ingestion uses the same `EventService` path.

### Anomaly detection (future)

Rule-based loitering, overcrowding, and unusual-transition detection are **not implemented**. Environment variables `LOITERING_THRESHOLD_SECONDS` and `OVERCROWD_THRESHOLD_COUNT` are reserved for future use.

---

## Future Enhancements

1. **PostgreSQL** — higher concurrency and production deployment
2. **Cross-camera re-identification** — true end-to-end visitor journeys
3. **HeatmapService** + `GET /api/v1/heatmap/{camera_id}`
4. **AnomalyService** + `GET /api/v1/anomaly/`
5. **Real-time RTSP ingestion** — live streams instead of video files
6. **WebSocket dashboard updates** — push metrics without polling
7. **Automated test suite** — unit and integration tests under `tests/`

---

## AI-Assisted Decisions

AI coding assistants (e.g. Cursor) were used to accelerate implementation and documentation. Key technology choices and rationale:

| Choice | Rationale |
|--------|-----------|
| **YOLOv8** | Strong accuracy/speed tradeoff for person detection; Ultralytics provides simple Python API and pre-trained `yolov8n.pt` weights suitable for CPU/GPU prototyping |
| **ByteTrack** | Lightweight multi-object tracking via `supervision`; maintains stable track IDs within a single camera stream without custom tracker code |
| **FastAPI** | Native async support for SQLite I/O, automatic OpenAPI docs, Pydantic validation for event ingestion |
| **SQLite** | Zero-ops local database for challenge delivery; single file, async via `aiosqlite`, sufficient for demo-scale event volumes |
| **Event-based analytics** | Keeps CV pipeline decoupled from metric definitions; new KPIs can be added as SQL aggregations without reprocessing video |

AI tools helped with boilerplate (routers, schemas, pipeline structure), debugging tracker lifecycle edge cases, funnel query corrections, and aligning README/DESIGN documentation with actual behaviour. Architectural and business-logic decisions were reviewed against the implemented codebase.

---
