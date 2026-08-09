# Evidence Decision Strictness Comparison

- Manifest: `services/agent/tests/fixtures/real-noisy-scans/manifest.json`
- Strict accepted: 96 / 1640 (5.9%)
- Balanced accepted: 962 / 1640 (58.7%)
- Strict rejected but balanced accepted: 856
- Balanced rejected but strict accepted: 0

Balanced keeps hard gates for wrong casting, lot/multipack, NFT/redemption, loose/opened, custom/modified, damaged/accessory/playset, conflicting year/color, Treasure Hunt/STH contamination, and Premium/Mainline mismatch. It relaxes missing series/color/variant wording into risk flags when the core casting identity still matches.

## Top strict rejection reasons

| Reason | Count |
|---|---:|
| `series_mismatch` | 1349 |
| `ambiguous_variant` | 512 |
| `color_variant_mismatch` | 508 |
| `wrong_casting` | 288 |
| `mainline_premium_mismatch` | 213 |
| `sth_th_contamination` | 195 |
| `year_mismatch` | 139 |
| `lot_or_multipack` | 54 |
| `custom_or_modified` | 51 |

## Top balanced rejection reasons

| Reason | Count |
|---|---:|
| `mainline_premium_mismatch` | 211 |
| `sth_th_contamination` | 184 |
| `wrong_casting` | 141 |
| `year_mismatch` | 139 |
| `color_variant_mismatch` | 132 |
| `lot_or_multipack` | 54 |
| `custom_or_modified` | 51 |
| `ambiguous_variant` | 1 |

## Changed rows sample

