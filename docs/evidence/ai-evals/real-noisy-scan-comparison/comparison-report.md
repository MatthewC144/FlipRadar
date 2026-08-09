# Real Noisy Scan 4-Mode Comparison

- Dataset: `real-noisy-scans` / `real-noisy-scans-v1`
- Manifest SHA-256: `cc8afd8bbb20c903d866ce272d7598d1eced8708eca0b8c8cf54c8e7298f6488`
- Evaluated identity cases: 101
- Excluded cases: 4
- Evidence metrics: `pending_human_evidence_labels`

This report uses human identity labels only. Evidence precision/recall is intentionally pending until active listing accept/reject labels are reviewed.

## Variant metrics

| Variant | Exact keyword | Search-ready | Casting hit | Critical token recall | Query extra rate | Decision change | P50 ms | P95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| deterministic | 5.9% | 19.8% | 73.3% | 66.0% | 22.9% | 0.0% | 1034 | 2035 |
| identity_ai | 10.9% | 31.7% | 72.3% | 70.5% | 24.3% | 71.3% | 2 | 5 |
| identity_conditional_evidence_ai | 10.9% | 31.7% | 72.3% | 70.5% | 24.3% | 71.3% | 1 | 4043 |
| full_multimodal_verifier | 12.9% | 33.7% | 74.3% | 72.7% | 22.6% | 72.3% | 6463 | 12116 |

## Conditional AI routing policies

| Policy | Route | Search-ready | Exact keyword | Token recall | Avg accumulated ms | P50 ms | P95 ms | Selected variants |
|---|---|---:|---:|---:|---:|---:|---:|---|
| deterministic_only | deterministic | 19.8% | 5.9% | 66.0% | 1080 | 1034 | 2035 | deterministic: 101 |
| deterministic_then_identity_ai | deterministic → identity_ai | 32.7% | 13.9% | 70.7% | 1179 | 1046 | 2053 | deterministic: 20, identity_ai: 81 |
| deterministic_then_identity_ai_then_full_multimodal | deterministic → identity_ai → full_multimodal_verifier | 34.7% | 15.8% | 72.9% | 4613 | 1613 | 13168 | deterministic: 20, identity_ai: 13, full_multimodal_verifier: 68 |

## Failure category triage

| Failure category | Cases | Best variant | Det search-ready | Identity AI search-ready | Full search-ready | Deterministic recall | Identity AI recall | Full multimodal recall | Recommended next action |
|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| series_mismatch | 92 | full_multimodal_verifier | 20.7% | 31.5% | 33.7% | 65.4% | 69.4% | 71.8% | Review identity/query-anchor rules; preserve high-signal year, series, color, premium/mainline, and custom tokens more deliberately. |
| ambiguous_variant | 77 | full_multimodal_verifier | 23.4% | 39.0% | 41.6% | 77.5% | 82.5% | 84.4% | Review identity/query-anchor rules; preserve high-signal year, series, color, premium/mainline, and custom tokens more deliberately. |
| year_mismatch | 58 | full_multimodal_verifier | 19.0% | 31.0% | 34.5% | 62.4% | 66.7% | 70.3% | Review identity/query-anchor rules; preserve high-signal year, series, color, premium/mainline, and custom tokens more deliberately. |
| wrong_casting | 48 | full_multimodal_verifier | 20.8% | 33.3% | 35.4% | 68.3% | 74.8% | 78.5% | Prioritize recognition/candidate acquisition quality; downstream identity cleanup has limited signal when the right casting is absent. |
| mainline_premium_mismatch | 46 | full_multimodal_verifier | 23.9% | 37.0% | 39.1% | 77.6% | 82.8% | 85.1% | Review identity/query-anchor rules; preserve high-signal year, series, color, premium/mainline, and custom tokens more deliberately. |
| color_variant_mismatch | 41 | full_multimodal_verifier | 9.8% | 26.8% | 29.3% | 66.2% | 73.4% | 76.0% | Review identity/query-anchor rules; preserve high-signal year, series, color, premium/mainline, and custom tokens more deliberately. |
| lot_or_multipack | 28 | full_multimodal_verifier | 25.0% | 39.3% | 39.3% | 70.7% | 77.9% | 82.7% | Review representative cases manually before changing runtime rules. |
| sth_th_contamination | 25 | full_multimodal_verifier | 24.0% | 28.0% | 36.0% | 65.6% | 68.0% | 75.6% | Review representative cases manually before changing runtime rules. |
| casting_token_loss | 23 | full_multimodal_verifier | 0.0% | 0.0% | 0.0% | 21.2% | 21.2% | 24.4% | Prioritize recognition/candidate acquisition quality; downstream identity cleanup has limited signal when the right casting is absent. |
| sold_zero_result | 22 | identity_ai | 9.1% | 13.6% | 13.6% | 30.4% | 34.9% | 34.9% | Inspect pricing provider query/evidence filters; identity may be usable but marketplace evidence retrieval or ranking is the limiter. |
| custom_or_modified | 17 | full_multimodal_verifier | 23.5% | 41.2% | 41.2% | 78.3% | 87.4% | 88.3% | Review identity/query-anchor rules; preserve high-signal year, series, color, premium/mainline, and custom tokens more deliberately. |
| all_candidates_wrong | 8 | full_multimodal_verifier | 0.0% | 0.0% | 0.0% | 51.2% | 51.2% | 53.0% | Prioritize recognition/candidate acquisition quality; downstream identity cleanup has limited signal when the right casting is absent. |
| top1_wrong_top3_correct | 8 | full_multimodal_verifier | 0.0% | 0.0% | 0.0% | 32.4% | 32.4% | 39.9% | Prioritize recognition/candidate acquisition quality; downstream identity cleanup has limited signal when the right casting is absent. |
| marketplace_wrapper_pollution | 3 | full_multimodal_verifier | 0.0% | 0.0% | 66.7% | 42.1% | 42.1% | 71.8% | Review identity/query-anchor rules; preserve high-signal year, series, color, premium/mainline, and custom tokens more deliberately. |

### Top representative cases by failure category

#### series_mismatch

| Case | Expected keyword | Deterministic keyword | Full multimodal keyword |
|---|---|---|---|
| `ui-scan-07cca827-b0af-47d0-a76b-aedcb54cc366` | Hot Wheels Retro Racers Shelby Cobra 427 S/C 1:64 Yellow |  |  |
| `ui-scan-c2485278-8936-47f6-91da-684b4f6b0e7a` | Hot Wheels HW Race Day 5/10 Shelby Cobra Daytona Coupe |  |  |
| `ui-scan-e34c1feb-68e7-4240-8293-6cba1bb810c2` | Hot Wheels Faster Than Ever  Ford Shelby GT-500 Super Snake |  |  |
| `ui-scan-310c1867-3a80-4e0a-bd0d-e3f6bdb55837` | Hot Wheels - 2026 Nightspeed 3/10 2018 Honda Civic Type R |  |  |
| `ui-scan-94924827-a304-4b74-958d-5e9dff28a924` | 2013 Hot Wheels Treasure Hunt #17 HW City-HW Rescue ‘10 CAMARO SS Black | hot wheels 70 mustang boss 429 special limited edition street machines momc etsy | hot wheels '70 mustang boss 429 special limited edition street machines #4/4 |

#### ambiguous_variant

