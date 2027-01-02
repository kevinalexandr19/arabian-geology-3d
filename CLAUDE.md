# Arabia 3D — Geology × Topography of the Arabian Peninsula

## Goal
A static, interactive 3D web map of the Arabian Peninsula states (Saudi Arabia, Kuwait, Bahrain, Qatar, UAE, Oman, Yemen), hosted on GitHub Pages, that anyone can open from a link. Regional-scale geology is coloured and draped over 3D terrain, with city and road overlays. The point of the map is to let a viewer **see how geology correlates with topography**: the Arabian Shield vs. the cover sequence, escarpments, volcanic fields, sand seas and the Oman mountains.

Owner: geoscientist (petrology/geochemistry, Python). Communicate in English. Keep explanations short and technical.

## Hard requirements
- **Static only.** No backend, no build server at runtime, no API keys or tokens. It must work from GitHub Pages.
- **3D terrain** with a vertical-exaggeration control.
- **Geology** coloured by simplified regional class and draped on the terrain, with adjustable opacity.
- **Overlays:** major cities (labels) and major roads.
- **No country borders or admin boundaries anywhere.** That includes not using any third-party basemap that draws them. The coastline is fine.
- **Legend in a side panel.** Each class can be toggled on and off. Clicking a polygon shows a popup with the unit name, age, lithology and source.
- **Regional scale.** Generalise the geology to the eight Level 1 classes below. Fine detail is not wanted; contrasts that line up with relief are.
- Works on desktop and is usable on a phone.

## Stack (defaults — change only with a stated reason)
- **Viewer:** MapLibre GL JS (from cdnjs/unpkg), plain HTML/CSS/JS, no framework, no bundler.
- **Terrain:** AWS Open Data "Terrain Tiles" in Terrarium encoding (`https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png`). They are public and need no key. Use them as a `raster-dem` source for both `terrain` and a `hillshade` layer. Include the attribution the dataset requires.
- **Geology:** USGS Open-File Report 97-470B, "Bedrock geology of the Arabian Peninsula and selected adjacent areas" (geo2bg), DOI 10.3133/ofr97470B. This is public domain, derived from the USGS–Aramco 1963 1:2,000,000 map. Find the data release (USGS ScienceBase or pubs.usgs.gov) and download the shapefile.
- **Cities:** Natural Earth 1:10m `populated_places` (public domain). City names follow regional English usage (Madinah, not Medina) and are curated in `scripts/cities.csv` with Arabic names for a later Arabic UI. The only use of an admin layer is `admin_0_countries`, as an internal peninsula clip mask; never display or export it.
- **Roads:** OpenStreetMap `highway=motorway|trunk|primary` (ODbL, "© OpenStreetMap contributors" must be shown), from Geofabrik extracts filtered with pyosmium and committed to `data/raw/osm/`. Overpass and Geofabrik are blocked from the cloud environment, so the owner refreshes the extracts locally. Changed from Natural Earth 10m roads (owner decision, 2026-11-05) because NE roads are generalized to 1:10M and miss or misclassify trunk routes. Extra dependency: `osmium` (pyosmium ≥ 4.0), to read the .osm.pbf files.
- **Label glyphs:** a public glyph endpoint, for example `https://demotiles.maplibre.org/font/{fontstack}/{range}.pbf`. If that is unreliable, self-host the glyph PBFs in the repo.
- **Processing:** Python 3.11+, with geopandas, shapely, pyproj, rasterio, numpy, requests. Put the scripts in `scripts/`, numbered in run order. Add an optional exploratory notebook in `notebooks/`, since the owner works in JupyterLab.

