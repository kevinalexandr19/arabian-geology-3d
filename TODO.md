# TODO

Status (2027-01-02): milestones M1–M5 are done. Open items, grouped by area; the external review comes first.

## External review (ChatGPT Astra 6.3, received 2027-01-01)
Condensed from the review brief; § numbers are its sections. Its claims were checked against the code by reading it, not by running the app.
Tags: **confirmed** = the problem is in the current code; **to check** = not verified yet; no tag = a proposal.
One package (R1, R2, …) per session, in this order. R1–R4 come before any new feature.

### R1 — Missing elevations in the profile (P0, §1.1): done 2027-01-01
- [x] Failed terrain tiles leave a gap instead of 0 m, and stay out of the height range. They are tried three times and not cached.
- [x] Warning with the share of valid samples and a Retry button; messages when no terrain or no geology loads. English and Arabic (the new Arabic wording needs the same expert review as the rest).
- [x] Tests with made-up tiles: `notebooks/profile_check.py`, also in CI.

### R2 — Elevation statistics (P0, §1.2, §1.3, §2.3): done 2027-01-01
- [x] Sea masked with ESA WorldCover (independent of the elevations); land below sea level kept. Licence, scale and limits are in the README.
- [x] Cells weighted by true area on the ellipsoid, without resampling the geology.
- [x] Before/after table per class, other water limits, and the Copernicus DEM as a control: `notebooks/elev_method.py` → `notebooks/elev_method.csv`.
- [x] Data checks that stop the script, and unit tests on made-up grids (`tests/test_elevation_stats.py`, also in CI).
- [x] Statistics window, README and Arabic texts updated. The new Arabic wording needs the same expert review as the rest.
- [x] Found on the way: two strips of the terrain tiles are wrong on dry land at every zoom from 7 up (29.03°N, 36.0–37.0°E; 14.98°N, 50.05–50.4°E). Left out of the statistics and repaired in the viewer (`TERRAIN_DEFECTS` in `docs/app.js`, checked by `notebooks/terrain_defects.py` and `notebooks/profile_check.py`). Only zoom 7 was searched for such strips over the whole map, so narrower ones could remain at higher zooms.

### R3 — Independent geology for the statistics (P0, §2.1, §2.2): done 2027-01-01
- [x] The statistics use the outlines of geo2bg before any fitting. The map keeps the adjusted ones.
- [x] Independent = no outline moved in this project, neither to the terrain nor to satellite images. Class corrections are kept (no class statistic changes without them). `data/geology_source_outlines.geojson` records the earlier outline and the edits of each of the 232 changed polygons.
- [x] Sensitivity tables per class and per adjusted area, map and interpretation: `notebooks/elev_geology.py`, summary in the README. Terrain fits: negligible. Traced outlines in Oman: they matter for the Triassic only.
- [x] Found on the way: the full run of `02_geology.py` had stopped with an error since the review outlines of 2026-12-29, because of two slivers of 0.002 and 0.003 km² between redrawn polygons. Fixed; it reproduces the published geometry.
- [x] Found on the way: `AG01625`, `AG05072` and `AG05755` were redrawn but recorded as neighbours. Fixed 2027-01-02: their popups now say so.
- [ ] Optional: a control to compare source and adjusted contacts, only if it stays clear and light.

### R4 — Scientific wording (P0, §2.4): done 2027-01-02
- [x] The Jurassic note no longer says that a younger rock "should sit lower". The "downhill through time" note now names the gentle dip, erosion and the slope of the land.
- [x] README, tour, place cards, popups, stratigraphic column and About texts reviewed in both languages. Causes are named only where the literature supports them, and hedged where it is divided (Hajar uplift, Bahrain dome, Farasan). The popups needed no change.
- [x] Found on the way: the Edge of the World card called the Tuwaiq Mountain Limestone Upper Jurassic; it is Middle Jurassic (Callovian), as in the stratigraphic column.
- [ ] The changed Arabic texts need the same expert review as the rest.
- [ ] Found on the way: some polygons recorded as neighbours changed a lot because a traced outline beside them moved, and their popups do not say so (`AG03057`, `AG03097`, `AG03108` around Jabal Akhdar and Saih Hatat). Decide whether they should.

