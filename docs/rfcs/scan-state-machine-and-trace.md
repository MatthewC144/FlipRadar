# RFC: Scan State Machine and Trace Semantics

> Status: Draft  
> Date: 2026-08-01  
> Mode: Lean Industrial / production-oriented portfolio  
> Related: `specs/architecture-hardening/tasks.md` Task 9, `docs/runbooks/scan-lifecycle.md`

## Summary

FlipRadar already has a useful progressive scan lifecycle, but the state machine is spread across contracts, LangGraph nodes, `ScanService` background refresh paths, persistence, and Extension view-model code.

This RFC freezes the current semantics before any contract enum churn. The core decision is:

```text
Do not rename, remove, or add required progress fields until the state machine and trace model are centralized behind an additive migration.
```

Near-term implementation should preserve the current user journey:

```text
first usable active-first estimate quickly
→ optional AI / exact-version refinement without blocking that estimate
→ slow sold evidence may upgrade or annotate the result later
```

## Goals

- Define the current public scan/progress states and their UI obligations.
- Separate user-visible progress states from internal LangGraph node names and timing stages.
- Identify contract drift risks before changing `ScanProgressResult.state`, `StageTiming.stage`, or diagnostics fields.
- Propose an additive trace migration that improves observability without breaking the Extension or generated contracts.

## Non-goals

- This RFC does not change the API schema.
- This RFC does not change LangGraph routing behavior.
- This RFC does not add SSE/WebSocket streaming.
- This RFC does not change recognition, pricing, valuation, or verifier policies.
- This RFC does not introduce bidding or transaction automation.

## Current state producers

| Layer | Current responsibility | Important files |
|---|---|---|
| API contract | Defines `ScanAccepted`, `ScanProgressResult.state`, `StageTiming.stage`, diagnostics shape | `packages/contracts/schema/api.schema.json` |
| API route | Creates async job, returns `captured`, starts background scan and refresh tasks | `services/agent/src/flipradar_agent/api/routes/scans.py` |
| Scan service | Saves progress, prepends `subject_crop` timing, handles fast progress, AI refinement, late sold refresh, identity correction | `services/agent/src/flipradar_agent/scan_service.py` |
| LangGraph workflow | Emits progress from recognition, comp retrieval, valuation, verifier, repricing, degraded exits | `services/agent/src/flipradar_agent/graph.py` |
| Extension transport | Polls by `scan_id`, suppresses stale sequence updates | `apps/extension/src/api/agent.ts`, `apps/extension/src/main.ts` |
| Extension view model | Maps progress states into dashboard/history labels and terminal behavior | `apps/extension/src/view-models/dashboard.ts` |

## Current public state semantics

`ScanProgressResult.state` is a user-visible lifecycle state. It is not the same thing as a LangGraph node, provider status, or timing stage.

| State | Terminal | Typical sequence | Current producer | Meaning | UI obligation |
|---|---:|---:|---|---|---|
| `captured` | No | 0 | API route / `ScanService.capture()` | Frame accepted and job created | Show captured/pending state; polling continues |
| `recognized` | No | 1 | LangGraph `recognize_item` | Candidate list available | Show candidates and confidence; pricing may still be pending |
| `fast_priced` | No | 2 | LangGraph `retrieve_comps`, or `ScanService.save_fast_progress()` | First usable pricing/evidence snapshot exists, usually active-first | Show usable estimate immediately; do not wait for sold |
| `verification_pending` | No | 3 | LangGraph `calculate_valuation` | Valuation exists and optional candidate verifier is running | Keep fast estimate visible; continue polling |
| `verified` | Yes | 4+ / 6 | LangGraph verifier or AI refinement | Optional verifier/refinement completed without requiring further polling | Show refined/verifier status; stop polling |
| `repricing` | No | 4 / 5 | LangGraph verifier/repriced comp retrieval | Verifier selected a different candidate and repricing is underway | Keep previous estimate visible; continue polling |
| `sold_priced` | No / reserved | reserved | Not currently emitted | Reserved for future finer-grained late sold UI | Do not build new UX assumptions until formally promoted |
| `completed` | Yes | 3+ / 4+ | LangGraph valuation or late sold refresh | Terminal usable result, possibly upgraded from active to sold | Show final available result; stop polling |
| `degraded` | Yes | any | Graph or `ScanService` failure/insufficient evidence path | Hard failure or no usable valuation, may include partial evidence | Show partial sections, warnings, and actionable reason; stop polling |

