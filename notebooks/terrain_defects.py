"""Check of the repaired terrain strips (TERRAIN_DEFECTS in docs/app.js) against the Copernicus DEM GLO-30.

Run from the repo root: python notebooks/terrain_defects.py   (about a minute)
Writes notebooks/terrain_defects.csv: per strip and zoom 7-15, the 90th percentile and maximum of the error (m)
inside the strip, as delivered and as repaired (straight line between the good rows above and below), and the 90th
percentile in the 12 rows around it. Whole strip up to zoom 12, four pieces of 0.03 degrees above that. Land only.
"""
import csv
import importlib.util
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import Resampling, reproject

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("es", ROOT / "scripts/04_elevation_stats.py")
es = importlib.util.module_from_spec(spec)
spec.loader.exec_module(es)
COP = "/vsicurl/https://copernicus-dem-30m.s3.amazonaws.com/{k}/{k}.tif"
# name, 1-degree Copernicus tiles under the strip, its eastern end on land
PLACES = [("29.03 N, north-west Saudi Arabia", [(28, 36), (29, 36)], 37.0), ("14.98 N, Hadramawt coast", [(14, 50), (15, 50)], 50.38)]


def strips():
    js = (ROOT / "docs/app.js").read_text(encoding="utf-8")
    js = js[js.index("const TERRAIN_DEFECTS"):js.index("/** Bad pixels of a terrain tile")]
    for part in js.split("{ lon: [")[1:]:
        lon = [float(v) for v in part[:part.index("]")].split(",")]
        yield lon, {int(z): (int(a), int(b)) for z, a, b in re.findall(r"(\d+): \[(\d+), (\d+)\]", part)}


def copernicus(tiles, transform, shape):
    out = np.full(shape, np.nan, dtype=np.float32)
    for la, lo in tiles:
        k, one = f"Copernicus_DSM_COG_10_N{la:02d}_00_E{lo:03d}_00_DEM", np.full(shape, np.nan, dtype=np.float32)
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY=4), rasterio.open(COP.format(k=k)) as src:
            reproject(rasterio.band(src, 1), one, dst_transform=transform, dst_crs="EPSG:3857", dst_nodata=np.nan,
                      resampling=Resampling.average if transform.a > 30 else Resampling.bilinear)
        out = np.where(np.isnan(out), one, out)
    return out


def measure(job):
    (name, tiles, east), (west, _), z, (first, last) = job
    ends = [(west, east)] if z < 13 else [(west + f * (east - west), west + f * (east - west) + 0.03) for f in (0.05, 0.35, 0.65, 0.85)]
    y, res, before, after, around = first // es.TILE, 2 * es.HALF / (es.TILE * 2**z), [], [], []
    for a, b in ends:
        x0, x1 = (int((v + 180) / 360 * 2**z) for v in (a, b - 1e-9))
        d = np.hstack([es.get_tile(x, y, z) for x in range(x0, x1 + 1)])
        t = from_origin(-es.HALF + x0 * es.TILE * res, es.HALF - y * es.TILE * res, res, res)
        true, lon = copernicus(tiles, t, d.shape), es.cell_centres(t, d.shape)[0]
        c, i, j = (lon > a) & (lon < b), first - y * es.TILE, last - y * es.TILE
        f = (np.arange(i, j + 1) - i + 1)[:, None] / (j - i + 2)
        before.append(abs(d - true)[i:j + 1][:, c].ravel())
        after.append(abs(d[i - 1] + (d[j + 1] - d[i - 1]) * f - true[i:j + 1])[:, c].ravel())
        around.append(abs(d - true)[[r for r in (*range(i - 6, i), *range(j + 1, j + 7)) if 0 <= r < es.TILE]][:, c].ravel())
    q = lambda v: np.nanpercentile(np.concatenate(v), [90, 100]).round().astype(int).tolist()
    return [name, z, last - first + 1, *q(before), *q(after), q(around)[0]]


es.CACHE.mkdir(parents=True, exist_ok=True)
jobs = [(place, lon, z, rows) for place, (lon, by_zoom) in zip(PLACES, strips()) for z, rows in by_zoom.items()]
with ThreadPoolExecutor(6) as ex:
    table = list(ex.map(measure, jobs))
head = ["strip", "zoom", "rows", "p90_delivered", "max_delivered", "p90_repaired", "max_repaired", "p90_around"]
with (ROOT / "notebooks/terrain_defects.csv").open("w", newline="") as f:
    csv.writer(f, lineterminator="\n").writerows([head, *table])
for row in [head, *table]:
    print(f"{row[0]:<34}" + "".join(f"{v:>15}" for v in row[1:]))
