# FlipRadar Product Steering

> Current baseline: **production-oriented portfolio-grade local-first AI decision-support system**  
> Updated: **2026-08-01**  
> Status: supersedes the 2026-06 PoC and 2026-07 MVP-platform baselines as the active product steering source.

FlipRadar is no longer treated as a PoC/MVP-only build. It remains a personal/portfolio project, not a commercial SaaS production launch, but future work should use production-oriented product discipline: stable contracts, traceable decisions, modular architecture, measurable AI quality, and clean user-facing failure states.

## Product positioning

- FlipRadar is a Chrome-first Whatnot livestream decision-support tool.
- The user manually clicks `Scan`; the system captures a livestream frame, identifies likely diecast / Hot Wheels products, retrieves pricing evidence, calculates a deterministic valuation, and presents risk/provenance.
- The system is **decision support only**. It must never auto-bid, auto-order, auto-checkout, or expose a transaction-execution tool.
- The current product center is carded Hot Wheels / diecast, but architecture must not assume a complete catalog because real scan targets are broad and noisy.

## Current user journey

1. User opens a Whatnot livestream and pairs the local agent session.
2. User clicks `Scan`.
3. Extension captures the current video frame and sends it to the local FastAPI agent.
4. Agent runs recognition through provider-neutral ports.
5. Identity normalization / query planning creates pricing-safe product queries.
6. Active listing evidence returns first when available.
7. Sold listing evidence may refresh later because provider latency is often slower than the live-auction decision window.
8. UI displays active estimate, sold verification when available, warnings, evidence provenance, candidate/gallery images, and history.
9. User may manually select/correct a candidate/listing image and trigger repricing.

## Product principles

- **Active-first, sold-late**: fast active asking evidence improves live usability; sold evidence remains the preferred market-value basis when available.
- **Evidence semantics stay explicit**: active asking, sold transaction, rejected evidence, provider provenance, and user corrections must not be collapsed into one generic “price.”
- **Low recognition confidence does not stop pricing**: low confidence should add risk warnings and push manual verification, not automatically halt evidence retrieval.
- **AI is for identity and evidence quality**: AI/verifier layers may normalize, compare, explain, and arbitrate candidates; deterministic valuation owns final arithmetic.
- **Human-in-the-loop**: final product identity, bid decision, and any purchase action stay with the user.
- **Traceability over magic**: every scan should be inspectable through timing, selected query, accepted/rejected evidence, and provider status.

## Current product risks

- Visual search providers can return visually similar but semantically wrong products.
- Marketplace titles contain wrappers, suffixes, category pages, lots, condition noise, and high-price outliers.
- Active asking prices can be inflated; sold listings are slower and may be missing.
- Small curated identity/casting data can improve safety but must not pretend to cover the full product universe.
- Public frame staging, debug payloads, and provider logs require strict redaction and retention discipline.

## Active product backlog direction

The current product line should prioritize:

1. Pricing identity quality: query cleaning, candidate arbitration, rejected evidence explanations, and user correction feedback.
2. Provider reliability: active-first UX, late sold refresh, provider timing visibility, bounded retries, and fallback strategy.
3. Production information architecture: compact dashboard, usable scan history, listing gallery selection, and clear uncertainty language.
4. AI evaluation loop: fixture-backed evals for identity normalization, evidence relevance, high-price support, and future verifier providers.
5. Architecture hardening: modular monolith boundaries, state machine, trace IDs, persistence interfaces, and clean provider packages.

## Non-goals and hard boundaries

- No automatic bidding, checkout, ordering, or transaction agent.
- No secret values in repo, Extension bundle, docs, fixtures, debug payloads, or logs.
- No long-lived storage of raw livestream frames unless explicitly added with retention and privacy controls.
- No claim that third-party scraping/actor evidence is official eBay API evidence.
- No provider-specific response schema leaking into domain valuation or UI contracts.

## Historical context

Earlier `manual-scan-valuation-poc` and `mvp-platform-foundation` specs remain useful historical records and regression context. They should not be used as current scope limits when they conflict with this production-oriented baseline.
