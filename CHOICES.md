# Technical Choices — Rationale & Tradeoffs

This document explains **why** key technologies and patterns were chosen. Wording distinguishes **what is implemented today** from **planned production improvements**.

---

## Stack Choices (Implemented)

### FastAPI (vs. Flask / Django)

| Choice  | Why | Tradeoff |
|---------|-----|----------|
| FastAPI | Async-first, auto OpenAPI docs, Pydantic validation, low boilerplate | Smaller ecosystem than Django for admin/CMS use cases |

**Current use:** REST API for event ingestion (`POST /api/v1/events/`), metrics, funnel endpoints, and dashboard hosting.

---

### SQLite (vs. PostgreSQL / MongoDB)

| Choice     | Why | Tradeoff |
|------------|-----|----------|
| SQLite     | Zero setup, single file, ACID, async via `aiosqlite` | Limited write concurrency; no replication |
| PostgreSQL | Production-grade concurrency and ops tooling | Requires separate service and migration effort |

**Current use:** SQLite only (`store_intelligence.db` or path from `DATABASE_URL`). PostgreSQL is **not** running in this project.

**Future production option:** Change `DATABASE_URL` to a PostgreSQL connection string; SQLAlchemy engine configuration abstracts most differences.

---

### SQLAlchemy ORM (vs. raw SQL)

**Current use:** Async SQLAlchemy 2.x with `DetectionEvent` ORM model. Table creation via `create_tables()` on app startup.

**Benefit:** DB-agnostic models; straightforward path to PostgreSQL later.

---

### Pydantic (schema validation)

**Current use:** `EventCreate` / `EventResponse` for ingestion; response models for conversion and occupancy endpoints.

---

### Async/await

**Current use:** FastAPI handlers and `aiosqlite` sessions; `PipelineRunner.start()` uses `AsyncSessionLocal` for direct DB writes.

---

## CV Pipeline Choices (Implemented)

### YOLOv8 (`PersonDetector`)

- Pre-trained person class, fast inference with `yolov8n.pt`
- Integrated via Ultralytics; configurable confidence threshold

### ByteTrack (`ByteTracker`)

- Provided through `supervision.ByteTrack`
- Assigns track IDs **within one camera run** only
- EXIT grace period (`exit_grace_frames`) reduces spurious exits on brief detection loss

### Zone mapping

- One zone per camera (`CAMERA_ZONE_MAP`); no geometry-based sub-zones in Phase 1
- `bbox_to_zone` uses `camera_id` only (bbox reserved for future fine-grained mapping)

---

## Schema Decisions (Implemented)

### Event-centric design

| Approach       | Pros | Cons |
|----------------|------|------|
| Event log      | Flexible, auditable, rebuild metrics | Query-time aggregation cost |
| Pre-aggregated | Fast reads | Rigid, loses drill-down |

**Current implementation:** All metrics derived from `detection_events` at request time (or in funnel/metrics route handlers).

### Normalised zone mapping

Events store `camera_id` and derived `zone`. Dashboard and APIs query by zone name.

### JSON `meta` field

Optional pipeline metadata stored as JSON text. Currently minimal (e.g. zone echo in emitter).

---

## API Design (Implemented)

### REST + versioned prefix

- Base path: `/api/v1/`
- Mounted routers: `events`, `metrics`, `funnel` only

### Stateless handlers

Route handlers query SQLite per request; no in-memory session state between calls.

### Direct pipeline persistence

`run_pipeline.py` → `EventService.ingest()` → SQLite. HTTP ingest is available but not required for batch video processing.

---

## Future Database Optimization

The following explicit indexes are **recommended for production** but are **not** applied via migrations in the current codebase. SQLAlchemy column definitions include `index=True` on some `detection_events` columns (`id`, `camera_id`, `track_id`, `timestamp`), which creates basic indexes on table creation.

```sql
-- Planned additional indexes for high-volume deployments
CREATE INDEX idx_camera_id ON detection_events(camera_id);
CREATE INDEX idx_track_id ON detection_events(track_id);
CREATE INDEX idx_timestamp ON detection_events(timestamp);
CREATE INDEX idx_zone ON detection_events(zone);
CREATE INDEX idx_event_type ON detection_events(event_type);
CREATE INDEX idx_zone_event_type ON detection_events(zone, event_type);
```

**Rationale when implemented:** Faster footfall, dwell, occupancy, and funnel queries on large event volumes.

---

## Error Handling Philosophy (Implemented)

Fail fast with descriptive HTTP errors on invalid ingestion:

- Unknown `camera_id` → 400
- Invalid `event_type` → 400
- Persistence failure → 500 with rollback

Idempotent deduplication by `(camera_id, track_id, timestamp)` is **not** currently enforced at the database level.

---

## Future Enhancements

Capabilities discussed during design but **not implemented**:

| Area | Description |
|------|-------------|
| **HeatmapService** | Spatial density grid per camera |
| **AnomalyService** | Loitering, overcrowding, staff-absence rules |
| **Cross-camera re-ID** | Global visitor identity across CAM1–CAM5 |
| **RTSP / live cameras** | Replace file-based `cv2.VideoCapture` |
| **PostgreSQL** | Production database backend |
| **Automated tests** | `tests/` unit and integration suite |

---

## Future Optimization Strategy

### Logging & observability (planned)

- Structured JSON logging (`structlog` is in `requirements.txt` but `setup_logging()` is not wired)
- Request correlation IDs for distributed tracing
- Per-module log levels

**Current state:** Standard application output; no centralized log aggregation.

### Monitoring & alerting (planned)

| Metric | Purpose |
|--------|---------|
| Events ingested per minute | Pipeline health |
| API latency (p50, p95, p99) | SLO tracking |
| Slow query log | DB tuning |

**Planned tools:** Prometheus + Grafana, or cloud equivalents (CloudWatch, Datadog). **Not configured in this repository.**

### API versioning (planned)

- v2: enhanced filtering, streaming exports
- v3: WebSocket live metrics

Only **v1** is implemented.

---

## Planned Production Improvements

### Security hardening

**Current assumptions (challenge scope):**

- No authentication
- No rate limiting
- No TLS termination in app

**Production plan:** API keys or OAuth2, rate limits, TLS, IP allowlisting for pipeline hosts.

### Horizontal scaling

The architecture was designed with future scalability in mind:

- Stateless API replicas behind a load balancer
- Shared PostgreSQL instead of local SQLite
- Optional message queue between pipeline and API for decoupled ingestion

**Current deployment:** Single-process API + batch pipeline on one machine.

### Configuration

**Implemented:** Environment variables via `pydantic-settings` (`DATABASE_URL`, `DEBUG`, anomaly thresholds for future use).

---

## Testing Strategy

### Current state

No `tests/` directory or pytest suite is present in the repository. CI test commands in older docs should be treated as **planned**, not available.

### Planned testing approach

| Layer | Scope |
|-------|--------|
| Unit | `EventService`, funnel/metrics query helpers with mocked DB |
| Integration | FastAPI `TestClient` + in-memory SQLite |
| E2E | Pipeline → DB → API → dashboard (staging only) |

---

## Conclusion

The stack prioritizes **simplicity**, **auditability**, and **rapid prototyping** for a five-camera retail analytics demo. The implemented system uses **YOLOv8**, **ByteTrack**, **FastAPI**, **SQLite**, and **event-based analytics** with an HTML dashboard.

The architecture was designed with future scalability in mind — PostgreSQL, structured observability, heatmap/anomaly services, and cross-camera re-identification are natural extensions but are **outside the current release scope**.
