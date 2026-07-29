# Conditional AI Evidence Refinement Requirements

Status: Draft  
Mode: Lean Industrial  
Source: High-price evidence policy follow-up from `specs/evidence-relevance-dataset-expansion/design.md`

## Scope

This slice introduces a conditional AI evidence verifier path that preserves FlipRadar's fast estimate experience. The immediate goal is to make AI verification a risk-triggered refinement seam rather than a default synchronous dependency.

Out of scope for this first slice:

- Making OpenAI calls required for local tests or CI.
- Changing valuation arithmetic or max-bid policy.
- Blocking active-listing fast estimates on model-backed evidence verification.
- Replacing deterministic evidence relevance guardrails.

## R1 — Deterministic verifier remains the fast default

WHEN evidence has no high-risk relevance signal, THE SYSTEM SHALL use the deterministic evidence relevance result without calling an AI verifier.

## R2 — AI verifier is conditional

WHEN deterministic evidence relevance produces accepted-but-risky evidence, THE SYSTEM SHALL support escalating that evidence batch to an optional AI verifier provider.

IF the optional AI verifier is not configured, THEN THE SYSTEM SHALL continue with deterministic evidence relevance and expose the fallback reason in provider selection diagnostics.

## R3 — AI verifier does not own pricing

WHEN the AI verifier is called, THE SYSTEM SHALL only ask for evidence acceptance, rejection reasons, and risk flags.

THE SYSTEM SHALL NOT allow the AI verifier to output prices, net profit, or max-bid arithmetic.

## R4 — Future async refinement is preserved

WHEN fast estimate UX is used, THE SYSTEM SHALL be able to return deterministic fast pricing before optional AI refinement completes.

The first implementation MAY provide the conditional verifier seam synchronously, but the design SHALL keep the policy separable so it can move behind an async refinement job later.

## R5 — Local validation stays deterministic

WHEN tests run without API keys, THE SYSTEM SHALL not perform network model calls.

IF `FLIPRADAR_EVIDENCE_VERIFIER_PROVIDER=conditional_openai` is configured without `OPENAI_API_KEY`, THEN THE SYSTEM SHALL fall back to deterministic evidence relevance.