## Repository layout
```
scripts/        01_download.py, 02_geology.py, 03_overlays.py, 04_elevation_stats.py, 05_units.py,
                06_places.py, geology_classes.csv, polygon_overrides.csv, cities.csv, geoheritage.csv
data/raw/       sources (geo2bg and filtered OSM roads in osm/ committed; Natural Earth zips gitignored)
data/interim/   clipped layers (gitignored)
data/geology_polygons.csv   per-polygon table: pid + labels (committed)
data/geology_source_outlines.geojson   outlines before any fitting, with the edit history (written by 02_geology.py; committed)
docs/           the published site (GitHub Pages serves /docs from main)
  index.html  app.js  style.css  data/*.geojson
tests/          pytest unit tests (run in CI)
notebooks/      optional exploration and check scripts (their screenshots are gitignored; do not commit them)
README.md       what it is, the live link, how to rebuild, sources and licences
```

## Geology classification (owner decisions, 2026-11-04)
geo2bg has a single age attribute, `GLG`. In the peninsula area it contains 27 codes. Classification uses two files in `scripts/`:
- **`geology_classes.csv`**: maps each `GLG` code to `level1_class`, `level1_colour` and an optional `level2_label`, plus `notes`. `H2O` and `U` are `EXCLUDE`.
- **`polygon_overrides.csv`**: per-polygon corrections, with columns `pid, level1_class, level2_label, notes`. A non-empty field replaces the unit-based value. Example: `AG01234,Triassic,,owner: Khuff outcrop`. This is how a request like "polygon X should be Triassic" is applied. `EXCLUDE` as the class removes the polygon (AG02379, open water, owner decision 2026-12-29).

**Purpose and scope.** This is a *generalized* geological map of the Arabian Peninsula, made for KFUPM. The Semail ophiolite and Hawasina allochthon are deliberately **not** separated: they stay inside Cretaceous `K`, as in geo2bg (owner decision).

**Level 1 is the only fill scheme.** Eight classes, colours from the reference generalized map:

| Class | Colour | geo2bg units |
|---|---|---|
| Precambrian basement | #E8456B | pC, PzpC |
| Paleozoic | #9DBF95 | Cm, OCm, DSO, D, P, Pz, MzPz |
| Triassic | #8B3A9A | Tr, TrP |
| Jurassic | #2BA6C9 | J, JTr |
| Cretaceous | #097F08 (was #6DBE45; owner decision 2026-12-24, for colour-blind readers) | K, KJ, TK |
| Paleogene-Neogene sedimentary | #EE8E4A | T (Paleocene–Eocene / Oligocene / Miocene–Pliocene are not separable in geo2bg) |
| Cenozoic igneous rocks | #D9B400 | QTv, Qv, TKv (Yemen traps), TKi, Czi |
| Neogene-Quaternary surficial deposits | #F5EFAA | Qe, Qf, Q, Qsk, QT |

Renamed 2026-12-25 after the polygon audit: "Precambrian basement (Arabian Shield)" → "Precambrian basement" (it also crops out in Oman), "Cenozoic volcanics" → "Cenozoic igneous rocks" (it includes intrusives).

Class names follow the ICS: "Tertiary" is not used (renamed 2026-11-04 from "Tertiary sedimentary" and "Cenozoic eolian sand and gravel").

**Level 2 is an optional label, not a fill.** It records either a finer age range from the source code (Cambrian-Ordovician, Ordovician-Devonian, Carboniferous-Permian, Permian-Triassic, Triassic-Jurassic, Jurassic-Cretaceous, Cretaceous-Paleogene, Paleozoic-Mesozoic) or a special feature (Harrats, Yemen traps, Sabkha, Eolian sand, Alluvium and gravel, Neogene-Quaternary gravels, Cenozoic intrusives; by override: Reef limestone, Hormuz salt dome, Masirah ophiolite, Devonian and Cretaceous sandstone). Polygons with no label have it blank.

**Polygon IDs.** Every polygon has a stable `pid` = `AG` + 5-digit `GEO2BG_ID`. Where the peninsula clip splits a source polygon, the parts get `-a`, `-b`, … (largest first). `01_download.py` writes the committed table `data/geology_polygons.csv` (pid, GEO2BG_ID, GLG, level1_class, level1_colour, level2_label, label_source, area_km2, lon, lat) for review. **pids must survive every later step:** M2 does not dissolve.

