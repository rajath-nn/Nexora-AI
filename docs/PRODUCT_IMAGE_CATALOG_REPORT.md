# NEXORA AI — Top 100 Product Image Catalog & Licensing Report

> [!NOTE]
> All sales statistics (`total_quantity_sold`, `total_revenue`, `avg_unit_price`) originate from **historical UCI Online Retail transactions (December 2010–December 2011)** in `data/processed/products.csv`.

## Summary

- **Total catalog products (`products.csv`):** 3,665
- **Audited high-volume slice:** Top 100 products by `total_quantity_sold`
- **Verified `exact_sku` images:** 0 (0.00% of catalog — proprietary 2010–2011 wholesale SKU photos are not scraped)
- **Verified `category_fallback` images:** 2,349 (64.09% of catalog; `0` `exact_sku`) — see Phase 9.7 expansion below
- **Pending products in registry:** 1
- **Rejected products in registry:** 0
- **Distinct curated image files in `data/product_images/images/`:** 66

## Curated Image Licensing & Attribution Registry

Every retained image in `data/product_images/images/` is sourced from Wikimedia Commons under an open license or public domain dedication. **Modification notice:** all 66 local files were resized to a maximum of `400 × 400` pixels and converted/re-encoded to WebP.

| Local WebP Filename | Original Commons File Title | Source URL | Creator / Author | License & Version | License Deed URL | Attribution Text | Modification Notice | Attribution / Share-Alike Requirements |
|---|---|---|---|---|---|---|---|---|
| `cat_cake_stand.webp` | `File:Stand,_cake_(AM_1994.112-1).jpg` | https://commons.wikimedia.org/wiki/File:Stand,_cake_(AM_1994.112-1).jpg | Unknown author (Auckland Museum) | `CC BY 4.0` | https://creativecommons.org/licenses/by/4.0 | Auckland Museum / Wikimedia Commons (CC BY 4.0) | Resized to max 400 × 400 and converted/re-encoded to WebP | Credit institution, link license, indicate resize/WebP conversion. |
| `cat_ceramic_jar.webp` | `File:Storage_Jar.jpg` | https://commons.wikimedia.org/wiki/File:Storage_Jar.jpg | anonymous | `CC BY 4.0` | https://creativecommons.org/licenses/by/4.0 | anonymous / Wikimedia Commons (CC BY 4.0) | Resized to max 400 × 400 and converted/re-encoded to WebP | Credit creator, link license, indicate resize/WebP conversion. |
| `cat_colored_pencils.webp` | `File:Buntstifte_--_2021_--_9164.jpg` | https://commons.wikimedia.org/wiki/File:Buntstifte_--_2021_--_9164.jpg | Dietmar Rabich | `CC BY-SA 4.0` | https://creativecommons.org/licenses/by-sa/4.0 | Dietmar Rabich / Wikimedia Commons (CC BY-SA 4.0) | Resized to max 400 × 400 and converted/re-encoded to WebP | Credit creator, link license, indicate resize/WebP conversion, ShareAlike (CC BY-SA 4.0). |
| `cat_crayons.webp` | `File:Crayones_de_colores.jpg` | https://commons.wikimedia.org/wiki/File:Crayones_de_colores.jpg | Ehécatl Cabrera | `CC BY-SA 4.0` | https://creativecommons.org/licenses/by-sa/4.0 | Ehécatl Cabrera / Wikimedia Commons (CC BY-SA 4.0) | Resized to max 400 × 400 and converted/re-encoded to WebP | Credit creator, link license, indicate resize/WebP conversion, ShareAlike (CC BY-SA 4.0). |
| `cat_cupcake_cases.webp` | `File:Cupcake_Liners_(3313459904).jpg` | https://commons.wikimedia.org/wiki/File:Cupcake_Liners_(3313459904).jpg | Vegan Feast Catering | `CC BY 2.0` | https://creativecommons.org/licenses/by/2.0 | Vegan Feast Catering / Wikimedia Commons (CC BY 2.0) | Resized to max 400 × 400 and converted/re-encoded to WebP | Credit creator, link license, indicate resize/WebP conversion. |
| `cat_folding_fan.webp` | `File:Fan,_folding_(AM_3122-1).jpg` | https://commons.wikimedia.org/wiki/File:Fan,_folding_(AM_3122-1).jpg | Auckland Museum (creator unrecorded) | `CC BY 4.0` | https://creativecommons.org/licenses/by/4.0 | Auckland Museum / Wikimedia Commons (CC BY 4.0) | Resized to max 400 × 400 and converted/re-encoded to WebP | Credit institution, link license, indicate resize/WebP conversion. |
| `cat_glass_marbles.webp` | `File:Glass_Marble.jpg` | https://commons.wikimedia.org/wiki/File:Glass_Marble.jpg | Chong Tian Lin | `CC BY-SA 4.0` | https://creativecommons.org/licenses/by-sa/4.0 | Chong Tian Lin / Wikimedia Commons (CC BY-SA 4.0) | Resized to max 400 × 400 and converted/re-encoded to WebP | Credit creator, link license, indicate resize/WebP conversion, ShareAlike (CC BY-SA 4.0). |
| `cat_lunch_box.webp` | `File:Box-veggies-and-two-apples.jpg` | https://commons.wikimedia.org/wiki/File:Box-veggies-and-two-apples.jpg | Hay Kranen | `CC0` | https://creativecommons.org/publicdomain/zero/1.0/ | Hay Kranen / Wikimedia Commons (CC0) | Resized to max 400 × 400 and converted/re-encoded to WebP | Public domain dedication (CC0 1.0); no attribution legally required. |
| `cat_paper_napkins.webp` | `File:Napkins_-_isolated.png` | https://commons.wikimedia.org/wiki/File:Napkins_-_isolated.png | Alanthebox | `CC0` | https://creativecommons.org/publicdomain/zero/1.0/ | Alanthebox / Wikimedia Commons (CC0) | Resized to max 400 × 400 and converted/re-encoded to WebP | Public domain dedication (CC0 1.0); no attribution legally required. |
| `cat_party_bunting.webp` | `File:Bunting_flags_(Unsplash).jpg` | https://commons.wikimedia.org/wiki/File:Bunting_flags_(Unsplash).jpg | Chris Lawton | `CC0` | https://creativecommons.org/publicdomain/zero/1.0/ | Chris Lawton / Unsplash via Wikimedia Commons (CC0) | Resized to max 400 × 400 and converted/re-encoded to WebP | Public domain dedication (CC0 1.0); no attribution legally required. |
| `cat_popcorn_bucket.webp` | `File:Bucket_for_popcorn.jpg` | https://commons.wikimedia.org/wiki/File:Bucket_for_popcorn.jpg | Corn cheese | `CC BY-SA 4.0` | https://creativecommons.org/licenses/by-sa/4.0 | Corn cheese / Wikimedia Commons (CC BY-SA 4.0) | Resized to max 400 × 400 and converted/re-encoded to WebP | Credit creator, link license, indicate resize/WebP conversion, ShareAlike (CC BY-SA 4.0). |
| `cat_teacup_saucer.webp` | `File:Teacup_and_Saucer_with_Purple_Daffodill_Transfer_-_DPLA_-_fc9402c794a1836032e6069c975182ab.jpg` | https://commons.wikimedia.org/wiki/File:Teacup_and_Saucer_with_Purple_Daffodill_Transfer_-_DPLA_-_fc9402c794a1836032e6069c975182ab.jpg | Spode (via DPLA) | `Public domain` | https://creativecommons.org/publicdomain/mark/1.0/ | DPLA / Spode (Public domain) | Resized to max 400 × 400 and converted/re-encoded to WebP | Public domain; no attribution legally required (provenance retained). |
| `cat_tealight_holder.webp` | `File:2006-12-14Adventslicht02.jpg` | https://commons.wikimedia.org/wiki/File:2006-12-14Adventslicht02.jpg | Wildfeuer | `CC BY 2.5` | https://creativecommons.org/licenses/by/2.5 | Wildfeuer / Wikimedia Commons (CC BY 2.5) | Resized to max 400 × 400 and converted/re-encoded to WebP | Credit creator, link license, indicate resize/WebP conversion. |
| `cat_tote_bag.webp` | `File:Canvas_two-tone_tote_Navy_and_Natural7_(9038437258).jpg` | https://commons.wikimedia.org/wiki/File:Canvas_two-tone_tote_Navy_and_Natural7_(9038437258).jpg | Tom Beatty | `CC BY 2.0` | https://creativecommons.org/licenses/by/2.0 | Tom Beatty / Wikimedia Commons (CC BY 2.0) | Resized to max 400 × 400 and converted/re-encoded to WebP | Credit creator, link license, indicate resize/WebP conversion. |
| `cat_watercolor_paint.webp` | `File:Aquarellkasten_Pinsel.jpg` | https://commons.wikimedia.org/wiki/File:Aquarellkasten_Pinsel.jpg | 100wass | `CC BY-SA 4.0` | https://creativecommons.org/licenses/by-sa/4.0 | 100wass / Wikimedia Commons (CC BY-SA 4.0) | Resized to max 400 × 400 and converted/re-encoded to WebP | Credit creator, link license, indicate resize/WebP conversion, ShareAlike (CC BY-SA 4.0). |
| `cat_wicker_heart.webp` | `File:Wicker_Heart_Wreath,_Coggeshall,_Essex_England_darker.jpg` | https://commons.wikimedia.org/wiki/File:Wicker_Heart_Wreath,_Coggeshall,_Essex_England_darker.jpg | Acabashi | `CC BY-SA 4.0` | https://creativecommons.org/licenses/by-sa/4.0 | Acabashi / Wikimedia Commons (CC BY-SA 4.0) | Resized to max 400 × 400 and converted/re-encoded to WebP | Credit creator, link license, indicate resize/WebP conversion, ShareAlike (CC BY-SA 4.0). |
| `cat_ceramic_plate.webp` | `File:Unknown_artist_-_Dinner_Plate_-_1955.121_-_Cleveland_Museum_of_Art.jpg` | https://commons.wikimedia.org/wiki/File:Unknown_artist_-_Dinner_Plate_-_1955.121_-_Cleveland_Museum_of_Art.jpg | Unknown artist (Cleveland Museum of Art) | `CC0 1.0 Universal` | https://creativecommons.org/publicdomain/zero/1.0/ | Unknown artist (Cleveland Museum of Art) / Wikimedia Commons (CC0 1.0) | Resized to max 400 × 400 and converted/re-encoded to WebP | Public domain dedication (CC0 1.0); no attribution legally required (provenance retained). |
| `cat_ceramic_tea_set.webp` | `File:Porcelain_tea_service.jpg` | https://commons.wikimedia.org/wiki/File:Porcelain_tea_service.jpg | anonymous (The National Museum in Kraków, Digital ID 344107) | `CC0 1.0 Universal` | https://creativecommons.org/publicdomain/zero/1.0/ | anonymous (The National Museum in Kraków) / Wikimedia Commons (CC0 1.0) | Resized to max 400 × 400 and converted/re-encoded to WebP | Public domain dedication (CC0 1.0); no attribution legally required (provenance retained). |
| `cat_hanging_heart_tealight.webp` | `File:Lantern_(8304523158).jpg` | https://commons.wikimedia.org/wiki/File:Lantern_(8304523158).jpg | Timo Newton-Syms | `CC BY-SA 2.0` | https://creativecommons.org/licenses/by-sa/2.0 | Timo Newton-Syms / Wikimedia Commons (CC BY-SA 2.0) | Resized to max 400 × 400 and converted/re-encoded to WebP | Credit creator, link license, indicate resize/WebP conversion, ShareAlike (CC BY-SA 2.0). |
| `cat_soft_lunch_bag.webp` | `File:WLM_in_Ukraine_2022_souvenirs_–_thermal_bag.jpg` | https://commons.wikimedia.org/wiki/File:WLM_in_Ukraine_2022_souvenirs_%E2%80%93_thermal_bag.jpg | Anna Korbut, Wikimedia Ukraine | `CC0 1.0 Universal` | https://creativecommons.org/publicdomain/zero/1.0/ | Anna Korbut, Wikimedia Ukraine / Wikimedia Commons (CC0 1.0) | Resized to max 400 × 400 and converted/re-encoded to WebP | Public domain dedication (CC0 1.0); no attribution legally required (provenance retained). |
| `cat_spice_storage_tins.webp` | `File:Maison_Des_Thes_Metal_Box_01.jpg` | https://commons.wikimedia.org/wiki/File:Maison_Des_Thes_Metal_Box_01.jpg | Mojmir Churavy | `CC BY-SA 4.0` | https://creativecommons.org/licenses/by-sa/4.0 | Mojmir Churavy / Wikimedia Commons (CC BY-SA 4.0) | Resized to max 400 × 400 and converted/re-encoded to WebP | Credit creator, link license, indicate resize/WebP conversion, ShareAlike (CC BY-SA 4.0). |

