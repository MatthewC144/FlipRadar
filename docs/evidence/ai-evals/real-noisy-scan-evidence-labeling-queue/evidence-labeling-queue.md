# Real Noisy Scan Evidence Labeling Queue

- Manifest: `services/agent/tests/fixtures/real-noisy-scans/manifest.json`
- Included cases: 51
- Excluded cases: 4
- Evidence rows: 812
- Cases without evidence: 9

Fill `human_expected_accepted` with `true` or `false`.

Recommended rejection reasons:

- `wrong_casting`
- `wrong_series_or_variant`
- `lot_or_multipack`
- `loose_vs_carded_mismatch`
- `accessory_or_playset`
- `duplicate_listing`
- `price_outlier`
- `unclear_or_ambiguous`

Do not mark a row accepted just because the provider accepted it. Use the human expected identity columns as the source of truth.

## Cases without evidence

- `ui-scan-c515cf2a-a3fe-45f5-9eb6-439b4cc1f4ce`
- `ui-scan-ce94c79c-216a-4704-974f-46c19d5a273a`
- `ui-scan-82b18902-b4d1-43da-8e78-74c928038c8c`
- `ui-scan-5b5d7152-42ea-42cf-bbaf-360395bc8da2`
- `ui-scan-effa5c4f-99e2-4f59-b980-78eaefebb84e`
- `ui-scan-27e506f5-3603-4e8b-8b60-d1f43596e3b4`
- `ui-scan-251763c1-7fca-4ca2-a02d-1aedf699f4e6`
- `ui-scan-d9599078-3553-4c43-8025-d9e3b09a8ef5`
- `ui-scan-afecd2a8-c573-4ea1-8609-76a6771e1f29`

## Evidence rows

