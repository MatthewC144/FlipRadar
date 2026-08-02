# FlipRadar Architecture Hardening Tasks

> Mode: Lean Industrial / production-oriented portfolio  
> Created: 2026-08-01

- [x] 1. Re-baseline `.ai-rules/*` from PoC/MVP language to production-oriented portfolio steering. _(→R1)_
  - Files: `.ai-rules/product.md`, `.ai-rules/tech.md`, `.ai-rules/structure.md`.
  - Acceptance: future agents have a single current baseline that says FlipRadar is no longer MVP-only.

- [x] 2. Restore full backend/security test consistency after subject crop stage integration. _(→R7,R8,R9)_
  - Files: `services/agent/tests/test_app.py`, `services/agent/tests/test_security_gates.py`.
  - Acceptance: backend unittest discover passes.

- [x] 3. Remove unused extension saliency-crop experiment code from the active bundle. _(→R6)_
  - Files: `apps/extension/src/main.ts`.
  - Acceptance: extension typecheck and unit tests pass.

- [x] 4. Extract backend environment/settings bootstrap. _(→R2,R3)_
  - Suggested files: `services/agent/src/flipradar_agent/bootstrap/settings.py`.
  - Acceptance: `create_app()` no longer owns raw environment parsing; backend tests pass.

- [x] 5. Extract backend provider construction bootstrap. _(→R2,R3,R5)_
  - Suggested files: `services/agent/src/flipradar_agent/bootstrap/providers.py`.
  - Acceptance: provider selection behavior unchanged; health route still reports effective adapters.

- [x] 6. Split FastAPI route definitions from composition root. _(→R2,R3)_
  - Suggested files: `services/agent/src/flipradar_agent/api/routes/scans.py`, `api/routes/health.py`.
  - Acceptance: HTTP tests pass without contract changes.

- [x] 7. Extract extension Agent transport helpers. _(→R2,R6)_
  - Suggested files: `apps/extension/src/api/agent.ts`.
  - Acceptance: extension unit tests pass with no UI behavior changes.

- [x] 8. Extract extension dashboard view-model helpers. _(→R2,R6)_
  - Suggested files: `apps/extension/src/view-models/dashboard.ts`.
  - Acceptance: existing dashboard and history tests pass.

- [x] 9. Draft state-machine / trace RFC before changing contract enums. _(→R4,R9)_
  - Suggested docs: `docs/rfcs/scan-state-machine-and-trace.md`.
  - Acceptance: additive migration plan exists before enum/schema churn.

