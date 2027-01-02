"""Does fitting outlines to the terrain change the elevation statistics? Source geology against the published map.

Run from the repo root: python notebooks/elev_geology.py   (under a minute; zoom 7 and 8 run in parallel)
The statistics window uses "source": geo2bg outlines, simplified, before any outline was moved
(data/geology_source_outlines.geojson). The map shows "map". The other variants start from the source and add one group
of edits at a time, cell by cell, so that each effect can be read on its own:
  +contact   bedrock/alluvium contacts moved to the foot of the slope (terrain)
  +ridge     five isolated ridges redrawn along the foot of the slope (terrain)
  +hills     review outlines of hills and flats from the Copernicus DEM (terrain)
  +islands   review outlines of islands, reefs and coasts from ESA WorldCover and Sentinel-2 (not terrain)
  +traced    Jabal Akhdar and Saih Hatat, traced by eye on Sentinel-2 (not fitted, but the relief was in view)
  +terrain   contact, ridge and hills together: everything that was fitted to elevation
  no-overrides   source outlines and source codes: no class corrections, removed polygons put back
A cell belongs to the group of the polygons it left and joined; where two apply, the redrawn polygon's group counts.
AG01625, AG05072 and AG05755 were redrawn with the islands but are recorded as neighbours; they count as islands here.

Writes notebooks/elev_geology.csv (class statistics and differences from "source", at zoom 7 and 8),
notebooks/elev_geology_areas.csv (bedrock against surficial deposits in each adjusted area) and notebooks/elev_geology.png.
"""
import csv
import importlib.util
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd
import shapely

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("es", ROOT / "scripts/04_elevation_stats.py")
es = importlib.util.module_from_spec(spec)
spec.loader.exec_module(es)
NB = ROOT / "notebooks"
SURF = "Neogene-Quaternary surficial deposits"
ISLANDS_TOO = {"AG01625", "AG05072", "AG05755"}
RIDGES = {"AG02883", "AG03597", "AG02575", "AG03994", "AG05848"}   # contacts.REFIT
GROUPS = ["contact", "ridge", "hills", "islands", "traced"]
OF_METHOD = {"terrain": "hills", "island": "islands", "reef": "islands", "coast": "islands", "traced": "traced"}
AREAS = {"Hajar and Musandam": (55.5, 22.2, 59.9, 26.5), "Asir and Tihamah": (40.5, 16.3, 43.6, 21.5),
         "Yemen highlands": (43.0, 12.6, 46.5, 16.6), "Dhofar": (52.5, 16.6, 55.6, 18.0)}   # contacts.REGIONS
KEYS = ["min", "p10", "median", "mean", "p90", "max", "sd"]


def groups_of(pid):
    """Groups of the edits that changed a polygon, the redrawn ones first."""
    if pid in ISLANDS_TOO:
        return ["islands"]
    steps = history.get(pid, "").split("+")
    review = [OF_METHOD[s.split(":")[1]] for s in steps if s.startswith("review:") and s != "review:neighbour"]
    if "ridge" in steps and (pid in RIDGES or "contact" not in steps):   # the alluvium around a ridge may have both
        review.append("ridge")
    return review + ["contact"] * ("contact" in steps)


def distance(a, wa, b, wb):
    """Kolmogorov-Smirnov distance (0-1) and Wasserstein distance (m) of two weighted samples."""
    z = np.unique(np.concatenate([a, b]))

    def cdf(v, w):
        i = np.argsort(v)
        c = np.r_[0, np.cumsum(w[i], dtype=np.float64)]
        return c[np.searchsorted(v[i], z, side="right")] / c[-1]

    d = np.abs(cdf(a, wa) - cdf(b, wb))
    return float(d.max()), float((d[:-1] * np.diff(z)).sum())


pub = gpd.read_file(es.GEOLOGY)
src = es.source_geology(pub)
assert (src.pid == pub.pid).all()
classes = [c["name"] for c in json.loads(es.UNITS.read_text())["classes"]]
history = {f["properties"]["pid"]: f["properties"]["changed_by"]
           for f in json.loads((ROOT / "data/geology_source_outlines.geojson").read_text())["features"]}

