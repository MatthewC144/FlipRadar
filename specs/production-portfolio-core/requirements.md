# Production Portfolio Core Requirements

Source PRD: `docs/FlipRadar_Production_Oriented_Portfolio_PRD.md`

## R1 — Structured Product Identity

WHEN a scan has at least one recognition candidate, THE SYSTEM SHALL produce a `ProductIdentity` object that preserves the original candidate id, normalization provider, field-level confidence, uncertain fields, and an identity version.

IF a field cannot be inferred safely from recognition output, THEN THE SYSTEM SHALL mark that field uncertain rather than inventing product details.

## R2 — Canonical Pricing Query Plan

WHEN a `ProductIdentity` is available, THE SYSTEM SHALL build a deterministic `PricingQueryPlan` with a bounded primary query, fallback queries, required anchors, optional anchors, excluded terms, filters, and query version.

IF the visual-search title contains marketplace suffixes or noisy listing text, THEN pricing providers SHALL receive the query plan primary query instead of the raw title.

## R3 — Pricing Traceability

WHEN a scan result or progress result is returned, THE SYSTEM SHALL expose the product identity, pricing query plan, selected query, query version, and required anchors through the API contract and diagnostics.

## R4 — Repricing Consistency

IF candidate verification selects a different candidate for repricing, THEN THE SYSTEM SHALL rebuild identity and query plan before retrieving repriced evidence.

## R5 — Regression Safety

WHEN contracts or query planning behavior change, THE SYSTEM SHALL include unit or workflow tests that prove contract parity and provider query behavior.

## R6 — User Identity Correction

WHEN a user corrects product identity fields, THE SYSTEM SHALL persist the corrected identity in scan progress, rebuild the pricing query plan, rerun evidence retrieval, rerun evidence relevance filtering, and return an updated valuation or degraded result.

IF correction repricing fails, THEN THE SYSTEM SHALL preserve the corrected identity and explain the repricing failure rather than discarding the user correction.
