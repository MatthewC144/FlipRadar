# Balanced Acceptance Audit

- Comparison CSV: `docs/evidence/ai-evals/real-noisy-scan-evidence-labeling-queue/evidence-decision-strictness-comparison.csv`
- Balanced-only rows: 856
- Cases represented: 63
- Price median / p90 / max: `$9.84` / `$24.99` / `$1500.0`
- Recommendation: Do not promote balanced wholesale yet. Use balanced as a candidate coverage mode, but keep high-price or high-identity-gap rows behind manual review / stricter variant verification.

## Price buckets

| Bucket | Count |
|---|---:|
| `10-24.99` | 298 |
| `25-49.99` | 62 |
| `50-99.99` | 16 |
| `<10` | 477 |
| `>=100` | 3 |

## Risk signatures

| Signature | Count |
|---|---:|
| `missing_expected_series` | 369 |
| `missing_expected_series \| missing_expected_variant` | 219 |
| `missing_expected_color \| missing_expected_series \| missing_expected_variant` | 182 |
| `none` | 35 |
| `missing_expected_color \| missing_expected_series` | 17 |
| `missing_expected_variant` | 15 |
| `missing_expected_color \| missing_expected_variant` | 14 |
| `missing_expected_color` | 5 |

## Top cases

| Case | Balanced-only rows |
|---|---:|
| `ui-scan-f6fcb910-2922-4502-8f59-413218d07600` | 36 |
| `ui-scan-cd62c6f3-c85c-456b-b780-908614d1b29e` | 28 |
| `ui-scan-a693ea4b-b1a3-42a7-bc1d-c972bc49aa64` | 28 |
| `ui-scan-f8a72c00-77b8-4d61-9f7d-9a2de6646064` | 28 |
| `ui-scan-8430fd87-5194-43be-a189-ce396dc92858` | 27 |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | 25 |
| `ui-scan-f961e824-59c3-482e-8230-3709f42a573b` | 25 |
| `ui-scan-3414f93c-4289-4521-a77e-0249ba15dce6` | 25 |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | 24 |
| `ui-scan-216a6769-7380-40b3-970e-c23d9716426e` | 24 |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | 23 |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | 23 |

## Manual-review priority rows

