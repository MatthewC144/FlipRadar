# FlipRadar Scan Lifecycle Runbook

> Status: Production-oriented operational baseline  
> Date: 2026-07-19  
> Related spec: `specs/mvp-platform-foundation/mvp-brief.md` Tasks 13–15  
> Related RFC: `docs/rfcs/scan-state-machine-and-trace.md`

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