**Extent.** Only the Arabian Peninsula states: the GCC (Saudi Arabia, Kuwait, Bahrain, Qatar, UAE, Oman) plus Yemen. The clip mask is (Natural Earth 10m admin-0 polygons of these seven states buffered 0.2° seaward) minus all other countries, so geo2bg's own coastline is kept. The Socotra archipelago is also removed (51.5–55°E, 11–13°N), because geo2bg has no geology there. The admin-0 layer is used **only** to build this mask. It is never exported or drawn. Cities and roads are clipped with the same mask. The landward edge of the data therefore follows the peninsula's outer political boundary (against Jordan and Iraq), while borders between the seven states are never drawn.

Simplify the geometry so that `docs/data/geology.geojson` is **under 8 MB**. Use topology-preserving coverage simplification on the individual polygons (no dissolve), and keep `pid`, `GLG`, `level1_class`, `level1_colour` and `level2_label` on every feature.

**Viewer implications (M3/M4):**
- The legend lists the eight L1 classes, one line each, with an on/off toggle and no source codes (owner decision, 2026-12-24; codes are in the popups). There is no L1/L2 switch.
- **Popups** (reduced 2026-12-27, owner request) show the L1 class, the L2 label (unless it repeats the age), age and rock type. A folded "Details" holds the `pid` (so the owner can quote it in correction requests), the `GLG` code, formation names, the terrain-fit note and the source.
- **Redrawn ridges** (`REFIT` in `scripts/contacts.py`; owner requests 2026-12-27 and 2026-12-28): Jebel Hafeet (`AG02883`), `AG03597`, `AG02575`, `AG03994` and `AG05848` follow the foot of the slope, because geo2bg places them beside their ridges.
- **Review outlines** (owner request 2026-12-29): `scripts/polygon_shapes.geojson` replaces 39 polygons and their changed neighbours as the last step of `02_geology.py`; made by `notebooks/redraw_polygons/` from ESA WorldCover, Copernicus DEM and Sentinel-2, which are used for tracing only and never shown on the map. `contact_adjusted` is 1 (contact moved), 2 (redrawn) or 3 (traced, approximate), and the popup says which. A second batch (2026-12-30, `islands.py`, run after `assemble.py`) adds 66 island and reef polygons; eight with no clear match were removed (owner decision 2026-12-30; `EXCLUDE` in `polygon_overrides.csv`).
- **Elevation stats** are computed per L1 class. Per-L2-label stats are optional, for labelled features such as harrats and sabkha.

## "Geology × topography" features
- **Bookmarks / tour:** camera presets (11 since 2026-11-06, incl. Highway 10 and overview stops for the whole Arabian Shield and the Arabian Platform; ◀ Prev / Next ▶ in the caption) with flyTo, pitch and bearing, each with a two-sentence caption. Suggested stops: the Hijaz–Asir escarpment and the Shield; Harrat Rahat / Harrat Khaybar; the Tuwaiq escarpment; the Rub' al Khali; the Hajar Mountains; the Yemen highlands and traps; Dhofar; the UAE coastal sabkhas and Musandam.
- **Elevation stats per class:** precompute the min, median and max elevation per L1 class (optionally also per L2 label), from Terrarium tiles sampled at a low zoom (z6–7). Cells are weighted by true area; cells with more than 10 % water (ESA WorldCover, never the elevation itself) and the `DEM_DEFECTS` rows are left out (2027-01-01; checked by `notebooks/elev_method.py` and `tests/`). They use the source outlines of geo2bg (`source_geology()` in `02_geology.py`, from the committed `data/geology_source_outlines.geojson`), never the terrain-fitted ones on the map; the effect is measured by `notebooks/elev_geology.py`. Show them in a separate **Elevation statistics** window opened from the side panel (box plots, table, observations), not in the legend (owner decision, 2026-11-05). This makes the correlation quantitative.

