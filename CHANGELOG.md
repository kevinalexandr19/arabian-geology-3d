# Changelog

Versions follow [semantic versioning](https://semver.org/): major for a change in the geology classification or the map extent, minor for new features, patch for fixes.

## [Unreleased]

Elevation statistics, corrected (the eight classes and the geology are unchanged):

- Coastal cells that mix in the sea floor are left out, using ESA WorldCover as an independent water mask. Land below sea level stays in. The lowest value of the surficial deposits is now −43 m instead of −3,740 m.
- Each cell counts by its true ground area. Class medians change by up to 11 m (Cenozoic igneous rocks, 1,053 → 1,064 m); the largest change is the 90th percentile of the same class (1,834 → 1,962 m). The order of the classes is unchanged.
- Two short rows of wrong values in the terrain tiles are left out.
- The same two strips are repaired on the map. They stood out as a dark wall with false peaks in north-west Saudi Arabia (29.03°N, 36–37°E) and on the Hadramawt coast (14.98°N, 50.05–50.4°E), and also gave wrong heights in the cursor readout and the elevation profile. Heights there are now interpolated across about 250–350 m.
- The statistics use the source outlines of geo2bg, not those later moved to fit the terrain or satellite images, which would make the comparison partly circular. The terrain-fitted outlines turn out to have almost no effect (class medians unchanged, other statistics within 4 m apart from single-cell extremes). The outlines of Jabal Akhdar and Saih Hatat, traced on satellite images, do affect the Triassic: its 90th percentile is now 794 m instead of 902 m. The map itself is unchanged. See `notebooks/elev_geology.py`.
- The table of values shows the area of each class instead of the number of pixels.
- `notebooks/elev_method.py` compares the methods and uses the Copernicus DEM as a control: class medians agree within 1 m. First unit tests, in `tests/`, also run in CI.

Scientific wording, English and Arabic:

- Texts no longer suggest that the age or type of a rock alone sets its height. The statistics notes, tour captions, place cards, stratigraphic column, introduction and About window separate what the map shows from why, and name uplift, erosion, rock resistance and structure.
- Corrected: the Tuwaiq Mountain Limestone at the Edge of the World is Middle Jurassic, not Upper Jurassic; the uplift of the Hajar Mountains is dated mainly from the late Eocene onward, not to the Neogene.
- The popups of `AG01625`, `AG05072` and `AG05755` now say that their outlines were redrawn.

Elevation profile, fixed:

- Where a terrain tile failed to load, the profile was drawn at 0 m. It now leaves a gap, keeps those points out of the height range, and shows how much of the line has data, with a Retry button.
- A failed tile is tried three times and is no longer remembered as missing, which also helps the cursor readout.
- If no terrain or no geology loads, the window says so instead of staying on "Sampling".

Arabic interface (wording checked against Arabic sources, see `notebooks/ar_sources.md`; not yet reviewed by an Arabic-speaking geologist):

- A language button (العربية / English) in the panel, or beside Legend and Explore on phones. The choice is remembered; `?lang=ar` opens the site in Arabic.
- Arabic panel, legend, windows, map buttons, tour and place titles, and names on the map. The page is mirrored; the map, the charts and the elevation profile are not. Digits stay Western.
- Arabic tour captions, place cards, popups, photo captions, statistics notes and stratigraphic column (the column is mirrored too). Only citations, author and licence names, and the source codes stay in English.

## [1.3.0] — 2026-12-31

The viewer can be used with the keyboard alone, and on phones the map keeps most of the screen.

Keyboard and screen readers:

- With the focus on the map, a crosshair marks its centre and Enter shows what is there: a polygon popup, a place card or a plate boundary. With the profile tool open, Enter sets the start and end points, and the arrow keys read the finished chart.
- "Skip to the map" is the first tab stop, and a Keyboard shortcuts window lists the keys.
- Tour stops and profile results are announced to screen readers.
- With the system's "reduce motion" setting, the camera jumps to a place instead of flying. Orbit still turns, because it only starts on request.
- Cards (tour stops, geosites, capitals, volcanoes) take the focus when opened from a button. Esc closes them and returns the focus to that button; on a phone, where that button is in the folded panel, to the button that opened the panel.
- Tab stays inside an open window (elevation statistics, stratigraphic column, about). The profile window does not hold the focus.
- Esc closes one thing at a time, the topmost first.
- On a phone, the folded side panel no longer takes the focus.
- The focus is no longer lost when a pressed button disappears or is disabled (Take the tour, Stop, Prev / Next at the ends, Home, New line, ×).
- One visible focus ring for every control. The Profile button and the open list entry report their state to screen readers, and the 2D / 3D button names the view it switches to.

Phones:

- Cards show the title, two lines and the buttons; **Details** unfolds the photo and the full text. They take 13–22% of the screen instead of 18–42%.
- The panel takes half the screen instead of 62%, keeps its × in view and opens one section at a time. A second button, **Explore**, opens it at the tour and the places.
- Windows take 72% of the screen instead of 91–93%, with the map visible above. Their explanations are folded under "How to read this", and the × stays in reach while scrolling (on desktop too).
- The stratigraphic column is redrawn for narrow screens, at a readable text size.
- A phone held sideways gets the phone layout, with the panel and cards on the left. Before, cards ran off the screen and covered the map buttons.
- Larger map buttons and close buttons.

Fixed:

- A wheel zoom just as one orbit leg passed into the next was lost and the orbit went on, mostly on slow machines. The wheel now always stops the orbit.

`notebooks/ui_check.py` checks all this, including the share of the screen, at two upright phone sizes and sideways.

## [1.2.1] — 2026-12-30

Island positions corrected. The eight classes and the map extent are unchanged.

- 66 more islands and reefs moved onto their real position, including the main Farasan islands, Failaka, Hawar, Dalma, Perim and Al Hallaniyah. Classes, labels and polygon IDs are unchanged.
- Eight offshore polygons removed, because no island or reef clearly matches them: `AG02339`, `AG02403`, `AG02865`, `AG02872`, `AG04760`, `AG05010`, `AG05439`, `AG05942`.
- Elevation statistics recomputed for the new outlines.

## [1.2.0] — 2026-12-30

Polygon outlines corrected after the owner's review. A minor release, like v1.1.0: the eight classes and the map extent are unchanged.

- Jebel Hafeet (`AG02883`) now sits on its ridge. geo2bg maps it a few kilometres to the northwest; the outline is redrawn along the foot of the slope in the terrain data.
- Four more small ridges had the same problem and are redrawn the same way: `AG03597` (Oman), `AG02575` (UAE), `AG03994` (east of Jeddah) and `AG05848` (Yemen).
- 39 polygons redrawn after the owner's review, from elevation data and satellite images (`scripts/polygon_shapes.geojson`): small islands now sit on the real islands, five coastal strips in southern Oman and eastern Yemen are back on the shore, and valley floors, hills and two sabkhas follow the terrain. Their neighbours were adjusted to match.
- Jabal Akhdar and Saih Hatat (Oman) are redrawn as approximate outlines, so the Jabal Shams summit is now Cretaceous and the Ghubrah bowl is Paleozoic. Popups say how each outline was made.
- `AG02379` (Red Sea) removed: there is only open water, with no island or reef nearby.
- Elevation statistics recomputed for the new outlines.
- Map points corrected: Umm Jirsan (was 17 km off), Jabal Al-Qarah (7 km), Jabal Qidr, Jebel ad Dukhan, Farasan Islands (was in the sea) and the Jabal Shams flag of the tour.
- Geosite records use the current class names, and Jebel Hafeet's record now gives the Paleogene-Neogene class.
- Polygon popups are shorter: class, label, age and rock type. The polygon ID, source code, formation names and source are under "Details".

## [1.1.1] — 2026-12-27

- On a phone, picking a capital, geosite or volcano now shows it in the middle of the map below its card. Before, it ended close to the card's lower edge or behind it.
- On a phone, tour stops keep their flags and labels on screen below the caption; stops framed for a wide screen are shown from slightly further out.
- Fixed on phone and desktop: flights to a place or tour stop aimed at the ground level of the previous view, so close-up geosites such as Wabar ended low or off the screen.
- Mountains are less pointy close in: the automatic vertical exaggeration now falls faster as you zoom in (4× instead of 5.7× at zoom 8, 1.5× instead of 2.7× at zoom 10). It is still 16× for the whole peninsula, and the slider still sets any factor.
- The pull-request checks now give reliable results on slow machines without a GPU.

## [1.1.0] — 2026-12-26

Polygon corrections, two class renames and a clearer legend. Numbered as a minor release (owner decision): the eight-class scheme and the map extent are unchanged.

- Polygon fixes from the audit: class "Precambrian basement (Arabian Shield)" renamed "Precambrian basement", class "Cenozoic volcanics" renamed "Cenozoic igneous rocks"; 21 Farasan polygons relabelled "Reef limestone" and 2 Gulf polygons "Hormuz salt dome", with their own popup notes. No polygon changed shape.
- Polygon decisions: Masirah labelled "Masirah ophiolite" (colour unchanged); two sabkhas near AlUla relabelled "Alluvium and gravel"; AG00825 near Sakakah labelled "Devonian and Cretaceous sandstone". Jabal Akhdar, the other broad-age units and the offshore polygons stay as they are. AG01889 near AlUla, mapped as sabkha but hilly on imagery, moved to Paleozoic ("Cambrian-Ordovician").
- Boundary lines are drawn only between different units (new file `docs/data/contacts.geojson`, loaded when zooming in).
- Legend: one line per class, without the source codes (they stay in the popups); All on / All off moved beside the section title.
- Cretaceous is now a darker green (`#097F08`, was `#6DBE45`), so readers with red-green colour blindness can tell it from the Paleogene-Neogene orange. Icons and link preview redrawn to match.
- Stratigraphic column: white period labels on the Cretaceous and Triassic blocks.
- Elevation statistics window rewritten in plain language.
- Fixed: the window credited the highest Cretaceous ground (3,055 m) to the Semail and Hawasina nappes of the Hajar Mountains. It is in the Yemen highlands; the Hajar maximum is 2,662 m. The high Jurassic 90th percentile was credited mainly to the Tuwaiq escarpment, but it comes largely from Yemen.
- `elev_stats.json` has a `regional` block that splits four units by area. The existing values are unchanged.
- The interface and 3D-view checks run on every pull request (`.github/workflows/checks.yml`).
- New checks: `notebooks/colour_blind_check.py` and `notebooks/polygon_audit.py` (report in `data/geology_polygons_report.md`).

## [1.0.0] — 2026-12-17

First tagged release. It covers all the work from 2026-11-04 to 2026-12-17.

### Data
- Geology from USGS OFR 97-470B (geo2bg), clipped to the seven Arabian Peninsula states (GCC + Yemen), with Socotra removed and no borders drawn.
- Eight Level 1 classes with ICS names, optional Level 2 labels, and stable polygon IDs (`pid`) with a per-polygon override table.
- Topology-preserving simplification without dissolve; mountain-front bedrock/alluvium contacts adjusted to the terrain.
- Curated cities (regional English names, Arabic names stored), OpenStreetMap main roads (Geofabrik extracts of 2026-11-03).

### Viewer
- MapLibre 3D terrain (AWS Terrain Tiles) with scale-aware vertical exaggeration (16× regional to 1.5× at zoom 11.5), the factor always shown; four-light hillshade, sky, 2D/3D and Orbit.
- Geology draped on the terrain with opacity control, a legend with class toggles, and popups showing pid, class, label, GLG code, age, lithology and source.
- Guided tour of eleven stops with captions, flags, outlines and escarpment traces; Prev/Next.
- Explore: geoheritage sites and geoparks, capitals, and Holocene volcanoes drawn as their lava fields, with photos and credits.
- Elevation statistics per class (box plots, table, observations), a stratigraphic column, an elevation profile tool, sea-floor depth shading and plate boundaries (Bird 2003).
- Phone layout and an About window showing the version.

### Project
- README with rebuild steps, sources and licences; published on GitHub Pages from `/docs`.
- `TODO.md` with open items; `CITATION.cff`.

[1.3.0]: https://github.com/kevinalexandr19/arabian-geology-3d/releases/tag/v1.3.0
[1.2.1]: https://github.com/kevinalexandr19/arabian-geology-3d/releases/tag/v1.2.1
[1.2.0]: https://github.com/kevinalexandr19/arabian-geology-3d/releases/tag/v1.2.0
[1.1.1]: https://github.com/kevinalexandr19/arabian-geology-3d/releases/tag/v1.1.1
[1.1.0]: https://github.com/kevinalexandr19/arabian-geology-3d/releases/tag/v1.1.0
[1.0.0]: https://github.com/kevinalexandr19/arabian-geology-3d/releases/tag/v1.0.0
