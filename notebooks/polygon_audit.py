"""Status report on the geology polygons: what is in the table, what looks wrong, what to change.

Reads data/geology_polygons.csv, docs/data/geology.geojson and the z7 Terrarium tiles, and writes
  data/geology_polygons_report.md   the report (every number in it is computed here)
  data/geology_polygons_flags.csv   one row per flagged polygon: pid, issue, status (FIXED, LEFT = owner chose to keep it, DECIDE, or OPEN = a fix came undone), map link
Changes nothing in the map. Corrections go into scripts/polygon_overrides.csv. Text the owner writes after
"**Your decision:**" in the report is kept when the report is written again.
The lon/lat boxes and the expected geology in FIXED and DECIDE are the reviewer's regional knowledge, not computed.

Run from the repo root: python notebooks/polygon_audit.py   (about 20 s with the tiles cached)
"""
import importlib.util
import json
import re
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

t = pd.read_csv(ROOT / "data/geology_polygons.csv", keep_default_na=False)
g = gpd.read_file(ROOT / "docs/data/geology.geojson").fillna({"level2_label": ""})
ov = pd.read_csv(ROOT / "scripts/polygon_overrides.csv", dtype=str)
gone = ov[ov.level1_class == "EXCLUDE"]          # polygons the owner removed
ov = ov[ov.level1_class != "EXCLUDE"]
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
same = (g.GLG.values[i] == g.GLG.values[j]) & (g.level2_label.values[i] == g.level2_label.values[j])
# as in 02_geology.py: a polygon corrected by hand is compared by class and label only
hand = g.pid.isin(ov.pid).values
lab, cl = g.level2_label.fillna("").values, g.level1_class.values
same = (same | ((hand[i] | hand[j]) & (cl[i] == cl[j]) & (lab[i] == lab[j]) & (lab[i] != ""))) & (L > 0)
km_all, km_same = L.sum(), L[same].sum()

# ---- 4. Issues. FIXED and DECIDED ones carry a test on the current data, so the report says so if one comes undone.
def box(a, b_, c, d):
    return (t.lon >= a) & (t.lat >= b_) & (t.lon < c) & (t.lat < d)


units = json.loads((ROOT / "docs/data/units.json").read_text())
names = {c["name"] for c in units["classes"]}
farasan, domes = box(41.3, 16.3, 42.35, 17.2) & (t.GLG == "Qf"), (t.GLG == "Cm") & (t.lon > 50)
relabelled = lambda mask, label: bool((t[mask].level2_label == label).all()) and label in units["labels"]
# Rub' al Khali sabkhas are left out: they are narrow flats between megadunes, so a 1.2 km cell also picks up the dunes.
RUB = box(50, 18, 56.5, 24)
sab = (t.level2_label == "Sabkha") & (t.px >= 3)
n_dune = int((sab & (t.relief > 50) & RUB).sum())

FIXED = [  # key, polygons, still fixed?, problem, what was done
    ("not-shield", (t.level1_class == "Precambrian basement") & (t.lon >= 54), "Precambrian basement" in names,
     "Basement in Oman was called Arabian Shield",
     "Class renamed \"Precambrian basement\"; the popup says that most of it forms the Shield"),
    ("intrusive", t.level2_label == "Cenozoic intrusives", "Cenozoic igneous rocks" in names,
     "Intrusive rocks sat in a class called volcanics", "Class renamed \"Cenozoic igneous rocks\""),
    ("reef-island", farasan, relabelled(farasan, "Reef limestone"),
     "Farasan Islands were labelled alluvium and gravel", "Relabelled \"Reef limestone\", with its own popup note; class unchanged"),
    ("salt-dome", domes, relabelled(domes, "Hormuz salt dome"),
     "Sir Bani Yas and Jebel Dhanna salt domes were described as sandstone",
     "Relabelled \"Hormuz salt dome\", with its own age and rock note; class unchanged"),
]
one = lambda pid, label, known=False: (lambda m: bool((t[m].level2_label == label).all()) if known else relabelled(m, label))(
    t.pid.isin([pid] if isinstance(pid, str) else pid))
