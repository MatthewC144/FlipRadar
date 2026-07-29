# Evidence Relevance Dataset Expansion Tasks

Status: Draft  
Mode: Lean Industrial  
Source: `docs/FlipRadar_Production_Oriented_Portfolio_PRD.md` Requirement 3

- [x] 1. Extend evidence relevance eval schema with expected reasons and risk flags. _(→R1,R2)_
  - Files:
    - `services/agent/src/flipradar_agent/evidence_relevance_eval.py`
    - `services/agent/tests/test_evidence_relevance_eval.py`
  - Acceptance:
    - Dataset loader accepts `expected_rejection_reasons` and `expected_risk_flags`.
    - Unknown fields remain rejected.
    - Duplicate case id protection remains.

- [x] 2. Add reason-level and risk-flag reporting. _(→R2)_
  - Files:
    - `services/agent/src/flipradar_agent/evidence_relevance_eval.py`
    - `services/agent/tests/test_evidence_relevance_eval.py`
  - Acceptance:
    - Report includes reason metrics.
    - Report includes risk flag metrics.
    - Report lists `valuation_contamination_case_ids`.

- [x] 3. Add first 20 provider-derived noisy fixture rows. _(→R3,R4)_
  - Files:
    - `services/agent/tests/fixtures/evidence_relevance.hotwheels.jsonl`
  - Acceptance:
    - Dataset reaches at least 30 rows.
    - Rows include sanitized active and sold examples.
    - Eval remains false positive/false negative free for deterministic verifier.

- [ ] 4. Add second 20 provider-derived noisy fixture rows. _(→R3,R4)_
  - Files:
    - `services/agent/tests/fixtures/evidence_relevance.hotwheels.jsonl`
  - Acceptance:
    - Dataset reaches at least 50 rows.
    - Rows include wrong casting/variant and noisy marketplace title examples.

- [ ] 5. Add high-price supported and unsupported coverage batch. _(→R3,R4)_
  - Files:
    - `services/agent/tests/fixtures/evidence_relevance.hotwheels.jsonl`
    - `services/agent/tests/test_evidence_relevance.py`
  - Acceptance:
    - Dataset includes at least 10 high-price supported accepted-with-warning examples.
    - Dataset includes at least 10 high-price unsupported relative-outlier reject examples.

- [ ] 6. Expand dataset to 100 rows and lock composition checks. _(→R3,R4)_
  - Files:
    - `services/agent/tests/fixtures/evidence_relevance.hotwheels.jsonl`
    - `services/agent/tests/test_evidence_relevance_eval.py`
  - Acceptance:
    - Dataset has at least 100 rows.
    - Test verifies minimum active/sold, accepted/rejected, and high-price coverage.

- [ ] 7. Add package script for expanded evidence relevance gate. _(→R5,R6)_
  - Files:
    - `package.json`
  - Acceptance:
    - Root script runs the expanded eval.
    - Script exits non-zero on invalid dataset or threshold failure.

- [ ] 8. Update evidence documentation and project log. _(→R2,R4,R6)_
  - Files:
    - `docs/evidence/ai-identity-layer-verification.md`
    - `docs/PROJECT-LOG.md`
  - Acceptance:
    - Documents summarize dataset size, composition, metrics, and limitations.
    - Notes explicitly state live provider smoke remains non-CI.
