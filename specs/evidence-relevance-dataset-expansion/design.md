# Evidence Relevance Dataset Expansion Design

Status: Draft  
Mode: Lean Industrial  
Related requirements: `requirements.md`

## Overview

FlipRadar's current evidence relevance gate already protects deterministic valuation from obvious bad comparisons. The remaining product risk is dataset scale: the verifier is tested against 10 focused examples, while the Production-Oriented Portfolio PRD calls for at least 100 noisy evidence fixtures and richer reporting.

This slice turns evidence relevance into a repeatable AI/product quality asset:

```text
sanitized provider title / fixture row
  -> EvidenceRelevanceCase
  -> deterministic verifier
  -> EvidenceDecision
  -> acceptance metrics
  -> reason/risk metrics
  -> valuation-contamination trace
```

## Dataset model

The existing JSONL fixture remains the source of truth:

- `schema_version`
- `case_id`
- `normalized_identity`
- `source_title`
- `identity_match`
- `evidence_kind`
- `amount`
- `expected_accepted`
- `label_notes`

This slice adds optional expected labels:

- `expected_rejection_reasons`
- `expected_risk_flags`
- `source_trace`
- `provider_family`

`source_trace` is a sanitized string such as `serper-shopping-log-20260726`, not a raw payload, token, frame URL, or private session reference.

## Eval report

The eval report will keep the current acceptance confusion matrix and add:

- rejection reason confusion by expected reason
- risk flag coverage by expected flag
- valuation contamination cases
- accepted-with-warning cases
- dataset composition counts by evidence kind and provider family

`valuation_contamination_case_ids` means cases expected to be rejected but predicted accepted.

## Fixture expansion strategy

Target composition for 100 rows:

- 30 accepted single-item normal or premium examples
- 20 lot/set/case/multipack/pick-your rejects
- 15 wrong casting or wrong variant rejects
- 10 custom/repaint/parts/damaged rejects
- 10 high-price supported accepted-with-warning examples
- 10 high-price unsupported relative outlier rejects
- 5 unsupported currency / malformed metadata rejects

Rows should be added in batches of 20 to keep review manageable.

## Deterministic vs AI verifier

The deterministic verifier remains the default gate. Future AI-backed verifier experiments should read the same dataset and report deltas, but deterministic hard rejection must remain enforceable.

AI is allowed to help with:

- semantic title ambiguity;
- subtle variant mismatch;
- risk explanation.

AI is not allowed to:

- override deterministic hard rejects without trace;
- output prices;
- modify max-bid arithmetic.

## Testing strategy

- Unit tests cover schema validation, duplicate case ids, expected reason parsing, and risk flag parsing.
- Eval tests assert sample count and zero false positives/false negatives for the current fixture.
- Focused verifier tests cover peer-context high active asking behavior.
- Root package script exposes the expanded eval for local validation.

## Rollout plan

1. Extend eval schema/reporting without changing verifier behavior.
2. Add the first 20 provider-derived fixture rows from existing sanitized debug logs.
3. Repeat in batches until 100 rows.
4. Add CI-style/package script threshold once the dataset is stable.
5. Compare optional AI verifier output against the same dataset later.
