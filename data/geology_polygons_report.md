# Status of the geology polygons

Written by `notebooks/polygon_audit.py`; rerun it after any change. Anything you write after **Your decision:** is kept.

## In short

- **The clear mistakes are fixed.** 46 polygons had a wrong or misleading name. Two classes were renamed and 23 polygons relabelled. No shape changed, and no polygon moved to another class.
- **5 questions are left for you**, about 93 polygons (12,907 km², 0.5% of the mapped area). 10 of them also had a name fixed.
- **The biggest limit is detail, not error.** Two source codes, `pC` (Precambrian) and `T` ("Tertiary"), cover 38.5% of the map with no subdivision.

## For you to decide

The expected geology is general regional knowledge, not taken from a second map, so confirm it before changing anything. Polygon links open the live map at that spot.

<!-- akhdar-core -->
### 1. The core of Jabal Akhdar is too simple

3 polygons, 1,799 km². [AG03178](https://kevinalexandr19.github.io/arabian-geology-3d/#8.6/23.251/57.6432) (899 km²), [AG03203](https://kevinalexandr19.github.io/arabian-geology-3d/#9.0/23.2767/57.486) (512 km²), [AG03222](https://kevinalexandr19.github.io/arabian-geology-3d/#9.2/23.2767/57.2936) (388 km²)

The source draws three neat rings (Jurassic, Permian-Triassic, Paleozoic) and puts the Jabal Shams summit in the Paleozoic one. The summit is capped by Cretaceous limestone. A label cannot fix this, because the outlines themselves are wrong.

- **A.** Leave it, as a limit of a 1:2,000,000 map.
- **B.** Redraw the three outlines from a larger-scale map of Oman, which you would choose.

*Recommendation:* B if you have a suitable map, because a tour stop shows this area. Otherwise A.

**Your decision:** 

<!-- sabkha-relief -->
### 2. Sabkhas on ground that is not flat

4 polygons, 62 km². [AG01838](https://kevinalexandr19.github.io/arabian-geology-3d/#11.3/26.6832/37.8459) (21 km², 427 m relief), [AG01889](https://kevinalexandr19.github.io/arabian-geology-3d/#11.4/26.5296/37.8666) (17 km², 186 m relief), [AG01877](https://kevinalexandr19.github.io/arabian-geology-3d/#11.7/26.5909/37.9234) (12 km², 251 m relief), [AG04197](https://kevinalexandr19.github.io/arabian-geology-3d/#11.7/21.1585/39.1876) (12 km², 144 m relief)

A salt flat should be nearly level. In these polygons the middle 80% of the ground spans more than 100 m, so the outline is misplaced or the unit is something else. Another 138 sabkhas in the Rub' al Khali look uneven (more than 50 m) but are not listed: they are narrow flats between large dunes, and the 1.2 km terrain cells mix the two.

- **A.** Leave them as sabkha.
- **B.** Relabel them "Alluvium and gravel".

*Recommendation:* B for AG01838, AG01889 and AG01877, which lie among sandstone hills near AlUla, if imagery shows no salt crust. A for AG04197, on the Red Sea coast, where a sabkha is plausible.

**Your decision:** 

<!-- masirah -->
### 3. Masirah is shown as plain Cretaceous

1 polygon, 684 km². [AG04320](https://kevinalexandr19.github.io/arabian-geology-3d/#8.8/20.4297/58.7616) (684 km²)

The Masirah ophiolite is older (Late Jurassic) and separate from the Semail ophiolite, so your decision to keep Semail in the Cretaceous does not clearly cover it.

- **A.** Leave it generalized, like Semail.
- **B.** Keep the Cretaceous colour and add the label "Masirah ophiolite".
- **C.** Move it to the Jurassic class and add the label.

*Recommendation:* B. It says what the island is without changing the generalized map.

**Your decision:** 

<!-- undivided -->
### 4. Units with a very broad age

60 polygons, 9,984 km². Largest: [AG00825](https://kevinalexandr19.github.io/arabian-geology-3d/#8.0/30.0489/40.1617) (2,087 km²), [AG04180](https://kevinalexandr19.github.io/arabian-geology-3d/#8.3/20.6465/58.1273) (1,268 km²), [AG03076](https://kevinalexandr19.github.io/arabian-geology-3d/#8.4/23.374/58.5195) (1,180 km²), [AG00669-a](https://kevinalexandr19.github.io/arabian-geology-3d/#8.4/28.697/35.5798) (1,124 km²), [AG04587](https://kevinalexandr19.github.io/arabian-geology-3d/#8.6/19.9656/57.736) (935 km²)

`Pz` and `Q` fall inside one class, so only their detail is missing. `MzPz` and `PzpC` span two classes, and the map had to pick one.

| Code | Polygons | Area (km²) | Class on the map |
|---|---:|---:|---|
| MzPz | 8 | 2,383 | Paleozoic |
| Pz | 15 | 4,470 | Paleozoic |
| PzpC | 26 | 1,607 | Precambrian basement |
| Q | 11 | 1,524 | Neogene-Quaternary surficial deposits |

- **A.** Leave all of them.
- **B.** Check the largest and give a class or label for each.

*Recommendation:* A for `Pz` and `Q`. B for AG00825 alone, by far the largest polygon of the two mixed codes.

**Your decision:** 

<!-- offshore -->
### 5. Polygons lying mostly over the sea

28 polygons, 800 km². Largest: [AG03086](https://kevinalexandr19.github.io/arabian-geology-3d/#9.8/23.8396/51.4588) (175 km²), [AG05440](https://kevinalexandr19.github.io/arabian-geology-3d/#9.9/17.918/56.1466) (157 km²), [AG05793](https://kevinalexandr19.github.io/arabian-geology-3d/#10.0/16.6913/53.3712) (127 km²), [AG02259](https://kevinalexandr19.github.io/arabian-geology-3d/#10.2/25.4919/36.7543) (100 km²), [AG05811](https://kevinalexandr19.github.io/arabian-geology-3d/#10.8/16.6746/41.7703) (43 km²)

More than half of the terrain beneath them is below -5 m, so the 1963 coastline and the terrain disagree there. Most are small islands.

- **A.** Leave them.
- **B.** Remove the ones that look wrong on screen.

*Recommendation:* A. Removing them would drop real islands.

**Your decision:** 

## Fixed on 25 December 2026

| Problem | Polygons | Area (km²) | What was done |
|---|---:|---:|---|
| Basement in Oman was called Arabian Shield | 4 | 1,228 | Class renamed "Precambrian basement"; the popup says that most of it forms the Shield |
| Intrusive rocks sat in a class called volcanics | 19 | 871 | Class renamed "Cenozoic igneous rocks" |
| Farasan Islands were labelled alluvium and gravel | 21 | 872 | Relabelled "Reef limestone", with its own popup note; class unchanged |
| Sir Bani Yas and Jebel Dhanna salt domes were described as sandstone | 2 | 114 | Relabelled "Hormuz salt dome", with its own age and rock note; class unchanged |
| Lines between identical units looked like real contacts | - | - | Only boundaries between different units, and the coast, are drawn now. 88,937 km of the 277,322 km of shared boundary (32%) are hidden |

## What is in there

5,655 polygons, 2,786,877 km².

| Class | Polygons | Area (km²) | Share | Source codes, largest first |
|---|---:|---:|---:|---|
| Neogene-Quaternary surficial deposits | 2,033 | 1,167,349 | 41.9% | Qe, Qf, QT, Qsk, Q |
| Paleogene-Neogene sedimentary | 972 | 566,763 | 20.3% | T |
| Precambrian basement | 1,612 | 507,611 | 18.2% | pC, PzpC |
| Cretaceous | 272 | 176,042 | 6.3% | K, TK, KJ |
| Paleozoic | 313 | 152,914 | 5.5% | DSO, P, OCm, D, Cm, Pz, MzPz |
| Cenozoic igneous rocks | 177 | 131,773 | 4.7% | QTv, TKv, Qv, TKi, Czi |
| Jurassic | 251 | 74,073 | 2.7% | J, JTr |
| Triassic | 25 | 10,352 | 0.4% | Tr, TrP |

Size is very uneven. The largest polygon, AG06511 (eolian sand), covers 464,733 km² (16.7%). Half of all polygons are smaller than 33 km², and the 1,089 below 10 km² add up to only 0.2% of the area.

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
