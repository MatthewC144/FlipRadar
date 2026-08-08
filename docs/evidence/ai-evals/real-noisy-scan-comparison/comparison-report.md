# Real Noisy Scan 4-Mode Comparison

- Dataset: `real-noisy-scans` / `real-noisy-scans-v1`
- Manifest SHA-256: `b9e4a4e1d7329c2ca630df9d6c8519e20ce524b113a4d75471554a5eb998e8bf`
- Evaluated identity cases: 51
- Excluded cases: 4
- Evidence metrics: `pending_human_evidence_labels`

This report uses human identity labels only. Evidence precision/recall is intentionally pending until active listing accept/reject labels are reviewed.

## Variant metrics

| Variant | Exact keyword | Search-ready | Casting hit | Critical token recall | Query extra rate | Decision change | P50 ms | P95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| deterministic | 5.9% | 23.5% | 76.5% | 72.1% | 27.1% | 0.0% | 1111 | 2051 |
| identity_ai | 7.8% | 31.4% | 76.5% | 76.2% | 28.8% | 66.7% | 2 | 3 |
| identity_conditional_evidence_ai | 7.8% | 31.4% | 76.5% | 76.2% | 28.8% | 66.7% | 1 | 4045 |
| full_multimodal_verifier | 9.8% | 33.3% | 78.4% | 77.6% | 27.1% | 68.6% | 7858 | 12116 |

## Conditional AI routing policies

| Policy | Route | Search-ready | Exact keyword | Token recall | Avg accumulated ms | P50 ms | P95 ms | Selected variants |
|---|---|---:|---:|---:|---:|---:|---:|---|
| deterministic_only | deterministic | 23.5% | 5.9% | 72.1% | 1201 | 1111 | 2051 | deterministic: 51 |
| deterministic_then_identity_ai | deterministic → identity_ai | 31.4% | 9.8% | 76.2% | 1202 | 1113 | 2053 | deterministic: 12, identity_ai: 39 |
| deterministic_then_identity_ai_then_full_multimodal | deterministic → identity_ai → full_multimodal_verifier | 33.3% | 11.8% | 77.6% | 4989 | 1849 | 13541 | deterministic: 12, identity_ai: 4, full_multimodal_verifier: 35 |

## Failure category triage

| Failure category | Cases | Best variant | Det search-ready | Identity AI search-ready | Full search-ready | Deterministic recall | Identity AI recall | Full multimodal recall | Recommended next action |
|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| series_mismatch | 36 | full_multimodal_verifier | 22.2% | 27.8% | 30.6% | 69.2% | 73.2% | 75.6% | Review identity/query-anchor rules; preserve high-signal year, series, color, premium/mainline, and custom tokens more deliberately. |
| ambiguous_variant | 34 | full_multimodal_verifier | 26.5% | 35.3% | 38.2% | 81.4% | 85.5% | 86.8% | Review identity/query-anchor rules; preserve high-signal year, series, color, premium/mainline, and custom tokens more deliberately. |
| year_mismatch | 24 | full_multimodal_verifier | 20.8% | 29.2% | 33.3% | 66.4% | 68.4% | 70.8% | Review identity/query-anchor rules; preserve high-signal year, series, color, premium/mainline, and custom tokens more deliberately. |
| color_variant_mismatch | 17 | full_multimodal_verifier | 5.9% | 11.8% | 11.8% | 66.4% | 73.4% | 74.2% | Review identity/query-anchor rules; preserve high-signal year, series, color, premium/mainline, and custom tokens more deliberately. |
| casting_token_loss | 10 | full_multimodal_verifier | 0.0% | 0.0% | 0.0% | 34.8% | 34.8% | 36.2% | Prioritize recognition/candidate acquisition quality; downstream identity cleanup has limited signal when the right casting is absent. |
| sold_zero_result | 9 | deterministic | 22.2% | 22.2% | 22.2% | 51.8% | 51.8% | 51.8% | Inspect pricing provider query/evidence filters; identity may be usable but marketplace evidence retrieval or ranking is the limiter. |
| lot_or_multipack | 7 | identity_ai | 28.6% | 28.6% | 28.6% | 62.3% | 70.2% | 68.2% | Review representative cases manually before changing runtime rules. |
| all_candidates_wrong | 6 | full_multimodal_verifier | 0.0% | 0.0% | 0.0% | 47.4% | 47.4% | 49.8% | Prioritize recognition/candidate acquisition quality; downstream identity cleanup has limited signal when the right casting is absent. |
| mainline_premium_mismatch | 5 | deterministic | 0.0% | 0.0% | 0.0% | 55.6% | 55.6% | 55.6% | Review identity/query-anchor rules; preserve high-signal year, series, color, premium/mainline, and custom tokens more deliberately. |
| wrong_casting | 5 | full_multimodal_verifier | 0.0% | 0.0% | 0.0% | 20.7% | 20.7% | 26.4% | Prioritize recognition/candidate acquisition quality; downstream identity cleanup has limited signal when the right casting is absent. |
| top1_wrong_top3_correct | 4 | deterministic | 0.0% | 0.0% | 0.0% | 33.4% | 33.4% | 33.4% | Prioritize recognition/candidate acquisition quality; downstream identity cleanup has limited signal when the right casting is absent. |
| custom_or_modified | 1 | deterministic | 0.0% | 0.0% | 0.0% | 62.5% | 62.5% | 62.5% | Review identity/query-anchor rules; preserve high-signal year, series, color, premium/mainline, and custom tokens more deliberately. |
| marketplace_wrapper_pollution | 1 | full_multimodal_verifier | 0.0% | 0.0% | 100.0% | 57.1% | 57.1% | 100.0% | Review identity/query-anchor rules; preserve high-signal year, series, color, premium/mainline, and custom tokens more deliberately. |
| unclassified | 1 | deterministic | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | Review representative cases manually before changing runtime rules. |

### Top representative cases by failure category

#### series_mismatch

| Case | Expected keyword | Deterministic keyword | Full multimodal keyword |
|---|---|---|---|
| `ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29` | Hot Wheels 2024 Premium Boulevard De Tomaso Pantera Gruppo 4 | 1977 miniauto | 1977 miniauto |
| `ui-scan-ce94c79c-216a-4704-974f-46c19d5a273a` | Auto World Speedway 2020 Ford F-150 Lariat red | hot wheels cool classics 29 ford pickup it has a spectrafrost finish and is | hot wheels cool classics '29 ford pickup spectrafrost |
| `ui-scan-82b18902-b4d1-43da-8e78-74c928038c8c` | Hot Wheels BMW M3 GT2 Neon Speeders |  |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | m2 machines vw bus | m2 machines coca cola 1959 volkswagen microbus deluxe |
| `ui-scan-5b5d7152-42ea-42cf-bbaf-360395bc8da2` | Hot Wheels 2016 Walmart Exclusive Red BMW M1 | hot wheels bmw | hot wheels bmw |

