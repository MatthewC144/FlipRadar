# Performance Cache & Persistence Design

Status: Draft  
Mode: Lean Industrial  
Related requirements: `requirements.md`

## Design summary

The vNext performance path adds a local SQLite-backed persistence layer under `services/agent`. The first rollout is passive and low risk: introduce durable tables and write-capable components while preserving the current progressive API and existing provider abstractions.

The target flow is:

```text
scan request
  -> persisted scan job
  -> recognition cache lookup
  -> live recognition provider on miss
  -> comp cache lookup
  -> live comp provider on miss/expired
  -> valuation
  -> persisted result and timing rows
```

## Storage module

`flipradar_agent.storage.AgentStorage` owns:

- database path resolution from `FLIPRADAR_AGENT_DB_PATH`
- default path `~/.flipradar/agent.db`
- SQLite schema initialization
- connection helper with `row_factory`, foreign keys, and WAL for file databases

The initial schema includes:

- `scan_jobs`
- `recognition_cache`
- `comp_cache`
- `provider_timings`
- `provider_runs`

This schema intentionally supports future steps before the application starts using every table.

## Rollout phases

### Phase A — Passive persistence

Add storage and scan job persistence. During this phase, app behavior should remain compatible with the existing in-memory progress store.

### Phase B — Cache read path

Add recognition and comp cache lookups. Cache misses continue to use the configured providers. Cache hits are internal diagnostics first and should not require API contract changes.

### Phase C — Stale-while-revalidate

Allow stale-but-not-expired comp evidence to return quickly and refresh in the background.

### Phase D — Async Apify

Add async Apify actor lifecycle behind a feature flag while keeping the existing sync provider available.

## Constraints

- Do not redesign the Extension UI for this phase.
- Do not add provider race.
- Do not rely on very short hard timeouts as the primary speed strategy.
- Do not remove existing NDJSON/debug logs.
- Do not commit provider credentials or raw secret values.

## Current implementation status

- Step 1 storage foundation is implemented in `services/agent/src/flipradar_agent/storage.py`.
- Unit coverage is implemented in `services/agent/tests/test_storage.py`.
- Step 2 scan job persistence is implemented in `services/agent/src/flipradar_agent/jobs.py`.
- Optional app integration writes progress snapshots through `ScanJobStore` while preserving the existing in-memory behavior.
- Step 3 recognition cache is implemented in `services/agent/src/flipradar_agent/cache.py`.
- `CachedRecognitionAdapter` wraps the configured recognition provider when SQLite persistence is enabled, so fresh repeated frame scans can avoid live recognition calls.
- SQLite persistence can be enabled through `FLIPRADAR_ENABLE_SQLITE_PERSISTENCE=1` or by setting `FLIPRADAR_AGENT_DB_PATH`.
- Step 4 comp cache is implemented in `services/agent/src/flipradar_agent/cache.py`.
- `CachedCompProvider` wraps cacheable comp providers when SQLite persistence is enabled, so fresh repeated canonical keyword lookups can avoid live comp provider calls.
- Comp cache distinguishes `miss`, `fresh_hit`, `stale_hit`, and `expired`; the current wrapper only returns fresh hits and refreshes stale/expired entries through the normal provider path. Stale-while-revalidate remains Step 6.
- Step 5 cache pipeline diagnostics/timing integration is implemented with `ProviderTimingStore`.
- Cache wrappers now write SQLite `provider_timings` rows with provider ID, stage, status, duration, keyword where available, raw/normalized counts, error code, and cache state.
- Step 6 timing analyzer is implemented in `services/agent/scripts/analyze_timings.py`.
- The analyzer reads SQLite `provider_timings` and reports provider latency percentiles, cache hit rate, provider errors, slow keywords, and normalized result counts.
- Step 7 stale-while-revalidate is implemented for comp cache in `CachedCompProvider`.
- Stale-but-not-expired comp evidence returns immediately while a daemon background refresh updates the cache through the normal provider path.
- In-memory refresh locks prevent duplicate refreshes for the same provider, evidence kind, and canonical keyword.
- Step 8 Apify async lifecycle is implemented as a companion component, not as the default sold provider path.
- `ApifyRunClient` supports start run, inspect run, and fetch dataset items.
- `ApifySoldListingsAsyncProvider` uses the Memo23 actor input shape and normalization path, and can persist lifecycle metadata through `ProviderRunStore`.
- Existing sync Apify adapters remain available and unchanged as the default path.
- Step 9 app-level async Apify feature flag is implemented.
- When `FLIPRADAR_APIFY_ASYNC_RUNS=1`, the sold provider factory selects `ApifySoldListingsAsyncProvider`; otherwise the existing sync providers remain the default.
- The async provider has a bounded polling `retrieve(...)` path for compatibility with the current graph while preserving the lower-level start/poll/fetch lifecycle for future progressive integration.
