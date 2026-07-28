# FlipRadar Platform Foundation Checklist

> Last updated: 2026-07-19  
> Mode: Lean Industrial / MVP Mode  
> Source of truth: `specs/mvp-platform-foundation/mvp-brief.md`

## Current focus

**Current milestone:** Tasks 16–18 complete — eval/CI verification gate.

Goal: make FlipRadar more clearly agentic/AI-oriented for the resume narrative without letting nondeterministic AI own final valuation arithmetic.

## Progress board

| Status | Task | Output | Notes |
|---|---:|---|---|
| Done | 1 | `.ai-rules/*` current MVP platform baseline | Completed 2026-07-19 |
| Done | 2 | `specs/mvp-platform-foundation/mvp-brief.md` | Planning entrypoint created |
| Done | 3 | Canonical query builder tests | Hot Wheels identity anchors preserved |
| Done | 4 | Sold listing relevance gate | Rejected sold rows no longer pollute valuation |
| Done | 5 | Noisy sold regression fixtures | Mustang/Plymouth, Mainlines pick-list, Custom Chevy prototype |
| Done | 6 | Sold rejection diagnostics | `rejected_count` and `rejection_sample` in provider logs |
| Done | 7 | Compact scan diagnostics contract | Added selected candidate/query and sold gate summary |
| Done | 8 | Backend diagnostics propagation | Graph and late sold refresh carry diagnostics |
| Done | 9 | UI copy diagnostics | Copyable JSON payload includes workflow/timings |
| Done | 10 | `FLIPRADAR_VERIFIER_PROVIDER` formalization | Added `disabled` semantics and provider policy docs |
| Done | 11 | Non-blocking verifier semantics | Verifier remains refinement, not first-estimate gate |
| Done | 12 | AI verifier test doubles | Mocked/testable provider flow without real API key |
| Done | 13 | Scan state machine docs | Added `docs/runbooks/scan-lifecycle.md` |
| Done | 14 | SQLite/in-memory progress ownership | Added `docs/decisions/progress-persistence-ownership.md` |
| Done | 15 | Active-first/sold-late UI stabilization | Added `docs/decisions/active-first-sold-late-ui.md` |
| Done | 16 | Sold relevance eval target | Added `pnpm agent:eval:sold-relevance` |
| Done | 17 | Local verification checklist | Added `docs/runbooks/local-verification.md` and evidence index |
| Done | 18 | Optional live provider smoke | Added `docs/runbooks/live-provider-smoke.md`; stays outside CI |

## Resume-oriented AI themes

- **LangGraph state orchestration:** recognition, pricing, valuation, optional verification, repricing, late sold refresh.
- **Non-blocking AI verifier:** fast estimate first; AI refines identity/evidence in a later node.
- **Evidence-grounded valuation:** AI can explain/verify evidence, but deterministic policy computes money.
- **Observable agent workflow:** diagnostics expose selected candidate, pricing query, provider counts, rejection reasons, timings, and cache state.
- **AI evaluation loop:** sold relevance fixtures and future golden frames make model/provider changes measurable.

## Next-step rule

At the end of each implementation round:

1. Mark completed tasks here and in `specs/mvp-platform-foundation/mvp-brief.md`.
2. Append `docs/PROJECT-LOG.md`.
3. Report the next unchecked task group to the user.
4. Keep live-provider smoke tests optional unless explicitly requested, to avoid API cost/flakiness.

## Next recommended work

With the MVP platform foundation checklist complete, the next Lean Industrial slice should be one focused product/AI milestone rather than more foundation work. Recommended next slice:

1. Split the current verifier concept into explicit LangGraph-friendly responsibilities:
   - `normalize_identity`: convert noisy Lens titles into search-safe product identities.
   - `verify_evidence_relevance`: judge active/sold listings against the normalized identity.
   - `explain_risk`: generate user-facing reasons without changing deterministic valuation arithmetic.
2. Add fixture-first evals for these AI-facing steps before wiring a paid model.
3. Keep active-first UX unchanged so the scan still returns partial value quickly.
