# Candidate Selection Replay

- Dataset: `real-noisy-scans` / `real-noisy-scans-v1`
- Manifest SHA-256: `b9e4a4e1d7329c2ca630df9d6c8519e20ce524b113a4d75471554a5eb998e8bf`
- Evaluated cases: 50
- Selection changed: 32
- Top candidate blocked: 4
- Improved: 11
- Regression risks: 0
- Previous exact keyword accuracy: 6.0%
- Replayed exact keyword accuracy: 4.0%
- Previous pricing-search-ready rate: 24.0%
- Replayed pricing-search-ready rate: 28.0%
- Previous avg token recall: 73.5%
- Replayed avg token recall: 80.2%

This is an offline replay of the current deterministic identity-selection logic over stored sanitized Lens candidates. It does not call Serper, OpenAI, Apify, or eBay.

## Top improvements

| Case | Expected keyword | Previous keyword | Replayed keyword | Δ recall | Warnings |
|---|---|---|---|---:|---|
| `ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29` | Hot Wheels 2024 Premium Boulevard De Tomaso Pantera Gruppo 4 | 1977 miniauto | hot wheels de tomaso pantera gruppo 4 yellow 2022 boulevard | +0.80 | Top Lens result was blocked by identity gate; pricing candidate was selected from another Lens result.; Identity gate: unsupported or missing diecast brand; Identity gate: unsupported or missing diecast brand |
| `ui-scan-ce94c79c-216a-4704-974f-46c19d5a273a` | Auto World Speedway 2020 Ford F-150 Lariat red | hot wheels cool classics 29 ford pickup it has a spectrafrost finish and is | auto world 64 die cast ford f 150 truck 2024 release walmart 2020 premium | +0.56 | Top Lens result was blocked by identity gate; pricing candidate was selected from another Lens result.; Identity gate: candidate description page |
| `ui-scan-ddf97277-6bd6-4855-b415-3ee0dca21712` | Hot Wheels Fast & Furious Honda Civic EG Yellow Diecast | hot wheels rare car gift | hot wheels honda civic eg case car toy gift fast furious 4/5 | +0.56 |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | Hot Wheels '70 Chevelle SS Wagon blue | hot wheels | hot wheels chevrolet chevelle ss wagon 1970 | +0.43 |  |
| `ui-scan-d9599078-3553-4c43-8025-d9e3b09a8ef5` | Hot Wheels Pink Black Widow '83 Chevy Silverado | 2026 hot wheels 83 chevy silverado un spun with real riders wheels | hot wheels 83 chevy silverado widow exhaust truckin along etsy black 2026 3/5 | +0.25 | Top Lens result was blocked by identity gate; pricing candidate was selected from another Lens result.; Identity gate: candidate custom or modified |
| `ui-scan-0446b222-7094-400e-91d1-8a24faa4af26` | Hot Wheels Car Culture Mercedes-Benz Sprinter Deutschland Design Premium | hot wheels die cast premium set deutschland design set inc porsche audi mercedes | hot wheels mercedes benz sprinter hcj96 premium deutschland design | +0.20 | Top Lens result was blocked by identity gate; pricing candidate was selected from another Lens result.; Identity gate: candidate lot or set |
| `ui-scan-1e00982c-797d-4c03-9150-84699497048f` | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | 2025 hot wheels silver toyota off road truck toyota jcb75 | hot wheels toyota off road truck toyota jcb75 2025 silver series 5/5 | +0.18 |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | hot wheels 2015 hw workshop 67 chevy c10 exclusive | hot wheels hw workshop 67 chevy c10 exclusive 208 250 green 2015 #208 208/250 | +0.12 |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | hot wheels 19 chevy silverado trail boss lt hot | hot wheels 19 chevy silverado trail boss lt trucks red hot trucks 299/365 | +0.10 |  |
| `ui-scan-ecfcacca-7507-4700-828c-4177e41c3719` | 2026 Hot Wheels Silver Series Pantone  Blue Nissan Fairlady Z | 2026 hot wheels silver nissan fairlady z pantone 533 | hot wheels nissan fairlady z pantone 533 2026 silver series 1/6 | +0.10 |  |
| `ui-scan-f2c97ce7-17d1-400b-9b4c-fecd1e8ae891` | 2024 Hot Wheels Premium Car Culture 2-Pack Ford Bronco R & ’17 Ford F-150 Raptor | hot wheels premium pack ford bronco r 17 ford f 150 raptor | hot wheels pack ford bronco r 17 ford f 150 raptor 2024 premium | +0.07 |  |

