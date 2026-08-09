# Runtime Evidence Fast Guard

Date: 2026-08-09

## Context

The 101-case real noisy scan dataset produced two identity-derived evidence-labeling modes:

- `strict`: 96 / 1,640 rows accepted. Very safe, but too conservative for live coverage.
- `balanced`: 962 / 1,640 rows accepted. Much better coverage, but balanced-only audit found high-price tail risk.

Balanced-only audit summary:

- Rows: 856
- Median price: `$9.84`
- P90: `$24.99`
- Max: `$1500.00`
- Rows `>= $50`: 19
- Priority manual-review rows: 32

The product lesson is not "promote balanced wholesale." It is:

> Use broader local evidence acceptance for normal-price rows, but keep high-price / high-identity-gap rows behind stricter deterministic guards or later verifier review.

## Runtime decision

FlipRadar keeps the live scan path fast. This change does not add:

- new provider calls;
- OpenAI / Evidence AI calls;
- database lookups;
- blocking background work.

Instead, the deterministic evidence relevance verifier adds two local O(n) guards over already-retrieved active listings:

1. `high_active_asking_variant_signal_not_in_identity`
   - Active asking row is `>= $50`.
   - Listing title contains a high-price variant/channel signal such as `RLC`, `premium`, `chase`, `Treasure Hunt`, `Super Treasure Hunt`, `Boulevard`, `Car Culture`, `Team Transport`, etc.
   - The normalized identity does not contain the matching signal.
   - Result: reject from valuation.

2. `high_active_asking_distinctive_identity_gap`
   - Active asking row is `>= $50`.
   - Listing title does not retain enough distinctive identity tokens from the normalized identity.
   - Result: reject from valuation.

This protects against cases like a base casting query accepting an expensive RLC / chase / premium variant row simply because the casting tokens overlap.

## Why this preserves speed

The guard uses only:

- compiled regexes;
- token-set comparison;
- decimal amount comparison.

Local benchmark against the current 1,640-row dataset:

- total verifier loop time: about `37 ms`;
- per row: about `0.023 ms`.

A live scan normally checks tens of evidence rows, so the added cost is effectively invisible compared with Lens / Shopping / Apify provider latency.

## What this improves

Primary chain improved:

```text
active/sold listing retrieval
→ evidence relevance filtering
→ valuation input quality
→ max bid / risk warning reliability
```

It does not directly improve:

- frame capture;
- subject crop;
- Lens recognition;
- provider network latency.

## Follow-up

Do not promote balanced labels directly into runtime ground truth yet. The next safe step is:

1. keep strict labels as conservative benchmark data;
2. use balanced-only audit to identify coverage opportunities;
3. add targeted fast guards for high-price tail risks;
4. later compare valuation outcomes before enabling broader balanced acceptance.