## Top 100 Products by Historical Quantity Sold

| # | StockCode | Description | Qty Sold | Revenue (£) | Avg Price (£) | Verification Status | Match Type | Local Image |
|---:|---|---|---:|---:|---:|---|---|---|
| 1 | `23843` | PAPER CRAFT , LITTLE BIRDIE | 80,995 | £168,469.60 | £2.08 | `verified` | `category_fallback` | `cat_paper_bird.webp` |
| 2 | `23166` | MEDIUM CERAMIC TOP STORAGE JAR | 77,916 | £81,416.73 | £1.22 | `verified` | `category_fallback` | `cat_ceramic_jar.webp` |
| 3 | `84077` | WORLD WAR 2 GLIDERS ASSTD DESIGNS | 54,319 | £13,558.41 | £0.29 | `verified` | `category_fallback` | `cat_glider_plane.webp` |
| 4 | `22197` | POPCORN HOLDER | 49,160 | £37,206.88 | £0.84 | `verified` | `category_fallback` | `cat_popcorn_bucket.webp` |
| 5 | `85099B` | JUMBO BAG RED RETROSPOT | 46,078 | £85,040.54 | £2.02 | `verified` | `category_fallback` | `cat_tote_bag.webp` |
| 6 | `85123A` | WHITE HANGING HEART T-LIGHT HOLDER | 36,763 | £100,547.45 | £2.89 | `verified` | `category_fallback` | `cat_hanging_heart_tealight.webp` |
| 7 | `84879` | ASSORTED COLOUR BIRD ORNAMENT | 35,263 | £56,413.03 | £1.68 | `verified` | `category_fallback` | `cat_bird_ornament.webp` |
| 8 | `21212` | PACK OF 72 RETROSPOT CAKE CASES | 33,670 | £16,381.88 | £0.55 | `verified` | `category_fallback` | `cat_cupcake_cases.webp` |
| 9 | `23084` | RABBIT NIGHT LIGHT | 27,153 | £51,251.24 | £2.01 | `verified` | `category_fallback` | `cat_fairy_lights.webp` |
| 10 | `22492` | MINI PAINT SET VINTAGE | 26,076 | £16,039.24 | £0.66 | `verified` | `category_fallback` | `cat_watercolor_paint.webp` |
| 11 | `22616` | PACK OF 12 LONDON TISSUES | 25,329 | £7,261.77 | £0.33 | `verified` | `category_fallback` | `cat_tissues.webp` |
| 12 | `21977` | PACK OF 60 PINK PAISLEY CAKE CASES | 24,230 | £11,611.00 | £0.55 | `verified` | `category_fallback` | `cat_cupcake_cases.webp` |
| 13 | `17003` | BROCADE RING PURSE | 22,927 | £5,969.61 | £0.32 | `verified` | `category_fallback` | `cat_coin_purse.webp` |
| 14 | `22178` | VICTORIAN GLASS HANGING T-LIGHT | 22,404 | £28,735.36 | £1.43 | `verified` | `category_fallback` | `cat_tealight_holder.webp` |
| 15 | `15036` | ASSORTED COLOURS SILK FAN | 21,876 | £16,044.44 | £0.81 | `verified` | `category_fallback` | `cat_folding_fan.webp` |
| 16 | `21915` | RED  HARMONICA IN BOX | 20,945 | £23,756.43 | £1.26 | `verified` | `category_fallback` | `cat_harmonica.webp` |
| 17 | `22386` | JUMBO BAG PINK POLKADOT | 20,148 | £37,254.36 | £2.02 | `verified` | `category_fallback` | `cat_tote_bag.webp` |
| 18 | `23203` | JUMBO BAG VINTAGE DOILY | 19,198 | £37,109.94 | £2.06 | `verified` | `category_fallback` | `cat_tote_bag.webp` |
| 19 | `20725` | LUNCH BAG RED RETROSPOT | 17,776 | £28,158.80 | £1.66 | `verified` | `category_fallback` | `cat_soft_lunch_bag.webp` |
| 20 | `84991` | 60 TEATIME FAIRY CAKE CASES | 17,664 | £8,604.62 | £0.55 | `verified` | `category_fallback` | `cat_cupcake_cases.webp` |
| 21 | `85099F` | JUMBO BAG STRAWBERRY | 16,771 | £30,569.32 | £2.01 | `verified` | `category_fallback` | `cat_tote_bag.webp` |
| 22 | `22469` | HEART OF WICKER SMALL | 16,768 | £28,217.09 | £1.64 | `verified` | `category_fallback` | `cat_wicker_heart.webp` |
| 23 | `84946` | ANTIQUE SILVER T-LIGHT GLASS | 16,436 | £19,193.17 | £1.24 | `verified` | `category_fallback` | `cat_tealight_holder.webp` |
| 24 | `22693` | GROW A FLYTRAP OR SUNFLOWER IN TIN | 15,940 | £17,226.20 | £1.24 | `verified` | `category_fallback` | `cat_grow_kit.webp` |
| 25 | `22086` | PAPER CHAIN KIT 50'S CHRISTMAS | 15,591 | £42,584.13 | £2.94 | `verified` | `category_fallback` | `cat_party_bunting.webp` |
| 26 | `84755` | COLOUR GLASS T-LIGHT HOLDER HANGING | 15,563 | £9,566.51 | £0.65 | `verified` | `category_fallback` | `cat_tealight_holder.webp` |
| 27 | `47566` | PARTY BUNTING | 15,279 | £68,785.23 | £4.88 | `verified` | `category_fallback` | `cat_party_bunting.webp` |
| 28 | `22961` | JAM MAKING SET PRINTED | 15,039 | £21,147.55 | £1.47 | `verified` | `category_fallback` | `cat_jam_jars.webp` |
| 29 | `22151` | PLACE SETTING WHITE HEART | 14,853 | £5,912.19 | £0.43 | `verified` | `category_fallback` | `cat_wicker_heart.webp` |
| 30 | `22952` | 60 CAKE CASES VINTAGE CHRISTMAS | 14,736 | £7,418.40 | £0.54 | `verified` | `category_fallback` | `cat_cupcake_cases.webp` |
| 31 | `21213` | PACK OF 72 SKULL CAKE CASES | 14,302 | £6,855.46 | £0.54 | `verified` | `category_fallback` | `cat_cupcake_cases.webp` |
| 32 | `22629` | SPACEBOY LUNCH BOX | 13,908 | £24,673.14 | £1.93 | `verified` | `category_fallback` | `cat_lunch_box.webp` |
| 33 | `23199` | JUMBO BAG APPLES | 13,875 | £26,426.30 | £2.06 | `verified` | `category_fallback` | `cat_tote_bag.webp` |
| 34 | `21790` | VINTAGE SNAP CARDS | 13,329 | £10,441.47 | £0.85 | `verified` | `category_fallback` | `cat_playing_cards.webp` |
| 35 | `16014` | SMALL CHINESE STYLE SCISSOR | 13,328 | £4,335.76 | £0.40 | `verified` | `category_fallback` | `cat_scissors.webp` |
| 36 | `84992` | 72 SWEETHEART FAIRY CAKE CASES | 13,029 | £6,252.35 | £0.56 | `verified` | `category_fallback` | `cat_cupcake_cases.webp` |
| 37 | `23209` | LUNCH BAG VINTAGE DOILY | 12,985 | £20,786.21 | £1.65 | `verified` | `category_fallback` | `cat_soft_lunch_bag.webp` |
| 38 | `71459` | HANGING JAM JAR T-LIGHT HOLDER | 12,941 | £10,031.45 | £0.83 | `verified` | `category_fallback` | `cat_tealight_holder.webp` |
| 39 | `21731` | RED TOADSTOOL LED NIGHT LIGHT | 12,863 | £19,831.71 | £1.66 | `verified` | `category_fallback` | `cat_toadstool_lamp.webp` |
| 40 | `20724` | RED RETROSPOT CHARLOTTE BAG | 12,805 | £10,122.45 | £0.85 | `verified` | `category_fallback` | `cat_tote_bag.webp` |
| 41 | `85099C` | JUMBO  BAG BAROQUE BLACK WHITE | 12,771 | £23,630.58 | £2.01 | `verified` | `category_fallback` | `cat_tote_bag.webp` |
| 42 | `20668` | DISCO BALL CHRISTMAS DECORATION | 12,618 | £1,397.04 | £0.12 | `verified` | `category_fallback` | `cat_disco_ball.webp` |
| 43 | `23201` | JUMBO BAG ALPHABET | 12,533 | £24,160.44 | £2.06 | `verified` | `category_fallback` | `cat_tote_bag.webp` |
| 44 | `22423` | REGENCY CAKESTAND 3 TIER | 12,374 | £142,264.75 | £12.48 | `verified` | `category_fallback` | `cat_cake_stand.webp` |
| 45 | `21080` | SET/20 RED RETROSPOT PAPER NAPKINS | 12,305 | £9,649.99 | £0.84 | `verified` | `category_fallback` | `cat_paper_napkins.webp` |
| 46 | `21975` | PACK OF 60 DINOSAUR CAKE CASES | 12,106 | £5,919.28 | £0.56 | `verified` | `category_fallback` | `cat_cupcake_cases.webp` |
| 47 | `22969` | HOMEMADE JAM SCENTED CANDLES | 12,080 | £17,504.20 | £1.45 | `verified` | `category_fallback` | `cat_scented_candle.webp` |
| 48 | `21175` | GIN + TONIC DIET METAL SIGN | 11,975 | £26,063.34 | £2.47 | `verified` | `category_fallback` | `cat_metal_sign.webp` |
| 49 | `21181` | PLEASE ONE PERSON METAL SIGN | 11,932 | £23,865.82 | £2.07 | `verified` | `category_fallback` | `cat_metal_sign.webp` |
| 50 | `23310` | BUBBLEGUM RING ASSORTED | 11,891 | £4,894.83 | £0.43 | `verified` | `category_fallback` | `cat_necklace.webp` |
| 51 | `22993` | SET OF 4 PANTRY JELLY MOULDS | 11,769 | £14,151.42 | £1.26 | `verified` | `category_fallback` | `cat_jelly_mould.webp` |
| 52 | `22383` | LUNCH BAG SUKI DESIGN | 11,688 | £18,667.60 | £1.65 | `verified` | `category_fallback` | `cat_soft_lunch_bag.webp` |
| 53 | `23307` | SET OF 60 PANTRY DESIGN CAKE CASES | 11,661 | £5,974.39 | £0.56 | `verified` | `category_fallback` | `cat_cupcake_cases.webp` |
| 54 | `22998` | TRAVEL CARD WALLET KEEP CALM | 11,645 | £4,641.32 | £0.43 | `verified` | `category_fallback` | `cat_card_wallet.webp` |
| 55 | `23206` | LUNCH BAG APPLE DESIGN | 11,530 | £18,220.50 | £1.64 | `verified` | `category_fallback` | `cat_soft_lunch_bag.webp` |
| 56 | `21931` | JUMBO STORAGE BAG SUKI | 11,513 | £21,784.84 | £2.03 | `verified` | `category_fallback` | `cat_tote_bag.webp` |
| 57 | `21137` | BLACK RECORD COVER FRAME | 11,401 | £39,045.80 | £3.66 | `verified` | `category_fallback` | `cat_picture_frame.webp` |
| 58 | `22630` | DOLLY GIRL LUNCH BOX | 11,323 | £20,104.09 | £1.95 | `verified` | `category_fallback` | `cat_lunch_box.webp` |
| 59 | `20727` | LUNCH BAG  BLACK SKULL. | 11,246 | £17,950.30 | £1.64 | `verified` | `category_fallback` | `cat_soft_lunch_bag.webp` |
| 60 | `22659` | LUNCH BOX I LOVE LONDON | 11,075 | £19,316.17 | £1.93 | `verified` | `category_fallback` | `cat_lunch_box.webp` |
| 61 | `84568` | GIRLS ALPHABET IRON ON PATCHES | 11,040 | £2,088.00 | £0.20 | `pending` | `placeholder` | — |
| 62 | `84978` | HANGING HEART JAR T-LIGHT HOLDER | 10,961 | £12,650.97 | £1.23 | `verified` | `category_fallback` | `cat_tealight_holder.webp` |
| 63 | `20728` | LUNCH BAG CARS BLUE | 10,789 | £17,214.53 | £1.66 | `verified` | `category_fallback` | `cat_soft_lunch_bag.webp` |
| 64 | `23202` | JUMBO BAG VINTAGE LEAF | 10,695 | £20,921.55 | £2.08 | `verified` | `category_fallback` | `cat_tote_bag.webp` |
| 65 | `21498` | RED RETROSPOT WRAP | 10,522 | £4,310.24 | £0.42 | `verified` | `category_fallback` | `cat_wrapping_paper.webp` |
| 66 | `22411` | JUMBO SHOPPER VINTAGE RED PAISLEY | 10,490 | £20,116.38 | £2.04 | `verified` | `category_fallback` | `cat_tote_bag.webp` |
| 67 | `20713` | JUMBO BAG OWLS | 10,451 | £19,047.02 | £2.02 | `verified` | `category_fallback` | `cat_tote_bag.webp` |
| 68 | `21232` | STRAWBERRY CERAMIC TRINKET BOX | 10,354 | £12,195.06 | £1.26 | `verified` | `category_fallback` | `cat_trinket_box.webp` |
| 69 | `84212` | ASSORTED FLOWER COLOUR "LEIS" | 10,297 | £4,871.45 | £0.62 | `verified` | `category_fallback` | `cat_flower_garland.webp` |
| 70 | `84945` | MULTI COLOUR SILVER T-LIGHT HOLDER | 10,267 | £8,259.25 | £0.85 | `verified` | `category_fallback` | `cat_tealight_holder.webp` |
| 71 | `22384` | LUNCH BAG PINK POLKADOT | 10,226 | £16,303.30 | £1.65 | `verified` | `category_fallback` | `cat_soft_lunch_bag.webp` |
| 72 | `20971` | PINK BLUE FELT CRAFT TRINKET BOX | 10,217 | £11,619.39 | £1.27 | `verified` | `category_fallback` | `cat_trinket_box.webp` |
| 73 | `21166` | COOK WITH WINE METAL SIGN | 10,169 | £20,232.13 | £2.04 | `verified` | `category_fallback` | `cat_metal_sign.webp` |
| 74 | `21108` | FAIRY CAKE FLANNEL ASSORTED COLOUR | 10,070 | £17,291.57 | £1.40 | `verified` | `category_fallback` | `cat_tea_towel.webp` |
| 75 | `21326` | AGED GLASS SILVER T-LIGHT HOLDER | 10,040 | £6,052.00 | £0.64 | `verified` | `category_fallback` | `cat_tealight_holder.webp` |
| 76 | `21929` | JUMBO BAG PINK VINTAGE PAISLEY | 9,888 | £18,427.90 | £2.04 | `verified` | `category_fallback` | `cat_tote_bag.webp` |
| 77 | `22382` | LUNCH BAG SPACEBOY DESIGN | 9,875 | £15,820.15 | £1.66 | `verified` | `category_fallback` | `cat_soft_lunch_bag.webp` |
| 78 | `22577` | WOODEN HEART CHRISTMAS SCANDINAVIAN | 9,782 | £3,415.90 | £0.42 | `verified` | `category_fallback` | `cat_wicker_heart.webp` |
| 79 | `21928` | JUMBO BAG SCANDINAVIAN BLUE PAISLEY | 9,699 | £18,053.48 | £2.03 | `verified` | `category_fallback` | `cat_tote_bag.webp` |
| 80 | `79321` | CHILLI LIGHTS | 9,646 | £46,265.11 | £5.43 | `verified` | `category_fallback` | `cat_fairy_lights.webp` |
| 81 | `23077` | DOUGHNUT LIP GLOSS | 9,642 | £11,615.70 | £1.24 | `verified` | `category_fallback` | `cat_lip_gloss.webp` |
| 82 | `22578` | WOODEN STAR CHRISTMAS SCANDINAVIAN | 9,628 | £3,164.08 | £0.38 | `verified` | `category_fallback` | `cat_wooden_star.webp` |
| 83 | `22470` | HEART OF WICKER LARGE | 9,577 | £28,479.65 | £2.96 | `verified` | `category_fallback` | `cat_wicker_heart.webp` |
| 84 | `22910` | PAPER CHAIN KIT VINTAGE CHRISTMAS | 9,423 | £25,639.77 | £2.94 | `verified` | `category_fallback` | `cat_party_bunting.webp` |
| 85 | `22489` | PACK OF 12 TRADITIONAL CRAYONS | 9,313 | £3,754.47 | £0.43 | `verified` | `category_fallback` | `cat_crayons.webp` |
| 86 | `21703` | BAG 125g SWIRLY MARBLES | 9,272 | £3,431.35 | £0.43 | `verified` | `category_fallback` | `cat_glass_marbles.webp` |
| 87 | `20719` | WOODLAND CHARLOTTE BAG | 9,219 | £7,261.94 | £0.85 | `verified` | `category_fallback` | `cat_tote_bag.webp` |
| 88 | `22699` | ROSES REGENCY TEACUP AND SAUCER | 9,119 | £24,827.25 | £2.92 | `verified` | `category_fallback` | `cat_teacup_saucer.webp` |
| 89 | `22610` | PENS ASSORTED FUNNY FACE | 9,110 | £2,313.74 | £0.23 | `verified` | `category_fallback` | `cat_pens.webp` |
| 90 | `20726` | LUNCH BAG WOODLAND | 9,091 | £14,497.51 | £1.66 | `verified` | `category_fallback` | `cat_soft_lunch_bag.webp` |
| 91 | `22355` | CHARLOTTE BAG SUKI DESIGN | 8,947 | £7,114.85 | £0.85 | `verified` | `category_fallback` | `cat_tote_bag.webp` |
| 92 | `23344` | JUMBO BAG 50'S CHRISTMAS | 8,933 | £17,636.04 | £2.07 | `verified` | `category_fallback` | `cat_tote_bag.webp` |
| 93 | `16045` | POPART WOODEN PENCILS ASST | 8,900 | £380.00 | £0.04 | `verified` | `category_fallback` | `cat_colored_pencils.webp` |
| 94 | `22988` | SOLDIERS EGG CUP | 8,757 | £10,070.22 | £1.26 | `verified` | `category_fallback` | `cat_egg_cup.webp` |
| 95 | `21787` | RAIN PONCHO RETROSPOT | 8,752 | £6,962.08 | £0.86 | `verified` | `category_fallback` | `cat_rain_poncho.webp` |
| 96 | `22077` | 6 RIBBONS RUSTIC CHARM | 8,594 | £14,969.84 | £1.78 | `verified` | `category_fallback` | `cat_ribbon.webp` |
| 97 | `21497` | FANCY FONTS BIRTHDAY WRAP | 8,550 | £3,409.00 | £0.42 | `verified` | `category_fallback` | `cat_wrapping_paper.webp` |
| 98 | `21985` | PACK OF 12 HEARTS DESIGN TISSUES | 8,541 | £2,542.17 | £0.33 | `verified` | `category_fallback` | `cat_tissues.webp` |
| 99 | `23232` | WRAP VINTAGE LEAF DESIGN | 8,526 | £3,436.92 | £0.42 | `verified` | `category_fallback` | `cat_wrapping_paper.webp` |
| 100 | `84970S` | HANGING HEART ZINC T-LIGHT HOLDER | 8,444 | £6,808.49 | £0.87 | `verified` | `category_fallback` | `cat_hanging_heart_tealight.webp` |

