# FlipRadar Provider Budget Policy

> Status: Production-oriented baseline
> Date: 2026-08-02
> Related docs: `docs/runbooks/scan-lifecycle.md`, `docs/rfcs/scan-state-machine-and-trace.md`, `docs/BENCHMARKS.md`

## Purpose

Provider latency is part of FlipRadar's product contract. A live auction scan is only useful if the first safe estimate appears quickly, while slower evidence can refine the result later.

This policy defines which stages may block the first user-visible estimate, which stages must run as optional refinement, and how timeouts preserve safe partial output.

## Core rule

```text
first usable estimate first
→ slow sold evidence late
→ optional AI verification late or fail-open
→ deterministic valuation only
```

AI-backed providers may improve recognition, identity, candidate selection, or evidence relevance. They must not invent comparable prices, change valuation arithmetic, or hide provider uncertainty.

## Stage budgets and blocking behavior

| Stage | Current default path | Current timeout / target | Blocks first result? | Policy |
|---|---|---:|---|---|
| Frame capture | Chrome extension canvas capture | local | Yes | Must complete before the scan request. Capture failures are terminal for that scan. |
| Subject crop | Backend optional crop stage | disabled/shadow by default; target <= 800ms p95 before fast-path enablement | No | CPU Grounding DINO remains debug/shadow until measured latency meets target. Heavy crop dependencies live behind the `crop` extra. Original frame must proceed on crop failure or timeout. |
| Recognition | Fixture, Serper Lens, SerpApi Lens, or PicImageSearch adapter | Serper/SerpApi Lens timeout is configurable; default 10s, explicit 0/none/off disables the timeout | Yes | A scan needs a usable product candidate before pricing can be meaningfully attached. Low confidence alone must not stop pricing. |
| Hot Wheels Fandom cleanup | Optional Fandom lookup | 1.5s default | No | Lightweight canonical cleanup may improve naming, but failure must preserve the provider candidate and continue. |
| Identity normalization | Deterministic normalizer; optional OpenAI normalizer | deterministic local; OpenAI 4s default, bounded 1-15s | Yes for deterministic identity; optional AI must fall back | Identity/query construction is required before comps. If OpenAI is unavailable or times out, deterministic identity remains the safe path. |
| Pricing query planning | Deterministic query planner | local | Yes | Query terms must be derived from cleaned identity, not from marketplace wrapper noise. |
| Active comps | Serper Shopping or SerpApi Google Shopping Light | 4s adapter default; 1-2s product target | Yes, when active provider is configured and sold is late | Active listing evidence can power the fast estimate, but must be labeled as asking-price proxy rather than sold market value. |
| Sold comps | Apify sold provider family | 45s default when active provider exists; 8s default without active provider; env max 120s | No when active provider exists | Sold evidence is the preferred valuation source, but slow sold retrieval must not block an already-safe active-backed first result. |
| Candidate verifier | Deterministic verifier; optional OpenAI verifier | OpenAI 8s default, bounded 1-30s; direct-confirm threshold 0.85 | No | Verifier refines candidate choice after a fast estimate. It must preserve the fast estimate if disabled, unavailable, ambiguous, or timed out. |
| Evidence verifier | Deterministic evidence gate; optional OpenAI evidence verifier | OpenAI 4s default, bounded 1-15s | No for optional AI | Evidence verification can reject or flag comps; optional AI must be fail-open/fail-safe according to evidence policy and must not do price arithmetic. |
| Valuation | Deterministic sold-first valuation policy | local | Yes | Valuation consumes accepted evidence only. Rejected evidence never enters net-profit or max-bid calculations. |

## Runtime configuration map