# Source codes instead of the corrected classes; polygons removed by override come from the raw file.
codes = pd.read_csv(ROOT / "scripts/geology_classes.csv", dtype=str).fillna("")
unit_class = codes.set_index("source_unit").level1_class
raw = gpd.read_file(next((ROOT / "data/raw").rglob("geo2bg.shp"))).to_crs(4326)
ov = pd.read_csv(ROOT / "scripts/polygon_overrides.csv", dtype=str).fillna("")
removed = {int(p[2:7]) for p in ov.pid[ov.level1_class == "EXCLUDE"]}
back = raw[raw.GEO2BG_ID.astype(int).isin(removed)]
coded = pd.concat([src.assign(level1_class=src.GLG.map(unit_class))[["level1_class", "geometry"]],
                   back.assign(level1_class=back.GLG.map(unit_class))[["level1_class", "geometry"]]])
n_reclassed = int((src.GLG.map(unit_class) != src.level1_class).sum())
SUMMARY = (f"{len(history)} polygons changed shape; {n_reclassed} changed class and {len(removed)} were removed by override")

# Exact areas (km2, equal-area projection), from the polygons
a7, b7 = src.to_crs(6933), pub.to_crs(6933)
touched = src.pid.isin(history).to_numpy()
exact = {}
for c in classes:
    k = (src.level1_class == c).to_numpy()
    u, v = (shapely.union_all(g.geometry.values[k & touched]) for g in (a7, b7))
    exact[c] = {"polygons": int(k.sum()), "polygons_changed": int((k & touched).sum()),
                "source_km2": a7.area[k].sum() / 1e6, "map_km2": b7.area[k].sum() / 1e6,
                "symmetric_difference_km2": shapely.area(shapely.symmetric_difference(u, v)) / 1e6}


def run(zoom):
    rows, area_rows, ok, keep = [], [], True, None
    dem, tr = es.mosaic(src.total_bounds, zoom)
    lon, lat = es.cell_centres(tr, dem.shape)
    area = np.broadcast_to(es.cell_area(lat, tr.a)[:, None], dem.shape)
    valid = (es.water_share(tr, dem.shape) <= es.WATER_MAX) & ~es.defects(tr, dem.shape)
    pids = list(src.pid)
    r_src, r_pub, r_cod = (es.burn(g.to_crs(3857), "level1_class", classes, tr, dem.shape) for g in (src, pub, coded))
    p_src, p_pub = (es.burn(g.to_crs(3857), "pid", pids, tr, dem.shape) for g in (src, pub))

    # Group of every cell whose class differs
    group = np.zeros(dem.shape, dtype=np.uint8)
    diff = r_src != r_pub
    for i, j in np.unique(np.c_[p_src[diff], p_pub[diff]], axis=0):
        found = {g for n in (i, j) if n for g in groups_of(pids[n - 1])}
        first = next((g for g in ("traced", "islands", "hills", "ridge", "contact") if g in found), None)
        if first is None:
            print("  no recorded edit explains", pids[i - 1] if i else "sea", "->", pids[j - 1] if j else "sea")
            ok = False
            continue
        group[diff & (p_src == i) & (p_pub == j)] = GROUPS.index(first) + 1

    variants = {"source": r_src, "map": r_pub}
    for n, g in enumerate(GROUPS, 1):
        variants["+" + g] = np.where(group == n, r_pub, r_src)
    variants["+terrain"] = np.where((group >= 1) & (group <= 3), r_pub, r_src)
    variants["no-overrides"] = r_cod
    base = {}
    for name, r in variants.items():
        for n, c in enumerate(classes, 1):
            m = r == n
            s = es.stats(dem[m], area[m], valid[m])
            v, w = dem[m & valid], area[m & valid]
            if name == "source":
                base[c] = (s, v, w)
            s0, v0, w0 = base[c]
            ks, wd = distance(v0, w0, v, w) if name != "source" else (0.0, 0.0)
            moved = (r == n) != (r_src == n)
            rows.append({"zoom": zoom, "class": c, "variant": name, **{k: s[k] for k in KEYS}, "area_km2": s["area_km2"],
                         "changed_km2": round(float(area[moved & valid].sum())), **{f"d_{k}": s[k] - s0[k] for k in KEYS},
                         "ks": round(ks, 4), "wasserstein_m": round(wd, 1),
                         **({k: round(x, 1) for k, x in exact[c].items()} if name == "map" else {})})

    # Bedrock against surficial deposits inside each adjusted area: the contrast the contact moves act on
    surf = classes.index(SURF) + 1
    LON, LAT = lon[None], lat[:, None]
    for name, (a, b, c, d) in AREAS.items():
        box = (LON >= a) & (LON <= c) & (LAT >= b) & (LAT <= d) & valid
        for var in ("source", "+terrain", "map"):
            r = variants[var]
            row = {"zoom": zoom, "area": name, "variant": var}
            for side, m in (("bedrock", (r > 0) & (r != surf) & box), ("surficial", (r == surf) & box)):
                q = es.quantiles(dem[m].astype(float), area[m].astype(float), [0.1, 0.5, 0.9])
                row |= {f"{side}_{k}": round(float(x)) for k, x in zip(("p10", "median", "p90"), q)}
                row[f"{side}_km2"] = round(float(area[m].sum()))
            row["median_contrast"] = row["bedrock_median"] - row["surficial_median"]
            row["changed_km2"] = round(float(area[box & (r != r_src)].sum()))
            area_rows.append(row)
    if zoom == 7:
        keep = dict(group=group, on=r_src > 0, lon=lon, lat=lat, dem=dem)
        out = json.loads(es.OUT.read_text())["level1"]
        same = all(out[c][k] == base[c][0][k] for c in classes for k in out[c])
        ok &= same
        print(f"[{'PASS' if same else 'FAIL'}] 'source' equals docs/data/elev_stats.json")
    return rows, area_rows, ok, keep


