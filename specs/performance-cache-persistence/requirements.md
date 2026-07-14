# Performance Cache & Persistence Requirements

Status: Draft  
Source documents:

- Superseded `docs/FlipRadar_PRD_vNext.md` (deleted in git history)
- `docs/Performance_Optimization_RFC.md`
- `docs/prd-flipradar-reliability-product-improvement.md`

## Scope

This spec covers the backend-first performance foundation for FlipRadar. It preserves the existing Chrome Extension UI, current provider abstractions, and shared contracts while reducing repeated waits on live external providers.

Out of scope:

- Extension UI redesign
- provider race / parallel multi-provider calls for the same stage
- aggressive timeout-only strategy
- replacing SQLite with Redis/Postgres

## Requirements

### R1 — SQLite storage foundation

WHEN the agent starts or a storage-backed component is initialized, THE system SHALL resolve a SQLite database path from `FLIPRADAR_AGENT_DB_PATH` or default to `~/.flipradar/agent.db`.

WHEN storage is initialized, THE system SHALL create the database parent directory and required tables idempotently.

WHEN a file-backed SQLite database is used, THE system SHALL enable WAL mode where SQLite supports it.

### R2 — Scan job persistence

WHEN an async scan is accepted, THE system SHALL persist a scan job record with `scan_id`, status, timestamps, request context, and latest progress/result JSON.

WHEN scan progress changes, THE system SHALL update durable job state while preserving the current in-memory behavior during the initial rollout.

WHEN the agent is restarted, THE system SHOULD be able to read the latest persisted scan progress/result for diagnostics and future resume behavior.

### R3 — Recognition cache

WHEN a frame is scanned, THE system SHALL compute a frame SHA-256 cache key.

WHEN a recognition cache entry is fresh, THE system SHALL reuse cached recognition results instead of calling the live recognition provider.

WHEN recognition cache is missed, THE system SHALL call the configured recognition provider and store successful usable results with TTL metadata.

Cache hit/miss state SHALL be recorded for diagnostics.

### R4 — Comp cache

WHEN a candidate keyword is priced, THE system SHALL use a canonical keyword-based comp cache key that includes provider ID and evidence kind.

WHEN comp evidence is fresh, THE system SHALL reuse cached evidence instead of calling the live comp provider.

WHEN comp evidence is stale but not expired, THE system SHOULD return stale evidence quickly and schedule refresh after stale-while-revalidate is implemented.

Cache state SHALL distinguish miss, fresh hit, stale hit, and expired.

### R5 — Provider timing diagnostics

WHEN a provider or cache-backed stage runs, THE system SHALL record timing diagnostics including provider ID, stage, status, duration, counts, error code, and cache state.

WHEN enough timing rows exist, THE system SHALL provide a local analyzer that reports latency percentiles, cache hit rate, slow keywords, and provider error counts.

### R6 — Apify async lifecycle

WHEN sold-listing provider latency remains a bottleneck, THE system SHALL add an async Apify run lifecycle behind `FLIPRADAR_APIFY_ASYNC_RUNS=1`.

The existing sync adapter SHALL remain available during migration.

## Acceptance strategy

- Unit tests cover storage initialization, job persistence, recognition cache, comp cache states, timing rows, and provider run lifecycle helpers.
- Existing agent tests remain green.
- No UI contract changes are required for P0.
