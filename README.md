# Arabia 3D — Geology × Topography of the Arabian Peninsula

**Live map: https://kevinalexandr19.github.io/arabian-geology-3d/**

[![Arabia 3D: generalized geology of the Arabian Peninsula on shaded relief](docs/preview.png)](https://kevinalexandr19.github.io/arabian-geology-3d/)

Arabia 3D is an interactive 3D map of the generalized bedrock geology of the Arabian Peninsula (Saudi Arabia, Kuwait, Bahrain, Qatar, the UAE, Oman and Yemen), draped over real terrain. It is meant for exploring how geology and relief are related: the Precambrian Arabian Shield and the Hijaz–Asir escarpment, the Phanerozoic cover sequence arcing around it in cuesta belts such as Tuwaiq, the Cenozoic harrats, the Rub' al Khali sand sea, the Oman (Hajar) mountains and the Yemen traps. The geology is the USGS 1:2,000,000 compilation, grouped into eight age classes. It runs in any modern browser, on desktop or phone, with nothing to install.

**Reading the map.** A match between a colour and a landform is a description, not an explanation. Present elevation reflects uplift, erosion, the resistance of the rock and geological structure (dip, folds, faults) together, and neither the age of a rock nor its class sets it alone. What the map shows also depends on its own limits: outlines generalized at 1:2,000,000, and terrain read in cells of about 1.2 km for the statistics. The causes named in the captions come from the regional literature; the statistics do not test them.

## Features

- **3D terrain with scale-aware vertical exaggeration.** Relief is tiny next to regional distances: with the whole peninsula on screen, 3,000 m is about one pixel at true scale. So by default the exaggeration follows the zoom, as on a raised-relief map: 16× for the whole peninsula, 4× at zoom 8 (a mountain range), 1.5× from zoom 9.9 inwards. A slider (0–20×) sets a fixed factor instead. The factor in force is always shown beside the scale bar.
- **Relief shading from four lights** (multidirectional hillshade), so an escarpment is shaded whichever way it faces. Strength and light direction are adjustable. **Sky and distance haze** give depth to oblique views.
- **2D / 3D and Orbit buttons** on the map: look straight down, tilt, or turn slowly around the centre of the view (one turn per minute).
- **Geology in eight classes** (Precambrian basement to Neogene-Quaternary surficial deposits), with adjustable opacity. Each class can be switched on or off in the legend; the geo2bg source codes are in the popups.
- **Elevation statistics window.** **Elevation statistics** in the side panel opens a window with box plots of the terrain beneath each class and selected features (harrats, Yemen traps, eolian sand, sabkha), a table of values and a plain-language explanation of what the numbers show.
- **Guided tour** of eleven stops (the Arabian Shield, the Hijaz–Asir escarpment, Harrat Rahat and Khaybar, the Arabian Platform, the Tuwaiq escarpment, the Rub' al Khali, Highway 10 (the world's longest straight road, 240 km, Guinness World Records), the Hajar Mountains, the Yemen highlands, Dhofar, the UAE sabkhas and Musandam). Each stop has a camera preset, a two-sentence caption, flags on key summits, area labels, outlines of the featured units and, where relevant, a traced escarpment. The two overview stops (Shield, Platform) fade every other class. **◀ Prev / Next ▶** in the caption step through the stops by hand.
- **Elevation profile tool.** The **Profile** button (top right) opens a window at the bottom of the map: click two points and get the terrain profile in true metres, filled with the Level 1 colour of the geology underneath, with the vertical exaggeration of the chart and the share of each class. Hover (or drag a finger) along the profile to see distance, elevation and unit, with a matching dot on the map.
- **Stratigraphic column window.** A generalized column of the Arabian Platform (Saq Sandstone to the Hofuf Formation) in the Level 1 colours, with lithology patterns, approximate thicknesses and the escarpment-forming units (Khuff, Tuwaiq Mountain, Jubaila, Aruma, Umm er Radhuma).
- **Explore: tour, geoheritage sites, capitals and Holocene volcanoes.** One section in the side panel with four sub-lists: the tour, 21 curated geoheritage sites and geoparks (including the Dammam Dome and Al Naslaa rock), the seven capitals and 17 GVP volcanoes. A click flies to the place and opens a card with a photo (Wikimedia Commons, credited) and a short description; capitals get a general description with notes on the local geology; volcanoes show the last eruption, rock type and a link to the Smithsonian record. The two UNESCO Global Geoparks (Salma and North Riyadh, both designated in 2025) are marked with their designation year. The same points are on the map, and the capital squares are clickable too.
- **Volcanoes drawn as their lava fields.** Each GVP volcanic field is matched to its Cenozoic-volcanics polygon; the map point sits at the polygon's most central interior point (Khaybar and Ithnayn, which share one polygon, split it between them), and opening a volcano outlines and frames the mapped field. Harrat Kishb's point is the owner-chosen crater chain (23.1415°N, 41.3340°E). Harras of Dhamar (inside the Oligocene Yemen traps), Bir Borhut (not mapped at 1:2,000,000) and the Red Sea islands keep their GVP position; the GVP coordinates stay in the data.
- **Sea-floor depth and plate boundaries.** The sea is shaded by depth from the bathymetry in the terrain tiles, so the Red Sea axial trough and the Gulf of Aden ridge stand out. Plate boundaries (Bird 2003) are drawn as spreading, transform or convergent; click one for its relative velocity.
- **Polygon popups:** click any polygon for its class, finer label, age and rock type. **Details** opens the polygon ID, source age code, formation names and citation.
- **Cursor readout:** latitude, longitude and true elevation in metres (independent of the exaggeration), bottom left. On a phone, tap the map.
- **Terrain-adjusted contacts.** At the Hajar, Musandam, Asir, Yemen and Dhofar mountain fronts, the 1963 bedrock/alluvium contacts have been moved to the foot of the slope in the modern terrain, so the colours don't spill onto the plain in 3D. Adjusted polygons say so in their popup.
- **Overlays:** 73 cities with regional English names, and motorways, trunk and primary roads from OpenStreetMap.
- **No political borders** are drawn anywhere. The map has no basemap; the coastline comes from the geology itself.