#### ambiguous_variant

| Case | Expected keyword | Deterministic keyword | Full multimodal keyword |
|---|---|---|---|
| `ui-scan-286fe179-42b8-4120-806d-3b691ef63bab` | 2003 Hot Wheels #17 First Editions  SWITCHBACK Orange | hot wheels short 2000 hw switchback orange no | hot wheels short card 2000 hw switchback orange 5/42 |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | Hot Wheels XL Toyota Supra Greddy 1:43 | hot wheels 82 toyota supra premium world tour | hot wheels 82 toyota supra premium world tour |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | hot wheels 2015 hw off road subaru brat die cast | hot wheels 2015 hw off-road subaru brat tan #123/250 |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | hot wheels custom 01 acura integra gsr | hot wheels custom '01 acura integra gsr |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | Hot Wheels Alien Space Series | hot wheels 1996 1998 alien 390 729 on b138 | hot wheels alien 1996 1998 collector 390 729 |

#### year_mismatch

| Case | Expected keyword | Deterministic keyword | Full multimodal keyword |
|---|---|---|---|
| `ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29` | Hot Wheels 2024 Premium Boulevard De Tomaso Pantera Gruppo 4 | 1977 miniauto | 1977 miniauto |
| `ui-scan-ce94c79c-216a-4704-974f-46c19d5a273a` | Auto World Speedway 2020 Ford F-150 Lariat red | hot wheels cool classics 29 ford pickup it has a spectrafrost finish and is | hot wheels cool classics '29 ford pickup spectrafrost |
| `ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa` | M2 Machine Target Exclusive 1956 Ford F-100 Truck | set of 2023 m2 machines 64 die cast | 2023 m2 machines ground pounders 1:64 set of 6 storage sleeve |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | m2 machines vw bus | m2 machines coca cola 1959 volkswagen microbus deluxe |
| `ui-scan-5b5d7152-42ea-42cf-bbaf-360395bc8da2` | Hot Wheels 2016 Walmart Exclusive Red BMW M1 | hot wheels bmw | hot wheels bmw |

#### color_variant_mismatch

| Case | Expected keyword | Deterministic keyword | Full multimodal keyword |
|---|---|---|---|
| `ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29` | Hot Wheels 2024 Premium Boulevard De Tomaso Pantera Gruppo 4 | 1977 miniauto | 1977 miniauto |
| `ui-scan-5b5d7152-42ea-42cf-bbaf-360395bc8da2` | Hot Wheels 2016 Walmart Exclusive Red BMW M1 | hot wheels bmw | hot wheels bmw |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | hot wheels 2015 hw off road subaru brat die cast | hot wheels 2015 hw off-road subaru brat tan #123/250 |
| `ui-scan-d9599078-3553-4c43-8025-d9e3b09a8ef5` | Hot Wheels Pink Black Widow '83 Chevy Silverado | 2026 hot wheels 83 chevy silverado un spun with real riders wheels | 2026 hot wheels '83 chevy silverado un-spun real riders wheels |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | hot wheels custom 01 acura integra gsr | hot wheels custom '01 acura integra gsr |

#### casting_token_loss

| Case | Expected keyword | Deterministic keyword | Full multimodal keyword |
|---|---|---|---|
| `ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29` | Hot Wheels 2024 Premium Boulevard De Tomaso Pantera Gruppo 4 | 1977 miniauto | 1977 miniauto |
| `ui-scan-ce94c79c-216a-4704-974f-46c19d5a273a` | Auto World Speedway 2020 Ford F-150 Lariat red | hot wheels cool classics 29 ford pickup it has a spectrafrost finish and is | hot wheels cool classics '29 ford pickup spectrafrost |
| `ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa` | M2 Machine Target Exclusive 1956 Ford F-100 Truck | set of 2023 m2 machines 64 die cast | 2023 m2 machines ground pounders 1:64 set of 6 storage sleeve |
| `ui-scan-82b18902-b4d1-43da-8e78-74c928038c8c` | Hot Wheels BMW M3 GT2 Neon Speeders |  |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | m2 machines vw bus | m2 machines coca cola 1959 volkswagen microbus deluxe |

#### sold_zero_result

| Case | Expected keyword | Deterministic keyword | Full multimodal keyword |
|---|---|---|---|
| `ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29` | Hot Wheels 2024 Premium Boulevard De Tomaso Pantera Gruppo 4 | 1977 miniauto | 1977 miniauto |
| `ui-scan-ce94c79c-216a-4704-974f-46c19d5a273a` | Auto World Speedway 2020 Ford F-150 Lariat red | hot wheels cool classics 29 ford pickup it has a spectrafrost finish and is | hot wheels cool classics '29 ford pickup spectrafrost |
| `ui-scan-82b18902-b4d1-43da-8e78-74c928038c8c` | Hot Wheels BMW M3 GT2 Neon Speeders |  |  |
| `ui-scan-5b5d7152-42ea-42cf-bbaf-360395bc8da2` | Hot Wheels 2016 Walmart Exclusive Red BMW M1 | hot wheels bmw | hot wheels bmw |
| `ui-scan-d9599078-3553-4c43-8025-d9e3b09a8ef5` | Hot Wheels Pink Black Widow '83 Chevy Silverado | 2026 hot wheels 83 chevy silverado un spun with real riders wheels | 2026 hot wheels '83 chevy silverado un-spun real riders wheels |

#### lot_or_multipack

