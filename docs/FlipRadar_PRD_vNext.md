# FlipRadar PRD vNext

## Architecture Review & Product Performance Improvement Proposal

Status: Draft  
Owner: FlipRadar project  
Scope: Backend pipeline, agent architecture, provider lifecycle, cache, persistence, performance reliability  
Out of scope: Extension UI redesign, provider race, aggressive hard timeout strategy

---

## 1. Executive Summary

FlipRadar is currently built around a Chrome Extension that captures a Whatnot livestream frame and sends it to a local FastAPI agent. The agent performs product recognition, retrieves pricing evidence from external providers, applies a valuation policy, and returns a scan result.

The current architecture is fundamentally sound. The project already has several strong foundations:

- Chrome Extension + local agent separation
- Shared contract generation from schema into TypeScript and Python
- Progressive scan API
- Provider abstraction for recognition and comps
- Timing/debug logging for provider diagnosis
- Sold-first valuation policy with active listing fallback

The main issue is not UI and not a single defective provider. The main issue is that FlipRadar currently depends too heavily on live external API responses during the critical scan path. External providers such as Google Lens, Serper, SerpAPI, and Apify can be slow, inconsistent, or expensive. Because the product is used in an auction-like decision environment, repeatedly waiting for live external providers creates poor perceived speed and fragile reliability.

This PRD proposes a backend-first improvement plan that does not require Extension UI redesign, does not rely on provider race, and does not depend on very short hard timeouts.

The recommended direction is:

1. Cache recognition results.
2. Cache comp evidence by canonical keyword.
3. Add stale-while-revalidate behavior.
4. Add SQLite-backed scan/job/cache persistence.
5. Move slow provider work into durable background jobs.
6. Replace Apify synchronous actor calls with async actor lifecycle where appropriate.
7. Add performance analytics around cache hit rate, provider latency, and slow queries.

The product goal is not to make slow external APIs magically fast. The product goal is to reduce how often FlipRadar needs to wait for them.

---

## 2. Current Constraints

### 2.1 Extension UI is not being changed

Extension UI is explicitly out of scope for this phase. Existing UI may continue to display the current progressive status and result panel.

### 2.2 Provider race is not allowed

Provider race means calling multiple external providers for the same task and using whichever returns first. This is not acceptable for the current project because it increases:

- API token usage
- credit consumption
- provider cost
- operational complexity

The target design is one selected provider per scan stage, with improved caching and persistence.

### 2.3 Aggressive timeout is not the primary solution

External APIs are often slow. Setting very short timeouts may reduce waiting time but can also produce no result at all. This is not acceptable if the user expects a scan result.

Timeouts should still exist as safety boundaries, but the system should not depend on short timeouts as the main speed strategy.

### 2.4 Current architecture should be preserved

The project should continue to use:

- Chrome Extension
- Local FastAPI agent
- Shared contracts package
- Recognition providers
- Comp providers
- Valuation policy

The goal is incremental evolution, not a rewrite.

---

## 3. Current Architecture

Current high-level flow:

```text
Whatnot livestream
  -> Extension content script
  -> Captured frame
  -> Extension service worker
  -> Local FastAPI agent
  -> Recognition provider
  -> Comp provider
  -> Valuation policy
  -> Scan result
```

Current backend pipeline:

```text
recognize_item
  -> retrieve_comps
  -> calculate_valuation
```

Current progressive flow:

```text
POST /api/v1/scans/async
  -> ScanAccepted
  -> background scan execution
  -> GET /api/v1/scans/{scan_id}
```

The progressive API is a good foundation. However, the underlying external provider work still behaves like a slow live dependency. The system needs durable job state and cache-backed result reuse.

---

## 4. Product Problem Statement

FlipRadar is used during fast product-evaluation moments. Even if the UI remains unchanged, the system should return useful results with less repeated waiting.

Current product problems:

1. Re-scanning the same or similar product can repeat expensive external API calls.
2. If the external provider is slow, the whole result is slow.
3. If the local agent restarts, in-memory progress is lost.
4. Provider timing logs exist, but there is no consolidated performance report.
5. Apify synchronous actor calls block until the actor finishes.
6. No persistent cache means the product cannot improve from previous scans.

---

## 5. Goals

### 5.1 Primary goals

- Reduce average result wait time through cache reuse.
- Reduce external API calls.
- Improve scan reliability across agent restarts.
- Make slow provider work resumable and observable.
- Preserve current Extension UI.
- Preserve existing provider abstractions.

