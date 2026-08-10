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

1. The then-private steering rules still presented PoC/MVP language as current baseline.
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

- Re-baselined internal steering rules to production-oriented portfolio steering.
- Added an internal architecture-hardening work plan, later removed from the public repository in favor of architecture analysis reports.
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
- Extended `services/agent/src/flipradar_agent/workflow/diagnostics.py` with centralized evidence diagnostics summary, risk-flag de-duplication, rejected-evidence reason summary, and reused provider diagnostics helpers from ScanService background paths.
- Added `services/agent/src/flipradar_agent/workflow/recognition.py` to centralize recognition provider outcome mapping for timeout, generic errors, unsupported results, and low-confidence warnings before LangGraph progress projection.
- Extended `services/agent/src/flipradar_agent/workflow/candidates.py` with a verifier pricing-context rebuild seam for AI verifier candidate reorder, identity normalization rebuild, product identity rebuild, and pricing query plan rebuild.
- Extended `services/agent/src/flipradar_agent/workflow/pricing.py` with valuation workflow outcome mapping for primary valuation success/error and repriced valuation success/error, including warnings, provider state, progress state, and repricing risk flags.
- Extended `services/agent/src/flipradar_agent/workflow/pricing.py` with comp retrieval workflow outcome mapping for primary retrieval success/error and repriced retrieval success/error, including warnings, provider state, progress state, and repricing risk flags.
- Extended `services/agent/src/flipradar_agent/workflow/pricing.py` evidence relevance selection to include centralized EvidenceDecision assembly for graph evidence filtering.
- Reused the centralized evidence relevance selection projection from ScanService AI evidence refinement and identity-correction repricing background paths.
- Moved ScanService background pricing error projection into `workflow/pricing.py` while preserving existing allowed codes, message copy, and retryability.
- Centralized ScanService AI evidence refinement outcome semantics for failed, retained, valuation-failed, and refined-success background updates.
- Centralized ScanService identity-correction outcome semantics for repricing-failed, valuation-failed, and success background updates.
- Centralized ScanService background progress metadata construction for AI refinement and identity-correction updates.
- Reused the centralized ScanService background progress metadata builder from late-sold refresh fallback/error updates while preserving late-sold sequence policy.
- Centralized LangGraph valuation node timing/diagnostics update metadata through a shared graph node update helper.
- Reused the shared LangGraph node update helper from primary and repriced comp retrieval nodes.
- Reused the shared LangGraph node update helper from the evidence relevance filtering node.
- Reused the shared LangGraph node update helper from the candidate verification node.
- Reused the shared LangGraph node update helper from the identity normalization node.
- Reused the shared LangGraph node update helper from the pricing-query-plan node.
- Reused the shared LangGraph node update helper from the recognition node.
- Extracted final LangGraph graph-state-to-`ScanResult` projection into a shared workflow progress helper while preserving degraded valuation suppression.
- Removed stale frontend subject-crop strategy type residue for inactive browser saliency/fallback modes while preserving full-frame upload and backend-owned crop behavior.
- Retired the legacy exported extension lower-center capture helper and converged manual scan capture tests onto `captureScanFrame()`.

## Validation