| Case | Expected keyword | Deterministic keyword | Full multimodal keyword |
|---|---|---|---|
| `ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa` | M2 Machine Target Exclusive 1956 Ford F-100 Truck | set of 2023 m2 machines 64 die cast | 2023 m2 machines ground pounders 1:64 set of 6 storage sleeve |
| `ui-scan-0446b222-7094-400e-91d1-8a24faa4af26` | Hot Wheels Car Culture Mercedes-Benz Sprinter Deutschland Design Premium | hot wheels die cast premium set deutschland design set inc porsche audi mercedes | hot wheels premium deutschland design set porsche audi mercedes |
| `ui-scan-224c0224-cd7a-4314-ad17-91187de0dbb7` | Hot Wheels Classics #27 1969 Pontiac GTO | 2005 hot wheels classics 1967 pontiac gto of green red purple | hot wheels 69 pontiac gto chrome silver |
| `ui-scan-ddf97277-6bd6-4855-b415-3ee0dca21712` | Hot Wheels Fast & Furious Honda Civic EG Yellow Diecast | hot wheels rare car gift | hot wheels honda civic eg fast & furious 4/5 |
| `ui-scan-27e506f5-3603-4e8b-8b60-d1f43596e3b4` | Hot Wheels  '83 Chevy Silverado baby blue | 2025 hot wheels case h 83 chevy silverado hw hot | 2025 hot wheels mainline case h '83 chevy silverado hw hot trucks |

#### all_candidates_wrong

| Case | Expected keyword | Deterministic keyword | Full multimodal keyword |
|---|---|---|---|
| `ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa` | M2 Machine Target Exclusive 1956 Ford F-100 Truck | set of 2023 m2 machines 64 die cast | 2023 m2 machines ground pounders 1:64 set of 6 storage sleeve |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | m2 machines vw bus | m2 machines coca cola 1959 volkswagen microbus deluxe |
| `ui-scan-5b5d7152-42ea-42cf-bbaf-360395bc8da2` | Hot Wheels 2016 Walmart Exclusive Red BMW M1 | hot wheels bmw | hot wheels bmw |
| `ui-scan-224c0224-cd7a-4314-ad17-91187de0dbb7` | Hot Wheels Classics #27 1969 Pontiac GTO | 2005 hot wheels classics 1967 pontiac gto of green red purple | hot wheels 69 pontiac gto chrome silver |
| `ui-scan-27e506f5-3603-4e8b-8b60-d1f43596e3b4` | Hot Wheels  '83 Chevy Silverado baby blue | 2025 hot wheels case h 83 chevy silverado hw hot | 2025 hot wheels mainline case h '83 chevy silverado hw hot trucks |


## Review priority buckets

### multimodal_improved_candidate_or_keyword

- Cases: 8

