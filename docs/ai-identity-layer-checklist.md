# FlipRadar AI Identity Layer Checklist

> Last updated: 2026-07-21  
> Mode: Lean Industrial / MVP Mode  
> Source of truth: `specs/ai-identity-layer/`

## Current focus

**Current milestone:** Tasks 1–11 complete, runtime fixture trace captured, active price inflation guardrails added, and Mini Truck pricing anchors preserved — AI identity/evidence nodes, eval baselines, model-backed seams, architecture documentation, timing-path evidence, log-derived active listing relevance regressions, and Fandom-safe canonical merging.

Goal: make FlipRadar's AI value visible in the architecture while keeping scan latency and pricing arithmetic safe.

## Progress board

| Status | Task | Output | Notes |
|---|---:|---|---|
| Done | 1 | `services/agent/src/flipradar_agent/identity.py` | Added deterministic identity normalizer and provider port |
| Done | 2 | `canonical_comp_keyword()` route | Active/sold pricing keywords now pass through the identity layer |
| Done | 3 | `WorkflowDiagnostics` additions | Added normalizer provider, normalized identity, risk explanation |
| Done | 4 | `services/agent/tests/test_identity.py` | Unit tests for noisy titles and risk explanation |
| Done | 5 | Identity normalization eval dataset | Added JSONL fixture, eval CLI, and `pnpm agent:eval:identity-normalization` |
| Done | 6 | Model-backed identity provider seam | Added `FLIPRADAR_IDENTITY_PROVIDER` selector with deterministic fallback |
| Done | 7 | LangGraph `normalize_identity` node | Timing stage added before comp retrieval; active/sold queries use normalized keyword |
| Done | 8 | LangGraph `verify_evidence_relevance` node | Evidence filtered before deterministic valuation; diagnostics expose accepted/rejected counts |
| Done | 9 | Evidence relevance eval dataset | Added JSONL fixture, eval CLI, and `pnpm agent:eval:evidence-relevance` |
| Done | 10 | Model-backed evidence verifier seam | Added `FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER` selector with deterministic fallback |
| Done | 11 | `docs/ai-agent-workflow-architecture.md` | Documented LangGraph nodes, provider seams, eval gates, and interview talking points |

## Current architecture note

This slice intentionally does **not** add a new network call. The deterministic identity layer is the plug point for a future AI/model-backed node:

```text
Serper Lens title candidates
  → deterministic normalize_identity today
  → future AI identity provider tomorrow
  → active/sold pricing providers
  → deterministic valuation
```

## Next-step rule

The AI evidence layer baseline, architecture narrative, local fixture timing-path evidence, live-provider smoke capture protocol, one public-image provider-chain smoke, active price inflation guardrails, and Mini Truck anchor preservation are complete. Next recommended slice: reload/restart the local agent, run a true Chrome extension scan on a visible carded Hot Wheels frame, and confirm pricing keyword preserves concrete anchors such as casting, year, series, and card number instead of broad names like `Hot Wheels Mini Truck` or `Hot Wheels YYYY Car Culture`.