```text
Backend unittest discover: PASS, 285 tests
Backend unittest discover after Task 19: PASS, 288 tests
Backend unittest discover after Task 20: PASS, 292 tests
Backend unittest discover after Task 21: PASS, 294 tests
Backend unittest discover after Task 22: PASS, 298 tests
Backend unittest discover after Task 23: PASS, 302 tests
Backend unittest discover after Task 24: PASS, 302 tests
Backend unittest discover after Task 25: PASS, 303 tests
Backend unittest discover after Task 26: PASS, 304 tests
Backend unittest discover after Task 27: PASS, 305 tests
Backend unittest discover after Task 28: PASS, 306 tests
Backend unittest discover after Task 29: PASS, 307 tests
Backend unittest discover after Task 30: PASS, 308 tests
Backend unittest discover after Task 31: PASS, 309 tests
Backend unittest discover after Task 32: PASS, 309 tests
Backend unittest discover after Task 33: PASS, 309 tests
Backend unittest discover after Task 34: PASS, 309 tests
Backend unittest discover after Task 35: PASS, 309 tests
Backend unittest discover after Task 36: PASS, 309 tests
Backend unittest discover after Task 37: PASS, 309 tests
Backend unittest discover after Task 38: PASS, 311 tests
Backend unittest discover after Task 39: PASS, 311 tests
Backend unittest discover after Task 40: PASS, 311 tests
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
Focused workflow diagnostics/progress/pricing/candidate/identity tests after Task 19: PASS, 36 tests
Focused workflow recognition/diagnostics/progress/pricing/candidate/identity tests after Task 20: PASS, 40 tests
Focused workflow recognition/diagnostics/progress/pricing/candidate/identity tests after Task 21: PASS, 42 tests
Focused workflow recognition/diagnostics/progress/pricing/candidate/identity tests after Task 22: PASS, 46 tests
Focused workflow recognition/diagnostics/progress/pricing/candidate/identity tests after Task 23: PASS, 50 tests
Focused workflow recognition/diagnostics/progress/pricing/candidate/identity tests after Task 24: PASS, 50 tests
Focused workflow recognition/diagnostics/progress/pricing/candidate/identity tests after Task 25: PASS, 51 tests
Focused workflow recognition/diagnostics/progress/pricing/candidate/identity tests after Task 26: PASS, 52 tests
Focused workflow recognition/diagnostics/progress/pricing/candidate/identity tests after Task 27: PASS, 53 tests
Focused workflow recognition/diagnostics/progress/pricing/candidate/identity tests after Task 28: PASS, 54 tests
Focused workflow recognition/diagnostics/progress/pricing/candidate/identity tests after Task 29: PASS, 55 tests
Focused late-sold app/progress tests after Task 30: PASS, 66 tests
Focused app/progress/pricing tests after Task 31: PASS, 90 tests
Focused app/progress/pricing tests after Task 32: PASS, 90 tests
Focused evidence-relevance/app/pricing tests after Task 33: PASS, 93 tests
Focused candidate/pricing/app tests after Task 34: PASS, 91 tests
Focused identity/app tests after Task 35: PASS, 79 tests
Focused identity/app tests after Task 36: PASS, 79 tests
Focused recognition/app tests after Task 37: PASS, 62 tests
Focused progress tests after Task 38: PASS, 11 tests
Extension typecheck/unit tests after Task 39: PASS, 45 tests
Extension typecheck/unit tests after Task 40: PASS, 45 tests
```

## Next recommended hardening slice

Architecture hardening Tasks 1–40 are now complete. Next recommended slice:

1. Keep `trace_events[]` deferred unless debug sessions show summary is insufficient.
2. Continue `graph.py` modularization by extracting larger node orchestration groups only after pure helper extraction stays green.
3. Optionally add full `trace_events[]` only after real debug captures prove summary is insufficient.
4. Keep generated contract drift and backend/extension tests green after each slice.

This is the best next slice because progress projection, summary trace, diagnostics projection, candidate-pricing helper decisions, identity candidate selection, pricing/evidence error semantics, background pricing error projection, evidence relevance decision assembly, background evidence selection reuse, AI evidence refinement outcome semantics, identity-correction outcome semantics, valuation workflow outcome mapping, comp retrieval workflow outcome mapping, AI verifier candidate decisions, verifier pricing-context rebuild, comp retrieval query shaping, background pricing warning semantics, ScanService background progress metadata, ScanService background diagnostics summaries, recognition outcome mapping, LangGraph valuation update metadata, LangGraph comp retrieval update metadata, LangGraph evidence relevance update metadata, LangGraph candidate verification update metadata, LangGraph identity normalization update metadata, LangGraph pricing-query-plan update metadata, LangGraph recognition update metadata, final graph result projection, stale frontend subject-crop strategy cleanup, and legacy extension capture API cleanup are now complete; the remaining risk is deciding whether larger node orchestration groups are worth extracting or whether to pause architecture hardening and switch back to product-quality pricing/recognition improvements.