| Priority | Case | Expected keyword | Selected keyword | Reason |
|---:|---|---|---|---|
| 22 | `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | m2 machines coca cola 1959 volkswagen microbus deluxe | Full multimodal improved casting hit, exact keyword, or token recall. |
| 6 | `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | Hot Wheels '70 Chevelle SS Wagon blue | hot wheels 70 chevelle ss wagon | Full multimodal improved casting hit, exact keyword, or token recall. |
| 6 | `ui-scan-ddf97277-6bd6-4855-b415-3ee0dca21712` | Hot Wheels Fast & Furious Honda Civic EG Yellow Diecast | hot wheels honda civic eg fast & furious 4/5 | Full multimodal improved casting hit, exact keyword, or token recall. |
| 4 | `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case | 2026 hot wheels nissan skyline gtr (bnr34) k case | Full multimodal improved casting hit, exact keyword, or token recall. |
| 4 | `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | Hot Wheels Porsche 911 Carrera RS 2.7 Red | hot wheels htd08 2024 factory fresh 4/10 porsche 911 carrera rs 2.7 46/250 red | Full multimodal improved casting hit, exact keyword, or token recall. |
| 3 | `ui-scan-1e00982c-797d-4c03-9150-84699497048f` | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | 2025 hot wheels silver series toyota off-road truck toyota series 5/5 jcb75 | Full multimodal improved casting hit, exact keyword, or token recall. |
| 3 | `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | hot wheels 2015 hw workshop '67 chevy c10 green exclusive #208/250 | Full multimodal improved casting hit, exact keyword, or token recall. |
| 1 | `ui-scan-74fcf754-8777-4592-86cc-5d86c0e5e219` | Hot Wheels 2000 First Editions Surf Crate | hot wheels 2000 first editions surf crate | Full multimodal improved casting hit, exact keyword, or token recall. |

### multimodal_regression_risk

- Cases: 0

| Priority | Case | Expected keyword | Selected keyword | Reason |
|---:|---|---|---|---|

### identity_ai_improved_keyword

- Cases: 6

| Priority | Case | Expected keyword | Selected keyword | Reason |
|---:|---|---|---|---|
| 9 | `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | Hot Wheels '70 Chevelle SS Wagon blue | hot wheels chevrolet chevelle ss 1970 wagon | Identity AI improved exact keyword or critical-token recall. |
| 6 | `ui-scan-ddf97277-6bd6-4855-b415-3ee0dca21712` | Hot Wheels Fast & Furious Honda Civic EG Yellow Diecast | hot wheels honda civic eg fast & furious 4/5 | Identity AI improved exact keyword or critical-token recall. |
| 2 | `ui-scan-1e00982c-797d-4c03-9150-84699497048f` | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | 2025 hot wheels silver series toyota off-road truck toyota series 5/5 jcb75 | Identity AI improved exact keyword or critical-token recall. |
| 2 | `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case | 2026 hot wheels nissan skyline gtr (bnr34) k case | Identity AI improved exact keyword or critical-token recall. |
| 2 | `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | Hot Wheels Porsche 911 Carrera RS 2.7 Red | hot wheels htd08 2024 factory fresh 4/10 porsche 911 carrera rs 2.7 46/250 red | Identity AI improved exact keyword or critical-token recall. |
| 2 | `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | hot wheels 2015 hw workshop '67 chevy c10 green exclusive #208/250 | Identity AI improved exact keyword or critical-token recall. |

### identity_ai_noop

- Cases: 17

| Priority | Case | Expected keyword | Selected keyword | Reason |
|---:|---|---|---|---|
| 27 | `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | m2 machines vw bus | Identity AI produced the same candidate/keyword as deterministic. |
| 27 | `ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29` | Hot Wheels 2024 Premium Boulevard De Tomaso Pantera Gruppo 4 | 1977 miniauto | Identity AI produced the same candidate/keyword as deterministic. |
| 21 | `ui-scan-82b18902-b4d1-43da-8e78-74c928038c8c` | Hot Wheels BMW M3 GT2 Neon Speeders |  | Identity AI produced the same candidate/keyword as deterministic. |
| 17 | `ui-scan-5b5d7152-42ea-42cf-bbaf-360395bc8da2` | Hot Wheels 2016 Walmart Exclusive Red BMW M1 | hot wheels bmw | Identity AI produced the same candidate/keyword as deterministic. |
| 11 | `ui-scan-d9b54952-3f3a-42c9-bb34-23169d09b333` | Hot Wheels '96 Nissan 180SX Type X Blue HW Race Team | 2017 hot wheels hw race team 96 nissan 180sx | Identity AI produced the same candidate/keyword as deterministic. |
| 10 | `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | Hot Wheels XL Toyota Supra Greddy 1:43 | hot wheels 82 toyota supra premium world tour | Identity AI produced the same candidate/keyword as deterministic. |
| 9 | `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | Hot Wheels RLC 1997 Toyota Supra HKS | hot wheels 1997 toyota supra hot tunerz | Identity AI produced the same candidate/keyword as deterministic. |
| 6 | `ui-scan-effa5c4f-99e2-4f59-b980-78eaefebb84e` | Hot Wheels  '83 Chevy Silverado black | hot wheels 2025 83 chevy silverado | Identity AI produced the same candidate/keyword as deterministic. |
| 4 | `ui-scan-251763c1-7fca-4ca2-a02d-1aedf699f4e6` | Hot Wheels Optimus Prime HW Screen Time | 2025 hot wheels hw screen time transformers optimus prime f case | Identity AI produced the same candidate/keyword as deterministic. |
| 4 | `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | Hot Wheels '20 Toyota Tacoma Baja Blazers | hot wheels 207 20 toyota tacoma baja | Identity AI produced the same candidate/keyword as deterministic. |
| 4 | `ui-scan-52ba4511-fa35-4e75-b2ab-4f35db27610a` | 2020 Hot Wheels Disney  The Muppets Animal Ground FX | 2020 hot wheels the muppets animal ground fx | Identity AI produced the same candidate/keyword as deterministic. |
| 4 | `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | Hot Wheels '62 Corvette Gasser Red | hot wheels 62 corvette gasser | Identity AI produced the same candidate/keyword as deterministic. |
| 4 | `ui-scan-7ef3db2a-7d0a-4edb-a7b7-a7da74ac0aee` | Hot Wheels Car Culture Deutschland Design 1994 AMG-Mercedes C-Class DTM | hot wheels 1994 amg mercedes c class dtm touring car deutschland design | Identity AI produced the same candidate/keyword as deterministic. |
| 4 | `ui-scan-c515cf2a-a3fe-45f5-9eb6-439b4cc1f4ce` | matchbox 2025 2023 bmw m2 | matchbox 2025 2023 bmw m2 | Identity AI produced the same candidate/keyword as deterministic. |
| 2 | `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | Hot Wheels the hot Ones Nissan Skyline RS | hot wheels the hot ones nissan skyline rs | Identity AI produced the same candidate/keyword as deterministic. |
| 2 | `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | 2025 hot wheels subaru brz walmart exclusive zamac | Identity AI produced the same candidate/keyword as deterministic. |
| 2 | `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | M2 Machines Planters 1954 Studebaker 3R Truck | planters 1954 studebaker 3r truck by m2 machines | Identity AI produced the same candidate/keyword as deterministic. |

### deterministic_too_generic

- Cases: 18

| Priority | Case | Expected keyword | Selected keyword | Reason |
|---:|---|---|---|---|
| 27 | `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | m2 machines vw bus | Deterministic keyword is very short or misses at least three expected tokens. |
| 27 | `ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29` | Hot Wheels 2024 Premium Boulevard De Tomaso Pantera Gruppo 4 | 1977 miniauto | Deterministic keyword is very short or misses at least three expected tokens. |
| 23 | `ui-scan-ce94c79c-216a-4704-974f-46c19d5a273a` | Auto World Speedway 2020 Ford F-150 Lariat red | hot wheels cool classics 29 ford pickup it has a spectrafrost finish and is | Deterministic keyword is very short or misses at least three expected tokens. |
| 21 | `ui-scan-82b18902-b4d1-43da-8e78-74c928038c8c` | Hot Wheels BMW M3 GT2 Neon Speeders |  | Deterministic keyword is very short or misses at least three expected tokens. |
| 21 | `ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa` | M2 Machine Target Exclusive 1956 Ford F-100 Truck | set of 2023 m2 machines 64 die cast | Deterministic keyword is very short or misses at least three expected tokens. |
| 17 | `ui-scan-5b5d7152-42ea-42cf-bbaf-360395bc8da2` | Hot Wheels 2016 Walmart Exclusive Red BMW M1 | hot wheels bmw | Deterministic keyword is very short or misses at least three expected tokens. |
| 16 | `ui-scan-ddf97277-6bd6-4855-b415-3ee0dca21712` | Hot Wheels Fast & Furious Honda Civic EG Yellow Diecast | hot wheels rare car gift | Deterministic keyword is very short or misses at least three expected tokens. |
| 15 | `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | Hot Wheels '70 Chevelle SS Wagon blue | hot wheels | Deterministic keyword is very short or misses at least three expected tokens. |
| 13 | `ui-scan-0446b222-7094-400e-91d1-8a24faa4af26` | Hot Wheels Car Culture Mercedes-Benz Sprinter Deutschland Design Premium | hot wheels die cast premium set deutschland design set inc porsche audi mercedes | Deterministic keyword is very short or misses at least three expected tokens. |
| 13 | `ui-scan-d9599078-3553-4c43-8025-d9e3b09a8ef5` | Hot Wheels Pink Black Widow '83 Chevy Silverado | 2026 hot wheels 83 chevy silverado un spun with real riders wheels | Deterministic keyword is very short or misses at least three expected tokens. |
| 11 | `ui-scan-d9b54952-3f3a-42c9-bb34-23169d09b333` | Hot Wheels '96 Nissan 180SX Type X Blue HW Race Team | 2017 hot wheels hw race team 96 nissan 180sx | Deterministic keyword is very short or misses at least three expected tokens. |
| 10 | `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | hot wheels 2015 hw off road subaru brat die cast | Deterministic keyword is very short or misses at least three expected tokens. |
| 10 | `ui-scan-286fe179-42b8-4120-806d-3b691ef63bab` | 2003 Hot Wheels #17 First Editions  SWITCHBACK Orange | hot wheels short 2000 hw switchback orange no | Deterministic keyword is very short or misses at least three expected tokens. |
| 10 | `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | Hot Wheels XL Toyota Supra Greddy 1:43 | hot wheels 82 toyota supra premium world tour | Deterministic keyword is very short or misses at least three expected tokens. |
| 10 | `ui-scan-f2c97ce7-17d1-400b-9b4c-fecd1e8ae891` | 2024 Hot Wheels Premium Car Culture 2-Pack Ford Bronco R & ’17 Ford F-150 Raptor | hot wheels premium pack ford bronco r 17 ford f 150 raptor | Deterministic keyword is very short or misses at least three expected tokens. |
| 8 | `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | hot wheels premium car culture world tour alfa romeo gtv6 | Deterministic keyword is very short or misses at least three expected tokens. |
| 8 | `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | hot wheels custom 01 acura integra gsr | Deterministic keyword is very short or misses at least three expected tokens. |
| 6 | `ui-scan-74fcf754-8777-4592-86cc-5d86c0e5e219` | Hot Wheels 2000 First Editions Surf Crate | 1999 hot wheels surf crate hot rod etsy | Deterministic keyword is very short or misses at least three expected tokens. |

### variant_tokens_missing

- Cases: 30

| Priority | Case | Expected keyword | Selected keyword | Reason |
|---:|---|---|---|---|
| 27 | `ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29` | Hot Wheels 2024 Premium Boulevard De Tomaso Pantera Gruppo 4 | 1977 miniauto | Full multimodal keyword misses human-labeled variant tokens. |
| 23 | `ui-scan-ce94c79c-216a-4704-974f-46c19d5a273a` | Auto World Speedway 2020 Ford F-150 Lariat red | hot wheels cool classics '29 ford pickup spectrafrost | Full multimodal keyword misses human-labeled variant tokens. |
| 22 | `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | m2 machines coca cola 1959 volkswagen microbus deluxe | Full multimodal keyword misses human-labeled variant tokens. |
| 21 | `ui-scan-82b18902-b4d1-43da-8e78-74c928038c8c` | Hot Wheels BMW M3 GT2 Neon Speeders |  | Full multimodal keyword misses human-labeled variant tokens. |
| 21 | `ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa` | M2 Machine Target Exclusive 1956 Ford F-100 Truck | 2023 m2 machines ground pounders 1:64 set of 6 storage sleeve | Full multimodal keyword misses human-labeled variant tokens. |
| 17 | `ui-scan-5b5d7152-42ea-42cf-bbaf-360395bc8da2` | Hot Wheels 2016 Walmart Exclusive Red BMW M1 | hot wheels bmw | Full multimodal keyword misses human-labeled variant tokens. |
| 13 | `ui-scan-224c0224-cd7a-4314-ad17-91187de0dbb7` | Hot Wheels Classics #27 1969 Pontiac GTO | hot wheels 69 pontiac gto chrome silver | Full multimodal keyword misses human-labeled variant tokens. |
| 13 | `ui-scan-d9599078-3553-4c43-8025-d9e3b09a8ef5` | Hot Wheels Pink Black Widow '83 Chevy Silverado | 2026 hot wheels '83 chevy silverado un-spun real riders wheels | Full multimodal keyword misses human-labeled variant tokens. |
| 13 | `ui-scan-d9b54952-3f3a-42c9-bb34-23169d09b333` | Hot Wheels '96 Nissan 180SX Type X Blue HW Race Team | 2017 hot wheels hw race team 96 nissan 180sx | Full multimodal keyword misses human-labeled variant tokens. |
| 12 | `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | hot wheels 2015 hw off-road subaru brat tan #123/250 | Full multimodal keyword misses human-labeled variant tokens. |
| 12 | `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | Hot Wheels XL Toyota Supra Greddy 1:43 | hot wheels 82 toyota supra premium world tour | Full multimodal keyword misses human-labeled variant tokens. |
| 11 | `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | Hot Wheels RLC 1997 Toyota Supra HKS | hot wheels 1997 toyota supra hot tunerz | Full multimodal keyword misses human-labeled variant tokens. |
| 9 | `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | hot wheels custom '01 acura integra gsr | Full multimodal keyword misses human-labeled variant tokens. |
| 8 | `ui-scan-27e506f5-3603-4e8b-8b60-d1f43596e3b4` | Hot Wheels  '83 Chevy Silverado baby blue | 2025 hot wheels mainline case h '83 chevy silverado hw hot trucks | Full multimodal keyword misses human-labeled variant tokens. |
| 8 | `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | Hot Wheels Range Rover Velar HW Turbo | 2019 hot wheels range rover velar factory fresh 4/10 #237/250 | Full multimodal keyword misses human-labeled variant tokens. |
| 7 | `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | 2025 hot wheels hw celebration racers 5/10 hw treasure hunt birthday burner | Full multimodal keyword misses human-labeled variant tokens. |
| 6 | `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | 2024 hot wheels nissan skyline rs kdr30 hw j-imports short card 44/250 1/10 | Full multimodal keyword misses human-labeled variant tokens. |
| 6 | `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | Hot Wheels '20 Toyota Tacoma Baja Blazers | hot wheels 207 20 toyota tacoma baja | Full multimodal keyword misses human-labeled variant tokens. |
| 6 | `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | hot wheels premium car culture world tour alfa romeo gtv6 3.0 | Full multimodal keyword misses human-labeled variant tokens. |
| 6 | `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | Hot Wheels '62 Corvette Gasser Red | hot wheels 62 corvette gasser | Full multimodal keyword misses human-labeled variant tokens. |

