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

- [x] 41. Adopt architecture hardening plan and centralize current benchmark references. _(→R2,R9)_
  - Files: `docs/ARCHITECTURE_HARDENING_PLAN.md`, `docs/ai-agent-workflow-architecture.md`, `docs/evidence/ai-identity-layer-verification.md`, `docs/evidence/platform-foundation-verification.md`.
  - Acceptance: the architecture hardening plan is present in `docs/`; `docs/BENCHMARKS.md` remains the only document presenting current benchmark/test counts; older architecture/evidence documents either point to `docs/BENCHMARKS.md` or clearly mark pass counts as historical implementation evidence without claiming fixture results as unseen/live accuracy.

- [x] 42. Harden scan lifecycle stale-update and correction invalidation semantics. _(→R2,R4,R9)_
  - Files: `docs/runbooks/scan-lifecycle.md`, `docs/rfcs/scan-state-machine-and-trace.md`, `apps/extension/src/main.ts`, `apps/extension/tests/main.test.ts`, `services/agent/src/flipradar_agent/scan_service.py`, `services/agent/tests/test_app.py`.
  - Acceptance: lifecycle docs define allowed transitions, field update ownership, stale update rejection, and identity-correction invalidation; Extension progress gating rejects older or equal-sequence payloads for the same scan; late sold refresh discards results computed from an outdated identity/pricing query context; regression tests cover same-sequence stale UI payloads and late sold completion after correction.

- [x] 43. Formalize provider timeout and budget policy. _(→R2,R5,R9)_
  - Files: `docs/provider-budget-policy.md`, `README.md`, `docs/runbooks/scan-lifecycle.md`.
  - Acceptance: provider timeout values, blocking behavior, active-first/sold-late ownership, optional AI fail-open semantics, subject-crop default constraints, and diagnostics expectations are documented; README and scan lifecycle docs point to the policy without duplicating benchmark counts.

- [x] 44. Add replayable golden traces for pricing pipeline decisions. _(→R4,R7,R9)_
  - Files: `services/agent/tests/fixtures/golden_traces/hotwheels_pricing_pipeline.v1.json`, `services/agent/tests/test_golden_traces.py`, `docs/BENCHMARKS.md`.
  - Acceptance: at least 10 Hot Wheels golden traces replay locally without paid provider calls through the LangGraph scan path; traces include recognition candidates, raw active/sold evidence, expected accepted/rejected evidence decisions, valuation/degraded expectations, and diagnostics assertions; tests fail if rejected evidence enters valuation or a degraded result exposes unsafe valuation.

- [x] 45. Move subject-crop heavy dependencies behind an optional extra. _(→R6,R8,R9)_
  - Files: `services/agent/pyproject.toml`, `services/agent/uv.lock`, `services/agent/tests/test_subject_crop.py`, `README.md`, `docs/provider-budget-policy.md`.
  - Acceptance: default backend install no longer declares `torch`, `transformers`, or `pillow`; crop experiments can install `services/agent[crop]`; subject-crop tests cover missing crop extra fail-open behavior; setup docs state crop dependencies are optional and disabled by default.

- [x] 46. Add concurrency and stale-background regression coverage. _(→R4,R7,R9)_
  - Files: `services/agent/src/flipradar_agent/scan_service.py`, `services/agent/tests/test_app.py`, `apps/extension/src/main.ts`, `apps/extension/tests/main.test.ts`, `docs/runbooks/scan-lifecycle.md`, `docs/rfcs/scan-state-machine-and-trace.md`.
  - Acceptance: AI evidence refinement discards results computed from an outdated identity/pricing query context; progressive polling ignores payloads for a different scan id; lifecycle docs cover AI refinement stale-update ownership; focused/full backend and Extension tests pass.

- [x] 47. Make architecture layer boundaries explicit and executable. _(→R2,R4,R9)_
  - Files: `docs/architecture-layer-boundaries.md`, `services/agent/src/flipradar_agent/listing_forms.py`, `services/agent/src/flipradar_agent/valuation.py`, `services/agent/src/flipradar_agent/apify.py`, `services/agent/src/flipradar_agent/comp_relevance_eval.py`, `services/agent/tests/test_architecture_boundaries.py`, `README.md`.
  - Acceptance: API, workflow, domain policy, provider adapter, and contract/projection ownership are documented; listing-form eligibility is no longer imported from valuation by provider adapters; static regression coverage fails if provider adapters import valuation policies, if LangGraph depends on concrete live marketplace adapters, or if marketplace title-cleanup token lists are embedded in graph node bodies; focused/full backend and Extension tests pass.

