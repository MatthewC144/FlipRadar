# Progress Persistence Ownership Decision

> Status: Accepted for MVP baseline  
> Date: 2026-07-19  
> Related history: public specs removed; see `docs/PROJECT-LOG.md` for the original task trail.

## Context

FlipRadar has two progress stores:

- process-local `progress_store: dict[str, ScanProgressResult]`;
- optional SQLite-backed `ScanJobStore`.

Both are currently used because MVP development needs fast in-process updates and durable debugging/persistence without introducing a full queue or production backend.

## Decision

For the current MVP:

| Layer | Responsibility |
|---|---|
| In-memory `progress_store` | Primary live polling source for the current Agent process |
| SQLite `ScanJobStore` | Durable snapshot mirror when SQLite persistence is enabled |
| `ScanService.save_progress(...)` | Serializes commits, checks the parent snapshot for background results and publishes to memory after SQLite accepts the write |
| `GET /api/v1/scans/{scan_id}` | Reads memory first, then falls back to SQLite if configured |
| Provider timing/cache tables | Diagnostics and cache support, not the user-facing progress source of truth |

This is intentionally lighter than a production queue. It avoids Redis/Celery/Kafka while preserving enough durability for MVP demos, debugging, and restart-adjacent recovery.

## Restart behavior

| Scenario | Expected behavior |
|---|---|
| Agent process stays alive | Memory contains latest snapshot; polling is fastest |
| SQLite enabled and Agent restarts after terminal snapshot | Polling can recover latest persisted progress by `scan_id` |
| SQLite enabled and Agent restarts during background work | Unfinished scans become retryable SCAN_INTERRUPTED results. No automatic replay |
| SQLite disabled and Agent restarts | Prior scan progress is lost |
| Late sold refresh completes | `ScanService.refresh_late_sold(...)` must save memory and SQLite snapshot consistently |

## Non-goals

This decision does not introduce:

- a durable task queue;
- cross-process job recovery;
- distributed workers;
- retry orchestration after restart;
- remote production database;
- user accounts or multi-device history.

## Why this is enough for MVP

The product goal is a local Chrome extension + local Agent for live decision support. The user mostly cares about the active scan and recent scan history inside one local session.

SQLite is useful because it supports:

- provider timing analysis;
- recognition/comp cache;
- last-progress snapshot;
- future restart recovery experiments.

But the live UX still depends on the active Agent process.

## Future upgrade path

If FlipRadar moves beyond local MVP:

1. promote SQLite `scan_jobs` to the canonical progress repository;
2. introduce explicit job lease/heartbeat/cancellation fields;
3. add restart recovery for unfinished provider runs;
4. move background work to a real queue only if local needs outgrow FastAPI background tasks;
5. keep `ScanService` as the orchestration boundary so API routes do not own workflow logic.
