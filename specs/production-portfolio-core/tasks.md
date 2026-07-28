# Production Portfolio Core Tasks

- [x] 1. Add `ProductIdentity` and `PricingQueryPlan` to API contracts. _(→R1,R2,R3)_
  - Files: `packages/contracts/schema/api.schema.json`, generated TS/Python contracts.
  - Acceptance: contract drift check passes.

- [x] 2. Implement deterministic ProductIdentity builder. _(→R1)_
  - Files: `services/agent/src/flipradar_agent/identity.py`.
  - Acceptance: unit test covers Hot Wheels year/color/packaging/source candidate/uncertain fields.

- [x] 3. Implement deterministic PricingQueryPlan builder. _(→R2)_
  - Files: `services/agent/src/flipradar_agent/identity.py`.
  - Acceptance: unit test covers required anchors, optional anchors, excluded terms, query version.

- [x] 4. Wire query plan into LangGraph pricing path. _(→R2,R3,R4)_
  - Files: `services/agent/src/flipradar_agent/graph.py`, `services/agent/src/flipradar_agent/scan_service.py`, `services/agent/src/flipradar_agent/jobs.py`.
  - Acceptance: workflow test proves comp provider receives `PricingQueryPlan.primary_query`.

- [x] 5. Surface identity/query plan in diagnostics. _(→R3)_
  - Files: `packages/contracts/schema/api.schema.json`, `apps/extension/src/main.ts`.
  - Acceptance: extension typecheck passes.

- [x] 6. Surface ProductIdentity in the main dashboard. _(→R1,R3)_
  - Files: `apps/extension/src/main.ts`, `apps/extension/tests/main.test.ts`.
  - Acceptance: dashboard view model exposes casting/year/color/packaging/uncertain fields and pricing query without layout overflow.

- [x] 7. Add user-editable identity correction flow. _(→R1,R4,R6)_
  - Files: `packages/contracts/schema/api.schema.json`, `services/agent/src/flipradar_agent/app.py`, `services/agent/src/flipradar_agent/scan_service.py`, `apps/extension/src/main.ts`.
  - Acceptance: user can edit identity fields, backend rebuilds query plan, reprices, updates scan progress, and tests cover endpoint/client behavior.

- [x] 8. Add EvidenceDecision contract and accepted/rejected evidence UI. _(→R3,R5)_
  - Files: `packages/contracts/schema/api.schema.json`, `services/agent/src/flipradar_agent/evidence_relevance.py`, `services/agent/src/flipradar_agent/graph.py`, `apps/extension/src/main.ts`.
  - Acceptance: rejected evidence decisions return through API/progress, rejected comparisons appear in dashboard and copy diagnostics, valuation only receives accepted evidence.

- [x] 9. Expand Hot Wheels identity/query fixtures to PRD target volume. _(→R5)_
  - Files: `services/agent/src/flipradar_agent/identity_query_plan_eval.py`, `services/agent/tests/fixtures/identity_query_plan.hotwheels.jsonl`, `services/agent/tests/test_identity_query_plan_eval.py`, `package.json`.
  - Acceptance: 30-case ProductIdentity + PricingQueryPlan eval passes with exact match rate 1.0.