### R5 — Elevation profile (P1, §3)
- [ ] **Confirmed:** sampling is fixed at 400 points (`PROF_N`). Set the number from line length and tile resolution, with lower and upper limits.
- [ ] **Confirmed:** points are interpolated linearly in longitude and latitude, and distance is spherical (haversine). Use geodesic points and distances, and draw the same line on the map. Check 1 to 2,000 km lines against `pyproj.Geod`.
- [ ] **Confirmed:** geology is looked up only at the sample points, so narrow units can be missed and the % shares are sample counts. Intersect the line with the polygons instead (holes and multipolygons included), and tell sea from missing data.
- [ ] Show sample interval, terrain resolution and valid coverage. State that the colours are surface geology, not a cross-section.
- [ ] Export as CSV (one row per sample, with sources, version and method) and PNG or SVG. GeoJSON line optional.

### R6 — Tests, environment and code structure (P1, §4, §9)
- [ ] Python unit tests (`pytest`) on small synthetic data, JavaScript unit tests for the profile and elevation functions, and both in CI. The elevation statistics have unit tests since R2 (`tests/`); the profile has none.
- [ ] `requirements.txt` or `pyproject.toml`, tested in a clean environment. Neither exists.
- [ ] Split `docs/app.js` (1,824 lines) into ES modules, no build step, one piece at a time with the checks run after each. Do it after the R1 and R5 tests exist.
- [ ] Share repeated Python code (paths, tiles, statistics) where it removes real duplication; keep the numbered scripts as entry points.
- [ ] Check that the version and date agree in `index.html`, `CITATION.cff` and `CHANGELOG.md`.
- [ ] Data manifest: source, DOI or URL, licence, download date, CRS, scale, checksum, processing and limits for each dataset.

### R7 — Resilience and performance (P1–P3, §5)
- [ ] Measure first: load time, memory, frame rate, profile time, on desktop and phone. Claim no gain without before/after numbers.
- [ ] Messages and fallbacks for failed tiles, photos, data files, glyphs, CDN and WebGL.
- [ ] Spatial index, Web Workers, PMTiles: only if the measurements justify them. The profile lookup already rejects polygons by bounding box.

### R8 — Accessibility and Arabic (P2, §8)
Mostly done (keyboard, focus, phone layout, reduced motion, colour-blind check, Arabic interface).
- [ ] Check against WCAG 2.2 AA: contrast, touch-target size, screen-reader text for the charts, classes told apart without colour.
- [ ] Check the remaining screen sizes in the brief, tablet (768 × 1024) and 2560 × 1440 included.
- [ ] Arabic glossary with references and review status, built from `notebooks/ar_review.csv` and `notebooks/ar_sources.md`. The expert review is listed under Deferred features.

### R9 — Documentation (P1, §10)
- [ ] Methodology, validation and limitations documents; shorten the README to match. Merge the other files proposed (architecture, data sources, development, contributing, roadmap) where they would repeat each other.

### Later, if wanted (P2)
- [ ] Geological time filter linked to the legend, without giving numerical ages to mixed or uncertain units (§6.3).
- [ ] Slope and local relief per class, precomputed in Python on a projected grid, with the analysis window and resolution stated (§7).

### Owner decisions needed (the review conflicts with CLAUDE.md)
- [ ] Faults, shear zones and other structures (§6.2): faults are listed as not wanted (2026-11-05). Keep that?
- [ ] Lithology and tectonic-domain map modes (§6.1): Level 1 is the only fill scheme. geo2bg has only an age code, so both would need another source with a suitable licence.
- [ ] Zenodo archive and `PUBLICATION_OPPORTUNITIES.md` (§10.3, §10.4): decided against a DOI because the map is an educational tool (2026-12-17). Revisit?
- [ ] Autonomous run through all phases, with `AUDIT.md`, `DEVELOPMENT_PLAN.md`, `PROGRESS.md` and `FINAL_REVIEW.md` (§0, §11): conflicts with one milestone per session. Suggested instead: this list for tracking, `CHANGELOG.md` for results.

Out of scope in the review as well: an ophiolite module, mineral prospectivity, machine learning, accounts, paid services, a backend, a framework migration, political borders.

