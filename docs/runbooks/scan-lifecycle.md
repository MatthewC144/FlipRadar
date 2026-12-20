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

## Retry, interruption and retention

Use one API worker per database. A scan ID represents one capture. A duplicate POST returns HTTP 409 without scheduling work. After a lost response, poll the original ID. Start a deliberate recapture with a new ID. The local process retains up to 256 recent snapshots plus any excess in-flight work. Without SQLite, duplicate protection ends at eviction or restart.

Set `FLIPRADAR_AGENT_DB_PATH` to enable persistence. SQLite keeps claimed IDs and terminal snapshots beyond in-memory eviction. At startup the agent closes unfinished jobs with retryable `SCAN_INTERRUPTED` and clears partial prices. It never resubmits a stored frame to a provider. The browser stops polling after 600 attempts or 120 seconds, whichever comes first. Closing the browser or reaching this limit does not cancel work already sent to providers.

## Observable states

Sequence numbers increase and can skip values. The browser consumes the latest snapshot. A provider response alone cannot publish a price.

| State | Display rule |
|---|---|
| `captured`, `recognized` | Show scan progress and any candidate. |
| `fast_priced` | Show a validated asking estimate while refinement continues. |
| `verification_pending`, `repricing` | Wait for verification and suppress prices from a superseded identity. |
| `completed`, `verified` | Show only the approved valuation. |
| `degraded` | Show the reason. Never infer a price from residual listings. |

Only the final three states carry `trace_summary.terminal=true`. An identity rejection blocks all marketplace lookups. When available, `diagnostics.sold_lookup_status` distinguishes pending, disabled, failed, unavailable, review and available. The sold card requires a validated sold valuation. Corrections are accepted on terminal snapshots and recalculate against the primary provider.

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
