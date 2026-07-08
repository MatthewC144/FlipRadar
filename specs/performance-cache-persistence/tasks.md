# Performance Cache & Persistence Tasks

Status: Draft  
Source: `docs/Performance_Optimization_RFC.md` §14

## Tasks

- [x] Step 1 — Add storage foundation
  - Files:
    - `services/agent/src/flipradar_agent/storage.py`
    - `services/agent/tests/test_storage.py`
  - Acceptance:
    - SQLite path resolution exists.
    - Schema initialization is idempotent.
    - Test database support exists.
    - Agent tests pass.

- [x] Step 2 — Add scan job store
  - Files:
    - `services/agent/src/flipradar_agent/jobs.py`
    - `services/agent/tests/test_jobs.py`
  - Acceptance:
    - Create scan job.
    - Save progress.
    - Retrieve progress.
    - Save final result.
    - Initial app integration writes through without breaking existing memory behavior.

- [x] Step 3 — Add recognition cache
  - Files:
    - `services/agent/src/flipradar_agent/cache.py`
    - `services/agent/tests/test_cache.py`
  - Acceptance:
    - Recognition cache get/put.
    - TTL handling.
    - Hit count update.
    - Cache state is recorded for diagnostics.

- [x] Step 4 — Add comp cache
  - Files:
    - `services/agent/src/flipradar_agent/cache.py`
    - `services/agent/tests/test_cache.py`
  - Acceptance:
    - Comp cache get/put.
    - Fresh/stale/expired lookup.
    - Keyword-based keying by provider and evidence kind.

- [x] Step 5 — Integrate cache into pipeline
  - Files:
    - `services/agent/src/flipradar_agent/graph.py`
    - `services/agent/src/flipradar_agent/app.py`
  - Acceptance:
    - Recognition stage checks cache before live provider.
    - Comp stage checks cache before live provider.
    - Existing provider path remains available on miss.
    - Cache-backed stages write SQLite provider timing diagnostics.

- [x] Step 6 — Add timing analyzer
  - File:
    - `services/agent/scripts/analyze_timings.py`
  - Acceptance:
    - Reads SQLite timing rows.
    - Reports latency percentiles, cache hit rate, slow keywords, provider errors, and normalized evidence count.

- [x] Step 7 — Add stale-while-revalidate for comp cache
  - Files:
    - `services/agent/src/flipradar_agent/cache.py`
    - `services/agent/tests/test_cache.py`
  - Acceptance:
    - Stale-but-not-expired comp cache returns stale evidence immediately.
    - Background refresh updates cache through the existing provider path.
    - Duplicate refreshes for the same provider/evidence kind/keyword are suppressed.
    - Refresh success/error writes provider timing diagnostics.

- [x] Step 8 — Add Apify async lifecycle behind flag
  - Files:
    - `services/agent/src/flipradar_agent/apify.py`
    - `services/agent/src/flipradar_agent/provider_runs.py`
  - Acceptance:
    - Start run.
    - Poll run.
    - Fetch dataset items.
    - Normalize result.
    - Persist provider run lifecycle metadata.
    - Existing sync adapter remains available.

- [x] Step 9 — Connect Apify async lifecycle to app-level feature flag
  - Files:
    - `services/agent/src/flipradar_agent/app.py`
    - `services/agent/src/flipradar_agent/apify.py`
    - `services/agent/tests/test_app.py`
    - `services/agent/tests/test_apify.py`
  - Acceptance:
    - `FLIPRADAR_APIFY_ASYNC_RUNS=1` selects async sold provider.
    - Default path remains existing sync sold provider.
    - Async provider supports bounded polling `retrieve(...)` for current graph compatibility.
    - Tests cover app provider selection and async polling retrieve.
