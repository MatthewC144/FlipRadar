# Real Noisy Scan Labeling Queue

- Manifest: `services/agent/tests/fixtures/real-noisy-scans/manifest.json`
- Case count: 55
- Pending human label: 55
- Strict ready: false

Ground truth must be filled by human review. Do not copy system output into expected fields without checking the frame.

Suggested label fields per case:

- `recognition.expected_candidate`
- `identity.expected_brand / expected_casting / expected_series / expected_variant / expected_pricing_keyword`
- `failure_categories`
- `evidence.expected_decisions[]` accept/reject for each evidence row
- `review_status=labeled` only after the above are reviewed

## hotwheels-smoke-001

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/hotwheels-smoke-001-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 0
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
|  |  | No candidate |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | degraded |  | `` | `{"recognize_item": 0}` |
| identity_ai | degraded |  | `` | `{"recognize_item": 0}` |
| identity_conditional_evidence_ai | degraded |  | `` | `{"recognize_item": 0}` |
| full_multimodal_verifier | degraded |  | `` | `{"recognize_item": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
|  |  |  | No active evidence |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-7b2ec10b-7b23-45be-91ad-e205b32feaeb

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-7b2ec10b-7b23-45be-91ad-e205b32feaeb-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 0
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
|  |  | No candidate |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | degraded |  | `` | `{"recognize_item": 0}` |
| identity_ai | degraded |  | `` | `{"recognize_item": 0}` |
| identity_conditional_evidence_ai | degraded |  | `` | `{"recognize_item": 0}` |
| full_multimodal_verifier | degraded |  | `` | `{"recognize_item": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
|  |  |  | No active evidence |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-611f7755-63b0-44b2-8792-1921ba567a50

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-611f7755-63b0-44b2-8792-1921ba567a50-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 0
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
|  |  | No candidate |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | degraded |  | `` | `{"recognize_item": 0}` |
| identity_ai | degraded |  | `` | `{"recognize_item": 0}` |
| identity_conditional_evidence_ai | degraded |  | `` | `{"recognize_item": 0}` |
| full_multimodal_verifier | degraded |  | `` | `{"recognize_item": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
|  |  |  | No active evidence |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-1431003e-e0dc-473e-a762-a1ba59151f01

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-1431003e-e0dc-473e-a762-a1ba59151f01-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 0
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
|  |  | No candidate |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | degraded |  | `` | `{"recognize_item": 0}` |
| identity_ai | degraded |  | `` | `{"recognize_item": 0}` |
| identity_conditional_evidence_ai | degraded |  | `` | `{"recognize_item": 0}` |
| full_multimodal_verifier | degraded |  | `` | `{"recognize_item": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
|  |  |  | No active evidence |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-d82cc222-caa5-4554-8141-63999ab392de

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-d82cc222-caa5-4554-8141-63999ab392de-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 33
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 46.64% | Chevrolet Chevelle SS 1970 Wagon Hot Wheels |
| 2 | 45.20% | Hot Wheels '70 Chevelle SS Wagon |
| 3 | 14.69% | Mattel \| Toys \| Hot Wheels Monster Trucks 5 Bigfoot \| Poshmark |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | Chevrolet Chevelle SS 1970 Wagon Hot Wheels | `hot wheels` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1232, "verify_evidence_relevance": 1}` |
| identity_ai | complete | Chevrolet Chevelle SS 1970 Wagon Hot Wheels | `hot wheels chevrolet chevelle ss 1970 wagon` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 3, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| identity_conditional_evidence_ai | complete | Chevrolet Chevelle SS 1970 Wagon Hot Wheels | `hot wheels chevrolet chevelle ss 1970 wagon` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |
| full_multimodal_verifier | complete | Hot Wheels '70 Chevelle SS Wagon | `hot wheels 70 chevelle ss wagon` | `{"build_pricing_query_plan": 0, "calculate_repriced_valuation": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "retrieve_repriced_comps": 1092, "verify_candidate": 7958, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `16417412996342978982` | $12.99 | Hot Wheels '70 Chevelle SS Wagon Wagons New 2026 |
| 2 | `736032925604062292` | $14.99 | Hot Wheels 1970 Chevrolet Chevelle SS Wagon Yenko Diecast Model Car |
| 3 | `8497912627003396478` | $13.29 | Hot Wheels '70 Chevelle SS Wagon |
| 4 | `15295581867809057309` | $6.99 | Hot Wheels Premium Car Culture Fast Wagons '70 Chevelle SS Wagon |
| 5 | `15538222313626011346` | $10.99 | Hot Wheels '70 Chevelle SS Wagon Toy Car |
| 6 | `16290093466976982783` | $7.64 | Hot Wheels Premium: '70 Chevelle SS Wagon |
| 7 | `14212053624306811536` | $39.99 | Hot Wheels '70 Chevelle SS Wagon (Super Treasure Hunt) 2012 - 132/247 |
| 8 | `5052865886389921243` | $5.00 | Hot Wheels 2009 New Models: 1970 Chevrolet Chevelle SS Station Wagon |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-c515cf2a-a3fe-45f5-9eb6-439b4cc1f4ce

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-c515cf2a-a3fe-45f5-9eb6-439b4cc1f4ce-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 0
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 60.15% | Matchbox 2025 - 2023 Bmw M2 [77/125] \| MercadoLibre |
| 2 | 10.94% | BMW M2 Matchbox 1:64 NEUVE - Etsy Canada |
| 3 | 10.38% | Vintage 1973 Matchbox Lesney Superfast Toe Joe No. 74 Diecast Truck - Etsy Australia |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | degraded | Matchbox 2025 - 2023 Bmw M2 [77/125] \| MercadoLibre | `matchbox 2025 2023 bmw m2` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 385, "verify_evidence_relevance": 0}` |
| identity_ai | degraded | Matchbox 2025 - 2023 Bmw M2 [77/125] \| MercadoLibre | `matchbox 2025 2023 bmw m2` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |
| identity_conditional_evidence_ai | degraded | Matchbox 2025 - 2023 Bmw M2 [77/125] \| MercadoLibre | `matchbox 2025 2023 bmw m2` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |
| full_multimodal_verifier | degraded | Matchbox 2025 - 2023 Bmw M2 [77/125] \| MercadoLibre | `matchbox 2025 2023 bmw m2` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
|  |  |  | No active evidence |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 30
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 56.28% | 2025 HOT WHEELS HW CELEBRATION RACERS 5/10 HW TREASURE HUNT BIRTHDAY BURNER |
| 2 | 14.43% | Hot Wheels Fast & Furious Fast X Datsun Z40Z \| Mercari |
| 3 | 18.19% | Hot Wheels BIRTHDAY BURNER JBC26 2025 Treasure Hunt Collectible Rare Model Perfect Condition - Etsy |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | 2025 HOT WHEELS HW CELEBRATION RACERS 5/10 HW TREASURE HUNT BIRTHDAY BURNER | `2025 hot wheels hw celebration racers hw treasure hunt birthday burner` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 2507, "verify_evidence_relevance": 1}` |
| identity_ai | complete | 2025 HOT WHEELS HW CELEBRATION RACERS 5/10 HW TREASURE HUNT BIRTHDAY BURNER | `2025 hot wheels hw celebration racers 5/10 hw treasure hunt birthday burner` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| identity_conditional_evidence_ai | complete | 2025 HOT WHEELS HW CELEBRATION RACERS 5/10 HW TREASURE HUNT BIRTHDAY BURNER | `2025 hot wheels hw celebration racers 5/10 hw treasure hunt birthday burner` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 4045}` |
| full_multimodal_verifier | complete | 2025 HOT WHEELS HW CELEBRATION RACERS 5/10 HW TREASURE HUNT BIRTHDAY BURNER | `2025 hot wheels hw celebration racers 5/10 hw treasure hunt birthday burner` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 191, "verify_evidence_relevance": 4108}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `17866587962926749463` | $1.00 | Hot Wheels Birthday Burner Treasure Hunt Celebration Racers Series |
| 2 | `14407697423621877044` | $10.00 | 2025 Hot Wheels Treasure Hunt Birthday Burner - Hw Celebration Racers |
| 3 | `15715949477590631018` | $5.95 | Hot Wheels Birthday Burner Treasure Hunt Celebration Racers Diecast Car |
| 4 | `16857447025471076127` | $16.36 | Hot Wheels Birthday Burner (Caça ao Tesouro) - HW Celebration Racers |
| 5 | `11699914842463598139` | $6.99 | Hot Wheels 2025 Short Card Hw Celebration Racers Birthday Burner Th |
| 6 | `8214903661849873431` | $3.99 | Hot Wheels Birthday Burner Celebration Series 8/10 |
| 7 | `16075348270141064595` | $9.99 | 2025 Hot Wheels Birthday Burner Rth Series Hw Celebration Racer |
| 8 | `11936599697923181096` | $19.99 | Hot Wheels 2025 Case Treasure Hunt Birthday Burner Celebration |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 17
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 12.59% | Hot Wheels 1996/1998 Alien Collector #390/#729 New On Card B138 |
| 2 | 16.68% | Hot Wheels Alien Space Series Collector #390 "New Item Unopened" Free Postage |
| 3 | 10.77% | 1:64 Hot Wheels Space Series Rescue #3 Of 4 Cars Read Description |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | degraded | Hot Wheels 1996/1998 Alien Collector #390/#729 New On Card B138 | `hot wheels 1996 1998 alien 390 729 on b138` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 898, "verify_evidence_relevance": 1}` |
| identity_ai | degraded | Hot Wheels 1996/1998 Alien Collector #390/#729 New On Card B138 | `hot wheels alien 1996 1998 collector 390 729` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | degraded | Hot Wheels 1996/1998 Alien Collector #390/#729 New On Card B138 | `hot wheels alien 1996 1998 collector 390 729` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | degraded | Hot Wheels 1996/1998 Alien Collector #390/#729 New On Card B138 | `hot wheels alien 1996 1998 collector 390 729` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `3746098298992225454` | $9.99 | 1998 Hot Wheels Artistic License Alien # 729 |
| 2 | `6423437624783338400` | $5.00 | Vintage NEW NOS Hot Wheels #729 Alien Artistic License Series Diecast Car 1998 |
| 3 | `13189265443208233300` | $2.49 | 1998 Hot Wheels Artistic License 1/4 White Alien 1/64 Collector 729 |
| 4 | `10631415400727973077` | $1.99 | Hot Wheels White Alien Car 729 1998 |
| 5 | `16739922889722660717` | $7.00 | 1998 Hot Wheels 729 Artistic License Series 1/4 Alien White W/chrome 3 |
| 6 | `1392109814650934383` | $9.62 | 1998 Hot Wheels #729 Artistic License Series 1/4 ALIEN White w/Chrome 3 Spokes |
| 7 | `18189543061974593142` | $9.42 | Hot Wheels 1996/1998 Alien Collector #390/#729 |
| 8 | `476245046738095099` | $5.99 | Hot Wheels Alien 390 - 1996 Mainline B |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-74fcf754-8777-4592-86cc-5d86c0e5e219

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-74fcf754-8777-4592-86cc-5d86c0e5e219-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 9
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 26.42% | 1999 Hot Wheels "surf Crate" Hot Rod - Etsy |
| 2 | 26.42% | Hot Wheels 2000 First Editions Surf Crate |
| 3 | 17.78% | Vintage Hot Wheels 2001 SURF CRATE MAINELINE GOLD Diecast Vehicle #107 MATTEL |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | 1999 Hot Wheels "surf Crate" Hot Rod - Etsy | `1999 hot wheels surf crate hot rod etsy` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 871, "verify_evidence_relevance": 0}` |
| identity_ai | complete | 1999 Hot Wheels "surf Crate" Hot Rod - Etsy | `1999 hot wheels surf crate hot rod` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |
| identity_conditional_evidence_ai | complete | 1999 Hot Wheels "surf Crate" Hot Rod - Etsy | `1999 hot wheels surf crate hot rod` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |
| full_multimodal_verifier | complete | Hot Wheels 2000 First Editions Surf Crate | `hot wheels 2000 first editions surf crate` | `{"build_pricing_query_plan": 0, "calculate_repriced_valuation": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "retrieve_repriced_comps": 957, "verify_candidate": 4533, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `14243956292079804563` | $7.50 | 1999 Hot Wheels "Surf Crate" Hot Rod |
| 2 | `10021346682688236559` | $11.95 | Surf Crate HW Showroom Hot Wheels *Buy 4, get * |
| 3 | `6547996968507574062` | $16.99 | Surf Crate Treasure Hunt '12 Hot Wheels *Buy 4, get * |
| 4 | `3285868916722491372` | $8.99 | Surf Crate 2000 First Editions Hot Wheels *Buy 4, get * |
| 5 | `9421546407982079165` | $10.00 | Hot Wheels Surf Crate Green car Truck 1/64 Die Cast Free USA Shipping |
| 6 | `1706738561160423553` | $3.95 | Vintage 1999 Hot Wheels Surf Crate Red & Gold White Surf Board |
| 7 | `6035675709400682036` | $9.95 | Vintage 1999 Hot Wheels First Edition Gold Surf Crate W/surfboard - |
| 8 | `15671234361801854813` | $3.00 | Hot Wheels ((1999 Release)) Surf Crate |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 30
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 16.86% | Hot Wheels '62 Corvette Gasser |
| 2 | 16.86% | 2023 Hot Wheels '62 Corvette Gasser Lot of 2 |
| 3 | 16.86% | 62 Corvette Gasser Hot Wheels - Etsy Canada |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | Hot Wheels '62 Corvette Gasser | `hot wheels 62 corvette gasser` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 903, "verify_evidence_relevance": 1}` |
| identity_ai | complete | Hot Wheels '62 Corvette Gasser | `hot wheels 62 corvette gasser` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | Hot Wheels '62 Corvette Gasser | `hot wheels 62 corvette gasser` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 4043}` |
| full_multimodal_verifier | complete | Hot Wheels '62 Corvette Gasser | `hot wheels 62 corvette gasser` | `{"build_pricing_query_plan": 0, "calculate_valuation": 1, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 7366, "verify_evidence_relevance": 4135}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `9570753448017776083` | $89.90 | Hot Wheels Super Treasure Hunt 62 Corvette Gasser Sth |
| 2 | `2573574020204522918` | $9.99 | Hot Wheels '62 Corvette Gasser HW Reverse Rake |
| 3 | `1691786017466936021` | $99.90 | Hot Wheels Super Treasure Hunt 62 Corvette Gasser Sth ️ |
| 4 | `8848619197478340361` | $12.99 | Hot Wheels HW Drag Strip '62 Corvette Gasser Diecast Car |
| 5 | `16317111198524392865` | $35.00 | Hot Wheels 2025 Super Treasure Hunt '62 Corvette Gasser Sth |
| 6 | `5811695561392480025` | $113.68 | 2025 Hot Wheels RLC Factory Sealed '62 Corvette Gasser Super Treasure Hunt |
| 7 | `10553224245449201433` | $175.12 | Hot Wheels Super Treasure Hunt 62 Corvette Gasser |
| 8 | `10002848512951009716` | $4.58 | Hor Wheels 2021- '62 CORVETTE GASSER- HW Gassers- Red & White |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-36959286-f71c-4879-9a13-c918d4be177e

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-36959286-f71c-4879-9a13-c918d4be177e-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 16
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 25.07% | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case,plastic Protector |
| 2 | 25.07% | ミニカー Hot Wheels Nissan Skyline GT-R (BNR34) 2022 Hot Wheels RLC Exclusive Nissan Skyline GT-R BNR34 Nismo Ltd |
| 3 | 22.66% | 2026 Hot Wheels Drop! Brian O'Conner's Nissan Skyline GT-R (R34) just got a 🔥 upgrade in this XL edition packaging! Clean design. Iconic livery. Pure nostalgia |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case,plastic Protector | `2026 hot wheels nissan skyline gtr k case plastic protector` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1114, "verify_evidence_relevance": 2}` |
| identity_ai | complete | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case,plastic Protector | `2026 hot wheels nissan skyline gtr (bnr34) k case` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case,plastic Protector | `2026 hot wheels nissan skyline gtr (bnr34) k case` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | complete | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case,plastic Protector | `2026 hot wheels nissan skyline gtr (bnr34) k case` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 8076, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `11110886080071019212` | $24.99 | Hot Wheels 2026 NEW Case K Nissan Skyline GT-R (BNR34 |
| 2 | `17921134032966324581` | $24.99 | Hot Wheels 2026 NEW Case K Nissan Skyline GT-R (BNR34) SC |
| 3 | `988117681904827642` | $9.99 | 2026 Hot Wheels Nissan Skyline Gtr (bnr34) K Case,plastic Protector |
| 4 | `14330581218702036172` | $39.90 | Hot Wheels 2026 Case K Nissan Skyline Gt-r (bnr34) Long Card |
| 5 | `5328526316187065600` | $28.99 | Hot Wheels 2026 Nissan Skyline Gt-r Bnr34 Case K Release Long Card Jdm |
| 6 | `16927298118586887270` | $20.99 | Hot Wheels 2026 K Case Nissan Skyline Gt-r (bnr34) Mainline |
| 7 | `16538693885017278239` | $36.00 | Hot Wheels 2026 K Case Nissan Skyline GT-R (BNR34 |
| 8 | `10356818624557643332` | $69.99 | Hot Wheels 2026 Case K Nissan Skyline Gt-r (bnr34) |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-ce94c79c-216a-4704-974f-46c19d5a273a

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-ce94c79c-216a-4704-974f-46c19d5a273a-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 0
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 21.92% | New-in-package die-cast metal toy truck. This orange and red vehicle is a Hot Wheels Cool Classics '29 Ford Pickup. It has a Spectrafrost finish and is part of |
| 2 | 14.48% | Auto World 1:64 Die Cast Premium 2020 Ford F-150 Truck 2024 Release 1 - Walmart.com |
| 3 | 12.03% | Auto world 1/64 2020 Ford F-150 Lariat Limited Edition/Deluxe Series Speedway... |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | degraded | New-in-package die-cast metal toy truck. This orange and red vehicle is a Hot Wheels Cool Classics '29 Ford Pickup. It has a Spectrafrost finish and is part of | `hot wheels cool classics 29 ford pickup it has a spectrafrost finish and is` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1250, "verify_evidence_relevance": 1}` |
| identity_ai | degraded | New-in-package die-cast metal toy truck. This orange and red vehicle is a Hot Wheels Cool Classics '29 Ford Pickup. It has a Spectrafrost finish and is part of | `hot wheels cool classics '29 ford pickup spectrafrost` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | degraded | New-in-package die-cast metal toy truck. This orange and red vehicle is a Hot Wheels Cool Classics '29 Ford Pickup. It has a Spectrafrost finish and is part of | `hot wheels cool classics '29 ford pickup spectrafrost` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | degraded | New-in-package die-cast metal toy truck. This orange and red vehicle is a Hot Wheels Cool Classics '29 Ford Pickup. It has a Spectrafrost finish and is part of | `hot wheels cool classics '29 ford pickup spectrafrost` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
|  |  |  | No active evidence |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-52ba4511-fa35-4e75-b2ab-4f35db27610a

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-52ba4511-fa35-4e75-b2ab-4f35db27610a-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 10
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 21.35% | 2020 Hot Wheels The Muppets Animal Ground FX |
| 2 | 13.91% | Hot Wheels Animals Model Vehicles \| Mercari |
| 3 | 17.73% | Hot Wheels The Muppets Series 2021 |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | 2020 Hot Wheels The Muppets Animal Ground FX | `2020 hot wheels the muppets animal ground fx` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 965, "verify_evidence_relevance": 1}` |
| identity_ai | complete | 2020 Hot Wheels The Muppets Animal Ground FX | `2020 hot wheels the muppets animal ground fx` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | 2020 Hot Wheels The Muppets Animal Ground FX | `2020 hot wheels the muppets animal ground fx` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | complete | 2020 Hot Wheels The Muppets Animal Ground FX | `2020 hot wheels the muppets animal ground fx` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 5510, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `16636046074700400064` | $5.90 | Hot Wheels Ground FX Animal Diecast Vehicle |
| 2 | `17183994505027072483` | $10.00 | Hot Wheels The Muppets Animal Ground FX |
| 3 | `18442396588548243356` | $14.58 | Hot Wheels Disney The Muppets Animal Ground FX 5/5 Jim Henson |
| 4 | `11600930124612913468` | $41.02 | hot wheels ground fx, [red] the muppets 5/5 |
| 5 | `2462223256026488502` | $19.00 | Mattel Hot Wheels Disney The Muppets Ground Fx collectible car |
| 6 | `11524485412930255614` | $6.77 | Mattel 2020 Hot Wheels The Muppets Animal Ground FX - New Toys & Collectibles \| Color: Red |
| 7 | `3635349707019566128` | $11.50 | 2021 Hot Wheels Disney The Muppets-animal 5/5 Ground Fx Red W/white 5 |
| 8 | `12900288319528480541` | $17.00 | Hot Wheels Disney The Muppets Animal Ground FX - New Toys & Collectibles \| Color: Red |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 29
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 85.99% | 2015 Hot Wheels '55 CHEVY BEL AIR GASSER #207∞ Orange;flame∞Heat Fleet∞FACTORY ∞ |
| 2 | 10.70% | Petite Voiture Hot Wheels Orange 2006 Classics #30 Series 2 - 1:64 Scale Die-Cast Car With White Lined Wheels Hot Wheels 1955 Chevy |
| 3 | 8.31% | Hot Wheels Hot Wheels Heat Fleet Diecast & Toy Cars |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | 2015 Hot Wheels '55 CHEVY BEL AIR GASSER #207∞ Orange;flame∞Heat Fleet∞FACTORY ∞ | `2015 hot wheels 55 chevy bel air gasser 207 orange flame heat fleet factory` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 939, "verify_evidence_relevance": 2}` |
| identity_ai | complete | 2015 Hot Wheels '55 CHEVY BEL AIR GASSER #207∞ Orange;flame∞Heat Fleet∞FACTORY ∞ | `2015 hot wheels '55 chevy bel air gasser #207 orange flame heat fleet` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | 2015 Hot Wheels '55 CHEVY BEL AIR GASSER #207∞ Orange;flame∞Heat Fleet∞FACTORY ∞ | `2015 hot wheels '55 chevy bel air gasser #207 orange flame heat fleet` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 4122}` |
| full_multimodal_verifier | complete | 2015 Hot Wheels '55 CHEVY BEL AIR GASSER #207∞ Orange;flame∞Heat Fleet∞FACTORY ∞ | `2015 hot wheels '55 chevy bel air gasser #207 orange flame heat fleet` | `{"build_pricing_query_plan": 0, "calculate_valuation": 1, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 8037, "verify_evidence_relevance": 4034}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `13246540876862290282` | $24.55 | 2015 Hot Wheels '55 Chevy Bel Air Gasser 207∞ Orange;flame∞heat |
| 2 | `9610494466148857508` | $17.00 | Hot Wheels 55 Chevy Bel Air Gasser - 2015 Workshop Heat Fleet 207 - |
| 3 | `4986590133630861930` | $10.99 | Hot Wheels 55 Chevy Bel Air Gasser The Collector |
| 4 | `17968126964478594690` | $17.62 | 2015 Hot Wheels 207 Hw Workshop-heat Fleet '55 Chevy Bel Air Gasser |
| 5 | `11506347632972640429` | $10.00 | Hot Wheels Orange Heat Fleet '55 Chevy Bel Air Gasser HTF Hw Workshop 207/2501 |
| 6 | `7639886263723747984` | $14.00 | Hot Wheels ‘55 Chevy Bel Air Gasser Orange Heat Fleet Hw Workshop |
| 7 | `1973365536305026932` | $34.00 | 55 Chevy Bel Bel Air Hot Wheels Rlc 2018 HW Flames: '55 CHEVY BEL AIR GASSER – ORANGE TRACK DIECAST |
| 8 | `11415078336777034168` | $7.00 | Hot Wheels 207 Hw Workshop '55 Chevy Bel Air Gasser Orange W/5spoke |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 25
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 18.94% | 2012 HOT WHEELS ANGRY BIRDS MINION PIG, HW #35, 1ST RELEASE MODEL, NICE & VHTF |
| 2 | 13.37% | Hot Wheels Angry Birds Minion Hw Imagination 35/247 Año 2012 \| Mismo precio en cuotas |
| 3 | 17.81% | Hot Wheels Set of 2 Angry Birds Minion and Red Bird 2012 SHORT CARD VARIATION |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | 2012 HOT WHEELS ANGRY BIRDS MINION PIG, HW #35, 1ST RELEASE MODEL, NICE & VHTF | `2012 hot wheels angry birds minion pig hw 35 1st release model nice vhtf` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 859, "verify_evidence_relevance": 1}` |
| identity_ai | complete | 2012 HOT WHEELS ANGRY BIRDS MINION PIG, HW #35, 1ST RELEASE MODEL, NICE & VHTF | `2012 hot wheels angry birds minion pig hw #35 1st release` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 5}` |
| identity_conditional_evidence_ai | complete | 2012 HOT WHEELS ANGRY BIRDS MINION PIG, HW #35, 1ST RELEASE MODEL, NICE & VHTF | `2012 hot wheels angry birds minion pig hw #35 1st release` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | complete | 2012 HOT WHEELS ANGRY BIRDS MINION PIG, HW #35, 1ST RELEASE MODEL, NICE & VHTF | `2012 hot wheels angry birds minion pig hw #35 1st release` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 8022, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `11686950146053421537` | $6.00 | Hot Wheels 2012 Angry Birds Minion Pig Hw Imagination 35/247 |
| 2 | `6026237931677576806` | $10.00 | Hot Wheels Angry Birds Minion Pig 2012 |
| 3 | `8736840925864785332` | $6.25 | 2012 Hot Wheels 35 Models 35/50 Angry Birds Minion Pig Green W/chrome |
| 4 | `12470428389697689447` | $5.00 | Hot Wheels 2012 Models 35 Angry Birds Minion Pig |
| 5 | `11793646551554975592` | $2.99 | Angry Birds Minion Pig '14 Hot Wheels 81/250 Green Vehicle |
| 6 | `4530663568655454962` | $16.99 | Hot Wheels Angry Birds Minion Pig 35/247 - 2012 Mainline A |
| 7 | `12165189597077819328` | $8.00 | Hot Wheels 2012 Hw Imagination Angry Birds Minion Green Pig 35/247 Noc |
| 8 | `5517399077765219005` | $8.00 | Hot Wheels #35 HW Imagination ANGRY BIRDS MINION PIG Green w/Chrome 5 Sp |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-ecfcacca-7507-4700-828c-4177e41c3719

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-ecfcacca-7507-4700-828c-4177e41c3719-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 7
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 41.74% | 2026 Hot Wheels Silver Series Nissan Fairlady Z — Pantone 533 (1/6) |
| 2 | 17.25% | Hot Wheels Nissan Fairlady Z - Pantone - Etsy Ireland |
| 3 | 17.25% | Hot Wheels Nissan Fairlady Z 2026 Pantone JKY47-956A 1/64 |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | 2026 Hot Wheels Silver Series Nissan Fairlady Z — Pantone 533 (1/6) | `2026 hot wheels silver nissan fairlady z pantone 533` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1008, "verify_evidence_relevance": 0}` |
| identity_ai | complete | 2026 Hot Wheels Silver Series Nissan Fairlady Z — Pantone 533 (1/6) | `2026 hot wheels silver series nissan fairlady z pantone 533 1/6` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | 2026 Hot Wheels Silver Series Nissan Fairlady Z — Pantone 533 (1/6) | `2026 hot wheels silver series nissan fairlady z pantone 533 1/6` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | complete | 2026 Hot Wheels Silver Series Nissan Fairlady Z — Pantone 533 (1/6) | `2026 hot wheels silver series nissan fairlady z pantone 533 1/6` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 4349, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `11502519514562009428` | $4.99 | 2026 Hot Wheels Silver Series ~ Pantone 533 - Nissan Fairlady Z #1/6 |
| 2 | `4532580722779585380` | $13.99 | Hot Wheels Silver Series 2026 Pantone 533 Nissan Fairlady Z 1/6 |
| 3 | `4431786801974977429` | $5.99 | Hot Wheels Silver Series Nissan Fairlady Z 2026 Pantone 533 |
| 4 | `12674440591835163649` | $3.25 | 2026 Hot Wheels Silver Series Nissan FairlLady Z Blue Variant Pantone 533 |
| 5 | `12800961431907695280` | $3.49 | 2026 Hot Wheels Nissan Fairlady Z Pantone 533 Silver Series Blue 1/6 |
| 6 | `2734200327800437164` | $5.99 | Hot Wheels • Silver Series • Pantone • Nissan Fairlady Z • 2026 |
| 7 | `18387228277587816395` | $18.99 | 2026 Hot Wheels Silver Series PANTONE SERIES NISSAN FAIRLADY Z |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 26
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 28.74% | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC_02 EV \| Lot Of 2 - NEW |
| 2 | 11.87% | 1099/- \|\| NISSAN LEAF NISMO RC_02 TREASURE HUNT [TH] - HOT WHEELS – RIOWHEELS |
| 3 | 11.87% | Hot Wheels NISSAN LEAF NISMO RC_02 Custom Color Variations |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC_02 EV \| Lot Of 2 - NEW | `2025 hot wheels treasure hunt nissan leaf nismo rc 02 ev` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1017, "verify_evidence_relevance": 1}` |
| identity_ai | complete | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC_02 EV \| Lot Of 2 - NEW | `2025 hot wheels treasure hunt nissan leaf nismo rc_02 ev` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC_02 EV \| Lot Of 2 - NEW | `2025 hot wheels treasure hunt nissan leaf nismo rc_02 ev` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | complete | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC_02 EV \| Lot Of 2 - NEW | `2025 hot wheels treasure hunt nissan leaf nismo rc_02 ev` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 8019, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `16396915197879623935` | $1.99 | Hot Wheels Nissan Leaf Nismo RC_02 |
| 2 | `7564711486322398338` | $11.99 | Hot Wheels Nissan Leaf Nismo Rc_02 Lime Green 168 - 2025 Hw Ev - |
| 3 | `1177512145373845691` | $11.90 | Hot Wheels HW Modified Nissan Leaf Nismo Rc_02 Vehicle |
| 4 | `13296911646760508652` | $5.99 | Hot Wheels Nissan Leaf NISMO RC_02 (Treasure Hunt) 2025 - 168/250 |
| 5 | `17893423200498861708` | $10.99 | Hot Wheels HW Green Speed Nissan Leaf Nismo RC_02 Diecast Car |
| 6 | `6951526601664531375` | $12.99 | Hot Wheels Nissan Leaf NISMO RC_02 - 2025 HW EV - Treasure Hunt |
| 7 | `968514788641163499` | $8.99 | Nissan Leaf Nismo RC_02 HW Green Speed Hot Wheels *Buy 4, get * |
| 8 | `541128637836045087` | $9.99 | 2025 Hot Wheels Nissan Leaf Nismo Rc_02 Lime Green Hw Ev - Treasure |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 26
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 69.21% | Hot Wheels HTD08 2024 Factory Fresh 4/10 Porsche 911 Carrera RS 2.7 46/250 Red |
| 2 | 16.71% | Collectors Club - Hot Wheels Porsche 911 Carrera T |
| 3 | 11.71% | Hot Wheels Porsche 75 Years Car Lot of 3 \| Mercari |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | Hot Wheels HTD08 2024 Factory Fresh 4/10 Porsche 911 Carrera RS 2.7 46/250 Red | `hot wheels htd08 2024 factory fresh porsche 911 carrera rs red` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 863, "verify_evidence_relevance": 1}` |
| identity_ai | complete | Hot Wheels HTD08 2024 Factory Fresh 4/10 Porsche 911 Carrera RS 2.7 46/250 Red | `hot wheels htd08 2024 factory fresh 4/10 porsche 911 carrera rs 2.7 46/250 red` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | Hot Wheels HTD08 2024 Factory Fresh 4/10 Porsche 911 Carrera RS 2.7 46/250 Red | `hot wheels htd08 2024 factory fresh 4/10 porsche 911 carrera rs 2.7 46/250 red` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| full_multimodal_verifier | complete | Hot Wheels HTD08 2024 Factory Fresh 4/10 Porsche 911 Carrera RS 2.7 46/250 Red | `hot wheels htd08 2024 factory fresh 4/10 porsche 911 carrera rs 2.7 46/250 red` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 8019, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `18384764381604453200` | $5.99 | Hot Wheels Porsche 911 Carrera Rs 2.7 46/250 - Red - 2024 Mainline A |
| 2 | `963829962950583575` | $3.50 | Hot Wheels 2024 Factory Fresh Series Porsche 911 Carrera RS 2.7 |
| 3 | `3204217080475664840` | $5.00 | Hot Wheels 2024 Porsche 911 Carrera Rs 2.7 Red 46/250 Htd08 F. |
| 4 | `15933536810214827640` | $3.75 | 2024 Hot Wheels Red Porsche 911 Carrera Rs 2.7 4/10 Factory Fresh |
| 5 | `3326206570387692778` | $11.99 | 2024 Hot Wheels Factory Fresh Porsche 911 Carrera Rs 2.7 Red Diecast 2 |
| 6 | `11977519303556302068` | $10.00 | Hot Wheels Toys \| 2024 Hot Wheels Porsche 911 Carrera Rs 2.7 Red Sports 46/250 Factory Fresh 4/10 \| Color: Red \| Size: Osg \| Lynn_Threatt's Closet |
| 7 | `3156864541816395497` | $8.08 | Hot Wheels Porsche 911 Carrera Rs 2.7 Htd08 Factory Fresh Red |
| 8 | `8688098836818734767` | $7.70 | Porsche 911 Carrera RS 2.7 Red #46 BMW 507 #120 Lucid Air #97 Alfa Romeo GTV6 3.0 #98 Hot Wheels Factory FRESH New Sealed |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-82b18902-b4d1-43da-8e78-74c928038c8c

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-82b18902-b4d1-43da-8e78-74c928038c8c-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 0
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
|  |  | No candidate |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | degraded |  | `` | `{"recognize_item": 0}` |
| identity_ai | degraded |  | `` | `{"recognize_item": 0}` |
| identity_conditional_evidence_ai | degraded |  | `` | `{"recognize_item": 0}` |
| full_multimodal_verifier | degraded |  | `` | `{"recognize_item": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
|  |  |  | No active evidence |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 26
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 29.61% | Hot Wheels, 2015 HW Workshop, '67 Chevy C10 [Green] Exclusive #208/250 |
| 2 | 17.31% | Hot Wheels '67 Chevy C10, HW Workshop 208/250 [yellow] : Arts, Crafts & Sewing |
| 3 | 17.31% | Hot Wheels '67 Chevy C10,HW Workshop 208/250 [黃色] : 藝術、手工藝與縫紉 |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | Hot Wheels, 2015 HW Workshop, '67 Chevy C10 [Green] Exclusive #208/250 | `hot wheels 2015 hw workshop 67 chevy c10 exclusive` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1110, "verify_evidence_relevance": 1}` |
| identity_ai | complete | Hot Wheels, 2015 HW Workshop, '67 Chevy C10 [Green] Exclusive #208/250 | `hot wheels 2015 hw workshop '67 chevy c10 green exclusive #208/250` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | Hot Wheels, 2015 HW Workshop, '67 Chevy C10 [Green] Exclusive #208/250 | `hot wheels 2015 hw workshop '67 chevy c10 green exclusive #208/250` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | complete | Hot Wheels, 2015 HW Workshop, '67 Chevy C10 [Green] Exclusive #208/250 | `hot wheels 2015 hw workshop '67 chevy c10 green exclusive #208/250` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 7689, "verify_evidence_relevance": 1}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `15589518113481964855` | $9.69 | Hot Wheels '67 Chevy C10 Die-Cast Vehicle |
| 2 | `15548925204119945773` | $50.00 | 2015 Factory Sealed Hot Wheels Workshop Heat Fleet 208/250 '67 Chevy C10 Green Kmart Exclusive1 |
| 3 | `9599532233541499970` | $4.99 | Hot Wheels 67 Chevy C10 Pickup Truck Hw Workshop 2015 Flames |
| 4 | `11110438770195324410` | $19.99 | Hot Wheels Hw Workshop '67 Chevy C10 |
| 5 | `4818685044478297806` | $14.38 | Hot Wheels '67 Chevy C10 Exclusive |
| 6 | `8045430466845844233` | $10.00 | Hot Wheels HW Hot Trucks '67 Chevy C10 Diecast Car |
| 7 | `9799271190458923723` | $13.96 | Hot Wheels HW Art Cars '67 Chevy C10 Diecast Car |
| 8 | `16923624628692270796` | $1.99 | Hot Wheels 2016 HW Hot Trucks '67 Chevy C10 Die-Cast Vehicle |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-b2eb568c-75f1-4043-a381-47ff3becd275

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-b2eb568c-75f1-4043-a381-47ff3becd275-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 3
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 32.28% | 2024 Hot Wheels -83 Chevy Silverado- Then and Now 9/10 #249 (HTC73) – Extreme Hobbies |
| 2 | 18.64% | Hot Wheels '83 Chevy Silverado (Blue) Short Card (Damaged) Then And No – Hobby Cars |
| 3 | 13.64% | Hot Wheels '83 CHEVY SILVERADO HTC73 Treasure Hunt 2024 Collectible Rare Perfect Condition Model - Etsy Canada |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | 2024 Hot Wheels -83 Chevy Silverado- Then and Now 9/10 #249 (HTC73) – Extreme Hobbies | `2024 hot wheels 83 chevy silverado then and now 249 extreme` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1452, "verify_evidence_relevance": 2}` |
| identity_ai | complete | 2024 Hot Wheels -83 Chevy Silverado- Then and Now 9/10 #249 (HTC73) – Extreme Hobbies | `2024 hot wheels '83 chevy silverado then and now 9/10 #249 htc73` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | 2024 Hot Wheels -83 Chevy Silverado- Then and Now 9/10 #249 (HTC73) – Extreme Hobbies | `2024 hot wheels '83 chevy silverado then and now 9/10 #249 htc73` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | complete | 2024 Hot Wheels -83 Chevy Silverado- Then and Now 9/10 #249 (HTC73) – Extreme Hobbies | `2024 hot wheels '83 chevy silverado then and now 9/10 #249 htc73` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 8025, "verify_evidence_relevance": 28}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `17442331467528155448` | $23.93 | 2024 Hot Wheels Then And Now ‘83 Chevy Silverado Square Body Blue 9/10 |
| 2 | `2393181669436968690` | $40.99 | Hot Wheels 2024 '83 Chevy Silverado Purple HW Then And Now #9/10 |
| 3 | `9334331363078511148` | $30.99 | Hot Wheels 2024 '83 Chevy Silverado Blue HW Then And Now #9/10 |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 38
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 27.79% | Hot Wheels, 2015 HW Off-Road, Subaru Brat [Tan] Die-Cast Vehicle #123/250 |
| 2 | 22.79% | Las mejores ofertas en Fabricación de contemporáneo Hot Wheels Subaru camiones diecast |
| 3 | 16.39% | Hot Wheels 2015 Hw Offroad Subaru Brat Tan Diecast Vehicle \| Desertcart Botswana |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | Hot Wheels, 2015 HW Off-Road, Subaru Brat [Tan] Die-Cast Vehicle #123/250 | `hot wheels 2015 hw off road subaru brat die cast` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 695, "verify_evidence_relevance": 1}` |
| identity_ai | complete | Hot Wheels, 2015 HW Off-Road, Subaru Brat [Tan] Die-Cast Vehicle #123/250 | `hot wheels 2015 hw off-road subaru brat tan #123/250` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 1, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | Hot Wheels, 2015 HW Off-Road, Subaru Brat [Tan] Die-Cast Vehicle #123/250 | `hot wheels 2015 hw off-road subaru brat tan #123/250` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | complete | Hot Wheels, 2015 HW Off-Road, Subaru Brat [Tan] Die-Cast Vehicle #123/250 | `hot wheels 2015 hw off-road subaru brat tan #123/250` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 8035, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `8211560662908441001` | $11.65 | 2015 Hot Wheels Kmart 123 Hw Off-road/hw Hot Trucks Subaru Brat Tan |
| 2 | `13995542109278085784` | $3.99 | 2015 Hot Wheels HW Off-Road Subaru Brat Metallic Blue Diecast Car 123/250 |
| 3 | `10953463347284259837` | $14.99 | Hot Wheels Subaru BRAT Utility Truck Diecast Model Car |
| 4 | `16577082057552962439` | $15.99 | Hot Wheels Premium Car Culture HW Off Road Series Subaru Brat Real Riders, Green |
| 5 | `342078908654529550` | $3.82 | Hot Wheels Premium Car Culture Subaru Brat |
| 6 | `15736415972251479815` | $11.99 | Hot Wheels Subaru Brat 123/250 - Blue - 2015 Mainline A |
| 7 | `14556073533836720005` | $5.00 | Hot Wheels Subaru Brat Collector Vehicle |
| 8 | `11633936937422575779` | $15.37 | Hot Wheels 2015 Hw Hot Trucks Series 123 Subaru Brat Kmart Sandy Brown |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-65ac2a0e-76fd-4f0d-8812-5c31d8891186

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-65ac2a0e-76fd-4f0d-8812-5c31d8891186-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 11
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 58.65% | Hot Wheels 2023 Target Red Edition Ford Escort RS2000 *read* |
| 2 | 15.73% | Hot Wheels FORD ESCORT RS2000 RED Retro Racers |
| 3 | 10.73% | Hot Wheels New Models Ford |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | degraded | Hot Wheels 2023 Target Red Edition Ford Escort RS2000 *read* | `hot wheels 2023 target red edition ford escort rs2000 read` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1680, "verify_evidence_relevance": 1}` |
| identity_ai | degraded | Hot Wheels 2023 Target Red Edition Ford Escort RS2000 *read* | `hot wheels 2023 target red edition ford escort rs2000` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | degraded | Hot Wheels 2023 Target Red Edition Ford Escort RS2000 *read* | `hot wheels 2023 target red edition ford escort rs2000` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | degraded | Hot Wheels 2023 Target Red Edition Ford Escort RS2000 *read* | `hot wheels 2023 target red edition ford escort rs2000` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `1599754227163693993` | $4.99 | 2023 Hot Wheels Target Exclusive Red Edition #4 Ford Escort RS2000 Black 145B |
| 2 | `2074012708922190085` | $5.99 | 2023 Hot Wheels Red Edition 1/12 Ford Escort Rs2000 Target Exclusive |
| 3 | `13195299406990878336` | $10.95 | 2023 Hot Wheels 4/250 "ford Escort Rs2000" 1/12 Red Edition, Target |
| 4 | `16392519187158825097` | $22.00 | Hot Wheels Ford Escort RS2000 Red Edition Target Exclusive - New Toys & Collectibles \| Color: Gold |
| 5 | `14616569995212916938` | $6.99 | Hot Wheels 2023 Target Red Edition Ford Escort Rs2000 Read |
| 6 | `1643553470086537180` | $9.99 | Hot Wheels Ford Escort RS2000 4/250 Red Edition 2023 Mainline A |
| 7 | `11745340507451202074` | $6.99 | Hot Wheels 2023 Target Red Edition Exclusive Ford Escort Rs2000 |
| 8 | `13530196593028513821` | $12.49 | 2023 Hot Wheels Ford Escort Rs2000 Red Edition 1/12 4/250 Target |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 27
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 16.95% | Hot Wheels '19 Chevy Silverado Trail Boss LT, [red] Hot Trucks 299/365 |
| 2 | 16.95% | 70 Dodge Power Wagon (2021) - Mainline \| Specs, Colors & Value \| All Hot Wheels |
| 3 | 16.95% | HOT WHEELS 2019 CHEVY SILVERADO TRAIL BOSS LT (BRAND NEW ) #2 |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | Hot Wheels '19 Chevy Silverado Trail Boss LT, [red] Hot Trucks 299/365 | `hot wheels 19 chevy silverado trail boss lt hot` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1048, "verify_evidence_relevance": 1}` |
| identity_ai | complete | Hot Wheels '19 Chevy Silverado Trail Boss LT, [red] Hot Trucks 299/365 | `hot wheels '19 chevy silverado trail boss lt red hot trucks 299/365` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | Hot Wheels '19 Chevy Silverado Trail Boss LT, [red] Hot Trucks 299/365 | `hot wheels '19 chevy silverado trail boss lt red hot trucks 299/365` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | complete | Hot Wheels '19 Chevy Silverado Trail Boss LT, [red] Hot Trucks 299/365 | `hot wheels '19 chevy silverado trail boss lt red hot trucks 299/365` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 8034, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `13948463119199982321` | $14.00 | Hot Wheels Mattel 2018 Hw Hot Truck '19 Chevy Silverado Trail Boss LT |
| 2 | `15077288003649441420` | $12.00 | Hot Wheels 19 Chevy Silverado Trail Boss Lt |
| 3 | `1253263454883639184` | $9.99 | '19 Chevy Silverado Trail Boss LT #83 * Kmart Only GREY * 2019 Hot Wheels |
| 4 | `10260673396514758281` | $3.15 | 19 Chevy Silverado Trail Boss LT American Mainline Hot Wheels 19 Chevy Silverado Trail Boss LT Blue #152 2025 |
| 5 | `7773440917128212139` | $9.99 | Hot Wheels 19 CHEVY SILVERADO TRAIL BOSS LT - White # 53 |
| 6 | `15633990620242609411` | $8.79 | Hot Wheels Baja Blazers '19 Chevy Silverado Trail Boss LT Diecast Car |
| 7 | `10515888730276175924` | $16.99 | Hot Wheels '19 Chevy Silverado Trail Boss LT - Mainline (2020) 151/250 |
| 8 | `1796933390794418755` | $7.95 | HOT WHEELS '19 Chevy Silverado Trail Boss LT HW Pickup Truck |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-ddf97277-6bd6-4855-b415-3ee0dca21712

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-ddf97277-6bd6-4855-b415-3ee0dca21712-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 6
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 37.85% | Honda Civic EG W PROTECTOR CASE Fast & Furious Hot Wheels Rare Car 4/5 Toy Gift |
| 2 | 19.72% | Hot Wheels Fast & Furious Fast Tuners Honda Civic EG6 Premium Car Culture |
| 3 | 13.96% | Signed * Hot Wheels Premium Fast & Furious Fast Tuners Civic Signed by Hector |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | degraded | Honda Civic EG W PROTECTOR CASE Fast & Furious Hot Wheels Rare Car 4/5 Toy Gift | `hot wheels rare car gift` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1846, "verify_evidence_relevance": 1}` |
| identity_ai | degraded | Honda Civic EG W PROTECTOR CASE Fast & Furious Hot Wheels Rare Car 4/5 Toy Gift | `hot wheels honda civic eg fast & furious 4/5` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | degraded | Honda Civic EG W PROTECTOR CASE Fast & Furious Hot Wheels Rare Car 4/5 Toy Gift | `hot wheels honda civic eg fast & furious 4/5` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | degraded | Honda Civic EG W PROTECTOR CASE Fast & Furious Hot Wheels Rare Car 4/5 Toy Gift | `hot wheels honda civic eg fast & furious 4/5` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `18254553285516974000` | $25.00 | Hot Wheels 1992 Honda '92 Civic Eg Blue Diecast Car 1:64 W/case |
| 2 | `16180238141810544063` | $15.99 | Hot Wheels 2026 Case F Honda Civic Custom Eg Mainline Carded |
| 3 | `15460890253053399375` | $18.99 | Hot Wheels 2026 Case F Honda Civic Custom Eg Mainline X2 |
| 4 | `11334398551863278195` | $2.11 | ‘92 Honda Civic Eg 95 Red 2024 Hot Wheels Case D |
| 5 | `16479230818689238747` | $24.99 | Hot Wheels 2024 Mainline H Case Zamac Hw J-imports '92 Honda Civic Eg |
| 6 | `4512059034172030956` | $18.07 | Hot Wheels 1:64 Honda Civic EG - Fast & Furious Silver Series Racing Course 1/5 JBY39 HNR88 |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-1e00982c-797d-4c03-9150-84699497048f

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-1e00982c-797d-4c03-9150-84699497048f-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 12
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 48.01% | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 |
| 2 | 20.68% | 🔥 Hot Wheels Toyota Trucks – Silver Series (Set of 5) 🔥 [Limited Edition] \| [Premium Diecast] \| [Must-Have for Collectors] 🚘 Set Includes: 1️⃣ '10 [Toyota Tundr |
| 3 | 12.19% | Hot wheels pickup 🛻 truck set (selling as set ), Toys & Collectibles, Figurines & Models, Vehicle & Diecast Models on Carousell |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | `2025 hot wheels silver toyota off road truck toyota jcb75` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1240, "verify_evidence_relevance": 1}` |
| identity_ai | complete | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | `2025 hot wheels silver series toyota off-road truck toyota series 5/5 jcb75` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | `2025 hot wheels silver series toyota off-road truck toyota series 5/5 jcb75` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | complete | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | `2025 hot wheels silver series toyota off-road truck toyota series 5/5 jcb75` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 6699, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `13234140788085721296` | $9.99 | Hot Wheels Silver Series Hw 2025 Toyota Series Toyota Off-road Truck |
| 2 | `10911511824370075392` | $4.65 | 2025 Hot Wheels Silver Series Toyota Trucks Toyota Off-road Truck 5/5 |
| 3 | `9213887711532858915` | $8.00 | Hot Wheels Silver Series Toyota Off-road Truck 2025 5/5 |
| 4 | `9032624212327218703` | $12.75 | 2025 Hot Wheels Silver Series Toyota Off- Road Truck 5/5 |
| 5 | `8776730643942129459` | $11.50 | 2025 Hotwheels Toyota Off-road Truck Exclusive Silver Series Toyota |
| 6 | `14018695279157893688` | $5.99 | 2025 Hot Wheels Silver Series Toyota Off-road Truck 5/5 (m) |
| 7 | `10565439480277150874` | $9.99 | 2025 - Hot Wheels Silver Series: Toyota Off Road Truck |
| 8 | `5060759474594868589` | $5.99 | 2025 Hot Wheels Silver Series Toyota Trucks 5/5 Toyota Off- Road Truck |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-d9b54952-3f3a-42c9-bb34-23169d09b333

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-d9b54952-3f3a-42c9-bb34-23169d09b333-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 10
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 37.62% | 2017 Hot Wheels HW Race Team '96 Nissan 180SX \| Mercari |
| 2 | 12.04% | 2017 hot wheels #225 96 Nissan 180SX Type X PP5 – carolinasdiecast |
| 3 | 17.04% | Hot Wheels '96 Nissan 180SX Type X, [Black] Speed Graphics 1/10 |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | 2017 Hot Wheels HW Race Team '96 Nissan 180SX \| Mercari | `2017 hot wheels hw race team 96 nissan 180sx` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 2050, "verify_evidence_relevance": 1}` |
| identity_ai | complete | 2017 Hot Wheels HW Race Team '96 Nissan 180SX \| Mercari | `2017 hot wheels hw race team 96 nissan 180sx` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | 2017 Hot Wheels HW Race Team '96 Nissan 180SX \| Mercari | `2017 hot wheels hw race team 96 nissan 180sx` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | complete | 2017 Hot Wheels HW Race Team '96 Nissan 180SX \| Mercari | `2017 hot wheels hw race team 96 nissan 180sx` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 8028, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `1447619366815995414` | $14.99 | 2017 Hot Wheels 225 Hw Race Team 5/5 '96 Nissan 180sx Type X Blue |
| 2 | `16575303168880521085` | $19.86 | Hot Wheels - 2017 - HW Race Team - '96 Nissan 180SX Type X - 225/365 - Blue |
| 3 | `12824311872482737029` | $5.00 | Hot Wheels Hw Race Team 96 Nissan 180sx Type X |
| 4 | `18148869170572612482` | $3.74 | Hot Wheels Race Team ‘96 Nissan 180sx Type X 5/5 Blue 225/365 Diecast |
| 5 | `11582563550561109838` | $5.00 | Hot Wheels ‘96 Nissan 180sx Type X 225/365 Hw Race Team 5/5 Blue Nip |
| 6 | `9666155612019278511` | $9.99 | 2015 Hot Wheels '96 Nissan 180sx Type X Hw Race Team 1:64 Diecast Car |
| 7 | `16276644334218585220` | $2.99 | Hot Wheels '96 Nissan 180sx Type X 225/365 Hw Race Team 5/5 Blue |
| 8 | `17786046271134639268` | $5.99 | Hot Wheels Greddy '96 Nissan 180SX Type X HW Race Team 1:64 Diecast Car |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-b74f75ef-7a03-4e03-ac75-9d0d74c8b919

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-b74f75ef-7a03-4e03-ac75-9d0d74c8b919-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 1
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 62.00% | Hot Wheels 2000 Chevy Nomad Orange #196 NIB |
| 2 | 11.40% | Hot Wheels 1969 Chevy Nomad Dark Red Malaysia MATTEL INC. Vintage Remake |
| 3 | 14.25% | 2000 Hot Wheels Com 5-Pack \|Collectible Hot Wheels Store |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | degraded | Hot Wheels 2000 Chevy Nomad Orange #196 NIB | `hot wheels 2000 chevy nomad orange 196 nib` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 851, "verify_evidence_relevance": 1}` |
| identity_ai | degraded | Hot Wheels 2000 Chevy Nomad Orange #196 NIB | `hot wheels 2000 chevy nomad orange 196` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | degraded | Hot Wheels 2000 Chevy Nomad Orange #196 NIB | `hot wheels 2000 chevy nomad orange 196` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | degraded | Hot Wheels 2000 Chevy Nomad Orange #196 NIB | `hot wheels 2000 chevy nomad orange 196` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `17973874166263638033` | $25.00 | Hot Wheels 1957 Chevy Nomad - New Toys & Collectibles \| Size: l |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 27
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 78.58% | Hot Wheels 1997 Toyota Supra Hot Tunerz |
| 2 | 12.40% | Hot Wheels Toyota Purple Diecast & Toy Vehicles |
| 3 | 7.01% | Red Toyota |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | Hot Wheels 1997 Toyota Supra Hot Tunerz | `hot wheels 1997 toyota supra hot tunerz` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1074, "verify_evidence_relevance": 0}` |
| identity_ai | complete | Hot Wheels 1997 Toyota Supra Hot Tunerz | `hot wheels 1997 toyota supra hot tunerz` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | Hot Wheels 1997 Toyota Supra Hot Tunerz | `hot wheels 1997 toyota supra hot tunerz` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 4103}` |
| full_multimodal_verifier | complete | Hot Wheels 1997 Toyota Supra Hot Tunerz | `hot wheels 1997 toyota supra hot tunerz` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 6890, "verify_evidence_relevance": 4024}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `2899106284505672867` | $42.00 | Hot Wheels 1997 Toyota Supra |
| 2 | `17920369582485620256` | $68.00 | Hot Wheels Toys \| Hotwheels Hot Tunerz Fast & Furious 1997 Toyota Supra Mini Car \| Color: Orange \| Size: Osbb \| Thewaitingone89's Closet |
| 3 | `13481087514021045335` | $45.00 | Hot Wheels RLC 1997 Toyota Supra Die-Cast Metal Car |
| 4 | `12774823593161983921` | $22.00 | Hot Wheels 1997 Toyota Supra - Hot Tunerz |
| 5 | `1869418321421954849` | $45.99 | Hot Wheels RLC Exclusive 1997 Toyota Supra |
| 6 | `13196766713491745847` | $43.99 | 2002 Mattel Hot Wheels Car Tunerz Yokohama 1997 Toyota Supra |
| 7 | `9253132510387618171` | $102.49 | Hot wheels 2024 RLC - 1997 Toyota Supra purple HWF07 |
| 8 | `11931485164741292770` | $13.00 | 2002 Hot Wheels Car Tunerz 1997 Toyota Supra Toyota 57512 Sealed |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-286fe179-42b8-4120-806d-3b691ef63bab

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-286fe179-42b8-4120-806d-3b691ef63bab-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 2
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 12.40% | Hot Wheels SHORT CARD 2000 HW SWITCHBACK ORANGE NO 5/42 |
| 2 | 11.89% | VINTAGE 2002 MATTEL HOT WHEELS 1ST EDITIONS SWITCHBACK (ORANGE) \| Decades of Cool Toys |
| 3 | 16.39% | 2003 Hot Wheels #017 Switchback First Edition 5/42 Orange 56357 new on card!!!! |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | degraded | Hot Wheels SHORT CARD 2000 HW SWITCHBACK ORANGE NO 5/42 | `hot wheels short 2000 hw switchback orange no` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1161, "verify_evidence_relevance": 1}` |
| identity_ai | degraded | Hot Wheels SHORT CARD 2000 HW SWITCHBACK ORANGE NO 5/42 | `hot wheels short card 2000 hw switchback orange 5/42` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | degraded | Hot Wheels SHORT CARD 2000 HW SWITCHBACK ORANGE NO 5/42 | `hot wheels short card 2000 hw switchback orange 5/42` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | degraded | Hot Wheels SHORT CARD 2000 HW SWITCHBACK ORANGE NO 5/42 | `hot wheels short card 2000 hw switchback orange 5/42` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `14371666627040714297` | $12.99 | Hot Wheels Short Card 2000 Hw Switchback Orange No 5/42 |
| 2 | `16209797821249043958` | $19.49 | Hot Wheels Short Card 2000 Hw Super Smooth Blue No 11/42 |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-224c0224-cd7a-4314-ad17-91187de0dbb7

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-224c0224-cd7a-4314-ad17-91187de0dbb7-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 7
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 51.47% | 2005 Hot Wheels Classics Series 2 1967 Pontiac GTO Lot of 5 green red purple +++ 798627054673 |
| 2 | 17.84% | Hot Wheels - 1967 Pontiac GTO Convertible 1/64 #13 of 15 Series 4 - A & D Products NY Corp. Cool Toy Den |
| 3 | 16.75% | Hot Wheels 69 Pontiac GTO Chrome Silver \| Mercari |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | 2005 Hot Wheels Classics Series 2 1967 Pontiac GTO Lot of 5 green red purple +++ 798627054673 | `2005 hot wheels classics 1967 pontiac gto of green red purple` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1226, "verify_evidence_relevance": 1}` |
| identity_ai | complete | 2005 Hot Wheels Classics Series 2 1967 Pontiac GTO Lot of 5 green red purple +++ 798627054673 | `2005 hot wheels classics series 2 1967 pontiac gto green red purple` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 1, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | 2005 Hot Wheels Classics Series 2 1967 Pontiac GTO Lot of 5 green red purple +++ 798627054673 | `2005 hot wheels classics series 2 1967 pontiac gto green red purple` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | complete | Hot Wheels 69 Pontiac GTO Chrome Silver \| Mercari | `hot wheels 69 pontiac gto chrome silver` | `{"build_pricing_query_plan": 0, "calculate_repriced_valuation": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "retrieve_repriced_comps": 829, "verify_candidate": 10170, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `16933241559916259692` | $22.00 | Hot Wheels '67 Pontiac GTO - Real Riders (2005) |
| 2 | `6835264074800438285` | $10.99 | 2005 Hot Wheels Classics Series 2 67' Pontiac Gto - 14/30 Green |
| 3 | `10836976294676836128` | $29.00 | Hot Wheels Need For Speed '67 Pontiac GTO Die-Cast Retro Entertainment Series |
| 4 | `11822644728492205819` | $5.59 | Pontiac GTO Diecast Hot Wheels 67 Model Tiger Design Orange White Car |
| 5 | `16300173425158170267` | $15.00 | Hot Wheels Classics Series 4 '67 Pontiac Gto Convertible |
| 6 | `6344168206993784129` | $5.00 | Hot Wheels Toys \| Hot Wheels '67 Pontiac Gto Toy Car - White And Orange \| Color: Orange \| Size: Osbb \| Carrieannroyce's Closet |
| 7 | `16909480601759687806` | $30.00 | Hot Wheels Rlc Neo-classics Series '67 Pontiac Gto |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 25
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 83.58% | Hot Wheels Knight Rider K.I.T.T. Super Pursuit Mode |
| 2 | 19.82% | Hot Wheels 2007 First Editions Nissan 350Z Black #019/223 \| hobbyDB |
| 3 | 6.18% | Porsche Hot Wheels Blue Card Diecast Cars, Trucks & Vans |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | Hot Wheels Knight Rider K.I.T.T. Super Pursuit Mode | `hot wheels knight rider k i t super pursuit mode` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1765, "verify_evidence_relevance": 1}` |
| identity_ai | complete | Hot Wheels Knight Rider K.I.T.T. Super Pursuit Mode | `hot wheels knight rider k.i.t.t. super pursuit mode` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | Hot Wheels Knight Rider K.I.T.T. Super Pursuit Mode | `hot wheels knight rider k.i.t.t. super pursuit mode` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| full_multimodal_verifier | complete | Hot Wheels Knight Rider K.I.T.T. Super Pursuit Mode | `hot wheels knight rider k.i.t.t. super pursuit mode` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 5781, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `5245273132565760478` | $6.88 | Hot Wheels Knight Rider K.I.T.T. Super Pursuit Mode Diecast Model Car |
| 2 | `15392484954720153566` | $20.00 | Knight Rider Hot Wheels Retro K.I.T.T. Diecast Vehicle |
| 3 | `5872833558359832148` | $31.58 | Hot Wheels Knight Rider K.i.t.t. Super Pursuit Mode |
| 4 | `4423375862227307439` | $29.99 | Hot Wheels Knight Rider K.I.T.T. Diecast Car |
| 5 | `7003265282128144369` | $14.89 | Hot Wheels K.i.t.t. Super Pursuit Mode, Knight Rider |
| 6 | `9081850919688127782` | $25.00 | Hot Wheels Toys \| Hot Wheels Knight Rider K.I.T.T. Super Pursuit Mode Retro Mattel Bdt94 New \| Color: Black \| Size: Osb \| Pm-48567602's Closet |
| 7 | `9828773074014072089` | $4.97 | Hot Wheels K.i.t.t. Super Pursuit Mode |
| 8 | `17900834067940848132` | $15.00 | Knight Rider K.I.T.T Super Pursuit Mode Hot Wheels 1:64 scale |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-5b5d7152-42ea-42cf-bbaf-360395bc8da2

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-5b5d7152-42ea-42cf-bbaf-360395bc8da2-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 0
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 23.92% | Hot Wheels 1:8 BMW Diecast Cars, Trucks & Vans |
| 2 | 16.82% | Hot Wheels BMW Series 2016 |
| 3 | 11.82% | Hot Wheels Bmw X5 |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | degraded | Hot Wheels 1:8 BMW Diecast Cars, Trucks & Vans | `hot wheels bmw` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1754, "verify_evidence_relevance": 1}` |
| identity_ai | degraded | Hot Wheels 1:8 BMW Diecast Cars, Trucks & Vans | `hot wheels bmw` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| identity_conditional_evidence_ai | degraded | Hot Wheels 1:8 BMW Diecast Cars, Trucks & Vans | `hot wheels bmw` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | degraded | Hot Wheels 1:8 BMW Diecast Cars, Trucks & Vans | `hot wheels bmw` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
|  |  |  | No active evidence |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 8
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 11.85% | SET OF 6 NEW 2023 M2 MACHINES 1:64 DIE-CAST GROUND POUNDERS WITH STORAGE SLEEVE |
| 2 | 11.85% | Funline Muscle Cars 1:64 scale '56 Ford Pickup in factory sealed blister 2000 |
| 3 | 11.30% | Muscle Machines Funline '56 Ford Pickup 1:64 \| Mercari |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | degraded | SET OF 6 NEW 2023 M2 MACHINES 1:64 DIE-CAST GROUND POUNDERS WITH STORAGE SLEEVE | `set of 2023 m2 machines 64 die cast` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 833, "verify_evidence_relevance": 1}` |
| identity_ai | degraded | SET OF 6 NEW 2023 M2 MACHINES 1:64 DIE-CAST GROUND POUNDERS WITH STORAGE SLEEVE | `2023 m2 machines ground pounders 1:64 set of 6 storage sleeve` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | degraded | SET OF 6 NEW 2023 M2 MACHINES 1:64 DIE-CAST GROUND POUNDERS WITH STORAGE SLEEVE | `2023 m2 machines ground pounders 1:64 set of 6 storage sleeve` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | degraded | SET OF 6 NEW 2023 M2 MACHINES 1:64 DIE-CAST GROUND POUNDERS WITH STORAGE SLEEVE | `2023 m2 machines ground pounders 1:64 set of 6 storage sleeve` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `9945509128327725008` | $64.99 | M2 Machines Auto-Thentics6 Piece Set 1/64 Diecast Model Cars |
| 2 | `2282652910572068789` | $49.99 | M2 Machines 1:64 Auto-Thentics Series 107(6pc Set) |
| 3 | `11389413272884642156` | $98.99 | M2 MACHINES SWEETHEARTS 2023 COMPLETE SET OF 6 WITH SLEEVE |
| 4 | `7704850020818706932` | $75.89 | "Auto News" Release 20 Set of 4 Cars Limited Edition to 4500 pieces Worldwide 1/64 Diecast Model Cars by M2 Machines |
| 5 | `18137473680959995094` | $46.99 | M2 Machines Sodas Set of 3 pieces Release 64 Limited Edition Diecast Model Cars |
| 6 | `3637273040842484650` | $56.18 | Model Kit 3 piece Car Set Release 84 Limited Edition to 6000 pieces Worldwide 1/64 Diecast Model Cars by M2 Machines |
| 7 | `11858462425235877002` | $51.99 | Model Kit 4 piece Car Set Release 24 1/64 Diecast Model Cars by M2 Machines |
| 8 | `9268801384356603174` | $51.99 | M2 Machines 3 Piece Car Set 1/64 Diecast Models |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 22
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 19.55% | Hot wheels 82 Toyota Supra premium World Tour \| Mercari |
| 2 | 19.55% | Hot Wheels Mattel Fast & Furious 7 White '94 Toyota Supra 7/8 |
| 3 | 19.55% | Hot Wheels TOYOTA SUPRA 24TH Nationals #411 \| Mercari |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | Hot wheels 82 Toyota Supra premium World Tour \| Mercari | `hot wheels 82 toyota supra premium world tour` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1311, "verify_evidence_relevance": 1}` |
| identity_ai | complete | Hot wheels 82 Toyota Supra premium World Tour \| Mercari | `hot wheels 82 toyota supra premium world tour` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 3}` |
| identity_conditional_evidence_ai | complete | Hot wheels 82 Toyota Supra premium World Tour \| Mercari | `hot wheels 82 toyota supra premium world tour` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |
| full_multimodal_verifier | complete | Hot wheels 82 Toyota Supra premium World Tour \| Mercari | `hot wheels 82 toyota supra premium world tour` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 8028, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `1160547444334491425` | $6.00 | Hot Wheels Car Culture World Tour '82 Toyota Supra |
| 2 | `12290533114549363106` | $39.99 | Hot Wheels 82 Toyota Supra World Tour FPY86-961 A 1/64 |
| 3 | `2416259217900074722` | $17.99 | Hot Wheels Car Culture "World Tour" '82 Toyota Supra 1:64 Diecast Car |
| 4 | `977615727584444570` | $1.99 | Hot Wheels Then & Now '82 Toyota Supra Diecast Car |
| 5 | `3348904297753539575` | $65.00 | Hot Wheels Super Búsqueda del Tesoro 2023 82 Toyota Supra Rojo |
| 6 | `3406515222142789835` | $38.90 | Hot Wheels '82 Toyota Supra Car Culture World Tour 2024 Hrv97 White |
| 7 | `15223642075813404302` | $55.50 | Hot Wheels Premium 82 Toyota Supra ( Car Culture World Tour 2024 |
| 8 | `3242629126432397653` | $38.99 | Hot Wheels 82 Toyota Supra World FPY86-961 A 1/64 |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-effa5c4f-99e2-4f59-b980-78eaefebb84e

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-effa5c4f-99e2-4f59-b980-78eaefebb84e-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 0
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 78.76% | Hot Wheels 2025 '83 Chevy Silverado New \| Mercari |
| 2 | 16.31% | Hot Wheels - 1958 Chevy Impala (Red) |
| 3 | 9.95% | Porsche keychain and 1983 Chevy Silverado pickup truck Hot Wheels found at Walmart |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | degraded | Hot Wheels 2025 '83 Chevy Silverado New \| Mercari | `hot wheels 2025 83 chevy silverado` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1619, "verify_evidence_relevance": 1}` |
| identity_ai | degraded | Hot Wheels 2025 '83 Chevy Silverado New \| Mercari | `hot wheels 2025 83 chevy silverado` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| identity_conditional_evidence_ai | degraded | Hot Wheels 2025 '83 Chevy Silverado New \| Mercari | `hot wheels 2025 83 chevy silverado` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | degraded | Hot Wheels 2025 '83 Chevy Silverado New \| Mercari | `hot wheels 2025 83 chevy silverado` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
|  |  |  | No active evidence |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-27e506f5-3603-4e8b-8b60-d1f43596e3b4

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-27e506f5-3603-4e8b-8b60-d1f43596e3b4-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 0
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 18.01% | 2025 HOT WHEELS MAINLINE CASE H '83 CHEVY SILVERADO HW HOT TRUCKS |
| 2 | 18.01% | Buy Hot Wheels '83 Chevy Silverado – HW Hot Trucks Online in India - Etsy |
| 3 | 18.01% | Hot Wheels 1983 Chevy Silverado - Pickup - Light Blue - HW Hot Trucks - Etsy |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | degraded | 2025 HOT WHEELS MAINLINE CASE H '83 CHEVY SILVERADO HW HOT TRUCKS | `2025 hot wheels case h 83 chevy silverado hw hot` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 2033, "verify_evidence_relevance": 2}` |
| identity_ai | degraded | 2025 HOT WHEELS MAINLINE CASE H '83 CHEVY SILVERADO HW HOT TRUCKS | `2025 hot wheels mainline case h '83 chevy silverado hw hot trucks` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 1, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | degraded | 2025 HOT WHEELS MAINLINE CASE H '83 CHEVY SILVERADO HW HOT TRUCKS | `2025 hot wheels mainline case h '83 chevy silverado hw hot trucks` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | degraded | 2025 HOT WHEELS MAINLINE CASE H '83 CHEVY SILVERADO HW HOT TRUCKS | `2025 hot wheels mainline case h '83 chevy silverado hw hot trucks` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
|  |  |  | No active evidence |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 28
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 24.13% | 2025 Hot Wheels Subaru BRZ Walmart Exclusive Zamac |
| 2 | 14.21% | Hot Wheels Zamac New \| Mercari |
| 3 | 13.55% | Hot Wheels® Newsletter - Digital Car Catalog & Collection Management |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | 2025 Hot Wheels Subaru BRZ Walmart Exclusive Zamac | `2025 hot wheels subaru brz walmart exclusive zamac` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 723, "verify_evidence_relevance": 1}` |
| identity_ai | complete | 2025 Hot Wheels Subaru BRZ Walmart Exclusive Zamac | `2025 hot wheels subaru brz walmart exclusive zamac` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | 2025 Hot Wheels Subaru BRZ Walmart Exclusive Zamac | `2025 hot wheels subaru brz walmart exclusive zamac` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | complete | 2025 Hot Wheels Subaru BRZ Walmart Exclusive Zamac | `2025 hot wheels subaru brz walmart exclusive zamac` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 8027, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `4724182495314606453` | $4.59 | 2025 Hot Wheels Subaru Brz Walmart Exclusive Zamac |
| 2 | `17874473115695449820` | $4.99 | 2025 Hot Wheels Walmart Exclusive Zamac Series Subaru Brz Pandem |
| 3 | `2552469020362163673` | $12.99 | Hot Wheels 2025 Walmart Zamac Subaru Brz X3 |
| 4 | `12037650111265137846` | $10.00 | 2025 Hot Wheels Subaru BRZ Walmart Exclusive Zamac9 |
| 5 | `3240023967109990754` | $11.99 | 2025 Hot Wheels Walmart 3 Zamac 48 Hw J-imports 3/5 Subaru Brz Zamac |
| 6 | `7943532392886073873` | $12.99 | Hot Wheels Subaru BRZ J-Import New 2025, Size: Large |
| 7 | `10389558161917474781` | $6.39 | 2025 Hot Wheels Subaru Brz Walmart Exclusive Zamac 3/5. 48/250 |
| 8 | `2485179826653688222` | $11.00 | 2025 Hot Wheels Walmart Zamac 48/250 Hw J-imports 3/5 Subaru Brz |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-251763c1-7fca-4ca2-a02d-1aedf699f4e6

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-251763c1-7fca-4ca2-a02d-1aedf699f4e6-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 0
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 20.30% | 2025 Hot Wheels HW Screen Time Transformers Optimus Prime - “F” Case |
| 2 | 15.30% | Las mejores ofertas en Hot Wheels Racing Transformers vehículos diecast y de juguete |
| 3 | 19.62% | Hot Wheels Optimus Prime |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | degraded | 2025 Hot Wheels HW Screen Time Transformers Optimus Prime - “F” Case | `2025 hot wheels hw screen time transformers optimus prime f case` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 444, "verify_evidence_relevance": 0}` |
| identity_ai | degraded | 2025 Hot Wheels HW Screen Time Transformers Optimus Prime - “F” Case | `2025 hot wheels hw screen time transformers optimus prime f case` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |
| identity_conditional_evidence_ai | degraded | 2025 Hot Wheels HW Screen Time Transformers Optimus Prime - “F” Case | `2025 hot wheels hw screen time transformers optimus prime f case` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |
| full_multimodal_verifier | degraded | 2025 Hot Wheels HW Screen Time Transformers Optimus Prime - “F” Case | `2025 hot wheels hw screen time transformers optimus prime f case` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
|  |  |  | No active evidence |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-d9599078-3553-4c43-8025-d9e3b09a8ef5

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-d9599078-3553-4c43-8025-d9e3b09a8ef5-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 0
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 29.31% | 2026 Hot Wheels '83 Chevy Silverado Un-Spun with Real Riders Wheels \| Hotwheels® Die-Cast #1983 #chevy #silverado #hotwheels #mattel Source: Hobi.Shopee |
| 2 | 17.15% | Hot Wheels 2026 - 83 Chevy Silverado Black Widow Exhaust Truckin Along 3/5 - Etsy |
| 3 | 17.15% | Hot Wheels 2026 NEW Case K '83 Chevy Silverado Pink LC (Promo Combine Shipping) |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | degraded | 2026 Hot Wheels '83 Chevy Silverado Un-Spun with Real Riders Wheels \| Hotwheels® Die-Cast #1983 #chevy #silverado #hotwheels #mattel Source: Hobi.Shopee | `2026 hot wheels 83 chevy silverado un spun with real riders wheels` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 405, "verify_evidence_relevance": 0}` |
| identity_ai | degraded | 2026 Hot Wheels '83 Chevy Silverado Un-Spun with Real Riders Wheels \| Hotwheels® Die-Cast #1983 #chevy #silverado #hotwheels #mattel Source: Hobi.Shopee | `2026 hot wheels '83 chevy silverado un-spun real riders wheels` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |
| identity_conditional_evidence_ai | degraded | 2026 Hot Wheels '83 Chevy Silverado Un-Spun with Real Riders Wheels \| Hotwheels® Die-Cast #1983 #chevy #silverado #hotwheels #mattel Source: Hobi.Shopee | `2026 hot wheels '83 chevy silverado un-spun real riders wheels` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |
| full_multimodal_verifier | degraded | 2026 Hot Wheels '83 Chevy Silverado Un-Spun with Real Riders Wheels \| Hotwheels® Die-Cast #1983 #chevy #silverado #hotwheels #mattel Source: Hobi.Shopee | `2026 hot wheels '83 chevy silverado un-spun real riders wheels` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
|  |  |  | No active evidence |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 0
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 17.79% | 1977 – MiniAuto |
| 2 | 17.79% | FORD Set Assortment 10 Pieces, Various |
| 3 | 22.44% | 2022 Hot Wheels Boulevard #110 De Tomaso Pantera Gruppo 4 Yellow |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | degraded | 1977 – MiniAuto | `1977 miniauto` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1048, "verify_evidence_relevance": 1}` |
| identity_ai | degraded | 1977 – MiniAuto | `1977 miniauto` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| identity_conditional_evidence_ai | degraded | 1977 – MiniAuto | `1977 miniauto` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | degraded | 1977 – MiniAuto | `1977 miniauto` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
|  |  |  | No active evidence |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-392e8cb1-5db3-4471-8512-78cee25b2707

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-392e8cb1-5db3-4471-8512-78cee25b2707-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 2
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 74.58% | Hot Wheels '65 Dodge Coronet, Car Culture 1/5 |
| 2 | 28.19% | Hot Wheels '63 Plymouth Belvedere 426 Max Wedge |
| 3 | 4.44% | Hot Wheels Dodge Diecast Vehicles for sale \| Shop with Afterpay |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | degraded | Hot Wheels '65 Dodge Coronet, Car Culture 1/5 | `hot wheels 65 dodge coronet car culture` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1092, "verify_evidence_relevance": 1}` |
| identity_ai | degraded | Hot Wheels '65 Dodge Coronet, Car Culture 1/5 | `hot wheels '65 dodge coronet car culture 1/5` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | degraded | Hot Wheels '65 Dodge Coronet, Car Culture 1/5 | `hot wheels '65 dodge coronet car culture 1/5` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | degraded | Hot Wheels '65 Dodge Coronet, Car Culture 1/5 | `hot wheels '65 dodge coronet car culture 1/5` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `15633332410372447712` | $18.95 | Hot Wheels Premium 2018 Car Culture Drag Strip Demons: '65 Dodge |
| 2 | `13628297985480717345` | $10.45 | Hot Wheels 2018 Car Culture '65 Dodge Coronet Dragster Real Riders |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-0446b222-7094-400e-91d1-8a24faa4af26

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-0446b222-7094-400e-91d1-8a24faa4af26-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 2
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 21.91% | HOT WHEELS DIE CAST PREMIUM SET DEUTSCHLAND DESIGN SET INC PORSCHE AUDI MERCEDES |
| 2 | 18.72% | Hot Wheels Mercedes Benz Sprinter HCJ96 – Crazy 4 Diecasts \| Buy Diecast Cars Online India – Hot Wheels, Tomica, MINI GT |
| 3 | 18.14% | Hot Wheels Mercedes-Benz Diecast & Toy Vans |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | degraded | HOT WHEELS DIE CAST PREMIUM SET DEUTSCHLAND DESIGN SET INC PORSCHE AUDI MERCEDES | `hot wheels die cast premium set deutschland design set inc porsche audi mercedes` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1430, "verify_evidence_relevance": 1}` |
| identity_ai | degraded | HOT WHEELS DIE CAST PREMIUM SET DEUTSCHLAND DESIGN SET INC PORSCHE AUDI MERCEDES | `hot wheels premium deutschland design set porsche audi mercedes` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | degraded | HOT WHEELS DIE CAST PREMIUM SET DEUTSCHLAND DESIGN SET INC PORSCHE AUDI MERCEDES | `hot wheels premium deutschland design set porsche audi mercedes` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |
| full_multimodal_verifier | degraded | HOT WHEELS DIE CAST PREMIUM SET DEUTSCHLAND DESIGN SET INC PORSCHE AUDI MERCEDES | `hot wheels premium deutschland design set porsche audi mercedes` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `4039087369944491701` | $23.99 | Hot Wheels Premium Collector Set Porsche Rensport |
| 2 | `5420846946709745269` | $50.00 | Hot Wheels Premium Collector Set (HRT54) PORSCHE |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 25
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 95.00% | Hot wheels car culture Power Trip 4/5 18 Dodge Challenger SRT Demon #4 – carolinasdiecast |
| 2 | 12.74% | HW '71 Dodge Charger, TEAL, 5SPGR \| hobbyDB |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | Hot wheels car culture Power Trip 4/5 18 Dodge Challenger SRT Demon #4 – carolinasdiecast | `hot wheels car culture power trip 18 dodge challenger srt demon carolinasdiecast` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1214, "verify_evidence_relevance": 2}` |
| identity_ai | complete | Hot wheels car culture Power Trip 4/5 18 Dodge Challenger SRT Demon #4 – carolinasdiecast | `hot wheels car culture power trip 4/5 '18 dodge challenger srt demon #4` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | Hot wheels car culture Power Trip 4/5 18 Dodge Challenger SRT Demon #4 – carolinasdiecast | `hot wheels car culture power trip 4/5 '18 dodge challenger srt demon #4` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 4023}` |
| full_multimodal_verifier | complete | Hot wheels car culture Power Trip 4/5 18 Dodge Challenger SRT Demon #4 – carolinasdiecast | `hot wheels car culture power trip 4/5 '18 dodge challenger srt demon #4` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 8194, "verify_evidence_relevance": 4129}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `3626153188202509165` | $16.98 | Hot Wheels Power Trip 18 Dodge Challenger Srt Demon - Custom 72 Chevy |
| 2 | `17652270414326047469` | $13.99 | Hot Wheels HW Drag Strip '18 Dodge Challenger SRT Demon Diecast Car |
| 3 | `5952478394624199673` | $13.79 | Hot Wheels Muscle Mania '18 Dodge Challenger SRT Demon Toy Car |
| 4 | `4854597428831809498` | $20.00 | Hot Wheels 1/4 Mile Finals '18 Dodge Challenger SRT Demon |
| 5 | `16573711116133521340` | $20.00 | Hot Wheels 18 Dodge Challenger Srt Demon |
| 6 | `4759026741891899781` | $91.41 | '18 Dodge Challenger SRT Demon Custom Hot Wheels Flying Tiger Series w/ RR |
| 7 | `3586685319578057535` | $14.98 | Hot Wheels '18 Dodge Challenger SRT Demon Retro Rig |
| 8 | `15432344341268001415` | $18.00 | Hot Wheels '18 Dodge Challenger SRT Demon (Red Edition 12/12) |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-7ef3db2a-7d0a-4edb-a7b7-a7da74ac0aee

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-7ef3db2a-7d0a-4edb-a7b7-a7da74ac0aee-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 6
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 76.63% | Hot Wheels 1994 AMG Mercedes C Class DTM Touring Car Deutschland Design Diecast |
| 2 | 17.25% | Hotwheels Premium Car Culture 1:64 modelo de coche 1994 AMG-Mercedes Clase C DTM Touring Car Deutschland diseño aleación juguete coleccionable - AliExpress 26 |
| 3 | 9.43% | ToyCollectorStore |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | Hot Wheels 1994 AMG Mercedes C Class DTM Touring Car Deutschland Design Diecast | `hot wheels 1994 amg mercedes c class dtm touring car deutschland design` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 769, "verify_evidence_relevance": 15}` |
| identity_ai | complete | Hot Wheels 1994 AMG Mercedes C Class DTM Touring Car Deutschland Design Diecast | `hot wheels 1994 amg mercedes c class dtm touring car deutschland design` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 3}` |
| identity_conditional_evidence_ai | complete | Hot Wheels 1994 AMG Mercedes C Class DTM Touring Car Deutschland Design Diecast | `hot wheels 1994 amg mercedes c class dtm touring car deutschland design` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | complete | Hot Wheels 1994 AMG Mercedes C Class DTM Touring Car Deutschland Design Diecast | `hot wheels 1994 amg mercedes c class dtm touring car deutschland design` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 8042, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `13442216149430697160` | $8.99 | Hot Wheels 1994 Mercedes-AMG C-Class DTM Touring Car |
| 2 | `392305765850338018` | $17.95 | HOT WHEELS CAR CULTURE 1994 AMG MERCEDES C-CLASS DTM TOURING CAR |
| 3 | `6323333003026849038` | $16.00 | Car Culture 1994 AMG-Mercedes C-Class DTM Touring Car |
| 4 | `17646281837292330412` | $9.99 | 2022 Hot Wheels Premium 1994 AMG-Mercedes C-Class DTM Touring Car |
| 5 | `6174310496187016539` | $7.95 | Hot Wheels Premium 1994 Amg-mercedes C-class Dtm Touring Car Silver |
| 6 | `6903717985997433228` | $6.95 | Hot Wheels Premium Race Day 1994 Amg-mercedes C-class Dtm Touring Car |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 29
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 20.09% | Hot Wheels Premium Car Culture World Tour Alfa Romeo GTV6 3.0 |
| 2 | 23.65% | Hot Wheels Alfa Romeo GTV6 3.0 |
| 3 | 21.07% | HW 2023 Alfa Romeo GTV6 3.0 (Red) Retro Racers - Walmart.com |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | Hot Wheels Premium Car Culture World Tour Alfa Romeo GTV6 3.0 | `hot wheels premium car culture world tour alfa romeo gtv6` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 2984, "verify_evidence_relevance": 1}` |
| identity_ai | complete | Hot Wheels Premium Car Culture World Tour Alfa Romeo GTV6 3.0 | `hot wheels premium car culture world tour alfa romeo gtv6 3.0` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | Hot Wheels Premium Car Culture World Tour Alfa Romeo GTV6 3.0 | `hot wheels premium car culture world tour alfa romeo gtv6 3.0` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 4022}` |
| full_multimodal_verifier | complete | Hot Wheels Premium Car Culture World Tour Alfa Romeo GTV6 3.0 | `hot wheels premium car culture world tour alfa romeo gtv6 3.0` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 7709, "verify_evidence_relevance": 4052}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `4525296668306832829` | $5.00 | Hot Wheels Car Culture Alfa Romeo GTV6 3.0 |
| 2 | `8726013375583395850` | $38.99 | Hot Wheels Car Culture World Tour Alfa Romeo GTV6 3.0 |
| 3 | `6633882019835489652` | $49.99 | Hot Wheels Chase Car Culture World Tour Hrv83 Alfa Romeo Gtv6 3.0 1 64 |
| 4 | `15437425301358231317` | $47.96 | Hot Wheels Premium Car Culture 2024 World Tour Alfa Romeo Gtv6 3.0 |
| 5 | `3896967198875515538` | $9.99 | Hot Wheels Premium Car Culture World Tour 1/5 Alfa Romeo Gtv6 3.0 Red |
| 6 | `7439501402400315308` | $75.00 | 2024 Hot Wheels Premium Car Culture , World Tour Alfa Romeo Gtv6 3.0 |
| 7 | `12491675008276015372` | $119.99 | Chase Hot Wheels 2024 Car Culture Alfa Romeo Gtv6 3.0 World Tour W/ |
| 8 | `18028568515032270184` | $48.00 | Hot Wheels Premium Car Culture World Tour Alfa Romeo Gtv6 3.0 Chase |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 27
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 33.04% | Hot Wheels #207 '20 Toyota Tacoma White Baja \| Mercari |
| 2 | 19.02% | Hot Wheels '20 Toyota Tacoma |
| 3 | 19.02% | Hot Wheels Diecast Model Toy - Baja Blazers - '20 Toyota Tacoma \| Small Scale Models |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | Hot Wheels #207 '20 Toyota Tacoma White Baja \| Mercari | `hot wheels 207 20 toyota tacoma baja` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1440, "verify_evidence_relevance": 1}` |
| identity_ai | complete | Hot Wheels #207 '20 Toyota Tacoma White Baja \| Mercari | `hot wheels 207 20 toyota tacoma baja` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| identity_conditional_evidence_ai | complete | Hot Wheels #207 '20 Toyota Tacoma White Baja \| Mercari | `hot wheels 207 20 toyota tacoma baja` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | complete | Hot Wheels #207 '20 Toyota Tacoma White Baja \| Mercari | `hot wheels 207 20 toyota tacoma baja` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 8041, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `14107952768490003715` | $4.23 | Hot Wheels '20 Toyota Tacoma 2023 Truck Play Vehicle |
| 2 | `18228574436179075400` | $24.99 | 2021 Hot Wheels #207 HW BAJA BLAZERS '20 TOYOTA TACOMA White 4/10 |
| 3 | `11900821308325024793` | $16.99 | Hot Wheels '20 Toyota Tacoma, Baja Blazers 4/10 [white] 207/250 |
| 4 | `13920796452353258388` | $13.99 | Hot Wheels 2023 Baja Blazers 4/10 '20 Toyota Tacoma #207/250 White |
| 5 | `12239685092988966693` | $6.99 | 2023 Hot Wheels 207 Baja Blazers 4/10 '20 Toyota Tacoma White |
| 6 | `1172766808763817827` | $8.00 | Hot Wheels Silver Series '20 Toyota Tacoma |
| 7 | `14563922974850902599` | $7.90 | 2023 Hot Wheels 20 Toyota Tacoma 207/250 Baja Blazers 4/10 White |
| 8 | `6193282601341775830` | $7.00 | 2023 Hot Wheels Baja Blazers 4/10: '20 Toyota Tacoma 207 |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 29
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 20.82% | 2024 Hot Wheels 90s Street Scene Nissan 300ZX Twin Turbo 3/5 - Free Protector |
| 2 | 18.08% | Nissan 300ZX Twin Turbo 90s Street Scene... - € 7,00 - Vendora.bg |
| 3 | 20.82% | Hot Wheels 90s Street Scene Nissan 300ZX Twin Turbo (2) Excellent Cards |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | 2024 Hot Wheels 90s Street Scene Nissan 300ZX Twin Turbo 3/5 - Free Protector | `2024 hot wheels 90s street scene nissan 300zx twin turbo protector` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1133, "verify_evidence_relevance": 1}` |
| identity_ai | complete | 2024 Hot Wheels 90s Street Scene Nissan 300ZX Twin Turbo 3/5 - Free Protector | `2024 hot wheels 90s street scene nissan 300zx twin turbo 3/5` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | 2024 Hot Wheels 90s Street Scene Nissan 300ZX Twin Turbo 3/5 - Free Protector | `2024 hot wheels 90s street scene nissan 300zx twin turbo 3/5` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 4030}` |
| full_multimodal_verifier | complete | 2024 Hot Wheels 90s Street Scene Nissan 300ZX Twin Turbo 3/5 - Free Protector | `2024 hot wheels 90s street scene nissan 300zx twin turbo 3/5` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 8038, "verify_evidence_relevance": 4078}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `13982723925709684203` | $3.99 | Hot Wheels 90's Street Scene Nissan 300ZX Twin Turbo Diecast Car |
| 2 | `11553168328442218285` | $14.99 | 2024 Hot Wheels 90s Street Scene Nissan 300zx Twin Turbo |
| 3 | `10892755841088220058` | $9.00 | Hot Wheels Nissan 300zx Twin Turbo - 90's Street Scene 3/5 2024 |
| 4 | `8148100537611234100` | $26.15 | Hot Wheels NISSAN 300ZX TWIN TURBO 90'S STREET SCENE 3/5 1:64 New MODEL JCB |
| 5 | `5572516192701597306` | $19.99 | Hot Wheels 2024 90’s Street Scene Nissan 300zx Twin Turbo & 1st White. |
| 6 | `8074178265766292067` | $7.99 | 2024 Hot Wheels 90’s Street Scene Nissan 300zx Twin Turbo |
| 7 | `5467431494408564520` | $12.67 | Hot Wheels Car Culture Nissan 300ZX Twin Turbo Collectible |
| 8 | `905586043963495750` | $7.99 | Hot Wheels 2024 90’s Street Scene Nissan 300zx Twin Turbo 3/5 Nitto |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 24
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 27.36% | 2019 Hot Wheels Range Rover Velar Factory Fresh 4/10 #237/250 |
| 2 | 16.72% | Hot Wheels Range Rover Velar |
| 3 | 16.72% | Hot Wheels Range Rover Velar |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | 2019 Hot Wheels Range Rover Velar Factory Fresh 4/10 #237/250 | `2019 hot wheels range rover velar factory fresh` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1842, "verify_evidence_relevance": 2}` |
| identity_ai | complete | 2019 Hot Wheels Range Rover Velar Factory Fresh 4/10 #237/250 | `2019 hot wheels range rover velar factory fresh 4/10 #237/250` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | 2019 Hot Wheels Range Rover Velar Factory Fresh 4/10 #237/250 | `2019 hot wheels range rover velar factory fresh 4/10 #237/250` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | complete | 2019 Hot Wheels Range Rover Velar Factory Fresh 4/10 #237/250 | `2019 hot wheels range rover velar factory fresh 4/10 #237/250` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 8029, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `2822383972887226199` | $7.99 | Hot Wheels 2019 Factory Fresh Range Rover Velar |
| 2 | `1108757008249737251` | $6.19 | 2019 Hot Wheels Range Rover Velar Factory Fresh 4/10 237/250 |
| 3 | `5624585400853077112` | $5.99 | Hot Wheels Factory Fresh 4/10 Range Rover Velar 237/250 For 2019 |
| 4 | `11710053637640348651` | $3.25 | Hot Wheels - Range Rover Velar: Factory Fresh #4/10 - #237/250 (2019) *Gray* |
| 5 | `14946152011637744218` | $39.99 | Hot Wheels Kroger Exclusive 2019 Factory Fresh Range Rover Velar White |
| 6 | `6267920795970760261` | $12.99 | Hot Wheels - Range Rover Velar 2019 - 4/10 - 237/250 - NEW |
| 7 | `14719801186651705509` | $33.71 | Hot Wheels Range Rover Velar - Factory Fresh (Primera edición) |
| 8 | `3680205831048431084` | $25.99 | Hot Wheels Range Rover Velar 237/250 - Silver - 2019 Mainline A |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-f2c97ce7-17d1-400b-9b4c-fecd1e8ae891

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-f2c97ce7-17d1-400b-9b4c-fecd1e8ae891-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 6
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 56.62% | Hot Wheels Premium 2-Pack (2024) Ford Bronco R & '17 Ford F-150 Raptor |
| 2 | 30.81% | Ford Bronco R Gold Met & Black & 2017 F-150 Raptor Truck #17 Black w/Stripes "Car Culture" Set Die Cast Model Cars by Hot Wheels - Walmart.com |
| 3 | 7.37% | 1949/50 Ford Custom Street Rod Toy |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | Hot Wheels Premium 2-Pack (2024) Ford Bronco R & '17 Ford F-150 Raptor | `hot wheels premium pack ford bronco r 17 ford f 150 raptor` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 753, "verify_evidence_relevance": 0}` |
| identity_ai | complete | Hot Wheels Premium 2-Pack (2024) Ford Bronco R & '17 Ford F-150 Raptor | `hot wheels premium 2-pack 2024 ford bronco r '17 ford f-150 raptor` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | Hot Wheels Premium 2-Pack (2024) Ford Bronco R & '17 Ford F-150 Raptor | `hot wheels premium 2-pack 2024 ford bronco r '17 ford f-150 raptor` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | complete | Hot Wheels Premium 2-Pack (2024) Ford Bronco R & '17 Ford F-150 Raptor | `hot wheels premium 2-pack 2024 ford bronco r '17 ford f-150 raptor` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 8035, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `1830995056894680445` | $14.99 | Hot Wheels Premium Car Culture Ford Bronco R '17 Ford F-150 Raptor |
| 2 | `12882127814799895846` | $8.99 | Hot Wheels Car Culture '17 Ford F-150 Raptor |
| 3 | `16566530276829686564` | $3.00 | Hot Wheels '17 Ford F-150 Raptor |
| 4 | `15334379887991928666` | $44.99 | Hot Wheels '17 Ford F-150 Raptor Collector Edition |
| 5 | `4437056169072832742` | $10.00 | Hot Wheels Premium Desert Rally 17 Ford F-150 Raptor |
| 6 | `3401061036859253174` | $4.85 | Hot Wheels 17 Ford F-150 Raptor Blue #178 Mainline 2025 Case J Case K \| New Toys1 |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 27
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 40.07% | Hot Wheels the hot Ones Nissan Skyline RS \| Mercari |
| 2 | 11.69% | 1984 Hot Wheels GHO Hot Ones Nissan Datsun \| Mercari |
| 3 | 11.69% | Hot Wheels 84 MUSTANG SVO Yellow CHROME (WANGSTAR CUSTOM) Limited REAL RIDERS |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | Hot Wheels the hot Ones Nissan Skyline RS \| Mercari | `hot wheels the hot ones nissan skyline rs` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 2004, "verify_evidence_relevance": 1}` |
| identity_ai | complete | Hot Wheels the hot Ones Nissan Skyline RS \| Mercari | `hot wheels the hot ones nissan skyline rs` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | Hot Wheels the hot Ones Nissan Skyline RS \| Mercari | `hot wheels the hot ones nissan skyline rs` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | complete | Hot Wheels the hot Ones Nissan Skyline RS \| Mercari | `hot wheels the hot ones nissan skyline rs` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 8045, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `7902072212565448576` | $25.00 | Hot Wheels Nissan Skyline Rs (kdr30) The Hot Ones Factory Error - No |
| 2 | `15464576989988832973` | $12.49 | 2026 Hot Wheels Hw The Hot Ones Nissan Skyline Rs (kdr30) Green Black |
| 3 | `12113509251413655582` | $10.99 | Hot Wheels 2026 The Hot Ones Series 3/8 Nissan Skyline Rs (kdr30) |
| 4 | `6276962296410914902` | $5.99 | Hot Wheels - The Hot Ones - Nissan Skyline RS Turbo (KDR30) |
| 5 | `11749241708122326117` | $4.99 | Hot Wheels Target The Hot Ones Nissan Skyline Rs (kdr30) (green) 3/8 |
| 6 | `16530819008670859923` | $6.00 | hot wheels the hot ones nissan skyline Rs kdr30 |
| 7 | `15566996245853494512` | $16.99 | Hot Wheels "the Hot Ones Nissan Skyline Rs (kdr30) [green] 3/8, 1:64 |
| 8 | `8181676708735205862` | $5.00 | hot wheels the hot ones nissan skyline rs kdr30 3/81 |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 24
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 17.36% | M2 Machines Vw Bus |
| 2 | 44.62% | M2 Machines Coca-Cola 1959 Volkswagen Microbus Deluxe USA Model 1:64 Diecast |
| 3 | 13.37% | THE SUPER SALE IS BACK!! Save 10%-25% off internet pricing. NEW INVENTORY ADDED SINCE LAST TIME!! OPEN by Appointment while supply lasts. FCFS / NO holds. 1/24, |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | M2 Machines Vw Bus | `m2 machines vw bus` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1269, "verify_evidence_relevance": 1}` |
| identity_ai | complete | M2 Machines Vw Bus | `m2 machines vw bus` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | M2 Machines Vw Bus | `m2 machines vw bus` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 4021}` |
| full_multimodal_verifier | complete | M2 Machines Coca-Cola 1959 Volkswagen Microbus Deluxe USA Model 1:64 Diecast | `m2 machines coca cola 1959 volkswagen microbus deluxe` | `{"build_pricing_query_plan": 0, "calculate_repriced_valuation": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "retrieve_repriced_comps": 1064, "verify_candidate": 8707, "verify_evidence_relevance": 4120}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `10345238425037520292` | $16.99 | M2 Machines Volkswagen Double Cab Bus |
| 2 | `15338466679685175479` | $19.95 | M2 Machines 1960 Volkswagen Delivery Van School Bus Diecast Model Car |
| 3 | `13525898970115586799` | $24.99 | 1959 VW Microbus U.S.A. Model (Maui and Sons) - M2 Machines Diorama |
| 4 | `11732950582617947869` | $275.75 | M2 Auto-thentics Bus/beetle Set & Chase Bus Msj303 Exclusives 7 Vw |
| 5 | `10966473249750814561` | $12.99 | M2 Machines 32500-105 1958 VW Microbus 15 Window USA Model |
| 6 | `14542546316450109266` | $39.99 | M2 Machines 1960 VW Double Cab Truck & 1960 VW 15-Window Bus Auto Haulers Tw40 |
| 7 | `9153928340257058985` | $13.99 | M2 Machines 1958 VW Microbus 15 Window Owen's Mobile TV Repair R105 1:64 |
| 8 | `17009460314939779015` | $19.99 | M2 Machines 1958 Vw Microbus 15 Window Usa Model |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 35
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 45.62% | Planters - 1954 Studebaker 3R Truck by M2 Machines - Etsy Ireland |
| 2 | 25.91% | CHASE! 1932 Ford Roadster Planters #6 Peanut 1:64 Model by M2 Machines HS43 |
| 3 | 10.22% | Buy M2 Machines "planters Peanuts" 1954 Studebaker Truck Die-cast Toy Car Sealed Mint Online in India - Etsy |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | Planters - 1954 Studebaker 3R Truck by M2 Machines - Etsy Ireland | `planters 1954 studebaker 3r truck by m2 machines` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 899, "verify_evidence_relevance": 1}` |
| identity_ai | complete | Planters - 1954 Studebaker 3R Truck by M2 Machines - Etsy Ireland | `planters 1954 studebaker 3r truck by m2 machines` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | Planters - 1954 Studebaker 3R Truck by M2 Machines - Etsy Ireland | `planters 1954 studebaker 3r truck by m2 machines` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | complete | Planters - 1954 Studebaker 3R Truck by M2 Machines - Etsy Ireland | `planters 1954 studebaker 3r truck by m2 machines` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 7858, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `11045677078386388369` | $6.97 | M2 1954 Studebaker 3R Truck - Planters |
| 2 | `3929436546805571079` | $10.00 | M2 Machines Planters 1954 Studebaker 3r Truck R105 23-54 |
| 3 | `3305708006392555272` | $16.66 | Planters - 1954 Studebaker 3R Truck by M2 Machines |
| 4 | `5440126686899184816` | $6.99 | M2 Machines Drivers - 1954 Studebaker 3R Planters Peanuts Shop Truck |
| 5 | `5682423051159470411` | $34.24 | M2 Machines "Planters Peanuts" 1954 Studebaker Truck Die-Cast Toy Car Sealed Mint |
| 6 | `11914557174040000243` | $14.99 | M2 Machines 1954 Studebaker 3r Truck Planters 23-54 1:64 Scale |
| 7 | `15338780303853350517` | $6.97 | M2 Machines Auto-Drivers Release 33 1:64 1954 Studebaker 3R Truck 15-12 |
| 8 | `14758501925315882454` | $10.12 | M2 Machines 1954 Studebaker 3r Truck R105 Planters Die Cast |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 32
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 63.22% | 2024 Hot Wheels Nissan Skyline RS KDR30 HW J-Imports Short Card 44/250 #1/10 |
| 2 | 16.64% | Models - HOT WHEELS NISSAN SKYLINE RS (KOR 30) was listed for 0.00 on 29 Dec at 19:31 by ALieb Models in Pretoria / Tshwane (ID:663514443) |
| 3 | 16.64% | RARE VHTF Japanese Hot Wheels 2024 Nissan Skyline RS Turbo KDR30 J-Import 44/250 |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | 2024 Hot Wheels Nissan Skyline RS KDR30 HW J-Imports Short Card 44/250 #1/10 | `2024 hot wheels nissan skyline rs kdr30 hw j imports short` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1169, "verify_evidence_relevance": 1}` |
| identity_ai | complete | 2024 Hot Wheels Nissan Skyline RS KDR30 HW J-Imports Short Card 44/250 #1/10 | `2024 hot wheels nissan skyline rs kdr30 hw j-imports short card 44/250 1/10` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 2}` |
| identity_conditional_evidence_ai | complete | 2024 Hot Wheels Nissan Skyline RS KDR30 HW J-Imports Short Card 44/250 #1/10 | `2024 hot wheels nissan skyline rs kdr30 hw j-imports short card 44/250 1/10` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | complete | 2024 Hot Wheels Nissan Skyline RS KDR30 HW J-Imports Short Card 44/250 #1/10 | `2024 hot wheels nissan skyline rs kdr30 hw j-imports short card 44/250 1/10` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 8091, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `2838618515062998091` | $7.99 | Hot Wheels Nissan Skyline RS KDR30 |
| 2 | `5936023503318969087` | $2.49 | Hot Wheels Nissan Skyline RS (KDR30) \| J-Imports Series 1/10 |
| 3 | `10935994168222278486` | $5.00 | Hot Wheels Nissan Skyline Rs (kdr30) - Hw J-imports 1/10 (2024) |
| 4 | `4639292289620179266` | $4.95 | Mattel Hot Wheels HW J-Import Nissan Skyline RS (KDR30) |
| 5 | `17153570001185633360` | $7.49 | Hot wheels 2024 HW J-imports 1 of 10 Nissan Skyline RS KDR30 purple HTC40 short card |
| 6 | `18434229656505584182` | $5.00 | Hot Wheels HW J- Imports 1/10 (2021) Green Nissan Skyline RS Kdr30 |
| 7 | `11327348366847403524` | $4.99 | 2024 HOT WHEELS NISSAN SKYLINE RS (KDR30) Purple JDM J-IMPORTS #44 |
| 8 | `15190291494140159076` | $6.00 | Hot Wheels Toys \| 2024 Hot Wheels Nissan Skyline Rs (Kdr30)1/10 Hw J-Imports 44/250 \| Color: Green \| Size: N/A \| Oatmore's Closet |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```

## ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70

![frame](services/agent/tests/fixtures/real-noisy-scans/cases/ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70-frame.jpg)

- Review status: `pending_human_label`
- Label confidence: `ambiguous`
- Active evidence rows: 33
- Sold evidence rows: 0

### Recognition candidates

| Rank | Confidence | Candidate |
|---:|---:|---|
| 1 | 80.05% | Hot Wheels Custom '01 Acura Integra GSR |
| 2 | 12.57% | Hot Wheels Fast & Furious Acura Integra + 2025 M Case Honda Civic EF for sale. R270 for both. Nationwide delivery / pick up can be arranged. Welcome to build a |
| 3 | 8.93% | Hot Wheels Boulevard Set 106-110 956Y – Diecastz |

### Variant snapshots

| Variant | Status | Selected candidate | Pricing keyword | Timings ms |
|---|---|---|---|---|
| deterministic | complete | Hot Wheels Custom '01 Acura Integra GSR | `hot wheels custom 01 acura integra gsr` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 1034, "verify_evidence_relevance": 0}` |
| identity_ai | complete | Hot Wheels Custom '01 Acura Integra GSR | `hot wheels custom '01 acura integra gsr` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| identity_conditional_evidence_ai | complete | Hot Wheels Custom '01 Acura Integra GSR | `hot wheels custom '01 acura integra gsr` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_evidence_relevance": 1}` |
| full_multimodal_verifier | complete | Hot Wheels Custom '01 Acura Integra GSR | `hot wheels custom '01 acura integra gsr` | `{"build_pricing_query_plan": 0, "calculate_valuation": 0, "normalize_identity": 0, "recognize_item": 0, "retrieve_comps": 0, "verify_candidate": 6826, "verify_evidence_relevance": 0}` |

### Active evidence sample

| Rank | Evidence ID | Price | Title |
|---:|---|---:|---|
| 1 | `2008002290747836180` | $5.58 | Hot Wheels Custom '01 Acura Integra GSR, J-Imports 2/10 [Green] |
| 2 | `3172178450191212708` | $8.99 | Hot Wheels Boulevard Custom 01 Acura Integra GSR |
| 3 | `9871243700937162581` | $10.00 | Hotwheels Custom'01 Acura Integra GSR-1/64 diecast car |
| 4 | `5618245335051469007` | $91.41 | '01 Acura Integra GSR Custom Hot Wheels/Matchbox Black Series w/Real Riders |
| 5 | `13680344237170047855` | $2.63 | Hot Wheels Custom '01 Acura Integra GSR |
| 6 | `9112881604839308167` | $38.10 | Vintage 2015 White Custom '01 Acura Integra GSR Hot Wheels Car |
| 7 | `18076053875923601326` | $9.00 | Hot Wheels Speed Blur Custom '01 Acura Integra GSR Diecast Car |
| 8 | `18322985964915349359` | $3.48 | Hot Wheels Nightburnerz Custom '01 Acura Integra GSR Die-Cast Car |

### Human label template

```yaml
review_status: labeled | excluded
label_confidence: confirmed | probable | ambiguous
recognition.expected_candidate:
identity.expected_brand:
identity.expected_year:
identity.expected_casting:
identity.expected_series:
identity.expected_variant:
identity.expected_pricing_keyword:
identity.critical_tokens: []
failure_categories: []
valuation.eligible:
valuation.expected_evidence_kind: active_listing_proxy | sold_transaction | null
label_notes:
```
