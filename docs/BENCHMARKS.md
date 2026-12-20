# Whatnot FlipRadar Benchmarks

> Scope: deterministic regression gates and small, explicitly labeled local/provider latency samples.

## Reading these results correctly

Whatnot FlipRadar reports two different kinds of evidence:

1. **Deterministic regression benchmarks** protect known behavior on versioned, labeled fixtures. They are reproducible and appropriate for local or CI-style checks.
2. **Live/provider timing snapshots** explain architectural trade-offs but are not statistically powered performance claims. Provider results drift with network conditions, quota, marketplace inventory, and query quality.

A perfect fixture score means the current policy handles the labeled cases. It does not mean 100% accuracy on unseen images or marketplace listings.

## Quality regression gates

| Evaluation | Samples | Result | What it measures |
|---|---:|---:|---|
| Evidence relevance | 100 | Precision 1.000; recall 1.000; F1 1.000; FP/FN 0/0 | Whether a comparable should enter valuation |
| Rejection-reason exact match | 55 applicable rejected cases | 1.000 | Whether rejected evidence receives the expected reason set |
| Risk-flag exact match | 45 accepted cases | 1.000 | Whether accepted-but-risky evidence receives expected warnings |
| Valuation contamination | 100 | 0 cases | Expected rejects that were incorrectly allowed into valuation |
| Identity normalization | 6 | 6/6 exact match | Noisy page titles to normalized pricing keywords |
| Sold-title relevance | 5 | Candidate-match FP/FN 0/0; valuation-eligible FP/FN 0/0 | Product match and pricing eligibility as separate axes |
| Golden trace replay | 11 | 11/11 passing | End-to-end pricing-pipeline decisions through fixture-backed LangGraph scans |

The 100-row evidence set includes active and sold listings, accepted and rejected examples, lots/sets/cases, loose or damaged items, customized/parts-only listings, wrong castings, supported high-price variants, and unsupported relative outliers. Rows derived from provider logs are sanitized before being committed.

### Reproduce

```bash
pnpm agent:eval:identity-normalization
pnpm agent:eval:identity-query-plan
pnpm agent:eval:sold-relevance
pnpm agent:eval:evidence-relevance
```

Evaluation sources:

- `services/agent/tests/fixtures/identity_normalization.hotwheels.jsonl`
- `services/agent/tests/fixtures/identity_query_plan.hotwheels.jsonl`
- `services/agent/tests/fixtures/sold_comp_relevance_v2.hotwheels_regression.jsonl`
- `services/agent/tests/fixtures/evidence_relevance.hotwheels.jsonl`
- `services/agent/tests/fixtures/golden_traces/hotwheels_pricing_pipeline.v1.json`

## Automated verification

