# Evidence Labeling Priority Plan

> Last updated: 2026-08-08  
> Source queue: `docs/evidence/ai-evals/real-noisy-scan-evidence-labeling-queue/evidence-labeling-queue.xlsx`  
> Source CSV: `docs/evidence/ai-evals/real-noisy-scan-evidence-labeling-queue/evidence-labeling-queue.csv`  
> Purpose: preserve a future evidence precision / recall / valuation-contamination labeling strategy without making Evidence AI a near-term blocker.

## Current product decision

Evidence AI is deferred as a research/eval seam. The current live product should prioritize:

```text
Identity AI for pricing keyword cleanup
→ deterministic evidence guardrails
→ active/sold evidence warnings
→ continued dataset collection to 100–120 cases
```

Broad evidence-row labeling is intentionally postponed. The queue below is still useful, but it should be treated as a future benchmark plan after the dataset contains enough diverse hard negatives.

## Current queue status

| Metric | Count |
|---|---:|
| Evidence rows | 812 |
| Cases with evidence | 42 |
| Cases without evidence | 9 |
| Human accepted/rejected labels filled | 0 |
| Human accepted/rejected labels pending | 812 |

The AI-agent hardening PRD originally calls for evidence precision, recall, F1, and valuation-contamination metrics. These cannot be computed honestly until evidence rows have human accept/reject labels.

Do not auto-fill `human_expected_accepted` from provider output, deterministic verifier output, or AI output. This column is ground truth.

## Future focused labeling slice

When the project resumes Evidence AI evaluation, start with these three cases. They cover the highest-risk failure modes that have repeatedly caused inflated active/sold prices:

| Priority | Case ID | Rows | Expected identity | Why this case first |
|---:|---|---:|---|---|
| P0-1 | `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | 33 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Many rows contain `custom`, `w/ Real Riders`, and high-price custom variants. Good for testing whether custom/modified rows contaminate a normal Boulevard estimate. |
| P0-2 | `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | 30 | Hot Wheels '62 Corvette Gasser Red | Many rows contain `Super Treasure Hunt`, `STH`, `RLC`, and high-price variants. Good for testing TH/STH contamination. |
| P0-3 | `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | 30 | 2025 Hot Wheels Treasure Hunt Birthday Burner Factory Sealed | Treasure Hunt case with one extreme outlier around `$320.90`. Good for testing high-price outlier and Treasure Hunt acceptance boundaries. |

Labeling these 93 rows would be enough to produce a first partial evidence benchmark focused on contamination risk. It is not enough to claim full production accuracy, and it is not required before continuing current Identity AI + dataset collection work.

## Next slice after P0

After the future P0 evidence slice is complete, label these cases:

| Priority | Case ID | Rows | Expected identity | Main risk |
|---:|---|---:|---|---|
| P1-1 | `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | 27 | Hot Wheels RLC 1997 Toyota Supra HKS | RLC / premium / high-price variant filtering |
| P1-2 | `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | 25 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon Power Trip | Premium variant and high-price outlier handling |
| P1-3 | `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | 29 | Hot Wheels '55 Chevy Bel Air Gasser Orange | Custom/RLC/high-price outlier handling |
| P1-4 | `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | 26 | 2025 Hot Wheels Treasure Hunt Nissan Leaf Nismo RC | Treasure Hunt title matching |
| P1-5 | `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | 29 | Hot Wheels Premium Car Culture World Tour Alfa Romeo GTV6 3.0 | Premium / series matching |

## Labeling rules

Fill these columns in the existing workbook:

- `human_expected_accepted`: `true` or `false`
- `human_rejection_reasons`: one or more comma-separated reason codes when rejected
- `human_risk_flags`: optional warnings for accepted-but-risky rows
- `human_notes`: optional free-text note

Recommended rejection reasons:

- `wrong_casting`
- `wrong_series_or_variant`
- `lot_or_multipack`
- `loose_vs_carded_mismatch`
- `accessory_or_playset`
- `duplicate_listing`
- `price_outlier`
- `custom_or_modified`
- `sth_th_contamination`
- `nft_or_redemption`
- `unclear_or_ambiguous`

## Practical labeling guidance

Use the expected identity columns as the source of truth:

- `expected_candidate`
- `expected_brand`
- `expected_casting`
- `expected_series`
- `expected_variant`
- `expected_pricing_keyword`

Accept a row only if the listing title is close enough that its price could reasonably represent the target item.

Reject rows when they are:

- another casting or model;
- a different high-value variant such as STH/RLC/Chase when the target is not that variant;
- a lot, set, multipack, case, assortment, or pick-your listing;
- a custom, modified, error, unspun, NFT, redemption, or non-standard collectible when the target is a standard carded car;
- a clear price outlier not supported by matching identity evidence;
- too ambiguous to safely use for valuation.

For accepted rows that are not perfect but may still be useful, set `human_expected_accepted=true` and add a `human_risk_flags` value such as:

- `variant_uncertain`
- `color_uncertain`
- `condition_uncertain`
- `price_outlier_review`

## How to work the P0 slice later

Open:

```text
docs/evidence/ai-evals/real-noisy-scan-evidence-labeling-queue/evidence-labeling-queue.xlsx
```

Filter `case_id` to these three values:

```text
ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70
ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41
ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76
```

Fill the four human columns only when the Evidence AI benchmark is intentionally resumed. After labeling, the next engineering step is to import the workbook labels back into the real noisy scan case JSON and rerun the comparison report with evidence metrics enabled.

## Why this remains useful later

The current AI comparison already shows Identity AI improves pricing-keyword quality. A future benchmark can ask whether the evidence gate prevents bad active/sold rows from contaminating valuation.

This P0 slice directly targets that gap:

```text
wrong evidence accepted
→ inflated active/sold center
→ wrong estimated value / max bid
```

Once P0 is labeled, FlipRadar can produce an honest first report for:

- evidence precision;
- evidence recall;
- false acceptance count;
- false rejection count;
- valuation contamination count;
- whether Evidence AI improves or hurts evidence filtering on high-risk rows in a future focused benchmark.
