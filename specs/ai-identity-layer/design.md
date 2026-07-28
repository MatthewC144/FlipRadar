# AI Identity Layer Design

> Mode: Lean Industrial / MVP Mode  
> Created: 2026-07-20

## Overview

The MVP already uses Serper Lens for visual candidate discovery and deterministic valuation for pricing. The next AI-oriented layer should sit between recognition and pricing:

```text
Lens candidates
  → normalize_identity
  → retrieve active/sold evidence
  → verify_evidence_relevance
  → deterministic valuation
  → explain_risk
```

This slice implements the first safe seam: deterministic identity normalization plus risk explanation diagnostics. `normalize_identity` is now an explicit LangGraph node/timing stage before pricing, so future model-backed identity providers can be evaluated and observed without changing comp providers or valuation arithmetic.

## Interfaces

- `IdentityNormalizerPort`
  - input: candidate display name/title
  - output: normalized identity, pricing keyword, confidence, signals, warnings
  - providers: deterministic default; OpenAI-compatible model-backed seam selected by `FLIPRADAR_IDENTITY_PROVIDER=openai`
- `RiskExplainerPort`
  - input: risk flags, normalized identity, evidence counts
  - output: concise user/debug explanation
- `EvidenceRelevanceVerifierPort`
  - input: normalized identity and provider evidence
  - output: accepted evidence, rejected evidence counts, and rejection reasons
  - deterministic default rejects low identity match and marketplace forms such as lot/set/multipack/pick-list unless the normalized identity itself indicates that form
  - providers: deterministic default; OpenAI-compatible model-backed seam selected by `FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER=openai`

## Data model

Add diagnostic fields to `WorkflowDiagnostics`:

- `identity_normalizer_provider`
- `requested_identity_provider`
- `effective_identity_provider`
- `identity_provider_fallback_reason`
- `normalized_identity`
- `risk_explanation`
- `evidence_relevance_provider`
- `requested_evidence_verifier_provider`
- `effective_evidence_verifier_provider`
- `evidence_verifier_fallback_reason`
- `evidence_raw_count`
- `evidence_accepted_count`
- `evidence_rejected_count`
- `evidence_rejection_reasons`

These fields are additive and do not change scan success semantics.

## Error handling

If normalization produces an empty keyword, fallback to the bounded raw candidate name. Normalization must never block pricing when a candidate exists.

If `FLIPRADAR_IDENTITY_PROVIDER=openai` but `OPENAI_API_KEY` is unavailable, the system falls back to deterministic normalization and exposes the fallback reason in diagnostics.

If identity normalization provider execution fails at runtime, the workflow records `normalize_identity` with `error` timing status, falls back to deterministic normalization, and continues pricing.

If evidence relevance verification fails at runtime, the workflow records `verify_evidence_relevance` with `error` timing status, passes through provider evidence, and lets deterministic valuation handle eligibility. This keeps verifier failure non-blocking.

If `FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER=openai` but `OPENAI_API_KEY` is unavailable, the system falls back to deterministic evidence verification and exposes the fallback reason in diagnostics.

## Testing strategy

- Unit tests for noisy Lens/eBay/Fandom-style titles.
- JSONL eval for Lens-title to expected pricing keyword exact match.
- Unit tests for deterministic evidence relevance filtering.
- JSONL eval for evidence title/form/identity-match acceptance decisions.
- Contract drift check after adding diagnostics fields.
- Existing Apify/shopping keyword tests must continue passing.