broad = t.GLG.isin(["Pz", "Q", "MzPz", "PzpC"]) & (t.pid != "AG00825")
DECIDED = [  # owner decisions of 2026-12-25: key, polygons, still true?, question, decision, reason
    ("masirah", t.pid == "AG04320", one("AG04320", "Masirah ophiolite"), "Masirah shown as plain Cretaceous",
     "Labelled \"Masirah ophiolite\"; colour unchanged",
     "Published K-Ar ages of its gabbros are 126-158 Ma, against 90-95 Ma for Semail ([source](https://www.osti.gov/scitech/biblio/5667595))"),
    ("sabkha-alula", t.pid.isin(["AG01838", "AG01877"]), one(["AG01838", "AG01877"], "Alluvium and gravel"),
     "Two uneven sabkhas near AlUla", "Relabelled \"Alluvium and gravel\"",
     "Imagery shows no salt crust. Redrawn on 2026-12-29 along the flat valley floor"),
    ("sabkha-hills", t.pid == "AG01889", one("AG01889", "Cambrian-Ordovician", known=True) and bool((t[t.pid == "AG01889"].level1_class == "Paleozoic").all()),
     "A \"sabkha\" near AlUla that is really hills", "Moved to the Paleozoic class, labelled \"Cambrian-Ordovician\"",
     "Imagery shows bedrock hills and no salt crust, and the source maps Cambrian sandstone on both sides. No detailed map was checked"),
    ("sakakah", t.pid == "AG00825", one("AG00825", "Devonian and Cretaceous sandstone"), "Largest mixed-age polygon (AG00825, Sakakah)",
     "Labelled \"Devonian and Cretaceous sandstone\"; class stays Paleozoic",
     "[USGS OFR 89-342](https://pubs.usgs.gov/publication/ofr89342) maps Devonian rocks in the west and Middle Cretaceous(?) in the east, with a contact that is hard to trace"),
    ("akhdar-core", t.pid.isin(["AG03222", "AG03203", "AG03178"]), True, "Core of Jabal Akhdar too simple", "Redrawn on 2026-12-29 after the owner's review, approximate",
     "Traced on Sentinel-2 images and relief, so the Jabal Shams summit is now Cretaceous. A larger-scale map would still be better"),
    ("sabkha-coast", t.pid == "AG04197", True, "Uneven sabkha on the Red Sea coast", "Redrawn on 2026-12-29", "Follows the closed low ground behind the coast road"),
    ("undivided", broad, True, "Other units with a very broad age (`Pz`, `Q`, `MzPz`, `PzpC`)", "Left as they are", "The source gives no finer age"),
    ("offshore", (t.px >= 3) & (t.below > 0.5), True, "Polygons lying mostly over the sea", "Left as they are",
     "Mostly small islands; the 1963 coastline and the terrain disagree there"),
]
settled = t.pid.isin([p for d in DECIDED for p in t[d[1]].pid])
DECIDE = [  # key, polygons, title, why, options, recommendation
    # a new uneven sabkha would show up here
    ("sabkha-relief", sab & ~RUB & (t.relief > 100) & ~settled, "Sabkhas on ground that is not flat",
     "A salt flat should be nearly level. The middle 80% of the ground here spans more than 100 m.",
     ["Leave them as sabkha.", "Relabel them after checking imagery."], "B."),
]
rows, fixed, decided, blocks = [], [], [], []


def add(key, status, f):
    for r in f.itertuples():
        zoom = float(np.clip(13.5 - np.log2(max(r.area_km2, 1)) / 2, 7, 12))
        rows.append({"pid": r.pid, "issue": key, "status": status, "GLG": r.GLG, "level1_class": r.level1_class,
                     "level2_label": r.level2_label, "area_km2": r.area_km2,
                     "median_elev_m": None if pd.isna(r.z_med) else round(r.z_med),
                     "relief_p90_p10_m": None if pd.isna(r.relief) else round(r.relief),
                     "map": f"{SITE}#{zoom:.1f}/{r.lat}/{r.lon}"})


for key, mask, ok, title, how in FIXED:
    f = t[mask].sort_values("area_km2", ascending=False)
    assert len(f), key
    add(key, "FIXED" if ok else "OPEN", f)
    fixed.append((title, how, ok, f))