## Data and science
- [ ] Owner review of `data/geology_polygons.csv`: start from `data/geology_polygons_report.md` (2026-12-24) and its flag list. The clear fixes were applied on 2026-12-25 (two class names, 23 label overrides), then the owner's decisions (4 more labels, and AG01889 moved to Paleozoic). Nothing is open in the report; Jabal Akhdar would need a larger-scale map.
- [x] Owner check of the 39 polygons redrawn on 2026-12-29 (approved in round 2, see pull request 25).
- [x] Other islands and reefs with the same offset (2026-12-30): 66 redrawn, not the "about 20" first estimated.
- [x] Eight offshore polygons with no clear island or reef nearby removed (owner decision, 2026-12-30): `AG02339`, `AG02403`, `AG02865`, `AG02872`, `AG04760`, `AG05010`, `AG05439`, `AG05942`.
- [ ] Islands left alone because the offset is small, the land has been reclaimed, or several polygons share the island: Tiran and Sanafir, Abu Ali, Bubiyan and Warba, Bahrain main island, the Abu Dhabi sabkha islands, Musandam, Kamaran and Jabal Zuqar.
- [x] Sensitivity of the elevation stats to sampling (`notebooks/elev_sensitivity.py`; rerun 2027-01-01 with the new method). z6, z7 and z8 compared; z7 kept.
  Between zooms the class medians move by at most 1 m and the class IQRs by at most 5 m. Only Sabkha at z6 passes a flag threshold (IQR +8 m, +13.1 %).
  Single-cell min and max are not robust (the max drops by up to 272 m at z6, the surficial min is −239 m at z8), so the notes cite medians and percentiles, and a maximum only for named summits.
- [x] Observations in the Elevation statistics window (2026-12-24): rewritten in plain language, descriptive, with medians and ranges and no significance claims (neighbouring pixels are spatially autocorrelated). Keep it that way.
- [x] Colour-blind check of the eight L1 colours (2026-12-24, `notebooks/colour_blind_check.py`). The worst pair is Cretaceous / Paleogene-Neogene sedimentary, not Paleozoic / Cretaceous.
- [x] Cretaceous changed from `#6DBE45` to `#097F08` (owner decision, 2026-12-24).

## Deferred features (owner decisions in CLAUDE.md)
- [x] Arabic interface (2026-12-31): `docs/i18n.js`, `docs/ar.js`, checked by `notebooks/ar_check.py`.
- [ ] Arabic wording: review by an Arabic-speaking geologist (open questions in `notebooks/ar_sources.md`; `notebooks/ar_review.csv`: terms, longer texts and interface texts, last column for corrections).
- [x] Arabic for the longer texts (2026-12-31): tour captions, place cards, popups, statistics notes, stratigraphic column, photo captions.
- [ ] Aeromagnetic overlay.
- [ ] Mineral occurrences, in a separate Arabian Shield repo.

## Maintenance
- [ ] Refresh the OSM road extracts in `data/raw/osm/` (dated 2026-11-03). Must be done locally: Geofabrik and Overpass are blocked from the cloud environment.
- [ ] `docs/data/geology.geojson` is 7.15 MB against the 8 MB limit. Recheck the size after any overrides or a change to the simplification.
- [ ] Self-host the label glyph PBFs if `demotiles.maplibre.org` proves unreliable.
- [ ] Periodic check of the Wikimedia Commons photo links in `scripts/photos.csv`.
- [ ] Auto exaggeration: one long, uninterrupted zoom-in to z11–12 over high ground ends 0.75–0.92 of a zoom level short of what the wheel asked for (see README, 3D view). Measured with the exaggeration curve used until v1.1.0; not remeasured since.

## Repository and publishing
- [x] Repo size (2026-12-17): check-script screenshots untracked and gitignored, checkout about 60 MB smaller. History was not rewritten (owner decision), so `.git` stays about 104 MB.
- [x] CI (2026-12-26): `.github/workflows/checks.yml` runs `notebooks/view3d_check.py` and `notebooks/ui_check.py` with Playwright on each PR.
- [x] Versioning (v1.0.0, 2026-12-17): tag `v1.0.0` with a GitHub release, add `CHANGELOG.md` and `CITATION.cff`, and show the version in the About window.
  No Zenodo DOI: the map is an educational tool, not a research output (owner decision, 2026-12-17). Revisit only if it is cited in a publication.
- [x] Accessibility: keyboard navigation of the panel, windows, cards, tour and map buttons (2026-12-30), checked by `notebooks/ui_check.py`.
- [x] Accessibility: keyboard picking at the centre of the map for popups and the elevation profile; compact phone layout, upright and sideways (2026-12-30).