- [x] 48. Move fixture/demo provider defaults out of LangGraph workflow. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/graph.py`, `services/agent/src/flipradar_agent/fixture_scan.py`, `services/agent/src/flipradar_agent/scan_service.py`, `services/agent/tests/test_app.py`, `services/agent/tests/test_golden_traces.py`, `services/agent/tests/test_architecture_boundaries.py`, `docs/architecture-layer-boundaries.md`.
  - Acceptance: `graph.py` exposes a provider-explicit `build_scan_graph()` / `run_scan()` path; deterministic demo and fixture defaults live in `fixture_scan.py`; legacy fixture wrappers remain backward-compatible; production scan service calls `run_scan()` with injected runtime ports; static boundary tests fail if fixture/demo defaults return to `graph.py`; focused/full backend and Extension tests pass.

- [x] 49. Inject valuation policy into scan service runtime. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/bootstrap/providers.py`, `services/agent/src/flipradar_agent/app.py`, `services/agent/src/flipradar_agent/scan_service.py`, `services/agent/tests/test_app.py`, `services/agent/tests/test_architecture_boundaries.py`, `docs/architecture-layer-boundaries.md`.
  - Acceptance: runtime composition exposes a `valuation_policy`; `ScanService` receives and reuses the injected `ValuationPolicy` for initial scan, AI evidence refinement, late sold refresh, and identity correction; `scan_service.py` no longer imports or constructs `SoldFirstValuationPolicy`; static boundary tests fail if direct construction returns; focused/full backend and Extension tests pass.

- [x] 50. Centralize background valuation attempt timing in scan service. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/scan_service.py`, `services/agent/tests/test_architecture_boundaries.py`, `docs/architecture-layer-boundaries.md`.
  - Acceptance: AI evidence refinement, late sold refresh, and identity correction reuse a shared background valuation helper for policy evaluation and `calculate_valuation` timing; valuation formulas, contemplated bid input, warnings, diagnostics, stale-context guards, provider ordering, progress states, and error mapping remain unchanged; static boundary tests fail if direct background `valuation_started = monotonic()` blocks or multiple injected policy evaluate call sites return; focused/full backend and Extension tests pass.

- [x] 51. Centralize background progress persistence in scan service. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/scan_service.py`, `services/agent/tests/test_architecture_boundaries.py`, `docs/architecture-layer-boundaries.md`.
  - Acceptance: AI evidence refinement, late sold refresh fallback/error branches, and identity correction reuse `save_background_progress_update()` for `background_progress_update()` projection, `model_copy()`, and `save_progress()` persistence; explicit late-sold sequence override remains preserved; complete late-sold success still uses full `graph_progress()` projection; progress states, warnings, diagnostics, evidence, valuation, errors, sequence, trace parentage, and job-store persistence remain unchanged; static boundary tests fail if direct background update call sites return; focused/full backend and Extension tests pass.

- [x] 52. Centralize evidence diagnostics projection fields. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/diagnostics.py`, `services/agent/src/flipradar_agent/scan_service.py`, `services/agent/tests/test_workflow_diagnostics.py`, `services/agent/tests/test_architecture_boundaries.py`, `docs/architecture-layer-boundaries.md`.
  - Acceptance: evidence count, active/sold count, price source, raw evidence decision count, accepted count, rejected count, and rejection reasons are projected through a provider-neutral diagnostics helper; late sold, AI refinement, and identity correction diagnostics reuse the helper without changing existing diagnostics field values, risk flags, provider-state values, cache-state behavior, sold provider stats, selected candidate fields, or identity/query metadata; static boundary tests fail if scan service directly rebuilds evidence raw/rejected fields; focused/full backend and Extension tests pass.

- [x] 53. Move background update helper primitives into workflow layer. _(→R2,R4,R9)_
  - Files: `services/agent/src/flipradar_agent/workflow/background_updates.py`, `services/agent/src/flipradar_agent/scan_service.py`, `services/agent/tests/test_workflow_background_updates.py`, `services/agent/tests/test_architecture_boundaries.py`, `docs/architecture-layer-boundaries.md`.
  - Acceptance: background valuation attempt timing/error capture and background progress projection/model-copy helpers live in the workflow layer; `ScanService` passes the injected valuation policy into workflow helpers but no longer directly calls `valuation_policy.evaluate()` or `background_progress_update()`; AI refinement, late sold refresh, and identity correction behavior remains unchanged; helper tests cover success/error valuation timing and progress projection; static boundary tests fail if low-level helper logic returns to `scan_service.py`; focused/full backend and Extension tests pass.