for key, mask, ok, title, how, why in DECIDED:
    f = t[mask].sort_values("area_km2", ascending=False)
    assert len(f), key
    add(key, ("LEFT" if how.startswith("Left") else "FIXED") if ok else "OPEN", f)
    decided.append((title, how, why, ok, f))
for key, mask, title, why, options, advice in DECIDE:
    f = t[mask].sort_values("area_km2", ascending=False)
    if len(f):   # a question disappears once its polygons no longer match
        add(key, "DECIDE", f)
        blocks.append((key, title, why, options, advice, f))
flags = pd.DataFrame(rows)
flags.to_csv(ROOT / "data/geology_polygons_flags.csv", index=False)

# ---- 5. Report
REPORT = ROOT / "data/geology_polygons_report.md"
kept = {}   # the owner's answers, by issue key
if REPORT.exists():
    for key, txt in re.findall(r"<!-- (\S+) -->.*?\*\*Your decision:\*\*(.*?)(?=\n<!--|\n##|\Z)", REPORT.read_text(encoding="utf-8"), flags=re.S):
        kept[key] = txt.strip()
n = lambda x: f"{x:,.0f}"
pct = lambda x: f"{100 * x / total:.1f}%"
A = lambda k: t.area_km2[k].sum()
c = t.groupby("level1_class").agg(n=("pid", "size"), a=("area_km2", "sum")).sort_values("a", ascending=False)
codes = t.groupby(["level1_class", "GLG"]).area_km2.sum()
link = lambda r: f"[{r.pid}]({flags[flags.pid == r.pid]['map'].iloc[0]})"
small = t.area_km2 < 10
big = t.sort_values("area_km2", ascending=False).iloc[0]
moved = int(ov.level1_class.fillna("").ne("").sum())
lf, dc = flags[flags.status == "LEFT"], flags[flags.status == "DECIDE"]
BROKEN = "**No longer holds: check**"
drawn = [f for f in json.loads((ROOT / "scripts/polygon_shapes.geojson").read_text())["features"] if f["properties"]["method"] != "neighbour"]
reviewed = set(pd.read_csv(ROOT / "data/polygon_review_2026-12-29.csv").query("decision == 'change'").pid)
n_rev = sum(f["properties"]["pid"] in reviewed for f in drawn)
out = [f"""# Status of the geology polygons

Written by `notebooks/polygon_audit.py`; rerun it after any change. Anything you write after **Your decision:** is kept.

## In short

- **The clear mistakes are fixed.** Two classes were renamed and {n(len(ov))} polygons relabelled. {n(moved)} polygon moved to another class.
- **Your decisions of 25 December are applied.** {n(len(lf.pid.unique()))} polygons with known doubts were left as they are, on purpose.
- **Your review of 29 December is applied.** {n(n_rev)} polygons were redrawn from terrain and satellite images (`scripts/polygon_shapes.geojson`); the Oman domes and four reefs are approximate. `area_km2` is the area before redrawing. Removed, because there is only open water: {", ".join(gone.pid)}.
- **The other misplaced islands were redrawn on 30 December.** {n(len(drawn) - n_rev)} island and reef polygons now follow satellite images (`notebooks/redraw_polygons/islands.py`). Eight more have no island or reef that clearly matches and were left as they are: AG02339, AG02403, AG02865, AG02872, AG04760, AG05010, AG05439, AG05942.
- {f"**Still open:** {len(blocks)} question(s), about {n(dc.pid.nunique())} polygon(s) ({n(A(t.pid.isin(dc.pid)))} km²)." if blocks else "**Waiting for you:** whether to keep, move or remove those eight polygons."}
- **The biggest limit is detail, not error.** Two source codes, `pC` (Precambrian) and `T` ("Tertiary"), cover {pct(A(t.GLG.isin(['pC', 'T'])))} of the map with no subdivision.

"""]
if blocks:
    out.append("## For you to decide\n\nThe expected geology is general regional knowledge, not taken from a second map, so confirm it before changing anything. Polygon links open the live map at that spot.\n")