| Amount | Reasons | Case | Title |
|---:|---|---|---|
| 1500.00 | high_price_balanced_acceptance, high_identity_gap_with_nontrivial_price | `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | Hot Wheels '55 Chevy Bel Air Gasser - RLC (2015) |
| 102.49 | high_price_balanced_acceptance | `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | Hot wheels 2024 RLC - 1997 Toyota Supra purple HWF07 |
| 100.00 | high_price_balanced_acceptance | `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | M2 Machines VW Microbus USA model CHASE |
| 99.97 | high_price_balanced_acceptance | `ui-scan-d90db4c0-1d74-4573-aaaa-490dd36a914b` | Hot Wheels Toyota AE-86 Corolla HW Workshop #239/250 K74 |
| 99.00 | high_price_balanced_acceptance, high_identity_gap_with_nontrivial_price | `ui-scan-b8a54766-d125-4895-a9fb-379f30b9dab3` | Hot Wheels ‘90 - 2024 Acura Nsx 175/250 Hw The 90s 2/10 |
| 91.00 | high_price_balanced_acceptance | `ui-scan-8430fd87-5194-43be-a189-ce396dc92858` | Hot Wheels Lamborghini Sesto Elemento HW Exotics 10/10 2020 |
| 90.00 | high_price_balanced_acceptance, high_identity_gap_with_nontrivial_price | `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | 55 Chevy Bel Air Gasser Hot Wheels In Hand Limited |
| 85.00 | high_price_balanced_acceptance | `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | Hot Wheels 82 Toyota Supra |
| 75.00 | high_price_balanced_acceptance | `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | 2024 Hot Wheels Premium Car Culture , World Tour Alfa Romeo Gtv6 3.0 |
| 71.75 | high_price_balanced_acceptance | `ui-scan-8430fd87-5194-43be-a189-ce396dc92858` | Hot Wheels Lamborghini Sesto Elemento 2091733140666 |
| 71.25 | high_price_balanced_acceptance | `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | 2023 Hot Wheels '82 Toyota Supra #167 Red |
| 69.99 | high_price_balanced_acceptance | `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | 2017 M2 Machines Rare Limited 1959 Vw Volkswagen Microbus Deluxe / |
| 69.99 | high_price_balanced_acceptance, high_identity_gap_with_nontrivial_price | `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | Hot Wheels Edición Coleccionista 2018 Chevy Bel Air Gasser '55 |
| 68.00 | high_price_balanced_acceptance | `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | Hot Wheels Toys \| Hotwheels Hot Tunerz Fast & Furious 1997 Toyota Supra Mini Car \| Color: Orange \| Size: Osbb \| Thewaitingone89's Closet |
| 57.95 | high_price_balanced_acceptance, high_identity_gap_with_nontrivial_price | `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | Hot Wheels Legends Tour '55 Chevy Bel Air Gasser |
| 54.99 | high_price_balanced_acceptance | `ui-scan-96f1cb34-907e-49ca-a0d2-28b0dca6ab54` | Hot Wheels '55 Chevy Bel Air Gasser Red Line Club Car |
| 54.95 | high_price_balanced_acceptance, high_identity_gap_with_nontrivial_price | `ui-scan-d482e9f2-b037-4ade-8160-2b6272e01aa7` | Hot Wheels 2026 Ferrari SF90 Stradale |
| 53.00 | high_price_balanced_acceptance | `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | 2024 Hot Wheels Premium World Tour Black Alfa Romeo Gtv6 3.0 Chase Car |
| 50.00 | high_price_balanced_acceptance | `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | 2015 Factory Sealed Hot Wheels Workshop Heat Fleet 208/250 '67 Chevy C10 Green Kmart Exclusive1 |
| 42.99 | high_identity_gap_with_nontrivial_price | `ui-scan-86817101-e350-4786-9c1f-1bf804835881` | Hot Wheels '19 Chevy Silverado Trail Boss Lt |
| 42.99 | high_identity_gap_with_nontrivial_price | `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | Hot Wheels 2014 Retro Knight Rider K.i.t.t. Super Pursuit Mode |
| 35.00 | high_identity_gap_with_nontrivial_price | `ui-scan-86817101-e350-4786-9c1f-1bf804835881` | Hot Wheels Hw Wheels Hot Trucks '19 Chevy Silverado Trail Boss Lt - |
| 33.70 | high_identity_gap_with_nontrivial_price | `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | New Hot Wheels HW ART CARS # '67 Chevy C10 |
| 31.58 | high_identity_gap_with_nontrivial_price | `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | Hot Wheels Knight Rider K.i.t.t. Super Pursuit Mode |
| 31.37 | high_identity_gap_with_nontrivial_price | `ui-scan-a693ea4b-b1a3-42a7-bc1d-c972bc49aa64` | Hot Wheels Custom '18 Ford Mustang GT Gulf tarjeta corta 1/64 Diecast juguete raro vintage |
| 29.99 | high_identity_gap_with_nontrivial_price | `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | Hot Wheels 62 Corvette Gasser Chrome & Rare Smoke Grill |
| 29.99 | high_identity_gap_with_nontrivial_price | `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | HOT WHEELS 67 CHEVY C10 Diecast HOT Pickup Truck Silverado |
| 29.94 | high_identity_gap_with_nontrivial_price | `ui-scan-8b4e2fd0-07cd-48af-988b-6ad012a974ea` | Hot Wheels Die-Cast Vehicle Pontiac Firebird 1970 |
| 29.90 | high_identity_gap_with_nontrivial_price | `ui-scan-b8a54766-d125-4895-a9fb-379f30b9dab3` | Hot Wheels 90 Acura NSX (Shortcard |
| 25.99 | high_identity_gap_with_nontrivial_price | `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | 2015 Hot Wheels Zamac 207 Workshop-heat Fleet '55 Chevy Bel Air Gasser |
| 25.58 | high_identity_gap_with_nontrivial_price | `ui-scan-d06d673b-239d-4e1b-91ef-bb2d2c0aa7c4` | Hot Wheels '16 Bugatti Chiron - Factory Fresh |
| 25.57 | high_identity_gap_with_nontrivial_price | `ui-scan-d06d673b-239d-4e1b-91ef-bb2d2c0aa7c4` | Hot Wheels '16 Bugatti Chiron - HW Exóticos |

## Stratified sample rows

| Amount | Risk signature | Case | Title |
|---:|---|---|---|
| 99.97 | `missing_expected_series` | `ui-scan-d90db4c0-1d74-4573-aaaa-490dd36a914b` | Hot Wheels Toyota AE-86 Corolla HW Workshop #239/250 K74 |
| 91.00 | `missing_expected_series` | `ui-scan-8430fd87-5194-43be-a189-ce396dc92858` | Hot Wheels Lamborghini Sesto Elemento HW Exotics 10/10 2020 |
| 50.00 | `missing_expected_series` | `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | 2015 Factory Sealed Hot Wheels Workshop Heat Fleet 208/250 '67 Chevy C10 Green Kmart Exclusive1 |
| 49.00 | `missing_expected_series` | `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | 2026 Hot Wheels Red Line Club Exclusive 1997 Toyota Supra HKS sealed box |
| 45.23 | `missing_expected_series` | `ui-scan-d90db4c0-1d74-4573-aaaa-490dd36a914b` | Hot Wheels 2015 HW Workshop Toyota AE-86 Corolla Die-Cast Vehicle |
| 100.00 | `missing_expected_series \| missing_expected_variant` | `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | M2 Machines VW Microbus USA model CHASE |
| 85.00 | `missing_expected_series \| missing_expected_variant` | `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | Hot Wheels 82 Toyota Supra |
| 71.75 | `missing_expected_series \| missing_expected_variant` | `ui-scan-8430fd87-5194-43be-a189-ce396dc92858` | Hot Wheels Lamborghini Sesto Elemento 2091733140666 |
| 71.25 | `missing_expected_series \| missing_expected_variant` | `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | 2023 Hot Wheels '82 Toyota Supra #167 Red |
| 69.99 | `missing_expected_series \| missing_expected_variant` | `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | 2017 M2 Machines Rare Limited 1959 Vw Volkswagen Microbus Deluxe / |
| 1500.00 | `missing_expected_color \| missing_expected_series \| missing_expected_variant` | `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | Hot Wheels '55 Chevy Bel Air Gasser - RLC (2015) |
| 99.00 | `missing_expected_color \| missing_expected_series \| missing_expected_variant` | `ui-scan-b8a54766-d125-4895-a9fb-379f30b9dab3` | Hot Wheels ‘90 - 2024 Acura Nsx 175/250 Hw The 90s 2/10 |
| 90.00 | `missing_expected_color \| missing_expected_series \| missing_expected_variant` | `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | 55 Chevy Bel Air Gasser Hot Wheels In Hand Limited |
| 69.99 | `missing_expected_color \| missing_expected_series \| missing_expected_variant` | `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | Hot Wheels Edición Coleccionista 2018 Chevy Bel Air Gasser '55 |
| 57.95 | `missing_expected_color \| missing_expected_series \| missing_expected_variant` | `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | Hot Wheels Legends Tour '55 Chevy Bel Air Gasser |
| 75.00 | `none` | `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | 2024 Hot Wheels Premium Car Culture , World Tour Alfa Romeo Gtv6 3.0 |
| 53.00 | `none` | `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | 2024 Hot Wheels Premium World Tour Black Alfa Romeo Gtv6 3.0 Chase Car |
| 48.00 | `none` | `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | Hot Wheels Premium Car Culture World Tour Alfa Romeo Gtv6 3.0 Chase |
| 47.96 | `none` | `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | Hot Wheels Premium Car Culture 2024 World Tour Alfa Romeo Gtv6 3.0 |
| 34.99 | `none` | `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | Hot Wheels Premium 2024 Alfa Romeo Gtv6 3.0 Car Culture World Tour 0/5 |
| 18.38 | `missing_expected_color \| missing_expected_series` | `ui-scan-3864e6f9-dec1-44b1-824b-4cc463390a88` | Hot Wheels Fast & Furious Hummer H1 |
| 18.00 | `missing_expected_color \| missing_expected_series` | `ui-scan-3864e6f9-dec1-44b1-824b-4cc463390a88` | 2018 Hot Wheels Fast & Furious Off Road Hummer H1 |
| 16.99 | `missing_expected_color \| missing_expected_series` | `ui-scan-3864e6f9-dec1-44b1-824b-4cc463390a88` | Hot Wheels Fast and Furious Decades Of Fast Hummer H1 |
| 14.95 | `missing_expected_color \| missing_expected_series` | `ui-scan-3864e6f9-dec1-44b1-824b-4cc463390a88` | HOT WHEELS Fast & Furious Hummer H1 tan real riders |
| 14.40 | `missing_expected_color \| missing_expected_series` | `ui-scan-3864e6f9-dec1-44b1-824b-4cc463390a88` | Hot Wheels 2019 Fast & Furious Off-Road 5/5 Hummer H1 Flat Tan Real Riders MINT - Toys & Collectibles \| Color: Beige |
| 102.49 | `missing_expected_variant` | `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | Hot wheels 2024 RLC - 1997 Toyota Supra purple HWF07 |
| 45.99 | `missing_expected_variant` | `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | Hot Wheels RLC Exclusive 1997 Toyota Supra |
| 45.00 | `missing_expected_variant` | `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | Hot Wheels RLC 1997 Toyota Supra Die-Cast Metal Car |
| 41.02 | `missing_expected_variant` | `ui-scan-52ba4511-fa35-4e75-b2ab-4f35db27610a` | hot wheels ground fx, [red] the muppets 5/5 |
| 40.00 | `missing_expected_variant` | `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | Hot Wheels Premium CHASE Alfa Romeo GTV6 3.01 |
| 22.99 | `missing_expected_color \| missing_expected_variant` | `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | Hot Wheels Premium Boulevard Custom '01 Acura Integra GSR |
| 19.99 | `missing_expected_color \| missing_expected_variant` | `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | Hot Wheels Hw Workshop '67 Chevy C10 |
| 14.99 | `missing_expected_color \| missing_expected_variant` | `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | Hot Wheels Hw Off Road Subaru Brat (1) |
| 13.00 | `missing_expected_color \| missing_expected_variant` | `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | Hot Wheels Premium Boulevard Custom '01 Acura Integra Gsr - Diecast |
| 11.65 | `missing_expected_color \| missing_expected_variant` | `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | 2015 Hot Wheels Kmart 123 Hw Off-road/hw Hot Trucks Subaru Brat Tan |
| 11.99 | `missing_expected_color` | `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | Hot Wheels K.i.t.t. Super Pursuit Mode Knight Rider Hw Screen Time |
| 11.99 | `missing_expected_color` | `ui-scan-61d62252-0f5b-41a0-a952-2bcbd990a0d3` | Hot Wheels The Fate of the Furious HW Screen Time Ice Charger Diecast Car |
| 9.99 | `missing_expected_color` | `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | 2022 Hot Wheels Knight Rider K.i.t.t. Super Pursuit Mode Hw Screen |
| 6.99 | `missing_expected_color` | `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | 2015 Hot Wheels Off-road 123 Subaru Brat (tan 22 Kmart Exclusive) – |
| 4.99 | `missing_expected_color` | `ui-scan-61d62252-0f5b-41a0-a952-2bcbd990a0d3` | Hot Wheels Ice Charger HW Screen Time |
