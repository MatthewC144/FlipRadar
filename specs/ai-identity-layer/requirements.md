# AI Identity Layer Requirements

> Mode: Lean Industrial / MVP Mode  
> Created: 2026-07-20

## R1 — Normalize noisy recognition titles

WHEN the recognition provider returns marketplace/page titles, THE SYSTEM SHALL derive a bounded pricing identity that removes page suffixes, marketplace noise, and non-product phrases while preserving Hot Wheels identity anchors.

## R2 — Keep pricing non-blocking

IF recognition returns at least one plausible candidate, THEN THE SYSTEM SHALL continue active/sold pricing even when identity confidence is low.

## R3 — Explain risk without owning arithmetic

WHEN identity or evidence quality is weak, THE SYSTEM SHALL expose a concise risk explanation and flags, while deterministic valuation policy remains the only source of max-bid arithmetic.

## R4 — Stay provider-abstract

WHEN a future AI provider is added, THE SYSTEM SHALL be able to replace deterministic identity normalization and evidence reasoning without changing comp provider or valuation interfaces.