| Case | Expected keyword | Deterministic keyword | Full multimodal keyword |
|---|---|---|---|
| `ui-scan-cf9cd809-6318-4f28-a9cc-63e1e35e691c` | Hot Wheels HW Metro 6/10 Dodge Van 55/250 Best Buy Exclusive Blue | 2022 hot wheels exclusive dodge japan race | 2022 hot wheels exclusive dodge van japan race series |
| `ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa` | M2 Machine Target Exclusive 1956 Ford F-100 Truck | set of 2023 m2 machines 64 die cast | 2023 m2 machines ground pounders 1:64 set of 6 storage sleeve |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | m2 machines vw bus | m2 machines coca cola 1959 volkswagen microbus deluxe |
| `ui-scan-81e74836-de00-4ff4-a859-1b52d2781622` | Hot Wheels Fast Transit 1/5 Hot Wheels High Green | hot wheels high green hw fast transit number and unopened | hot wheels bus sekolah |
| `ui-scan-e8f3d866-f804-481c-b9db-562328252906` | Hot Wheels Premium Fast & Furious Fast Superstars 1/5 Nissan Skyline GTR (R34) | hot wheels 2017 retro entertainment fast furious nissan skyline gt r r34 | hot wheels 2017 retro entertainment fast & furious nissan skyline gt-r r34 |

#### year_mismatch

| Case | Expected keyword | Deterministic keyword | Full multimodal keyword |
|---|---|---|---|
| `ui-scan-310c1867-3a80-4e0a-bd0d-e3f6bdb55837` | Hot Wheels - 2026 Nightspeed 3/10 2018 Honda Civic Type R |  |  |
| `ui-scan-94924827-a304-4b74-958d-5e9dff28a924` | 2013 Hot Wheels Treasure Hunt #17 HW City-HW Rescue ‘10 CAMARO SS Black | hot wheels 70 mustang boss 429 special limited edition street machines momc etsy | hot wheels '70 mustang boss 429 special limited edition street machines #4/4 |
| `ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29` | Hot Wheels 2024 Premium Boulevard De Tomaso Pantera Gruppo 4 | 1977 miniauto | 1977 miniauto |
| `ui-scan-db2a9915-cf14-4c45-aaf3-93a6bbe8e28a` | Hot Wheels Fast & Furious 1970 Chevrolet Chevelle SS 1/5 |  |  |
| `ui-scan-1a5ee824-ba7c-469d-9b23-b1b685087805` | 2011 Hot Wheels ‘72 Ford Grab Torino Sport New Models |  |  |

#### wrong_casting

| Case | Expected keyword | Deterministic keyword | Full multimodal keyword |
|---|---|---|---|
| `ui-scan-94924827-a304-4b74-958d-5e9dff28a924` | 2013 Hot Wheels Treasure Hunt #17 HW City-HW Rescue ‘10 CAMARO SS Black | hot wheels 70 mustang boss 429 special limited edition street machines momc etsy | hot wheels '70 mustang boss 429 special limited edition street machines #4/4 |
| `ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29` | Hot Wheels 2024 Premium Boulevard De Tomaso Pantera Gruppo 4 | 1977 miniauto | 1977 miniauto |
| `ui-scan-ce94c79c-216a-4704-974f-46c19d5a273a` | Auto World Speedway 2020 Ford F-150 Lariat red | hot wheels cool classics 29 ford pickup it has a spectrafrost finish and is | hot wheels cool classics '29 ford pickup spectrafrost |
| `ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa` | M2 Machine Target Exclusive 1956 Ford F-100 Truck | set of 2023 m2 machines 64 die cast | 2023 m2 machines ground pounders 1:64 set of 6 storage sleeve |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | m2 machines vw bus | m2 machines coca cola 1959 volkswagen microbus deluxe |

#### mainline_premium_mismatch

| Case | Expected keyword | Deterministic keyword | Full multimodal keyword |
|---|---|---|---|
| `ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29` | Hot Wheels 2024 Premium Boulevard De Tomaso Pantera Gruppo 4 | 1977 miniauto | 1977 miniauto |
| `ui-scan-e8f3d866-f804-481c-b9db-562328252906` | Hot Wheels Premium Fast & Furious Fast Superstars 1/5 Nissan Skyline GTR (R34) | hot wheels 2017 retro entertainment fast furious nissan skyline gt r r34 | hot wheels 2017 retro entertainment fast & furious nissan skyline gt-r r34 |
| `ui-scan-86817101-e350-4786-9c1f-1bf804835881` | Hot Wheels Silver Series Performance Trucks Silverado Trail Boss LT | hot wheels 2019 chevrolet silverado trail boss lt car light brown buy at firstcry | hot wheels 2019 chevrolet silverado trail boss lt light brown |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | Hot Wheels XL Toyota Supra Greddy 1:43 | hot wheels 82 toyota supra premium world tour | hot wheels 82 toyota supra premium world tour |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | hot wheels 2015 hw off road subaru brat die cast | hot wheels 2015 hw off-road subaru brat tan #123/250 |

#### color_variant_mismatch

| Case | Expected keyword | Deterministic keyword | Full multimodal keyword |
|---|---|---|---|
| `ui-scan-07cca827-b0af-47d0-a76b-aedcb54cc366` | Hot Wheels Retro Racers Shelby Cobra 427 S/C 1:64 Yellow |  |  |
| `ui-scan-94924827-a304-4b74-958d-5e9dff28a924` | 2013 Hot Wheels Treasure Hunt #17 HW City-HW Rescue ‘10 CAMARO SS Black | hot wheels 70 mustang boss 429 special limited edition street machines momc etsy | hot wheels '70 mustang boss 429 special limited edition street machines #4/4 |
| `ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29` | Hot Wheels 2024 Premium Boulevard De Tomaso Pantera Gruppo 4 | 1977 miniauto | 1977 miniauto |
| `ui-scan-cf9cd809-6318-4f28-a9cc-63e1e35e691c` | Hot Wheels HW Metro 6/10 Dodge Van 55/250 Best Buy Exclusive Blue | 2022 hot wheels exclusive dodge japan race | 2022 hot wheels exclusive dodge van japan race series |
| `ui-scan-5b5d7152-42ea-42cf-bbaf-360395bc8da2` | Hot Wheels 2016 Walmart Exclusive Red BMW M1 | hot wheels bmw | hot wheels bmw |

#### lot_or_multipack

| Case | Expected keyword | Deterministic keyword | Full multimodal keyword |
|---|---|---|---|
| `ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa` | M2 Machine Target Exclusive 1956 Ford F-100 Truck | set of 2023 m2 machines 64 die cast | 2023 m2 machines ground pounders 1:64 set of 6 storage sleeve |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | m2 machines vw bus | m2 machines coca cola 1959 volkswagen microbus deluxe |
| `ui-scan-e8f3d866-f804-481c-b9db-562328252906` | Hot Wheels Premium Fast & Furious Fast Superstars 1/5 Nissan Skyline GTR (R34) | hot wheels 2017 retro entertainment fast furious nissan skyline gt r r34 | hot wheels 2017 retro entertainment fast & furious nissan skyline gt-r r34 |
| `ui-scan-0446b222-7094-400e-91d1-8a24faa4af26` | Hot Wheels Car Culture Mercedes-Benz Sprinter Deutschland Design Premium | hot wheels die cast premium set deutschland design set inc porsche audi mercedes | hot wheels premium deutschland design set porsche audi mercedes |
| `ui-scan-ec9990a1-8781-4716-86f3-e441fa07c603` | Hot Wheels Compact Kings 1985 Honda City Turbo II | hot wheels hotwheels 2026 85 honda turbo city ii price reviews | hot wheels 2026 85 honda turbo city ii |

#### sth_th_contamination

| Case | Expected keyword | Deterministic keyword | Full multimodal keyword |
|---|---|---|---|
| `ui-scan-e34c1feb-68e7-4240-8293-6cba1bb810c2` | Hot Wheels Faster Than Ever  Ford Shelby GT-500 Super Snake |  |  |
| `ui-scan-94924827-a304-4b74-958d-5e9dff28a924` | 2013 Hot Wheels Treasure Hunt #17 HW City-HW Rescue ‘10 CAMARO SS Black | hot wheels 70 mustang boss 429 special limited edition street machines momc etsy | hot wheels '70 mustang boss 429 special limited edition street machines #4/4 |
| `ui-scan-cf9cd809-6318-4f28-a9cc-63e1e35e691c` | Hot Wheels HW Metro 6/10 Dodge Van 55/250 Best Buy Exclusive Blue | 2022 hot wheels exclusive dodge japan race | 2022 hot wheels exclusive dodge van japan race series |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | m2 machines vw bus | m2 machines coca cola 1959 volkswagen microbus deluxe |
| `ui-scan-286fe179-42b8-4120-806d-3b691ef63bab` | 2003 Hot Wheels #17 First Editions  SWITCHBACK Orange | hot wheels short 2000 hw switchback orange no | hot wheels short card 2000 hw switchback orange 5/42 |