### 5.2 Secondary goals

- Improve debugging of slow scans.
- Provide measurable cache hit rate and provider latency reports.
- Build a foundation for future local sold-comps indexing.

---

## 6. Non-goals

This phase does not include:

- UI redesign
- Provider race
- Multi-provider parallel calling
- Rewriting the agent into a remote backend
- Replacing all providers
- Building a full marketplace database immediately
- Moving from SQLite to Redis/Postgres in the first implementation

---

## 7. Key Product Requirements

### Requirement 1: Recognition cache

The agent should cache recognition results by frame hash.

Recommended key:

```text
sha256(normalized_frame_bytes)
```

Recommended TTL:

```text
30 minutes
```

Expected benefit:

- Avoid repeated Google Lens / Serper / PicImageSearch calls when the same product frame is scanned repeatedly.

Acceptance criteria:

- A repeated scan of the same normalized frame can reuse recognition result.
- Cache hit/miss is logged.
- Cached results are clearly marked internally for diagnostics.

---

### Requirement 2: Comp cache

The agent should cache pricing evidence by canonical comp keyword.

Recommended key:

```text
provider_id + evidence_kind + canonical_comp_keyword(candidate.display_name)
```

Recommended TTL:

```text
active listing cache: 5-15 minutes
sold listing cache: 6-24 hours
```

Expected benefit:

- Avoid repeated Apify / Serper Shopping / SerpAPI Shopping calls for the same product keyword.

Acceptance criteria:

- Same candidate keyword can reuse previous comp evidence.
- Cache hit/miss is logged.
- Cache entry stores provider ID, keyword, evidence kind, created_at, expires_at, and normalized evidence JSON.

---

### Requirement 3: Stale-while-revalidate

If a cache entry exists but is stale, the agent may return stale data immediately and refresh in the background.

Recommended behavior:

```text
fresh cache hit -> return cached result
stale cache hit -> return stale cached result + schedule refresh
cache miss -> call provider normally
```

Expected benefit:

- Users avoid waiting for slow providers when old-but-usable data exists.

Acceptance criteria:

- Stale result includes internal provenance metadata.
- Refresh does not block the user-facing scan.
- Refresh updates cache and provider statistics.

---

### Requirement 4: Durable scan job persistence

Current progress is stored in memory. The agent should persist scan jobs in SQLite.

Minimum job states:

```text
pending
running
recognized
priced_from_cache
waiting_provider
completed
degraded
failed
```

Expected benefit:

- Agent restart does not immediately destroy all scan state.
- Slow scans can be audited and debugged.

Acceptance criteria:

- Each scan creates a persisted job row.
- Progress updates are saved to SQLite.
- `GET /api/v1/scans/{scan_id}` can read from persisted state.

---

### Requirement 5: Async Apify actor lifecycle

The current Apify `run-sync-get-dataset-items` flow starts an actor, waits for it to finish, and returns dataset items in the same HTTP request.

This is convenient but blocks the agent on slow actor completion.

Target behavior:

```text
start actor run
  -> save run_id
  -> poll run/dataset in background
  -> normalize dataset when ready
  -> update comp cache and scan job
```

Expected benefit:

- Agent HTTP request is not blocked by long Apify actor execution.
- Actor work becomes observable and resumable.

Acceptance criteria:

- Apify run ID is persisted.
- Background polling handles running/succeeded/failed/timed out states.
- Dataset results are normalized into existing `PriceEvidence` shape.

---

### Requirement 6: Timing analytics

The existing NDJSON logs should be supplemented with a simple timing analyzer.

Minimum report fields:

- Provider latency p50 / p90 / p95
- Cache hit rate
- Slowest scan jobs
- Error count by provider
- Timeout count by provider
- Normalized evidence count distribution
- Average recognition time
- Average comp retrieval time

Acceptance criteria:

- A script can read debug logs and/or SQLite tables.
- The report identifies the slowest provider and slowest keyword.

---

## 8. Proposed Data Model

### 8.1 `scan_jobs`

```sql
CREATE TABLE scan_jobs (
  scan_id TEXT PRIMARY KEY,
  status TEXT NOT NULL,
  execution_mode TEXT NOT NULL,
  recognition_mode TEXT,
  recognition_adapter TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  completed_at TEXT,
  error_code TEXT,
  error_message TEXT,
  result_json TEXT
);
```

### 8.2 `recognition_cache`

