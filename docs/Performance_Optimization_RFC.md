# FlipRadar Performance Optimization RFC

## Backend Cache, Persistence, and External Provider Lifecycle

Status: Draft  
Related planning docs: superseded performance/reliability planning artifacts were removed from the public repository; the current public summary is this RFC plus `docs/BENCHMARKS.md`.
Scope: `services/agent`, provider lifecycle, cache, scan persistence, diagnostics  
Out of scope: Extension UI redesign, provider race, aggressive timeout-only strategy

---

## 1. Summary

This RFC translates the performance proposal into an engineering implementation plan.

The current system already has progressive scan APIs and provider-level timing logs, but scan execution still depends heavily on slow live external provider responses. This RFC proposes adding a local persistence layer, cache layer, stale-while-revalidate behavior, and async external provider lifecycle support.

The core principle is:

```text
Do not make every scan wait for every external provider.
Reuse known results when possible.
Persist slow work when live calls are unavoidable.
```

---

## 2. Constraints

The implementation must respect the following constraints:

1. Extension UI should not be redesigned in this phase.
2. Provider race should not be introduced because it increases token/API/credit cost.
3. Very short hard timeouts should not be used as the primary speed solution.
4. Current contracts architecture should be preserved.
5. Current provider abstractions should be preserved where possible.
6. SQLite is preferred for local persistence in the first version.

---

## 3. Current Code Areas

Expected files and modules affected:

```text
services/agent/src/flipradar_agent/app.py
services/agent/src/flipradar_agent/graph.py
services/agent/src/flipradar_agent/recognition.py
services/agent/src/flipradar_agent/comp.py
services/agent/src/flipradar_agent/apify.py
services/agent/src/flipradar_agent/shopping.py
services/agent/tests/
packages/contracts/schema/api.schema.json
```

Likely new files:

```text
services/agent/src/flipradar_agent/storage.py
services/agent/src/flipradar_agent/cache.py
services/agent/src/flipradar_agent/jobs.py
services/agent/src/flipradar_agent/provider_runs.py
services/agent/scripts/analyze_timings.py
services/agent/tests/test_cache.py
services/agent/tests/test_storage.py
services/agent/tests/test_jobs.py
```

---

## 4. Proposed Architecture

### 4.1 New execution model

Current simplified model:

```text
scan request
  -> recognition provider
  -> comp provider
  -> valuation
  -> result
```

Proposed model:

```text
scan request
  -> create persisted scan job
  -> try recognition cache
  -> call recognition provider only on cache miss
  -> try comp cache
  -> call comp provider only on cache miss
  -> calculate valuation
  -> persist result
  -> optionally schedule background refresh
```

### 4.2 Cache-assisted flow

```text
Frame
  -> normalized frame hash
  -> recognition cache lookup
    -> hit: use cached candidates
    -> miss: call recognition provider and store result

Candidate
  -> canonical keyword
  -> comp cache lookup
    -> fresh hit: use cached evidence
    -> stale hit: use cached evidence and refresh in background
    -> miss: call comp provider and store evidence
```

---

## 5. SQLite Storage Module

### 5.1 Add `storage.py`

Responsibilities:

- Resolve database path.
- Initialize schema.
- Provide connection helper.
- Support tests with temporary database path.

Recommended environment variable:

```text
FLIPRADAR_AGENT_DB_PATH
```

Default:

```text
~/.flipradar/agent.db
```

### 5.2 Storage API sketch

```python
class AgentStorage:
    def __init__(self, path: Path): ...
    def initialize(self) -> None: ...
    def connect(self) -> sqlite3.Connection: ...
```

Use SQLite WAL mode if possible:

```sql
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;
```

---

## 6. Scan Job Persistence

### 6.1 Add `jobs.py`

Responsibilities:

- Create scan job.
- Update scan job status.
- Store latest progress/result JSON.
- Read scan progress by scan_id.

### 6.2 Job states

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

### 6.3 Minimal API sketch

```python
class ScanJobStore:
    def create_job(self, request: ScanRequest) -> None: ...
    def save_progress(self, progress: ScanProgressResult) -> None: ...
    def save_result(self, result: ScanResult) -> None: ...
    def get_progress(self, scan_id: str) -> ScanProgressResult | None: ...
```

### 6.4 App integration

Current `progress_store: dict[str, ScanProgressResult]` should be replaced or wrapped:

```python
class ProgressRepository:
    def __init__(self, memory_store, job_store): ...
    def save(progress): ...
    def get(scan_id): ...
```

Initial implementation may write to both memory and SQLite, then later remove memory reliance.

---

## 7. Recognition Cache

### 7.1 Add `cache.py`

Recognition cache key:

```text
recognition:{provider_id}:{frame_sha256}
```