- **Panel layout (2026-11-06):** Elevation statistics and Stratigraphic column are icon buttons at the top of the panel; the Tour is a sub-section of Explore.
- **Explore (added 2026-11-05):** Tour, geoheritage sites and geoparks (curated `scripts/geoheritage.csv`, incl. the Dammam Dome), capitals (`scripts/capitals.csv`, general description + local geology) and Holocene volcanoes (Smithsonian GVP), as sub-sections of one collapsible "Explore" section; a click flies there and shows a card outside the tour. Cards and tour stops carry a photo listed in `scripts/photos.csv`: Wikimedia Commons (freely licensed, credited) or, where the owner supplied one, the owner's image with the credit given (owner decision, 2026-11-06). Volcano points sit at the centre of their mapped lava-field polygon (Kishb: owner point 23.1415°N, 41.3340°E), and opening a volcano outlines and frames the field. Tour stop 7 is Highway 10 (Guinness longest straight road, 240 km); geosites include Al Naslaa. Geoparks show the UNESCO designation year (Salma and North Riyadh UNESCO Global Geoparks, 2025).
- **Elevation profile tool:** a map button opens a non-modal bottom window; two clicks define the line; profile filled with L1 colours.
- **3D view (2026-12-16):** vertical exaggeration is scale-aware by default. Auto: `E(z) = clamp(1.5 · 2^(0.74 · (9.9 − z)), 1.5, 16)`, so 16× for the whole peninsula and 1.5× from zoom 9.9 inwards (changed 2026-12-27 from 0.55 and 11.5: owner found close-up mountains too pointy); the Display slider (0–20×) sets a fixed factor and switches Auto off. The factor in force is shown in a chip beside the scale bar (the map must always say how much it exaggerates). Relief shading is MapLibre's multidirectional hillshade (four lights; strength and light-direction sliders), with the light fixed to the map (`hillshade-illumination-anchor: map`; a screen-anchored light goes stale under 3D terrain); the style has a neutral `sky` with distance haze. Map buttons: 2D / 3D and Orbit. Implementation rules: call `setTerrain` once, then set `map.terrain.exaggeration` (no terrain rebuild per zoom); switch DEM-fed layers (hillshade, sea-depth) with paint opacity, never with `visibility` or a filter (MapLibre 5.6 leaves the reloaded raster-dem tiles in `reloading`, `map.loaded()` stays false and the check scripts time out); re-seat the tour flags after late terrain tiles by firing `map.fire('terrain')` once on `idle`, not per tile; `maxPitch` stays 75. Check script: `notebooks/view3d_check.py`.
- **Phone layout and keyboard (2026-12-30, owner request):** the phone layout applies below 700 px width or 500 px height (`PHONE` in `docs/app.js`, same query in `docs/style.css`). The map keeps most of the screen: panel at most 50%, windows 72%, cards folded to two lines with a Details button. Everything works by keyboard; Enter on the map picks at the centre crosshair. Limits are checked by `ui_check.py`.
- **Arabic interface (2026-12-31, owner request):** `docs/i18n.js` + `docs/ar.js` (English text → Arabic). Everything is translated except citations, author and licence names, and source codes (owner, 2026-12-31). Any new or changed text, data-file descriptions included, goes through `t()` or `content()` and gets an entry in `ar.js` under its exact English text; `ar_check.py` fails otherwise. Page and stratigraphic column mirrored, map and other charts not; Western digits. Use logical CSS properties (`inset-inline-start`, not `left`) outside the map and charts. Terms await review by an Arabic-speaking geologist. Extra dependency: the `mapbox-gl-rtl-text` plugin, needed to join Arabic letters on the map.
- **Stratigraphic column window:** generalized Arabian Platform column in L1 colours (`STRAT` in `docs/app.js`).
- **Scientific wording (2027-01-02):** describe what the map shows first; name a cause only where the literature supports it, and never imply that age or class alone sets elevation (uplift, erosion, resistance, structure, map generalization and terrain resolution all matter).
- **Terrain defects (2027-01-01):** two strips of the Terrarium tiles are wrong; `TERRAIN_DEFECTS` in `docs/app.js` interpolates across them (tiles that contain one go through `getTile`). Any new code that reads terrain tiles must use `getTile`. Check: `notebooks/terrain_defects.py`.
- **Sea-floor depth shading** (`color-relief` on Terrarium) and **plate boundaries** (Bird 2003, PB2002).
- **Not wanted (owner decisions, 2026-11-05):** mine or other infrastructure locations (sensitive), mineral occurrences (later, in a separate Arabian Shield repo), faults, earthquakes, drainage, satellite imagery. Aeromagnetic overlay is deferred.

