"""Status report on the geology polygons: what is in the table, what looks wrong, what to change.

Reads data/geology_polygons.csv, docs/data/geology.geojson and the z7 Terrarium tiles, and writes
  data/geology_polygons_report.md   the report (every number in it is computed here)
  data/geology_polygons_flags.csv   one row per flagged polygon: pid, issue, status, suggestion, link to the map
Changes nothing in the map. Corrections go into scripts/polygon_overrides.csv after owner review.
The lon/lat boxes and the expected geology in ISSUES are the reviewer's regional knowledge, not computed.

Run from the repo root: python notebooks/polygon_audit.py   (about 20 s with the tiles cached)
"""
import importlib.util
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from rasterio.features import rasterize
from rasterio.transform import from_origin

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("es", ROOT / "scripts/04_elevation_stats.py")
es = importlib.util.module_from_spec(spec)
spec.loader.exec_module(es)
SITE = "https://kevinalexandr19.github.io/arabian-geology-3d/"
PC, SURF, VOLC = "Precambrian basement (Arabian Shield)", "Neogene-Quaternary surficial deposits", "Cenozoic volcanics"

t = pd.read_csv(ROOT / "data/geology_polygons.csv", keep_default_na=False)
g = gpd.read_file(ROOT / "docs/data/geology.geojson").fillna({"level2_label": ""})
ov = pd.read_csv(ROOT / "scripts/polygon_overrides.csv", dtype=str)
total = t.area_km2.sum()

# ---- 1. Consistency of the table and the published map
m = g.merge(t, on="pid", suffixes=("", "_t"))
checks = {
    "Same polygons in the table and on the map": set(g.pid) == set(t.pid) and len(g) == len(t),
    "Every polygon ID is unique": t.pid.is_unique,
    "Class, label and source code agree between the two":
        bool((m.level1_class == m.level1_class_t).all() and (m.level2_label == m.level2_label_t).all() and (m.GLG == m.GLG_t).all()),
    "Every shape is valid and non-empty": bool(g.is_valid.all() and not g.is_empty.any()),
    "No overlaps, and shared edges match exactly": bool(shapely.coverage_is_valid(g.geometry.values)),
}

# ---- 2. Elevation under each polygon (z7, ~1.2 km cells)
es.CACHE.mkdir(parents=True, exist_ok=True)
b = g.total_bounds
(x0, y0), (x1, y1) = es.lonlat_to_tile(b[0], b[3], es.Z), es.lonlat_to_tile(b[2], b[1], es.Z)
dem = np.block([[es.get_tile(x, y) for x in range(x0, x1 + 1)] for y in range(y0, y1 + 1)])
res = 2 * es.HALF / (es.TILE * 2**es.Z)
tr = from_origin(-es.HALF + x0 * es.TILE * res, es.HALF - y0 * es.TILE * res, res, res)
rp = rasterize(((q, i + 1) for i, q in enumerate(g.to_crs(3857).geometry)), out_shape=dem.shape, transform=tr, fill=0, dtype="uint32")
z = pd.DataFrame({"i": rp[rp > 0].astype(int) - 1, "z": dem[rp > 0]}).groupby("i").z.agg(
    px="size", z_med="median", p10=lambda v: v.quantile(.1), p90=lambda v: v.quantile(.9), below=lambda v: (v < -5).mean())
z.index = g.pid.values[z.index]
t = t.merge(z, left_on="pid", right_index=True, how="left")
t["relief"] = t.p90 - t.p10

# ---- 3. Boundaries between polygons that carry the same source code
e = g.to_crs(6933)
v = e.geometry.values
i, j = shapely.STRtree(v).query(v, predicate="intersects")
i, j = i[i < j], j[i < j]
bd = shapely.boundary(v)
L = shapely.length(shapely.intersection(bd[i], bd[j])) / 1e3
same = (g.GLG.values[i] == g.GLG.values[j]) & (g.level2_label.values[i] == g.level2_label.values[j]) & (L > 0)
km_all, km_same = L.sum(), L[same].sum()
same_pc = L[same & (g.GLG.values[i] == "pC")].sum()

# ---- 4. Flags. status: FIX = the shown name is wrong or misleading; REVIEW = needs the owner's judgement
def box(a, b_, c, d):
    return (t.lon >= a) & (t.lat >= b_) & (t.lon < c) & (t.lat < d)