## Phase 9.6.1 — Catalog-Wide Category-Fallback Expansion (Priority 1)

Reused existing verified Wikimedia Commons WebP thumbnails across the full `3,665`-product catalog without downloading any new images (`0` new files; all entries labeled `category_fallback`, never `exact_sku`).

- **Newly verified `category_fallback` mappings:** 124
- **Total registry rows (post-Phase 9.6.1):** 224
- **Total verified `category_fallback` mappings:** 171 (4.67% of catalog)
- **Pending mappings in registry:** 53
- **Rejected mappings in registry:** 0

| # | StockCode | Description | Qty Sold | Assigned Category | Reused Image |
|---:|---|---|---:|---|---|
| 1 | `22417` | PACK OF 60 SPACEBOY CAKE CASES | 8,097 | Cupcake & Cake Cases | `cat_cupcake_cases.webp` |
| 2 | `23309` | SET OF 60 I LOVE LONDON CAKE CASES | 7,670 | Cupcake & Cake Cases | `cat_cupcake_cases.webp` |
| 3 | `22951` | 60 CAKE CASES DOLLY GIRL DESIGN | 7,211 | Cupcake & Cake Cases | `cat_cupcake_cases.webp` |
| 4 | `23308` | SET OF 60 VINTAGE LEAF CAKE CASES | 5,955 | Cupcake & Cake Cases | `cat_cupcake_cases.webp` |
| 5 | `21976` | PACK OF 60 MUSHROOM CAKE CASES | 4,936 | Cupcake & Cake Cases | `cat_cupcake_cases.webp` |
| 6 | `22956` | 36 FOIL HEART CAKE CASES | 1,998 | Cupcake & Cake Cases | `cat_cupcake_cases.webp` |
| 7 | `22955` | 36 FOIL STAR CAKE CASES | 997 | Cupcake & Cake Cases | `cat_cupcake_cases.webp` |
| 8 | `21215` | IVORY PAPER CUP CAKE CASES | 866 | Cupcake & Cake Cases | `cat_cupcake_cases.webp` |
| 9 | `84989A` | 75 GREEN FAIRY CAKE CASES | 27 | Cupcake & Cake Cases | `cat_cupcake_cases.webp` |
| 10 | `84990` | 60 GOLD AND SILVER FAIRY CAKE CASES | 2 | Cupcake & Cake Cases | `cat_cupcake_cases.webp` |
| 11 | `22909` | SET OF 20 VINTAGE CHRISTMAS NAPKINS | 8,111 | Paper Napkins | `cat_paper_napkins.webp` |
| 12 | `22907` | PACK OF 20 NAPKINS PANTRY DESIGN | 6,088 | Paper Napkins | `cat_paper_napkins.webp` |
| 13 | `22908` | PACK OF 20 NAPKINS RED APPLES | 4,229 | Paper Napkins | `cat_paper_napkins.webp` |
| 14 | `22851` | SET 20 NAPKINS FAIRY CAKES DESIGN | 2,601 | Paper Napkins | `cat_paper_napkins.webp` |
| 15 | `21078` | SET/20 STRAWBERRY PAPER NAPKINS | 2,483 | Paper Napkins | `cat_paper_napkins.webp` |
| 16 | `21989` | PACK OF 20 SKULL PAPER NAPKINS | 2,065 | Paper Napkins | `cat_paper_napkins.webp` |
| 17 | `22613` | PACK OF 20 SPACEBOY NAPKINS | 1,488 | Paper Napkins | `cat_paper_napkins.webp` |
| 18 | `84520B` | PACK 20 ENGLISH ROSE PAPER NAPKINS | 481 | Paper Napkins | `cat_paper_napkins.webp` |
| 19 | `22385` | JUMBO BAG SPACEBOY DESIGN | 8,231 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 20 | `20712` | JUMBO BAG WOODLAND ANIMALS | 8,187 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 21 | `22356` | CHARLOTTE BAG PINK POLKADOT | 7,303 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 22 | `23204` | CHARLOTTE BAG APPLES DESIGN | 7,039 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 23 | `20723` | STRAWBERRY CHARLOTTE BAG | 6,842 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 24 | `23200` | JUMBO BAG PEARS | 6,729 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 25 | `21930` | JUMBO STORAGE BAG SKULLS | 5,694 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 26 | `23205` | CHARLOTTE BAG VINTAGE ALPHABET | 5,150 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 27 | `22661` | CHARLOTTE BAG DOLLY GIRL DESIGN | 5,065 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 28 | `23343` | JUMBO BAG VINTAGE CHRISTMAS | 4,905 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 29 | `23582` | VINTAGE DOILY JUMBO BAG RED | 4,434 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 30 | `23581` | JUMBO BAG PAISLEY PARK | 4,358 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 31 | `20718` | RED RETROSPOT SHOPPER BAG | 4,257 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 32 | `20711` | JUMBO BAG TOYS | 4,198 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 33 | `22663` | JUMBO BAG DOLLY GIRL DESIGN | 3,096 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 34 | `20717` | STRAWBERRY SHOPPER BAG | 2,034 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 35 | `21034` | REX CASH+CARRY JUMBO SHOPPER | 1,832 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 36 | `22902` | TOTE BAG I LOVE LONDON | 1,204 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 37 | `21033` | JUMBO BAG CHARLIE AND LOLA TOYS | 921 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 38 | `21578` | WOODLAND DESIGN  COTTON TOTE BAG | 583 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 39 | `21577` | SAVE THE PLANET COTTON TOTE BAG | 549 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 40 | `20716` | PARTY FOOD SHOPPER BAG | 314 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 41 | `21576` | LETS GO SHOPPING COTTON TOTE BAG | 177 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 42 | `21581` | SKULLS  DESIGN  COTTON TOTE BAG | 165 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 43 | `21579` | LOLITA  DESIGN  COTTON TOTE BAG | 152 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 44 | `21580` | RABBIT  DESIGN  COTTON TOTE BAG | 90 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 45 | `21100` | CHARLIE AND LOLA CHARLOTTE BAG | 43 | Jumbo, Shopper & Tote Bags | `cat_tote_bag.webp` |
| 46 | `22697` | GREEN REGENCY TEACUP AND SAUCER | 6,406 | Teacups & Saucers | `cat_teacup_saucer.webp` |
| 47 | `22698` | PINK REGENCY TEACUP AND SAUCER | 5,307 | Teacups & Saucers | `cat_teacup_saucer.webp` |
| 48 | `22072` | RED RETROSPOT TEA CUP AND SAUCER | 807 | Teacups & Saucers | `cat_teacup_saucer.webp` |
| 49 | `22776` | SWEETHEART CAKESTAND 3 TIER | 1,115 | Tiered Cake Stands | `cat_cake_stand.webp` |
| 50 | `72760B` | VINTAGE CREAM 3 BASKET CAKE STAND | 385 | Tiered Cake Stands | `cat_cake_stand.webp` |
| 51 | `22890` | NOVELTY BISCUITS CAKE STAND 3 TIER | 360 | Tiered Cake Stands | `cat_cake_stand.webp` |
| 52 | `22215` | CAKE STAND WHITE TWO TIER LACE | 330 | Tiered Cake Stands | `cat_cake_stand.webp` |
| 53 | `22236` | CAKE STAND 3 TIER MAGIC GARDEN | 308 | Tiered Cake Stands | `cat_cake_stand.webp` |
| 54 | `22220` | CAKE STAND LOVEBIRD 2 TIER WHITE | 213 | Tiered Cake Stands | `cat_cake_stand.webp` |
| 55 | `22221` | CAKE STAND LOVEBIRD 2 TIER PINK | 124 | Tiered Cake Stands | `cat_cake_stand.webp` |
| 56 | `23298` | SPOTTY BUNTING | 7,776 | Party Bunting & Banners | `cat_party_bunting.webp` |
| 57 | `22090` | PAPER BUNTING RETROSPOT | 6,877 | Party Bunting & Banners | `cat_party_bunting.webp` |
| 58 | `22087` | PAPER BUNTING WHITE LACE | 3,772 | Party Bunting & Banners | `cat_party_bunting.webp` |
| 59 | `23313` | VINTAGE CHRISTMAS BUNTING | 2,748 | Party Bunting & Banners | `cat_party_bunting.webp` |
| 60 | `21621` | VINTAGE UNION JACK BUNTING | 2,538 | Party Bunting & Banners | `cat_party_bunting.webp` |
| 61 | `47566B` | TEA TIME PARTY BUNTING | 2,288 | Party Bunting & Banners | `cat_party_bunting.webp` |
| 62 | `47590B` | PINK HAPPY BIRTHDAY BUNTING | 2,283 | Party Bunting & Banners | `cat_party_bunting.webp` |
| 63 | `22668` | PINK BABY BUNTING | 1,954 | Party Bunting & Banners | `cat_party_bunting.webp` |
| 64 | `47590A` | BLUE HAPPY BIRTHDAY BUNTING | 1,948 | Party Bunting & Banners | `cat_party_bunting.webp` |
| 65 | `22499` | WOODEN UNION JACK BUNTING | 1,734 | Party Bunting & Banners | `cat_party_bunting.webp` |
| 66 | `22088` | PAPER BUNTING COLOURED LACE | 1,698 | Party Bunting & Banners | `cat_party_bunting.webp` |
| 67 | `22089` | PAPER BUNTING VINTAGE PAISLEY | 1,189 | Party Bunting & Banners | `cat_party_bunting.webp` |
| 68 | `22669` | RED BABY BUNTING | 1,027 | Party Bunting & Banners | `cat_party_bunting.webp` |
| 69 | `23598` | PAPER BUNTING VINTAGE PARTY | 420 | Party Bunting & Banners | `cat_party_bunting.webp` |
| 70 | `23597` | PAPER BUNTING PAISLEY PARK | 246 | Party Bunting & Banners | `cat_party_bunting.webp` |
| 71 | `22498` | WOODEN REGATTA BUNTING | 228 | Party Bunting & Banners | `cat_party_bunting.webp` |
| 72 | `47589` | CONGRATULATIONS BUNTING | 13 | Party Bunting & Banners | `cat_party_bunting.webp` |
| 73 | `23167` | SMALL CERAMIC TOP STORAGE JAR | 5,666 | Ceramic Storage Jars | `cat_ceramic_jar.webp` |
| 74 | `23165` | LARGE CERAMIC TOP STORAGE JAR | 2,950 | Ceramic Storage Jars | `cat_ceramic_jar.webp` |
| 75 | `22198` | LARGE POPCORN HOLDER | 873 | Popcorn Holders & Boxes | `cat_popcorn_bucket.webp` |
| 76 | `22791` | T-LIGHT GLASS FLUTED ANTIQUE | 7,264 | Glass Tealight Holders | `cat_tealight_holder.webp` |
| 77 | `71477` | COLOUR GLASS. STAR T-LIGHT HOLDER | 6,650 | Glass Tealight Holders | `cat_tealight_holder.webp` |
| 78 | `23090` | VINTAGE GLASS T-LIGHT HOLDER | 2,129 | Glass Tealight Holders | `cat_tealight_holder.webp` |
| 79 | `85106` | CUT GLASS HEXAGON T-LIGHT HOLDER | 528 | Glass Tealight Holders | `cat_tealight_holder.webp` |
| 80 | `21730` | GLASS STAR FROSTED T-LIGHT HOLDER | 497 | Glass Tealight Holders | `cat_tealight_holder.webp` |
| 81 | `21666` | RIDGED GLASS T-LIGHT HOLDER | 384 | Glass Tealight Holders | `cat_tealight_holder.webp` |
| 82 | `85107` | CUT GLASS T-LIGHT HOLDER OCTAGON | 241 | Glass Tealight Holders | `cat_tealight_holder.webp` |
| 83 | `85104` | SILVER GLASS T-LIGHT SET | 196 | Glass Tealight Holders | `cat_tealight_holder.webp` |
| 84 | `21736` | GOLD SCROLL GLASS T-LIGHT HOLDER | 80 | Glass Tealight Holders | `cat_tealight_holder.webp` |
| 85 | `21655` | HANGING RIDGE GLASS T-LIGHT HOLDER | 36 | Glass Tealight Holders | `cat_tealight_holder.webp` |
| 86 | `21559` | STRAWBERRY LUNCH BOX WITH CUTLERY | 3,711 | Lunch Boxes | `cat_lunch_box.webp` |
| 87 | `22631` | CIRCUS PARADE LUNCH BOX | 3,371 | Lunch Boxes | `cat_lunch_box.webp` |
| 88 | `22352` | LUNCH BOX WITH CUTLERY RETROSPOT | 2,848 | Lunch Boxes | `cat_lunch_box.webp` |
| 89 | `21558` | SKULL LUNCH BOX WITH CUTLERY | 1,940 | Lunch Boxes | `cat_lunch_box.webp` |
| 90 | `21561` | DINOSAUR LUNCH BOX WITH CUTLERY | 1,227 | Lunch Boxes | `cat_lunch_box.webp` |
| 91 | `22353` | LUNCH BOX WITH CUTLERY FAIRY CAKES | 60 | Lunch Boxes | `cat_lunch_box.webp` |
| 92 | `20974` | 12 PENCILS SMALL TUBE SKULL | 6,727 | Wooden Pencils | `cat_colored_pencils.webp` |
| 93 | `20975` | 12 PENCILS SMALL TUBE RED RETROSPOT | 6,393 | Wooden Pencils | `cat_colored_pencils.webp` |
| 94 | `20973` | 12 PENCIL SMALL TUBE WOODLAND | 3,998 | Wooden Pencils | `cat_colored_pencils.webp` |
| 95 | `22491` | PACK OF 12 COLOURED PENCILS | 3,898 | Wooden Pencils | `cat_colored_pencils.webp` |
| 96 | `20984` | 12 PENCILS TALL TUBE POSY | 3,782 | Wooden Pencils | `cat_colored_pencils.webp` |
| 97 | `20979` | 36 PENCILS TUBE RED RETROSPOT | 3,518 | Wooden Pencils | `cat_colored_pencils.webp` |
| 98 | `23367` | SET 12 COLOUR PENCILS SPACEBOY | 2,778 | Wooden Pencils | `cat_colored_pencils.webp` |
| 99 | `20983` | 12 PENCILS TALL TUBE RED RETROSPOT | 2,643 | Wooden Pencils | `cat_colored_pencils.webp` |
| 100 | `10133` | COLOURING PENCILS BROWN TUBE | 2,373 | Wooden Pencils | `cat_colored_pencils.webp` |
| 101 | `23368` | SET 12 COLOUR PENCILS DOLLY GIRL | 2,152 | Wooden Pencils | `cat_colored_pencils.webp` |
| 102 | `20982` | 12 PENCILS TALL TUBE SKULLS | 2,014 | Wooden Pencils | `cat_colored_pencils.webp` |
| 103 | `10135` | COLOURING PENCILS BROWN TUBE | 1,936 | Wooden Pencils | `cat_colored_pencils.webp` |
| 104 | `23366` | SET 12 COLOURING PENCILS DOILY | 1,919 | Wooden Pencils | `cat_colored_pencils.webp` |
| 105 | `20981` | 12 PENCILS TALL TUBE WOODLAND | 1,849 | Wooden Pencils | `cat_colored_pencils.webp` |
| 106 | `20978` | 36 PENCILS TUBE SKULLS | 1,627 | Wooden Pencils | `cat_colored_pencils.webp` |
| 107 | `20977` | 36 PENCILS TUBE WOODLAND | 1,595 | Wooden Pencils | `cat_colored_pencils.webp` |
| 108 | `23365` | SET 12 COLOUR PENCILS LOVE LONDON | 1,529 | Wooden Pencils | `cat_colored_pencils.webp` |
| 109 | `23371` | SET 36 COLOUR PENCILS SPACEBOY | 1,498 | Wooden Pencils | `cat_colored_pencils.webp` |
| 110 | `23370` | SET 36 COLOURING PENCILS DOILY | 1,354 | Wooden Pencils | `cat_colored_pencils.webp` |
| 111 | `23372` | SET 36 COLOUR PENCILS DOLLY GIRL | 1,294 | Wooden Pencils | `cat_colored_pencils.webp` |
| 112 | `23369` | SET 36 COLOUR PENCILS LOVE LONDON | 901 | Wooden Pencils | `cat_colored_pencils.webp` |
| 113 | `20980` | 36 PENCILS TUBE POSY | 27 | Wooden Pencils | `cat_colored_pencils.webp` |
| 114 | `21704` | BAG 250g SWIRLY MARBLES | 5,004 | Glass Marbles | `cat_glass_marbles.webp` |
| 115 | `21705` | BAG 500g SWIRLY MARBLES | 1,377 | Glass Marbles | `cat_glass_marbles.webp` |
| 116 | `23321` | SMALL WHITE HEART OF WICKER | 4,262 | Wicker Heart Ornaments | `cat_wicker_heart.webp` |
| 117 | `23322` | LARGE WHITE HEART OF WICKER | 2,892 | Wicker Heart Ornaments | `cat_wicker_heart.webp` |
| 118 | `22855` | FINE WICKER HEART | 2,506 | Wicker Heart Ornaments | `cat_wicker_heart.webp` |
| 119 | `23334` | IVORY WICKER HEART SMALL | 2,154 | Wicker Heart Ornaments | `cat_wicker_heart.webp` |
| 120 | `23333` | IVORY WICKER HEART MEDIUM | 2,009 | Wicker Heart Ornaments | `cat_wicker_heart.webp` |
| 121 | `23332` | IVORY WICKER HEART LARGE | 1,979 | Wicker Heart Ornaments | `cat_wicker_heart.webp` |
| 122 | `23330` | DECORATIVE WICKER HEART MEDIUM | 1,751 | Wicker Heart Ornaments | `cat_wicker_heart.webp` |
| 123 | `23329` | DECORATIVE WICKER HEART LARGE | 1,701 | Wicker Heart Ornaments | `cat_wicker_heart.webp` |
| 124 | `23331` | DECORATIVE WICKER HEART SMALL | 1,492 | Wicker Heart Ornaments | `cat_wicker_heart.webp` |