### high_latency_multimodal

- Cases: 25

| Priority | Case | Expected keyword | Selected keyword | Reason |
|---:|---|---|---|---|
| 22 | `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | m2 machines coca cola 1959 volkswagen microbus deluxe | Full multimodal latency is at or above 8 seconds. |
| 13 | `ui-scan-224c0224-cd7a-4314-ad17-91187de0dbb7` | Hot Wheels Classics #27 1969 Pontiac GTO | hot wheels 69 pontiac gto chrome silver | Full multimodal latency is at or above 8 seconds. |
| 13 | `ui-scan-d9b54952-3f3a-42c9-bb34-23169d09b333` | Hot Wheels '96 Nissan 180SX Type X Blue HW Race Team | 2017 hot wheels hw race team 96 nissan 180sx | Full multimodal latency is at or above 8 seconds. |
| 12 | `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | hot wheels 2015 hw off-road subaru brat tan #123/250 | Full multimodal latency is at or above 8 seconds. |
| 12 | `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | Hot Wheels XL Toyota Supra Greddy 1:43 | hot wheels 82 toyota supra premium world tour | Full multimodal latency is at or above 8 seconds. |
| 11 | `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | Hot Wheels RLC 1997 Toyota Supra HKS | hot wheels 1997 toyota supra hot tunerz | Full multimodal latency is at or above 8 seconds. |
| 8 | `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | Hot Wheels Range Rover Velar HW Turbo | 2019 hot wheels range rover velar factory fresh 4/10 #237/250 | Full multimodal latency is at or above 8 seconds. |
| 8 | `ui-scan-f2c97ce7-17d1-400b-9b4c-fecd1e8ae891` | 2024 Hot Wheels Premium Car Culture 2-Pack Ford Bronco R & ’17 Ford F-150 Raptor | hot wheels premium 2-pack 2024 ford bronco r '17 ford f-150 raptor | Full multimodal latency is at or above 8 seconds. |
| 7 | `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | hot wheels car culture power trip 4/5 '18 dodge challenger srt demon #4 | Full multimodal latency is at or above 8 seconds. |
| 6 | `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | 2024 hot wheels nissan skyline rs kdr30 hw j-imports short card 44/250 1/10 | Full multimodal latency is at or above 8 seconds. |
| 6 | `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | Hot Wheels '20 Toyota Tacoma Baja Blazers | hot wheels 207 20 toyota tacoma baja | Full multimodal latency is at or above 8 seconds. |
| 6 | `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | hot wheels premium car culture world tour alfa romeo gtv6 3.0 | Full multimodal latency is at or above 8 seconds. |
| 6 | `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | Hot Wheels '62 Corvette Gasser Red | hot wheels 62 corvette gasser | Full multimodal latency is at or above 8 seconds. |
| 6 | `ui-scan-7ef3db2a-7d0a-4edb-a7b7-a7da74ac0aee` | Hot Wheels Car Culture Deutschland Design 1994 AMG-Mercedes C-Class DTM | hot wheels 1994 amg mercedes c class dtm touring car deutschland design | Full multimodal latency is at or above 8 seconds. |
| 6 | `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | hot wheels '19 chevy silverado trail boss lt red hot trucks 299/365 | Full multimodal latency is at or above 8 seconds. |
| 6 | `ui-scan-b2eb568c-75f1-4043-a381-47ff3becd275` | Hot Wheels -83 Chevy Silverado Blue | 2024 hot wheels '83 chevy silverado then and now 9/10 #249 htc73 | Full multimodal latency is at or above 8 seconds. |
| 6 | `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | Hot Wheels '70 Chevelle SS Wagon blue | hot wheels 70 chevelle ss wagon | Full multimodal latency is at or above 8 seconds. |
| 5 | `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | 2015 hot wheels '55 chevy bel air gasser #207 orange flame heat fleet | Full multimodal latency is at or above 8 seconds. |
| 5 | `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | 2024 hot wheels 90s street scene nissan 300zx twin turbo 3/5 | Full multimodal latency is at or above 8 seconds. |
| 4 | `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | Hot Wheels the hot Ones Nissan Skyline RS | hot wheels the hot ones nissan skyline rs | Full multimodal latency is at or above 8 seconds. |

### cases_without_pricing_evidence

- Cases: 9

| Priority | Case | Expected keyword | Selected keyword | Reason |
|---:|---|---|---|---|
| 27 | `ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29` | Hot Wheels 2024 Premium Boulevard De Tomaso Pantera Gruppo 4 | 1977 miniauto | Case has no active or sold evidence rows. |
| 23 | `ui-scan-ce94c79c-216a-4704-974f-46c19d5a273a` | Auto World Speedway 2020 Ford F-150 Lariat red | hot wheels cool classics 29 ford pickup it has a spectrafrost finish and is | Case has no active or sold evidence rows. |
| 21 | `ui-scan-82b18902-b4d1-43da-8e78-74c928038c8c` | Hot Wheels BMW M3 GT2 Neon Speeders |  | Case has no active or sold evidence rows. |
| 17 | `ui-scan-5b5d7152-42ea-42cf-bbaf-360395bc8da2` | Hot Wheels 2016 Walmart Exclusive Red BMW M1 | hot wheels bmw | Case has no active or sold evidence rows. |
| 13 | `ui-scan-d9599078-3553-4c43-8025-d9e3b09a8ef5` | Hot Wheels Pink Black Widow '83 Chevy Silverado | 2026 hot wheels 83 chevy silverado un spun with real riders wheels | Case has no active or sold evidence rows. |
| 8 | `ui-scan-27e506f5-3603-4e8b-8b60-d1f43596e3b4` | Hot Wheels  '83 Chevy Silverado baby blue | 2025 hot wheels case h 83 chevy silverado hw hot | Case has no active or sold evidence rows. |
| 6 | `ui-scan-effa5c4f-99e2-4f59-b980-78eaefebb84e` | Hot Wheels  '83 Chevy Silverado black | hot wheels 2025 83 chevy silverado | Case has no active or sold evidence rows. |
| 4 | `ui-scan-251763c1-7fca-4ca2-a02d-1aedf699f4e6` | Hot Wheels Optimus Prime HW Screen Time | 2025 hot wheels hw screen time transformers optimus prime f case | Case has no active or sold evidence rows. |
| 4 | `ui-scan-c515cf2a-a3fe-45f5-9eb6-439b4cc1f4ce` | matchbox 2025 2023 bmw m2 | matchbox 2025 2023 bmw m2 | Case has no active or sold evidence rows. |


## Case-level failure highlights

| Case | Expected keyword | Deterministic keyword | Identity AI keyword | Full multimodal keyword |
|---|---|---|---|---|
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | Hot Wheels '70 Chevelle SS Wagon blue | hot wheels | hot wheels chevrolet chevelle ss 1970 wagon | hot wheels 70 chevelle ss wagon |
| `ui-scan-c515cf2a-a3fe-45f5-9eb6-439b4cc1f4ce` | matchbox 2025 2023 bmw m2 | matchbox 2025 2023 bmw m2 | matchbox 2025 2023 bmw m2 | matchbox 2025 2023 bmw m2 |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | 2025 hot wheels hw celebration racers hw treasure hunt birthday burner | 2025 hot wheels hw celebration racers 5/10 hw treasure hunt birthday burner | 2025 hot wheels hw celebration racers 5/10 hw treasure hunt birthday burner |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | Hot Wheels Alien Space Series | hot wheels 1996 1998 alien 390 729 on b138 | hot wheels alien 1996 1998 collector 390 729 | hot wheels alien 1996 1998 collector 390 729 |
| `ui-scan-74fcf754-8777-4592-86cc-5d86c0e5e219` | Hot Wheels 2000 First Editions Surf Crate | 1999 hot wheels surf crate hot rod etsy | 1999 hot wheels surf crate hot rod | hot wheels 2000 first editions surf crate |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | Hot Wheels '62 Corvette Gasser Red | hot wheels 62 corvette gasser | hot wheels 62 corvette gasser | hot wheels 62 corvette gasser |
| `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case | 2026 hot wheels nissan skyline gtr k case plastic protector | 2026 hot wheels nissan skyline gtr (bnr34) k case | 2026 hot wheels nissan skyline gtr (bnr34) k case |
| `ui-scan-ce94c79c-216a-4704-974f-46c19d5a273a` | Auto World Speedway 2020 Ford F-150 Lariat red | hot wheels cool classics 29 ford pickup it has a spectrafrost finish and is | hot wheels cool classics '29 ford pickup spectrafrost | hot wheels cool classics '29 ford pickup spectrafrost |
| `ui-scan-52ba4511-fa35-4e75-b2ab-4f35db27610a` | 2020 Hot Wheels Disney  The Muppets Animal Ground FX | 2020 hot wheels the muppets animal ground fx | 2020 hot wheels the muppets animal ground fx | 2020 hot wheels the muppets animal ground fx |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | 2015 hot wheels 55 chevy bel air gasser 207 orange flame heat fleet factory | 2015 hot wheels '55 chevy bel air gasser #207 orange flame heat fleet | 2015 hot wheels '55 chevy bel air gasser #207 orange flame heat fleet |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | Hot Wheels 2012 ANGRY BIRDS MINION PIG | 2012 hot wheels angry birds minion pig hw 35 1st release model nice vhtf | 2012 hot wheels angry birds minion pig hw #35 1st release | 2012 hot wheels angry birds minion pig hw #35 1st release |
| `ui-scan-ecfcacca-7507-4700-828c-4177e41c3719` | 2026 Hot Wheels Silver Series Pantone  Blue Nissan Fairlady Z | 2026 hot wheels silver nissan fairlady z pantone 533 | 2026 hot wheels silver series nissan fairlady z pantone 533 1/6 | 2026 hot wheels silver series nissan fairlady z pantone 533 1/6 |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | 2025 hot wheels treasure hunt nissan leaf nismo rc 02 ev | 2025 hot wheels treasure hunt nissan leaf nismo rc_02 ev | 2025 hot wheels treasure hunt nissan leaf nismo rc_02 ev |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | Hot Wheels Porsche 911 Carrera RS 2.7 Red | hot wheels htd08 2024 factory fresh porsche 911 carrera rs red | hot wheels htd08 2024 factory fresh 4/10 porsche 911 carrera rs 2.7 46/250 red | hot wheels htd08 2024 factory fresh 4/10 porsche 911 carrera rs 2.7 46/250 red |
| `ui-scan-82b18902-b4d1-43da-8e78-74c928038c8c` | Hot Wheels BMW M3 GT2 Neon Speeders |  |  |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | hot wheels 2015 hw workshop 67 chevy c10 exclusive | hot wheels 2015 hw workshop '67 chevy c10 green exclusive #208/250 | hot wheels 2015 hw workshop '67 chevy c10 green exclusive #208/250 |
| `ui-scan-b2eb568c-75f1-4043-a381-47ff3becd275` | Hot Wheels -83 Chevy Silverado Blue | 2024 hot wheels 83 chevy silverado then and now 249 extreme | 2024 hot wheels '83 chevy silverado then and now 9/10 #249 htc73 | 2024 hot wheels '83 chevy silverado then and now 9/10 #249 htc73 |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | hot wheels 2015 hw off road subaru brat die cast | hot wheels 2015 hw off-road subaru brat tan #123/250 | hot wheels 2015 hw off-road subaru brat tan #123/250 |
| `ui-scan-65ac2a0e-76fd-4f0d-8812-5c31d8891186` | Hot Wheels Red Edition Ford Escort RS2000 | hot wheels 2023 target red edition ford escort rs2000 read | hot wheels 2023 target red edition ford escort rs2000 | hot wheels 2023 target red edition ford escort rs2000 |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | hot wheels 19 chevy silverado trail boss lt hot | hot wheels '19 chevy silverado trail boss lt red hot trucks 299/365 | hot wheels '19 chevy silverado trail boss lt red hot trucks 299/365 |
| `ui-scan-ddf97277-6bd6-4855-b415-3ee0dca21712` | Hot Wheels Fast & Furious Honda Civic EG Yellow Diecast | hot wheels rare car gift | hot wheels honda civic eg fast & furious 4/5 | hot wheels honda civic eg fast & furious 4/5 |
| `ui-scan-1e00982c-797d-4c03-9150-84699497048f` | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | 2025 hot wheels silver toyota off road truck toyota jcb75 | 2025 hot wheels silver series toyota off-road truck toyota series 5/5 jcb75 | 2025 hot wheels silver series toyota off-road truck toyota series 5/5 jcb75 |
| `ui-scan-d9b54952-3f3a-42c9-bb34-23169d09b333` | Hot Wheels '96 Nissan 180SX Type X Blue HW Race Team | 2017 hot wheels hw race team 96 nissan 180sx | 2017 hot wheels hw race team 96 nissan 180sx | 2017 hot wheels hw race team 96 nissan 180sx |
| `ui-scan-b74f75ef-7a03-4e03-ac75-9d0d74c8b919` | Hot Wheels 2000 Chevy Nomad Orange | hot wheels 2000 chevy nomad orange 196 nib | hot wheels 2000 chevy nomad orange 196 | hot wheels 2000 chevy nomad orange 196 |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | Hot Wheels RLC 1997 Toyota Supra HKS | hot wheels 1997 toyota supra hot tunerz | hot wheels 1997 toyota supra hot tunerz | hot wheels 1997 toyota supra hot tunerz |
| `ui-scan-286fe179-42b8-4120-806d-3b691ef63bab` | 2003 Hot Wheels #17 First Editions  SWITCHBACK Orange | hot wheels short 2000 hw switchback orange no | hot wheels short card 2000 hw switchback orange 5/42 | hot wheels short card 2000 hw switchback orange 5/42 |
| `ui-scan-224c0224-cd7a-4314-ad17-91187de0dbb7` | Hot Wheels Classics #27 1969 Pontiac GTO | 2005 hot wheels classics 1967 pontiac gto of green red purple | 2005 hot wheels classics series 2 1967 pontiac gto green red purple | hot wheels 69 pontiac gto chrome silver |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | hot wheels knight rider k i t super pursuit mode | hot wheels knight rider k.i.t.t. super pursuit mode | hot wheels knight rider k.i.t.t. super pursuit mode |
| `ui-scan-5b5d7152-42ea-42cf-bbaf-360395bc8da2` | Hot Wheels 2016 Walmart Exclusive Red BMW M1 | hot wheels bmw | hot wheels bmw | hot wheels bmw |
| `ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa` | M2 Machine Target Exclusive 1956 Ford F-100 Truck | set of 2023 m2 machines 64 die cast | 2023 m2 machines ground pounders 1:64 set of 6 storage sleeve | 2023 m2 machines ground pounders 1:64 set of 6 storage sleeve |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | Hot Wheels XL Toyota Supra Greddy 1:43 | hot wheels 82 toyota supra premium world tour | hot wheels 82 toyota supra premium world tour | hot wheels 82 toyota supra premium world tour |
| `ui-scan-effa5c4f-99e2-4f59-b980-78eaefebb84e` | Hot Wheels  '83 Chevy Silverado black | hot wheels 2025 83 chevy silverado | hot wheels 2025 83 chevy silverado | hot wheels 2025 83 chevy silverado |
| `ui-scan-27e506f5-3603-4e8b-8b60-d1f43596e3b4` | Hot Wheels  '83 Chevy Silverado baby blue | 2025 hot wheels case h 83 chevy silverado hw hot | 2025 hot wheels mainline case h '83 chevy silverado hw hot trucks | 2025 hot wheels mainline case h '83 chevy silverado hw hot trucks |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | 2025 hot wheels subaru brz walmart exclusive zamac | 2025 hot wheels subaru brz walmart exclusive zamac | 2025 hot wheels subaru brz walmart exclusive zamac |
| `ui-scan-251763c1-7fca-4ca2-a02d-1aedf699f4e6` | Hot Wheels Optimus Prime HW Screen Time | 2025 hot wheels hw screen time transformers optimus prime f case | 2025 hot wheels hw screen time transformers optimus prime f case | 2025 hot wheels hw screen time transformers optimus prime f case |
| `ui-scan-d9599078-3553-4c43-8025-d9e3b09a8ef5` | Hot Wheels Pink Black Widow '83 Chevy Silverado | 2026 hot wheels 83 chevy silverado un spun with real riders wheels | 2026 hot wheels '83 chevy silverado un-spun real riders wheels | 2026 hot wheels '83 chevy silverado un-spun real riders wheels |
| `ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29` | Hot Wheels 2024 Premium Boulevard De Tomaso Pantera Gruppo 4 | 1977 miniauto | 1977 miniauto | 1977 miniauto |
| `ui-scan-392e8cb1-5db3-4471-8512-78cee25b2707` | Hot Wheels '65 Dodge Coronet, Car Culture | hot wheels 65 dodge coronet car culture | hot wheels '65 dodge coronet car culture 1/5 | hot wheels '65 dodge coronet car culture 1/5 |
| `ui-scan-0446b222-7094-400e-91d1-8a24faa4af26` | Hot Wheels Car Culture Mercedes-Benz Sprinter Deutschland Design Premium | hot wheels die cast premium set deutschland design set inc porsche audi mercedes | hot wheels premium deutschland design set porsche audi mercedes | hot wheels premium deutschland design set porsche audi mercedes |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | hot wheels car culture power trip 18 dodge challenger srt demon carolinasdiecast | hot wheels car culture power trip 4/5 '18 dodge challenger srt demon #4 | hot wheels car culture power trip 4/5 '18 dodge challenger srt demon #4 |
| `ui-scan-7ef3db2a-7d0a-4edb-a7b7-a7da74ac0aee` | Hot Wheels Car Culture Deutschland Design 1994 AMG-Mercedes C-Class DTM | hot wheels 1994 amg mercedes c class dtm touring car deutschland design | hot wheels 1994 amg mercedes c class dtm touring car deutschland design | hot wheels 1994 amg mercedes c class dtm touring car deutschland design |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | hot wheels premium car culture world tour alfa romeo gtv6 | hot wheels premium car culture world tour alfa romeo gtv6 3.0 | hot wheels premium car culture world tour alfa romeo gtv6 3.0 |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | Hot Wheels '20 Toyota Tacoma Baja Blazers | hot wheels 207 20 toyota tacoma baja | hot wheels 207 20 toyota tacoma baja | hot wheels 207 20 toyota tacoma baja |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | 2024 hot wheels 90s street scene nissan 300zx twin turbo protector | 2024 hot wheels 90s street scene nissan 300zx twin turbo 3/5 | 2024 hot wheels 90s street scene nissan 300zx twin turbo 3/5 |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | Hot Wheels Range Rover Velar HW Turbo | 2019 hot wheels range rover velar factory fresh | 2019 hot wheels range rover velar factory fresh 4/10 #237/250 | 2019 hot wheels range rover velar factory fresh 4/10 #237/250 |
| `ui-scan-f2c97ce7-17d1-400b-9b4c-fecd1e8ae891` | 2024 Hot Wheels Premium Car Culture 2-Pack Ford Bronco R & ’17 Ford F-150 Raptor | hot wheels premium pack ford bronco r 17 ford f 150 raptor | hot wheels premium 2-pack 2024 ford bronco r '17 ford f-150 raptor | hot wheels premium 2-pack 2024 ford bronco r '17 ford f-150 raptor |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | Hot Wheels the hot Ones Nissan Skyline RS | hot wheels the hot ones nissan skyline rs | hot wheels the hot ones nissan skyline rs | hot wheels the hot ones nissan skyline rs |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | m2 machines vw bus | m2 machines vw bus | m2 machines coca cola 1959 volkswagen microbus deluxe |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | M2 Machines Planters 1954 Studebaker 3R Truck | planters 1954 studebaker 3r truck by m2 machines | planters 1954 studebaker 3r truck by m2 machines | planters 1954 studebaker 3r truck by m2 machines |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | 2024 hot wheels nissan skyline rs kdr30 hw j imports short | 2024 hot wheels nissan skyline rs kdr30 hw j-imports short card 44/250 1/10 | 2024 hot wheels nissan skyline rs kdr30 hw j-imports short card 44/250 1/10 |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | hot wheels custom 01 acura integra gsr | hot wheels custom '01 acura integra gsr | hot wheels custom '01 acura integra gsr |
