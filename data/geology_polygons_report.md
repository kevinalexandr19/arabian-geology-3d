# Status of the geology polygons

Written by `notebooks/polygon_audit.py`; rerun it after any change. Anything you write after **Your decision:** is kept.

## In short

- **The clear mistakes are fixed.** Two classes were renamed and 28 polygons relabelled. 1 polygon moved to another class.
- **Your decisions of 25 December are applied.** 64 polygons with known doubts were left as they are, on purpose.
- **Your review of 29 December is applied.** 39 polygons were redrawn from terrain and satellite images (`scripts/polygon_shapes.geojson`); the Oman domes and four reefs are approximate. `area_km2` is the area before redrawing. Removed, because there is only open water: AG02379.
- **The other misplaced islands were redrawn on 30 December.** 66 island and reef polygons now follow satellite images (`notebooks/redraw_polygons/islands.py`). Eight more have no island or reef that clearly matches and were left as they are: AG02339, AG02403, AG02865, AG02872, AG04760, AG05010, AG05439, AG05942.
- **Waiting for you:** whether to keep, move or remove those eight polygons.
- **The biggest limit is detail, not error.** Two source codes, `pC` (Precambrian) and `T` ("Tertiary"), cover 38.5% of the map with no subdivision.


## Your decisions of 25 December 2026

| Question | Polygons | Area (km²) | Decision | Why |
|---|---:|---:|---|---|
| Masirah shown as plain Cretaceous | [AG04320](https://kevinalexandr19.github.io/arabian-geology-3d/#8.8/20.4297/58.7616) | 684 | Labelled "Masirah ophiolite"; colour unchanged | Published K-Ar ages of its gabbros are 126-158 Ma, against 90-95 Ma for Semail ([source](https://www.osti.gov/scitech/biblio/5667595)) |
| Two uneven sabkhas near AlUla | [AG01838](https://kevinalexandr19.github.io/arabian-geology-3d/#11.3/26.6832/37.8459), [AG01877](https://kevinalexandr19.github.io/arabian-geology-3d/#11.7/26.5909/37.9234) | 33 | Relabelled "Alluvium and gravel" | Imagery shows no salt crust. Redrawn on 2026-12-29 along the flat valley floor |
| A "sabkha" near AlUla that is really hills | [AG01889](https://kevinalexandr19.github.io/arabian-geology-3d/#11.4/26.5296/37.8666) | 17 | Moved to the Paleozoic class, labelled "Cambrian-Ordovician" | Imagery shows bedrock hills and no salt crust, and the source maps Cambrian sandstone on both sides. No detailed map was checked |
| Largest mixed-age polygon (AG00825, Sakakah) | [AG00825](https://kevinalexandr19.github.io/arabian-geology-3d/#8.0/30.0489/40.1617) | 2,087 | Labelled "Devonian and Cretaceous sandstone"; class stays Paleozoic | [USGS OFR 89-342](https://pubs.usgs.gov/publication/ofr89342) maps Devonian rocks in the west and Middle Cretaceous(?) in the east, with a contact that is hard to trace |
| Core of Jabal Akhdar too simple | [AG03178](https://kevinalexandr19.github.io/arabian-geology-3d/#8.6/23.251/57.6432), [AG03203](https://kevinalexandr19.github.io/arabian-geology-3d/#9.0/23.2767/57.486), [AG03222](https://kevinalexandr19.github.io/arabian-geology-3d/#9.2/23.2767/57.2936) | 1,799 | Redrawn on 2026-12-29 after the owner's review, approximate | Traced on Sentinel-2 images and relief, so the Jabal Shams summit is now Cretaceous. A larger-scale map would still be better |
| Uneven sabkha on the Red Sea coast | [AG04197](https://kevinalexandr19.github.io/arabian-geology-3d/#11.7/21.1585/39.1876) | 12 | Redrawn on 2026-12-29 | Follows the closed low ground behind the coast road |
| Other units with a very broad age (`Pz`, `Q`, `MzPz`, `PzpC`) | 59 | 7,897 | Left as they are | The source gives no finer age |
| Polygons lying mostly over the sea | 5 | 204 | Left as they are | Mostly small islands; the 1963 coastline and the terrain disagree there |

## Fixed on 25 December 2026

| Problem | Polygons | Area (km²) | What was done |
|---|---:|---:|---|
| Basement in Oman was called Arabian Shield | 4 | 1,228 | Class renamed "Precambrian basement"; the popup says that most of it forms the Shield |
| Intrusive rocks sat in a class called volcanics | 19 | 871 | Class renamed "Cenozoic igneous rocks" |
| Farasan Islands were labelled alluvium and gravel | 21 | 872 | Relabelled "Reef limestone", with its own popup note; class unchanged |
| Sir Bani Yas and Jebel Dhanna salt domes were described as sandstone | 2 | 114 | Relabelled "Hormuz salt dome", with its own age and rock note; class unchanged |
| Lines between identical units looked like real contacts | - | - | Only boundaries between different units, and the coast, are drawn now. 88,908 km of the 277,469 km of shared boundary (32%) are hidden |

## What is in there

5,654 polygons, 2,786,874 km².

| Class | Polygons | Area (km²) | Share | Source codes, largest first |
|---|---:|---:|---:|---|
| Neogene-Quaternary surficial deposits | 2,031 | 1,167,329 | 41.9% | Qe, Qf, QT, Qsk, Q |
| Paleogene-Neogene sedimentary | 972 | 566,763 | 20.3% | T |
| Precambrian basement | 1,612 | 507,611 | 18.2% | pC, PzpC |
| Cretaceous | 272 | 176,042 | 6.3% | K, TK, KJ |
| Paleozoic | 314 | 152,931 | 5.5% | DSO, P, OCm, D, Cm, Pz, MzPz, Qsk |
| Cenozoic igneous rocks | 177 | 131,773 | 4.7% | QTv, TKv, Qv, TKi, Czi |
| Jurassic | 251 | 74,073 | 2.7% | J, JTr |
| Triassic | 25 | 10,352 | 0.4% | Tr, TrP |

Size is very uneven. The largest polygon, AG06511 (eolian sand), covers 464,733 km² (16.7%). Half of all polygons are smaller than 33 km², and the 1,088 below 10 km² add up to only 0.2% of the area.

Checks on the data itself:

- Pass: Same polygons in the table and on the map
- Pass: Every polygon ID is unique
- Pass: Class, label and source code agree between the two
- Pass: Every shape is valid and non-empty
- Pass: No overlaps, and shared edges match exactly

## Limits that no correction can fix

- **The Shield is one colour.** All 1,586 `pC` polygons (506,005 km²) have the same code: granite, gneiss, volcanic belts and ophiolites are not told apart. The source notes say this was deliberate.
- **"Tertiary" is not divided.** `T` covers 566,763 km², so Paleocene limestone and Pliocene sandstone share a colour.
- **The Hajar Cretaceous mixes ocean floor and shelf rocks.** 42,560 km² of `K` there include the Semail ophiolite and Hawasina. This is your decision of 2026-11-04 and is listed only for completeness.
- **Popup lithology is written per code, not per place.** The `J` and `T` notes name Saudi formations, and they also appear on polygons in Yemen and Oman.

The full list, one row per polygon with a map link, is in [`geology_polygons_flags.csv`](geology_polygons_flags.csv).