Frame hash should be calculated after any frame normalization/resizing step. If normalization is not yet implemented, use raw frame hash first and add normalized hash later.

### 7.2 Data to store

- cache_key
- frame_sha256
- provider_id
- recognition_mode
- result_json
- created_at
- expires_at
- hit_count
- last_hit_at

### 7.3 Recognition cache API sketch

```python
class RecognitionCache:
    def get(self, provider_id: str, frame_sha256: str) -> RecognitionResult | None: ...
    def put(self, provider_id: str, frame_sha256: str, result: RecognitionResult, ttl_seconds: int) -> None: ...
```

### 7.4 Graph integration

In `recognize_item`:

```text
compute frame_sha256
check recognition cache
if hit:
  return cached candidates with timing status cache_hit
else:
  call provider
  store result
```

Stage timing status examples:

```text
cache_hit
success
error
```

---

## 8. Comp Cache

### 8.1 Cache key

```text
comp:{provider_id}:{evidence_kind}:{canonical_keyword_hash}
```

Do not use raw candidate title directly as the only key. Store raw keyword for diagnostics, but hash it in key if needed.

### 8.2 TTL recommendation

```text
active_listing_proxy: 5-15 minutes
sold_transaction: 6-24 hours
```

### 8.3 Data to store

- cache_key
- provider_id
- evidence_kind
- keyword
- evidence_json
- created_at
- stale_after
- expires_at
- hit_count
- last_hit_at

### 8.4 Cache states

```text
miss
fresh_hit
stale_hit
expired
```

### 8.5 Comp cache API sketch

```python
class CompCache:
    def get(self, provider_id: str, evidence_kind: str, keyword: str) -> CacheLookup[list[PriceEvidence]]: ...
    def put(self, provider_id: str, evidence_kind: str, keyword: str, evidence: list[PriceEvidence], ttl_seconds: int, stale_after_seconds: int) -> None: ...
```

`CacheLookup` should include:

```python
@dataclass(frozen=True)
class CacheLookup[T]:
    state: Literal["miss", "fresh_hit", "stale_hit", "expired"]
    value: T | None
```

---

## 9. Stale-While-Revalidate

### 9.1 Behavior

If comp cache is fresh:

```text
return cached evidence
```

If comp cache is stale but not expired:

```text
return stale evidence immediately
schedule background refresh
```

If cache is missing or expired:

```text
call provider normally
```

### 9.2 Background refresh

Initial implementation can use FastAPI `BackgroundTasks` or an internal threadpool task. Long term, a simple local queue is preferable.

Refresh should:

1. Call provider.
2. Normalize evidence.
3. Update comp cache.
4. Save provider timing.
5. Update scan job if scan_id is still relevant.

### 9.3 Avoid duplicate refreshes

Add a simple lock table or in-memory lock:

```text
refresh_lock:{provider_id}:{keyword}
```

This prevents multiple simultaneous refreshes for the same keyword.

---

## 10. Apify Async Lifecycle

### 10.1 Current issue

Current Apify adapters use `run-sync-get-dataset-items`, which means:

```text
start actor
wait for actor completion
return dataset items in the same HTTP request
```

This is simple but slow because the agent waits for the actor to finish.

### 10.2 Target lifecycle

New async flow:

```text
POST /v2/actors/{actor_id}/runs
  -> returns run_id
poll /v2/actor-runs/{run_id}
  -> wait until SUCCEEDED / FAILED / TIMED-OUT
fetch dataset items
  -> normalize evidence
  -> store comp cache
```

### 10.3 New adapter shape

Do not immediately replace existing adapter. Add an async-capable companion component:

```python
class ApifyRunClient:
    def start_run(self, actor_id: str, input_json: dict) -> ProviderRun: ...
    def get_run(self, run_id: str) -> ProviderRunStatus: ...
    def get_dataset_items(self, dataset_id: str) -> list[dict]: ...
```

Then implement:

```python
class ApifySoldListingsAsyncProvider:
    def start(self, query: CompQuery) -> ProviderRun: ...
    def collect(self, run: ProviderRun) -> list[PriceEvidence]: ...
```

### 10.4 Migration path

Phase 1:

- Keep existing sync adapters.
- Add cache in front of them.

Phase 2:

- Add async Apify implementation behind feature flag.

Feature flag:

```text
FLIPRADAR_APIFY_ASYNC_RUNS=1
```

Phase 3:

- Make async Apify default for sold providers.

---

## 11. Provider Timing and Diagnostics

### 11.1 Preserve existing NDJSON logs

Do not remove current debug logs.

### 11.2 Add SQLite timing rows

Every provider call should record:

