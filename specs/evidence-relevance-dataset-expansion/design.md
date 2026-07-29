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

## High-price evidence policy

Hot Wheels high prices are market-dynamic: a vehicle can become expensive because of a short-lived collector trend, a newly popular casting, a hidden variant, or social attention that is not represented in a static keyword list. This project will not attempt to maintain a complete "high-price Hot Wheels catalog" inside deterministic code.

Instead, high-price evaluation is layered:

1. Static high-price signals are positive support only. Strong signals such as `RLC`, `Super Treasure Hunt`, `Convention`, `Collector Edition`, `Godzilla`, `Elite 64`, `Team Transport`, `Datsun 510`, `Nissan Skyline`, `Toyota Supra`, `Custom '62 Chevy`, and `'83 Chevy` can keep a high active asking eligible with a warning. Absence of these signals does not prove the price is invalid.
2. Peer distribution is the main deterministic safety check. If one active asking price is extremely high relative to same-query peers and lacks specific high-price support, the evidence is rejected from valuation as `active_asking_relative_outlier_without_support`.
3. Generic words such as `premium` are not enough by themselves. They can describe many normal retail releases and should not automatically justify a large active asking price.
4. AI verifier support should be conditional and asynchronous. It may help explain variant ambiguity or market context for high-risk scans, but it must not block the fast estimate path or replace deterministic valuation arithmetic.

The UI/product flow should therefore prefer:

```text
fast estimate from active evidence + deterministic peer filtering
  -> sold evidence and deeper verification update asynchronously
  -> conditional AI verifier only for high-risk, conflicting, or ambiguous evidence
```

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
