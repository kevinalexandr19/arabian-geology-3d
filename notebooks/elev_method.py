"""Check of the elevation statistics method (scripts/04_elevation_stats.py): what the water mask, the terrain defects
and the area weights change, and an independent terrain model as a control.

Run from the repo root: python notebooks/elev_method.py   (under a minute; reads ~300 Copernicus DEM overviews)
Writes notebooks/elev_method.csv, one row per class and variant:
  old          every cell counted once, sea floor included (the method until v1.3.0)
  masked       water cells and terrain defects left out, still unweighted
  published    masked and weighted by true cell area; must equal docs/data/elev_stats.json
  water>T      as published, with another limit T for the share of water in a cell (0, 0.01, 0.25, 0.5)
  copernicus   as published, with Copernicus DEM GLO-30 elevations on the same cells
Also lists single-row or single-column errors of the Terrarium tiles against Copernicus (source of DEM_DEFECTS).
"""
import csv
import importlib.util
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.transform import from_bounds
from rasterio.warp import Resampling, reproject

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("es", ROOT / "scripts/04_elevation_stats.py")
es = importlib.util.module_from_spec(spec)
spec.loader.exec_module(es)
OUT = ROOT / "notebooks/elev_method.csv"
COP = "https://copernicus-dem-30m.s3.amazonaws.com/{k}/{k}.tif"
N = 450   # cells per 1-degree Copernicus tile (1:8 overview, ~250 m)


def copernicus(on, transform):
    """Copernicus DEM averaged on the cells of the grid (NaN where there is no tile)."""
    lon, lat = es.cell_centres(transform, on.shape)
    i, j = np.nonzero(on)
    keys = sorted({(int(a), int(b)) for a, b in zip(np.floor(lat[i]), np.floor(lon[j]))})
    s, n = min(k[0] for k in keys), max(k[0] for k in keys) + 1
    w, e = min(k[1] for k in keys), max(k[1] for k in keys) + 1
    fine = np.full(((n - s) * N, (e - w) * N), np.nan, dtype=np.float32)

    def read(key):
        k = f"Copernicus_DSM_COG_10_N{key[0]:02d}_00_E{key[1]:03d}_00_DEM"
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY=4), \
                rasterio.open("/vsicurl/" + COP.format(k=k)) as src:
            return key, src.read(1, out_shape=(N, N))

    with ThreadPoolExecutor(12) as ex:
        for (la, lo), a in ex.map(read, keys):
            fine[(n - 1 - la) * N:(n - la) * N, (lo - w) * N:(lo - w + 1) * N] = a
    out = np.full(on.shape, np.nan, dtype=np.float32)
    reproject(fine, out, src_transform=from_bounds(w, s, e, n, fine.shape[1], fine.shape[0]), src_crs="EPSG:4326",
              src_nodata=np.nan, dst_transform=transform, dst_crs="EPSG:3857", dst_nodata=np.nan,
              resampling=Resampling.average)
    return out


def line_errors(err, land, along, across, name):
    """Runs of 15 or more cells in one line that are off by > 40 m while the lines on both sides are not."""
    e = np.nan_to_num(err)
    m = np.zeros(e.shape, dtype=bool)
    m[1:-1] = (abs(e[1:-1]) > 40) & land[1:-1] & (np.maximum(abs(e[:-2]), abs(e[2:])) < abs(e[1:-1]) / 2)
    for i in np.nonzero(m.sum(1) >= 15)[0]:
        q = np.nonzero(m[i])[0]
        for run in np.split(q, np.nonzero(np.diff(q) > 3)[0] + 1):
            if len(run) >= 15:
                print(f"  {name} at {across[i]:.3f}, from {along[run[0]]:.3f} to {along[run[-1]]:.3f}: "
                      f"{len(run)} cells, median error {np.median(e[i, run]):.0f} m")


geo = es.source_geology(gpd.read_file(es.GEOLOGY))
classes = [c["name"] for c in json.loads(es.UNITS.read_text())["classes"]]
dem, transform = es.mosaic(geo.total_bounds)
water = es.water_share(transform, dem.shape)
lon, lat = es.cell_centres(transform, dem.shape)
area = np.broadcast_to(es.cell_area(lat, transform.a)[:, None], dem.shape)
ones, everything = np.ones(dem.shape), np.ones(dem.shape, dtype=bool)
bad = es.defects(transform, dem.shape)
r1 = es.burn(geo.to_crs(3857), "level1_class", classes, transform, dem.shape)
cop = copernicus(r1 > 0, transform)
valid = (water <= es.WATER_MAX) & ~bad

variants = {"old": (dem, ones, everything), "masked": (dem, ones, valid), "published": (dem, area, valid)}
for limit in (0, 0.01, 0.25, 0.5):
    variants[f"water>{limit}"] = (dem, area, (water <= limit) & ~bad)
variants["copernicus"] = (cop, area, valid & np.isfinite(cop))

KEYS = ["min", "p10", "median", "mean", "p90", "max", "sd", "area_km2", "n_px", "n_excluded", "pct_excluded", "n_neg"]
res, rows = {}, []
for name, (z, w, ok) in variants.items():
    for i, c in enumerate(classes, 1):
        s = res[name, c] = es.stats(z[r1 == i], w[r1 == i], ok[r1 == i])
        s["pct_excluded"] = round(100 * s["n_excluded"] / (s["n_px"] + s["n_excluded"]), 3)
        if w is ones:
            s["area_km2"] = ""   # cells counted, not measured
        rows.append({"class": c, "variant": name, **{k: s[k] for k in KEYS}})
with OUT.open("w", newline="") as f:
    wr = csv.DictWriter(f, ["class", "variant", *KEYS], lineterminator="\n")
    wr.writeheader()
    wr.writerows(sorted(rows, key=lambda r: classes.index(r["class"])))

for c in classes:
    print(f"\n{c}\n  {'':<11}" + "".join(f"{k:>13}" for k in KEYS))
    for name in variants:
        print(f"  {name:<11}" + "".join(f"{res[name, c][k]:>13}" for k in KEYS))

print("\nLargest change over the classes (m):")
for a, b in [("old", "masked"), ("masked", "published"), ("old", "published"),
             *((v, "published") for v in variants if v.startswith("water") or v == "copernicus")]:
    d = {k: max((res[b, c][k] - res[a, c][k] for c in classes), key=abs) for k in ("p10", "median", "mean", "p90", "sd")}
    print(f"  {a + ' -> ' + b:<28}" + "  ".join(f"{k} {v:+d}" for k, v in d.items()))

print("\nTerrarium against Copernicus, lines in error:")
land = (water <= es.WATER_MAX) & (r1 > 0)
line_errors(dem - cop, land, lon, lat, "row")
line_errors((dem - cop).T, land.T, lat, lon, "column")
below = land & ~bad & (dem < 0)
print(f"\nLand cells below 0 m kept: {below.sum()}, also below 0 m in Copernicus: {(below & (cop < 0)).sum()}, "
      f"lowest {dem[below].min():.0f} m; Copernicus there: median {np.nanmedian(cop[below]):.1f} m")

published = json.loads(es.OUT.read_text())["level1"]
same = all(published[c][k] == res["published", c][k] for c in classes for k in published[c])
print(f"[{'PASS' if same else 'FAIL'}] 'published' equals docs/data/elev_stats.json")
raise SystemExit(not same)