- scan_id
- provider_id
- stage
- keyword
- status
- duration_ms
- error_code
- raw_count
- normalized_count
- cache_state

### 11.3 Add timing analyzer

New script:

```text
services/agent/scripts/analyze_timings.py
```

Input options:

```text
--db ~/.flipradar/agent.db
--debug-dir ./debug-captures
```

Output:

```text
Provider latency p50/p90/p95
Cache hit rate
Slowest keywords
Error count by provider
Timeout count by provider
Average normalized evidence count
```

---

## 12. Contracts Changes

Avoid large contract changes in P0.

Optional later additions to `ScanProgressResult`:

```text
cache_state
partial_source
is_stale
next_refresh_expected
```

However, for P0, these can remain internal diagnostics only.

---

## 13. Test Plan

### 13.1 Unit tests

Add tests for:

- SQLite initialization
- scan job create/update/read
- recognition cache hit/miss
- comp cache fresh/stale/expired states
- stale-while-revalidate scheduling
- timing row insertion

### 13.2 Integration tests

Add tests for:

- repeated scan uses recognition cache
- repeated keyword uses comp cache
- stale comp cache returns stale evidence and schedules refresh
- provider error still records timing

### 13.3 Regression tests

Ensure existing tests still pass:

```bash
pnpm test
```

Agent-specific:

```bash
PYTHONPATH=services/agent/src:packages/contracts/generated/python services/agent/.venv/bin/python -m unittest discover -s services/agent/tests
```

---

## 14. Implementation Plan

### Step 1: Add storage foundation

Files:

```text
services/agent/src/flipradar_agent/storage.py
services/agent/tests/test_storage.py
```

Deliverables:

- SQLite path resolution
- schema initialization
- test database support

### Step 2: Add scan job store

Files:

```text
services/agent/src/flipradar_agent/jobs.py
services/agent/tests/test_jobs.py
```

Deliverables:

- create job
- save progress
- retrieve progress
- save final result

### Step 3: Add recognition cache

Files:

```text
services/agent/src/flipradar_agent/cache.py
services/agent/tests/test_cache.py
```

Deliverables:

- recognition cache get/put
- TTL handling
- hit count update

### Step 4: Add comp cache

Same file or separate module:

```text
services/agent/src/flipradar_agent/cache.py
```

Deliverables:

- comp cache get/put
- fresh/stale/expired lookup
- keyword-based keying

### Step 5: Integrate cache into pipeline

Files:

```text
services/agent/src/flipradar_agent/graph.py
services/agent/src/flipradar_agent/app.py
```

Deliverables:

- cache-aware recognition stage
- cache-aware comp stage
- preserve existing provider path for misses

### Step 6: Add timing analyzer

Files:

```text
services/agent/scripts/analyze_timings.py
```

Deliverables:

- report from SQLite provider timings
- optionally read NDJSON logs

### Step 7: Add Apify async lifecycle behind flag

Files:

```text
services/agent/src/flipradar_agent/apify.py
services/agent/src/flipradar_agent/provider_runs.py
```

Deliverables:

- start run
- poll run
- fetch dataset items
- normalize result
- update cache

---

## 15. Rollout Strategy

### Phase A: Passive persistence

Write scan jobs and timings to SQLite while preserving existing memory behavior.

Risk: low.

### Phase B: Cache read path

Enable recognition and comp cache reads.

Risk: medium. Must validate cache key quality.

### Phase C: Stale-while-revalidate

Enable stale cache return and background refresh.

Risk: medium. Must avoid duplicate refreshes.

### Phase D: Async Apify

Enable async Apify behind feature flag.

Risk: medium-high. Requires careful provider state handling.

---

## 16. Success Metrics

Track these metrics before and after rollout:

- recognition cache hit rate
- comp cache hit rate
- average scan duration
- p90 scan duration
- provider call count per scan
- Apify call count per day
- average Apify duration
- provider error rate
- normalized evidence count

Expected P0/P1 improvement:

```text
Repeated scan latency: significantly lower
External API call count: lower
Debuggability: higher
Agent restart resilience: higher
```

---

## 17. Open Questions

1. Should stale sold comps be shown as normal evidence or internally marked as stale?
2. What TTL should be used for different product categories?
3. Should cache be cleared manually through a debug endpoint?
4. Should frame normalization happen before recognition cache keying?
5. Should SQLite be included in test setup by default?

---

## 18. Final Recommendation

Implement cache and persistence before changing providers.

Recommended immediate sequence:

```text
1. SQLite storage
2. scan_jobs persistence
3. recognition_cache
4. comp_cache
5. timing analyzer
6. stale-while-revalidate
7. Apify async runs
```

This sequence improves speed and reliability without increasing provider token/API cost and without requiring Extension UI changes.