## Review priority buckets

### multimodal_improved_candidate_or_keyword

- Cases: 22

| Priority | Case | Expected keyword | Selected keyword | Reason |
|---:|---|---|---|---|
| 22 | `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | m2 machines coca cola 1959 volkswagen microbus deluxe | Full multimodal improved casting hit, exact keyword, or token recall. |
| 11 | `ui-scan-21d3cfb3-f593-4b09-af43-6724521f633d` | 2010 Hot Wheels Treasure Hunts Gangster Grin cars 6/12 | hot wheels treasure hunts gangster grin r7439 2010 mattel t hunt | Full multimodal improved casting hit, exact keyword, or token recall. |
| 7 | `ui-scan-071ea364-1334-41a3-a441-1dcd045ffdf3` | Racing Champions 1:64 1973 Plymouth Cuda NHRA Funny Car Don Prudhomme Yellow Di... | racing champions 1:64 1973 plymouth cuda nhra funny car don prudhomme yellow | Full multimodal improved casting hit, exact keyword, or token recall. |
| 6 | `ui-scan-12a91fa3-06d3-4657-a0b4-e25d1d150285` | Hot Wheels Honda Civic Si Blue | hot wheels honda civic si 2021 63/250 | Full multimodal improved casting hit, exact keyword, or token recall. |
| 6 | `ui-scan-61d62252-0f5b-41a0-a952-2bcbd990a0d3` | 2017 Hot Wheels  HW Screen Time-The Fast of Furious ICE CHARGER Gray | 2017 hot wheels #266 hw screen time the fate of furious 2/10 ice charger gray | Full multimodal improved casting hit, exact keyword, or token recall. |
| 6 | `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | Hot Wheels '70 Chevelle SS Wagon blue | hot wheels 70 chevelle ss wagon | Full multimodal improved casting hit, exact keyword, or token recall. |
| 6 | `ui-scan-ddf97277-6bd6-4855-b415-3ee0dca21712` | Hot Wheels Fast & Furious Honda Civic EG Yellow Diecast | hot wheels honda civic eg fast & furious 4/5 | Full multimodal improved casting hit, exact keyword, or token recall. |
| 5 | `ui-scan-ee27c498-fb8c-4a07-ab35-f06e77d8bd3f` | Hot Wheels Premium 1969 Ford Mustang Boss 302 Fast & Furious 25 Years 3/5 | hot wheels premium 1969 ford mustang boss 302 fast & furious 25 years 3/5 | Full multimodal improved casting hit, exact keyword, or token recall. |
| 4 | `ui-scan-3414f93c-4289-4521-a77e-0249ba15dce6` | 2004 Hot Wheels First Editions Hardnoze Chevy Monte Carlo 1974 | hot wheels hardnoze chevy monte carlo 1974 2004 first editions | Full multimodal improved casting hit, exact keyword, or token recall. |
| 4 | `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case | 2026 hot wheels nissan skyline gtr (bnr34) k case | Full multimodal improved casting hit, exact keyword, or token recall. |
| 4 | `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | Hot Wheels Porsche 911 Carrera RS 2.7 Red | hot wheels htd08 2024 factory fresh 4/10 porsche 911 carrera rs 2.7 46/250 red | Full multimodal improved casting hit, exact keyword, or token recall. |
| 4 | `ui-scan-a693ea4b-b1a3-42a7-bc1d-c972bc49aa64` | HOT WHEELS 2025 CUSTOM '18 FORD MUSTANG GT BLUE 211/250 HYY94 MUSTANG 60 | hot wheels 2025 custom '18 ford mustang gt blue 211/250 hyy94 mustang 60 | Full multimodal improved casting hit, exact keyword, or token recall. |
| 4 | `ui-scan-bc2df878-0aa8-476e-ad86-a5c8670eb189` | HOT WHEELS HW J-IMPORTS MAZDA RX7 BLUE | hot wheels 2022 hw j-imports 1/10 mazda rx7 blue | Full multimodal improved casting hit, exact keyword, or token recall. |
| 3 | `ui-scan-091acccd-fa26-4166-9045-276d18d9d2c1` | Hot Wheels '72 Ford Ranchero HW Art Cars 9/10 2023 | hot wheels '72 ford ranchero hw art cars 9/10 2023 | Full multimodal improved casting hit, exact keyword, or token recall. |
| 3 | `ui-scan-1e00982c-797d-4c03-9150-84699497048f` | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | 2025 hot wheels silver series toyota off-road truck toyota series 5/5 jcb75 | Full multimodal improved casting hit, exact keyword, or token recall. |
| 3 | `ui-scan-8fd894d8-9b68-4991-b1ea-9e38c2110faf` | Hot Wheels '85 Honda CR-X HW '24 Peanuts Silver Series 2/5 | hot wheels '85 honda cr-x hw '24 peanuts silver series 2/5 flat blue | Full multimodal improved casting hit, exact keyword, or token recall. |
| 3 | `ui-scan-b8a54766-d125-4895-a9fb-379f30b9dab3` | HOT WHEELS '90 ACURA NSX, WHITE | hot wheels 2024 '90 acura nsx white short card | Full multimodal improved casting hit, exact keyword, or token recall. |
| 3 | `ui-scan-d06d673b-239d-4e1b-91ef-bb2d2c0aa7c4` | 2017 hot wheels HW exotics '16 Bugatti Chiron dark blue 7/10 | 2017 hot wheels hw exotics '16 bugatti chiron dark blue 7/10 | Full multimodal improved casting hit, exact keyword, or token recall. |
| 3 | `ui-scan-f6fcb910-2922-4502-8f59-413218d07600` | Hot Wheels 2023 HW Roadsters 6/10 Gold McLaren Elva | hot wheels 2023 hw roadsters 6/10 gold mclaren elva | Full multimodal improved casting hit, exact keyword, or token recall. |
| 3 | `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | hot wheels 2015 hw workshop '67 chevy c10 green exclusive #208/250 | Full multimodal improved casting hit, exact keyword, or token recall. |

### multimodal_regression_risk

- Cases: 2

| Priority | Case | Expected keyword | Selected keyword | Reason |
|---:|---|---|---|---|
| 17 | `ui-scan-81e74836-de00-4ff4-a859-1b52d2781622` | Hot Wheels Fast Transit 1/5 Hot Wheels High Green | hot wheels bus sekolah | Full multimodal may have regressed vs deterministic. |
| 6 | `ui-scan-7679d0e8-c4e2-4fd5-920a-0ff03d9754d9` | 2013 Hot Wheels Fangster Car Treasure Hunt TH HW City | 2013 hot wheels fangster treasure hunt hw city 53/250 | Full multimodal may have regressed vs deterministic. |

### identity_ai_improved_keyword

- Cases: 17

| Priority | Case | Expected keyword | Selected keyword | Reason |
|---:|---|---|---|---|
| 9 | `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | Hot Wheels '70 Chevelle SS Wagon blue | hot wheels chevrolet chevelle ss 1970 wagon | Identity AI improved exact keyword or critical-token recall. |
| 8 | `ui-scan-071ea364-1334-41a3-a441-1dcd045ffdf3` | Racing Champions 1:64 1973 Plymouth Cuda NHRA Funny Car Don Prudhomme Yellow Di... | racing champions 1:64 1973 plymouth cuda nhra funny car don prudhomme yellow | Identity AI improved exact keyword or critical-token recall. |
| 6 | `ui-scan-12a91fa3-06d3-4657-a0b4-e25d1d150285` | Hot Wheels Honda Civic Si Blue | hot wheels honda civic si 2021 63/250 | Identity AI improved exact keyword or critical-token recall. |
| 6 | `ui-scan-ddf97277-6bd6-4855-b415-3ee0dca21712` | Hot Wheels Fast & Furious Honda Civic EG Yellow Diecast | hot wheels honda civic eg fast & furious 4/5 | Identity AI improved exact keyword or critical-token recall. |
| 4 | `ui-scan-bc2df878-0aa8-476e-ad86-a5c8670eb189` | HOT WHEELS HW J-IMPORTS MAZDA RX7 BLUE | hot wheels 2022 hw j-imports 1/10 mazda rx7 blue | Identity AI improved exact keyword or critical-token recall. |
| 2 | `ui-scan-091acccd-fa26-4166-9045-276d18d9d2c1` | Hot Wheels '72 Ford Ranchero HW Art Cars 9/10 2023 | hot wheels '72 ford ranchero hw art cars 9/10 2023 | Identity AI improved exact keyword or critical-token recall. |
| 2 | `ui-scan-1e00982c-797d-4c03-9150-84699497048f` | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | 2025 hot wheels silver series toyota off-road truck toyota series 5/5 jcb75 | Identity AI improved exact keyword or critical-token recall. |
| 2 | `ui-scan-3414f93c-4289-4521-a77e-0249ba15dce6` | 2004 Hot Wheels First Editions Hardnoze Chevy Monte Carlo 1974 | hot wheels hardnoze chevy monte carlo 1974 2004 first editions | Identity AI improved exact keyword or critical-token recall. |
| 2 | `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case | 2026 hot wheels nissan skyline gtr (bnr34) k case | Identity AI improved exact keyword or critical-token recall. |
| 2 | `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | Hot Wheels Porsche 911 Carrera RS 2.7 Red | hot wheels htd08 2024 factory fresh 4/10 porsche 911 carrera rs 2.7 46/250 red | Identity AI improved exact keyword or critical-token recall. |
| 2 | `ui-scan-8fd894d8-9b68-4991-b1ea-9e38c2110faf` | Hot Wheels '85 Honda CR-X HW '24 Peanuts Silver Series 2/5 | hot wheels '85 honda cr-x hw '24 peanuts silver series 2/5 flat blue | Identity AI improved exact keyword or critical-token recall. |
| 2 | `ui-scan-a1e8085d-5473-4c03-8317-34aa9d1ac917` | Hot Wheels Tesla Model S Plaid - dark red | hot wheels tesla model s plaid dark red | Identity AI improved exact keyword or critical-token recall. |
| 2 | `ui-scan-b8a54766-d125-4895-a9fb-379f30b9dab3` | HOT WHEELS '90 ACURA NSX, WHITE | hot wheels 2024 '90 acura nsx white short card | Identity AI improved exact keyword or critical-token recall. |
| 2 | `ui-scan-d06d673b-239d-4e1b-91ef-bb2d2c0aa7c4` | 2017 hot wheels HW exotics '16 Bugatti Chiron dark blue 7/10 | 2017 hot wheels hw exotics '16 bugatti chiron dark blue 7/10 | Identity AI improved exact keyword or critical-token recall. |
| 2 | `ui-scan-ee27c498-fb8c-4a07-ab35-f06e77d8bd3f` | Hot Wheels Premium 1969 Ford Mustang Boss 302 Fast & Furious 25 Years 3/5 | hot wheels premium 1969 ford mustang boss 302 fast & furious 25 years 3/5 | Identity AI improved exact keyword or critical-token recall. |
| 2 | `ui-scan-f6fcb910-2922-4502-8f59-413218d07600` | Hot Wheels 2023 HW Roadsters 6/10 Gold McLaren Elva | hot wheels 2023 hw roadsters 6/10 gold mclaren elva | Identity AI improved exact keyword or critical-token recall. |
| 2 | `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | hot wheels 2015 hw workshop '67 chevy c10 green exclusive #208/250 | Identity AI improved exact keyword or critical-token recall. |

### identity_ai_noop

- Cases: 29

| Priority | Case | Expected keyword | Selected keyword | Reason |
|---:|---|---|---|---|
| 31 | `ui-scan-07cca827-b0af-47d0-a76b-aedcb54cc366` | Hot Wheels Retro Racers Shelby Cobra 427 S/C 1:64 Yellow |  | Identity AI produced the same candidate/keyword as deterministic. |
| 29 | `ui-scan-310c1867-3a80-4e0a-bd0d-e3f6bdb55837` | Hot Wheels - 2026 Nightspeed 3/10 2018 Honda Civic Type R |  | Identity AI produced the same candidate/keyword as deterministic. |
| 29 | `ui-scan-c2485278-8936-47f6-91da-684b4f6b0e7a` | Hot Wheels HW Race Day 5/10 Shelby Cobra Daytona Coupe |  | Identity AI produced the same candidate/keyword as deterministic. |
| 29 | `ui-scan-e34c1feb-68e7-4240-8293-6cba1bb810c2` | Hot Wheels Faster Than Ever  Ford Shelby GT-500 Super Snake |  | Identity AI produced the same candidate/keyword as deterministic. |
| 27 | `ui-scan-1a5ee824-ba7c-469d-9b23-b1b685087805` | 2011 Hot Wheels ‘72 Ford Grab Torino Sport New Models |  | Identity AI produced the same candidate/keyword as deterministic. |
| 27 | `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | m2 machines vw bus | Identity AI produced the same candidate/keyword as deterministic. |
| 27 | `ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29` | Hot Wheels 2024 Premium Boulevard De Tomaso Pantera Gruppo 4 | 1977 miniauto | Identity AI produced the same candidate/keyword as deterministic. |
| 27 | `ui-scan-db2a9915-cf14-4c45-aaf3-93a6bbe8e28a` | Hot Wheels Fast & Furious 1970 Chevrolet Chevelle SS 1/5 |  | Identity AI produced the same candidate/keyword as deterministic. |
| 25 | `ui-scan-45031cd9-3720-4354-86fa-81a7f544e01c` | 2020 HOT WHEELS *STREET RACERS* *'88 HONDA CR-X |  | Identity AI produced the same candidate/keyword as deterministic. |
| 21 | `ui-scan-82b18902-b4d1-43da-8e78-74c928038c8c` | Hot Wheels BMW M3 GT2 Neon Speeders |  | Identity AI produced the same candidate/keyword as deterministic. |
| 21 | `ui-scan-a5a2dd0e-759e-435e-8efb-193f6221c30c` | Hot Wheels 1985 Honda City Turbo ll |  | Identity AI produced the same candidate/keyword as deterministic. |
| 17 | `ui-scan-08095949-7c8f-44d3-8ca9-58cf691f3f91` | 2026Hot Wheels Purple Passion Pink |  | Identity AI produced the same candidate/keyword as deterministic. |
| 17 | `ui-scan-5b5d7152-42ea-42cf-bbaf-360395bc8da2` | Hot Wheels 2016 Walmart Exclusive Red BMW M1 | hot wheels bmw | Identity AI produced the same candidate/keyword as deterministic. |
| 11 | `ui-scan-d9b54952-3f3a-42c9-bb34-23169d09b333` | Hot Wheels '96 Nissan 180SX Type X Blue HW Race Team | 2017 hot wheels hw race team 96 nissan 180sx | Identity AI produced the same candidate/keyword as deterministic. |
| 10 | `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | Hot Wheels XL Toyota Supra Greddy 1:43 | hot wheels 82 toyota supra premium world tour | Identity AI produced the same candidate/keyword as deterministic. |
| 9 | `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | Hot Wheels RLC 1997 Toyota Supra HKS | hot wheels 1997 toyota supra hot tunerz | Identity AI produced the same candidate/keyword as deterministic. |
| 7 | `ui-scan-75476ed3-4e71-4882-8a52-c74bde5bb92f` | Hot Wheels Fast and Furious premium 1967 Chevrolet Camaro | hot wheels fast and furious 1967 chevrolet camaro gbw87 | Identity AI produced the same candidate/keyword as deterministic. |
| 6 | `ui-scan-216a6769-7380-40b3-970e-c23d9716426e` | Hot Wheels 08 Tesla Roadster Greetings From Space 2019 \| Desertcart INDIA | hot wheels 08 tesla roadster greetings from space 2019 | Identity AI produced the same candidate/keyword as deterministic. |
| 6 | `ui-scan-effa5c4f-99e2-4f59-b980-78eaefebb84e` | Hot Wheels  '83 Chevy Silverado black | hot wheels 2025 83 chevy silverado | Identity AI produced the same candidate/keyword as deterministic. |
| 4 | `ui-scan-251763c1-7fca-4ca2-a02d-1aedf699f4e6` | Hot Wheels Optimus Prime HW Screen Time | 2025 hot wheels hw screen time transformers optimus prime f case | Identity AI produced the same candidate/keyword as deterministic. |

