# TODO

Status (2027-01-01): milestones M1–M5 are done. Open items, grouped by area; the external review comes first.

## External review (ChatGPT Astra 6.3, received 2027-01-01)
Condensed from the review brief; § numbers are its sections. Its claims were checked against the code by reading it, not by running the app.
Tags: **confirmed** = the problem is in the current code; **to check** = not verified yet; no tag = a proposal.
One package (R1, R2, …) per session, in this order. R1–R4 come before any new feature.

### R1 — Missing elevations in the profile (P0, §1.1)
- [ ] **Confirmed:** `runProfile()` in `docs/app.js` uses `hs[i] ?? 0`, so a failed terrain tile is drawn as 0 m. Keep `null`, draw a gap, and leave those samples out of the min/max.
- [ ] **Confirmed:** `getTile()` caches a failed tile as `null`, so it is not fetched again while it stays in the cache. Drop failures from the cache and retry a limited number of times.
- [ ] Show the share of valid samples, a warning with a Retry button when it is incomplete, and a clear message when no terrain loads (English and Arabic).
- [ ] Tests: all tiles, some, none, intermittent failures, true 0 m, true negative elevations, several lines drawn quickly. (A newer line already cancels an older one in `runProfile()`; the test should keep it so.)

### R2 — Elevation statistics (P0, §1.2, §1.3, §2.3)
- [ ] **Confirmed:** 3,877 of 2,207,081 classified pixels (0.176 %) are below 0 m, 2,809 of them in the surficial class, whose minimum is −3,740 m (`docs/data/elev_stats.json`). Mask the sea with an independent land-water dataset, documented with licence, scale and limits. Keep real land below sea level: do not drop or zero all negatives.
- [ ] **Confirmed:** pixels are unweighted on the EPSG:3857 grid (documented in the README as ignored). Weight by true cell area (cos² lat) without resampling the geology, for means, quantiles, standard deviations and area shares. Test on synthetic grids with known answers.
- [ ] Before/after table per class: min, p10, median, mean, p90, max, SD, valid and excluded pixels, % excluded, valid area in km²; weighted against unweighted.
- [ ] Data checks with clear messages: raster alignment and pixel centres, CRS and axis order, duplicate or missing pids, area conservation. (`02_geology.py` already checks validity, coverage, gaps and the pid set.)
- [ ] Update the notes and the "How to read this" and footer texts in the statistics window, the README and `docs/ar.js`.

### R3 — Independent geology for the statistics (P0, §2.1, §2.2)
- [ ] **Confirmed:** `04_elevation_stats.py` reads the published `geology.geojson`, which includes contacts moved to the foot of the slope in the terrain. Comparing that geology with elevation is partly circular. Compute the main statistics from geology not fitted to terrain, and keep the adjusted version for display.
- [ ] Decide what counts as independent. `--no-adjust` skips the contact moves, the redrawn ridges and the review outlines, but still includes class and label overrides and removed polygons. Separate the satellite-traced outlines from the terrain-fitted ones, and record the history of each changed polygon.
- [ ] Sensitivity table per class, and per adjusted area where possible: area and symmetric difference, polygons changed, change in median, percentiles, mean and SD, distribution difference; with maps and a short interpretation. Publish the result even if the effect is negligible.
- [ ] Optional: a control to compare source and adjusted contacts, only if it stays clear and light.

### R4 — Scientific wording (P0, §2.4)
- [ ] **Confirmed:** the Jurassic note in the statistics window says it "is younger than the Triassic, so it should sit lower". Age alone does not set elevation. Reword it, and check the "walk downhill through time" note for the same implication.
- [ ] Review the README, tour, popups, stratigraphic column and About texts in both languages: separate description from cause, and name uplift, erosion, rock resistance, structure, map generalization and terrain resolution as factors.

### R5 — Elevation profile (P1, §3)
- [ ] **Confirmed:** sampling is fixed at 400 points (`PROF_N`). Set the number from line length and tile resolution, with lower and upper limits.
- [ ] **Confirmed:** points are interpolated linearly in longitude and latitude, and distance is spherical (haversine). Use geodesic points and distances, and draw the same line on the map. Check 1 to 2,000 km lines against `pyproj.Geod`.
- [ ] **Confirmed:** geology is looked up only at the sample points, so narrow units can be missed and the % shares are sample counts. Intersect the line with the polygons instead (holes and multipolygons included), and tell sea from missing data.
- [ ] Show sample interval, terrain resolution and valid coverage. State that the colours are surface geology, not a cross-section.
- [ ] Export as CSV (one row per sample, with sources, version and method) and PNG or SVG. GeoJSON line optional.

### R6 — Tests, environment and code structure (P1, §4, §9)
- [ ] Python unit tests (`pytest`) on small synthetic data, JavaScript unit tests for the profile and elevation functions, and both in CI. No unit tests exist today; CI runs the Playwright checks only. `pytest` is a new development dependency.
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
- [x] Sensitivity of the elevation stats to sampling (2026-12-17, `notebooks/elev_sensitivity.py`). z6, z7 and z8 compared; z7 kept.
  Across all eight L1 classes and the Harrats and Sabkha labels, the median moves by at most 13 m (Harrats (Quaternary), z6) and the IQR by at most 14 m (Jurassic, z6).
  Only Sabkha at z6 passes a flag threshold (IQR +9 m, +13.8 % of 65 m); at z8 no median moves by more than 7 m and no IQR by more than 1 m. The observation notes hold at z6 and z8.
  Single-pixel min and max are not robust (the max drops by up to 287 m at z6; a 6,803 m spike in the surficial class at z8), so the notes cite medians and percentiles.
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
