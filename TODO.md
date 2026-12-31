# TODO

Status (2026-12-26): milestones M1–M5 are done. Open items, grouped by area.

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
