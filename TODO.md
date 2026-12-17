# TODO

Status (2026-12-16): milestones M1–M5 are done. Open items, grouped by area.

## Data and science
- [ ] Owner review of `data/geology_polygons.csv`. `scripts/polygon_overrides.csv` has only its header row, so no per-polygon corrections have been applied yet.
- [ ] Sensitivity of the elevation stats to sampling. `04_elevation_stats.py` samples Terrarium at z7 (about 1 km pixels). Rerun at z6 and z8 and compare the median and IQR per class. Narrow units (harrat flows, escarpment strips) are the likeliest to be under-sampled.
- [ ] Keep the observations in the Elevation statistics window descriptive: give effect sizes (median and IQR differences between classes) and no significance claims, because neighbouring pixels are spatially autocorrelated.
- [ ] Colour-blind check of the eight L1 colours. Paleozoic `#9DBF95` and Cretaceous `#6DBE45` may be confused under deuteranopia.

## Deferred features (owner decisions in CLAUDE.md)
- [ ] Arabic UI (Arabic city names are already in `scripts/cities.csv`).
- [ ] Aeromagnetic overlay.
- [ ] Mineral occurrences, in a separate Arabian Shield repo.

## Maintenance
- [ ] Refresh the OSM road extracts in `data/raw/osm/` (dated 2026-11-03). Must be done locally: Geofabrik and Overpass are blocked from the cloud environment.
- [ ] `docs/data/geology.geojson` is 7.0 MB against the 8 MB limit. Recheck the size after any overrides or a change to the simplification.
- [ ] Self-host the label glyph PBFs if `demotiles.maplibre.org` proves unreliable.
- [ ] Periodic check of the Wikimedia Commons photo links in `scripts/photos.csv`.
- [ ] Auto exaggeration: one long, uninterrupted zoom-in to z11–12 over high ground ends 0.75–0.92 of a zoom level short of what the wheel asked for (see README, 3D view).

## Repository and publishing
- [x] Repo size (2026-12-17): check-script screenshots untracked and gitignored, checkout about 60 MB smaller. History was not rewritten (owner decision), so `.git` stays about 104 MB.
- [ ] CI: a GitHub Action that runs `notebooks/view3d_check.py` and `notebooks/ui_check.py` with Playwright on each PR.
- [x] Versioning (v1.0.0, 2026-12-17): tag `v1.0.0` with a GitHub release, add `CHANGELOG.md` and `CITATION.cff`, and show the version in the About window.
  No Zenodo DOI: the map is an educational tool, not a research output (owner decision, 2026-12-17). Revisit only if it is cited in a publication.
- [ ] Accessibility: keyboard navigation of the panel and the windows.