# Rub' al Khali sabkhas are left out: they are narrow flats between megadunes, so a 1.2 km cell also picks up the dunes.
RUB = box(50, 18, 56.5, 24)
sab = (t.level2_label == "Sabkha") & (t.px >= 3) & (t.relief > 100)
n_dune = int(((t.level2_label == "Sabkha") & (t.px >= 3) & (t.relief > 50) & RUB).sum())
ISSUES = [
    ("not-shield", "FIX", (t.level1_class == PC) & (t.lon >= 54),
     "Basement in Oman is called Arabian Shield",
     "The class is named \"Precambrian basement (Arabian Shield)\", but these polygons are in Dhofar, the Hallaniyat Islands and the Huqf area of Oman, far from the Shield.",
     "Rename the class to \"Precambrian basement\" (a naming decision; it needs no per-polygon edits)."),
    ("reef-island", "FIX", box(41.3, 16.3, 42.35, 17.2) & (t.GLG == "Qf"),
     "Farasan Islands are labelled alluvium and gravel",
     "The islands are uplifted Quaternary coral-reef limestone, as our own Farasan card says. The class (surficial, Quaternary) is acceptable; the label is not.",
     "Override the Level 2 label to \"Reef limestone\"."),
    ("salt-dome", "FIX", (t.GLG == "Cm") & (t.lon > 50),
     "Gulf salt domes are described as sandstone",
     "Sir Bani Yas and Jebel Dhanna are salt domes that brought up Ediacaran-Cambrian Hormuz evaporites and mixed rocks. The popup says \"Sandstone, minor conglomerate and siltstone\".",
     "Override the Level 2 label to \"Hormuz salt dome\", and give that label its own lithology note."),
    ("intrusive", "FIX", t.level2_label == "Cenozoic intrusives",
     "Intrusive rocks sit in a class called volcanics",
     "Granite, gabbro and dykes cooled underground, so they are not volcanic.",
     "Rename the class to \"Cenozoic igneous rocks\", or accept it as a generalization and say so in the README."),
    ("sabkha-relief", "REVIEW", sab & ~RUB,
     "Sabkhas on ground that is not flat",
     "A salt flat should be nearly level. In these polygons the middle 80% of the ground spans more than 100 m, so the outline is misplaced or the unit is something else (mud flat, wadi floor). "
     f"{n_dune} sabkhas in the Rub' al Khali also look uneven (more than 50 m), but they are not flagged: they are narrow flats between large dunes, and the 1.2 km terrain cells mix the two.",
     "Compare each with imagery or a larger-scale map; relabel \"Alluvium and gravel\" where there is no salt flat."),
    ("akhdar-core", "REVIEW", t.pid.isin(["AG03222", "AG03203", "AG03178"]),
     "The core of Jabal Akhdar is too simple",
     "The source draws three neat rings (Jurassic, Permian-Triassic, Paleozoic) and puts the Jabal Shams summit in the Paleozoic one. The summit is capped by Cretaceous limestone.",
     "Redraw from a larger-scale map of Oman. An override cannot fix it, because the outlines themselves are wrong."),
    ("masirah", "REVIEW", t.pid == "AG04320",
     "Masirah is shown as plain Cretaceous",
     "The Masirah ophiolite is older (Late Jurassic) and separate from the Semail ophiolite. It is not covered by the decision to keep Semail in the Cretaceous.",
     "Decide whether to add the label \"Masirah ophiolite\" or leave it generalized."),
    ("undivided", "REVIEW", t.GLG.isin(["Pz", "Q", "MzPz", "PzpC"]),
     "Units with a very broad age",
     "The source gives only \"Paleozoic\", \"Quaternary\", \"Mesozoic-Paleozoic\" or \"Paleozoic-Precambrian\", so the class is a best guess for the two that span eras.",
     "Check the largest ones first; the small ones do not affect the regional picture."),
    ("offshore", "REVIEW", (t.px >= 3) & (t.below > 0.5),
     "Polygons lying mostly over the sea",
     "More than half of the terrain beneath them is below -5 m, so the 1963 coastline and the terrain disagree there.",
     "Mostly small islands. Move or drop them only if they look wrong on screen."),
]
rows, blocks = [], []
for key, status, mask, title, why, todo in ISSUES:
    f = t[mask].sort_values("area_km2", ascending=False)
    assert len(f), key
    for r in f.itertuples():
        zoom = float(np.clip(13.5 - np.log2(max(r.area_km2, 1)) / 2, 7, 12))
        rows.append({"pid": r.pid, "issue": key, "status": status, "GLG": r.GLG, "level1_class": r.level1_class, "level2_label": r.level2_label,
                     "area_km2": r.area_km2, "median_elev_m": None if pd.isna(r.z_med) else round(r.z_med),
                     "relief_p90_p10_m": None if pd.isna(r.relief) else round(r.relief),
                     "suggestion": todo, "map": f"{SITE}#{zoom:.1f}/{r.lat}/{r.lon}"})
    blocks.append((key, status, title, why, todo, f))
flags = pd.DataFrame(rows)
flags.to_csv(ROOT / "data/geology_polygons_flags.csv", index=False)