## How to use it

- **Move:** drag to pan, scroll or pinch to zoom. **Tilt and rotate:** right-drag on desktop, two-finger drag on a phone, or use the **2D / 3D** and **Orbit** buttons under the zoom controls. Any drag or zoom stops the orbit.
- **Tour:** press **Take the tour** on the intro card, or open **Explore → Tour** in the side panel and pick a stop. Each stop shows a landscape photo with its caption (on a phone, tap **Details** for the photo and the full text); **◀ Prev / Next ▶** in the caption move one stop at a time. Any drag or zoom stops the automatic tour; **Home** returns to the whole peninsula.
- **Legend:** switch classes on and off, or use **All on / All off**. On a phone, the **Legend** and **Explore** buttons open the panel.
- **Display:** vertical exaggeration (**Auto** follows the zoom; moving the slider sets a fixed factor), relief shading, light direction and geology opacity. Turn the light to bring out escarpments that face another way; lower the opacity to read the shading through the colours. The chip beside the scale bar shows the exaggeration in force and opens this section.
- **Elevation statistics** and **Stratigraphic column:** the two icon buttons at the top of the side panel open these windows.
- **Explore:** pick a tour stop, geoheritage site, geopark, capital or volcano to fly there.
- **Profile:** the button under the zoom controls; click a start and an end point. **↺ New line** starts again, **×** or Esc closes the tool.
- **Overlays:** switch the sites, volcanoes, plate boundaries and sea-floor shading on or off.
- **Keyboard:** Tab moves through the panel, the map and its buttons; Enter or Space presses. With the focus on the map, the arrow keys pan, **+ / −** zoom and Shift + arrows rotate and tilt, and Enter shows what is at the crosshair in the centre (with the profile tool open, it sets the start and end points). Esc closes the open window or card. The full list is under **Keyboard shortcuts** in the side panel.
- **About the project:** opens a window with the author, links, data credits and the date of the last update.

The map is a generalized 1:2,000,000-scale compilation for teaching and outreach. It is not for site-specific use.

## Geology classes

Source: USGS Open-File Report 97-470-B (geo2bg), whose only geological attribute is the age code `GLG`. Codes are mapped in [`scripts/geology_classes.csv`](scripts/geology_classes.csv).

**Level 1** is the map colour:

| Class | Colour | geo2bg codes |
|---|---|---|
| Precambrian basement | `#E8456B` | pC, PzpC |
| Paleozoic | `#9DBF95` | Cm, OCm, DSO, D, P, Pz, MzPz |
| Triassic | `#8B3A9A` | Tr, TrP |
| Jurassic | `#2BA6C9` | J, JTr |
| Cretaceous | `#097F08` | K, KJ, TK |
| Paleogene-Neogene sedimentary | `#EE8E4A` | T |
| Cenozoic igneous rocks | `#D9B400` | QTv, Qv, TKv, TKi, Czi |
| Neogene-Quaternary surficial deposits | `#F5EFAA` | Qe, Qf, Q, Qsk, QT |

**Level 2** is an optional label shown in popups, not a colour. It gives a finer age range from the source code (for example Cambrian-Ordovician, Permian-Triassic) or a named feature (Harrats, Yemen traps, Sabkha, Eolian sand, Alluvium and gravel, Neogene-Quaternary gravels, Cenozoic intrusives, Reef limestone, Hormuz salt dome, Masirah ophiolite, Devonian and Cretaceous sandstone).

Limits of the source data:
- geo2bg does not subdivide its "Tertiary" unit (T), so Paleocene–Eocene, Oligocene and Miocene–Pliocene are mapped together as Paleogene-Neogene. "Tertiary" is not a formal ICS unit, so it is not used in class names.
- The surficial class is mostly alluvium, gravel and sabkha as well as eolian sand; Level 2 labels separate them. It is Neogene-Quaternary because the geo2bg QT gravels are included.
- The Semail ophiolite and Hawasina allochthon are not separated from the Cretaceous. This is deliberate, since this is a generalized map.