### Current terminal-state rule

The Extension currently treats only these states as terminal:

```text
completed, verified, degraded
```

Therefore `fast_priced`, `verification_pending`, `repricing`, and reserved `sold_priced` must not be emitted as final states unless the Extension terminal policy is explicitly changed.

## Current transitions

```mermaid
stateDiagram-v2
    [*] --> "captured"
    "captured" --> "recognized": recognition success
    "captured" --> "degraded": recognition error / no candidate
    "recognized" --> "fast_priced": evidence retrieved
    "recognized" --> "degraded": pricing identity gate or comp failure
    "fast_priced" --> "verification_pending": low/medium-confidence valuation needs verifier
    "fast_priced" --> "completed": high-confidence valuation or no verifier needed
    "verification_pending" --> "verified": verifier confirms or no material repricing
    "verification_pending" --> "repricing": verifier selects different candidate
    "repricing" --> "verified": repricing completed or failed with fast estimate retained
    "fast_priced" --> "completed": late sold succeeds or active estimate retained
    "fast_priced" --> "degraded": late sold/active evidence cannot produce usable result
    "verified" --> "completed": late sold may still upgrade persisted progress
    "completed" --> [*]
    "verified" --> [*]
    "degraded" --> [*]
```

### Important nuance: sequence and background refresh

`sequence` is the conflict-resolution mechanism. Clients should only apply
strictly newer progress snapshots for the same `scan_id`; older or
equal-sequence payloads are treated as stale. Different `scan_id` values are
tracked independently.

Current notable sequence behavior:

- Initial async accept/capture uses sequence `0`.
- Recognition success uses sequence `1`.
- First comp retrieval / fast price uses sequence `2`.
- Valuation usually uses sequence `3`.
- Verifier and repricing use higher sequences.
- Late sold refresh uses `max(current.sequence + 1, 4)` and may update a scan after a fast active estimate.
- Late sold refresh and AI evidence refinement must re-check the latest saved
  product identity and pricing query context before writing a background result.
  If a user correction changed the effective query payload while the background
  work was running, the stale result is discarded.

The user-facing state can move from a terminal-looking business outcome to a later upgraded snapshot. For example, a fast active estimate may become a sold-backed `completed` result after the late sold provider finishes.

## Timing stages vs progress states

`StageTiming.stage` is a stage-level performance trace. It should not be treated as the public lifecycle state.

Current stages:

| Stage | Meaning | Public-state impact |
|---|---|---|
| `subject_crop` | Optional/disabled-by-default frame crop pre-processing | Adds timing/warning only; no public state |
| `recognize_item` | Recognition provider call and candidate construction | May emit `recognized` or `degraded` |
| `normalize_identity` | Title/candidate normalization into identity fields | Internal trace only |
| `build_pricing_query_plan` | Pricing query/anchor construction and identity gate | May emit `degraded` if identity is insufficient |
| `retrieve_comps` | Active or sold evidence provider retrieval | May emit `fast_priced` or `degraded`; late sold also uses this timing |
| `verify_evidence_relevance` | Evidence filtering / relevance verifier | Internal trace; AI refinement may append this timing later |
| `calculate_valuation` | Valuation policy | May emit `verification_pending`, `completed`, or `degraded` |
| `verify_candidate` | Optional exact-version verifier | May emit `verified` or `repricing` |
| `retrieve_repriced_comps` | Repricing evidence retrieval after verifier changes candidate | May keep `repricing` or degrade to retained fast estimate |
| `calculate_repriced_valuation` | Repriced valuation | Usually emits `verified` |

## Current trace surfaces

FlipRadar currently exposes four trace-like surfaces:

1. `timings[]`: ordered stage timing records.
2. `diagnostics`: current snapshot of provider/cache/query/evidence status.
3. `evidence_decisions[]`: accepted/rejected evidence relevance explanations.
4. Extension copy-diagnostics payload: derived support bundle for user debugging.

These are useful, but they do not yet answer every workflow question cleanly:

- Which component emitted this progress snapshot: graph, late sold refresh, AI refinement, identity correction, or API fallback?
- Was a state transition user-visible, provider-visible, or only diagnostic?
- Which prior sequence did a late refresh derive from?
- Which timing stage caused the current public state?
- Is a state reserved, active, deprecated, or terminal?

## Invariants

These rules should remain true unless a future accepted RFC explicitly changes them.

1. A scan is keyed by `scan_id`; progress conflict resolution is keyed by `scan_id + sequence`.
2. `sequence` must be monotonic for each scan.
3. Public states are coarse user-facing lifecycle states, not internal graph node names.
4. `completed`, `verified`, and `degraded` are terminal for client polling.
5. `fast_priced` means the UI may show a useful estimate immediately.
6. Optional verifier / AI refinement must not block the first usable estimate.
7. Late sold evidence may upgrade or annotate the result after fast active pricing.
8. Active asking prices must never be presented as sold market value.
9. Low recognition confidence alone must not stop pricing; pricing stops only when identity/evidence gates cannot produce a safe query or usable evidence.
10. Rejected evidence must not enter valuation.
11. `subject_crop` is a timing stage, not a public progress state.
12. FlipRadar remains decision support only; no auto-bidding or auto-ordering state may be added.

## Contract risks

### Risk 1: reserved enum values look active

`sold_priced` exists in the contract and generated types but is not currently emitted. This is acceptable only if it remains explicitly documented as reserved.

Recommended next action: either define and test `sold_priced` before emitting it, or keep it reserved until late sold UI needs a distinct intermediate state.

### Risk 2: state names overlap with evidence source names

`fast_priced`, `sold_priced`, and `completed` can be misunderstood as price-source labels. Price source should remain in diagnostics/valuation (`active_listing_proxy`, `sold_transaction`, `mixed`, `none`), not inferred only from lifecycle state.

### Risk 3: `verified` is terminal but late sold may still update

The current system can persist late sold updates after prior snapshots. If the Extension has already stopped polling on `verified`, it may not see later late-sold upgrades unless a future push/refresh mechanism is added.

Recommended next action: document this as acceptable for current polling UX, or add a separate background refresh affordance later.

### Risk 4: adding enum states is not harmless

Because generated TypeScript uses literal unions, adding a new enum state requires coordinated backend contract generation, Extension type handling, tests, and copy updates.

## Proposed additive trace model

Do not replace current fields. Add optional trace fields in a future task.

Candidate future contract additions:

```text
ScanProgressResult.trace_summary?: ProgressTraceSummary
ScanProgressResult.trace_events?: ProgressTraceEvent[]
```

Suggested `ProgressTraceSummary` fields:

| Field | Purpose |
|---|---|
| `lifecycle_phase` | Coarser phase such as `capture`, `recognition`, `pricing`, `verification`, `late_sold`, `terminal` |
| `emitted_by` | `api_route`, `langgraph`, `scan_service`, `identity_correction`, `late_sold_refresh`, `ai_refinement` |
| `state_reason` | Short stable reason such as `recognition_success`, `active_fast_estimate_ready`, `sold_upgrade_completed`, `identity_gate_failed` |
| `parent_sequence` | Sequence this snapshot derived from, when applicable |
| `terminal` | Explicit terminal boolean so clients do not duplicate state lists forever |
| `user_visible` | Whether this snapshot should update the main dashboard |

Suggested `ProgressTraceEvent` fields:

| Field | Purpose |
|---|---|
| `sequence` | Snapshot sequence |
| `stage` | Optional `StageTiming.stage` value |
| `state` | Public state after the event |
| `status` | `success`, `skipped`, `error`, or `running` |
| `duration_ms` | Stage duration when known |
| `provider` | Provider/adapter id when relevant |
| `cache_state` | Recognition/comp cache state when relevant |
| `evidence_counts` | Active/sold/raw/accepted/rejected counts |
| `reason_code` | Stable diagnostic code |