```sql
CREATE TABLE recognition_cache (
  cache_key TEXT PRIMARY KEY,
  frame_sha256 TEXT NOT NULL,
  provider_id TEXT NOT NULL,
  recognition_mode TEXT NOT NULL,
  result_json TEXT NOT NULL,
  created_at TEXT NOT NULL,
  expires_at TEXT NOT NULL,
  hit_count INTEGER NOT NULL DEFAULT 0,
  last_hit_at TEXT
);
```

### 8.3 `comp_cache`

```sql
CREATE TABLE comp_cache (
  cache_key TEXT PRIMARY KEY,
  provider_id TEXT NOT NULL,
  evidence_kind TEXT NOT NULL,
  keyword TEXT NOT NULL,
  evidence_json TEXT NOT NULL,
  created_at TEXT NOT NULL,
  expires_at TEXT NOT NULL,
  stale_after TEXT NOT NULL,
  hit_count INTEGER NOT NULL DEFAULT 0,
  last_hit_at TEXT
);
```

### 8.4 `provider_timings`

```sql
CREATE TABLE provider_timings (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  scan_id TEXT,
  provider_id TEXT NOT NULL,
  stage TEXT NOT NULL,
  keyword TEXT,
  status TEXT NOT NULL,
  duration_ms INTEGER NOT NULL,
  error_code TEXT,
  raw_count INTEGER,
  normalized_count INTEGER,
  created_at TEXT NOT NULL
);
```

### 8.5 `provider_runs`

```sql
CREATE TABLE provider_runs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  scan_id TEXT,
  provider_id TEXT NOT NULL,
  external_run_id TEXT,
  status TEXT NOT NULL,
  request_json TEXT,
  result_json TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  completed_at TEXT,
  error_code TEXT,
  error_message TEXT
);
```

---

## 9. API Behavior

Existing API can remain stable.

### Existing endpoints

```text
POST /api/v1/scans
POST /api/v1/scans/async
GET /api/v1/scans/{scan_id}
GET /api/v1/health
```

### Recommended diagnostic endpoints

These can be added later and hidden behind local-only access.

```text
GET /api/v1/debug/cache/stats
GET /api/v1/debug/provider/stats
GET /api/v1/debug/jobs
```

These are not required for P0 but useful for debugging.

---

## 10. Recommended Roadmap

### P0: Cache and persistence foundation

- Add SQLite database module.
- Add scan job persistence.
- Add recognition cache table and access layer.
- Add comp cache table and access layer.
- Add cache hit/miss logging.
- Keep current API shape.

### P1: Stale-while-revalidate

- Add stale cache return path.
- Add background refresh queue.
- Update provider timing logs with cache metadata.
- Add timing analyzer script.

### P2: Async Apify lifecycle

- Add Apify actor run start flow.
- Persist run ID.
- Poll actor/dataset in background.
- Normalize completed dataset into `PriceEvidence`.
- Store results in comp cache.

### P3: Local comps index

- Store historical sold evidence locally.
- Query local comps first.
- Use external API only when local evidence is insufficient or stale.

---

## 11. Expected Impact

Expected improvements after P0/P1:

- Repeated scan latency decreases significantly.
- External API cost decreases.
- Provider failures become easier to diagnose.
- Agent restarts become less destructive.
- Slow provider calls no longer dominate every repeated scan.

Expected improvements after P2/P3:

- Apify slow runs become background work.
- Sold comps become reusable local data.
- Product reliability improves over time as cache/index grows.

---

## 12. Risks

### Cache staleness

Risk: cached market data may be stale.

Mitigation:

- Use short TTL for active listings.
- Use longer TTL for sold listings.
- Track created_at/expires_at/stale_after.

### Incorrect cache key

Risk: two different products may collapse into same keyword.

Mitigation:

- Include provider ID and evidence kind in cache key.
- Preserve source titles and identity match score.
- Consider adding candidate identity anchors in future cache key.

### SQLite migration complexity

Risk: local schema migrations can become messy.

Mitigation:

- Start with simple versioned migrations.
- Keep database optional for tests.
- Use deterministic schema initialization.

---

## 13. Final Recommendation

Do not attempt to solve slow external APIs primarily with shorter timeouts or provider race.

The correct product strategy is:

```text
Call external providers less often.
Persist slow work.
Reuse previous results.
Refresh stale data in the background.
Measure everything.
```

This keeps API cost controlled while improving perceived performance and long-term reliability.