| Case | Evidence | Price | Expected identity | Title | Human accepted |
|---|---|---:|---|---|---|
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `16417412996342978982` | $12.99 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels '70 Chevelle SS Wagon Wagons New 2026 |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `736032925604062292` | $14.99 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels 1970 Chevrolet Chevelle SS Wagon Yenko Diecast Model Car |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `8497912627003396478` | $13.29 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels '70 Chevelle SS Wagon |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `15295581867809057309` | $6.99 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels Premium Car Culture Fast Wagons '70 Chevelle SS Wagon |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `15538222313626011346` | $10.99 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels '70 Chevelle SS Wagon Toy Car |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `16290093466976982783` | $7.64 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels Premium: '70 Chevelle SS Wagon |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `14212053624306811536` | $39.99 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels '70 Chevelle SS Wagon (Super Treasure Hunt) 2012 - 132/247 |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `5052865886389921243` | $5.00 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels 2009 New Models: 1970 Chevrolet Chevelle SS Station Wagon |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `10736615184267505882` | $21.50 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels '70 Chevelle SS Wagon Metalflake Dark Blue HW Wagons Die-Cast Car |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `13988142381416361775` | $5.00 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels HW Wagons 1/5 (2021) Purple '70 Chevelle SS Wagon Car |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `10845872058708326710` | $24.33 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels 1970 Chevrolet Chevelle SS Wagon-Blue With White Stripes-2009 Long Card -Hard to Find Collector Miniature Model 1/64 |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `7272071633128267253` | $10.00 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels '70 Chevelle Ss Wagon |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `7700378905646771697` | $5.39 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels Car Culture Fast Wagon '70 Chevelle Ss Wagon (Waiting List) |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `4415127107125313405` | $10.00 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels 2026 Mainline Wagons '70 Chevelle Ss Wagon White 110/250 |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `10972011928659775389` | $24.32 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels 1970 Chevrolet Chevelle SS Wagon-Orange With Black Flames-2012 Long Card-Hard to Find Collector Miniature Model 1/64 |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `17290736797285347471` | $8.99 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels '70 Chevelle SS Wagon - Mainline (2014) 245/250 |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `16178937230073952075` | $13.99 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels Set - '70 Chevelle Ss Wagon Set-hw Wagons. Red / Blue |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `12591805762349875658` | $3.00 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels - '70 Chevelle SS Wagon: HW Dardevils #1/5 (2018) *Red Edition* |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `1603105186940777647` | $16.03 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels 2022 - '70 Chevelle Ss Wagon - Red - Hw Wagons - 1/5 |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `16849259429059391143` | $14.95 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels '70 Chevelle Ss Wagon Blue 111 111/250 2022 Hw Wagons 1/5 |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `11177595580932376329` | $9.99 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels '70 Chevelle SS Wagon - Mainline (2022) 111/250 |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `5801650930945068441` | $8.95 | Hot Wheels '70 Chevelle SS Wagon blue | Read Hot Wheels '70 Chevelle Ss Wagon 2009 Models 019/190 W/ Package |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `6911124768741452561` | $20.00 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels '70 Chevelle SS Wagon - Heritage (2015) |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `17340167429418436647` | $4.99 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels Hw Wagons '70 Chevelle Ss Wagon Red 1:64 Diecast Car |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `1956410988351533603` | $1.99 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels 2026 NEW Case E '70 Chevelle SS Wagon |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `5343385237668963280` | $3.99 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels '70 Chevelle Ss Wagon Blue 2009 Models In Package |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `15681538173965563202` | $12.00 | Hot Wheels '70 Chevelle SS Wagon blue | Mattel Other \| Hot Wheels '70 Chevelle Ss Wagon Hw Wagons \| Color: Blue/White \| Size: Os \| Lepetitdouche's Closet |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `10646009694294307473` | $10.98 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels 2009 New Models '70 Chevelle SS Wagon Toy Car |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `8161954826852997529` | $10.88 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels '70 Chevelle SS Wagon HW Wagons Blue/White |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `10529813665935752815` | $11.95 | Hot Wheels '70 Chevelle SS Wagon blue | Chevelle SS Wagon 70 Hot Wheels *Compra 4 y obtén un 50% de descuento* |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `3080146390991282958` | $17.99 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels '70 Chevelle Ss Wagon-custom |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `8349441738579003578` | $12.00 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels 2009 Models '70 Chevelle Ss Wagon Yellow 019/190 N4022 |  |
| `ui-scan-d82cc222-caa5-4554-8141-63999ab392de` | `7325125822558583043` | $3.00 | Hot Wheels '70 Chevelle SS Wagon blue | Hot Wheels - '70 Chevelle SS Wagon: HW Flames #3/10 - #56/250 (2019) *Dark Gray* |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `17866587962926749463` | $1.00 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels Birthday Burner Treasure Hunt Celebration Racers Series |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `14407697423621877044` | $10.00 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | 2025 Hot Wheels Treasure Hunt Birthday Burner - Hw Celebration Racers |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `15715949477590631018` | $5.95 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels Birthday Burner Treasure Hunt Celebration Racers Diecast Car |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `16857447025471076127` | $16.36 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels Birthday Burner (Caça ao Tesouro) - HW Celebration Racers |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `11699914842463598139` | $6.99 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels 2025 Short Card Hw Celebration Racers Birthday Burner Th |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `8214903661849873431` | $3.99 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels Birthday Burner Celebration Series 8/10 |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `16075348270141064595` | $9.99 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | 2025 Hot Wheels Birthday Burner Rth Series Hw Celebration Racer |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `11936599697923181096` | $19.99 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels 2025 Case Treasure Hunt Birthday Burner Celebration |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `3843414775112341346` | $4.09 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels Treasure Hunt Birthday Burner - Hw Celebration Racers |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `11922819209141800117` | $31.99 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels Birthday Burner 8/10 Hw Celebration Racers Mattel 146 Cars |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `7801067071240194858` | $5.99 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels 2025 Treasure Hunt Birthday Burner White Celebration Racers |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `14429376983430319899` | $1.99 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels Birthday Burner |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `16141934999224678414` | $11.00 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | 2025 Hot Wheels Treasure Hunt 143 Hw Celebration Racers 5/10 Birthday |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `6010788276953935481` | $2.99 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels Birthday Burner Celebration Racers Series 8/10 |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `4336430854622503734` | $20.00 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels Celebration Racer/Birthday Burner |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `5572553328135451887` | $6.99 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels Treasure Hunt Birthday Burner - Celebration Racers |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `5391850307927844479` | $20.00 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Mattel Toys \| Hot Wheels Birthday Burner Hw Celebration Racers Car Nwt \| Color: Green/Pink \| Size: Osb \| Gemini6480's Closet |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `1291639359220644439` | $12.99 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | 2025 Hot Wheels Hw Celebration Racers 5/10 Hw Treasure Hunt Birthday |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `10110857735789335130` | $20.49 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels Celebration Racers Multi Color Birthday Burner Toy Vehicle |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `3199424273167630555` | $320.90 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels Birthday Burner *2067494018599 |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `2644832205509647619` | $29.90 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels Lets Race 8/10 Hw Celebration Racer Birthday Burner |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `13985191999454510303` | $28.90 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels Birthday Burner - Hw Celebration Racers 8/10 - Rare & |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `3614319992210258679` | $18.90 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels Birthday Burner#HW Celebration Racers#Pink#146/250 |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `9112190915651547360` | $15.00 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Mattel Toys \| Hot Wheels Celebration Racers Birthday Burner Car Nwt Mattel \| Color: Blue/Red \| Size: Osb \| Gemini6480's Closet |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `3575686937534094776` | $8.02 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels Celebration Racers Birthday Burner |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `9128795727629749194` | $5.00 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels Happy Birthday Burner Treasure Hunt |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `13711061863721040273` | $14.49 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | 2025 Hot Wheels Birthday Burner Treasure Hunt Case 143/250 |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `154937611913067044` | $25.99 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels Mainline P Case HW Celebration Racers Birthday Burner Pink #146 |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `14087681434549486255` | $4.68 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels Birthday Burner Hw Celebration Racers 146/250 |  |
| `ui-scan-992546b7-1b30-4f78-9298-1eeaa17cdf76` | `7715197647080299346` | $4.30 | 2025 hot wheels  Treasure Hunt birthday burner Factory Sealed | Hot Wheels Birthday Burner HW Celebration Races Series Case |  |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `3746098298992225454` | $9.99 | Hot Wheels Alien Space Series | 1998 Hot Wheels Artistic License Alien # 729 |  |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `6423437624783338400` | $5.00 | Hot Wheels Alien Space Series | Vintage NEW NOS Hot Wheels #729 Alien Artistic License Series Diecast Car 1998 |  |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `13189265443208233300` | $2.49 | Hot Wheels Alien Space Series | 1998 Hot Wheels Artistic License 1/4 White Alien 1/64 Collector 729 |  |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `10631415400727973077` | $1.99 | Hot Wheels Alien Space Series | Hot Wheels White Alien Car 729 1998 |  |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `16739922889722660717` | $7.00 | Hot Wheels Alien Space Series | 1998 Hot Wheels 729 Artistic License Series 1/4 Alien White W/chrome 3 |  |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `1392109814650934383` | $9.62 | Hot Wheels Alien Space Series | 1998 Hot Wheels #729 Artistic License Series 1/4 ALIEN White w/Chrome 3 Spokes |  |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `18189543061974593142` | $9.42 | Hot Wheels Alien Space Series | Hot Wheels 1996/1998 Alien Collector #390/#729 |  |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `476245046738095099` | $5.99 | Hot Wheels Alien Space Series | Hot Wheels Alien 390 - 1996 Mainline B |  |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `18147171987522001873` | $7.70 | Hot Wheels Alien Space Series | 1998 Hot Wheels Alien 1 Of 4 Artistic License 729 W/t 3 Spoke Chrome |  |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `16377861442189717345` | $9.99 | Hot Wheels Alien Space Series | 1996 Space Series Alien 3/4 390 - Hot Wheels |  |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `16878637130862781916` | $4.99 | Hot Wheels Alien Space Series | Hot Wheels 1996 Space Series Alien 3 Of 4 Collector 390 |  |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `7684766711600510869` | $10.78 | Hot Wheels Alien Space Series | Hot Wheels 1996 Space Series 390 Alien Blue & White Hw Logo On Top |  |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `18119661963599551920` | $10.78 | Hot Wheels Alien Space Series | Hot Wheels 1996 Space Series 390 Alien Blue & White Hw Logo On Side |  |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `4171443821539674104` | $5.42 | Hot Wheels Alien Space Series | Hot Wheels 1996 Space Series 3/4 Alien White 5sp Collector 390 |  |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `16855626716113241507` | $10.00 | Hot Wheels Alien Space Series | 1998 Hot Wheels Alien 729/white/hw Artistic License |  |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `3744770996668014777` | $4.12 | Hot Wheels Alien Space Series | 1996 Hot Wheels 390 Space Series 3/4 Alien Blue/white W/chrome 5 Spoke |  |
| `ui-scan-703e69af-4cf0-4ffd-afea-7438a427947d` | `14053860808583579150` | $3.00 | Hot Wheels Alien Space Series | 1996 Hot Wheels 390 Space Series 3 Alien Ctc Card |  |
| `ui-scan-74fcf754-8777-4592-86cc-5d86c0e5e219` | `14243956292079804563` | $7.50 | Hot Wheels 2000 First Editions Surf Crate | 1999 Hot Wheels "Surf Crate" Hot Rod |  |
| `ui-scan-74fcf754-8777-4592-86cc-5d86c0e5e219` | `10021346682688236559` | $11.95 | Hot Wheels 2000 First Editions Surf Crate | Surf Crate HW Showroom Hot Wheels *Buy 4, get * |  |
| `ui-scan-74fcf754-8777-4592-86cc-5d86c0e5e219` | `6547996968507574062` | $16.99 | Hot Wheels 2000 First Editions Surf Crate | Surf Crate Treasure Hunt '12 Hot Wheels *Buy 4, get * |  |
| `ui-scan-74fcf754-8777-4592-86cc-5d86c0e5e219` | `3285868916722491372` | $8.99 | Hot Wheels 2000 First Editions Surf Crate | Surf Crate 2000 First Editions Hot Wheels *Buy 4, get * |  |
| `ui-scan-74fcf754-8777-4592-86cc-5d86c0e5e219` | `9421546407982079165` | $10.00 | Hot Wheels 2000 First Editions Surf Crate | Hot Wheels Surf Crate Green car Truck 1/64 Die Cast Free USA Shipping |  |
| `ui-scan-74fcf754-8777-4592-86cc-5d86c0e5e219` | `1706738561160423553` | $3.95 | Hot Wheels 2000 First Editions Surf Crate | Vintage 1999 Hot Wheels Surf Crate Red & Gold White Surf Board |  |
| `ui-scan-74fcf754-8777-4592-86cc-5d86c0e5e219` | `6035675709400682036` | $9.95 | Hot Wheels 2000 First Editions Surf Crate | Vintage 1999 Hot Wheels First Edition Gold Surf Crate W/surfboard - |  |
| `ui-scan-74fcf754-8777-4592-86cc-5d86c0e5e219` | `15671234361801854813` | $3.00 | Hot Wheels 2000 First Editions Surf Crate | Hot Wheels ((1999 Release)) Surf Crate |  |
| `ui-scan-74fcf754-8777-4592-86cc-5d86c0e5e219` | `507211037562547465` | $3.80 | Hot Wheels 2000 First Editions Surf Crate | Hot Wheels - Surf Crate - 1999 - Purple - Toys & Collectibles |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `9570753448017776083` | $89.90 | Hot Wheels '62 Corvette Gasser Red | Hot Wheels Super Treasure Hunt 62 Corvette Gasser Sth |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `2573574020204522918` | $9.99 | Hot Wheels '62 Corvette Gasser Red | Hot Wheels '62 Corvette Gasser HW Reverse Rake |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `1691786017466936021` | $99.90 | Hot Wheels '62 Corvette Gasser Red | Hot Wheels Super Treasure Hunt 62 Corvette Gasser Sth ️ |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `8848619197478340361` | $12.99 | Hot Wheels '62 Corvette Gasser Red | Hot Wheels HW Drag Strip '62 Corvette Gasser Diecast Car |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `16317111198524392865` | $35.00 | Hot Wheels '62 Corvette Gasser Red | Hot Wheels 2025 Super Treasure Hunt '62 Corvette Gasser Sth |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `5811695561392480025` | $113.68 | Hot Wheels '62 Corvette Gasser Red | 2025 Hot Wheels RLC Factory Sealed '62 Corvette Gasser Super Treasure Hunt |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `10553224245449201433` | $175.12 | Hot Wheels '62 Corvette Gasser Red | Hot Wheels Super Treasure Hunt 62 Corvette Gasser |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `10002848512951009716` | $4.58 | Hot Wheels '62 Corvette Gasser Red | Hor Wheels 2021- '62 CORVETTE GASSER- HW Gassers- Red & White |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `16260904412788614622` | $60.99 | Hot Wheels '62 Corvette Gasser Red | 2025 Hot Wheels '62 Corvette Gasser Super Treasure Hunt Sth |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `2758000396066005634` | $14.03 | Hot Wheels '62 Corvette Gasser Red | Hotwheels 62 corvette gasser |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `15092917090325612736` | $9.75 | Hot Wheels '62 Corvette Gasser Red | Error Hot Wheels 62 Corvette Gasser |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `11830075613650608543` | $34.99 | Hot Wheels '62 Corvette Gasser Red | Hot Wheels '62 Corvette Gasser (Super Treasure Hunt) 2025 - 182/250 |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `1502120357422311255` | $3.39 | Hot Wheels '62 Corvette Gasser Red | Hot Wheels 2022 Mainline HW Drag Strip Series Cars (International Card) - '62 Corvette Gasser 7/10 225/250 HCT12 |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `549921646508673475` | $59.95 | Hot Wheels '62 Corvette Gasser Red | Custom Hot Wheels - 62 Corvette Gasser - "THE STING" by Lance Norman |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `15144106460493258577` | $35.00 | Hot Wheels '62 Corvette Gasser Red | Hot Wheels '62 Corvette Gasser Super Treasure Hunt STH1 |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `4448872038301686592` | $14.99 | Hot Wheels '62 Corvette Gasser Red | 1:64 Hot Wheels 62 Corvette Gasser Copper Diecast Car |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `5981729635712332396` | $91.41 | Hot Wheels '62 Corvette Gasser Red | '62 Corvette Gasser CUSTOM Hot Wheels General Lee Dukes of Hazzard Series w/ RR |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `4785591856879921198` | $5.99 | Hot Wheels '62 Corvette Gasser Red | Hot Wheels '62 Corvette Gasser - Mainline (2023) 174/250 |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `17854806712605715927` | $44.99 | Hot Wheels '62 Corvette Gasser Red | 2025 62 Corvette Gasser Hw Super Treasure Hunt Chase Car Limited 1/64 |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `3452511561890970429` | $2.54 | Hot Wheels '62 Corvette Gasser Red | Hot Wheels 2022 Mainline HW Drag Strip Series Cars (Short Card) - '62 Corvette Gasser 7/10 225/250 |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `5279458201459615183` | $5.95 | Hot Wheels '62 Corvette Gasser Red | Hot Wheels '62 Corvette Gasser (2021) "new" Excellent |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `12852620239798239547` | $2.70 | Hot Wheels '62 Corvette Gasser Red | Hot Wheels '62 Corvette Gasser Hw Gassers 1:64 Diecast Car Red White |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `17370919617741031915` | $35.00 | Hot Wheels '62 Corvette Gasser Red | HOT WHEELS SUPER TREASURE HUNT 62 CORVETTE GASSER |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `9182408775140202620` | $16.40 | Hot Wheels '62 Corvette Gasser Red | Hot Wheels '62 Corvette Gasser - HW Reverse Rake |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `739103726339266670` | $29.99 | Hot Wheels '62 Corvette Gasser Red | Hot Wheels 62 Corvette Gasser Chrome & Rare Smoke Grill |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `2512519431958924017` | $5.00 | Hot Wheels '62 Corvette Gasser Red | Hot Wheels: '62 Corvette Gasser JBB08 HW Reverse Rake 4/5 Gray |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `2396464684105562347` | $5.00 | Hot Wheels '62 Corvette Gasser Red | Hot Wheels 62 Corvette Gasser 174/250 |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `12290288279468814561` | $11.99 | Hot Wheels '62 Corvette Gasser Red | Hot Wheels '62 Corvette Gasser - Gassers Series 3/5, Red |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `5813343460181507206` | $10.00 | Hot Wheels '62 Corvette Gasser Red | Gasser Custom 62 Corvette |  |
| `ui-scan-63b8ef7f-1eb2-42fc-ad62-a03babac6e41` | `5253404079741205046` | $2.75 | Hot Wheels '62 Corvette Gasser Red | Hot Wheels ‘62 Corvette Gasser |  |
| `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | `11110886080071019212` | $24.99 | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case | Hot Wheels 2026 NEW Case K Nissan Skyline GT-R (BNR34 |  |
| `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | `17921134032966324581` | $24.99 | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case | Hot Wheels 2026 NEW Case K Nissan Skyline GT-R (BNR34) SC |  |
| `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | `988117681904827642` | $9.99 | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case | 2026 Hot Wheels Nissan Skyline Gtr (bnr34) K Case,plastic Protector |  |
| `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | `14330581218702036172` | $39.90 | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case | Hot Wheels 2026 Case K Nissan Skyline Gt-r (bnr34) Long Card |  |
| `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | `5328526316187065600` | $28.99 | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case | Hot Wheels 2026 Nissan Skyline Gt-r Bnr34 Case K Release Long Card Jdm |  |
| `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | `16927298118586887270` | $20.99 | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case | Hot Wheels 2026 K Case Nissan Skyline Gt-r (bnr34) Mainline |  |
| `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | `16538693885017278239` | $36.00 | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case | Hot Wheels 2026 K Case Nissan Skyline GT-R (BNR34 |  |
| `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | `10356818624557643332` | $69.99 | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case | Hot Wheels 2026 Case K Nissan Skyline Gt-r (bnr34) |  |
| `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | `15853032843617354955` | $39.90 | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case | Hot Wheels 2026 Case K Nissan Skyline Gt-r (bnr34) Blue Hw J-imports |  |
| `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | `9603500180478275326` | $22.99 | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case | Hot Wheels 2026 Case K Nissan Skyline Gt-r Bnr34 Sc Blue 1:64 Diecast |  |
| `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | `10939128430885982159` | $50.00 | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case | Hot Wheels 2026 Case K Nissan Skyline Gt-r Bnr34 Blue Jdm Mattel |  |
| `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | `3243596533848018966` | $11.00 | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case | 2026 Hot Wheels Nissan Skyline Gt-r Bnr34 K Case-new blue |  |
| `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | `12477325630993973466` | $19.90 | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case | 2026 Hot Wheels Blue Nissan Skyline Gt-r Bnr34 R34 K Case Ships In |  |
| `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | `2072929002396442525` | $11.99 | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case | 2026 Hot Wheels Nissan Skyline GT-R (BNR34) 1:64 |  |
| `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | `8563188410638580822` | $14.99 | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case | 2026 Hot Wheels Nissan Skyline Gt-r (bnr34) 1:64 |  |
| `ui-scan-36959286-f71c-4879-9a13-c918d4be177e` | `15364401635303930859` | $25.99 | 2026 Hot Wheels Nissan Skyline GTR (BNR34) K Case | 2026 K Case Hot Wheels J-imports Nissan Skyline Gt-r Bnr34 Starion |  |
| `ui-scan-52ba4511-fa35-4e75-b2ab-4f35db27610a` | `16636046074700400064` | $5.90 | 2020 Hot Wheels Disney  The Muppets Animal Ground FX | Hot Wheels Ground FX Animal Diecast Vehicle |  |
| `ui-scan-52ba4511-fa35-4e75-b2ab-4f35db27610a` | `17183994505027072483` | $10.00 | 2020 Hot Wheels Disney  The Muppets Animal Ground FX | Hot Wheels The Muppets Animal Ground FX |  |
| `ui-scan-52ba4511-fa35-4e75-b2ab-4f35db27610a` | `18442396588548243356` | $14.58 | 2020 Hot Wheels Disney  The Muppets Animal Ground FX | Hot Wheels Disney The Muppets Animal Ground FX 5/5 Jim Henson |  |
| `ui-scan-52ba4511-fa35-4e75-b2ab-4f35db27610a` | `11600930124612913468` | $41.02 | 2020 Hot Wheels Disney  The Muppets Animal Ground FX | hot wheels ground fx, [red] the muppets 5/5 |  |
| `ui-scan-52ba4511-fa35-4e75-b2ab-4f35db27610a` | `2462223256026488502` | $19.00 | 2020 Hot Wheels Disney  The Muppets Animal Ground FX | Mattel Hot Wheels Disney The Muppets Ground Fx collectible car |  |
| `ui-scan-52ba4511-fa35-4e75-b2ab-4f35db27610a` | `11524485412930255614` | $6.77 | 2020 Hot Wheels Disney  The Muppets Animal Ground FX | Mattel 2020 Hot Wheels The Muppets Animal Ground FX - New Toys & Collectibles \| Color: Red |  |
| `ui-scan-52ba4511-fa35-4e75-b2ab-4f35db27610a` | `3635349707019566128` | $11.50 | 2020 Hot Wheels Disney  The Muppets Animal Ground FX | 2021 Hot Wheels Disney The Muppets-animal 5/5 Ground Fx Red W/white 5 |  |
| `ui-scan-52ba4511-fa35-4e75-b2ab-4f35db27610a` | `12900288319528480541` | $17.00 | 2020 Hot Wheels Disney  The Muppets Animal Ground FX | Hot Wheels Disney The Muppets Animal Ground FX - New Toys & Collectibles \| Color: Red |  |
| `ui-scan-52ba4511-fa35-4e75-b2ab-4f35db27610a` | `7413932916201886607` | $11.77 | 2020 Hot Wheels Disney  The Muppets Animal Ground FX | Hot Wheels Ground Fx Animal 2019 1:64 The Muppets Disney Character Car |  |
| `ui-scan-52ba4511-fa35-4e75-b2ab-4f35db27610a` | `11914452904261240052` | $7.21 | 2020 Hot Wheels Disney  The Muppets Animal Ground FX | Hot Wheels THE MUPPETS GROUND FX & COOL-ONE - New Toys & Collectibles \| Color: Red |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `13246540876862290282` | $24.55 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | 2015 Hot Wheels '55 Chevy Bel Air Gasser 207∞ Orange;flame∞heat |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `9610494466148857508` | $17.00 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | Hot Wheels 55 Chevy Bel Air Gasser - 2015 Workshop Heat Fleet 207 - |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `4986590133630861930` | $10.99 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | Hot Wheels 55 Chevy Bel Air Gasser The Collector |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `17968126964478594690` | $17.62 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | 2015 Hot Wheels 207 Hw Workshop-heat Fleet '55 Chevy Bel Air Gasser |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `11506347632972640429` | $10.00 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | Hot Wheels Orange Heat Fleet '55 Chevy Bel Air Gasser HTF Hw Workshop 207/2501 |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `7639886263723747984` | $14.00 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | Hot Wheels ‘55 Chevy Bel Air Gasser Orange Heat Fleet Hw Workshop |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `1973365536305026932` | $34.00 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | 55 Chevy Bel Bel Air Hot Wheels Rlc 2018 HW Flames: '55 CHEVY BEL AIR GASSER – ORANGE TRACK DIECAST |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `11415078336777034168` | $7.00 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | Hot Wheels 207 Hw Workshop '55 Chevy Bel Air Gasser Orange W/5spoke |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `16707251577172168564` | $15.00 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | Hot Wheels Premium Collector Favorites '55 Chevy Bel Air Gasser Diecast Car |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `4619710804797721025` | $13.99 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | Hot Wheels Hw 2015 Flames 55 Chevy Bel Air Gasser Blue Orange 2/10 |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `16352025989640486102` | $54.99 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | Hot Wheels '55 Chevy Bel Air Gasser Red Line Club Car |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `14674236383183346256` | $7.95 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | Hot Wheels Hw Workshop '55 Chevy Bel Air Gasser Heat Fleet Orange |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `12485015791490218859` | $91.41 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | '55 CHEVY Bel Air Gasser CUSTOM Hot Wheels Dukes of Hazzard Series w/ RR |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `10653860518415085099` | $9.00 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | 2015 Hot Wheels 55 Chevy Bel Air Gasser Hw Flames 1:64 Scale With |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `12900094217250226045` | $15.00 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | Hot Wheels 55 Chevy Bel Air Gasser, 207/250 |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `14171000323370357131` | $7.95 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | 2015 Hot Wheels ‘55 Chevy Bel Air Gasser Hw Workshop/heat Fleet E2 |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `17739985180667697650` | $22.99 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | Hot Wheels 2015 Workshop ‘55 Chevy Bel Air Gasser |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `8150328808844293862` | $1500.00 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | Hot Wheels '55 Chevy Bel Air Gasser - RLC (2015) |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `835922104011582673` | $13.99 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | Hot Wheels '55 Chevy Bel Air Gasser Yellow HW Gassers |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `5072745486477736669` | $34.95 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | Hot Wheels Collectors RLC Exclusive 55 Chevy Bel Air Gasser |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `14775627964742795040` | $20.99 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | Hot Wheels ‘55 Chevy Bel Air Gasser 207 Hw '15 Workshop-heat Fleet |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `293439783977645993` | $25.99 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | 2015 Hot Wheels Zamac 207 Workshop-heat Fleet '55 Chevy Bel Air Gasser |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `15737468946473991999` | $57.95 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | Hot Wheels Legends Tour '55 Chevy Bel Air Gasser |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `7902900348073479313` | $90.00 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | 55 Chevy Bel Air Gasser Hot Wheels In Hand Limited |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `385215258224248028` | $5.99 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | Hot Wheels '55 Chevy Bel Air Gasser - Mainline (2024) 63/250 |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `15366905132641976670` | $26.99 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | Hot Wheels Car Culture Hw Redliners '55 Chevy Bel Air Gasser Orange |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `1858197137125287486` | $20.00 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | Hot Wheels Hw Redliners '55 Chevy Bel Air Gasser 1:64 Orange |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `18042556970460673922` | $69.99 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | Hot Wheels Edición Coleccionista 2018 Chevy Bel Air Gasser '55 |  |
| `ui-scan-a5ab7ace-fc75-43d0-bf09-b2bad1c0c9ed` | `14844490341040616054` | $19.99 | Hot Wheels '55 CHEVY BEL AIR GASSER Orange | Hot Wheels '55 Chevy Bel Air Gasser Vehicle |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `11686950146053421537` | $6.00 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | Hot Wheels 2012 Angry Birds Minion Pig Hw Imagination 35/247 |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `6026237931677576806` | $10.00 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | Hot Wheels Angry Birds Minion Pig 2012 |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `8736840925864785332` | $6.25 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | 2012 Hot Wheels 35 Models 35/50 Angry Birds Minion Pig Green W/chrome |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `12470428389697689447` | $5.00 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | Hot Wheels 2012 Models 35 Angry Birds Minion Pig |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `11793646551554975592` | $2.99 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | Angry Birds Minion Pig '14 Hot Wheels 81/250 Green Vehicle |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `4530663568655454962` | $16.99 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | Hot Wheels Angry Birds Minion Pig 35/247 - 2012 Mainline A |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `12165189597077819328` | $8.00 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | Hot Wheels 2012 Hw Imagination Angry Birds Minion Green Pig 35/247 Noc |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `5517399077765219005` | $8.00 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | Hot Wheels #35 HW Imagination ANGRY BIRDS MINION PIG Green w/Chrome 5 Sp |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `10305056836890060925` | $9.99 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | 2012 Hot Wheels 35 Models 35 /50 Angry Birds Minion Pig Factory Seal |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `8096838088131724619` | $4.99 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | 2012 Hot Wheels 35 Models 35 /50 Angry Birds Minion Pig Green B145 |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `16727192017506590488` | $3.50 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | Hot Wheels 2012 Models Angry Birds Minion Pig 35/50 35/247 |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `5114973848300318092` | $2.99 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | 2012 Hot Wheels Models Angry Birds Minion Pig First Edition Right |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `816328263337286628` | $9.49 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | Hot Wheels 2012 New Models Angry Birds Minion Pig |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `5314264378707767353` | $5.99 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | 2012 Hot Wheels ANGRY BIRDS MINION PIG |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `5061616675914825751` | $6.23 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | Hot Wheels 2012 Models Angry Birds Minion Pig |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `12440236899461871286` | $6.00 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | 2012 Hot Wheels Angry Birds Minion Pig Models Series |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `3245736891768502442` | $13.95 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | 2012 Hot Wheels Angry Birds Minion Pig, Hw 35, 1st Release Model, Nice |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `9131277757106618514` | $5.65 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | Hot Wheels Angry Birds Minion Pig |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `16380164443969034228` | $13.00 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | Mattel -2012.Angry Birds.minion Pig .Hot Wheels - New Toys & Collectibles \| Color: Green |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `13278246638694707132` | $9.99 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | Hot Wheels Hw Imagination 2012 Green Angry Birds Minion Pig |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `2782479169614794871` | $19.00 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | Hot Wheels Angry Birds Red Bird & Minion Pig |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `7018838104900984621` | $10.44 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | Hot Wheels Minion Pig New Car - Toys & Collectibles \| Color: Gold |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `17171376061066064109` | $5.99 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | Hot Wheels Angry Birds Minion Pig 2012 Hw Premiere |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `9662169095553809204` | $3.50 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | Hot Wheels Angry Birds Minion Pig HW Imagination Diecast Car |  |
| `ui-scan-36ce2013-d263-4ec8-bae0-414a36fb9647` | `6445581059707432934` | $5.00 | Hot Wheels 2012 ANGRY BIRDS MINION PIG | Angry Birds Hot Wheels 2012 Models Angry Birds Minion Pig 2011 Mattel |  |
| `ui-scan-ecfcacca-7507-4700-828c-4177e41c3719` | `11502519514562009428` | $4.99 | 2026 Hot Wheels Silver Series Pantone  Blue Nissan Fairlady Z | 2026 Hot Wheels Silver Series ~ Pantone 533 - Nissan Fairlady Z #1/6 |  |
| `ui-scan-ecfcacca-7507-4700-828c-4177e41c3719` | `4532580722779585380` | $13.99 | 2026 Hot Wheels Silver Series Pantone  Blue Nissan Fairlady Z | Hot Wheels Silver Series 2026 Pantone 533 Nissan Fairlady Z 1/6 |  |
| `ui-scan-ecfcacca-7507-4700-828c-4177e41c3719` | `4431786801974977429` | $5.99 | 2026 Hot Wheels Silver Series Pantone  Blue Nissan Fairlady Z | Hot Wheels Silver Series Nissan Fairlady Z 2026 Pantone 533 |  |
| `ui-scan-ecfcacca-7507-4700-828c-4177e41c3719` | `12674440591835163649` | $3.25 | 2026 Hot Wheels Silver Series Pantone  Blue Nissan Fairlady Z | 2026 Hot Wheels Silver Series Nissan FairlLady Z Blue Variant Pantone 533 |  |
| `ui-scan-ecfcacca-7507-4700-828c-4177e41c3719` | `12800961431907695280` | $3.49 | 2026 Hot Wheels Silver Series Pantone  Blue Nissan Fairlady Z | 2026 Hot Wheels Nissan Fairlady Z Pantone 533 Silver Series Blue 1/6 |  |
| `ui-scan-ecfcacca-7507-4700-828c-4177e41c3719` | `2734200327800437164` | $5.99 | 2026 Hot Wheels Silver Series Pantone  Blue Nissan Fairlady Z | Hot Wheels • Silver Series • Pantone • Nissan Fairlady Z • 2026 |  |
| `ui-scan-ecfcacca-7507-4700-828c-4177e41c3719` | `18387228277587816395` | $18.99 | 2026 Hot Wheels Silver Series Pantone  Blue Nissan Fairlady Z | 2026 Hot Wheels Silver Series PANTONE SERIES NISSAN FAIRLADY Z |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `16396915197879623935` | $1.99 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | Hot Wheels Nissan Leaf Nismo RC_02 |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `7564711486322398338` | $11.99 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | Hot Wheels Nissan Leaf Nismo Rc_02 Lime Green 168 - 2025 Hw Ev - |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `1177512145373845691` | $11.90 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | Hot Wheels HW Modified Nissan Leaf Nismo Rc_02 Vehicle |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `13296911646760508652` | $5.99 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | Hot Wheels Nissan Leaf NISMO RC_02 (Treasure Hunt) 2025 - 168/250 |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `17893423200498861708` | $10.99 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | Hot Wheels HW Green Speed Nissan Leaf Nismo RC_02 Diecast Car |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `6951526601664531375` | $12.99 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | Hot Wheels Nissan Leaf NISMO RC_02 - 2025 HW EV - Treasure Hunt |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `968514788641163499` | $8.99 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | Nissan Leaf Nismo RC_02 HW Green Speed Hot Wheels *Buy 4, get * |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `541128637836045087` | $9.99 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | 2025 Hot Wheels Nissan Leaf Nismo Rc_02 Lime Green Hw Ev - Treasure |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `2751418653192927091` | $15.00 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | 2025 Hot Wheels Nissan Leaf Nismo Rc_02 Lime Green 168 Hw Ev, Treasure |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `13751005179270999882` | $14.99 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | 2025 Hot Wheels Sealed Nissan Leaf Nismo Rc_02 Mainline Case J Rth |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `8940991666607173980` | $3.46 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | Hot Wheels Nissan Leaf Nismo RC_02 Modified Series 4/5 |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `17649625602610927631` | $1.99 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | Hot Wheels - Nissan Leaf Nismo RC_02 |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `4989574051570978591` | $5.00 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | 2025 Hot Wheels Nissan Leaf Nismo Rc 02 Lime Green 168 - Hw Ev - |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `2927515920914082263` | $10.99 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | Hot Wheels HW Modified Nissan Leaf Nismo Rc_02 Car |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `4891392407112027813` | $16.39 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | Hot Wheels Nissan Leaf Nismo RC_02 - ¡Precisión de carrera eléctrica en miniatura! |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `7631472068982425056` | $12.00 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | Hot Wheels Treasure Hunt 2025 J Case Nissan Leaf Nismo Rc_02 Hw Ev |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `15369903192775054056` | $4.99 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | 2025 Hot Wheels Green Nissan Leaf Nismo Rc_02 Treasure Hunt 10/10 Hw |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `11363837243648014019` | $12.00 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | Hot Wheels Nissan Leaf Nismo Rc_02 Hw Green Speed 2/5 100/250 Red New \| Color: Red \| Size: Osbb \| Pm-41013889's Closet |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `6176371389898010265` | $1.99 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | Hot Wheels 2025 Nissan Leaf Nismo Rc-02 168/250 Hw Ev 10/10 |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `12358911861228402740` | $9.99 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | Hot Wheels Nissan Leaf Nismo Rc_02 (Red) 2022 HW Green Speed |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `745415207616493172` | $6.00 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | Hot Wheels 2025 J Case Treasure Hunt Ev Nissan Leaf Nismo Rc_02 |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `12735283649001823905` | $11.00 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | Hot Wheels Nissan Leaf Nismo RC 02 Diecast blue1 |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `8506761231349041063` | $7.00 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | 2025 Hot Wheels Treasure Hunt 91 Hw Ev 10/10 Nissan Leaf Nismo Rc_02 |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `12018545573125678977` | $2.54 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | Hot Wheels 2022 Mainline HW Green Speed Series Cars (Short Card) - Nissan Leaf Nismo RC_02 2/5 100/250 |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `10217676227071161061` | $6.00 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | 2025 Hot Wheels Nissan Leaf Nismo Rc_02 (lime Green) 168 Treasure Hunt |  |
| `ui-scan-78980d42-fbc0-40ef-ba33-01283b2f2643` | `14841687873246517582` | $21.99 | 2025 Hot Wheels Treasure Hunt NISSAN LEAF NISMO RC | Hot Wheels Nissan Leaf Nismo Rc_02 Diecast Car 168/250 Hw Ev |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `18384764381604453200` | $5.99 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | Hot Wheels Porsche 911 Carrera Rs 2.7 46/250 - Red - 2024 Mainline A |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `963829962950583575` | $3.50 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | Hot Wheels 2024 Factory Fresh Series Porsche 911 Carrera RS 2.7 |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `3204217080475664840` | $5.00 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | Hot Wheels 2024 Porsche 911 Carrera Rs 2.7 Red 46/250 Htd08 F. |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `15933536810214827640` | $3.75 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | 2024 Hot Wheels Red Porsche 911 Carrera Rs 2.7 4/10 Factory Fresh |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `3326206570387692778` | $11.99 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | 2024 Hot Wheels Factory Fresh Porsche 911 Carrera Rs 2.7 Red Diecast 2 |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `11977519303556302068` | $10.00 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | Hot Wheels Toys \| 2024 Hot Wheels Porsche 911 Carrera Rs 2.7 Red Sports 46/250 Factory Fresh 4/10 \| Color: Red \| Size: Osg \| Lynn_Threatt's Closet |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `3156864541816395497` | $8.08 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | Hot Wheels Porsche 911 Carrera Rs 2.7 Htd08 Factory Fresh Red |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `8688098836818734767` | $7.70 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | Porsche 911 Carrera RS 2.7 Red #46 BMW 507 #120 Lucid Air #97 Alfa Romeo GTV6 3.0 #98 Hot Wheels Factory FRESH New Sealed |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `15508306975187876834` | $5.97 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | Hot Wheels Porsche 911 Carrera Rs 2.7 Red 2024 Factory Fresh Factory |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `12245531078151155110` | $14.02 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | 2024 Hot Wheels 46/250 Htd08 Porsche 911 Carrera Rs 2.7 Factory Fresh |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `8630576960955870439` | $7.20 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | Hot Wheels 2024 Factory Fresh • Porsche 911 Carrera Rs 2.7 • Red Car |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `4508628055525909131` | $3.00 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | Hot Wheels 2024 Factory Fresh Series Red Porsche 911 Carrera Rs 2.7 |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `17522293545510425190` | $3.50 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | 2024 Hot Wheels Porsche 911 Carrera Rs 2.7 Red 46/250 Factory Fresh |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `16680649072468337505` | $3.97 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | Hot Wheels 2024 Factory Fresh Porsche 911 Carrera Rs 2.7 Red |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `1416304172603144784` | $7.00 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | Hot Wheels 2024 Porsche 911 Carrera Rs 2.7 Factory Fresh Red |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `6219959043241822019` | $9.99 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | Hot Wheels 2024 Red Porsche 911 Carrera Rs 2.7 46/250 Factory Fresh |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `11932705822996180927` | $8.00 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | Hot Wheels Toys \| Porsche Carrera 911 Rs 2.7 Hot Wheels Toy Car - Die-Cast Collector Vehicle \| Color: Red \| Size: 911 Carrera \| Posh_Pudding's Closet |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `8797531021537976695` | $2.40 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | 2024 Hot Wheels Porsche 911 Carrera Rs 2.7 Red Factory Fresh 4/10 |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `3823042933992701536` | $8.00 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | Hot Wheels Pair Porsche 911 Carrera RS 2.7 Red/YellowFactory Fresh 4/10 #461 |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `761169106160293732` | $15.00 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | 2024 Hot Wheels Porsche 911 Carrera Rs 2.7 Red Hw Factory Fresh 4/10 |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `6228821690292240547` | $15.00 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | Hot Wheels 2024 Porsche 911 Carrera Rs 2.7 Red Hw Factory Fresh 4/10 |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `6879073354396135720` | $5.00 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | Hot Wheels 2024 - Porsche 911 Carrera Rs 2.7 - Factory Fresh - Red |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `7384730523150077492` | $9.95 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | 2024 Hot Wheels Red Porsche 911 Carrera Rs 2.7 46/250 Factory Fresh |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `2858956753388365699` | $11.99 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | Hot Wheels Porsche 911 Carrera Rs 2.7 Red 46 46/250 - 2024 Factory |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `16017762377493301192` | $11.99 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | 2024 Hot Wheels 46 Factory Fresh 4/10 Porsche 911 Carrera Rs 2.7 Red |  |
| `ui-scan-78a2b02a-cf4f-4f61-96af-e40f952455a6` | `11627791993814825575` | $15.00 | Hot Wheels Porsche 911 Carrera RS 2.7 Red | Hot Wheels 2024 Porsche 911 Carrera RS 2.7 Red |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `15589518113481964855` | $9.69 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | Hot Wheels '67 Chevy C10 Die-Cast Vehicle |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `15548925204119945773` | $50.00 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | 2015 Factory Sealed Hot Wheels Workshop Heat Fleet 208/250 '67 Chevy C10 Green Kmart Exclusive1 |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `9599532233541499970` | $4.99 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | Hot Wheels 67 Chevy C10 Pickup Truck Hw Workshop 2015 Flames |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `11110438770195324410` | $19.99 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | Hot Wheels Hw Workshop '67 Chevy C10 |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `4818685044478297806` | $14.38 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | Hot Wheels '67 Chevy C10 Exclusive |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `8045430466845844233` | $10.00 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | Hot Wheels HW Hot Trucks '67 Chevy C10 Diecast Car |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `9799271190458923723` | $13.96 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | Hot Wheels HW Art Cars '67 Chevy C10 Diecast Car |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `16923624628692270796` | $1.99 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | Hot Wheels 2016 HW Hot Trucks '67 Chevy C10 Die-Cast Vehicle |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `4766842556882377166` | $2.00 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | Hot Wheels '67 Chevy C10 |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `85451480650213575` | $3.50 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | Hot Wheels 67 Chevy C10 Teal |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `3694898566220967962` | $32.73 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | Hot Wheels '67 Chevy C10 - Red Edition |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `6477911354664013194` | $2.10 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | Hot Wheels '67 Chevy C10 Hot Trucks Short Card |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `8543481049329731868` | $14.99 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | Hot Wheels Hw Hot Trucks '67 Chevy C10 Black/gold 1:64 Diecast 2015 |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `13267490608507919363` | $16.00 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | Hot Wheels '67 Chevy C10 (Super Treasure Hunt) 2017 |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `3627868421244234710` | $14.95 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | 67 Chevy C10 Truck HW Art Cars Hot Wheels *Buy 4, get * |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `15851271337281897149` | $8.49 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | 2015 Hot Wheels '67 Chevy C10 |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `9249819883119018014` | $28.20 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | Hot Wheels Red Edition 67 Chevy C10 - Target Exclusive Factory Sealed |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `3950786658051550211` | $8.00 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | Hot Wheels HW Hot Trucks '67 Chevy C10 Die-Cast Car |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `14114821687160331759` | $10.00 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | '67 Chevy C10 Hot Wheels Car1 |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `1103398377734800262` | $17.99 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | Hot Wheels ’67 Chevy C10 Red Edition Target Exclusive |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `200800753622049662` | $13.00 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | Hot Wheels Toys \| Hot Wheels 67 Chevy C10 Pickup Truck 1:64 Red Custom Chrome Bed Mattel Diecast \| Color: Red \| Size: Osbb \| Camusofamily's Closet |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `17223242367461121204` | $29.99 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | HOT WHEELS 67 CHEVY C10 Diecast HOT Pickup Truck Silverado |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `7416636887950055092` | $14.99 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | Hot Wheels Hw Trucks 1967 '67 Chevy C10 Blue |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `17731531521957682740` | $9.00 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | Hot Wheels Target Exclusive Red Edition '67 Chevy C10 |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `8295243664761900430` | $8.00 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | Mattel Toys \| Hot Wheels 67 Chevy C10 Tan Hw Art Cars 2/10 83/250 \| Color: Tan \| Size: 1:64 \| Curatorofthrift's Closet |  |
| `ui-scan-fa7ff9d2-c47f-492e-87cd-aacd969b19be` | `14412815182315715135` | $33.70 | Hot Wheels, HW Workshop, '67 Chevy C10 [Green] | New Hot Wheels HW ART CARS # '67 Chevy C10 |  |
| `ui-scan-b2eb568c-75f1-4043-a381-47ff3becd275` | `17442331467528155448` | $23.93 | Hot Wheels -83 Chevy Silverado Blue | 2024 Hot Wheels Then And Now ‘83 Chevy Silverado Square Body Blue 9/10 |  |
| `ui-scan-b2eb568c-75f1-4043-a381-47ff3becd275` | `2393181669436968690` | $40.99 | Hot Wheels -83 Chevy Silverado Blue | Hot Wheels 2024 '83 Chevy Silverado Purple HW Then And Now #9/10 |  |
| `ui-scan-b2eb568c-75f1-4043-a381-47ff3becd275` | `9334331363078511148` | $30.99 | Hot Wheels -83 Chevy Silverado Blue | Hot Wheels 2024 '83 Chevy Silverado Blue HW Then And Now #9/10 |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `8211560662908441001` | $11.65 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | 2015 Hot Wheels Kmart 123 Hw Off-road/hw Hot Trucks Subaru Brat Tan |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `13995542109278085784` | $3.99 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | 2015 Hot Wheels HW Off-Road Subaru Brat Metallic Blue Diecast Car 123/250 |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `10953463347284259837` | $14.99 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Subaru BRAT Utility Truck Diecast Model Car |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `16577082057552962439` | $15.99 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Premium Car Culture HW Off Road Series Subaru Brat Real Riders, Green |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `342078908654529550` | $3.82 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Premium Car Culture Subaru Brat |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `15736415972251479815` | $11.99 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Subaru Brat 123/250 - Blue - 2015 Mainline A |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `14556073533836720005` | $5.00 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Subaru Brat Collector Vehicle |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `11633936937422575779` | $15.37 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels 2015 Hw Hot Trucks Series 123 Subaru Brat Kmart Sandy Brown |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `12138800826870637027` | $5.73 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Subaru Brat 2015 Hw Off-road Blue Diecast Rally Truck 1:64 |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `5681299759963738642` | $8.00 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | 2015 Hot Wheels Subaru Brat 123 kmart Exclusive Sandy Brown Truck;red |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `15842099822153626532` | $3.18 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Subaru Brat |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `3096352162322472260` | $5.00 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels 58th Anniversary Series - Subaru Brat Pickup Truck |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `14368851940121089796` | $7.99 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | 2015 Hot Wheels Hw Off-road Subaru Brat Metallic Blue Mint/nm Htf |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `17559006163520175331` | $7.99 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Off-road - 2015 Hw Hot Trucks Subaru Brat Yellow Nip Please |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `12480337637727812904` | $12.00 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Mattel Hot Wheels Subaru Brat Series Blue Road Trucks 123/250 Hw |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `14235203256646499696` | $11.25 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Subaru Subaru Brat Series Blue Road Trucks 123/250 |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `12061978525699650722` | $14.99 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Hw Off Road Subaru Brat (1) |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `2625701924972570007` | $68.46 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Custom Made Hot Wheels Off Road Subaru Brat |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `5511428704206763766` | $9.49 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Subaru Brat Diecast Car |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `4409022595755461543` | $4.00 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels 58th Anniversary Subaru Brat 5/62 |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `258122200665685697` | $6.99 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Subaru Brat Premium Boulevard Car Culture Truck Off-road |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `4323067948544423356` | $7.00 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Car Culture Off Road Subaru Brat |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `12324724582421369913` | $10.99 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Premium Car Culture Hw Off Road Subaru Brat With Protector |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `6034174754393425120` | $7.27 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Subaru Brat - Hw Off Road Subaru Brat Blue With |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `14810516300435663328` | $6.99 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Subaru Brat Blue 123/250 |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `11832616991295718439` | $3.00 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Subaru Brat Pickup 123 From The 2015 Hot Trucks Off Road |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `17315007409066968253` | $12.00 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Premium Hw Off Road Series Subaru Brat |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `12488630515174331306` | $9.99 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | HOT WHEELS SUBARU BRAT OFF ROAD CAR CULTURE |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `12922093500896161872` | $8.00 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Subaru BRAT - Anniversary Series (2026) 5/64 |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `9328947551696757545` | $7.00 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Subaru Brat Hw Off Road Hot Trucks Diecast Car 1:64 Blue |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `8156038902431332321` | $5.99 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | (A6) Hot Wheels Subaru Brat Blue 123/250 HW Off-Road (2013 |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `12581023289830219033` | $9.95 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Premium Subaru Brat Car Culture Hw Off Road Series 1/64 |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `4791529827188546510` | $9.45 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Subaru Brat #123 blue - 2015 Hot Wheels Basic Mainline - Camco Toys |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `7279449583598202461` | $5.00 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Exclusive Off Road Series Subaru Brat Red 1:64 Diecast - |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `4687471736177071569` | $6.99 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | 2015 Hot Wheels Off-road 123 Subaru Brat (tan 22 Kmart Exclusive) – |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `51348044320748782` | $3.99 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Premium Car Culture Hw Off Road Series Subaru Brat Real |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `7875520509665214115` | $8.00 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Toys \| Vintage Hot Wheels 1984 Subaru Brat 4x4 Gulch Stepper Bell #15 Red Malaysia \| Color: Red \| Size: Osb \| Gctstores's Closet |  |
| `ui-scan-09465b1e-ade5-4b2d-9677-b4360160b9e0` | `3400338895807233421` | $2.99 | 2015 Hot Wheels HW Off Road - Kmart Exclusive - Subaru Brat - Pearl Yellow | Hot Wheels Car Culture Off Road Subaru Brat Real Riders Swap |  |
| `ui-scan-65ac2a0e-76fd-4f0d-8812-5c31d8891186` | `1599754227163693993` | $4.99 | Hot Wheels Red Edition Ford Escort RS2000 | 2023 Hot Wheels Target Exclusive Red Edition #4 Ford Escort RS2000 Black 145B |  |
| `ui-scan-65ac2a0e-76fd-4f0d-8812-5c31d8891186` | `2074012708922190085` | $5.99 | Hot Wheels Red Edition Ford Escort RS2000 | 2023 Hot Wheels Red Edition 1/12 Ford Escort Rs2000 Target Exclusive |  |
| `ui-scan-65ac2a0e-76fd-4f0d-8812-5c31d8891186` | `13195299406990878336` | $10.95 | Hot Wheels Red Edition Ford Escort RS2000 | 2023 Hot Wheels 4/250 "ford Escort Rs2000" 1/12 Red Edition, Target |  |
| `ui-scan-65ac2a0e-76fd-4f0d-8812-5c31d8891186` | `16392519187158825097` | $22.00 | Hot Wheels Red Edition Ford Escort RS2000 | Hot Wheels Ford Escort RS2000 Red Edition Target Exclusive - New Toys & Collectibles \| Color: Gold |  |
| `ui-scan-65ac2a0e-76fd-4f0d-8812-5c31d8891186` | `14616569995212916938` | $6.99 | Hot Wheels Red Edition Ford Escort RS2000 | Hot Wheels 2023 Target Red Edition Ford Escort Rs2000 Read |  |
| `ui-scan-65ac2a0e-76fd-4f0d-8812-5c31d8891186` | `1643553470086537180` | $9.99 | Hot Wheels Red Edition Ford Escort RS2000 | Hot Wheels Ford Escort RS2000 4/250 Red Edition 2023 Mainline A |  |
| `ui-scan-65ac2a0e-76fd-4f0d-8812-5c31d8891186` | `11745340507451202074` | $6.99 | Hot Wheels Red Edition Ford Escort RS2000 | Hot Wheels 2023 Target Red Edition Exclusive Ford Escort Rs2000 |  |
| `ui-scan-65ac2a0e-76fd-4f0d-8812-5c31d8891186` | `13530196593028513821` | $12.49 | Hot Wheels Red Edition Ford Escort RS2000 | 2023 Hot Wheels Ford Escort Rs2000 Red Edition 1/12 4/250 Target |  |
| `ui-scan-65ac2a0e-76fd-4f0d-8812-5c31d8891186` | `1868719735621898318` | $9.95 | Hot Wheels Red Edition Ford Escort RS2000 | Hot Wheels Red Edition Ford Escort Rs2000 & Retro Rs2000 Hw Diecast |  |
| `ui-scan-65ac2a0e-76fd-4f0d-8812-5c31d8891186` | `4361526486639426021` | $19.95 | Hot Wheels Red Edition Ford Escort RS2000 | Hot Wheels Target Exclusive Red Edition Ford Escort Rs2000 X Pack Mki |  |
| `ui-scan-65ac2a0e-76fd-4f0d-8812-5c31d8891186` | `13515275758002929884` | $15.95 | Hot Wheels Red Edition Ford Escort RS2000 | 2023 Hot Wheels Target Exclusive Ford Escort Rs2000, Red Edition 1/12, |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `13948463119199982321` | $14.00 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | Hot Wheels Mattel 2018 Hw Hot Truck '19 Chevy Silverado Trail Boss LT |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `15077288003649441420` | $12.00 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | Hot Wheels 19 Chevy Silverado Trail Boss Lt |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `1253263454883639184` | $9.99 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | '19 Chevy Silverado Trail Boss LT #83 * Kmart Only GREY * 2019 Hot Wheels |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `10260673396514758281` | $3.15 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | 19 Chevy Silverado Trail Boss LT American Mainline Hot Wheels 19 Chevy Silverado Trail Boss LT Blue #152 2025 |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `7773440917128212139` | $9.99 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | Hot Wheels 19 CHEVY SILVERADO TRAIL BOSS LT - White # 53 |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `15633990620242609411` | $8.79 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | Hot Wheels Baja Blazers '19 Chevy Silverado Trail Boss LT Diecast Car |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `10515888730276175924` | $16.99 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | Hot Wheels '19 Chevy Silverado Trail Boss LT - Mainline (2020) 151/250 |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `1796933390794418755` | $7.95 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | HOT WHEELS '19 Chevy Silverado Trail Boss LT HW Pickup Truck |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `3145512734031192108` | $11.83 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | Hot Wheels '19 Chevy Silverado Trail Boss LT-HW Dirt |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `15772933696928869772` | $7.99 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | Hot Wheels '19 Chevy Silverado Trail Boss Lt - Hw Hot Trucks 5/10 |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `13389310979237183971` | $42.99 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | Hot Wheels '19 Chevy Silverado Trail Boss Lt |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `14137737170638621437` | $25.80 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | hot wheels '19 chevy silverado trail boss lt, [green camo] 80/250 baja blazers 7/10 |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `16542777321115457201` | $19.45 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | Hot Wheels '19 Chevy Silverado Trail Boss LT - Baja Blazers |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `5676394850555208745` | $7.00 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | Hot Wheels '19 Chevy Silverado Trail Boss Lt White 2017 |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `6875744916769706546` | $7.50 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | Hot Wheels '19 Chevy Silverado Trail Boss Lt , Hot Wheels Die Cast |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `2600508494044358725` | $4.00 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | Hot Wheels - '19 Chevy Silverado Trail Boss LT: HW Dirt #8/10 - #152/250 (2025) |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `16793443652889433020` | $14.99 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | Hot Wheels '19 Chevy Silverado Trail Boss Lt, [green Camo] 80/250 |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `13350381715848998428` | $10.94 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | Hot Wheels 19 Chevy Silverado Trail Boss Lt (b) |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `5929859067451128302` | $18.00 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | Hot Wheels Toys \| Nwt Hot Wheels '19 Chevy Silverado Trail Boss Lt \| Color: Black \| Size: Osb \| Carolinewhit714's Closet |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `13933297478518241600` | $6.99 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | Hot Wheels '19 Chevy Silverado" Trail Boss Lt Black |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `11942072231243386079` | $11.00 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | Hot Wheels '19 Chevy Silverado Trail Boss LT - Mainline (2019) 83/2502 |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `16566736899396472422` | $35.00 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | Hot Wheels Hw Wheels Hot Trucks '19 Chevy Silverado Trail Boss Lt - |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `6975726115365882847` | $9.09 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | Hot Wheels '19 Chevy Silverado Trail Boss Lt Blue Diecast 1:64 Scale |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `1232254075075866933` | $2.90 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | hot wheels 19 chevy silverado trail boss lt |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `17897744966587305731` | $9.00 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | Hot Wheels White ‘19 Chevy Silverado Trail Boss Lt Hw Hot Trucks 5/10 |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `16746852772298238737` | $13.99 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | Hot Wheels '19 Chevy Silverado Trail Boss Lt [blue], Hw Dirt 8/10, |  |
| `ui-scan-a2fc8081-1fc8-4ea6-9ca8-bc88a72d3993` | `2939857487183499169` | $4.99 | Hot Wheels ‘19 Chevy Silverado Trail Boss LT red edition | 2021 Hot Wheels '19 Chevy Silverado Trail Boss Lt |  |
| `ui-scan-ddf97277-6bd6-4855-b415-3ee0dca21712` | `18254553285516974000` | $25.00 | Hot Wheels Fast & Furious Honda Civic EG Yellow Diecast | Hot Wheels 1992 Honda '92 Civic Eg Blue Diecast Car 1:64 W/case |  |
| `ui-scan-ddf97277-6bd6-4855-b415-3ee0dca21712` | `16180238141810544063` | $15.99 | Hot Wheels Fast & Furious Honda Civic EG Yellow Diecast | Hot Wheels 2026 Case F Honda Civic Custom Eg Mainline Carded |  |
| `ui-scan-ddf97277-6bd6-4855-b415-3ee0dca21712` | `15460890253053399375` | $18.99 | Hot Wheels Fast & Furious Honda Civic EG Yellow Diecast | Hot Wheels 2026 Case F Honda Civic Custom Eg Mainline X2 |  |
| `ui-scan-ddf97277-6bd6-4855-b415-3ee0dca21712` | `11334398551863278195` | $2.11 | Hot Wheels Fast & Furious Honda Civic EG Yellow Diecast | ‘92 Honda Civic Eg 95 Red 2024 Hot Wheels Case D |  |
| `ui-scan-ddf97277-6bd6-4855-b415-3ee0dca21712` | `16479230818689238747` | $24.99 | Hot Wheels Fast & Furious Honda Civic EG Yellow Diecast | Hot Wheels 2024 Mainline H Case Zamac Hw J-imports '92 Honda Civic Eg |  |
| `ui-scan-ddf97277-6bd6-4855-b415-3ee0dca21712` | `4512059034172030956` | $18.07 | Hot Wheels Fast & Furious Honda Civic EG Yellow Diecast | Hot Wheels 1:64 Honda Civic EG - Fast & Furious Silver Series Racing Course 1/5 JBY39 HNR88 |  |
| `ui-scan-1e00982c-797d-4c03-9150-84699497048f` | `13234140788085721296` | $9.99 | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | Hot Wheels Silver Series Hw 2025 Toyota Series Toyota Off-road Truck |  |
| `ui-scan-1e00982c-797d-4c03-9150-84699497048f` | `10911511824370075392` | $4.65 | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | 2025 Hot Wheels Silver Series Toyota Trucks Toyota Off-road Truck 5/5 |  |
| `ui-scan-1e00982c-797d-4c03-9150-84699497048f` | `9213887711532858915` | $8.00 | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | Hot Wheels Silver Series Toyota Off-road Truck 2025 5/5 |  |
| `ui-scan-1e00982c-797d-4c03-9150-84699497048f` | `9032624212327218703` | $12.75 | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | 2025 Hot Wheels Silver Series Toyota Off- Road Truck 5/5 |  |
| `ui-scan-1e00982c-797d-4c03-9150-84699497048f` | `8776730643942129459` | $11.50 | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | 2025 Hotwheels Toyota Off-road Truck Exclusive Silver Series Toyota |  |
| `ui-scan-1e00982c-797d-4c03-9150-84699497048f` | `14018695279157893688` | $5.99 | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | 2025 Hot Wheels Silver Series Toyota Off-road Truck 5/5 (m) |  |
| `ui-scan-1e00982c-797d-4c03-9150-84699497048f` | `10565439480277150874` | $9.99 | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | 2025 - Hot Wheels Silver Series: Toyota Off Road Truck |  |
| `ui-scan-1e00982c-797d-4c03-9150-84699497048f` | `5060759474594868589` | $5.99 | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | 2025 Hot Wheels Silver Series Toyota Trucks 5/5 Toyota Off- Road Truck |  |
| `ui-scan-1e00982c-797d-4c03-9150-84699497048f` | `16675865127471747333` | $6.65 | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | Hot Wheels Toyota Off-road Truck Silver Series 5/5 (metal Base) 2025 |  |
| `ui-scan-1e00982c-797d-4c03-9150-84699497048f` | `742545071194154805` | $5.20 | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | 2025 Hot Wheels Silver Series Toyota Off- Road Truck 5/5 Sandblaster |  |
| `ui-scan-1e00982c-797d-4c03-9150-84699497048f` | `6668958669273750538` | $12.99 | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | 2025 Hot Wheels Silver Series - Toyota Off-road Truck (5/5) Silver |  |
| `ui-scan-1e00982c-797d-4c03-9150-84699497048f` | `8427854294738282386` | $3.99 | 2025 Hot Wheels Silver Series Toyota Off-Road Truck Toyota Series 5/5 JCB75 | 2025 Hot Wheels Silver Series Toyota 5 Toyota Off-road Truck |  |
| `ui-scan-d9b54952-3f3a-42c9-bb34-23169d09b333` | `1447619366815995414` | $14.99 | Hot Wheels '96 Nissan 180SX Type X Blue HW Race Team | 2017 Hot Wheels 225 Hw Race Team 5/5 '96 Nissan 180sx Type X Blue |  |
| `ui-scan-d9b54952-3f3a-42c9-bb34-23169d09b333` | `16575303168880521085` | $19.86 | Hot Wheels '96 Nissan 180SX Type X Blue HW Race Team | Hot Wheels - 2017 - HW Race Team - '96 Nissan 180SX Type X - 225/365 - Blue |  |
| `ui-scan-d9b54952-3f3a-42c9-bb34-23169d09b333` | `12824311872482737029` | $5.00 | Hot Wheels '96 Nissan 180SX Type X Blue HW Race Team | Hot Wheels Hw Race Team 96 Nissan 180sx Type X |  |
| `ui-scan-d9b54952-3f3a-42c9-bb34-23169d09b333` | `18148869170572612482` | $3.74 | Hot Wheels '96 Nissan 180SX Type X Blue HW Race Team | Hot Wheels Race Team ‘96 Nissan 180sx Type X 5/5 Blue 225/365 Diecast |  |
| `ui-scan-d9b54952-3f3a-42c9-bb34-23169d09b333` | `11582563550561109838` | $5.00 | Hot Wheels '96 Nissan 180SX Type X Blue HW Race Team | Hot Wheels ‘96 Nissan 180sx Type X 225/365 Hw Race Team 5/5 Blue Nip |  |
| `ui-scan-d9b54952-3f3a-42c9-bb34-23169d09b333` | `9666155612019278511` | $9.99 | Hot Wheels '96 Nissan 180SX Type X Blue HW Race Team | 2015 Hot Wheels '96 Nissan 180sx Type X Hw Race Team 1:64 Diecast Car |  |
| `ui-scan-d9b54952-3f3a-42c9-bb34-23169d09b333` | `16276644334218585220` | $2.99 | Hot Wheels '96 Nissan 180SX Type X Blue HW Race Team | Hot Wheels '96 Nissan 180sx Type X 225/365 Hw Race Team 5/5 Blue |  |
| `ui-scan-d9b54952-3f3a-42c9-bb34-23169d09b333` | `17786046271134639268` | $5.99 | Hot Wheels '96 Nissan 180SX Type X Blue HW Race Team | Hot Wheels Greddy '96 Nissan 180SX Type X HW Race Team 1:64 Diecast Car |  |
| `ui-scan-d9b54952-3f3a-42c9-bb34-23169d09b333` | `6753487540672344441` | $5.00 | Hot Wheels '96 Nissan 180SX Type X Blue HW Race Team | Hot Wheels Hw Race Team 1996 Nissan 180sx Type X Blue |  |
| `ui-scan-d9b54952-3f3a-42c9-bb34-23169d09b333` | `17064490314066998607` | $8.99 | Hot Wheels '96 Nissan 180SX Type X Blue HW Race Team | Hot Wheels 2017 Hw Race Team 5/5 225 '96 Nissan 180sx Type X Blue Pr5 |  |
| `ui-scan-b74f75ef-7a03-4e03-ac75-9d0d74c8b919` | `17973874166263638033` | $25.00 | Hot Wheels 2000 Chevy Nomad Orange | Hot Wheels 1957 Chevy Nomad - New Toys & Collectibles \| Size: l |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `2899106284505672867` | $42.00 | Hot Wheels RLC 1997 Toyota Supra HKS | Hot Wheels 1997 Toyota Supra |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `17920369582485620256` | $68.00 | Hot Wheels RLC 1997 Toyota Supra HKS | Hot Wheels Toys \| Hotwheels Hot Tunerz Fast & Furious 1997 Toyota Supra Mini Car \| Color: Orange \| Size: Osbb \| Thewaitingone89's Closet |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `13481087514021045335` | $45.00 | Hot Wheels RLC 1997 Toyota Supra HKS | Hot Wheels RLC 1997 Toyota Supra Die-Cast Metal Car |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `12774823593161983921` | $22.00 | Hot Wheels RLC 1997 Toyota Supra HKS | Hot Wheels 1997 Toyota Supra - Hot Tunerz |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `1869418321421954849` | $45.99 | Hot Wheels RLC 1997 Toyota Supra HKS | Hot Wheels RLC Exclusive 1997 Toyota Supra |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `13196766713491745847` | $43.99 | Hot Wheels RLC 1997 Toyota Supra HKS | 2002 Mattel Hot Wheels Car Tunerz Yokohama 1997 Toyota Supra |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `9253132510387618171` | $102.49 | Hot Wheels RLC 1997 Toyota Supra HKS | Hot wheels 2024 RLC - 1997 Toyota Supra purple HWF07 |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `11931485164741292770` | $13.00 | Hot Wheels RLC 1997 Toyota Supra HKS | 2002 Hot Wheels Car Tunerz 1997 Toyota Supra Toyota 57512 Sealed |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `17343038233834753570` | $57.66 | Hot Wheels RLC 1997 Toyota Supra HKS | Toyota Supra 1997 HKS Hot Wheels RLC Selection |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `14226061819337419597` | $8.25 | Hot Wheels RLC 1997 Toyota Supra HKS | Hot Wheels Hot Tuners 1:64 1997 Toyota Supra Diecast Gold/green/black |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `3033863335279894975` | $11.95 | Hot Wheels RLC 1997 Toyota Supra HKS | Hot Wheels Car Tunerz 1997 Toyota Supra Green 2002 |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `3072783783018324342` | $12.99 | Hot Wheels RLC 1997 Toyota Supra HKS | Hot Wheels Car Tunerz 1997 Toyota Supra Green \| Toyo Tires |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `8079354610124886510` | $45.00 | Hot Wheels RLC 1997 Toyota Supra HKS | Hot Wheels 1997 TOYOTA SUPRA Red LINE CLUB 2025 JCP18 New DIECAST METAL |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `2656125626013611285` | $20.00 | Hot Wheels RLC 1997 Toyota Supra HKS | Hot Wheels Car Tunerz 1997 Toyota Supra 1:64 Diecast Yokohama Unopened |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `7116672513294896755` | $18.50 | Hot Wheels RLC 1997 Toyota Supra HKS | Hot Wheels Car Tunerz Yokohama 1997 Orange Toyota Supra (s2) |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `974865166761343962` | $21.99 | Hot Wheels RLC 1997 Toyota Supra HKS | Hot Wheels 1997 Toyota Supra - Orange - Hot Tunerz A |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `16623600488869067447` | $15.00 | Hot Wheels RLC 1997 Toyota Supra HKS | Hot Wheels Car 1997 Tunerz Orange Toyota Supra With Custom Wing |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `12490797415707826519` | $13.00 | Hot Wheels RLC 1997 Toyota Supra HKS | Hot Wheels 2002 HOT TUNERZ 1997 Green Toyota Supra Toyo Tires |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `3098664902393850302` | $12.25 | Hot Wheels RLC 1997 Toyota Supra HKS | Hot Wheels Car Tunerz 1997 Yellow Toyota Supra (s2) |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `12510682784848271454` | $17.95 | Hot Wheels RLC 1997 Toyota Supra HKS | 2002 Hot Wheels Car Tunerz Fast And Furious 1997 Toyota Supra Orange |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `11605106836930058297` | $45.99 | Hot Wheels RLC 1997 Toyota Supra HKS | Hot Wheels Rlc Selections 1997 Hks Toyota Supra |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `550905715118624702` | $59.99 | Hot Wheels RLC 1997 Toyota Supra HKS | Hot Wheels Rlc Exclusive Selections 1997 Toyota Supra Hks Black |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `5358299330222071158` | $49.00 | Hot Wheels RLC 1997 Toyota Supra HKS | 2026 Hot Wheels Red Line Club Exclusive 1997 Toyota Supra HKS sealed box |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `3787658641719591097` | $45.00 | Hot Wheels RLC 1997 Toyota Supra HKS | Hot Wheels Redline Club Exclusive 1997 Toyota Supra |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `8948284788991890400` | $55.00 | Hot Wheels RLC 1997 Toyota Supra HKS | Hot Wheels 2025 Selections RLC 1997 Toyota Supra HKS |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `3651237479917821261` | $60.00 | Hot Wheels RLC 1997 Toyota Supra HKS | Hot Wheels Red Line Club Rlc Selections 1997 Toyota Supra Hks Black |  |
| `ui-scan-83ff17e6-ceb0-4232-be7d-79e155f19b05` | `9779762086611564955` | $48.00 | Hot Wheels RLC 1997 Toyota Supra HKS | 2026 Hot Wheels Rlc Selections 1997 Toyota Supra Hks Purple |  |
| `ui-scan-286fe179-42b8-4120-806d-3b691ef63bab` | `14371666627040714297` | $12.99 | 2003 Hot Wheels #17 First Editions  SWITCHBACK Orange | Hot Wheels Short Card 2000 Hw Switchback Orange No 5/42 |  |
| `ui-scan-286fe179-42b8-4120-806d-3b691ef63bab` | `16209797821249043958` | $19.49 | 2003 Hot Wheels #17 First Editions  SWITCHBACK Orange | Hot Wheels Short Card 2000 Hw Super Smooth Blue No 11/42 |  |
| `ui-scan-224c0224-cd7a-4314-ad17-91187de0dbb7` | `16933241559916259692` | $22.00 | Hot Wheels Classics #27 1969 Pontiac GTO | Hot Wheels '67 Pontiac GTO - Real Riders (2005) |  |
| `ui-scan-224c0224-cd7a-4314-ad17-91187de0dbb7` | `6835264074800438285` | $10.99 | Hot Wheels Classics #27 1969 Pontiac GTO | 2005 Hot Wheels Classics Series 2 67' Pontiac Gto - 14/30 Green |  |
| `ui-scan-224c0224-cd7a-4314-ad17-91187de0dbb7` | `10836976294676836128` | $29.00 | Hot Wheels Classics #27 1969 Pontiac GTO | Hot Wheels Need For Speed '67 Pontiac GTO Die-Cast Retro Entertainment Series |  |
| `ui-scan-224c0224-cd7a-4314-ad17-91187de0dbb7` | `11822644728492205819` | $5.59 | Hot Wheels Classics #27 1969 Pontiac GTO | Pontiac GTO Diecast Hot Wheels 67 Model Tiger Design Orange White Car |  |
| `ui-scan-224c0224-cd7a-4314-ad17-91187de0dbb7` | `16300173425158170267` | $15.00 | Hot Wheels Classics #27 1969 Pontiac GTO | Hot Wheels Classics Series 4 '67 Pontiac Gto Convertible |  |
| `ui-scan-224c0224-cd7a-4314-ad17-91187de0dbb7` | `6344168206993784129` | $5.00 | Hot Wheels Classics #27 1969 Pontiac GTO | Hot Wheels Toys \| Hot Wheels '67 Pontiac Gto Toy Car - White And Orange \| Color: Orange \| Size: Osbb \| Carrieannroyce's Closet |  |
| `ui-scan-224c0224-cd7a-4314-ad17-91187de0dbb7` | `16909480601759687806` | $30.00 | Hot Wheels Classics #27 1969 Pontiac GTO | Hot Wheels Rlc Neo-classics Series '67 Pontiac Gto |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `5245273132565760478` | $6.88 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | Hot Wheels Knight Rider K.I.T.T. Super Pursuit Mode Diecast Model Car |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `15392484954720153566` | $20.00 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | Knight Rider Hot Wheels Retro K.I.T.T. Diecast Vehicle |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `5872833558359832148` | $31.58 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | Hot Wheels Knight Rider K.i.t.t. Super Pursuit Mode |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `4423375862227307439` | $29.99 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | Hot Wheels Knight Rider K.I.T.T. Diecast Car |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `7003265282128144369` | $14.89 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | Hot Wheels K.i.t.t. Super Pursuit Mode, Knight Rider |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `9081850919688127782` | $25.00 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | Hot Wheels Toys \| Hot Wheels Knight Rider K.I.T.T. Super Pursuit Mode Retro Mattel Bdt94 New \| Color: Black \| Size: Osb \| Pm-48567602's Closet |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `9828773074014072089` | $4.97 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | Hot Wheels K.i.t.t. Super Pursuit Mode |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `17900834067940848132` | $15.00 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | Knight Rider K.I.T.T Super Pursuit Mode Hot Wheels 1:64 scale |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `6562655787146732186` | $7.00 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | Mattel Other \| Hot Wheels Knight Rider K.I.T.T Sper Pursuit Mode Hw Screen Time 7/10 \| Color: Black \| Size: Os \| Pm-44825871's Closet |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `6774302981653997840` | $6.00 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | Hot Wheels K.i.t.t. Super Pursuit Mode. Knight Rider |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `16737848711763830202` | $11.99 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | Hot Wheels K.i.t.t. Super Pursuit Mode Knight Rider Hw Screen Time |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `8682850239922295005` | $15.00 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | Hot Wheels Premium Knight Rider Kitt Super Pursuit Mode K.i.t.t. Rr |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `10802351614741076174` | $8.99 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | Hot Wheels K.I.T.T. Super Pursuit Mode - Mainline (2022) 133/250 |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `6238987618155562086` | $5.99 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | Hot Wheels K.i.t.t. Super Pursuit Mode - 2021 Retro Entertainment |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `8639884306581695591` | $9.00 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | Mattel Other \| Hot Wheels Knight Rider K.I.T.T. Super Pursuit Mode Hw Screen Time \| Color: Black/Blue \| Size: Os \| Lepetitdouche's Closet |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `13819964336194220947` | $67.99 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | Hot Wheels Premium Knight Rider K.I.T.T. Super Pursuit Mode Real Riders |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `7754687809824063846` | $19.99 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | HOT WHEELS PREMIUM RETRO ENTERTAINMENT KNIGHT RIDER K.I.T.T. SUPER PURSUIT MODE |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `1885268863157171477` | $15.99 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | Hot Wheels Knight Rider K.I.T.T. Pursuit Mode Mattel |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `14725039463448963912` | $9.99 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `11959773740085275884` | $4.00 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | Hot Wheels Toys \| K.I.T.T. Super Pursuit Mode / Hot Wheels / 2022 \| Color: Black \| Size: Osb \| Cjwall95's Closet |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `16171239732527802923` | $5.50 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | Hot Wheels Knight Rider K.I.T.T. KITT Super Pursuit Mode |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `755889775644702459` | $14.99 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | HOT WHEELS KNIGHT RIDER K.I.T.T. SUPER PURSUIT MODE REAL RIDERS TIRES FREE |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `12112876934353523693` | $31.99 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | Hot Wheels K.I.T.T. / K.A.R.R. (Knight Rider) Car Culture 2-Packs (2022) |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `7900533750370344575` | $42.99 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | Hot Wheels 2014 Retro Knight Rider K.i.t.t. Super Pursuit Mode |  |
| `ui-scan-c6729a9b-d835-41a2-a24d-7484ca1bf078` | `12344633834372599536` | $9.99 | Hot Wheels K.I.T.T. Super Pursuit Mode Knight Rider Black | 2022 Hot Wheels Knight Rider K.i.t.t. Super Pursuit Mode Hw Screen |  |
| `ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa` | `9945509128327725008` | $64.99 | M2 Machine Target Exclusive 1956 Ford F-100 Truck | M2 Machines Auto-Thentics6 Piece Set 1/64 Diecast Model Cars |  |
| `ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa` | `2282652910572068789` | $49.99 | M2 Machine Target Exclusive 1956 Ford F-100 Truck | M2 Machines 1:64 Auto-Thentics Series 107(6pc Set) |  |
| `ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa` | `11389413272884642156` | $98.99 | M2 Machine Target Exclusive 1956 Ford F-100 Truck | M2 MACHINES SWEETHEARTS 2023 COMPLETE SET OF 6 WITH SLEEVE |  |
| `ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa` | `7704850020818706932` | $75.89 | M2 Machine Target Exclusive 1956 Ford F-100 Truck | "Auto News" Release 20 Set of 4 Cars Limited Edition to 4500 pieces Worldwide 1/64 Diecast Model Cars by M2 Machines |  |
| `ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa` | `18137473680959995094` | $46.99 | M2 Machine Target Exclusive 1956 Ford F-100 Truck | M2 Machines Sodas Set of 3 pieces Release 64 Limited Edition Diecast Model Cars |  |
| `ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa` | `3637273040842484650` | $56.18 | M2 Machine Target Exclusive 1956 Ford F-100 Truck | Model Kit 3 piece Car Set Release 84 Limited Edition to 6000 pieces Worldwide 1/64 Diecast Model Cars by M2 Machines |  |
| `ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa` | `11858462425235877002` | $51.99 | M2 Machine Target Exclusive 1956 Ford F-100 Truck | Model Kit 4 piece Car Set Release 24 1/64 Diecast Model Cars by M2 Machines |  |
| `ui-scan-89991151-a3cf-40a4-a6f7-73c6a60b95fa` | `9268801384356603174` | $51.99 | M2 Machine Target Exclusive 1956 Ford F-100 Truck | M2 Machines 3 Piece Car Set 1/64 Diecast Models |  |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | `1160547444334491425` | $6.00 | Hot Wheels XL Toyota Supra Greddy 1:43 | Hot Wheels Car Culture World Tour '82 Toyota Supra |  |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | `12290533114549363106` | $39.99 | Hot Wheels XL Toyota Supra Greddy 1:43 | Hot Wheels 82 Toyota Supra World Tour FPY86-961 A 1/64 |  |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | `2416259217900074722` | $17.99 | Hot Wheels XL Toyota Supra Greddy 1:43 | Hot Wheels Car Culture "World Tour" '82 Toyota Supra 1:64 Diecast Car |  |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | `977615727584444570` | $1.99 | Hot Wheels XL Toyota Supra Greddy 1:43 | Hot Wheels Then & Now '82 Toyota Supra Diecast Car |  |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | `3348904297753539575` | $65.00 | Hot Wheels XL Toyota Supra Greddy 1:43 | Hot Wheels Super Búsqueda del Tesoro 2023 82 Toyota Supra Rojo |  |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | `3406515222142789835` | $38.90 | Hot Wheels XL Toyota Supra Greddy 1:43 | Hot Wheels '82 Toyota Supra Car Culture World Tour 2024 Hrv97 White |  |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | `15223642075813404302` | $55.50 | Hot Wheels XL Toyota Supra Greddy 1:43 | Hot Wheels Premium 82 Toyota Supra ( Car Culture World Tour 2024 |  |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | `3242629126432397653` | $38.99 | Hot Wheels XL Toyota Supra Greddy 1:43 | Hot Wheels 82 Toyota Supra World FPY86-961 A 1/64 |  |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | `10239194818212426628` | $65.00 | Hot Wheels XL Toyota Supra Greddy 1:43 | Hot Wheels Super Treasure Hunt 2023 82 Toyota Supra Red |  |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | `2952119184845530363` | $19.99 | Hot Wheels XL Toyota Supra Greddy 1:43 | Hot Wheels 82 Toyota Supra Culture World Tour Series 2/5 2024 With |  |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | `4273928741896628129` | $12.99 | Hot Wheels XL Toyota Supra Greddy 1:43 | Hot Wheels ‘82 Toyota Supra Car Culture World Tour Premium |  |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | `10916687790685604449` | $7.00 | Hot Wheels XL Toyota Supra Greddy 1:43 | Hot Wheels '82 Toyota Supra |  |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | `7376985584026582740` | $25.00 | Hot Wheels XL Toyota Supra Greddy 1:43 | Hot Wheels Toys \| Hot Wheels '82 Toyota Supra Toy Car - Silver \| Color: Silver \| Size: Osb \| Teflon_Kicks's Closet |  |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | `11859307469256272904` | $15.00 | Hot Wheels XL Toyota Supra Greddy 1:43 | Hot Wheels Car Culture World Tour '82 Toyota Supra 1:64 Real Riders |  |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | `15002833607176020714` | $14.99 | Hot Wheels XL Toyota Supra Greddy 1:43 | 2024 Hot Wheels ‘82 Toyota Supra Car Culture World Tour Premium |  |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | `5428262846781665582` | $7.75 | Hot Wheels XL Toyota Supra Greddy 1:43 | Hot Wheels Premium Car Culture '82 Toyota Supra - 1:64 Scale Die-Cast World Tour Vehicle With Real Riders Tires |  |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | `10826177994436881575` | $85.00 | Hot Wheels XL Toyota Supra Greddy 1:43 | Hot Wheels 82 Toyota Supra |  |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | `6503333564290403800` | $46.00 | Hot Wheels XL Toyota Supra Greddy 1:43 | Hot Wheels The Hot Ones '82 Toyota Supra Diecast Model Car1 |  |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | `16781266341574739671` | $16.00 | Hot Wheels XL Toyota Supra Greddy 1:43 | Hot Wheels Toyota Supra '82 White 1:64 Diecast Car1 |  |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | `12708973887562630591` | $38.99 | Hot Wheels XL Toyota Supra Greddy 1:43 | Hot Wheels Premium ‘82 Toyota Supra Car Culture Real Riders |  |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | `8170323017119423240` | $71.25 | Hot Wheels XL Toyota Supra Greddy 1:43 | 2023 Hot Wheels '82 Toyota Supra #167 Red |  |
| `ui-scan-a8a505fa-fbfc-4696-a23c-3ff63b06258d` | `7251869948707785431` | $5.00 | Hot Wheels XL Toyota Supra Greddy 1:43 | Hot Wheels '82 Toyota Supra HW: The 80s Series Collectible Car |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `4724182495314606453` | $4.59 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | 2025 Hot Wheels Subaru Brz Walmart Exclusive Zamac |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `17874473115695449820` | $4.99 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | 2025 Hot Wheels Walmart Exclusive Zamac Series Subaru Brz Pandem |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `2552469020362163673` | $12.99 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | Hot Wheels 2025 Walmart Zamac Subaru Brz X3 |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `12037650111265137846` | $10.00 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | 2025 Hot Wheels Subaru BRZ Walmart Exclusive Zamac9 |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `3240023967109990754` | $11.99 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | 2025 Hot Wheels Walmart 3 Zamac 48 Hw J-imports 3/5 Subaru Brz Zamac |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `7943532392886073873` | $12.99 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | Hot Wheels Subaru BRZ J-Import New 2025, Size: Large |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `10389558161917474781` | $6.39 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | 2025 Hot Wheels Subaru Brz Walmart Exclusive Zamac 3/5. 48/250 |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `2485179826653688222` | $11.00 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | 2025 Hot Wheels Walmart Zamac 48/250 Hw J-imports 3/5 Subaru Brz |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `13987359981043134898` | $3.95 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | 2025 Hot Wheels Subaru Brz 3/5 Hw: J-imports Walmart 003 Zamac Series |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `11338553229974369476` | $1.99 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | Hot Wheels Subaru BRZ |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `7678956686768667027` | $2.99 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | 2025 Hot Wheels, Subaru Brz, 3/5 Hw J-imports , 48/250. 003 Zamac |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `13425553818007468107` | $6.00 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | Hot Wheels id Series 2 Subaru BRZ Coupe |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `11991858911715250554` | $9.99 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | 2025 Hot Wheels Zamac Subaru BRZ JDM |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `9991516115408226080` | $15.99 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | Hot Wheels Subaru BRZ Diecast Model Car |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `10910162943309782021` | $5.00 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | Hot Wheels 2025 Factory Sealed Zamac Subaru Brz |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `15083856493213687870` | $16.99 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | Hot Wheels Pandem Subaru BRZ Circuit Legends Car Culture Premium, White |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `603015699082778160` | $45.00 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | 2025 Hot Wheels SUBARU BRZ HW J-IMPORTS Series |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `13976964602239644538` | $6.99 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | Hot Wheels HW J- Imports Subaru BRZ Diecast Car |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `5671782886758309560` | $24.99 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | 2025 Hot Wheels Hw J-imports Subaru Brz 48/250 (zamac) Custom Paint & |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `11334040011459751398` | $3.00 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | Hot Wheels Subaru BRZ Diecast Car |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `13744938568480941936` | $23.99 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | (4) 2025 Hot Wheels Walmart 3 Zamac 48 Hw J-imports 3/5 Subaru Brz |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `12516366235132281025` | $6.00 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | Hot Wheels 2025 Subaru BRZ ZAMAC Edition Walmart Exclusive #48/250 NEW - New Toys & Collectibles \| Size: s |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `8568312100255767694` | $3.39 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | Hot Wheels 2025 Mainline J-Imports Series 1:64 Scale Diecast Cars (International Card) - Subaru BRZ 3/5 48/250 JBB55 |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `16655472703842965154` | $3.99 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | Nip 2025 Hot Wheels Subaru Brz Hw: J-imports 3/5 E-case Zamac |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `18274163078691631884` | $4.39 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | 2025 Hot Wheels Subaru Brz Zamac 003 48/250 – 3/5 J-imports |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `10594400448210241286` | $10.00 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | Hot Wheels Subaru BRZ - Mainline (2025) 48/2502 |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `1411458747107693823` | $2.54 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | Hot Wheels 2025 Mainline HW J-Imports Series Cars (Short Card) - Subaru BRZ 3/5 48/250 HYW99 |  |
| `ui-scan-7e20ecfd-b69c-451d-97a9-6936c7597f12` | `17578984813229454452` | $4.25 | Hot Wheels Subaru BRZ Walmart Exclusive Zamac | 2025 Hot Wheels Walmart Exclusive Zamac Series 003 Subaru Brz |  |
| `ui-scan-392e8cb1-5db3-4471-8512-78cee25b2707` | `15633332410372447712` | $18.95 | Hot Wheels '65 Dodge Coronet, Car Culture | Hot Wheels Premium 2018 Car Culture Drag Strip Demons: '65 Dodge |  |
| `ui-scan-392e8cb1-5db3-4471-8512-78cee25b2707` | `13628297985480717345` | $10.45 | Hot Wheels '65 Dodge Coronet, Car Culture | Hot Wheels 2018 Car Culture '65 Dodge Coronet Dragster Real Riders |  |
| `ui-scan-0446b222-7094-400e-91d1-8a24faa4af26` | `4039087369944491701` | $23.99 | Hot Wheels Car Culture Mercedes-Benz Sprinter Deutschland Design Premium | Hot Wheels Premium Collector Set Porsche Rensport |  |
| `ui-scan-0446b222-7094-400e-91d1-8a24faa4af26` | `5420846946709745269` | $50.00 | Hot Wheels Car Culture Mercedes-Benz Sprinter Deutschland Design Premium | Hot Wheels Premium Collector Set (HRT54) PORSCHE |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `3626153188202509165` | $16.98 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | Hot Wheels Power Trip 18 Dodge Challenger Srt Demon - Custom 72 Chevy |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `17652270414326047469` | $13.99 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | Hot Wheels HW Drag Strip '18 Dodge Challenger SRT Demon Diecast Car |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `5952478394624199673` | $13.79 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | Hot Wheels Muscle Mania '18 Dodge Challenger SRT Demon Toy Car |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `4854597428831809498` | $20.00 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | Hot Wheels 1/4 Mile Finals '18 Dodge Challenger SRT Demon |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `16573711116133521340` | $20.00 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | Hot Wheels 18 Dodge Challenger Srt Demon |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `4759026741891899781` | $91.41 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | '18 Dodge Challenger SRT Demon Custom Hot Wheels Flying Tiger Series w/ RR |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `3586685319578057535` | $14.98 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | Hot Wheels '18 Dodge Challenger SRT Demon Retro Rig |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `15432344341268001415` | $18.00 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | Hot Wheels '18 Dodge Challenger SRT Demon (Red Edition 12/12) |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `13657396665884819907` | $125.99 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | Hot Wheels 2019 Super Treasure Hunt '18 Dodge Challenger Srt Demon |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `6759651326475846036` | $91.41 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | '18 Dodge Challenger Srt Demon Custom Hot Wheels Hess Racing Series w/RR |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `5597364445479423158` | $80.00 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | 2019 Hot Wheels Red 18 Dodge Challenger SRT Demon Super Treasure Hunt STH |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `14748906129875424498` | $17.10 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | Hot Wheels '18 Dodge Challenger Srt Demon Red Muscle Mania |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `15178894778467804222` | $84.99 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | Hot Wheels '18 Dodge Challenger Srt Demon 194/250 - Super Treasure |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `14307753573111036535` | $8.00 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | Mattel Toys \| ‘18 Dodge Challenger Srt Demon - Hot Wheels - 2022 \| Color: White \| Size: 1/64 \| Pm-03534555's Closet |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `1127293255359563792` | $23.99 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | Hot Wheels '18 Dodge Challenger Srt Demon 1:64 Black Diecast Unopened |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `12868676976925320400` | $4.00 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | Hot Wheels - '18 Dodge Challenger SRT Demon: '22 HW Drag Strip #4/10 - #198/250 |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `14903594080537737338` | $12.00 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | Hot Wheels Toys \| Hot Wheels ‘18 Dodge Challenger Srt Demon Jegs \| Color: Black/Yellow \| Size: 1:64 Scale \| Jsabreann2015's Closet |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `12577226929048026905` | $87.00 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | Hot Wheels 2020 Super Treasure Hunt - Gold ‘18 Dodge Challenger SRT Demon |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `3136357235334382113` | $49.99 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | Hot Wheels - Muscle Mania - '18 Dodge Challenger Srt Demon |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `6192225241643898305` | $9.99 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | Hot Wheels Premium 18 Dodge Challenger SRT Demon - Car Culture - Power Trip 4/5 - New Toys & Collectibles |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `14519610408665232021` | $24.99 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | '18 Dodge Challenger Srt Demon - Hot Wheels |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `10301765607287190685` | $29.99 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | Hot Wheels CUSTOM 18 Dodge Challenger SRT Demon |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `5698083736368627882` | $15.00 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | Hot Wheels '18 Dodge Challenger SRT Demon Black |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `7204574330235768702` | $6.00 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | Hot Wheels Toys \| Hot Wheels '18 Dodge Challenger Srt Demon Yellow Muscle Mania 10/10 Series \| Color: Yellow \| Size: 1:64 \| Pugwug72's Closet |  |
| `ui-scan-8a492f32-a27a-4319-9d5c-76b47c781a48` | `8384107383047309892` | $97.77 | Hot Wheels Premium ‘18 Dodge Challenger SRT Demon  Power Trip | '18 Dodge Challenger Srt Demon Custom Hot Wheels Flying Tiger Series |  |
| `ui-scan-7ef3db2a-7d0a-4edb-a7b7-a7da74ac0aee` | `13442216149430697160` | $8.99 | Hot Wheels Car Culture Deutschland Design 1994 AMG-Mercedes C-Class DTM | Hot Wheels 1994 Mercedes-AMG C-Class DTM Touring Car |  |
| `ui-scan-7ef3db2a-7d0a-4edb-a7b7-a7da74ac0aee` | `392305765850338018` | $17.95 | Hot Wheels Car Culture Deutschland Design 1994 AMG-Mercedes C-Class DTM | HOT WHEELS CAR CULTURE 1994 AMG MERCEDES C-CLASS DTM TOURING CAR |  |
| `ui-scan-7ef3db2a-7d0a-4edb-a7b7-a7da74ac0aee` | `6323333003026849038` | $16.00 | Hot Wheels Car Culture Deutschland Design 1994 AMG-Mercedes C-Class DTM | Car Culture 1994 AMG-Mercedes C-Class DTM Touring Car |  |
| `ui-scan-7ef3db2a-7d0a-4edb-a7b7-a7da74ac0aee` | `17646281837292330412` | $9.99 | Hot Wheels Car Culture Deutschland Design 1994 AMG-Mercedes C-Class DTM | 2022 Hot Wheels Premium 1994 AMG-Mercedes C-Class DTM Touring Car |  |
| `ui-scan-7ef3db2a-7d0a-4edb-a7b7-a7da74ac0aee` | `6174310496187016539` | $7.95 | Hot Wheels Car Culture Deutschland Design 1994 AMG-Mercedes C-Class DTM | Hot Wheels Premium 1994 Amg-mercedes C-class Dtm Touring Car Silver |  |
| `ui-scan-7ef3db2a-7d0a-4edb-a7b7-a7da74ac0aee` | `6903717985997433228` | $6.95 | Hot Wheels Car Culture Deutschland Design 1994 AMG-Mercedes C-Class DTM | Hot Wheels Premium Race Day 1994 Amg-mercedes C-class Dtm Touring Car |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `4525296668306832829` | $5.00 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Hot Wheels Car Culture Alfa Romeo GTV6 3.0 |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `8726013375583395850` | $38.99 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Hot Wheels Car Culture World Tour Alfa Romeo GTV6 3.0 |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `6633882019835489652` | $49.99 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Hot Wheels Chase Car Culture World Tour Hrv83 Alfa Romeo Gtv6 3.0 1 64 |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `15437425301358231317` | $47.96 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Hot Wheels Premium Car Culture 2024 World Tour Alfa Romeo Gtv6 3.0 |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `3896967198875515538` | $9.99 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Hot Wheels Premium Car Culture World Tour 1/5 Alfa Romeo Gtv6 3.0 Red |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `7439501402400315308` | $75.00 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | 2024 Hot Wheels Premium Car Culture , World Tour Alfa Romeo Gtv6 3.0 |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `12491675008276015372` | $119.99 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Chase Hot Wheels 2024 Car Culture Alfa Romeo Gtv6 3.0 World Tour W/ |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `18028568515032270184` | $48.00 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Hot Wheels Premium Car Culture World Tour Alfa Romeo Gtv6 3.0 Chase |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `4442499648944043889` | $53.00 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | 2024 Hot Wheels Premium World Tour Black Alfa Romeo Gtv6 3.0 Chase Car |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `2383968279980030267` | $14.99 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Hot Wheels Alfa Romeo Gtv6 30 Vintage Club Silver Series 2026 956j |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `12254471832482816082` | $49.99 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Hot Wheels Alfa Romeo Gtv6 3.0 World Tour 0/5 Fpy86-961 A 1/64 Chase W |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `4650865136112606814` | $50.00 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Hot Wheels Alfa Romeo GTV6 3.0 (Chase) Car Culture (2024) |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `2144386405917476968` | $34.99 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Hot Wheels Premium 2024 Alfa Romeo Gtv6 3.0 Car Culture World Tour 0/5 |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `11411378293874450076` | $1.79 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Hot Wheels Alfa Romeo GTV6 3.0 Factory Fresh |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `12451856367915507674` | $10.69 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Hot Wheels Retro Racers 2023 Alfa Romeo GTV6 3.0 Toy Car |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `12449490623198302021` | $47.28 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Gtv6 3.0 Hot Wheels Alfa Romeo 2024 Red Car Culture 1/5 Real Rider + |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `18337218429668557790` | $9.00 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Hot Wheels Boulevard Alfa Romeo GTV6 3.0 Diecast Car |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `11790416527598131047` | $11.99 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Hot Wheels Alfa Romeo GTV6 3.0 Red |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `11604942227430166673` | $9.99 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Hot Wheels Factory Fresh Alfa Romeo Gtv6 3.0 Diecast Car |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `908439685454811884` | $13.00 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Hot Wheels Premium Car Culture Alfa Romeo Gtv6 3.0 2024 1/5 |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `3482275479430249956` | $40.00 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Hot Wheels Premium CHASE Alfa Romeo GTV6 3.01 |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `821807003204656302` | $9.29 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Hot Wheels Die-Cast Vehicle Retro Racers Alfa Romeo GTV6 3.0 |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `14833744138750952458` | $55.00 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Hot Wheels Alfa Romeo Gtv6 3.0 Blue Factory Fresh |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `13001177637131982607` | $30.99 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Hot Wheels Alfa Romeo GTV6 3.0 "Red Edition" 1:64 Scale Diecast |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `946619288580934086` | $9.99 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Hot Wheels RETRO RACERS ALFA ROMEO GTV6 3.0 |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `235470035638217072` | $4.49 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | 2024 Hot Wheels Premium Car Culture Turin 1/5 Alfa Romeo Gtv6 3.0 W/rr |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `6714992128589895521` | $4.59 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Alfa Romeo GTV6 3.0 #185 * White * 2023 Hot Wheels |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `11756148372279283052` | $34.00 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | 2024 Hw Chase /w Protector Premium Car Culture World Tour Alfa Romeo |  |
| `ui-scan-59932eae-59f1-416f-a4c6-8afe9ab768e4` | `785431121713198877` | $12.98 | HOT WHEELS PREMIUM CAR CULTURE WORLD TOUR SERIES ALFA ROMEO GTV6 3.0 | Hot Wheels Vintage Club 1968 Alfa Romeo Gtv6 30 Diecast Car |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `14107952768490003715` | $4.23 | Hot Wheels '20 Toyota Tacoma Baja Blazers | Hot Wheels '20 Toyota Tacoma 2023 Truck Play Vehicle |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `18228574436179075400` | $24.99 | Hot Wheels '20 Toyota Tacoma Baja Blazers | 2021 Hot Wheels #207 HW BAJA BLAZERS '20 TOYOTA TACOMA White 4/10 |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `11900821308325024793` | $16.99 | Hot Wheels '20 Toyota Tacoma Baja Blazers | Hot Wheels '20 Toyota Tacoma, Baja Blazers 4/10 [white] 207/250 |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `13920796452353258388` | $13.99 | Hot Wheels '20 Toyota Tacoma Baja Blazers | Hot Wheels 2023 Baja Blazers 4/10 '20 Toyota Tacoma #207/250 White |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `12239685092988966693` | $6.99 | Hot Wheels '20 Toyota Tacoma Baja Blazers | 2023 Hot Wheels 207 Baja Blazers 4/10 '20 Toyota Tacoma White |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `1172766808763817827` | $8.00 | Hot Wheels '20 Toyota Tacoma Baja Blazers | Hot Wheels Silver Series '20 Toyota Tacoma |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `14563922974850902599` | $7.90 | Hot Wheels '20 Toyota Tacoma Baja Blazers | 2023 Hot Wheels 20 Toyota Tacoma 207/250 Baja Blazers 4/10 White |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `6193282601341775830` | $7.00 | Hot Wheels '20 Toyota Tacoma Baja Blazers | 2023 Hot Wheels Baja Blazers 4/10: '20 Toyota Tacoma 207 |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `5274647229169900084` | $24.99 | Hot Wheels '20 Toyota Tacoma Baja Blazers | 2021 Hot Wheels '20 Toyota Tacoma White Baja Blazers 4/10 - 207/250 |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `16914378283056905459` | $7.99 | Hot Wheels '20 Toyota Tacoma Baja Blazers | 2023 Hot Wheels '20 Toyota Tacoma 207 White Baja Blazers 4/10 |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `855390436337778783` | $15.00 | Hot Wheels '20 Toyota Tacoma Baja Blazers | Hot Wheels Toys \| Hot Wheels '20 Toyota Tacoma Die-Cast Truck - Blue \| Color: Blue \| Size: 1:64 \| Jamesmullet's Closet |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `11138428698712507549` | $6.00 | Hot Wheels '20 Toyota Tacoma Baja Blazers | 2023 Hot Wheels 207 Baja Blazers ‘20 Toyota Tacoma White |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `9022822205791192048` | $24.98 | Hot Wheels '20 Toyota Tacoma Baja Blazers | 2023 Hot Wheels White ‘20 Toyota Tacoma, 207/250 \| Baja Blazers 4/10 |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `13104641537400457788` | $15.00 | Hot Wheels '20 Toyota Tacoma Baja Blazers | Hot Wheels ‘20 Toyota Tacoma Double Cab Pickup Truck RAYS Tampo Blue Wheels |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `393449937567310182` | $7.75 | Hot Wheels '20 Toyota Tacoma Baja Blazers | 2023 Hot Wheels ‘20 Toyota Tacoma 4x4 White 207/250 Case N Baja |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `2614420954241329202` | $16.41 | Hot Wheels '20 Toyota Tacoma Baja Blazers | Hot Wheels '20 Toyota Tacoma - HW Dirt |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `3918451358557034930` | $7.49 | Hot Wheels '20 Toyota Tacoma Baja Blazers | HOT WHEELS BAJA BLAZERS '20 TOYOTA TACOMA WHITE 207/250 |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `11107267085854037937` | $24.00 | Hot Wheels '20 Toyota Tacoma Baja Blazers | Lotof2 Hot Wheels '20 Toyota Tacoma Baja Blazers, '20 Toyota Tacoma Hw |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `12563194036387166138` | $10.00 | Hot Wheels '20 Toyota Tacoma Baja Blazers | Hot Wheels '20 Toyota Tacoma pickup truck1 |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `2457136990239760279` | $12.99 | Hot Wheels '20 Toyota Tacoma Baja Blazers | Hot Wheels '20 Toyota Tacoma Baja Blazers White |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `4916442285130090731` | $7.99 | Hot Wheels '20 Toyota Tacoma Baja Blazers | 2023 Hot Wheels '20 Toyota Tacoma White Baja Blazers Series Very Rare |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `7380579571684844174` | $9.90 | Hot Wheels '20 Toyota Tacoma Baja Blazers | Hot Wheels '20 Toyota Tacoma White Baja Blazers 2023 M Case |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `3382335468134165660` | $4.00 | Hot Wheels '20 Toyota Tacoma Baja Blazers | Hot Wheels '20 Toyota Tacoma |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `14005551014732177425` | $9.99 | Hot Wheels '20 Toyota Tacoma Baja Blazers | Hot Wheels '20 Toyota Tacoma Baja Blazers 1:64 White & Blue Truck 2021 |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `841951759677325755` | $20.00 | Hot Wheels '20 Toyota Tacoma Baja Blazers | Hot Wheels '20 Toyota Tacoma Real Riders Swap White Baja Blazers 2023 |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `4576344506672020620` | $8.00 | Hot Wheels '20 Toyota Tacoma Baja Blazers | Hot Wheels '20 Toyota Tacoma White Baja Blazers 2023 M Case S14 |  |
| `ui-scan-33e27f38-48f2-40ba-baf8-cbd5eb2a3f4f` | `8471638721390191089` | $12.99 | Hot Wheels '20 Toyota Tacoma Baja Blazers | Hot Wheels #207 '20 Toyota Tacoma White Baja Blazers 4/10 X2 - New Toys & Collectibles \| Color: White |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `13982723925709684203` | $3.99 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels 90's Street Scene Nissan 300ZX Twin Turbo Diecast Car |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `11553168328442218285` | $14.99 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | 2024 Hot Wheels 90s Street Scene Nissan 300zx Twin Turbo |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `10892755841088220058` | $9.00 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels Nissan 300zx Twin Turbo - 90's Street Scene 3/5 2024 |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `8148100537611234100` | $26.15 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels NISSAN 300ZX TWIN TURBO 90'S STREET SCENE 3/5 1:64 New MODEL JCB |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `5572516192701597306` | $19.99 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels 2024 90’s Street Scene Nissan 300zx Twin Turbo & 1st White. |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `8074178265766292067` | $7.99 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | 2024 Hot Wheels 90’s Street Scene Nissan 300zx Twin Turbo |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `5467431494408564520` | $12.67 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels Car Culture Nissan 300ZX Twin Turbo Collectible |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `905586043963495750` | $7.99 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels 2024 90’s Street Scene Nissan 300zx Twin Turbo 3/5 Nitto |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `15076867100197890447` | $19.99 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels HW Turbo 1 of 5 Nissan 300zx Twin Turbo Zamac GTD24 |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `3812683131280347725` | $18.99 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | hot wheels 90s street scene nissan 300zx twin turbo |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `11315399821059308754` | $15.99 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels Premium Car Culture Ronin Run 2/5 Nissan 300zx Twin Turbo |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `17925754772260351782` | $9.00 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels Nissan 300zx Twin Turbo, 90s Street Scene, 1:64, |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `11641596125993035818` | $5.71 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels Boulevard Nissan 300ZX Twin Turbo |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `10652506814792857817` | $15.00 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels 90s Street Scene Nissan 300zx Twin Turbo |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `1762098764297577402` | $10.00 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels Nissan 300zx Twin Turbo Exclusive Series 90's Street Scene |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `2304966852399329138` | $14.99 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels Nissan 300zx Twin Turbo 2020 HW Turbo Toy Car |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `17741209866352686562` | $5.99 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels Die-Cast Vehicle Nissan 300ZX Twin Turbo |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `2412867707139351353` | $10.00 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels Premium Boulevard Nissan 300ZX Twin Turbo Diecast Car |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `16855223245772421342` | $21.95 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels Nissan 300ZX Twin Turbo Diecast Model Car |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `4510254441546671791` | $27.99 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | 2025 Hot Wheels 90s Street Scene Nissan 300zx Twin Turbo+96 Nissan |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `1219917813400450061` | $16.99 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels Premium Boulevard 2026 Nissan 300ZX Twin Turbo / Bi- Turbo |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `7118647733247347829` | $9.83 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels Nissan 300zx Twin Turbo white #110/250 |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `12136118218501451508` | $14.99 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels ‘90s street scene NISSAN 300ZX TWIN TURBO # 3/5 |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `12922122519867670818` | $19.99 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels Nissan 300ZX Twin Turbo HW Turbo Toy Car |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `7151580192613228106` | $200.00 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels Super Treasure Hunt 2021 Nissan 300ZX Twin Turbo |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `9332314281639592119` | $8.50 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels Car Culture Ronin Run Nissan 300ZX Twin Turbo |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `16624977692064850617` | $3.99 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels Nissan 300ZX Twin Turbo HW Rescue |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `15492797649939550383` | $6.85 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels 2024 90s Street Scene Nissan 300ZX Twin Turbo - New Toys & Collectibles |  |
| `ui-scan-d08ba3b1-547b-4140-99c1-dafb4d4fe2ba` | `17938373831330543084` | $30.00 | Hot Wheels Nissan 300ZX Twin Turbo 90s Street Scene | Hot Wheels Premium Ronin Run Nissan 300zx Twin Turbo |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `2822383972887226199` | $7.99 | Hot Wheels Range Rover Velar HW Turbo | Hot Wheels 2019 Factory Fresh Range Rover Velar |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `1108757008249737251` | $6.19 | Hot Wheels Range Rover Velar HW Turbo | 2019 Hot Wheels Range Rover Velar Factory Fresh 4/10 237/250 |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `5624585400853077112` | $5.99 | Hot Wheels Range Rover Velar HW Turbo | Hot Wheels Factory Fresh 4/10 Range Rover Velar 237/250 For 2019 |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `11710053637640348651` | $3.25 | Hot Wheels Range Rover Velar HW Turbo | Hot Wheels - Range Rover Velar: Factory Fresh #4/10 - #237/250 (2019) *Gray* |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `14946152011637744218` | $39.99 | Hot Wheels Range Rover Velar HW Turbo | Hot Wheels Kroger Exclusive 2019 Factory Fresh Range Rover Velar White |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `6267920795970760261` | $12.99 | Hot Wheels Range Rover Velar HW Turbo | Hot Wheels - Range Rover Velar 2019 - 4/10 - 237/250 - NEW |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `14719801186651705509` | $33.71 | Hot Wheels Range Rover Velar HW Turbo | Hot Wheels Range Rover Velar - Factory Fresh (Primera edición) |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `3680205831048431084` | $25.99 | Hot Wheels Range Rover Velar HW Turbo | Hot Wheels Range Rover Velar 237/250 - Silver - 2019 Mainline A |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `15666759861757237634` | $7.11 | Hot Wheels Range Rover Velar HW Turbo | 2019 Hot Wheels 237 Factory Fresh 4/10 Range Rover Velar Silver Chrome |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `8219640684348204496` | $13.00 | Hot Wheels Range Rover Velar HW Turbo | Hot Wheels Toys \| 2019 Hot Wheels Range Rover Velar Hw Factory Fresh + Bone Shaker Hw Dream Garage \| Color: Silver \| Size: Na \| Landgfinds's Closet |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `9944660097943143347` | $11.99 | Hot Wheels Range Rover Velar HW Turbo | 2019 Hot Wheels Factory Fresh Range Rover Velar Silver 1:64 Diecast 2 |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `18142200706917760918` | $7.99 | Hot Wheels Range Rover Velar HW Turbo | 2019 Hot Wheels Range Rover Velar, Silver Factory Fresh |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `15610467579754664967` | $8.99 | Hot Wheels Range Rover Velar HW Turbo | Range Rover Velar #237 * Silver * 2022 Hot Wheels * New Model |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `534722121654726535` | $12.00 | Hot Wheels Range Rover Velar HW Turbo | Hot Wheels 2019 Kroger Exclusive Range Rover Velar |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `18248788845869000843` | $6.99 | Hot Wheels Range Rover Velar HW Turbo | Hot Wheels 2019 Factory Fresh Series 4/10 Range Rover Velar Fyb37 1:64 |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `10004853687277564780` | $33.71 | Hot Wheels Range Rover Velar HW Turbo | Hot Wheels Range Rover Velar - Recién llegado de fábrica (Primera edición) |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `13598568361347521414` | $11.99 | Hot Wheels Range Rover Velar HW Turbo | 2019 Hot Wheels Range Rover Velar Black 1:64 Diecast 2 3/4" Car |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `10897613937402803430` | $8.30 | Hot Wheels Range Rover Velar HW Turbo | Hot Wheels - Factory Fresh - Range Rover Velar - 4/10 - Factory Sealed |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `12782453751357049328` | $15.00 | Hot Wheels Range Rover Velar HW Turbo | Hot Wheels - Factory Fresh - Range Rover Velar - 4/10 |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `2827926828384392697` | $15.00 | Hot Wheels Range Rover Velar HW Turbo | Hot Wheels Toys \| Hot Wheels Range Rover Velar Toy Car - Gold \| Color: Black/Gold \| Size: Osbb \| Vaaadl's Closet |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `10218434930591432780` | $14.95 | Hot Wheels Range Rover Velar HW Turbo | Hot Wheels Range Rover Velar |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `4651006654666906160` | $9.99 | Hot Wheels Range Rover Velar HW Turbo | Range Rover Velar #119 * Black * Hot Wheels 2019 |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `9230272147138861093` | $39.95 | Hot Wheels Range Rover Velar HW Turbo | Mattel Hot Wheels Range Rover Velar |  |
| `ui-scan-ea48a43b-8d0b-4101-b182-7262e095a14c` | `16622992454639688701` | $23.99 | Hot Wheels Range Rover Velar HW Turbo | Hot Wheels Range Rover Velar Short Card |  |
| `ui-scan-f2c97ce7-17d1-400b-9b4c-fecd1e8ae891` | `1830995056894680445` | $14.99 | 2024 Hot Wheels Premium Car Culture 2-Pack Ford Bronco R & ’17 Ford F-150 Raptor | Hot Wheels Premium Car Culture Ford Bronco R '17 Ford F-150 Raptor |  |
| `ui-scan-f2c97ce7-17d1-400b-9b4c-fecd1e8ae891` | `12882127814799895846` | $8.99 | 2024 Hot Wheels Premium Car Culture 2-Pack Ford Bronco R & ’17 Ford F-150 Raptor | Hot Wheels Car Culture '17 Ford F-150 Raptor |  |
| `ui-scan-f2c97ce7-17d1-400b-9b4c-fecd1e8ae891` | `16566530276829686564` | $3.00 | 2024 Hot Wheels Premium Car Culture 2-Pack Ford Bronco R & ’17 Ford F-150 Raptor | Hot Wheels '17 Ford F-150 Raptor |  |
| `ui-scan-f2c97ce7-17d1-400b-9b4c-fecd1e8ae891` | `15334379887991928666` | $44.99 | 2024 Hot Wheels Premium Car Culture 2-Pack Ford Bronco R & ’17 Ford F-150 Raptor | Hot Wheels '17 Ford F-150 Raptor Collector Edition |  |
| `ui-scan-f2c97ce7-17d1-400b-9b4c-fecd1e8ae891` | `4437056169072832742` | $10.00 | 2024 Hot Wheels Premium Car Culture 2-Pack Ford Bronco R & ’17 Ford F-150 Raptor | Hot Wheels Premium Desert Rally 17 Ford F-150 Raptor |  |
| `ui-scan-f2c97ce7-17d1-400b-9b4c-fecd1e8ae891` | `3401061036859253174` | $4.85 | 2024 Hot Wheels Premium Car Culture 2-Pack Ford Bronco R & ’17 Ford F-150 Raptor | Hot Wheels 17 Ford F-150 Raptor Blue #178 Mainline 2025 Case J Case K \| New Toys1 |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `7902072212565448576` | $25.00 | Hot Wheels the hot Ones Nissan Skyline RS | Hot Wheels Nissan Skyline Rs (kdr30) The Hot Ones Factory Error - No |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `15464576989988832973` | $12.49 | Hot Wheels the hot Ones Nissan Skyline RS | 2026 Hot Wheels Hw The Hot Ones Nissan Skyline Rs (kdr30) Green Black |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `12113509251413655582` | $10.99 | Hot Wheels the hot Ones Nissan Skyline RS | Hot Wheels 2026 The Hot Ones Series 3/8 Nissan Skyline Rs (kdr30) |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `6276962296410914902` | $5.99 | Hot Wheels the hot Ones Nissan Skyline RS | Hot Wheels - The Hot Ones - Nissan Skyline RS Turbo (KDR30) |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `11749241708122326117` | $4.99 | Hot Wheels the hot Ones Nissan Skyline RS | Hot Wheels Target The Hot Ones Nissan Skyline Rs (kdr30) (green) 3/8 |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `16530819008670859923` | $6.00 | Hot Wheels the hot Ones Nissan Skyline RS | hot wheels the hot ones nissan skyline Rs kdr30 |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `15566996245853494512` | $16.99 | Hot Wheels the hot Ones Nissan Skyline RS | Hot Wheels "the Hot Ones Nissan Skyline Rs (kdr30) [green] 3/8, 1:64 |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `8181676708735205862` | $5.00 | Hot Wheels the hot Ones Nissan Skyline RS | hot wheels the hot ones nissan skyline rs kdr30 3/81 |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `17401778459930043911` | $18.99 | Hot Wheels the hot Ones Nissan Skyline RS | Hot Wheels The Hot Ones Nissan Skyline Rs Kdr30 (green) Custom Wheel |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `16226428334088098644` | $6.00 | Hot Wheels the hot Ones Nissan Skyline RS | Hot Wheels The Hot Ones: Nissan Skyline Rs (kdr30) - 3/8 |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `14849729825212547069` | $12.99 | Hot Wheels the hot Ones Nissan Skyline RS | Hot Wheels The Hot Ones Nissan Skyline Rs (kdr30) - 1:64 Diecast Car |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `13995851379256781158` | $4.47 | Hot Wheels the hot Ones Nissan Skyline RS | Hot Wheels The Hot Ones Nissan Skyline RS KDR30 |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `3386665990470999278` | $9.00 | Hot Wheels the hot Ones Nissan Skyline RS | Mattel Toys \| Hot Wheels The Hot Ones Nissan Skyline Rs Turbo Kdr30 1:64 Scale Die-Cast Car Ma \| Color: Green \| Size: 1:64 \| Resresale333's Closet |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `9634513930742729011` | $13.99 | Hot Wheels the hot Ones Nissan Skyline RS | Hot Wheels The Hot Ones Nissan Skyline Rs (kdr30) Green Diecast 1:64 |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `8948008205264269351` | $10.00 | Hot Wheels the hot Ones Nissan Skyline RS | Hot Wheels 2026 Nissan Skyline Rs (kdr30) The Hot Ones 3/8 |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `1807624543904814073` | $14.99 | Hot Wheels the hot Ones Nissan Skyline RS | Hot Wheels The Hot Ones Nissan Skyline Rs (kdr30) Green Car 1/64 Toy |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `2838618515062998091` | $7.99 | Hot Wheels the hot Ones Nissan Skyline RS | Hot Wheels Nissan Skyline RS KDR30 |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `12955597008569635047` | $5.25 | Hot Wheels the hot Ones Nissan Skyline RS | Hot Wheels The Hot Ones Nissan Skyline Rs (kdr30) |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `5601993979075706758` | $16.50 | Hot Wheels the hot Ones Nissan Skyline RS | 6 Hot Wheels 2025 Hw The Hot Ones 3/8 Nissan Skyline Rs (kdr30) The |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `1760823308089202186` | $6.00 | Hot Wheels the hot Ones Nissan Skyline RS | Hot Wheels Toys \| Hot Wheels "The Hot Ones" Nissan Skyline Rs Kdr30 \| Color: Green \| Size: N/A \| Oatmore's Closet |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `14938603466588618826` | $5.95 | Hot Wheels the hot Ones Nissan Skyline RS | 2026 Hot Wheels The Hot Ones 3 Nissan Skyline Rs Kdr30 Jdm Die Cast |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `1139484302176707811` | $4.99 | Hot Wheels the hot Ones Nissan Skyline RS | Hot Wheels The Hot Ones Nissan Skyline Rs (kdr30) 1:64 Green Diecast |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `11457466359023396774` | $9.45 | Hot Wheels the hot Ones Nissan Skyline RS | 2026 Hot Wheels The Hot Ones Nissan Skyline Rs Kdr30 Green Jby68 |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `3294210269583024912` | $40.00 | Hot Wheels the hot Ones Nissan Skyline RS | Hot Wheels The Hot Ones Nissan Skyline Rs (kdr30) Green 1:64 Unopened |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `16458245318035381758` | $9.99 | Hot Wheels the hot Ones Nissan Skyline RS | Hot Wheels Nissan Skyline Rs (kdr30) 3/8 - 2026 The Hot Ones A |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `16904741246948642720` | $10.00 | Hot Wheels the hot Ones Nissan Skyline RS | 2025 Hot Wheels The Hot Ones Nissan Skyline Rs (kdr30) 3/8 |  |
| `ui-scan-02913d6a-b421-41f1-9a6f-2aebbeaa8c78` | `10050788275589661245` | $11.00 | Hot Wheels the hot Ones Nissan Skyline RS | 2026 Hot Wheels The Hot Ones Nissan Skyline Rs (kdr30) Metallic Green |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `10345238425037520292` | $16.99 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | M2 Machines Volkswagen Double Cab Bus |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `15338466679685175479` | $19.95 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | M2 Machines 1960 Volkswagen Delivery Van School Bus Diecast Model Car |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `13525898970115586799` | $24.99 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | 1959 VW Microbus U.S.A. Model (Maui and Sons) - M2 Machines Diorama |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `11732950582617947869` | $275.75 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | M2 Auto-thentics Bus/beetle Set & Chase Bus Msj303 Exclusives 7 Vw |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `10966473249750814561` | $12.99 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | M2 Machines 32500-105 1958 VW Microbus 15 Window USA Model |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `14542546316450109266` | $39.99 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | M2 Machines 1960 VW Double Cab Truck & 1960 VW 15-Window Bus Auto Haulers Tw40 |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `9153928340257058985` | $13.99 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | M2 Machines 1958 VW Microbus 15 Window Owen's Mobile TV Repair R105 1:64 |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `17009460314939779015` | $19.99 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | M2 Machines 1958 Vw Microbus 15 Window Usa Model |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `15566353897706897547` | $100.00 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | M2 Machines VW Microbus USA model CHASE |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `8832978552373625981` | $19.98 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | M2 Machines Auto-dreams 1959 Vw Microbus Deluxe Usa Model Wmts05 Bc1 |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `3002749593237855818` | $69.99 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | 2017 M2 Machines Rare Limited 1959 Vw Volkswagen Microbus Deluxe / |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `11498009787339036593` | $29.99 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | 2016 M2 Machines Walmart Exclusive 1959 Vw Microbus Deluxe Usa Model |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `9765535758548072822` | $30.00 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | M2 Machines - Auto-Thentics - 1959 VW Microbus Deluxe USA Model R67 - 1:241 |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `8266264691114815934` | $28.98 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | Volkswagen Combi Bus M2 Machines O'reilly Auto Parts Christmas |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `10045877863035989912` | $279.99 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | M2 Machines 1960 Vw Microbus 15 Window Usa Model Super Chase – Gold |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `4435204435791113915` | $34.99 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | M2 Machines 1960 Vw Microbus Deluxe Auto-lift S03 13-03 Walmart |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `12570008055352451415` | $9.99 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | M2 Machines 1/64 Scale 1960 Vw Delivery Van School Bus Dk Yellow Hs 22 |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `3212285465360380493` | $38.00 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | m2 machines 1959 vw microbus deluxe U.S.A Model |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `11271127864940483598` | $12.99 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | M2 Machines '58 VW Microbus 15 Window USA Model |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `4970951208585352246` | $8.98 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | M2 Machines Auto-thentics – 1959 Vw Microbus Deluxe Usa Model – Vws01 |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `15774333534331883384` | $28.99 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | M2 Machines 1960 Vw Double Cab W/ Trailer & 1960 Vw 15 Window Bus |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `10548836996133653046` | $12.98 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | M2 Machines 1959 Vw Microbus Deluxe Usa Model R08 16-04 Model Kit Ab6 |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `12250602320815468623` | $79.95 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | M2 MACHINES 1960 VW MICROBUS DELUXE USA MODEL 2014 DIECAST |  |
| `ui-scan-734393fd-6b6a-4e78-8f40-fea03f233693` | `3130915987400014700` | $35.00 | M2 Machines Coca Cola 1959 VW Microbus Deluxe USA Share A Coke With Mom | M2 Machines 1962 Vw Microbus Deluxe Usa Model - 32500 14-02 Green 1:64 |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `11045677078386388369` | $6.97 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 1954 Studebaker 3R Truck - Planters |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `3929436546805571079` | $10.00 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines Planters 1954 Studebaker 3r Truck R105 23-54 |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `3305708006392555272` | $16.66 | M2 Machines Planters 1954 Studebaker 3R Truck | Planters - 1954 Studebaker 3R Truck by M2 Machines |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `5440126686899184816` | $6.99 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines Drivers - 1954 Studebaker 3R Planters Peanuts Shop Truck |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `5682423051159470411` | $34.24 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines "Planters Peanuts" 1954 Studebaker Truck Die-Cast Toy Car Sealed Mint |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `11914557174040000243` | $14.99 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines 1954 Studebaker 3r Truck Planters 23-54 1:64 Scale |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `15338780303853350517` | $6.97 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines Auto-Drivers Release 33 1:64 1954 Studebaker 3R Truck 15-12 |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `14758501925315882454` | $10.12 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines 1954 Studebaker 3r Truck R105 Planters Die Cast |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `17911180037456035711` | $14.20 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines Planters 1954 Studebaker 3R Truck Diecast 1:64 Yellow. {RR}. |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `14578849282021136429` | $12.95 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines Auto-Drivers R56- 1954 Studebaker 3R Truck |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `7089491253240281065` | $16.99 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines - Planters - 1954 Studebaker 3r Truck - R105 23-54 |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `5949302882324284349` | $12.00 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines 1954 Studebaker 3R Truck Planters Peanuts |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `13581705621949996800` | $5.99 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines Drivers - Crane Cams 1954 Studebaker 3R Pickup Truck |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `13593702333544514940` | $16.00 | M2 Machines Planters 1954 Studebaker 3R Truck | 1/6 M2 Machines Auto Drivers R105 1954 Planters Studebaker 3r Pickup |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `8239133517591907460` | $8.00 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines Planters 1954 Studebaker 3r Truck |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `9841424732606196963` | $12.95 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines Auto-Drivers 1:64 R105 1954 Studebaker 3R Truck |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `1962153625833649602` | $6.99 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines Planters Peanuts 1954 Studebaker 3r Truck R105 23-54 C |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `17449625613629536394` | $15.00 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 1954 Studebaker 3R Truck R07 18-011 |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `10300581539676385791` | $14.95 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines Bp 1954 Studebaker 3r Pickup Truck Black 10-26 |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `9625490667216012096` | $12.99 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines 1:64 Scale Auto Drivers 1954 Studebaker 3r Pickup Truck |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `875218098460713324` | $28.00 | M2 Machines Planters 1954 Studebaker 3R Truck | Nip M2 Machines 1954 Studebaker 3r Truck 1/64 |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `5039800135167823140` | $15.19 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines 1954 Studebaker 3R Truck R105 (Planters) - New Toys & Collectibles \| Color: Yellow |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `14059035967848778674` | $15.00 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines 1954 Studebaker 3r Truck |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `16027037931616897850` | $28.00 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines Auto-drivers 1954 Studebaker 3r Truck R36 1:64 |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `4506243173206728005` | $20.00 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Auto Trucks 1:64 1954 Studebaker 3R Truck Diecast Car Toys |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `16808454107308965014` | $9.99 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines Auto-trucks 1954 Studebaker 3r 1/64 Scale Diecast Pick-up |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `10328139652166817435` | $10.99 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines Limited Edition Auto-drivers 1954 Studebaker 3r Truck 1:64 |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `2837374826067532606` | $7.89 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines M2 1954 Studebaker 3R Truck Planters Nuts 1:64 Scale - New Toys & Collectibles |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `11823279826161434394` | $28.95 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines 1954 Studebaker 3r Auto Trucks - 31500 10-26 Nrfp 2010 |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `4111061233514546466` | $10.00 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines 1954 Studebaker 3r Truck Red R76 8,480pcs Auto-drivers |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `13782850294665412716` | $7.99 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines Auto Drivers R105 1954 Planters Studebaker 3R Pickup Truck |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `9898902661317862782` | $18.95 | M2 Machines Planters 1954 Studebaker 3R Truck | 2021 M2 Machines 1954 Studebaker 3r Truck R76 21-20 Diecast |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `8224904226410342198` | $19.95 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines 1954 Studebaker 3r Truck (c73004200) |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `18388129709592893259` | $9.99 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines Auto Trucks 1954 Studebaker 3r Pickup 2010 10-26 R15 |  |
| `ui-scan-db987544-a868-48aa-a82f-0d5c2e16e5b0` | `8434472395498434749` | $15.00 | M2 Machines Planters 1954 Studebaker 3R Truck | M2 Machines Diecast 1954 Studebaker 3r Truck Limited Edition Of 8480 |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `2838618515062998091` | $7.99 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | Hot Wheels Nissan Skyline RS KDR30 |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `5936023503318969087` | $2.49 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | Hot Wheels Nissan Skyline RS (KDR30) \| J-Imports Series 1/10 |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `10935994168222278486` | $5.00 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | Hot Wheels Nissan Skyline Rs (kdr30) - Hw J-imports 1/10 (2024) |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `4639292289620179266` | $4.95 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | Mattel Hot Wheels HW J-Import Nissan Skyline RS (KDR30) |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `17153570001185633360` | $7.49 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | Hot wheels 2024 HW J-imports 1 of 10 Nissan Skyline RS KDR30 purple HTC40 short card |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `18434229656505584182` | $5.00 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | Hot Wheels HW J- Imports 1/10 (2021) Green Nissan Skyline RS Kdr30 |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `11327348366847403524` | $4.99 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | 2024 HOT WHEELS NISSAN SKYLINE RS (KDR30) Purple JDM J-IMPORTS #44 |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `15190291494140159076` | $6.00 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | Hot Wheels Toys \| 2024 Hot Wheels Nissan Skyline Rs (Kdr30)1/10 Hw J-Imports 44/250 \| Color: Green \| Size: N/A \| Oatmore's Closet |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `14715948783434701230` | $10.78 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | Hot Wheels 2024 Hw J-imports Series 44 Nissan Skyline Rs (kdr30) |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `9299643292551770047` | $5.99 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | 2024 Hot Wheels Nissan Skyline RS (KDR30)1/10 HW J-Imports 44/2501 |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `15599374349609188207` | $10.98 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | Hot Wheels Nissan Skyline RS KDR30 J- Imports Series 1/10 |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `5705273278537906798` | $7.95 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | 2024 Hot Wheels 44/250 NISSAN SKYLINE RS [KDR30] HW J-IMPORTS 1/10 Box |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `7853302133316233109` | $4.99 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | Rare Japanese Hot Wheels 2024 Nissan Skyline Rs Turbo Kdr30 J-import |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `7987265737713529177` | $3.00 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | Hot Wheels Nissan Skyline RS (KDR30) Green 2024 HW J-Imports Intl. Card1 |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `6011987325989204337` | $7.49 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | 2024 Hot Wheel Nissan Skyline Rs [kdr30] 44/250 Hw J-imports 1/10 |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `14030737874203273655` | $1.99 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | Hot Wheels Nissan Skyline RS (KDR30) |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `2092641700106836218` | $2.50 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | Hot Wheels HW J-IMPORTS 1/10 Nissan Skyline RS (KDR30) 44/250 (Green) |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `14680924661925410970` | $2.80 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | Hot Wheels 2024 Hw J-imports 1/10 Green Nissan Skyline Rs (kdr30) |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `3868033331759860931` | $6.49 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | 2024 Hot Wheels Hotwheels Hw J-imports Nissan Skyline Rs (kdr30) Green |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `13070920123352053404` | $4.00 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | 2024 Hot Wheels Nissan Skyline RS (KDR30) |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `13351248563814600244` | $10.54 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | 2024 Hot Wheels Nissan Skyline Rs (kdr30) Hw J-imports 1/10 Olive |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `1520256740737682382` | $2.99 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | 2024 Hot Wheels Hw J-imports Nissan Skyline Rs [kdr30], 44/250 Green |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `9395088891038110872` | $7.00 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | 2024 Hot Wheels Nissan Skyline Rs (kdr30) 1/10 Hw J-imports 44/250 |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `17028763866625075688` | $29.89 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | Hot Wheels 2024 Hw J-imports Nissan Skyline Rs (kdr30) Green 44/250 |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `1146173574407828353` | $2.85 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | Hot Wheels 2024 J-imports 1/10 Nissan Skyline Rs Kdr30 44/250 Purple |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `12739287576392385190` | $15.25 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | Hot Wheels 2024 Nissan Skyline RS KDR30 MIP J-Imports Japan Import Coupe |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `8339988317871993708` | $7.00 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | Hot Wheels Nissan Skyline RS (KDR30) Diecast1 |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `360738894330512998` | $26.99 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | 2024 Hot Wheels Nissan Skyline Rs (kdr30) Green J-imports 1/10 Case - |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `7595725719484676664` | $8.99 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | Nissan Skyline Rs (kdr30) Turbo Green Hot Wheels 2024 Hw J-imports |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `10010510210071214139` | $9.99 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | 2024 Hot Wheels J-imports 1/10 Nissan Skyline Rs Kdr30 Purple 44/250 |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `16530819008670859923` | $6.00 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | hot wheels the hot ones nissan skyline Rs kdr30 |  |
| `ui-scan-21be5e58-1c6d-490e-872c-a5c93f438f35` | `12671267748108891956` | $10.00 | Hot Wheels HW J-Imports Purple Nissan Skyline RS (KDR30) | 2024 Hot Wheels Mainline Nissan Skyline Rs [kdr30] Green J-imports |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `2008002290747836180` | $5.58 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hot Wheels Custom '01 Acura Integra GSR, J-Imports 2/10 [Green] |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `3172178450191212708` | $8.99 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hot Wheels Boulevard Custom 01 Acura Integra GSR |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `9871243700937162581` | $10.00 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hotwheels Custom'01 Acura Integra GSR-1/64 diecast car |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `5618245335051469007` | $91.41 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | '01 Acura Integra GSR Custom Hot Wheels/Matchbox Black Series w/Real Riders |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `13680344237170047855` | $2.63 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hot Wheels Custom '01 Acura Integra GSR |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `9112881604839308167` | $38.10 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Vintage 2015 White Custom '01 Acura Integra GSR Hot Wheels Car |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `18076053875923601326` | $9.00 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hot Wheels Speed Blur Custom '01 Acura Integra GSR Diecast Car |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `18322985964915349359` | $3.48 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hot Wheels Nightburnerz Custom '01 Acura Integra GSR Die-Cast Car |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `16280005739996608178` | $16.87 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hot Wheels Custom '01 Acura Integra GSR - HW J-Imports 98/250 rare 1/64 Die-Cast Model |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `5971147289094652746` | $91.41 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Custom '01 Acura Integra GSR CUSTOM Hot Wheels Route 66 Series w/RR |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `16543851434960306680` | $22.88 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hot Wheels Custom 01 Acura Integra Gsr 1:64 Diecast Car |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `15026782466200891645` | $14.04 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hot Wheels Custom '01 Acura Integra GSR #89/250 |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `5735947669011431902` | $9.99 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hot Wheels Boulevard Custom '01 Acura Integra GSR #107 (purple) |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `5381979924161372460` | $91.41 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Custom '01 Acura Integra GSR Custom Hot Wheels Fire Rods Series w/ Real Riders |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `8527212990557971302` | $12.00 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | 2022 Hot Wheels Hw J-Imports Green Custom '01 Acura Integra Gsr #98/250 Nip \| Color: Green \| Size: Osbb \| Pm-41013889's Closet |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `7099647783370778372` | $15.00 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hot Wheels Custom '01 Acura Integra GSR *SHORT CARD* |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `18290306579807645205` | $20.40 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hot Wheels Custom '01 Acura Integra GSR - Nightburnerz (negro) |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `17143563432649053448` | $3.95 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hot Wheels Custom '01 Acura Integra Gsr - Dollar General Exclusive |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `16552344741856514565` | $91.41 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | '01 Acura Integra GSR Custom Hot Wheels Dr. Seuss Series w/RR |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `16298663918050552919` | $10.99 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hot Wheels - Premium Boulevard - Custom 01 Acura Integra Gsr - 1:64 |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `1656143692076865014` | $17.31 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hot Wheels Custom '01 Acura Integra GSR - 2016 Nightburnerz (First Edition) |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `14398841641477045891` | $10.00 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hot Wheels Toys \| Nwt Hot Wheels Custom '01 Acura Integra Gsr - Speed Blur \| Color: Purple/White \| Size: Osb \| Speed41racer3's Closet |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `9054479131240285435` | $91.41 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Custom '01 Acura Integra GSR Custom Hot Wheels Candy Striper Girl Series w/RR |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `2625099837153423951` | $22.99 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hot Wheels Premium Boulevard Custom '01 Acura Integra GSR |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `15090571952853966019` | $25.00 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Custom '01 Acura Integra GSR - Hotwheels Zamac ('17) |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `6022103718192383084` | $21.70 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hot Wheels Custom '01 Acura Integra GSR - Neon Speeders HLH72 HRW73 rare 1/64 Die-Cast Model |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `14282289570089920073` | $12.30 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Custom '01 Acura Integra Gsr Boost Brigade Hot Wheels Car |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `10464275405038741093` | $91.41 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | White '01 Acura Integra GSR Custom Hot Wheels Smurfs Series w/RR |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `12772095266835026089` | $4.99 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hot Wheels 2018 Custom '01 Acura Integra GSR |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `2540687801608765404` | $13.00 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hot Wheels Premium Boulevard Custom '01 Acura Integra Gsr - Diecast |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `15040797585516290978` | $15.37 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hot Wheels Custom '01 Acura Integra GSR - HW J-Imports |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `10329668352302408287` | $15.00 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hot Wheels Custom '01 Acura Integra GSR 2022 Factory Sealed3 |  |
| `ui-scan-89c7805b-5226-494a-b7c1-767e6963fd70` | `9412146631102793936` | $7.00 | Hot Wheels Premium Boulevard Custom '01 Acura Integra purplr | Hot Wheels Custom ‘01 Acura Integra GSR |  |
