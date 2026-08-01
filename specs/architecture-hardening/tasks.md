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