| Environment variable | Purpose | Current policy |
|---|---|---|
| `FLIPRADAR_RECOGNITION_PROVIDER` | Selects recognition adapter | Live adapters are injected behind the recognition port; fixture mode remains deterministic. |
| `FLIPRADAR_SERPER_LENS_TIMEOUT_SECONDS` | Serper Lens client timeout | Defaults to 10s. Explicit 0/none/off disables the client timeout for diagnostics. |
| `FLIPRADAR_SERPAPI_LENS_TIMEOUT_SECONDS` | SerpApi Lens client timeout | Defaults to 10s. Explicit 0/none/off disables the client timeout for diagnostics. |
| `FLIPRADAR_ENABLE_HOTWHEELS_FANDOM_VERIFIER` | Enables Fandom cleanup | Enabled by default; failures should not block pricing. |
| `FLIPRADAR_HOTWHEELS_FANDOM_TIMEOUT_SECONDS` | Fandom cleanup timeout | Defaults to 1.5s. |
| `FLIPRADAR_ACTIVE_PRICE_PROVIDER` | Selects active asking provider | Recommended current value is `serper-shopping`; active evidence is proxy-only. |
| `FLIPRADAR_SOLD_PRICE_PROVIDER` | Selects sold provider | Current API-mode providers are Apify adapters. Use `disabled` / `off` / `none` to skip late sold refresh during active-only dataset collection. Sold is preferred but may be late. |
| `FLIPRADAR_APIFY_ASYNC_RUNS` | Uses async Apify run tracking | Keeps sold refresh compatible with active-first UI when enabled. |
| `FLIPRADAR_APIFY_SOLD_TIMEOUT_SECONDS` | Sold provider wait budget | Defaults to 45s with active provider and 8s without; bounded to 120s. |
| `FLIPRADAR_ENABLE_MULTIMODAL_VERIFIER` | Enables candidate verifier routing | Enabled by default; does not authorize verifier to block the first estimate. |
| `FLIPRADAR_VERIFIER_PROVIDER` | Candidate verifier provider | `deterministic` by default; `openai` falls back if key/config is missing. |
| `FLIPRADAR_OPENAI_VERIFIER_TIMEOUT_SECONDS` | OpenAI candidate verifier timeout | Defaults to 8s, bounded 1-30s. |
| `FLIPRADAR_IDENTITY_PROVIDER` | Identity normalizer provider | Current production-oriented choice is `identity_ai` / `openai`; missing key or runtime failure falls back safely. |
| `FLIPRADAR_OPENAI_IDENTITY_TIMEOUT_SECONDS` | OpenAI identity timeout | Defaults to 4s, bounded 1-15s. |
| `FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER` | Evidence verifier provider | Keep `deterministic` for the current live scan path; optional OpenAI evidence checks are reserved for eval/experiments. |
| `FLIPRADAR_OPENAI_EVIDENCE_TIMEOUT_SECONDS` | OpenAI evidence verifier timeout | Defaults to 4s, bounded 1-15s. |

Subject crop experiment dependency:

```bash
services/agent/.venv/bin/pip install -e 'services/agent[crop]'
```

Default backend installation intentionally excludes `torch`, `transformers`,
and `pillow`; crop-specific code lazy-loads them and fails open to the original
frame when the extra is absent.

## Required invariants

- Sold retrieval and optional AI verification must not block the first safe active-backed estimate.
- Low recognition confidence alone must not stop pricing; pricing may proceed with warning when evidence exists.
- Provider timeouts must map to explicit domain errors, provider states, stage timings, and retryable flags when applicable.
- Partial safe output must be preserved when a late provider fails.
- Background updates must pass scan lifecycle stale-update checks before writing progress.
- Active asking prices must be labeled as asking-price proxy evidence, not sold market value.
- Rejected comparable evidence must not enter valuation.
- Subject crop must remain disabled or shadow-only until `docs/BENCHMARKS.md` records latency meeting the fast-path target.
- Provider races or parallel provider fan-out require a separate ADR before becoming default behavior.

## Diagnostics expectations

Every live scan should expose enough trace data to answer:

- which provider was requested and which provider was effective;
- whether the result came from cache, live provider, or fixture;
- elapsed time per stage;
- raw, accepted, and rejected evidence counts where available;
- timeout/error code and retryability;
- whether a partial estimate was preserved;
- whether the final estimate is sold-backed or active-proxy-only.

The current benchmark and latency snapshot source is `docs/BENCHMARKS.md`. Do not copy live test counts or latency claims into this document.

## Change policy

When adding or replacing a provider:

1. update this policy with the provider's timeout, blocking behavior, and fallback semantics;
2. update `.env.example` if a new environment variable is introduced;
3. add or update regression tests for timeout/error projection and safe partial preservation;
4. record a benchmark or explicitly mark the provider as unbenchmarked;
5. update `docs/PROJECT-LOG.md` with the decision and trade-off.
