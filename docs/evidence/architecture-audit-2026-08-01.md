# FlipRadar Architecture Audit Evidence — 2026-08-01

## Context

User direction: FlipRadar is no longer MVP-only. The codebase should be inspected and organized toward a fuller production-oriented architecture and technical stack.

Mode: Lean Industrial / production-oriented portfolio.

## Agents used

- `steering_architect`: read-only architecture and steering audit.
- `analyzer`: read-only code/test risk audit.

## Audit conclusions

### Current architecture status

FlipRadar is now a production-oriented local-first modular monolith, not a PoC-only repo:

- Chrome MV3 extension in `apps/extension`.
- FastAPI + LangGraph local agent in `services/agent`.
- JSON Schema contracts with generated TypeScript/Python in `packages/contracts`.
- SQLite-backed local persistence/cache.
- Provider-neutral recognition, active pricing, sold pricing, evidence relevance, verifier, and valuation seams.
- Fixture/eval coverage for identity and evidence relevance.

### Primary issues found

1. `.ai-rules/*` still presented PoC/MVP language as current baseline.
2. Backend full unittest discover failed because `subject_crop` timing stage was integrated but old tests expected `recognize_item` first.
3. Security URL allowlist did not include `https://www.ebay.com/` while the experimental eBay HTML active provider remains in source.
4. Extension retained unused saliency-crop helpers after the product decision moved crop ownership to the backend.
5. Several large modules need staged modularization:
   - `apps/extension/src/main.ts`
   - `services/agent/src/flipradar_agent/app.py`
   - `services/agent/src/flipradar_agent/graph.py`
   - `services/agent/src/flipradar_agent/identity.py`
   - `services/agent/src/flipradar_agent/recognition.py`
   - `services/agent/src/flipradar_agent/apify.py`
   - `services/agent/src/flipradar_agent/scan_service.py`

## Changes made

- Re-baselined `.ai-rules/product.md`, `.ai-rules/tech.md`, and `.ai-rules/structure.md` to production-oriented portfolio steering.
- Added `specs/architecture-hardening/{requirements,design,tasks}.md`.
- Updated backend timing tests to include the `subject_crop` stage in ScanService-driven flows.
- Updated security gate allowlist for the experimental eBay HTML active provider host.
- Removed unused extension saliency-crop experiment helpers while preserving full-frame upload behavior.
- Updated `docs/PROJECT-LOG.md` with the decision trail and validation results.
- Extracted Extension Agent transport helpers into `apps/extension/src/api/agent.ts`.
- Extracted Extension dashboard/history/diagnostics view-model helpers into `apps/extension/src/view-models/dashboard.ts`.
- Added `docs/rfcs/scan-state-machine-and-trace.md` before changing progress/trace contract semantics.
- Updated `docs/runbooks/scan-lifecycle.md` to point at the production-oriented state-machine RFC.
- Added `services/agent/src/flipradar_agent/workflow/progress.py` to centralize progress state policy, sequence helpers, stage timing, and `ScanProgressResult` projection.
- Added optional `ProgressTraceSummary` / `trace_summary` contract, populated it from graph/service progress paths, and updated Extension polling to prefer `trace_summary.terminal` with fallback compatibility.
- Added `services/agent/src/flipradar_agent/workflow/diagnostics.py` to centralize workflow diagnostics projection, provider cache/source summaries, identity summary, risk flags, and provider raw/accepted/rejected count extraction.
- Added `services/agent/src/flipradar_agent/workflow/candidates.py` to centralize verifier repricing eligibility and candidate-to-pricing-query shaping.
- Added `services/agent/src/flipradar_agent/workflow/identity_selection.py` to centralize multi-candidate identity normalization, identity gate fallback, query-plan bundle selection, warnings, and deterministic normalizer fallback.
- Added `services/agent/src/flipradar_agent/workflow/pricing.py` to centralize comp provider error mapping, evidence relevance fail-open behavior, valuation error mapping, and active/repriced valuation warning semantics.
- Extended `services/agent/src/flipradar_agent/workflow/candidates.py` with a centralized AI verifier candidate-decision seam for candidate reorder, repricing eligibility, and warning semantics.
- Extended `services/agent/src/flipradar_agent/workflow/pricing.py` with a centralized comp retrieval query-shaping seam for graph fast/repriced retrieval and ScanService background late-sold / identity-correction repricing paths.
- Extended `services/agent/src/flipradar_agent/workflow/pricing.py` with centralized background pricing warning helpers for late-sold refresh and identity-correction repricing paths.

## Validation

```text
Backend unittest discover: PASS, 285 tests
Contract drift check: PASS
Extension typecheck: PASS
Extension unit tests: PASS, 45 tests
Focused workflow diagnostics/progress tests: PASS, 10 tests
Focused workflow candidate/diagnostics/progress tests: PASS, 14 tests
Focused workflow identity/candidate/diagnostics/progress tests: PASS, 18 tests
Focused workflow pricing/identity/candidate/diagnostics/progress tests: PASS, 24 tests
Focused workflow verifier/pricing/identity/candidate/diagnostics/progress tests: PASS, 28 tests
Focused workflow retrieval/verifier/pricing/identity/candidate/diagnostics/progress tests: PASS, 30 tests
Focused workflow background-pricing/retrieval/verifier/pricing/identity/candidate/diagnostics/progress tests: PASS, 33 tests
```

## Next recommended hardening slice

Architecture hardening Tasks 1–18 are now complete. Next recommended slice:

1. Keep `trace_events[]` deferred unless debug sessions show summary is insufficient.
2. Continue `graph.py` modularization by extracting larger node orchestration groups only after pure helper extraction stays green.
3. Optionally add full `trace_events[]` only after real debug captures prove summary is insufficient.
4. Keep generated contract drift and backend/extension tests green after each slice.

This is the best next slice because progress projection, summary trace, diagnostics projection, candidate-pricing helper decisions, identity candidate selection, pricing/evidence error semantics, AI verifier candidate decisions, comp retrieval query shaping, and background pricing warning semantics are now centralized; the remaining risk is `graph.py` size and duplicated node-level domain orchestration.