## Working rules (credit budget matters)
- Work **one milestone per session**. When a milestone is done, commit, open a PR or push to main as instructed, write a five-line summary, and **stop**. Do not start the next milestone unprompted.
- Before writing code for a milestone, take a quick look at the data. Do not over-engineer.
- If a download is blocked by the network allowlist, say so plainly, list the exact URLs, and stop. Do not try workarounds.
- Prefer small, verifiable steps. "Done" means the check listed for the milestone passes.
- Do not add dependencies beyond the stack above without explaining why.

## Milestones
**M1 — Data acquisition and inspection.**
Run `01_download.py` to fetch the Natural Earth places, roads and admin-0 layers (geo2bg is already in the repo). Clip everything to the peninsula mask, assign polygon `pid`s, apply `geology_classes.csv` and `polygon_overrides.csv`, and write `data/geology_polygons.csv`. Print a summary: CRS, feature counts, attribute fields, and unit, L1 and L2 counts and areas.
*Done when:* the summary is printed in the session and the CSV draft is committed for owner review.

**M2 — Geology and overlays processing.**
Write `02_geology.py`: read `data/interim/geology_peninsula.gpkg` (pids and labels from M1), apply coverage simplification without dissolving, and export `docs/data/geology.geojson` in EPSG:4326 with the pid and label fields. Write `03_overlays.py`: select cities (population or scalerank threshold, about 40–80 labels) and major roads, then export GeoJSON.
*Done when:* the files exist, `geology.geojson` is under 8 MB, and a quick matplotlib preview PNG is committed to `notebooks/`.

**M3 — Viewer MVP.**
Build `docs/index.html` with MapLibre, Terrarium terrain plus hillshade, the draped geology fill, roads, city labels, a side legend with L1 class toggles, popups showing pid, L1, L2 label and GLG, and sliders for exaggeration and opacity. Add attribution for all sources.
*Done when:* the site is served locally (`python -m http.server -d docs`), it loads without console errors, a screenshot is taken with Playwright, and no borders are visible.

**M4 — Geology × topography layer.**
Add bookmarks and the tour, plus the per-L1-class elevation stats (`04_elevation_stats.py` → `docs/data/elev_stats.json`), shown in the legend.
*Done when:* every bookmark renders in a screenshot and the stats are shown.

**M5 — Publish.**
Write the README (live link, rebuild steps, sources and licences). Configure GitHub Pages to serve from `/docs` on main, or tell the owner the exact setting to click. Do a mobile-width check.
*Done when:* the owner confirms the Pages URL opens.

## Sources and licences
- USGS OFR 97-470B (Pollastro, Karshbaum & Viger) — public domain; cite the DOI.
- Natural Earth — public domain.
- OpenStreetMap (roads) — © OpenStreetMap contributors, ODbL 1.0; credit required in the viewer attribution.
- AWS Terrain Tiles — open data; credit the underlying sources as the dataset documentation requires.
- MapLibre GL JS — BSD-3.
- Smithsonian GVP Volcanoes of the World — free with citation (doi:10.5479/si.GVP.VOTW5).
- Bird (2003) PB2002 plate boundaries — GeoJSON by Ahlenius/Nordpil, ODC-BY 1.0.