**Extent.** Saudi Arabia, Kuwait, Bahrain, Qatar, the UAE, Oman and Yemen. Neighbouring countries are clipped out. The Socotra archipelago is removed because the source map has no geology there. The Natural Earth country outlines are used only internally, to build the clip mask, and are never drawn.

## Polygon IDs and corrections

Every polygon has a stable ID, `pid` = `AG` + the 5-digit geo2bg `GEO2BG_ID`, shown in its popup under Details. Where the clip mask cuts a source polygon, the pieces get `-a`, `-b`, and so on. All polygons and their labels are listed in [`data/geology_polygons.csv`](data/geology_polygons.csv).

To correct a single polygon, add a row to [`scripts/polygon_overrides.csv`](scripts/polygon_overrides.csv) and rebuild:

```
pid,level1_class,level2_label,notes
AG01234,Triassic,,Khuff outcrop
```

Empty fields keep the value that comes from the polygon's unit. The build stops if a `pid` or class name doesn't exist.

## Rebuild

The site in `docs/` is static and already built; GitHub Pages serves it as is from `/docs` on `main`. To view it locally:

```bash
python -m http.server -d docs
```

Then open http://localhost:8000.

To rebuild the data, use Python 3.11+:

```bash
pip install geopandas "shapely>=2.2" pyproj pyogrio requests matplotlib "osmium>=4.0" rasterio numpy playwright
```

Run the scripts in order from the repository root:

| Step | Command | Output |
|---|---|---|
| 1 | `python scripts/01_download.py` | Natural Earth layers, peninsula clip, pids, `data/geology_polygons.csv`, `data/interim/*` |
| 2 | `python scripts/02_geology.py` | coverage clean + simplify + contact adjustment (`scripts/contacts.py`) → `docs/data/geology.geojson`, `data/geology_source_outlines.geojson` |
| 3 | `python scripts/03_overlays.py` | `docs/data/cities.geojson`, `docs/data/roads.geojson` |
| 4 | `python scripts/04_elevation_stats.py` | `docs/data/elev_stats.json` (elevation statistics window) |
| 5 | `python scripts/05_units.py` | `docs/data/units.json` (legend classes, popup ages and lithology notes) |
| 6 | `python scripts/06_places.py` | `docs/data/volcanoes.geojson` (GVP), `plates.geojson` (PB2002), `geoheritage.geojson` (from `scripts/geoheritage.csv`), `capitals.geojson` (from `scripts/capitals.csv`), photos in `docs/img/photos/` and tour-photo credits in `docs/data/photos.json` (from `scripts/photos.csv`) |

Checks and figures (the Playwright scripts need the site served on port 8000, as above):

Screenshots written by `ui_check.py`, `view3d_check.py`, `m4_screenshots.py` and `live_check.py` are not committed (see `.gitignore`); run the script to see them. Committed figures: `notebooks/m2_preview.png`, `notebooks/view3d_before_after.png`, `notebooks/alignment_vectors.png`, `notebooks/front_offsets.png` and `notebooks/contacts/*.png`.

| Command | What it does |
|---|---|
| `python notebooks/contacts_before_after.py` | before/after maps of the contact adjustment → `notebooks/contacts/*.png` |
| `python notebooks/make_preview.py` | renders the 1200×630 link-preview card → `docs/preview.png` |
| `python notebooks/ui_check.py` | interface check, desktop and phone: loading message, cursor readout against the terrain tile, legend toggles, the three windows (statistics against `elev_stats.json`), overlay toggles, popup, Explore cards, tour and profile tool → PASS/FAIL lines and `notebooks/ui_*.png` |
| `python -m pytest tests` | unit tests of the elevation statistics on made-up grids with known answers, and of the source outlines they use (needs `pytest`) |
| `python notebooks/elev_geology.py` | elevation statistics from the source geology against the published map, for each kind of edit → `notebooks/elev_geology.csv`, `elev_geology_areas.csv`, `elev_geology.png` |
| `python notebooks/elev_method.py` | elevation statistics: old against new method, other water limits, Copernicus DEM as a control, search for defective tile rows → `notebooks/elev_method.csv` |
| `python notebooks/terrain_defects.py` | the two repaired terrain strips against the Copernicus DEM, zoom 7–15 → `notebooks/terrain_defects.csv` |
| `python notebooks/elev_sensitivity.py` | elevation statistics at zoom 6, 7 and 8 |
| `python notebooks/profile_check.py` | elevation profile with made-up terrain tiles: missing tiles, real 0 m and negative heights, the repaired terrain strips, retries, a new line while the old one loads → PASS/FAIL lines and `notebooks/ui_profile_gap*.png` |
| `python notebooks/ar_check.py` | Arabic interface, desktop and phone: no missing or unmarked English text, same numbers as the English, mirrored layout, language button → PASS/FAIL lines and `notebooks/ar_review.csv` (terms and texts for review) |
| `python notebooks/colour_blind_check.py` | the eight class colours under protanopia, deuteranopia and tritanopia → `notebooks/colour_blind_check.csv` and `.png` |
| `python notebooks/polygon_audit.py` | status of the geology polygons → `data/geology_polygons_report.md` and `data/geology_polygons_flags.csv` |
| `python notebooks/view3d_check.py` | 3D-view check: exaggeration against zoom, Display sliders, 2D / 3D, Orbit, flags on the terrain, popups against point-in-polygon and the profile tool on the exaggerated terrain → PASS/FAIL lines and `notebooks/view3d_*.png` |
| `python notebooks/view3d_before_after.py` | the same three views on an earlier commit (served on port 8001, see the script) and on the current site → `notebooks/view3d_before_after.png` |
| `python notebooks/m4_screenshots.py` | one screenshot per tour stop → `notebooks/m4_*.png` |
| `python notebooks/live_check.py` | the same kind of check against the live Pages URL → `notebooks/m5_*.png` |