## Regression risks

| Case | Expected keyword | Previous keyword | Replayed keyword | Δ recall | Warnings |
|---|---|---|---|---:|---|

## Changed selections

| Case | Previous candidate | Replayed candidate | Previous keyword | Replayed keyword |
|---|---|---|---|---|
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | Chevrolet Chevelle SS 1970 Wagon Hot Wheels | Chevrolet Chevelle SS 1970 Wagon Hot Wheels | hot wheels | hot wheels chevrolet chevelle ss wagon 1970 |
| `ui-scan-c515cf2a-a3fe-45f5-9eb6-439b4cc1f4ce` | Matchbox 2025 - 2023 Bmw M2 [77/125] \| MercadoLibre | Matchbox 2025 - 2023 Bmw M2 [77/125] \| MercadoLibre | matchbox 2025 2023 bmw m2 | matchbox 2023 bmw m2 2025 77/125 |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | 2025 HOT WHEELS HW CELEBRATION RACERS 5/10 HW TREASURE HUNT BIRTHDAY BURNER | 2025 HOT WHEELS HW CELEBRATION RACERS 5/10 HW TREASURE HUNT BIRTHDAY BURNER | 2025 hot wheels hw celebration racers hw treasure hunt birthday burner | hot wheels hw celebration racers hw birthday burner 2025 treasure hunt 5/10 |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | Hot Wheels 1996/1998 Alien Collector #390/#729 New On Card B138 | Hot Wheels 1996/1998 Alien Collector #390/#729 New On Card B138 | hot wheels 1996 1998 alien 390 729 on b138 | hot wheels 1998 alien 390 729 new on b138 1996 #390 #729 |
| `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case,plastic Protector | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case,plastic Protector | 2026 hot wheels nissan skyline gtr k case plastic protector | hot wheels nissan skyline gtr k case plastic 2026 |
| `ui-scan-ce94c79c-216a-4704-974f-46c19d5a273a` | New-in-package die-cast metal toy truck. This orange and red vehicle is a Hot Wheels Cool Classics '29 Ford Pickup. It has a Spectrafrost finish and is part of | Auto World 1:64 Die Cast Premium 2020 Ford F-150 Truck 2024 Release 1 - Walmart.com | hot wheels cool classics 29 ford pickup it has a spectrafrost finish and is | auto world 64 die cast ford f 150 truck 2024 release walmart 2020 premium |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | 2012 HOT WHEELS ANGRY BIRDS MINION PIG, HW #35, 1ST RELEASE MODEL, NICE & VHTF | 2012 HOT WHEELS ANGRY BIRDS MINION PIG, HW #35, 1ST RELEASE MODEL, NICE & VHTF | 2012 hot wheels angry birds minion pig hw 35 1st release model nice vhtf | hot wheels angry birds minion pig hw 35 1st release nice 2012 #35 |
| `ui-scan-ecfcacca-7507-4700-828c-4177e41c3719` | 2026 Hot Wheels Silver Series Nissan Fairlady Z — Pantone 533 (1/6) | 2026 Hot Wheels Silver Series Nissan Fairlady Z — Pantone 533 (1/6) | 2026 hot wheels silver nissan fairlady z pantone 533 | hot wheels nissan fairlady z pantone 533 2026 silver series 1/6 |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | Hot Wheels HTD08 2024 Factory Fresh 4/10 Porsche 911 Carrera RS 2.7 46/250 Red | Hot Wheels HTD08 2024 Factory Fresh 4/10 Porsche 911 Carrera RS 2.7 46/250 Red | hot wheels htd08 2024 factory fresh porsche 911 carrera rs red | hot wheels htd08 factory fresh porsche 911 carrera rs red 2024 4/10 46/250 |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | Hot Wheels, 2015 HW Workshop, '67 Chevy C10 [Green] Exclusive #208/250 | Hot Wheels, 2015 HW Workshop, '67 Chevy C10 [Green] Exclusive #208/250 | hot wheels 2015 hw workshop 67 chevy c10 exclusive | hot wheels hw workshop 67 chevy c10 exclusive 208 250 green 2015 #208 208/250 |
| `ui-scan-b2eb568c-75f1-4043-a381-47ff3becd275` | 2024 Hot Wheels -83 Chevy Silverado- Then and Now 9/10 #249 (HTC73) – Extreme Hobbies | 2024 Hot Wheels -83 Chevy Silverado- Then and Now 9/10 #249 (HTC73) – Extreme Hobbies | 2024 hot wheels 83 chevy silverado then and now 249 extreme | hot wheels 83 chevy silverado then and now 249 extreme hobbies 2024 #249 9/10 |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | Hot Wheels, 2015 HW Off-Road, Subaru Brat [Tan] Die-Cast Vehicle #123/250 | Hot Wheels, 2015 HW Off-Road, Subaru Brat [Tan] Die-Cast Vehicle #123/250 | hot wheels 2015 hw off road subaru brat die cast | hot wheels hw off road subaru brat die cast vehicle 123 250 2015 #123 123/250 |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | Hot Wheels '19 Chevy Silverado Trail Boss LT, [red] Hot Trucks 299/365 | Hot Wheels '19 Chevy Silverado Trail Boss LT, [red] Hot Trucks 299/365 | hot wheels 19 chevy silverado trail boss lt hot | hot wheels 19 chevy silverado trail boss lt trucks red hot trucks 299/365 |
| `ui-scan-ddf97277-6bd6-4855-b415-3ee0dca21712` | Honda Civic EG W PROTECTOR CASE Fast & Furious Hot Wheels Rare Car 4/5 Toy Gift | Honda Civic EG W PROTECTOR CASE Fast & Furious Hot Wheels Rare Car 4/5 Toy Gift | hot wheels rare car gift | hot wheels honda civic eg case car toy gift fast furious 4/5 |
| `ui-scan-1e00982c-797d-4c03-9150-84699497048f` | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | 2025 hot wheels silver toyota off road truck toyota jcb75 | hot wheels toyota off road truck toyota jcb75 2025 silver series 5/5 |
| `ui-scan-286fe179-42b8-4120-806d-3b691ef63bab` | Hot Wheels SHORT CARD 2000 HW SWITCHBACK ORANGE NO 5/42 | Hot Wheels SHORT CARD 2000 HW SWITCHBACK ORANGE NO 5/42 | hot wheels short 2000 hw switchback orange no | hot wheels short hw switchback no orange 2000 5/42 |
| `ui-scan-224c0224-cd7a-4314-ad17-91187de0dbb7` | 2005 Hot Wheels Classics Series 2 1967 Pontiac GTO Lot of 5 green red purple +++ 798627054673 | 2005 Hot Wheels Classics Series 2 1967 Pontiac GTO Lot of 5 green red purple +++ 798627054673 | 2005 hot wheels classics 1967 pontiac gto of green red purple | hot wheels classics 1967 pontiac gto lot of 798627054673 green 2005 hot wheels classics |
| `ui-scan-5b5d7152-42ea-42cf-bbaf-360395bc8da2` | Hot Wheels 1:8 BMW Diecast Cars, Trucks & Vans | Hot Wheels 1:8 BMW Diecast Cars, Trucks & Vans | hot wheels bmw | hot wheels bmw s trucks vans |
| `ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa` | SET OF 6 NEW 2023 M2 MACHINES 1:64 DIE-CAST GROUND POUNDERS WITH STORAGE SLEEVE | SET OF 6 NEW 2023 M2 MACHINES 1:64 DIE-CAST GROUND POUNDERS WITH STORAGE SLEEVE | set of 2023 m2 machines 64 die cast | m2 machines set of new 64 die cast ground pounders storage sleeve 2023 |
| `ui-scan-effa5c4f-99e2-4f59-b980-78eaefebb84e` | Hot Wheels 2025 '83 Chevy Silverado New \| Mercari | Hot Wheels 2025 '83 Chevy Silverado New \| Mercari | hot wheels 2025 83 chevy silverado | hot wheels 83 chevy silverado new 2025 |
| `ui-scan-27e506f5-3603-4e8b-8b60-d1f43596e3b4` | 2025 HOT WHEELS MAINLINE CASE H '83 CHEVY SILVERADO HW HOT TRUCKS | 2025 HOT WHEELS MAINLINE CASE H '83 CHEVY SILVERADO HW HOT TRUCKS | 2025 hot wheels case h 83 chevy silverado hw hot | hot wheels case h 83 chevy silverado hw trucks 2025 hot trucks |
| `ui-scan-d9599078-3553-4c43-8025-d9e3b09a8ef5` | 2026 Hot Wheels '83 Chevy Silverado Un-Spun with Real Riders Wheels \| Hotwheels® Die-Cast #1983 #chevy #silverado #hotwheels #mattel Source: Hobi.Shopee | Hot Wheels 2026 - 83 Chevy Silverado Black Widow Exhaust Truckin Along 3/5 - Etsy | 2026 hot wheels 83 chevy silverado un spun with real riders wheels | hot wheels 83 chevy silverado widow exhaust truckin along etsy black 2026 3/5 |
| `ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29` | 1977 – MiniAuto | 2022 Hot Wheels Boulevard #110 De Tomaso Pantera Gruppo 4 Yellow | 1977 miniauto | hot wheels de tomaso pantera gruppo 4 yellow 2022 boulevard |
| `ui-scan-392e8cb1-5db3-4471-8512-78cee25b2707` | Hot Wheels '65 Dodge Coronet, Car Culture 1/5 | Hot Wheels '65 Dodge Coronet, Car Culture 1/5 | hot wheels 65 dodge coronet car culture | hot wheels 65 dodge coronet car culture 1/5 |
| `ui-scan-0446b222-7094-400e-91d1-8a24faa4af26` | HOT WHEELS DIE CAST PREMIUM SET DEUTSCHLAND DESIGN SET INC PORSCHE AUDI MERCEDES | Hot Wheels Mercedes Benz Sprinter HCJ96 – Crazy 4 Diecasts \| Buy Diecast Cars Online India – Hot Wheels, Tomica, MINI GT | hot wheels die cast premium set deutschland design set inc porsche audi mercedes | hot wheels mercedes benz sprinter hcj96 premium deutschland design |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | Hot wheels car culture Power Trip 4/5 18 Dodge Challenger SRT Demon #4 – carolinasdiecast | Hot wheels car culture Power Trip 4/5 18 Dodge Challenger SRT Demon #4 – carolinasdiecast | hot wheels car culture power trip 18 dodge challenger srt demon carolinasdiecast | hot wheels car culture power trip 18 dodge challenger srt demon carolinasdiecast #4 4/5 |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | Hot Wheels #207 '20 Toyota Tacoma White Baja \| Mercari | Hot Wheels #207 '20 Toyota Tacoma White Baja \| Mercari | hot wheels 207 20 toyota tacoma baja | hot wheels 207 20 toyota tacoma baja white #207 |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | 2024 Hot Wheels 90s Street Scene Nissan 300ZX Twin Turbo 3/5 - Free Protector | 2024 Hot Wheels 90s Street Scene Nissan 300ZX Twin Turbo 3/5 - Free Protector | 2024 hot wheels 90s street scene nissan 300zx twin turbo protector | hot wheels 90s street scene nissan 300zx twin turbo free 2024 3/5 |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | 2019 Hot Wheels Range Rover Velar Factory Fresh 4/10 #237/250 | 2019 Hot Wheels Range Rover Velar Factory Fresh 4/10 #237/250 | 2019 hot wheels range rover velar factory fresh | hot wheels range rover velar factory fresh 237 250 2019 #237 4/10 |
| `ui-scan-f2c97ce7-17d1-400b-9b4c-fecd1e8ae891` | Hot Wheels Premium 2-Pack (2024) Ford Bronco R & '17 Ford F-150 Raptor | Hot Wheels Premium 2-Pack (2024) Ford Bronco R & '17 Ford F-150 Raptor | hot wheels premium pack ford bronco r 17 ford f 150 raptor | hot wheels pack ford bronco r 17 ford f 150 raptor 2024 premium |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | Planters - 1954 Studebaker 3R Truck by M2 Machines - Etsy Ireland | Planters - 1954 Studebaker 3R Truck by M2 Machines - Etsy Ireland | planters 1954 studebaker 3r truck by m2 machines | m2 machines planters 1954 studebaker 3r truck by etsy ireland |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | 2024 Hot Wheels Nissan Skyline RS KDR30 HW J-Imports Short Card 44/250 #1/10 | 2024 Hot Wheels Nissan Skyline RS KDR30 HW J-Imports Short Card 44/250 #1/10 | 2024 hot wheels nissan skyline rs kdr30 hw j imports short | hot wheels nissan skyline rs kdr30 hw j imports short 10 2024 #1 44/250 |