| Case | Evidence | Amount | Strict | Balanced | Title | Balanced risk flags |
|---|---|---:|---|---|---|---|
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `16417412996342978982` | 12.99 | false | true | Hot Wheels '70 Chevelle SS Wagon Wagons New 2026 | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_color, missing_expected_series, missing_expected_variant |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `736032925604062292` | 14.99 | false | true | Hot Wheels 1970 Chevrolet Chevelle SS Wagon Yenko Diecast Model Car | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_color, missing_expected_series, missing_expected_variant |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `8497912627003396478` | 13.29 | false | true | Hot Wheels '70 Chevelle SS Wagon | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_color, missing_expected_series, missing_expected_variant |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `15538222313626011346` | 10.99 | false | true | Hot Wheels '70 Chevelle SS Wagon Toy Car | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_color, missing_expected_series, missing_expected_variant |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `5052865886389921243` | 5.00 | false | true | Hot Wheels 2009 New Models: 1970 Chevrolet Chevelle SS Station Wagon | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_color, missing_expected_series, missing_expected_variant |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `10736615184267505882` | 21.50 | false | true | Hot Wheels '70 Chevelle SS Wagon Metalflake Dark Blue HW Wagons Die-Cast Car | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `10845872058708326710` | 24.33 | false | true | Hot Wheels 1970 Chevrolet Chevelle SS Wagon-Blue With White Stripes-2009 Long Card -Hard to Find Collector Miniature Model 1/64 | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `7272071633128267253` | 10.00 | false | true | Hot Wheels '70 Chevelle Ss Wagon | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_color, missing_expected_series, missing_expected_variant |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `7700378905646771697` | 5.39 | false | true | Hot Wheels Car Culture Fast Wagon '70 Chevelle Ss Wagon (Waiting List) | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_color, missing_expected_series, missing_expected_variant |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `16849259429059391143` | 14.95 | false | true | Hot Wheels '70 Chevelle Ss Wagon Blue 111 111/250 2022 Hw Wagons 1/5 | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `5801650930945068441` | 8.95 | false | true | Read Hot Wheels '70 Chevelle Ss Wagon 2009 Models 019/190 W/ Package | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_color, missing_expected_series, missing_expected_variant |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `6911124768741452561` | 20.00 | false | true | Hot Wheels '70 Chevelle SS Wagon - Heritage (2015) | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_color, missing_expected_series, missing_expected_variant |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `5343385237668963280` | 3.99 | false | true | Hot Wheels '70 Chevelle Ss Wagon Blue 2009 Models In Package | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `15681538173965563202` | 12.00 | false | true | Mattel Other \| Hot Wheels '70 Chevelle Ss Wagon Hw Wagons \| Color: Blue/White \| Size: Os \| Lepetitdouche's Closet | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `10646009694294307473` | 10.98 | false | true | Hot Wheels 2009 New Models '70 Chevelle SS Wagon Toy Car | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_color, missing_expected_series, missing_expected_variant |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `8161954826852997529` | 10.88 | false | true | Hot Wheels '70 Chevelle SS Wagon HW Wagons Blue/White | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `17866587962926749463` | 1.00 | false | true | Hot Wheels Birthday Burner Treasure Hunt Celebration Racers Series | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `14407697423621877044` | 10.00 | false | true | 2025 Hot Wheels Treasure Hunt Birthday Burner - Hw Celebration Racers | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `15715949477590631018` | 5.95 | false | true | Hot Wheels Birthday Burner Treasure Hunt Celebration Racers Diecast Car | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `3843414775112341346` | 4.09 | false | true | Hot Wheels Treasure Hunt Birthday Burner - Hw Celebration Racers | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `7801067071240194858` | 5.99 | false | true | Hot Wheels 2025 Treasure Hunt Birthday Burner White Celebration Racers | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `5572553328135451887` | 6.99 | false | true | Hot Wheels Treasure Hunt Birthday Burner - Celebration Racers | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `9128795727629749194` | 5.00 | false | true | Hot Wheels Happy Birthday Burner Treasure Hunt | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `3746098298992225454` | 9.99 | false | true | 1998 Hot Wheels Artistic License Alien # 729 | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series, missing_expected_variant |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `6423437624783338400` | 5.00 | false | true | Vintage NEW NOS Hot Wheels #729 Alien Artistic License Series Diecast Car 1998 | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series, missing_expected_variant |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `13189265443208233300` | 2.49 | false | true | 1998 Hot Wheels Artistic License 1/4 White Alien 1/64 Collector 729 | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series, missing_expected_variant |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `10631415400727973077` | 1.99 | false | true | Hot Wheels White Alien Car 729 1998 | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series, missing_expected_variant |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `16739922889722660717` | 7.00 | false | true | 1998 Hot Wheels 729 Artistic License Series 1/4 Alien White W/chrome 3 | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series, missing_expected_variant |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `1392109814650934383` | 9.62 | false | true | 1998 Hot Wheels #729 Artistic License Series 1/4 ALIEN White w/Chrome 3 Spokes | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series, missing_expected_variant |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `18189543061974593142` | 9.42 | false | true | Hot Wheels 1996/1998 Alien Collector #390/#729 | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series, missing_expected_variant |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `16377861442189717345` | 9.99 | false | true | 1996 Space Series Alien 3/4 390 - Hot Wheels | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `16878637130862781916` | 4.99 | false | true | Hot Wheels 1996 Space Series Alien 3 Of 4 Collector 390 | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `7684766711600510869` | 10.78 | false | true | Hot Wheels 1996 Space Series 390 Alien Blue & White Hw Logo On Top | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `18119661963599551920` | 10.78 | false | true | Hot Wheels 1996 Space Series 390 Alien Blue & White Hw Logo On Side | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `4171443821539674104` | 5.42 | false | true | Hot Wheels 1996 Space Series 3/4 Alien White 5sp Collector 390 | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `16855626716113241507` | 10.00 | false | true | 1998 Hot Wheels Alien 729/white/hw Artistic License | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series, missing_expected_variant |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `3744770996668014777` | 4.12 | false | true | 1996 Hot Wheels 390 Space Series 3/4 Alien Blue/white W/chrome 5 Spoke | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `14053860808583579150` | 3.00 | false | true | 1996 Hot Wheels 390 Space Series 3 Alien Ctc Card | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-74fcf754-8777-4592-86cc-5d86c0e5e219` | `10021346682688236559` | 11.95 | false | true | Surf Crate HW Showroom Hot Wheels *Buy 4, get * | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-74fcf754-8777-4592-86cc-5d86c0e5e219` | `3285868916722491372` | 8.99 | false | true | Surf Crate 2000 First Editions Hot Wheels *Buy 4, get * | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-74fcf754-8777-4592-86cc-5d86c0e5e219` | `9421546407982079165` | 10.00 | false | true | Hot Wheels Surf Crate Green car Truck 1/64 Die Cast Free USA Shipping | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `2573574020204522918` | 9.99 | false | true | Hot Wheels '62 Corvette Gasser HW Reverse Rake | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_color, missing_expected_series, missing_expected_variant |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `8848619197478340361` | 12.99 | false | true | Hot Wheels HW Drag Strip '62 Corvette Gasser Diecast Car | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_color, missing_expected_series, missing_expected_variant |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `10002848512951009716` | 4.58 | false | true | Hor Wheels 2021- '62 CORVETTE GASSER- HW Gassers- Red & White | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `2758000396066005634` | 14.03 | false | true | Hotwheels 62 corvette gasser | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_color, missing_expected_series, missing_expected_variant |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `15092917090325612736` | 9.75 | false | true | Error Hot Wheels 62 Corvette Gasser | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_color, missing_expected_series, missing_expected_variant |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `4448872038301686592` | 14.99 | false | true | 1:64 Hot Wheels 62 Corvette Gasser Copper Diecast Car | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_color, missing_expected_series, missing_expected_variant |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `5279458201459615183` | 5.95 | false | true | Hot Wheels '62 Corvette Gasser (2021) "new" Excellent | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_color, missing_expected_series, missing_expected_variant |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `12852620239798239547` | 2.70 | false | true | Hot Wheels '62 Corvette Gasser Hw Gassers 1:64 Diecast Car Red White | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `9182408775140202620` | 16.40 | false | true | Hot Wheels '62 Corvette Gasser - HW Reverse Rake | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_color, missing_expected_series, missing_expected_variant |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `739103726339266670` | 29.99 | false | true | Hot Wheels 62 Corvette Gasser Chrome & Rare Smoke Grill | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_color, missing_expected_series, missing_expected_variant |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `2396464684105562347` | 5.00 | false | true | Hot Wheels 62 Corvette Gasser 174/250 | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_color, missing_expected_series, missing_expected_variant |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `12290288279468814561` | 11.99 | false | true | Hot Wheels '62 Corvette Gasser - Gassers Series 3/5, Red | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_series |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `5253404079741205046` | 2.75 | false | true | Hot Wheels ‘62 Corvette Gasser | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_color, missing_expected_series, missing_expected_variant |
| `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | `2072929002396442525` | 11.99 | false | true | 2026 Hot Wheels Nissan Skyline GT-R (BNR34) 1:64 | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_color, missing_expected_series, missing_expected_variant |
| `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | `8563188410638580822` | 14.99 | false | true | 2026 Hot Wheels Nissan Skyline Gt-r (bnr34) 1:64 | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_color, missing_expected_series, missing_expected_variant |
| `ui-scan-52ba4511-fa35-4e75-b2ab-4f35db27610a` | `16636046074700400064` | 5.90 | false | true | Hot Wheels Ground FX Animal Diecast Vehicle | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_variant |
| `ui-scan-52ba4511-fa35-4e75-b2ab-4f35db27610a` | `17183994505027072483` | 10.00 | false | true | Hot Wheels The Muppets Animal Ground FX | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_variant |
| `ui-scan-52ba4511-fa35-4e75-b2ab-4f35db27610a` | `11600930124612913468` | 41.02 | false | true | hot wheels ground fx, [red] the muppets 5/5 | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_variant |
| `ui-scan-52ba4511-fa35-4e75-b2ab-4f35db27610a` | `11524485412930255614` | 6.77 | false | true | Mattel 2020 Hot Wheels The Muppets Animal Ground FX - New Toys & Collectibles \| Color: Red | identity_derived_balanced, accepted_balanced_identity_match, missing_expected_variant |
