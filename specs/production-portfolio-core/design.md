# Production Portfolio Core Design

## Overview

This slice converts FlipRadar's current string-based identity normalization into the first production-oriented domain boundary required by the portfolio PRD:

```text
Recognition Candidate
→ IdentityNormalizationResult
→ ProductIdentity
→ PricingQueryPlan
→ CompQuery
→ Evidence relevance
→ Deterministic valuation
```

The goal is not to solve every Hot Wheels variant yet. The goal is to stop treating a visual-search page title as the product truth or direct pricing query.

## Architecture

- `packages/contracts/schema/api.schema.json` remains the API source of truth.
- Generated TypeScript/Python contracts expose additive `ProductIdentity` and `PricingQueryPlan` models.
- `services/agent/src/flipradar_agent/identity.py` owns deterministic identity extraction and query planning.
- `services/agent/src/flipradar_agent/graph.py` adds a `build_pricing_query_plan` LangGraph stage after identity normalization.
- Comp providers continue receiving the existing `CompQuery` shape, but the candidate display name is replaced with `PricingQueryPlan.primary_query`.

## Data Models

`ProductIdentity` captures:

- category / brand / product family
- casting / model name
- release year / color / rarity / packaging / condition
- identifiers
- source candidate ids
- field confidence
- uncertain fields
- normalization provider
- identity version

`PricingQueryPlan` captures:

- primary query
- fallback queries
- required anchors
- optional anchors
- excluded terms
- packaging / condition / variant filters
- query version

## Error Handling

Identity extraction is conservative. Unknown fields are recorded in `uncertain_fields`; they do not block pricing in this slice.

If a query plan cannot be built, the graph skips query-plan enrichment and may continue with existing degraded behavior. This keeps fast estimate UX intact.

## Testing Strategy

- Unit tests verify structured Hot Wheels identity extraction and query plan output.
- Workflow tests verify comp providers receive `primary_query`, not the raw visual-search title.
- Contract generation check verifies TS/Python parity.

## Deferred Work

- User-editable identity correction UI.
- Multiple fallback query execution.
- EvidenceDecision contract and accepted/rejected evidence UI.
- AI-backed ProductIdentity provider with image-aware verification.