### deterministic_too_generic

- Cases: 44

| Priority | Case | Expected keyword | Selected keyword | Reason |
|---:|---|---|---|---|
| 31 | `ui-scan-07cca827-b0af-47d0-a76b-aedcb54cc366` | Hot Wheels Retro Racers Shelby Cobra 427 S/C 1:64 Yellow |  | Deterministic keyword is very short or misses at least three expected tokens. |
| 29 | `ui-scan-310c1867-3a80-4e0a-bd0d-e3f6bdb55837` | Hot Wheels - 2026 Nightspeed 3/10 2018 Honda Civic Type R |  | Deterministic keyword is very short or misses at least three expected tokens. |
| 29 | `ui-scan-c2485278-8936-47f6-91da-684b4f6b0e7a` | Hot Wheels HW Race Day 5/10 Shelby Cobra Daytona Coupe |  | Deterministic keyword is very short or misses at least three expected tokens. |
| 29 | `ui-scan-e34c1feb-68e7-4240-8293-6cba1bb810c2` | Hot Wheels Faster Than Ever  Ford Shelby GT-500 Super Snake |  | Deterministic keyword is very short or misses at least three expected tokens. |
| 27 | `ui-scan-1a5ee824-ba7c-469d-9b23-b1b685087805` | 2011 Hot Wheels ‘72 Ford Grab Torino Sport New Models |  | Deterministic keyword is very short or misses at least three expected tokens. |
| 27 | `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | m2 machines vw bus | Deterministic keyword is very short or misses at least three expected tokens. |
| 27 | `ui-scan-94924827-a304-4b74-958d-5e9dff28a924` | 2013 Hot Wheels Treasure Hunt #17 HW City-HW Rescue ‘10 CAMARO SS Black | hot wheels 70 mustang boss 429 special limited edition street machines momc etsy | Deterministic keyword is very short or misses at least three expected tokens. |
| 27 | `ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29` | Hot Wheels 2024 Premium Boulevard De Tomaso Pantera Gruppo 4 | 1977 miniauto | Deterministic keyword is very short or misses at least three expected tokens. |
| 27 | `ui-scan-db2a9915-cf14-4c45-aaf3-93a6bbe8e28a` | Hot Wheels Fast & Furious 1970 Chevrolet Chevelle SS 1/5 |  | Deterministic keyword is very short or misses at least three expected tokens. |
| 25 | `ui-scan-45031cd9-3720-4354-86fa-81a7f544e01c` | 2020 HOT WHEELS *STREET RACERS* *'88 HONDA CR-X |  | Deterministic keyword is very short or misses at least three expected tokens. |
| 23 | `ui-scan-21d3cfb3-f593-4b09-af43-6724521f633d` | 2010 Hot Wheels Treasure Hunts Gangster Grin cars 6/12 | treasure hunt auction | Deterministic keyword is very short or misses at least three expected tokens. |
| 23 | `ui-scan-ce94c79c-216a-4704-974f-46c19d5a273a` | Auto World Speedway 2020 Ford F-150 Lariat red | hot wheels cool classics 29 ford pickup it has a spectrafrost finish and is | Deterministic keyword is very short or misses at least three expected tokens. |
| 22 | `ui-scan-cf9cd809-6318-4f28-a9cc-63e1e35e691c` | Hot Wheels HW Metro 6/10 Dodge Van 55/250 Best Buy Exclusive Blue | 2022 hot wheels exclusive dodge japan race | Deterministic keyword is very short or misses at least three expected tokens. |
| 21 | `ui-scan-82b18902-b4d1-43da-8e78-74c928038c8c` | Hot Wheels BMW M3 GT2 Neon Speeders |  | Deterministic keyword is very short or misses at least three expected tokens. |
| 21 | `ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa` | M2 Machine Target Exclusive 1956 Ford F-100 Truck | set of 2023 m2 machines 64 die cast | Deterministic keyword is very short or misses at least three expected tokens. |
| 21 | `ui-scan-a5a2dd0e-759e-435e-8efb-193f6221c30c` | Hot Wheels 1985 Honda City Turbo ll |  | Deterministic keyword is very short or misses at least three expected tokens. |
| 19 | `ui-scan-48c03ca0-bf7c-4511-8e58-6ab11b8c4674` | Hot Wheels 1/4 Mile Finals Bugatti Veyron | hot wheels tegal jual hot wheels harga mulai dari 18rbuan jdm nissan toyota honda | Deterministic keyword is very short or misses at least three expected tokens. |
| 18 | `ui-scan-3414f93c-4289-4521-a77e-0249ba15dce6` | 2004 Hot Wheels First Editions Hardnoze Chevy Monte Carlo 1974 | hot wheels | Deterministic keyword is very short or misses at least three expected tokens. |
| 17 | `ui-scan-08095949-7c8f-44d3-8ca9-58cf691f3f91` | 2026Hot Wheels Purple Passion Pink |  | Deterministic keyword is very short or misses at least three expected tokens. |
| 17 | `ui-scan-5b5d7152-42ea-42cf-bbaf-360395bc8da2` | Hot Wheels 2016 Walmart Exclusive Red BMW M1 | hot wheels bmw | Deterministic keyword is very short or misses at least three expected tokens. |

### variant_tokens_missing

- Cases: 55

| Priority | Case | Expected keyword | Selected keyword | Reason |
|---:|---|---|---|---|
| 31 | `ui-scan-07cca827-b0af-47d0-a76b-aedcb54cc366` | Hot Wheels Retro Racers Shelby Cobra 427 S/C 1:64 Yellow |  | Full multimodal keyword misses human-labeled variant tokens. |
| 29 | `ui-scan-310c1867-3a80-4e0a-bd0d-e3f6bdb55837` | Hot Wheels - 2026 Nightspeed 3/10 2018 Honda Civic Type R |  | Full multimodal keyword misses human-labeled variant tokens. |
| 29 | `ui-scan-94924827-a304-4b74-958d-5e9dff28a924` | 2013 Hot Wheels Treasure Hunt #17 HW City-HW Rescue ‘10 CAMARO SS Black | hot wheels '70 mustang boss 429 special limited edition street machines #4/4 | Full multimodal keyword misses human-labeled variant tokens. |
| 29 | `ui-scan-c2485278-8936-47f6-91da-684b4f6b0e7a` | Hot Wheels HW Race Day 5/10 Shelby Cobra Daytona Coupe |  | Full multimodal keyword misses human-labeled variant tokens. |
| 29 | `ui-scan-e34c1feb-68e7-4240-8293-6cba1bb810c2` | Hot Wheels Faster Than Ever  Ford Shelby GT-500 Super Snake |  | Full multimodal keyword misses human-labeled variant tokens. |
| 27 | `ui-scan-1a5ee824-ba7c-469d-9b23-b1b685087805` | 2011 Hot Wheels ‘72 Ford Grab Torino Sport New Models |  | Full multimodal keyword misses human-labeled variant tokens. |
| 27 | `ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29` | Hot Wheels 2024 Premium Boulevard De Tomaso Pantera Gruppo 4 | 1977 miniauto | Full multimodal keyword misses human-labeled variant tokens. |
| 27 | `ui-scan-db2a9915-cf14-4c45-aaf3-93a6bbe8e28a` | Hot Wheels Fast & Furious 1970 Chevrolet Chevelle SS 1/5 |  | Full multimodal keyword misses human-labeled variant tokens. |
| 25 | `ui-scan-45031cd9-3720-4354-86fa-81a7f544e01c` | 2020 HOT WHEELS *STREET RACERS* *'88 HONDA CR-X |  | Full multimodal keyword misses human-labeled variant tokens. |
| 23 | `ui-scan-ce94c79c-216a-4704-974f-46c19d5a273a` | Auto World Speedway 2020 Ford F-150 Lariat red | hot wheels cool classics '29 ford pickup spectrafrost | Full multimodal keyword misses human-labeled variant tokens. |
| 22 | `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | m2 machines coca cola 1959 volkswagen microbus deluxe | Full multimodal keyword misses human-labeled variant tokens. |
| 22 | `ui-scan-cf9cd809-6318-4f28-a9cc-63e1e35e691c` | Hot Wheels HW Metro 6/10 Dodge Van 55/250 Best Buy Exclusive Blue | 2022 hot wheels exclusive dodge van japan race series | Full multimodal keyword misses human-labeled variant tokens. |
| 21 | `ui-scan-82b18902-b4d1-43da-8e78-74c928038c8c` | Hot Wheels BMW M3 GT2 Neon Speeders |  | Full multimodal keyword misses human-labeled variant tokens. |
| 21 | `ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa` | M2 Machine Target Exclusive 1956 Ford F-100 Truck | 2023 m2 machines ground pounders 1:64 set of 6 storage sleeve | Full multimodal keyword misses human-labeled variant tokens. |
| 21 | `ui-scan-a5a2dd0e-759e-435e-8efb-193f6221c30c` | Hot Wheels 1985 Honda City Turbo ll |  | Full multimodal keyword misses human-labeled variant tokens. |
| 19 | `ui-scan-48c03ca0-bf7c-4511-8e58-6ab11b8c4674` | Hot Wheels 1/4 Mile Finals Bugatti Veyron | hot wheels jdm nissan toyota honda mazda datsun bmw mercedes | Full multimodal keyword misses human-labeled variant tokens. |
| 17 | `ui-scan-08095949-7c8f-44d3-8ca9-58cf691f3f91` | 2026Hot Wheels Purple Passion Pink |  | Full multimodal keyword misses human-labeled variant tokens. |
| 17 | `ui-scan-5b5d7152-42ea-42cf-bbaf-360395bc8da2` | Hot Wheels 2016 Walmart Exclusive Red BMW M1 | hot wheels bmw | Full multimodal keyword misses human-labeled variant tokens. |
| 17 | `ui-scan-81e74836-de00-4ff4-a859-1b52d2781622` | Hot Wheels Fast Transit 1/5 Hot Wheels High Green | hot wheels bus sekolah | Full multimodal keyword misses human-labeled variant tokens. |
| 17 | `ui-scan-e8f3d866-f804-481c-b9db-562328252906` | Hot Wheels Premium Fast & Furious Fast Superstars 1/5 Nissan Skyline GTR (R34) | hot wheels 2017 retro entertainment fast & furious nissan skyline gt-r r34 | Full multimodal keyword misses human-labeled variant tokens. |

