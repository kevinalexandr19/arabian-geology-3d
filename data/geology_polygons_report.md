# Status of the geology polygons

Written by `notebooks/polygon_audit.py`; rerun it after any change. Nothing on the map was changed.

## In short

- **The table is sound; the geology in it is unreviewed.** All 5,655 polygons get their class from the source code alone, and 0 corrections have been applied so far.
- **129 polygons are flagged** (15,887 km², 0.6% of the mapped area): 46 with a name that is wrong or misleading, and 93 that need your judgement. 10 are in both groups.
- **The biggest limit is detail, not error.** Two source codes, `pC` (Precambrian) and `T` ("Tertiary"), cover 38.5% of the map with no subdivision.

## What is in there

5,655 polygons, 2,786,877 km².

| Class | Polygons | Area (km²) | Share | Source codes, largest first |
|---|---:|---:|---:|---|
| Neogene-Quaternary surficial deposits | 2,033 | 1,167,349 | 41.9% | Qe, Qf, QT, Qsk, Q |
| Paleogene-Neogene sedimentary | 972 | 566,763 | 20.3% | T |
| Precambrian basement (Arabian Shield) | 1,612 | 507,611 | 18.2% | pC, PzpC |
| Cretaceous | 272 | 176,042 | 6.3% | K, TK, KJ |
| Paleozoic | 313 | 152,914 | 5.5% | DSO, P, OCm, D, Cm, Pz, MzPz |
| Cenozoic volcanics | 177 | 131,773 | 4.7% | QTv, TKv, Qv, TKi, Czi |
| Jurassic | 251 | 74,073 | 2.7% | J, JTr |
| Triassic | 25 | 10,352 | 0.4% | Tr, TrP |

Size is very uneven. The largest polygon, AG06511 (eolian sand), covers 464,733 km² (16.7%). Half of all polygons are smaller than 33 km², and the 1,089 below 10 km² add up to only 0.2% of the area.

Checks on the data itself:

- Pass: Same polygons in the table and on the map
- Pass: Every polygon ID is unique
- Pass: Class, label and source code agree between the two
- Pass: Every shape is valid and non-empty
- Pass: No overlaps, and shared edges match exactly

## What is wrong or doubtful

The expected geology below is general regional knowledge, not taken from a second map. Confirm it before applying a correction. Polygon links open the live map at that spot.

### 1. Basement in Oman is called Arabian Shield

**Fix** · 4 polygons, 1,228 km²

The class is named "Precambrian basement (Arabian Shield)", but these polygons are in Dhofar, the Hallaniyat Islands and the Huqf area of Oman, far from the Shield.

*Suggested:* Rename the class to "Precambrian basement" (a naming decision; it needs no per-polygon edits).