# ---- 5. Report
n = lambda x: f"{x:,.0f}"
pct = lambda x: f"{100 * x / total:.1f}%"
A = lambda k: t.area_km2[k].sum()
c = t.groupby("level1_class").agg(n=("pid", "size"), a=("area_km2", "sum")).sort_values("a", ascending=False)
codes = t.groupby(["level1_class", "GLG"]).area_km2.sum()
link = lambda r: f"[{r.pid}]({flags[flags.pid == r.pid]['map'].iloc[0]})"
small = t.area_km2 < 10
big = t.sort_values("area_km2", ascending=False).iloc[0]
hajar_k = (t.GLG == "K") & box(55.5, 22, 60, 26.6)
broad = t.GLG.isin(["pC", "T"])
out = [f"""# Status of the geology polygons

Written by `notebooks/polygon_audit.py`; rerun it after any change. Nothing on the map was changed.

## In short

- **The table is sound; the geology in it is unreviewed.** All {n(len(t))} polygons get their class from the source code alone, and {n(len(ov))} corrections have been applied so far.
- **{flags.pid.nunique()} polygons are flagged** ({n(A(t.pid.isin(flags.pid)))} km², {pct(A(t.pid.isin(flags.pid)))} of the mapped area): {flags[flags.status == 'FIX'].pid.nunique()} with a name that is wrong or misleading, and {flags[flags.status == 'REVIEW'].pid.nunique()} that need your judgement. {len(set(flags[flags.status == 'FIX'].pid) & set(flags[flags.status == 'REVIEW'].pid))} are in both groups.
- **The biggest limit is detail, not error.** Two source codes, `pC` (Precambrian) and `T` ("Tertiary"), cover {pct(A(broad))} of the map with no subdivision.

## What is in there

{n(len(t))} polygons, {n(total)} km².

| Class | Polygons | Area (km²) | Share | Source codes, largest first |
|---|---:|---:|---:|---|"""]
for k, r in c.iterrows():
    out.append(f"| {k} | {n(r.n)} | {n(r.a)} | {pct(r.a)} | {', '.join(codes[k].sort_values(ascending=False).index)} |")
out.append(f"""
Size is very uneven. The largest polygon, {big.pid} ({big.level2_label.lower()}), covers {n(big.area_km2)} km² ({pct(big.area_km2)}). Half of all polygons are smaller than {t.area_km2.median():.0f} km², and the {n(small.sum())} below 10 km² add up to only {pct(A(small))} of the area.

Checks on the data itself:
""")
out += [f"- {'Pass' if ok else '**FAIL**'}: {k}" for k, ok in checks.items()]
out.append("\n## What is wrong or doubtful\n\nThe expected geology below is general regional knowledge, not taken from a second map. Confirm it before applying a correction. Polygon links open the live map at that spot.\n")
for q, (key, status, title, why, todo, f) in enumerate(blocks, 1):
    top = ", ".join(f"{link(r)} ({r.area_km2:,.0f} km²" + (f", {r.relief:,.0f} m relief" if key == "sabkha-relief" else "") + ")" for r in f.head(5).itertuples())
    out.append(f"### {q}. {title}\n\n**{'Fix' if status == 'FIX' else 'Review'}** · {len(f)} polygon{'s' if len(f) > 1 else ''}, {n(f.area_km2.sum())} km²\n\n{why}\n\n"
               f"*Suggested:* {todo}\n\n{'Largest: ' if len(f) > 5 else ''}{top}\n")
out.append(f"""## Limits that no correction can fix

- **The Shield is one colour.** All {n((t.GLG == 'pC').sum())} `pC` polygons ({n(A(t.GLG == 'pC'))} km²) have the same code: granite, gneiss, volcanic belts and ophiolites are not told apart. The source notes say this was deliberate.
- **Many boundary lines separate identical units.** {n(km_same)} km of the {n(km_all)} km of shared boundary ({100 * km_same / km_all:.0f}%) divide two polygons with the same code and label, {n(same_pc)} km of it inside `pC`. These are leftovers from units the source merged. The viewer draws them from zoom 8, where they look like real contacts.
- **"Tertiary" is not divided.** `T` covers {n(A(t.GLG == 'T'))} km², so Paleocene limestone and Pliocene sandstone share a colour.
- **The Hajar Cretaceous mixes ocean floor and shelf rocks.** {n(A(hajar_k))} km² of `K` there include the Semail ophiolite and Hawasina. This is your decision of 2026-11-04 and is listed only for completeness.
- **Popup lithology is written per code, not per place.** The `J` and `T` notes name Saudi formations, and they also appear on polygons in Yemen and Oman.

## What to change, in order

1. **Rename two classes**, if you agree: "Precambrian basement" and "Cenozoic igneous rocks". This fixes {flags[flags.issue.isin(['not-shield', 'intrusive'])].pid.nunique()} polygons without touching any of them.
2. **Add label overrides** for the Farasan Islands and the Gulf salt domes ({flags[flags.issue.isin(['reef-island', 'salt-dome'])].pid.nunique()} polygons), with a lithology note for each new label.
3. **Hide boundaries between identical units** in the viewer.
4. **Check the {flags[flags.issue == 'sabkha-relief'].pid.nunique()} uneven sabkhas** against imagery.
5. **Decide on Jabal Akhdar and Masirah.** Jabal Akhdar needs new outlines from a larger-scale map.

The full list, one row per flagged polygon with a map link, is in [`geology_polygons_flags.csv`](geology_polygons_flags.csv).
""")
(ROOT / "data/geology_polygons_report.md").write_text("\n".join(out), encoding="utf-8")
print("\n".join(f"{'PASS' if ok else 'FAIL'} {k}" for k, ok in checks.items()))
print(flags.groupby(["status", "issue"]).agg(n=("pid", "size"), km2=("area_km2", "sum")).round(0).to_string())