### high_latency_multimodal

- Cases: 39

| Priority | Case | Expected keyword | Selected keyword | Reason |
|---:|---|---|---|---|
| 29 | `ui-scan-94924827-a304-4b74-958d-5e9dff28a924` | 2013 Hot Wheels Treasure Hunt #17 HW City-HW Rescue ‘10 CAMARO SS Black | hot wheels '70 mustang boss 429 special limited edition street machines #4/4 | Full multimodal latency is at or above 8 seconds. |
| 22 | `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | m2 machines coca cola 1959 volkswagen microbus deluxe | Full multimodal latency is at or above 8 seconds. |
| 22 | `ui-scan-cf9cd809-6318-4f28-a9cc-63e1e35e691c` | Hot Wheels HW Metro 6/10 Dodge Van 55/250 Best Buy Exclusive Blue | 2022 hot wheels exclusive dodge van japan race series | Full multimodal latency is at or above 8 seconds. |
| 17 | `ui-scan-e8f3d866-f804-481c-b9db-562328252906` | Hot Wheels Premium Fast & Furious Fast Superstars 1/5 Nissan Skyline GTR (R34) | hot wheels 2017 retro entertainment fast & furious nissan skyline gt-r r34 | Full multimodal latency is at or above 8 seconds. |
| 13 | `ui-scan-224c0224-cd7a-4314-ad17-91187de0dbb7` | Hot Wheels Classics #27 1969 Pontiac GTO | hot wheels 69 pontiac gto chrome silver | Full multimodal latency is at or above 8 seconds. |
| 13 | `ui-scan-d9b54952-3f3a-42c9-bb34-23169d09b333` | Hot Wheels '96 Nissan 180SX Type X Blue HW Race Team | 2017 hot wheels hw race team 96 nissan 180sx | Full multimodal latency is at or above 8 seconds. |
| 12 | `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | hot wheels 2015 hw off-road subaru brat tan #123/250 | Full multimodal latency is at or above 8 seconds. |
| 12 | `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | Hot Wheels XL Toyota Supra Greddy 1:43 | hot wheels 82 toyota supra premium world tour | Full multimodal latency is at or above 8 seconds. |
| 11 | `ui-scan-21d3cfb3-f593-4b09-af43-6724521f633d` | 2010 Hot Wheels Treasure Hunts Gangster Grin cars 6/12 | hot wheels treasure hunts gangster grin r7439 2010 mattel t hunt | Full multimodal latency is at or above 8 seconds. |
| 11 | `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | Hot Wheels RLC 1997 Toyota Supra HKS | hot wheels 1997 toyota supra hot tunerz | Full multimodal latency is at or above 8 seconds. |
| 10 | `ui-scan-f961e824-59c3-482e-8230-3709f42a573b` | Hot Wheels Dodge Challenger Drift Car HW Speed Graphics | hot wheels dodge challenger drift car | Full multimodal latency is at or above 8 seconds. |
| 8 | `ui-scan-96f1cb34-907e-49ca-a0d2-28b0dca6ab54` | Hot Wheels HW Speed Graphics 1955 Chevy Bel Air Gasser | hot wheels 2019 speed graphics '55 chevy bel air gasser short card | Full multimodal latency is at or above 8 seconds. |
| 8 | `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | Hot Wheels Range Rover Velar HW Turbo | 2019 hot wheels range rover velar factory fresh 4/10 #237/250 | Full multimodal latency is at or above 8 seconds. |
| 8 | `ui-scan-f2c97ce7-17d1-400b-9b4c-fecd1e8ae891` | 2024 Hot Wheels Premium Car Culture 2-Pack Ford Bronco R & ’17 Ford F-150 Raptor | hot wheels premium 2-pack 2024 ford bronco r '17 ford f-150 raptor | Full multimodal latency is at or above 8 seconds. |
| 7 | `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | hot wheels car culture power trip 4/5 '18 dodge challenger srt demon #4 | Full multimodal latency is at or above 8 seconds. |
| 7 | `ui-scan-d482e9f2-b037-4ade-8160-2b6272e01aa7` | 2026 Hot Wheels Ferrari SF90 Stradale - Blue | hot wheels ferrari sf90 stradale blue | Full multimodal latency is at or above 8 seconds. |
| 6 | `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | 2024 hot wheels nissan skyline rs kdr30 hw j-imports short card 44/250 1/10 | Full multimodal latency is at or above 8 seconds. |
| 6 | `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | Hot Wheels '20 Toyota Tacoma Baja Blazers | hot wheels 207 20 toyota tacoma baja | Full multimodal latency is at or above 8 seconds. |
| 6 | `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | hot wheels premium car culture world tour alfa romeo gtv6 3.0 | Full multimodal latency is at or above 8 seconds. |
| 6 | `ui-scan-61d62252-0f5b-41a0-a952-2bcbd990a0d3` | 2017 Hot Wheels  HW Screen Time-The Fast of Furious ICE CHARGER Gray | 2017 hot wheels #266 hw screen time the fate of furious 2/10 ice charger gray | Full multimodal latency is at or above 8 seconds. |

### cases_without_pricing_evidence

- Cases: 22

| Priority | Case | Expected keyword | Selected keyword | Reason |
|---:|---|---|---|---|
| 31 | `ui-scan-07cca827-b0af-47d0-a76b-aedcb54cc366` | Hot Wheels Retro Racers Shelby Cobra 427 S/C 1:64 Yellow |  | Case has no active or sold evidence rows. |
| 29 | `ui-scan-310c1867-3a80-4e0a-bd0d-e3f6bdb55837` | Hot Wheels - 2026 Nightspeed 3/10 2018 Honda Civic Type R |  | Case has no active or sold evidence rows. |
| 29 | `ui-scan-c2485278-8936-47f6-91da-684b4f6b0e7a` | Hot Wheels HW Race Day 5/10 Shelby Cobra Daytona Coupe |  | Case has no active or sold evidence rows. |
| 29 | `ui-scan-e34c1feb-68e7-4240-8293-6cba1bb810c2` | Hot Wheels Faster Than Ever  Ford Shelby GT-500 Super Snake |  | Case has no active or sold evidence rows. |
| 27 | `ui-scan-1a5ee824-ba7c-469d-9b23-b1b685087805` | 2011 Hot Wheels ‘72 Ford Grab Torino Sport New Models |  | Case has no active or sold evidence rows. |
| 27 | `ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29` | Hot Wheels 2024 Premium Boulevard De Tomaso Pantera Gruppo 4 | 1977 miniauto | Case has no active or sold evidence rows. |
| 27 | `ui-scan-db2a9915-cf14-4c45-aaf3-93a6bbe8e28a` | Hot Wheels Fast & Furious 1970 Chevrolet Chevelle SS 1/5 |  | Case has no active or sold evidence rows. |
| 25 | `ui-scan-45031cd9-3720-4354-86fa-81a7f544e01c` | 2020 HOT WHEELS *STREET RACERS* *'88 HONDA CR-X |  | Case has no active or sold evidence rows. |
| 23 | `ui-scan-ce94c79c-216a-4704-974f-46c19d5a273a` | Auto World Speedway 2020 Ford F-150 Lariat red | hot wheels cool classics 29 ford pickup it has a spectrafrost finish and is | Case has no active or sold evidence rows. |
| 21 | `ui-scan-82b18902-b4d1-43da-8e78-74c928038c8c` | Hot Wheels BMW M3 GT2 Neon Speeders |  | Case has no active or sold evidence rows. |
| 21 | `ui-scan-a5a2dd0e-759e-435e-8efb-193f6221c30c` | Hot Wheels 1985 Honda City Turbo ll |  | Case has no active or sold evidence rows. |
| 19 | `ui-scan-48c03ca0-bf7c-4511-8e58-6ab11b8c4674` | Hot Wheels 1/4 Mile Finals Bugatti Veyron | hot wheels tegal jual hot wheels harga mulai dari 18rbuan jdm nissan toyota honda | Case has no active or sold evidence rows. |
| 17 | `ui-scan-08095949-7c8f-44d3-8ca9-58cf691f3f91` | 2026Hot Wheels Purple Passion Pink |  | Case has no active or sold evidence rows. |
| 17 | `ui-scan-5b5d7152-42ea-42cf-bbaf-360395bc8da2` | Hot Wheels 2016 Walmart Exclusive Red BMW M1 | hot wheels bmw | Case has no active or sold evidence rows. |
| 16 | `ui-scan-071ea364-1334-41a3-a441-1dcd045ffdf3` | Racing Champions 1:64 1973 Plymouth Cuda NHRA Funny Car Don Prudhomme Yellow Di... | racing champions 64 1973 plymouth cuda nhra funny | Case has no active or sold evidence rows. |
| 13 | `ui-scan-d9599078-3553-4c43-8025-d9e3b09a8ef5` | Hot Wheels Pink Black Widow '83 Chevy Silverado | 2026 hot wheels 83 chevy silverado un spun with real riders wheels | Case has no active or sold evidence rows. |
| 12 | `ui-scan-12a91fa3-06d3-4657-a0b4-e25d1d150285` | Hot Wheels Honda Civic Si Blue | hot wheels 2021 | Case has no active or sold evidence rows. |
| 8 | `ui-scan-27e506f5-3603-4e8b-8b60-d1f43596e3b4` | Hot Wheels  '83 Chevy Silverado baby blue | 2025 hot wheels case h 83 chevy silverado hw hot | Case has no active or sold evidence rows. |
| 6 | `ui-scan-bc2df878-0aa8-476e-ad86-a5c8670eb189` | HOT WHEELS HW J-IMPORTS MAZDA RX7 BLUE | hot wheels 2022 hw j imports mazda rx7 | Case has no active or sold evidence rows. |
| 6 | `ui-scan-effa5c4f-99e2-4f59-b980-78eaefebb84e` | Hot Wheels  '83 Chevy Silverado black | hot wheels 2025 83 chevy silverado | Case has no active or sold evidence rows. |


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
| `ui-scan-75476ed3-4e71-4882-8a52-c74bde5bb92f` | Hot Wheels Fast and Furious premium 1967 Chevrolet Camaro | hot wheels fast and furious 1967 chevrolet camaro gbw87 | hot wheels fast and furious 1967 chevrolet camaro gbw87 | hot wheels fast and furious 1967 chevrolet camaro gbw87 |
| `ui-scan-ee27c498-fb8c-4a07-ab35-f06e77d8bd3f` | Hot Wheels Premium 1969 Ford Mustang Boss 302 Fast & Furious 25 Years 3/5 | hot wheels premium 1969 ford mustang boss 302 fast furious 25 years | hot wheels premium 1969 ford mustang boss 302 fast & furious 25 years 3/5 | hot wheels premium 1969 ford mustang boss 302 fast & furious 25 years 3/5 |
| `ui-scan-03096ee6-dff5-4294-914b-0a60d3f78916` | Hot Wheels Fast & Furious  1970 Chevrolet Chevelle SS 25 Years | hot wheels fast furious mile muscle 1970 chevrolet chevelle ss | hot wheels fast & furious 1/4 mile muscle 1970 chevrolet chevelle ss | hot wheels fast & furious 1/4 mile muscle 1970 chevrolet chevelle ss |
| `ui-scan-db2a9915-cf14-4c45-aaf3-93a6bbe8e28a` | Hot Wheels Fast & Furious 1970 Chevrolet Chevelle SS 1/5 |  |  |  |
| `ui-scan-94924827-a304-4b74-958d-5e9dff28a924` | 2013 Hot Wheels Treasure Hunt #17 HW City-HW Rescue ‘10 CAMARO SS Black | hot wheels 70 mustang boss 429 special limited edition street machines momc etsy | hot wheels '70 mustang boss 429 special limited edition street machines #4/4 | hot wheels '70 mustang boss 429 special limited edition street machines #4/4 |
| `ui-scan-21d3cfb3-f593-4b09-af43-6724521f633d` | 2010 Hot Wheels Treasure Hunts Gangster Grin cars 6/12 | treasure hunt auction | treasure hunt | hot wheels treasure hunts gangster grin r7439 2010 mattel t hunt |
| `ui-scan-61d62252-0f5b-41a0-a952-2bcbd990a0d3` | 2017 Hot Wheels  HW Screen Time-The Fast of Furious ICE CHARGER Gray | 2024 hot wheels ice charger fast furious | 2024 hot wheels ice charger fast & furious | 2017 hot wheels #266 hw screen time the fate of furious 2/10 ice charger gray |
| `ui-scan-7679d0e8-c4e2-4fd5-920a-0ff03d9754d9` | 2013 Hot Wheels Fangster Car Treasure Hunt TH HW City | 2013 hot wheels fangster car treasure hunt th hw city | 2013 hot wheels fangster treasure hunt hw city 53/250 | 2013 hot wheels fangster treasure hunt hw city 53/250 |
| `ui-scan-09c195ee-d312-48ae-ba21-7dd3f6b1f12e` | 2021 Hot Wheels - Chrysler Pacifica - HW Metro Treasure Hunt | 2021 hot wheels chrysler pacifica hw metro treasure hunt short | 2021 hot wheels chrysler pacifica hw metro 10/10 treasure hunt short card | 2021 hot wheels chrysler pacifica hw metro 10/10 treasure hunt short card |
| `ui-scan-371a2853-fdf9-4417-9be4-31131adc7372` | 2013 Hot Wheels Bad To The Blade Treasure Hunt | 2013 hot wheels bad to the blade treasure hunt | 2013 hot wheels bad to the blade treasure hunt 124/250 | 2013 hot wheels bad to the blade treasure hunt 124/250 |
| `ui-scan-a5a2dd0e-759e-435e-8efb-193f6221c30c` | Hot Wheels 1985 Honda City Turbo ll |  |  |  |
| `ui-scan-071ea364-1334-41a3-a441-1dcd045ffdf3` | Racing Champions 1:64 1973 Plymouth Cuda NHRA Funny Car Don Prudhomme Yellow Di... | racing champions 64 1973 plymouth cuda nhra funny | racing champions 1:64 1973 plymouth cuda nhra funny car don prudhomme yellow | racing champions 1:64 1973 plymouth cuda nhra funny car don prudhomme yellow |
| `ui-scan-8fd894d8-9b68-4991-b1ea-9e38c2110faf` | Hot Wheels '85 Honda CR-X HW '24 Peanuts Silver Series 2/5 | hot wheels 85 honda cr x hw 24 peanuts silver flat vhtf | hot wheels '85 honda cr-x hw '24 peanuts silver series 2/5 flat blue | hot wheels '85 honda cr-x hw '24 peanuts silver series 2/5 flat blue |
| `ui-scan-cd62c6f3-c85c-456b-b780-908614d1b29e` | 2004 Hot Wheels Crooze Bedtime First Editions Series 52 OF 100 # 052 | 2004 hot wheels crooze bedtime first editions 52 of 100 052 | 2004 hot wheels crooze bedtime first editions 52 of 100 #052 | 2004 hot wheels crooze bedtime first editions 52 of 100 #052 |
| `ui-scan-a693ea4b-b1a3-42a7-bc1d-c972bc49aa64` | HOT WHEELS 2025 CUSTOM '18 FORD MUSTANG GT BLUE 211/250 HYY94 MUSTANG 60 | hot wheels custom 18 ford mustang gt mustang 60th in etsy | hot wheels custom '18 ford mustang gt mustang 60th | hot wheels 2025 custom '18 ford mustang gt blue 211/250 hyy94 mustang 60 |
| `ui-scan-9b62ca20-8c31-4842-8585-ff88fba64f11` | 2001 Hot Wheels 1935 Cadillac Gold | 2001 hot wheels 1935 cadillac gold wsp 115 vhtf | 2001 hot wheels 1935 cadillac gold wsp 115 | 2001 hot wheels 1935 cadillac gold wsp 115 |
| `ui-scan-08095949-7c8f-44d3-8ca9-58cf691f3f91` | 2026Hot Wheels Purple Passion Pink |  |  |  |
| `ui-scan-ffc2b15f-3bb8-4138-822e-3312467a2def` | HOT WHEELS '90 HONDA CIVIC EF LIME GREEN HW JDM | hot wheels 90 honda civic ef lime green hw 70s vs 80s jdm vtec | hot wheels '90 honda civic ef lime green hw 70s vs 80s jdm vtec | hot wheels '90 honda civic ef lime green hw 70s vs 80s jdm vtec |
| `ui-scan-b8a54766-d125-4895-a9fb-379f30b9dab3` | HOT WHEELS '90 ACURA NSX, WHITE | hot wheels 2024 90 acura nsx short | hot wheels 2024 '90 acura nsx white short card | hot wheels 2024 '90 acura nsx white short card |
| `ui-scan-d482e9f2-b037-4ade-8160-2b6272e01aa7` | 2026 Hot Wheels Ferrari SF90 Stradale - Blue | 2026 hot wheels ferrari sf90 stradale | 2026 hot wheels mainline ferrari sf90 stradale | hot wheels ferrari sf90 stradale blue |
| `ui-scan-8b4e2fd0-07cd-48af-988b-6ad012a974ea` | 2023 Hot Wheels Kroger Exclusive Orange 1970 Pontiac Firebird | 2023 hot wheels 1970 pontiac firebird kroger exclusive hw modified | 2023 hot wheels 1970 pontiac firebird kroger exclusive mainline hw modified | 2023 hot wheels 1970 pontiac firebird kroger exclusive mainline hw modified |
| `ui-scan-8430fd87-5194-43be-a189-ce396dc92858` | Hot Wheels - Lamborghini Sesto Elemento - HW Exotics | 2020 hot wheels lamborghini sesto elemento hw exotics | 2020 hot wheels lamborghini sesto elemento hw exotics | 2020 hot wheels lamborghini sesto elemento hw exotics |
| `ui-scan-c2485278-8936-47f6-91da-684b4f6b0e7a` | Hot Wheels HW Race Day 5/10 Shelby Cobra Daytona Coupe |  |  |  |
| `ui-scan-96f1cb34-907e-49ca-a0d2-28b0dca6ab54` | Hot Wheels HW Speed Graphics 1955 Chevy Bel Air Gasser | hot wheels hw 2019 speed graphics 55 chevy bel air gasser short nib | hot wheels 2019 speed graphics '55 chevy bel air gasser short card | hot wheels 2019 speed graphics '55 chevy bel air gasser short card |
| `ui-scan-12a91fa3-06d3-4657-a0b4-e25d1d150285` | Hot Wheels Honda Civic Si Blue | hot wheels 2021 | hot wheels honda civic si 2021 63/250 | hot wheels honda civic si 2021 63/250 |
| `ui-scan-82f2bd8c-4a9f-46fa-8b69-b68489338f9e` | Hot Wheels 2012 New Models 2012 Mustang Boss 302 Laguna Seca Black and Red | hot wheels 2012 models 2012 mustang boss 302 laguna seca black and red | hot wheels 2012 new models 2012 mustang boss 302 laguna seca black red | hot wheels 2012 new models 2012 mustang boss 302 laguna seca black red |
| `ui-scan-e34c1feb-68e7-4240-8293-6cba1bb810c2` | Hot Wheels Faster Than Ever  Ford Shelby GT-500 Super Snake |  |  |  |
| `ui-scan-f8a72c00-77b8-4d61-9f7d-9a2de6646064` | 2012 Hot Wheels #174 '70 Dodge Hemi Challenger #/10 HW Racing '12 | hot wheels 70 dodge hemi challenger hw racing 12 in | hot wheels '70 dodge hemi challenger hw racing '12 | hot wheels '70 dodge hemi challenger hw racing '12 |
| `ui-scan-1a5ee824-ba7c-469d-9b23-b1b685087805` | 2011 Hot Wheels ‘72 Ford Grab Torino Sport New Models |  |  |  |