## Phase 9.6.2 — New Openly Licensed Category Images (Priority 2)

Sourced `5` new openly licensed Wikimedia Commons photographs (converted to bounded `≤ 400×400` WebP) covering `64` additional `category_fallback` mappings (`11` promoted from `pending` + `53` new catalog rows).

### Registry Baseline Reconciliation
- **Previous registry baseline (post-Phase 9.6.1):** 224 total rows (171 verified, 53 pending, 0 rejected).
  *(Correction note: An earlier session draft mistakenly cited a starting count of 213 rows due to subtracting the 64 newly verified mappings directly from 277 without accounting for pending promotions. The true starting baseline after Phase 9.6.1 expansion is 224 rows.)*
- **New catalog rows added in Phase 9.6.2:** 53 rows (all mapped directly to verified `category_fallback`).
- **Existing pending entries promoted:** 11 entries (promoted from `pending` to verified `category_fallback`).
- **Newly verified mappings expansion:** 64 mappings became verified through 53 new rows and 11 promotions (171 baseline verified + 64 = **235 verified**).
- **Pending entries reconciliation:** 53 baseline pending - 11 promotions = **42 pending**.
- **Final registry status:** **277 total rows** (224 baseline + 53 new rows), **235 verified** (6.41% of 3,665 catalog products), **42 pending**, **0 rejected**.
- **Verified `exact_sku` mappings:** 0 (0.00% — proprietary SKU photos are never scraped).
- **Curated WebP files in `data/product_images/images/`:** 21 (16 original + 5 new Phase 9.6.2 files).