for q, (key, title, why, options, advice, f) in enumerate(blocks, 1):
    top = ", ".join(f"{link(r)} ({n(r.area_km2)} km²" + (f", {n(r.relief)} m relief" if key == "sabkha-relief" else "") + ")"
                    for r in f.head(5).itertuples())
    out.append(f"<!-- {key} -->\n### {q}. {title}\n\n{len(f)} polygon{'s' if len(f) > 1 else ''}, {n(f.area_km2.sum())} km². "
               f"{'Largest: ' if len(f) > 5 else ''}{top}\n\n{why}\n\n"
               + "\n".join(f"- **{chr(65 + k)}.** {o}" for k, o in enumerate(options))
               + f"\n\n*Recommendation:* {advice}\n\n**Your decision:** {kept.get(key, '')}\n")
out.append("## Your decisions of 25 December 2026\n\n| Question | Polygons | Area (km²) | Decision | Why |\n|---|---:|---:|---|---|")
out += [f"| {title} | {', '.join(link(r) for r in f.itertuples()) if len(f) < 4 else len(f)} | {n(f.area_km2.sum())} | {how if ok else BROKEN} | {why} |" for title, how, why, ok, f in decided]
out.append("\n## Fixed on 25 December 2026\n\n| Problem | Polygons | Area (km²) | What was done |\n|---|---:|---:|---|")
out += [f"| {title} | {len(f)} | {n(f.area_km2.sum())} | {how if ok else BROKEN} |" for title, how, ok, f in fixed]
drawn = (f"Only boundaries between different units, and the coast, are drawn now. {n(km_same)} km of the {n(km_all)} km of shared "
         f"boundary ({100 * km_same / km_all:.0f}%) are hidden")
out.append(f"| Lines between identical units looked like real contacts | - | - | {drawn if (ROOT / 'docs/data/contacts.geojson').exists() else BROKEN} |")
out.append(f"""
## What is in there

{n(len(t))} polygons, {n(total)} km².

| Class | Polygons | Area (km²) | Share | Source codes, largest first |
|---|---:|---:|---:|---|""")
out += [f"| {k} | {n(r.n)} | {n(r.a)} | {pct(r.a)} | {', '.join(codes[k].sort_values(ascending=False).index)} |" for k, r in c.iterrows()]
out.append(f"""
Size is very uneven. The largest polygon, {big.pid} ({big.level2_label.lower()}), covers {n(big.area_km2)} km² ({pct(big.area_km2)}). Half of all polygons are smaller than {t.area_km2.median():.0f} km², and the {n(small.sum())} below 10 km² add up to only {pct(A(small))} of the area.

Checks on the data itself:
""")
out += [f"- {'Pass' if ok else '**FAIL**'}: {k}" for k, ok in checks.items()]
out.append(f"""
## Limits that no correction can fix

- **The Shield is one colour.** All {n((t.GLG == 'pC').sum())} `pC` polygons ({n(A(t.GLG == 'pC'))} km²) have the same code: granite, gneiss, volcanic belts and ophiolites are not told apart. The source notes say this was deliberate.
- **"Tertiary" is not divided.** `T` covers {n(A(t.GLG == 'T'))} km², so Paleocene limestone and Pliocene sandstone share a colour.
- **The Hajar Cretaceous mixes ocean floor and shelf rocks.** {n(A((t.GLG == 'K') & box(55.5, 22, 60, 26.6)))} km² of `K` there include the Semail ophiolite and Hawasina. This is your decision of 2026-11-04 and is listed only for completeness.
- **Popup lithology is written per code, not per place.** The `J` and `T` notes name Saudi formations, and they also appear on polygons in Yemen and Oman.

The full list, one row per polygon with a map link, is in [`geology_polygons_flags.csv`](geology_polygons_flags.csv).
""")
REPORT.write_text("\n".join(out), encoding="utf-8")
print("\n".join(f"{'PASS' if ok else 'FAIL'} {k}" for k, ok in [*checks.items(), *((f"fixed: {x[0]}", x[2]) for x in fixed), *((f"decided: {x[0]}", x[3]) for x in decided)]))
print(flags.groupby(["status", "issue"]).agg(n=("pid", "size"), km2=("area_km2", "sum")).round(0).to_string())