- [x] 10. Centralize backend progress projection helpers. _(→R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/progress.py`, `graph.py`, `scan_service.py`.
  - Acceptance: progress states, reserved states, terminal states, sequence policy, stage timing, and `ScanProgressResult` construction are centralized without contract changes; backend tests pass.

- [x] 11. Add optional progress trace summary contract. _(→R4,R9)_
  - Files: `packages/contracts/schema/api.schema.json`, generated TS/Python contracts, `workflow/progress.py`, Extension dashboard diagnostics.
  - Acceptance: `trace_summary` is optional/additive, backend progress snapshots populate lifecycle phase/emitter/reason/terminal/user-visible fields, old dashboard behavior remains unchanged, and all gates pass.

- [x] 12. Extract backend workflow diagnostics helpers from `graph.py`. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/diagnostics.py`, `graph.py`.
  - Acceptance: cache-state, price-source, identity-summary, risk-flag, and provider-count diagnostics are centralized without changing LangGraph node routing or provider execution order; focused backend diagnostics/progress tests pass.

- [x] 13. Extract backend candidate pricing/repricing helpers from `graph.py`. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/candidates.py`, `graph.py`.
  - Acceptance: verifier repricing eligibility and candidate-to-pricing-query shaping are centralized without changing provider execution order; focused backend workflow helper tests pass.

- [x] 14. Extract backend identity candidate selection helper from `graph.py`. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/identity_selection.py`, `graph.py`.
  - Acceptance: multi-candidate identity normalization, identity gate fallback, candidate reorder, deterministic normalizer fallback, and query-plan bundle selection are centralized and unit tested without changing LangGraph routing.

- [x] 15. Extract backend pricing/evidence helper seam from `graph.py`. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/pricing.py`, `graph.py`.
  - Acceptance: comp provider error mapping, cache provider-state projection, evidence relevance fail-open behavior, valuation error mapping, and active/repriced valuation warnings are centralized and unit tested without changing provider execution order or valuation formulas.

- [x] 16. Extract backend AI verifier candidate-decision helper from `graph.py`. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/candidates.py`, `graph.py`.
  - Acceptance: verifier status/pricing_allowed/selected index outcomes map to candidate reorder, repricing eligibility, and warnings through a centralized unit-tested helper without changing verifier provider behavior.

- [x] 17. Extract backend comp retrieval query-shaping helper from graph/service orchestration. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/pricing.py`, `graph.py`, `scan_service.py`.
  - Acceptance: `retrieve_comps`, `retrieve_repriced_comps`, late-sold refresh, and identity-correction repricing share a unit-tested helper that builds `CompQuery` from frame, selected candidate, identity normalization, and pricing query plan without changing provider execution order or repriced failure behavior.

- [x] 18. Extract background pricing warning helpers from `scan_service.py`. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/pricing.py`, `scan_service.py`.
  - Acceptance: late-sold success/retained-active warnings and identity-correction repricing/valuation warnings are centralized and unit tested without changing user-facing copy or background progress states.

- [x] 19. Centralize ScanService diagnostics summary helpers. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/diagnostics.py`, `services/agent/src/flipradar_agent/scan_service.py`.
  - Acceptance: late-sold, identity-correction, and AI-refinement diagnostics reuse shared evidence summary, risk-flag, rejected-evidence, and provider diagnostics helpers without changing diagnostics contract or user-visible flow; focused/full tests pass.

- [x] 20. Extract recognition workflow outcome mapping from LangGraph node body. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/recognition.py`, `services/agent/src/flipradar_agent/graph.py`.
  - Acceptance: recognition provider timeout, generic error, unsupported result, confirmed result, and uncertain low-confidence warning mapping are centralized and unit tested without changing progress sequence, diagnostics contract, or provider execution order.

- [x] 21. Extract verifier repricing context rebuild from LangGraph node body. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/candidates.py`, `services/agent/src/flipradar_agent/graph.py`.
  - Acceptance: AI verifier candidate reorder, repricing request, identity normalization rebuild, product identity rebuild, and pricing query rebuild are centralized and unit tested without changing verifier behavior, repricing progress state, or provider execution order.

- [x] 22. Extract valuation workflow outcome mapping from LangGraph node body. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/pricing.py`, `services/agent/src/flipradar_agent/graph.py`.
  - Acceptance: primary valuation success/error mapping and repriced valuation success/error mapping are centralized and unit tested without changing valuation formulas, degraded behavior, verified fallback behavior, warnings, risk flags, progress state, or provider execution order.

- [x] 23. Extract comp retrieval workflow outcome mapping from LangGraph node body. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/pricing.py`, `services/agent/src/flipradar_agent/graph.py`.
  - Acceptance: primary comp retrieval success/error mapping and repriced comp retrieval success/error mapping are centralized and unit tested without changing CompQuery shaping, provider cache-state projection, degraded behavior, verified fallback behavior, warnings, risk flags, progress state, or provider execution order.

- [x] 24. Centralize evidence relevance decision assembly. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/pricing.py`, `services/agent/src/flipradar_agent/graph.py`.
  - Acceptance: evidence relevance filtering, fail-open fallback, warning propagation, timing status, and EvidenceDecision assembly are centralized and unit tested without changing accepted evidence, diagnostics contract, valuation routing, or verifier behavior.

- [x] 25. Reuse evidence relevance selection helper from ScanService background paths. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/pricing.py`, `services/agent/src/flipradar_agent/scan_service.py`.
  - Acceptance: AI evidence refinement and identity-correction repricing reuse the same accepted-evidence and EvidenceDecision projection helper as graph evidence relevance without changing fail-open behavior, exception propagation, warnings, progress states, diagnostics contract, or valuation behavior.

- [x] 26. Centralize ScanService background pricing error projection. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/pricing.py`, `services/agent/src/flipradar_agent/scan_service.py`.
  - Acceptance: ScanService late-sold and identity-correction background paths reuse a shared background pricing error helper without changing allowed error codes, message copy, retryability, progress states, diagnostics contract, or valuation behavior.

- [x] 27. Centralize AI evidence refinement outcome semantics. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/pricing.py`, `services/agent/src/flipradar_agent/scan_service.py`.
  - Acceptance: AI refinement failed, retained-fast-estimate, refined-valuation-failed, and refined-success warning/state/provider-state/risk-flag semantics are centralized and unit tested without changing progress states, trace reasons, diagnostics contract, or valuation behavior.

- [x] 28. Centralize identity-correction outcome semantics. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/pricing.py`, `services/agent/src/flipradar_agent/scan_service.py`.
  - Acceptance: identity-correction repricing-failed, valuation-failed, and success warning/state/provider-state semantics are centralized and unit tested without changing progress states, trace reasons, diagnostics contract, error projection, or valuation behavior.

- [x] 29. Centralize ScanService background progress update boilerplate. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/progress.py`, `services/agent/src/flipradar_agent/scan_service.py`.
  - Acceptance: AI refinement and identity-correction background updates reuse a shared update builder for sequence, timings, trace summary, and updated timestamp without changing states, warnings, diagnostics, error projection, evidence, or valuation behavior.

- [x] 30. Reuse background progress update builder from late-sold refresh paths. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/progress.py`, `services/agent/src/flipradar_agent/scan_service.py`.
  - Acceptance: late-sold unavailable, retained-active, retrieved-but-below-threshold, and degraded refresh updates reuse the same background progress update builder while preserving `late_sold_sequence()`, warning copy, diagnostics, evidence, error projection, and valuation behavior.

- [x] 31. Centralize LangGraph valuation node update metadata. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/progress.py`, `services/agent/src/flipradar_agent/graph.py`.
  - Acceptance: primary and repriced valuation nodes reuse a shared graph node update helper for timing append and diagnostics projection without changing valuation outcomes, progress states, sequence values, warnings, risk flags, evidence, or error behavior.

- [x] 32. Reuse LangGraph node update helper from comp retrieval nodes. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/graph.py`.
  - Acceptance: primary and repriced comp retrieval nodes reuse the shared graph node update helper for timing append and diagnostics projection without changing retrieval outcomes, progress states, sequence values, warnings, risk flags, evidence, repriced evidence, or error behavior.

- [x] 33. Reuse LangGraph node update helper from evidence relevance node. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/graph.py`.
  - Acceptance: evidence relevance filtering node reuses the shared graph node update helper for timing append and diagnostics projection without changing accepted evidence, evidence decisions, relevance result, warnings, provider state, valuation routing, or degraded behavior.

- [x] 34. Reuse LangGraph node update helper from candidate verification node. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/graph.py`.
  - Acceptance: candidate verification node reuses the shared graph node update helper for timing append and diagnostics projection without changing verifier fallback, candidate reorder, identity rebuild, pricing query rebuild, warnings, progress state, sequence value, or repricing routing.

- [x] 35. Reuse LangGraph node update helper from identity normalization node. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/graph.py`.
  - Acceptance: identity normalization node reuses the shared graph node update helper for timing append and diagnostics projection without changing no-candidate skipped behavior, selected candidates, identity normalization, product identity, pricing query plan, identity gate, warnings, provider state, or downstream routing.

- [x] 36. Reuse LangGraph node update helper from pricing-query-plan node. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/graph.py`.
  - Acceptance: pricing-query-plan node reuses the shared graph node update helper for timing append and diagnostics projection without changing identity-gate blocked behavior, possible-casting warnings, risk flags, degraded progress emission, missing-identity skipped behavior, pricing query plan selection, provider state, or downstream routing.

- [x] 37. Reuse LangGraph node update helper from recognition node. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/graph.py`.
  - Acceptance: recognition node reuses the shared graph node update helper for timing append and diagnostics projection without changing provider execution, recognition outcome mapping, unsupported/no-candidate behavior, low-confidence warnings, error projection, progress state, sequence value, or downstream routing.

- [x] 38. Extract final LangGraph scan result projection. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/progress.py`, `services/agent/src/flipradar_agent/graph.py`.
  - Acceptance: `run_fixture_scan()` reuses a shared graph-state-to-`ScanResult` projection helper without changing complete/degraded status mapping, degraded valuation suppression, candidates, evidence, decisions, warnings, timings, diagnostics, identity, pricing query plan, candidate verification, recognition metadata, or trace summary semantics.

- [x] 39. Remove stale frontend subject-crop strategy contract residue. _(→R6,R9)_
  - Files: `apps/extension/src/main.ts`.
  - Acceptance: `SubjectCropDecision.strategy` only exposes the currently active backend-owned subject crop strategy, preventing stale browser saliency/fallback crop modes from appearing as supported runtime states without changing capture behavior, frame upload behavior, preview behavior, or dashboard dataset logging.

- [x] 40. Retire legacy extension lower-center capture helper. _(→R6,R9)_
  - Files: `apps/extension/src/main.ts`, `apps/extension/tests/main.test.ts`.
  - Acceptance: runtime and tests use `captureScanFrame()` as the single exported manual-scan capture API; legacy `captureVideoFrame()`, lower-center crop constants, and normalized crop conversion are removed without changing current full-frame upload, resize-to-960-long-edge behavior, preview/lens frame identity, crop decision metadata, failure handling, or canvas cleanup.
