# Evidence Relevance Dataset Expansion Requirements

Status: Draft  
Mode: Lean Industrial  
Source: `docs/FlipRadar_Production_Oriented_Portfolio_PRD.md` Requirement 3

## Scope

This slice expands FlipRadar's evidence relevance evaluation from a small fixture gate into a portfolio-grade, PRD-aligned quality gate for pricing evidence.

The goal is to reduce valuation contamination from noisy active/sold listings while preserving legitimate high-price Hot Wheels variants.

Out of scope:

- Replacing the active/sold providers.
- Changing deterministic valuation arithmetic.
- Requiring live provider smoke tests in CI.
- Introducing paid AI verifier calls as a required local test path.

## R1 — Dataset schema carries expected reasons

WHEN an evidence relevance fixture is loaded, THE SYSTEM SHALL support expected rejection reasons and expected risk flags in addition to expected accepted/rejected status.

IF a fixture is accepted with warning, THEN THE SYSTEM SHALL allow expected risk flags without requiring rejection reasons.

## R2 — Eval report exposes reason-level quality

WHEN the evidence relevance eval runs, THE SYSTEM SHALL report precision, recall, F1, false positives, false negatives, and per-reason accuracy for rejection reasons and risk flags.

IF a false accepted evidence case appears, THEN THE eval report SHALL list the case id so valuation contamination can be traced.

## R3 — Dataset scales to PRD target volume

WHEN this slice is complete, THE SYSTEM SHALL include at least 100 evidence relevance fixtures.

The fixtures SHALL include active and sold examples, accepted and rejected examples, normal mainline cars, high-price supported variants, noisy marketplace titles, lots, sets, case packs, pick/choose listings, custom/repaint/parts/damaged listings, and wrong casting/variant examples.

## R4 — Dataset uses real noisy provider-derived examples safely

WHEN provider-derived examples are added, THE SYSTEM SHALL sanitize sensitive data and avoid committing API keys, raw frame payloads, session tokens, or private user data.

Provider-derived fixture rows MAY preserve product/listing titles and normalized identity labels needed for deterministic eval.

## R5 — Evaluation remains deterministic by default

WHEN local tests or CI-style checks run, THE SYSTEM SHALL use the deterministic evidence relevance verifier by default.

IF an AI-backed verifier is evaluated later, THEN it SHALL be optional and compared against the same fixture dataset without becoming a required local gate.

## R6 — Package script exposes the expanded eval gate

WHEN developers validate the project, THE SYSTEM SHALL expose a root package script that runs the expanded evidence relevance eval with stable output.

The script SHALL fail when the dataset is invalid or when required quality thresholds are not met.