GitHub Actions runs the unit tests, `ui_check.py` and `ar_check.py` (desktop and phone), `view3d_check.py` and `profile_check.py` on every pull request ([`checks.yml`](.github/workflows/checks.yml)); the screenshots are attached to the run for seven days.

When you publish changes, update the version and the "Last updated" date in `docs/index.html` by hand, add an entry to [`CHANGELOG.md`](CHANGELOG.md), update `version` and `date-released` in [`CITATION.cff`](CITATION.cff), and tag the release (`vMAJOR.MINOR.PATCH`). Versions follow semantic versioning: major for a change in the classification or extent, minor for new features, patch for fixes.

## Repository layout

```
.github/       workflows/checks.yml: the viewer checks on each pull request
docs/          the published site: index.html, app.js, i18n.js and ar.js (Arabic), style.css, favicons, preview.png, .nojekyll
docs/img/      photos/*.jpg: credited Commons photos for the geosite, capital and tour cards
docs/data/     web layers: geology.geojson, cities.geojson, roads.geojson, units.json, elev_stats.json,
               volcanoes.geojson, plates.geojson, geoheritage.geojson
scripts/       01_download.py … 06_places.py, contacts.py, geology_classes.csv, polygon_overrides.csv, cities.csv,
               geoheritage.csv, capitals.csv, photos.csv
data/raw/      geo2bg shapefile and filtered OSM road extracts in osm/ (committed); Natural Earth zips (gitignored)
data/interim/  clipped and intermediate layers (gitignored)
data/geology_polygons.csv   one row per polygon: pid, unit, labels, area, location
notebooks/     previews, checks and diagnostics (m2_preview, ui_check, view3d_check, view3d_before_after, m4_screenshots, live_check,
               make_preview, alignment_check, front_offsets, contacts_before_after) and their PNGs
```

## Sources and licences

The **code** in this repository (scripts, viewer, notebooks) is released under the [MIT License](LICENSE). The **data** keep their own licences:

- **Geology:** Pollastro, R.M., 1998, *Bedrock geology of the Arabian Peninsula and selected adjacent areas (geo2bg)*, digital dataset in Pollastro, R.M., Karshbaum, A.S., and Viger, R.J., 1999, *Map showing geology, oil and gas fields and geologic provinces of the Arabian Peninsula*, USGS Open-File Report 97-470-B, https://doi.org/10.3133/ofr97470B. Public domain. Derived from the USGS–ARAMCO 1:2,000,000 geologic map (1963).
- **Terrain:** [AWS Open Data Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) (Mapzen, Terrarium encoding), built from SRTM, GMTED2010, ETOPO1 and other sources listed in the [dataset attribution](https://github.com/tilezen/joerd/blob/master/docs/attribution.md).
- **Water mask of the elevation statistics:** [ESA WorldCover](https://esa-worldcover.org/) 10 m 2021 v200 (CC BY 4.0; full credit under the redrawn outlines below).
- **Roads:** © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), Geofabrik extracts of 2026-11-03. `docs/data/roads.geojson` and `data/raw/osm/*.osm.pbf` are licensed under the [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/): you may copy, share and adapt them if you credit "© OpenStreetMap contributors" and share any public adapted database under the ODbL.
- **Holocene volcanoes:** Global Volcanism Program, *Volcanoes of the World* (v. 5), Smithsonian Institution, https://doi.org/10.5479/si.GVP.VOTW5, read from the GVP web service. Free to use with citation. The short notes in the volcano cards are written for this map.
- **Plate boundaries:** Bird, P., 2003, An updated digital model of plate boundaries, *Geochemistry, Geophysics, Geosystems* 4(3), 1027, https://doi.org/10.1029/2001GC000252; GeoJSON by Hugo Ahlenius, Nordpil ([fraxen/tectonicplates](https://github.com/fraxen/tectonicplates)), ODC-BY 1.0.
- **Polygon outlines redrawn in 2026** use [ESA WorldCover](https://esa-worldcover.org/) 10 m 2021 v200 (CC BY 4.0, © ESA WorldCover project, contains modified Copernicus Sentinel data processed by the ESA WorldCover consortium), the Copernicus DEM GLO-30 (© DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under Copernicus by the European Union and ESA) and modified Copernicus Sentinel-2 data (2025–2026). None of these images is shown on the map.
- **Bathymetry** in the sea-floor shading comes from the same AWS Terrain Tiles (ETOPO1 and GEBCO-derived sources).
- **Geoheritage sites:** curated for this map in `scripts/geoheritage.csv` (approximate coordinates and own descriptions). UNESCO Global Geopark names and designation years from the [UNESCO list of geoparks](https://www.unesco.org/en/iggp/geoparks).
- **Photos** (geosites, capitals, tour stops, volcanoes): mostly Wikimedia Commons, listed with author and licence in `scripts/photos.csv` (CC BY, CC BY-SA or public domain). Five were supplied by the owner and are shown with the credit given (originals in `data/raw/photos_owner/`): Umm Jirsan (Stewart et al. 2024, PLOS ONE, doi:10.1371/journal.pone.0299292, CC BY 4.0), Salma Geopark (Salma Geopark website), Harrat Rahat (Moufti & Németh 2016, *Geoheritage of Volcanic Harrats in Saudi Arabia*, Springer), Harrat Kishb (Instagram @wajdi_explorer and @sarhaniy) and Highway 10 (X @TheGlobal_Index). These are not openly licensed; reuse needs the rights holders' permission. They are resized to 720 px (`docs/img/photos/`) and credited under each photo in the viewer; the CC BY-SA photos remain under CC BY-SA. **Stratigraphic column:** generalized after Powers et al. (1966, USGS Professional Paper 560-D), Le Nindre et al. (1990) and Sharland et al. (2001).
- **Cities and clip mask:** [Natural Earth](https://www.naturalearthdata.com/) 1:10m, public domain.
- **Viewer library:** [MapLibre GL JS](https://maplibre.org/) 5.6.0, BSD-3-Clause. Label glyphs from `demotiles.maplibre.org`.

## Credits and dedication

Made by Kevin Alexander Gomez ([LinkedIn](https://www.linkedin.com/in/kevin-alexander-gomez/), [GitHub](https://github.com/kevinalexandr19)), with [Claude](https://claude.ai).

Dedicated to King Fahd University of Petroleum and Minerals (KFUPM) and its College of Petroleum Engineering and Geosciences (CPG).

---

## Technical notes

### Processing

`01_download.py` downloads the Natural Earth layers into `data/raw/naturalearth/`, reads the OpenStreetMap road extracts in `data/raw/osm/`, clips everything with the peninsula mask and writes the clipped layers to `data/interim/`. The mask is the Natural Earth 10m admin-0 polygons of the seven states, buffered 0.2° seaward, minus all other countries (median line against neighbours' coasts), minus Socotra. It regenerates `data/geology_polygons.csv` and prints a summary.

`02_geology.py` cleans the polygon coverage (GEOS CoverageCleaner, so shared edges match vertex-for-vertex), applies topology-preserving coverage simplification (tolerance 0.004°, no dissolve, every `pid` kept), adjusts mountain-front contacts (below), rounds coordinates to 4 decimals and writes `docs/data/geology.geojson` (~7.0 MB, ~1.9 MB gzipped as served). It also writes `docs/data/contacts.geojson` (~2.1 MB, ~0.7 MB gzipped), the boundary lines between different units; the viewer loads it only when zooming in. It stops if the pid set differs from `data/geology_polygons.csv`, if any geometry is empty or invalid, or if gaps or overlaps appear. Shapely ≥ 2.2 (GEOS ≥ 3.14) is needed for `coverage_clean`.

### Mountain-front contact adjustment

geo2bg was drawn at 1:2,000,000 in 1963. At mountain fronts the mapped bedrock/alluvium contact is typically 1–2 km from the foot of the slope in the SRTM-based terrain, so in 3D the colours spill onto the plain or up the slope. There is no systematic shift that a single nudge or warp could fix (`notebooks/alignment_check.py`); the offset is local (`notebooks/front_offsets.py`). `02_geology.py` therefore moves these contacts, and only these, with `scripts/contacts.py` (parameters at the top of that file):
- **Which contacts:** shared edges with bedrock (any class except the surficial one) on one side and alluvium, gravel or sabkha on the other. Eolian sand is excluded because dunes have their own slopes.
- **Where:** four areas — Hajar and Musandam, Asir and Tihamah, Yemen highlands, Dhofar.
- **Finding the foot:** every 300 m along a contact, a z10 slope profile (~140 m pixels) is taken across it. The contact moves to the foot of the slope only where there is a clear front: ≥ 8° within 0.3–1.5 km on the bedrock side and ≤ 6° within 0.3–1.5 km on the plain side. Flat plateaux and pediments are not touched.
- **Smoothing:** moves are smoothed along the contact, capped at 5 km, and fade to zero away from measured stretches and at junctions. Junctions never move.
- **Safety:** a move that would cross or swallow another boundary is scaled down or dropped.
- **Result:** polygons are rebuilt from their edges, so the coverage stays gap- and overlap-free and every pid is kept. 115 contacts moved in 108 polygons, and 1,241 km² reassigned between bedrock and alluvium (mostly bedrock → alluvium). In Asir the main escarpment lies inside the Precambrian in geo2bg, so only isolated ridges changed there.
- **Redrawn ridges:** geo2bg places five isolated ridges beside their real position: Jebel Hafeet (`AG02883`), `AG03597` (Oman), `AG02575` (UAE), `AG03994` (east of Jeddah) and `AG05848` (Yemen). Moving single contacts cannot fix that, so each outline is redrawn along the foot of the slope (6° on the smoothed z10 slope; `REFIT` in `contacts.py`), and the surrounding alluvium takes up the difference. These outlines are therefore terrain fits, not mapped contacts. `python scripts/02_geology.py --refit-only` applies just this step to the published file.
- **Not adjusted:** contacts between two bedrock units and harrat edges, because slope does not define them.
- **Review of 2026-12-29:** 39 polygons were redrawn after the owner's review and are stored in [`scripts/polygon_shapes.geojson`](scripts/polygon_shapes.geojson) with the neighbours that changed (three of them, `AG01625`, `AG05072` and `AG05755`, had their own coast redrawn and count as redrawn); `02_geology.py` applies them last (`--shapes-only` applies them to the published file). Islands follow the land in ESA WorldCover, coastal strips the real shoreline, hills and flats the Copernicus DEM. Jabal Akhdar, Saih Hatat and four submerged reefs are approximate, traced by eye on Sentinel-2 images. The scripts are in `notebooks/redraw_polygons/`.
- **Other islands (2026-12-30):** 66 more island and reef polygons with the same offset, from Tiran to Perim and in the Gulf, were redrawn: 62 follow ESA WorldCover land, and four reefs with no dry land follow bright shallow water in Sentinel-2 (`islands.py`, run after `assemble.py`). Each keeps its class and pid. Eight polygons with no clear match were removed (owner decision): `AG02339`, `AG02403`, `AG02865`, `AG02872`, `AG04760`, `AG05010`, `AG05439`, `AG05942`.
- **Flag:** adjusted polygons carry `contact_adjusted`: 1 = contact moved, 2 = redrawn from terrain and satellite images, 3 = traced, approximate. The unadjusted version is kept in `data/interim/geology_web_unadjusted.gpkg`. Run `python scripts/02_geology.py --no-adjust` to skip the step.
- **Before/after maps:** `notebooks/contacts/*.png` — Before, After and Change panels on hillshade: red = bedrock → alluvium, blue = alluvium → bedrock, dashed = old contact, solid = new contact.

### Overlays

`03_overlays.py` writes `docs/data/cities.geojson` and `docs/data/roads.geojson`. Cities: all 73 Natural Earth places in the extent (Hawalli dropped as part of Kuwait City), named in regional English usage (Madinah, Jazan, Sohar, Sana'a, …) with curated Arabic names, both from [`scripts/cities.csv`](scripts/cities.csv); edit that file to rename or drop a city. Roads: OpenStreetMap `highway=motorway|trunk|primary` (~98,800 km), merged per (class, `ref`), or per (class, name) where there is no ref, giving 1,400 features (1.5 MB). Geometry is simplified at 0.001° (~100 m), parts under 0.5 km are dropped and coordinates are rounded to 4 decimals. Natural Earth roads were used before; they were dropped because they are generalized for 1:10M, miss recent highways and misclassify trunk routes.

The OSM data are Geofabrik extracts (`gcc-states`, `yemen`, 2026-11-03) filtered to the three road classes and committed to `data/raw/osm/` (8 MB). To refresh, download https://download.geofabrik.de/asia/gcc-states-latest.osm.pbf and https://download.geofabrik.de/asia/yemen-latest.osm.pbf, then run `python scripts/01_download.py --osm-extract <download dir> <YYMMDD>` and update `OSM_FILES` in `01_download.py`.

### Legend and popup data

`05_units.py` writes `docs/data/units.json` from `scripts/geology_classes.csv`: the legend classes (order, colours, codes) and, per `GLG` code, the age range and a short generalized lithology note shown in the popups. geo2bg has no lithology attribute, so these notes are a regional summary kept in the script.

`04_elevation_stats.py` downloads the 90 AWS Terrarium tiles at zoom 7 that cover the geology (cached in `data/interim/terrarium/`), decodes elevation as R×256 + G + B/256 − 32768 and mosaics them on their native EPSG:3857 grid (~1.22 km/px). It rasterizes the source geology (see below) onto the same grid and computes min, p10, median, mean, p90, max, standard deviation, area, and the numbers of cells used, left out and below 0 m, per Level 1 class and per Level 2 label:

- **Geology:** the outlines of geo2bg as digitized and simplified, without the contacts and outlines later fitted to the terrain or to satellite images. Comparing terrain-fitted outlines with elevation would be partly circular. `data/geology_source_outlines.geojson`, written by `02_geology.py`, holds the earlier outline of each of the 232 changed polygons and the steps that changed it (`changed_by`); the script puts them back into `docs/data/geology.geojson`. Class and label corrections are kept: they rest on maps and images, not on elevation values. The 1963 mappers could see the relief themselves, so the source is independent of this project's terrain model, not of landforms.
- **Weights:** a Web-Mercator cell covers less ground towards the north, so each cell counts by its true area on the WGS84 ellipsoid (close to cos² of the latitude).
- **Water:** cells with more than 10 % water are left out, because their elevation mixes in the sea floor. Water is the permanent-water class of [ESA WorldCover](https://esa-worldcover.org/) 10 m 2021 v200, read at ~80 m, plus its no-data area over the open sea. It comes from satellite images, not from the elevations, so land below sea level stays in. Limits: it shows the coast of 2021, large inland reservoirs are left out too, and tidal flats may count as land or water.
- **Terrain defects:** short pieces of two zoom-7 tile rows (29.03°N, 36.0–37.0°E and 14.98°N, 50.05–50.40°E) are far too low on dry land, so they are left out (`DEM_DEFECTS`). The viewer repairs them instead (see Viewer).
- **Checks:** the script stops on a wrong CRS or axis order, missing or duplicate pids, misaligned rasters, or a class whose cells do not add up to its polygons within 2 %.

`notebooks/elev_method.py` compares the old and new method, other water limits and the Copernicus DEM on the same cells; the numbers are in `notebooks/elev_method.csv`. The minimum and maximum are single cells and less certain than the percentiles.

**Effect of the adjusted outlines** (`notebooks/elev_geology.py`; numbers in `notebooks/elev_geology.csv` and `elev_geology_areas.csv`, map in `notebooks/elev_geology.png`):

- *Fitted to the terrain* (contacts, ridges, hills): negligible. At zoom 7 no class median changes, and p10, p90, mean and standard deviation change by 4 m or less. The one large change is a single-cell value, the maximum of the surficial deposits (91 m lower on the map). In the four adjusted areas, the difference between the bedrock and surficial medians changes by 4 m or less. Zoom 8 gives the same picture (class medians within 1 m).
- *Traced on satellite images* (Jabal Akhdar and Saih Hatat): this matters for the Triassic, the smallest class. With the map's outlines its median is 688 m instead of 685 m, its mean 738 m instead of 713 m, its p90 902 m instead of 794 m and its maximum 2,444 m instead of 2,802 m. Both versions are approximate there, so read the upper end of the Triassic with care.
- *Class corrections and removed polygons:* no class statistic changes.

These results hold for whole classes and large areas in 1.2 km cells. They do not show that the adjustment is harmless for slopes or elevations close to a mountain front.

The **Elevation statistics** window draws the result as box plots on a shared 0–3,700 m scale, with observations whose numbers are read from the JSON. The Sabkha sanity check (median near 0 m) fails because the inland sabkhas (Umm as Samim, Rub' al Khali interdune flats, Al Jafr) lift the median to 57 m; coastal sabkhas sit at 0–10 m.

### Viewer

`docs/` is the whole site, with no build step: `index.html`, `app.js`, `style.css` and `data/`. It uses MapLibre GL JS 5.6.0 from unpkg and no basemap (plain background, so no third-party borders). Terrain and hillshade come from the AWS Terrarium tiles; label glyphs (Noto Sans) from `demotiles.maplibre.org`. The page loads ~8.5 MB of GeoJSON uncompressed, ~2.2 MB gzipped. `docs/.nojekyll` tells GitHub Pages to serve the files as is, without a Jekyll build.

- **Arabic** (`?lang=ar`, or the language button): English is the source language. `docs/i18n.js` picks the language and `t('English text')` looks the text up in `docs/ar.js`; edit the Arabic there. The English text is the key, so after changing an English caption, description or note, change its key in `ar.js` too; until then that text shows in English, and `ar_check.py` names it. City names come from `scripts/cities.csv` (`name_ar`), other map names from `ar.js`. Joined Arabic letters on the map need the `@mapbox/mapbox-gl-rtl-text` 0.3.0 plugin (BSD-2-Clause, from unpkg), loaded only in Arabic. In Arabic the card is on the right, so fixed tour cameras are shifted 110 px to the left.
- **Tour stops** are the `STOPS` array in `docs/app.js`: a `camera` preset (or `bounds` fitted to the screen, for the overview stops), caption and `marks` (`marks.dim` fades every class not listed). Flags sit on the z7 DEM maxima near each summit (heights are the commonly quoted values). Flags and area labels are DOM markers, so terrain never hides them. The dashed escarpment traces for Asir and Tuwaiq were derived from the z7 Terrarium mosaic (steepest eastward rise over ~5–7 km every 0.25° of latitude) and are approximate at the ~1–5 km level. The tour waits ~4.5 s after each 3.5 s flight.
- **Explore cards** reuse the tour caption (`showPlace` in `docs/app.js`). Geoheritage cameras (zoom, pitch, bearing) are columns in `scripts/geoheritage.csv`; volcanic fields open at zoom 8, single edifices at 10.5.
- **Elevation profile:** 400 samples on a straight lon/lat line, elevations decoded from Terrarium tiles at a zoom that suits the line length (z12 below 25 km down to z7 above 800 km), geology by point-in-polygon on `geology.geojson`. The chart's vertical exaggeration is computed from its own axes. A tile that fails is tried three times. If it still fails, its samples have no elevation: the chart leaves a gap, the height range skips them, and a warning gives the share of the line that has data, with a **Retry** button. 0 m and negative heights are real values and are drawn.
- **Vertical exaggeration** (`autoExag` in `docs/app.js`): in Auto, E(z) = 1.5 × 2^(0.74 × (9.9 − z)) limited to 1.5–16, where z is the map zoom. That is ×1.67 per zoom level outwards, reaching 16× at zoom 5.29. The terrain is created once with `setTerrain`; later changes set `map.terrain.exaggeration`, which MapLibre reads as a shader uniform and in its elevation queries, so zooming rebuilds nothing. The sea floor is displaced by the same factor. The cursor readout, the profile tool and the statistics use true metres and do not depend on it. One long uninterrupted zoom-in from the regional view down to zoom 11–12 over high ground ends less zoomed in than the wheel asked for (0.75 and 0.92 of a zoom level in two test runs with the slower curve used until v1.1.0; none with the earlier fixed 1.5×): MapLibre holds the camera's ground level fixed while a gesture lasts, and in Auto the exaggerated ground sinks below it as the factor falls. Scrolling again continues normally.
- **Relief shading:** `hillshade-method: multidirectional` with four lights at −90°, −45°, 0° and +45° from the main azimuth (default 315°, from the north-west) and an altitude of 30°, so flat ground stays unshaded. The light is fixed to the map (`hillshade-illumination-anchor: map`), not to the screen: under 3D terrain MapLibre caches the shaded tiles, so a screen-anchored light does not follow a rotation and tiles drawn at different bearings end up lit differently. Strength is 0.7 up to zoom 8 and falls to 0.38 at zoom 12 (`SHADE_STOPS`).
- **Sky and haze:** the `sky` block of the style, in neutral colours so the geology colours stay true. MapLibre draws the haze on the terrain from 60° of pitch.
- **Orbit:** chained 120° linear `easeTo` legs at 6°/s. Any gesture, tour stop or Home ends it.
- **Flags on the terrain:** MapLibre re-seats DOM markers on the terrain only when the camera moves or a `terrain` event arrives. Finer terrain tiles that load after a flight move the ground under the flags (the exaggeration multiplies the shift), which left a flag beside its summit until the next movement. The viewer therefore fires MapLibre's `terrain` event once the map has gone idle after terrain tiles arrived. Not earlier: fired while tiles are still loading, every marker re-reads the depth buffer on each frame until the map has loaded.
- **Sea-floor shading** is a MapLibre `color-relief` layer on a third Terrarium source, transparent above 0 m. Its toggle switches the layer's opacity, not its visibility: in MapLibre 5.6 a layout change on a layer fed by a `raster-dem` source reloads the source and leaves its tiles in the `reloading` state, after which `map.loaded()` never returns true again.
- **Stratigraphic column:** the `STRAT` array in `docs/app.js` (units, ages, thickness, lithology, resistance 1–3); edit it there. The resistance is a relative judgement from rock type and landforms, not a measurement.
- **Terrain defects:** two strips of the source tiles, about 250–350 m from north to south, hold wrong values on dry land at every zoom from 7 up, by hundreds to thousands of metres: 29.03°N, 36.0–37.0°E and 14.98°N, 50.05–50.4°E. They showed as a dark wall with false peaks. `TERRAIN_DEFECTS` in `docs/app.js` lists the bad pixel rows per zoom; the site replaces them with a straight line between the good rows above and below, for the 3D terrain, the shading, the cursor readout and the profile. So heights inside the strips are interpolated, not measured. Against the Copernicus DEM, 90 % of the repaired pixels are within 27 m at every zoom (`notebooks/terrain_defects.csv`).
- **Cursor readout:** elevation is decoded from the Terrarium tile under the cursor (z7–z12, depending on zoom), so it is in true metres whatever the exaggeration.
- **Icon:** `docs/favicon.svg` is the peninsula outline filled with concentric bands in the Level 1 colours; `favicon-32.png` and `apple-touch-icon.png` are rendered from it.
- **Link preview:** `docs/preview.png` (1200×630) is the `og:image` card shown when the link is shared. The meta tags in `docs/index.html` use absolute GitHub Pages URLs.

### Milestones

| Milestone | State |
|---|---|
| M1 — data acquisition, clipping, classification, polygon IDs | done |
| M2 — simplified GeoJSON for the web | done |
| M3 — MapLibre 3D viewer | done |
| M4 — tour bookmarks and per-class elevation stats | done |
| M5 — publish on GitHub Pages | done |