| Local WebP Filename | Category | License | Associated StockCodes |
|---|---|---|---|
| `cat_ceramic_plate.webp` | Ceramic Plates | `CC0` | `23170`, `23171`, `22348`, `23172`, `21242`, `21244`, `21243`, `22109`, `21245`, `84817`, `22222`, `23249`, `37447`, `22057`, `22223`, `37423`, `37471` |
| `cat_ceramic_tea_set.webp` | Complete Ceramic Tea Sets | `CC0` | `22139`, `37501` |
| `cat_hanging_heart_tealight.webp` | Hanging Candle & Tealight Holders | `CC BY-SA 2.0` | `85123A`, `84970S`, `21733`, `84970L`, `84949`, `23483`, `20893`, `20894`, `23087`, `20846` |
| `cat_soft_lunch_bag.webp` | Soft & Insulated Lunch Bags | `CC0` | `20725`, `23209`, `22383`, `23206`, `20727`, `20728`, `22384`, `22382`, `20726`, `23207`, `22662`, `23208`, `23583`, `23681` |
| `cat_spice_storage_tins.webp` | Decorative Storage & Spice Tins | `CC BY-SA 4.0` | `22720`, `23245`, `22722`, `23236`, `21218`, `23247`, `23241`, `23234`, `23242`, `21217`, `23244`, `22721`, `22840`, `23235`, `22838`, `22842`, `22841`, `22843`, `22839`, `22357`, `23425` |