[AG05622](https://kevinalexandr19.github.io/arabian-geology-3d/#8.5/17.1464/55.081) (1,087 km²), [AG05595](https://kevinalexandr19.github.io/arabian-geology-3d/#10.5/17.3928/55.2724) (68 km²), [AG05549](https://kevinalexandr19.github.io/arabian-geology-3d/#10.5/17.4962/56.0161) (63 km²), [AG05568](https://kevinalexandr19.github.io/arabian-geology-3d/#11.8/17.4758/55.8448) (10 km²)

### 2. Farasan Islands are labelled alluvium and gravel

**Fix** · 21 polygons, 872 km²

The islands are uplifted Quaternary coral-reef limestone, as our own Farasan card says. The class (surficial, Quaternary) is acceptable; the label is not.

*Suggested:* Override the Level 2 label to "Reef limestone".

Largest: [AG05783](https://kevinalexandr19.github.io/arabian-geology-3d/#9.1/16.7097/42.0961) (453 km²), [AG05764](https://kevinalexandr19.github.io/arabian-geology-3d/#9.7/16.8789/41.8911) (191 km²), [AG05771](https://kevinalexandr19.github.io/arabian-geology-3d/#10.8/16.909/41.6634) (43 km²), [AG05811](https://kevinalexandr19.github.io/arabian-geology-3d/#10.8/16.6746/41.7703) (43 km²), [AG05825](https://kevinalexandr19.github.io/arabian-geology-3d/#11.3/16.595/42.0199) (22 km²)

### 3. Gulf salt domes are described as sandstone

**Fix** · 2 polygons, 114 km²

Sir Bani Yas and Jebel Dhanna are salt domes that brought up Ediacaran-Cambrian Hormuz evaporites and mixed rocks. The popup says "Sandstone, minor conglomerate and siltstone".

*Suggested:* Override the Level 2 label to "Hormuz salt dome", and give that label its own lithology note.

[AG02858](https://kevinalexandr19.github.io/arabian-geology-3d/#10.4/24.3144/52.5948) (75 km²), [AG02927](https://kevinalexandr19.github.io/arabian-geology-3d/#10.8/24.1728/52.6019) (39 km²)

### 4. Intrusive rocks sit in a class called volcanics

**Fix** · 19 polygons, 871 km²

Granite, gabbro and dykes cooled underground, so they are not volcanic.

*Suggested:* Rename the class to "Cenozoic igneous rocks", or accept it as a generalization and say so in the README.

Largest: [AG05766](https://kevinalexandr19.github.io/arabian-geology-3d/#9.7/16.8164/43.0156) (184 km²), [AG05561](https://kevinalexandr19.github.io/arabian-geology-3d/#9.9/17.5961/42.4116) (152 km²), [AG05868](https://kevinalexandr19.github.io/arabian-geology-3d/#10.1/16.4065/43.2173) (106 km²), [AG05711](https://kevinalexandr19.github.io/arabian-geology-3d/#10.2/17.1873/42.846) (94 km²), [AG05767](https://kevinalexandr19.github.io/arabian-geology-3d/#10.3/16.9161/42.9756) (80 km²)

### 5. Sabkhas on ground that is not flat

**Review** · 4 polygons, 62 km²

A salt flat should be nearly level. In these polygons the middle 80% of the ground spans more than 100 m, so the outline is misplaced or the unit is something else (mud flat, wadi floor). 138 sabkhas in the Rub' al Khali also look uneven (more than 50 m), but they are not flagged: they are narrow flats between large dunes, and the 1.2 km terrain cells mix the two.

*Suggested:* Compare each with imagery or a larger-scale map; relabel "Alluvium and gravel" where there is no salt flat.

[AG01838](https://kevinalexandr19.github.io/arabian-geology-3d/#11.3/26.6832/37.8459) (21 km², 427 m relief), [AG01889](https://kevinalexandr19.github.io/arabian-geology-3d/#11.4/26.5296/37.8666) (17 km², 186 m relief), [AG01877](https://kevinalexandr19.github.io/arabian-geology-3d/#11.7/26.5909/37.9234) (12 km², 251 m relief), [AG04197](https://kevinalexandr19.github.io/arabian-geology-3d/#11.7/21.1585/39.1876) (12 km², 144 m relief)

### 6. The core of Jabal Akhdar is too simple

**Review** · 3 polygons, 1,799 km²

The source draws three neat rings (Jurassic, Permian-Triassic, Paleozoic) and puts the Jabal Shams summit in the Paleozoic one. The summit is capped by Cretaceous limestone.

*Suggested:* Redraw from a larger-scale map of Oman. An override cannot fix it, because the outlines themselves are wrong.

[AG03178](https://kevinalexandr19.github.io/arabian-geology-3d/#8.6/23.251/57.6432) (899 km²), [AG03203](https://kevinalexandr19.github.io/arabian-geology-3d/#9.0/23.2767/57.486) (512 km²), [AG03222](https://kevinalexandr19.github.io/arabian-geology-3d/#9.2/23.2767/57.2936) (388 km²)

### 7. Masirah is shown as plain Cretaceous

**Review** · 1 polygon, 684 km²

The Masirah ophiolite is older (Late Jurassic) and separate from the Semail ophiolite. It is not covered by the decision to keep Semail in the Cretaceous.

*Suggested:* Decide whether to add the label "Masirah ophiolite" or leave it generalized.

[AG04320](https://kevinalexandr19.github.io/arabian-geology-3d/#8.8/20.4297/58.7616) (684 km²)

### 8. Units with a very broad age

**Review** · 60 polygons, 9,984 km²

The source gives only "Paleozoic", "Quaternary", "Mesozoic-Paleozoic" or "Paleozoic-Precambrian", so the class is a best guess for the two that span eras.

*Suggested:* Check the largest ones first; the small ones do not affect the regional picture.

Largest: [AG00825](https://kevinalexandr19.github.io/arabian-geology-3d/#8.0/30.0489/40.1617) (2,087 km²), [AG04180](https://kevinalexandr19.github.io/arabian-geology-3d/#8.3/20.6465/58.1273) (1,268 km²), [AG03076](https://kevinalexandr19.github.io/arabian-geology-3d/#8.4/23.374/58.5195) (1,180 km²), [AG00669-a](https://kevinalexandr19.github.io/arabian-geology-3d/#8.4/28.697/35.5798) (1,124 km²), [AG04587](https://kevinalexandr19.github.io/arabian-geology-3d/#8.6/19.9656/57.736) (935 km²)

### 9. Polygons lying mostly over the sea

**Review** · 28 polygons, 800 km²

More than half of the terrain beneath them is below -5 m, so the 1963 coastline and the terrain disagree there.

*Suggested:* Mostly small islands. Move or drop them only if they look wrong on screen.

Largest: [AG03086](https://kevinalexandr19.github.io/arabian-geology-3d/#9.8/23.8396/51.4588) (175 km²), [AG05440](https://kevinalexandr19.github.io/arabian-geology-3d/#9.9/17.918/56.1466) (157 km²), [AG05793](https://kevinalexandr19.github.io/arabian-geology-3d/#10.0/16.6913/53.3712) (127 km²), [AG02259](https://kevinalexandr19.github.io/arabian-geology-3d/#10.2/25.4919/36.7543) (100 km²), [AG05811](https://kevinalexandr19.github.io/arabian-geology-3d/#10.8/16.6746/41.7703) (43 km²)

## Limits that no correction can fix

- **The Shield is one colour.** All 1,586 `pC` polygons (506,005 km²) have the same code: granite, gneiss, volcanic belts and ophiolites are not told apart. The source notes say this was deliberate.
- **Many boundary lines separate identical units.** 88,937 km of the 277,322 km of shared boundary (32%) divide two polygons with the same code and label, 50,860 km of it inside `pC`. These are leftovers from units the source merged. The viewer draws them from zoom 8, where they look like real contacts.
- **"Tertiary" is not divided.** `T` covers 566,763 km², so Paleocene limestone and Pliocene sandstone share a colour.
- **The Hajar Cretaceous mixes ocean floor and shelf rocks.** 42,560 km² of `K` there include the Semail ophiolite and Hawasina. This is your decision of 2026-11-04 and is listed only for completeness.
- **Popup lithology is written per code, not per place.** The `J` and `T` notes name Saudi formations, and they also appear on polygons in Yemen and Oman.

## What to change, in order

1. **Rename two classes**, if you agree: "Precambrian basement" and "Cenozoic igneous rocks". This fixes 23 polygons without touching any of them.
2. **Add label overrides** for the Farasan Islands and the Gulf salt domes (23 polygons), with a lithology note for each new label.
3. **Hide boundaries between identical units** in the viewer.
4. **Check the 4 uneven sabkhas** against imagery.
5. **Decide on Jabal Akhdar and Masirah.** Jabal Akhdar needs new outlines from a larger-scale map.

The full list, one row per flagged polygon with a map link, is in [`geology_polygons_flags.csv`](geology_polygons_flags.csv).
