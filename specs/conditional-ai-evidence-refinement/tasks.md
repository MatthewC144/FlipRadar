# Conditional AI Evidence Refinement Tasks

Status: Draft  
Mode: Lean Industrial  
Source: `requirements.md`

- [x] 1. Add conditional evidence verifier wrapper. _(→R1,R2,R3,R5)_
  - Files:
    - `services/agent/src/flipradar_agent/evidence_relevance.py`
    - `services/agent/tests/test_evidence_relevance.py`
  - Acceptance:
    - Clean deterministic evidence does not call the delegate.
    - Accepted-with-risk evidence calls the delegate.
    - Delegate output remains evidence-decision-only.

- [x] 2. Add provider selection mode for conditional OpenAI. _(→R2,R5)_
  - Files:
    - `services/agent/src/flipradar_agent/app.py`
    - `services/agent/tests/test_app.py`
  - Acceptance:
    - `FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER=conditional_openai` with key selects conditional wrapper.
    - Missing `OPENAI_API_KEY` falls back to deterministic with diagnostics.

- [x] 3. Document async refinement boundary and project decision. _(→R4)_
  - Files:
    - `docs/evidence/ai-identity-layer-verification.md`
    - `docs/PROJECT-LOG.md`
  - Acceptance:
    - Docs state conditional verifier seam is first step toward async refinement.
    - Docs state fast estimate must not wait for optional AI verifier by default.

- [x] 4. Verify deterministic gates. _(→R5)_
  - Files:
    - test output only
  - Acceptance:
    - Evidence relevance eval remains 100 samples PASS.
    - Focused backend tests pass.
    - Agent full test suite passes.

- [x] 5. Add async runtime refinement step. _(→R2,R4,R5)_
  - Files:
    - `services/agent/src/flipradar_agent/app.py`
    - `services/agent/src/flipradar_agent/scan_service.py`
    - `services/agent/tests/test_app.py`
  - Acceptance:
    - Async scan uses deterministic baseline for the fast estimate when conditional verifier is configured.
    - Background refinement calls the conditional verifier after fast progress is saved.
    - Progress can advance from `fast_priced` to `verified` without blocking initial async acceptance.