Run `pnpm test`, `pnpm test:quality` and `pnpm test:browser` from [the setup guide](../README.md#local-development). Two private-manifest checks skip on a public checkout. The browser scenario verifies delivery and suppression at the DOM using simulated providers. It makes no claim about provider quality.

The query plan fixture uses the canonical uppercase HW acronym for casting names and anchors. Eight old expectations used mixed case. The high-price Skyline regression now includes both an explicit GT-R BNR34 listing and a separate incomplete variant that must be rejected. These fixture changes document existing policy and provide no evidence of improved live accuracy.

## Paired decision evaluation

Freeze the product list, review rubric, target deadline and timestamped sold evidence before scoring. Have reviewers check the exact variant and single-item comparability independently of model output. Use one JSON line per strategy and case, including failures. Separate first visible estimates and final prices into different strategies. This illustrative example uses synthetic values.

```json
{"case_id":"demo-01","strategy":"first","reference_cents":1500,"variant_correct":true,"kind":"asking","shown_cents":1700,"visible_ms":2100,"cost_usd":"0.003","corrected":false}
{"case_id":"demo-01","strategy":"final","reference_cents":1500,"variant_correct":true,"kind":"sold","shown_cents":1500,"visible_ms":8200,"cost_usd":"0.08","corrected":false}
```

```bash
PYTHONPATH=services/agent/src:packages/contracts/generated/python \
  services/agent/.venv/bin/python -m flipradar_agent.decision_eval \
  /path/to/reviewed.jsonl --deadline-ms 5000
```

Use integer USD cents and elapsed milliseconds from capture to visible price. For `failure` and `abstain`, set price and time to null. Use a null reference only after review determines there is no defensible price. Unreviewed rows need adjudication first. Missing costs produce a null cost metric.

Coverage, correction rate and timely comparable rate include every scan in the denominator. A timely comparable requires a correct variant and a valid reference within the chosen time limit. Price error, strictly positive overvaluation rate and nearest-rank P95 use only comparable outputs. Wrong variants and unpriceable outputs have a separate count. Cost per timely comparable includes spend on failures. Report all metrics together to expose selective abstention. The 5-second example is a parameter, not a measured service target.

## Live provider latency snapshot

The following samples were recorded during local Hot Wheels scans with the then-current provider configuration. They are useful for validating the fast-path design, not for claiming an SLA.

### Marketplace retrieval

| Path | n | Observations | Median | Range |
|---|---:|---|---:|---:|
| Active listings | 4 | 0.87s, 1.33s, 0.88s, 1.61s | 1.11s | 0.87-1.61s |
| Sold listings | 3 | 9.54s, 8.01s, 7.77s | 8.01s | 7.77-9.54s |

Interpretation: in this small sample, sold retrieval was roughly an order of magnitude slower than the active path. This is why Whatnot FlipRadar returns an active-backed fast estimate when policy permits and treats sold evidence as a late refinement instead of blocking the initial UI.

### Subject crop CPU spike

Environment: local Mac CPU, `IDEA-Research/grounding-dino-tiny`, one recorded debug frame.

| Mode | Result |
|---|---:|
| Cold/model-load runs | 12.8-39.3s |
| Warm runs | 2.94-5.85s |
| Warm p50 estimate | approximately 3.6-3.8s |

Interpretation: the detector proved the backend crop seam and fail-open behavior, but it did not meet the project target of warm p50 <= 400ms and p95 <= 800ms. It should remain disabled/shadow-only on this CPU path until GPU inference or a lighter detector is evaluated.

## What is not yet benchmarked

The repository should not claim the following metrics yet:

- unseen-image top-1 or top-3 recognition accuracy;
- exact casting/variant accuracy on a held-out image set;
- end-to-end valuation MAE/MAPE against human-reviewed sold comps;
- production P50/P95/P99 latency;
- degraded-scan rate under representative traffic;
- conditional AI verifier lift over the deterministic baseline;
- throughput, concurrency limit, or provider rate-limit behavior.

Provider confidence is not recognition accuracy. For example, a Lens candidate returning 61% confidence is one model output for one scan, not evidence that the system is 61% accurate.

## Next benchmark plan

### 1. Recognition and identity dataset

Collect 100-200 consented scan frames across mainline, premium, Treasure Hunt/Super Treasure Hunt, ambiguous card art, glare, clutter, and partial occlusion. Label:

- correct casting and variant;
- acceptable top-k candidates;
- identity fields: brand, casting, year, color, packaging, rarity;
- crop success/failure and selected bounding box.

Report top-1, top-3, casting exact match, per-field precision/recall/F1, and bootstrap confidence intervals.

### 2. End-to-end pricing set

Freeze a time-stamped set of human-reviewed sold comparables. Compare:

- raw Lens title to direct marketplace search baseline;
- normalized identity without evidence gate;
- full identity plus evidence gate;
- fast active-backed estimate;
- sold-refined estimate.

Primary safety metric: irrelevant-comparable acceptance precision. Secondary metrics: valuation coverage, absolute/percentage error where a defensible reference price exists, and degraded-result rate.

### 3. Latency protocol

Run at least 100 scans per configuration after warm-up and report stage-level P50/P95/P99 for:

- subject crop;
- recognition;
- identity normalization;
- active retrieval;
- sold retrieval;
- evidence verification;
- time to first usable estimate;
- time to final refinement.

Record provider, model, hardware, network region, cache state, timeout configuration, and failure count with every run.

## Benchmark integrity rules

- Keep a held-out set that is not used to tune deterministic rules or prompts.
- Version datasets and policy/model configuration with every report.
- Separate fixture regression results from live-provider results.
- Publish false-positive and false-negative case IDs, not only aggregate scores.
- Never turn provider timeouts or missing results into silently successful samples.
- Preserve degraded-result and valuation-suppression semantics during comparisons.