## Phase 9.7 — Catalog-Wide Real-Image Expansion

Sourced `45` new openly licensed Wikimedia Commons photographs (converted to bounded `≤ 400×400` WebP with the project's Pillow thumbnail utility; every pick visually QA'd against its category, off-topic search results rejected). Keyword category rules then mapped the full `3,665`-product catalog onto these and the `21` pre-existing images — all entries remain `category_fallback`, never `exact_sku`.

- **Newly verified `category_fallback` mappings:** 2,114 (41 pending promoted + 2,073 new catalog rows)
- **Total registry rows (post-Phase 9.7):** 2,350
- **Total verified `category_fallback` mappings:** 2,349 (64.09% of catalog)
- **Pending mappings in registry:** 1 (`84568` GIRLS ALPHABET IRON ON PATCHES — no suitable openly licensed photo found)
- **Rejected mappings in registry:** 0
- **Curated WebP files in `data/product_images/images/`:** 66 (21 pre-existing + 45 new Phase 9.7 files)

| Local WebP Filename | Category | License | Original Commons File | Attribution |
|---|---|---|---|---|
| `cat_alarm_clock.webp` | Alarm Clocks | `CC BY 2.0` | `File:Holding a vintage yellow alarm clock next to a modern thermostat in a cozy indoor environment.jpg` | Shixart1985 / Wikimedia Commons (CC BY 2.0) |
| `cat_bird_ornament.webp` | Bird Ornaments | `CC0` | `File:Ming Porcelain Bird & Fish.jpg` | Gary Todd / Wikimedia Commons (CC0) |
| `cat_bowl.webp` | Bowls | `CC BY-SA 4.0` | `File:Light green ceramic bowl 1.jpg` | W.carter / Wikimedia Commons (CC BY-SA 4.0) |
| `cat_card_wallet.webp` | Card Wallets | `CC BY-SA 4.0` | `File:Leather bi-fold wallet by Eugene Pik (2021) 04.jpg` | Eugenepik / Wikimedia Commons (CC BY-SA 4.0) |
| `cat_chalk.webp` | Chalk Sticks | `CC0` | `File:Kids-toy-chalk-colored (24029516180).jpg` | www.Pixel.la Free Stock Photos / Wikimedia Commons (CC0) |
| `cat_chalkboard.webp` | Chalkboard Signs | `CC BY-SA 4.0` | `File:Uferstudios chalkboard welcome sign 01.jpg` | Joe Mabel / Wikimedia Commons (CC BY-SA 4.0) |
| `cat_christmas_bauble.webp` | Christmas Baubles & Decorations | `CC0` | `File:Christmas Baubles 7482.jpg` | Birch Landing Home / Wikimedia Commons (CC0) |
| `cat_coin_purse.webp` | Purses & Coin Purses | `CC BY-SA 3.0` | `File:Sa purse2.jpg` | Sanjay ach / Wikimedia Commons (CC BY-SA 3.0) |
| `cat_cushion.webp` | Cushions | `Public domain` | `File:Throw Pillow.JPG` | Scrumshus / Wikimedia Commons (Public domain) |
| `cat_disco_ball.webp` | Disco Balls | `CC BY-SA 4.0` | `File:Disco ball in home.jpg` | Santeri Viinamäki / Wikimedia Commons (CC BY-SA 4.0) |
| `cat_easter_eggs.webp` | Easter Eggs & Decorations | `CC BY-SA 4.0` | `File:Decorated Easter eggs.jpg` | Ioannes2909 / Wikimedia Commons (CC BY-SA 4.0) |
| `cat_egg_cup.webp` | Egg Cups | `CC BY-SA 4.0` | `File:Hard boiled egg on breakfast table.jpg` | Marc-Lautenbacher / Wikimedia Commons (CC BY-SA 4.0) |
| `cat_fairy_lights.webp` | Fairy & String Lights | `CC BY-SA 4.0` | `File:Christmas tree and string lights on Prešeren Square at night (December 2026).jpg` | Ludovic Delot / Wikimedia Commons (CC BY-SA 4.0) |
| `cat_flower_bunch.webp` | Flower Bunches & Bouquets | `CC BY-SA 4.0` | `File:A bunch of white lilies on a black table.jpg` | George E. Koronaios / Wikimedia Commons (CC BY-SA 4.0) |
| `cat_flower_garland.webp` | Flower Garlands & Leis | `CC BY-SA 2.0` | `File:Still Life with Door and Flower Chain - Sauraha (Chitwan National Park) - Nepal (13914258644).jpg` | Adam Jones from Kelowna, BC, Canada / Wikimedia Commons (CC BY-SA 2.0) |
| `cat_glass_bottle.webp` | Glass Bottles | `Public domain` | `File:Beer bottles 2018 G1.jpg` | George Chernilevsky / Wikimedia Commons (Public domain) |
| `cat_glider_plane.webp` | Toy Gliders | `CC0` | `File:1900 Wright Glider (reproduction) - DPLA - c3b0fb1f8a58d97ba49af5638476a035 (page 2).jpg` | Ken Hyde and the Wright Experience Team / Wikimedia Commons (CC0) |
| `cat_greeting_card.webp` | Greeting Cards | `Public domain` | `File:Greeting Card Birthday 1840.jpg` | Unknown artist / Wikimedia Commons (Public domain) |
| `cat_grow_kit.webp` | Grow Kits & Plant Pots | `CC0` | `File:Tomato and basil growing from seedlings in tray.JPG` | Tomwsulcer / Wikimedia Commons (CC0) |
| `cat_harmonica.webp` | Harmonicas | `CC BY-SA 3.0` | `File:16-hole chrom 10-hole diatonic.jpg` | George Leung / Wikimedia Commons (CC BY-SA 3.0) |
| `cat_jam_jars.webp` | Jam Jars & Preserves | `CC BY-SA 3.0` | `File:Rubus fruticosus preserves.JPG` | Saintfevrier / Wikimedia Commons (CC BY-SA 3.0) |
| `cat_jelly_mould.webp` | Jelly & Cake Moulds | `CC BY-SA 3.0` | `File:Cooking tool.JPG` | Maciarka / Wikimedia Commons (CC BY-SA 3.0) |
| `cat_keyring.webp` | Keyrings | `CC BY-SA 3.0` | `File:Car Keys.jpg` | Mpelletier1 / Wikimedia Commons (CC BY-SA 3.0) |
| `cat_lip_gloss.webp` | Lip Gloss | `CC0` | `File:Elf makeup lip gloss.jpg` | Marycollinsc / Wikimedia Commons (CC0) |
| `cat_metal_sign.webp` | Metal Signs | `CC BY-SA 4.0` | `File:Sign-1304, Leixlip, Co. Kildare, Ireland.jpg` | Leimanbhradain / Wikimedia Commons (CC BY-SA 4.0) |
| `cat_mug.webp` | Mugs | `CC0` | `File:Heirloom range coffee pot and mug, V&A London.jpg` | 14GTR / Wikimedia Commons (CC0) |
| `cat_necklace.webp` | Necklaces & Jewellery | `CC BY-SA 4.0` | `File:Olertis Gemstone Pendant Necklace.jpg` | Olertis LLC / Wikimedia Commons (CC BY-SA 4.0) |
| `cat_paper_bird.webp` | Paper Craft Birds | `Public domain` | `File:Cranes made by Origami paper.jpg` | Laitche / Wikimedia Commons (Public domain) |
| `cat_pens.webp` | Pens | `CC BY-SA 4.0` | `File:HK TST 尖沙咀 Tsim Sha Tsui 彌敦道 132 Nathan Road 美麗華商場 MiraPlace shop MUJI store December 2020 SS2 colorful pens.jpg` | MingUsuam Kimz / Wikimedia Commons (CC BY-SA 4.0) |
| `cat_picture_frame.webp` | Picture Frames | `CC BY 4.0` | `File:Picture, silhouette (AM 1953.142.8-2).jpg` | Unknown author Unknown author / Wikimedia Commons (CC BY 4.0) |
| `cat_playing_cards.webp` | Playing & Card Games | `CC BY-SA 4.0` | `File:BlakeMagic - Thumb Fan.jpg` | BlakeMagic / Wikimedia Commons (CC BY-SA 4.0) |
| `cat_rain_poncho.webp` | Rain Ponchos | `CC BY-SA 4.0` | `File:Poncho de Huaso.jpg` | JuanAntonioRios19 / Wikimedia Commons (CC BY-SA 4.0) |
| `cat_ribbon.webp` | Ribbons | `CC BY 2.0` | `File:Brown gift box with red ribbon and bow.jpg` | Shixart1985 / Wikimedia Commons (CC BY 2.0) |
| `cat_scented_candle.webp` | Scented Candles | `CC BY-SA 3.0` | `File:ET essential oil candle.jpg` | HelderbergPT2013 / Wikimedia Commons (CC BY-SA 3.0) |
| `cat_scissors.webp` | Scissors | `CC BY-SA 4.0` | `File:Different types of scissors, for kitchen, sewing and for paper.jpg` | Albarubescens / Wikimedia Commons (CC BY-SA 4.0) |
| `cat_storage_box.webp` | Storage Boxes | `Public domain` | `File:Bentwood chest, Haida, Haida Gwaii, British Columbia, c. 1850, yellow and red cedar - Museum of Anthropology, University of British Columbia - DSC08725.jpg` | Daderot / Wikimedia Commons (Public domain) |
| `cat_tea_towel.webp` | Tea Towels & Cloths | `CC BY-SA 2.0` | `File:Handmade-housewares.jpg` | Jude Brown / Wikimedia Commons (CC BY-SA 2.0) |
| `cat_tissues.webp` | Tissues | `CC BY-SA 4.0` | `File:A tissue box.jpg` | Captain MarcusL / Wikimedia Commons (CC BY-SA 4.0) |
| `cat_toadstool_lamp.webp` | Toadstool Night Lights | `CC BY-SA 3.0` | `File:Fly Agaric mushroom 04.jpg` | Tony Wills / Wikimedia Commons (CC BY-SA 3.0) |
| `cat_tray.webp` | Serving Trays | `CC BY 2.0` | `File:Brightly lit table displays an assortment of granola in a wooden tray alongside jars of homemade jam.jpg` | Shixart1985 / Wikimedia Commons (CC BY 2.0) |
| `cat_trinket_box.webp` | Trinket Boxes | `CC BY-SA 4.0` | `File:Small wooden jewellery box, New Kingdom 1500-1000 BCE Birmingham Museum and Art Gallery ... less.jpg` | SpeakingArch / Wikimedia Commons (CC BY-SA 4.0) |
| `cat_umbrella.webp` | Umbrellas & Parasols | `CC BY-SA 4.0` | `File:Beige and brown oil-paper umbrella on the edge of a wooden house in Luang Prabang Laos.jpg` | Basile Morin / Wikimedia Commons (CC BY-SA 4.0) |
| `cat_wall_hook.webp` | Wall Hooks | `CC BY 2.0` | `File:Clothing hooks on the wall of an abandoned building (48652920946).jpg` | Ivan Radic / Wikimedia Commons (CC BY 2.0) |
| `cat_wooden_star.webp` | Wooden Star Ornaments | `CC BY 4.0` | `File:Star ornament on painted wood ceiling, Deir el-Qamar, 2018.jpg` | Middle East Minorities / Wikimedia Commons (CC BY 4.0) |
| `cat_wrapping_paper.webp` | Gift Wrap | `CC BY-SA 3.0` | `File:Schöne Geschenke.jpg` | geschenkhamster.de / Wikimedia Commons (CC BY-SA 3.0) |

Modification notice for all Phase 9.7 files: Resized to max 400 × 400 and converted/re-encoded to WebP. Source pages: https://commons.wikimedia.org/wiki/File: (see mapping CSV `source` column per StockCode). License deeds: https://creativecommons.org/ (per-license URLs in the registry table above and the Phase 9.3 licensing registry).