def main():
    print(SUMMARY)
    with ProcessPoolExecutor(2) as ex:
        (rows, area_rows, ok, keep), (rows8, area_rows8, ok8, _) = ex.map(run, (7, 8))
    rows, area_rows, ok = rows + rows8, area_rows + area_rows8, ok and ok8
    exact_keys = ["polygons", "polygons_changed", "source_km2", "map_km2", "symmetric_difference_km2"]
    for path, rs, extra in ((NB / "elev_geology.csv", rows, exact_keys), (NB / "elev_geology_areas.csv", area_rows, [])):
        with path.open("w", newline="") as f:
            wr = csv.DictWriter(f, list(rs[0]) + extra, lineterminator="\n")
            wr.writeheader()
            wr.writerows(rs)

    pd.set_option("display.width", 250, "display.max_columns", 50)
    t = pd.DataFrame(rows)
    print("\nExact polygon areas (km2)\n", t[(t.variant == "map") & (t.zoom == 7)][["class", *exact_keys]].to_string(index=False))
    cols = ["class", "variant", "changed_km2", *(f"d_{k}" for k in KEYS), "ks", "wasserstein_m"]
    for z in (7, 8):
        print(f"\nZoom {z}: difference from the source geology (m)")
        print(t[(t.zoom == z) & (t.variant != "source") & ((t.changed_km2 > 0) | (t.variant == "map"))][cols].to_string(index=False))
    print("\nAdjusted areas\n", pd.DataFrame(area_rows).to_string(index=False))

    # Maps: where the class under a cell differs
    colours = ["#c8323c", "#f08c00", "#8b3a9a", "#1c7ed6", "#0b7a3b"]
    labels = ["contact moved (terrain)", "ridge redrawn (terrain)", "hills and flats (terrain)",
              "islands, reefs, coasts (satellite)", "traced by eye (satellite)"]
    lon, lat, g = keep["lon"], keep["lat"], keep["group"]
    fig, ax = plt.subplots(2, 3, figsize=(14, 9.6), constrained_layout=True)
    views = {"Whole map": (34, 12, 60.2, 32.8), **AREAS, "Jabal Akhdar and Saih Hatat": (56.5, 22.6, 59.2, 24.0)}
    for a, (name, (w, s, e, n)) in zip(ax.flat, views.items()):
        c, r = (lon >= w) & (lon <= e), (lat >= s) & (lat <= n)
        ext = (lon[c][0], lon[c][-1], lat[r][-1], lat[r][0])
        sub = lambda x: x[np.ix_(r, c)]  # noqa: E731
        a.imshow(np.where(sub(keep["on"]), np.clip(sub(keep["dem"]), 0, 3000), np.nan), extent=ext, cmap="Greys", vmin=-600, vmax=4200)
        if name == "Whole map":
            for k, col in enumerate(colours, 1):   # single cells would not show at this scale
                i, j = np.nonzero(g == k)
                a.scatter(lon[j], lat[i], s=1.2, color=col, linewidths=0)
        else:
            a.imshow(np.ma.masked_equal(sub(g), 0), extent=ext, cmap=ListedColormap(colours), vmin=1, vmax=5, interpolation="nearest")
        a.set_aspect(1 / np.cos(np.radians((s + n) / 2)))
        a.set_title(name, fontsize=11)
        a.tick_params(labelsize=8)
    fig.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in colours], labels, loc="outside lower center", ncol=3, frameon=False)
    fig.suptitle("Cells whose geological class differs between the source geology and the published map (zoom 7, 1.2 km)")
    fig.savefig(NB / "elev_geology.png", dpi=130)
    raise SystemExit(not ok)


if __name__ == "__main__":
    main()