This allows richer debugging without forcing the dashboard to infer lifecycle semantics from timing arrays and diagnostics snapshots.

## Migration plan

### Step 1 — RFC only

Complete this RFC and keep the runtime unchanged.

Acceptance:

- RFC exists in `docs/rfcs/`.
- Architecture hardening Task 9 is marked complete.
- Contract drift check remains green.

### Step 2 — Centralize progress semantics in backend code

Create a backend progress projection module, for example:

```text
services/agent/src/flipradar_agent/workflow/progress.py
```

Responsibilities:

- Define active/reserved/terminal progress states.
- Create `ScanProgressResult` snapshots from graph/service events.
- Own sequence policy helpers.
- Keep `sold_priced` reserved unless a test-backed transition is added.

Acceptance:

- Existing progress tests still pass.
- No contract schema change.
- `graph.py` and `scan_service.py` stop duplicating terminal/sequence assumptions.

Status: first implementation completed on 2026-08-01 via `services/agent/src/flipradar_agent/workflow/progress.py`. Follow-up extraction can continue moving node-specific progress semantics out of `graph.py`, but state policy, sequence helpers, stage timing, and `ScanProgressResult` projection are now centralized.

### Step 3 — Add optional trace contract

Add optional `trace_summary` and/or `trace_events` fields to `ScanProgressResult` and possibly `ScanResult`.

Rules:

- Fields must be optional.
- Existing clients must render unchanged if trace is absent.
- `additionalProperties: false` remains in schema.
- Generated TS/Python contracts and contract drift check must pass.

Status: first additive contract completed on 2026-08-01 with optional `ProgressTraceSummary` and `trace_summary` on both `ScanResult` and `ScanProgressResult`. Full `trace_events[]` remains intentionally deferred.

### Step 4 — Populate trace from backend

Populate trace from LangGraph and `ScanService` after the contract is additive.

Acceptance:

- Copy diagnostics includes trace summary.
- Tests cover recognition failure, fast active estimate, verifier repricing, late sold upgrade, and identity correction.

### Step 5 — Extension consumes explicit terminal flag

Once `trace_summary.terminal` exists, Extension can prefer that field and keep a fallback state list for older Agent versions.

Acceptance:

- Extension polling tests cover old progress without trace and new progress with trace.
- Unknown future non-terminal states do not prematurely stop polling.

## State change rules for future RFCs

Before changing `ScanProgressResult.state` enum:

1. Add or update an RFC section documenting the state.
2. Define terminal/non-terminal behavior.
3. Define producer and sequence policy.
4. Define UI copy and dashboard behavior.
5. Add backend progress tests.
6. Add Extension polling/view-model tests.
7. Regenerate contracts.
8. Update `docs/runbooks/scan-lifecycle.md`.

## Immediate decisions

- Keep `sold_priced` reserved; do not emit it yet.
- Keep terminal states as `completed`, `verified`, and `degraded`.
- Keep active-first UX: `fast_priced` and `verification_pending` must display useful active estimate data when available.
- Keep trace additions additive and optional.
- Treat `StageTiming` as performance telemetry, not lifecycle state.

## Open questions

1. Should late sold refresh wake the Extension after `verified`, or is history/next poll enough for the current user journey?
2. Should identity correction emit a distinct public state, or should it remain a `repricing`/`completed` update with `emitted_by=identity_correction` in trace?
3. Should `sold_priced` be removed in a future major contract, or promoted into an active state when late sold UI becomes more granular?
4. Should trace events be persisted in SQLite as full event history or only as latest progress snapshots?

## Review checklist

- [x] Documents current contract states.
- [x] Documents current terminal polling rule.
- [x] Documents current stage timing vs lifecycle-state distinction.
- [x] Documents reserved `sold_priced` behavior.
- [x] Proposes additive migration before schema churn.
- [x] Preserves active-first, sold-late, verifier-non-blocking UX.
