# FlipRadar Scan Lifecycle Runbook

> Status: Production-oriented operational baseline  
> Date: 2026-07-19  
> Related history: public specs removed; see `docs/PROJECT-LOG.md` for the original task trail.
> Related RFC: `docs/rfcs/scan-state-machine-and-trace.md`
> Related policy: `docs/provider-budget-policy.md`

## Purpose

This runbook explains the current scan lifecycle so future backend, frontend, and AI-verifier work can reason about the same state machine.

FlipRadar optimizes for a live-auction journey:

```text
show the first usable estimate quickly
→ keep slow sold verification in the background
→ preserve the fast estimate if optional refinement fails
```

## API paths

### Synchronous scan

`POST /api/v1/scans`

- Runs the scan path inside the request.
- Still emits internal progress snapshots through `ScanService`.
- Returns a terminal `ScanResult`.

### Progressive async scan

`POST /api/v1/scans/async`

- Creates a `ScanAccepted` response with state `captured`.
- Runs recognition/pricing in a background task.
- Client polls `GET /api/v1/scans/{scan_id}`.
- Uses monotonic `sequence` to prevent older responses from overwriting newer UI state.

## State machine

| State | Sequence | Meaning | User-facing behavior |
|---|---:|---|---|
| `captured` | 0 | Frame accepted by Agent | UI can show captured frame/pending state |
| `recognized` | 1 | Recognition produced candidates | UI can show candidate(s), confidence, and risk |
| `fast_priced` | 2 | First usable active/sold evidence path produced a fast estimate | UI should show active-first decision card immediately |
| `verification_pending` | 3+ | Fast estimate exists and optional verifier may run | UI must not hide or block the fast estimate |
| `verified` | 3+ | Verifier finished without material repricing | UI updates verifier status/risk only |
| `repricing` | 3+ | Verifier selected a materially different candidate | UI can show repricing pending while keeping previous estimate visible |
| `sold_priced` | reserved | Sold evidence was retrieved but final valuation is not yet emitted | Reserved for future finer-grained late sold UI |
| `completed` | 3 or 4 | Terminal success or usable degraded-success with preserved estimate | UI shows final available result |
| `degraded` | terminal | No usable estimate or a hard stage failure | UI shows partial sections and retry/actionable reason |

Current late sold refresh usually updates from `fast_priced` to `completed` with a higher sequence, not `sold_priced`.

## Allowed transitions and update ownership

Every progress update must preserve the same `scan_id` and advance the
per-scan `sequence` before the Extension treats it as newer UI state.

| From | Allowed next states | Owner | Allowed field updates |
|---|---|---|---|
| `captured` | `recognized`, `degraded` | recognition workflow | candidates, recognition diagnostics, recognition timing, hard recognition errors |
| `recognized` | `fast_priced`, `degraded` | comp retrieval / identity gate | evidence, pricing query plan, identity diagnostics, comp timing, pricing errors |
| `fast_priced` | `verification_pending`, `completed`, `degraded` | valuation / optional verifier routing | valuation, warnings, verifier status, terminal diagnostics |
| `verification_pending` | `verified`, `repricing`, `degraded` | candidate verifier | candidate verification, selected candidate order, repricing decision, verifier diagnostics |
| `repricing` | `verified`, `degraded` | repriced comp + valuation path | corrected candidate pricing evidence, repriced valuation, warnings, diagnostics |
| `fast_priced` / `verified` / `completed` | `completed` | late sold refresh | sold evidence, sold valuation, late-sold warnings, timing, sold provider diagnostics |
| any current scan state | `completed`, `degraded` | user identity correction | product identity, pricing query plan, evidence, valuation or safe suppression, correction diagnostics |

The workflow layer owns state transitions. Provider adapters may expose evidence,
latency, cache state, and errors, but they must not decide final valuation safety.
Valuation consumes accepted evidence only.

## Stale update and correction invalidation rules

Stale protection has two layers:

1. **Extension UI gate**: for each `scan_id`, the client applies only strictly
   newer `sequence` values. Older or equal-sequence payloads for the same scan
   are ignored. Different `scan_id` values are tracked independently.
2. **Agent background guard**: late sold refresh and AI evidence refinement check
   that the product identity and pricing query context they started from still
   match the latest saved scan progress before writing a result. If a user
   identity correction has changed the query context, the stale background
   result is discarded.

Identity correction is a versioned pricing-context change even when the static
`query_version` string is unchanged. The invalidation key is the effective
identity/query payload, especially `pricing_query_plan.primary_query`,
`required_anchors`, and related query fields.

Required rules:

- A background update must be tied to the same `scan_id` it started from.
- A background sold refresh must not overwrite a newer user correction.
- A background AI evidence refinement must not overwrite a newer user correction.
- A candidate verifier or sold refresh result computed from an older candidate
  or query context must not replace the latest corrected pricing result.
- A degraded result may carry diagnostics, warnings, and partial evidence, but
  unsafe valuation remains suppressed.
- Terminal failures should preserve any safe partial data already produced.

## Active-first / sold-late flow

When an active provider is configured:

```text
captured
→ recognized
→ active provider result
→ fast_priced
→ background sold provider refresh
   ├─ sufficient relevant sold evidence → completed with sold valuation
   ├─ sold provider failure → completed with active estimate + warning
   └─ insufficient relevant sold evidence → completed/degraded depending on active estimate availability
```

The UI must treat `fast_priced` with active evidence as useful, not as a loading-only state.

## Verifier flow

Verifier is a refinement path:

```text
fast estimate available
→ optional verifier
   ├─ confirms top candidate → update verification status
   ├─ ambiguous/disabled/fails → preserve fast estimate + warning
   └─ selects different material candidate → repricing branch
```

Verifier must not block the first usable estimate.

Provider timeout and blocking ownership are defined in
`docs/provider-budget-policy.md`. This runbook owns lifecycle transitions; the
provider budget policy owns stage budgets and whether a stage may block the
first usable estimate.

## Diagnostics expectations

Every meaningful scan snapshot should preserve:

- selected candidate name;
- selected pricing keyword;
- recognition/provider/cache state;
- active/sold evidence counts;
- sold raw/accepted/rejected counts where available;
- sold rejection reasons where available;
- stage timings;
- verifier requested/effective/fallback provider.

The support copy payload in the Extension should be enough to answer:

```text
Was the issue recognition, query generation, active provider, sold provider, evidence filtering, cache, verifier, or UI rendering?
```

## Troubleshooting guide

| Symptom | First place to inspect |
|---|---|
| No candidate | `diagnostics.ai_identity_status`, recognition timing, captured frame |
| Active price appears but UI waits | progress state should be `fast_priced`; verify client does not wait for sold late refresh |
| Sold provider returned data but no sold price | `sold_raw_count`, `sold_accepted_count`, `sold_rejected_count`, `sold_rejection_reasons` |
| Wrong sold price | accepted sold evidence titles and identity match; update relevance fixtures |
| Verifier requested OpenAI but deterministic used | `requested_verifier_provider`, `effective_verifier_provider`, `verifier_fallback_reason` |
| Result disappears after restart | SQLite/in-memory ownership; see `docs/decisions/progress-persistence-ownership.md` |

## Guardrails

- Never make low recognition confidence alone stop pricing.
- Never make optional verifier block fast estimate.
- Never let rejected sold evidence enter valuation.
- Never present active asking prices as sold market value.
- Never add transaction/bidding actions to the graph.
