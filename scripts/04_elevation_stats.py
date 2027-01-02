"""M4: elevation statistics per geology class from AWS Terrarium tiles.

Downloads the z7 Terrarium tiles covering docs/data/geology.geojson (cached in data/interim/terrarium/), mosaics
them on their native EPSG:3857 grid, rasterizes the geology polygons onto the same grid and computes statistics per
Level 1 class and per Level 2 label. Writes docs/data/elev_stats.json.

Which geology: the outlines of geo2bg as digitized and simplified (source_geology() in 02_geology.py), not the published
ones. Some published contacts were moved to the foot of the slope, and comparing those with elevation would partly
measure the adjustment itself. Classes and labels, with the corrections in polygon_overrides.csv, are the published ones;
none of them was set from elevation. notebooks/elev_geology.py compares the two.

Which cells count (a cell belongs to the polygon that holds its centre):
- Cells with more than WATER_MAX water are left out, because their elevation mixes in the sea floor. Water comes from
  ESA WorldCover 10 m 2021 v200 (permanent water, plus its "no data" over the open sea), not from the elevations.
  So land below sea level stays in, such as the sabkha basin of AG03086 (about -13 m, also in Copernicus DEM).
- Cells in DEM_DEFECTS are left out: short pieces of two tile rows that are wrong by more than 100 m on dry land.

Weighting: an EPSG:3857 cell covers less ground towards the north, so each cell counts by its true area on the WGS84
ellipsoid (close to cos² of the latitude: 0.95 at 13°N, 0.72 at 32°N).

The "regional" block splits a few classes by area (REGIONS, lon/lat boxes) because the explanations in the
Elevation statistics window name places: a class maximum or a high median must be credited to the right one.

Checks that stop the script: CRS and axis order, missing or duplicate pids, alignment of the two rasters, and the
area of the cells of each class against the area of its polygons.
"""

import importlib.util
import json
import math
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
import requests
from rasterio.features import rasterize
from rasterio.io import MemoryFile
from rasterio.errors import NotGeoreferencedWarning
from rasterio.transform import from_origin

warnings.filterwarnings("ignore", category=NotGeoreferencedWarning)

ROOT = Path(__file__).resolve().parents[1]
GEOLOGY = ROOT / "docs/data/geology.geojson"
UNITS = ROOT / "docs/data/units.json"
CACHE = ROOT / "data/interim/terrarium"
OUT = ROOT / "docs/data/elev_stats.json"

Z = 7
TILE = 256
URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
HALF = 20037508.342789244  # EPSG:3857 half-extent, m
A, E2 = 6378137.0, 0.0066943799901413165  # WGS84 semi-major axis (m) and eccentricity squared

WATER_URL = ("https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
             "ESA_WorldCover_10m_2021_v200_N{lat:02d}E{lon:03d}_Map.tif")
WATER_CACHE = ROOT / "data/interim/worldcover"
WATER_N = 4500       # cells per 3-degree WorldCover tile: its 1:8 overview, ~80 m
WATER_MAX = 0.10     # largest share of water in a cell that counts as land (compared in notebooks/elev_method.py)
AREA_TOL = 0.02      # largest relative difference between the cell area and the polygon area of a class

# lon_min, lat_min, lon_max, lat_max of defective z7 cells, found by comparison with Copernicus DEM GLO-30.
DEM_DEFECTS = [
    (36.0, 29.027, 37.0, 29.037),    # north-west Saudi Arabia, about 150 m too low, up to 600 m
    (50.05, 14.977, 50.405, 14.987),  # Hadramawt coast, about 190 m too low
]

# lon_min, lat_min, lon_max, lat_max. "rest" = every pixel of the class outside the boxes listed for it.
REGIONS = {
    "southwest": (41.0, 12.0, 54.0, 17.5),   # Yemen and the adjoining Saudi border ranges
    "hajar": (55.5, 22.0, 60.0, 26.6),       # Hajar Mountains and Musandam
    "nafud": (38.0, 26.5, 45.0, 30.5),       # An Nafud and the sands joining it to the Dahna
}
REGIONAL = [  # (level, class or label, regions to split off)
    ("level1", "Triassic", ("southwest", "hajar")),
    ("level1", "Jurassic", ("southwest", "hajar")),
    ("level1", "Cretaceous", ("southwest", "hajar")),
    ("level2", "Eolian sand", ("nafud",)),
]


def source_geology(published):
    spec = importlib.util.spec_from_file_location("geology", ROOT / "scripts/02_geology.py")
    sys.path.insert(0, str(ROOT / "scripts"))   # 02_geology.py imports contacts.py
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.source_geology(published)


def lonlat_to_tile(lon, lat, z):
    n = 2**z
    x = int((lon + 180) / 360 * n)
    y = int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
    return x, y


def get_tile(x, y, z=Z):
    path = CACHE / f"{z}_{x}_{y}.png"
    if not path.exists():
        r = requests.get(URL.format(z=z, x=x, y=y), timeout=60)
        r.raise_for_status()
        path.write_bytes(r.content)
    with MemoryFile(path.read_bytes()) as mem, mem.open() as src:
        rgb = src.read([1, 2, 3]).astype(np.float64)
    return rgb[0] * 256 + rgb[1] + rgb[2] / 256 - 32768


def mosaic(bounds, z=Z):
    """Elevation (m) and affine transform of the tiles that cover the lon/lat bounds."""
    CACHE.mkdir(parents=True, exist_ok=True)
    x0, y0 = lonlat_to_tile(bounds[0], bounds[3], z)  # NW
    x1, y1 = lonlat_to_tile(bounds[2], bounds[1], z)  # SE
    nx, ny = x1 - x0 + 1, y1 - y0 + 1
    dem = np.empty((ny * TILE, nx * TILE), dtype=np.float32)
    with ThreadPoolExecutor(8) as ex:
        tiles = ex.map(lambda k: (k, get_tile(x0 + k[0], y0 + k[1], z)), [(i, j) for j in range(ny) for i in range(nx)])
        for (i, j), tile in tiles:
            dem[j * TILE:(j + 1) * TILE, i * TILE:(i + 1) * TILE] = tile
    res = 2 * HALF / (TILE * 2**z)
    print(f"z{z}: {nx * ny} tiles, {nx * TILE} x {ny * TILE} cells, {res:.0f} m (EPSG:3857)")
    return dem, from_origin(-HALF + x0 * TILE * res, HALF - y0 * TILE * res, res, res)


def cell_centres(transform, shape):
    """Longitude of each column and latitude of each row, in degrees."""
    lon = (transform.c + (np.arange(shape[1]) + 0.5) * transform.a) / HALF * 180
    lat = np.degrees(np.arctan(np.sinh((transform.f + (np.arange(shape[0]) + 0.5) * transform.e) / HALF * np.pi)))
    return lon, lat


def cell_area(lat, res):
    """True ground area (km2) of an EPSG:3857 cell of side res (m) centred at each latitude."""
    s2 = np.sin(np.radians(lat)) ** 2
    return (res / A) ** 2 * (1 - s2) * A**2 * (1 - E2) / (1 - E2 * s2) ** 2 / 1e6


def water_tile(lat, lon):
    """Water (1) or not (0) in a 3-degree WorldCover tile. None: there is no tile, which means open sea."""
    path = WATER_CACHE / f"{lat}_{lon}.npy"
    if not path.exists():
        url = WATER_URL.format(lat=lat, lon=lon)
        r = requests.head(url, timeout=60)
        if r.status_code == 404:
            return None
        r.raise_for_status()
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY=4), \
                rasterio.open(f"/vsicurl/{url}") as src:
            a = src.read(1, out_shape=(WATER_N, WATER_N))
        np.save(path, ((a == 80) | (a == 0)).astype(np.uint8))
    return np.load(path)


def sum_into(a, target, n):
    """Sum the rows of a that share a target row (target sorted; rows outside 0..n-1 are dropped)."""
    keep = (target >= 0) & (target < n)
    a, target = a[keep], target[keep]
    out = np.zeros((n, a.shape[1]), dtype=np.int64)
    if len(target):
        first = np.nonzero(np.r_[True, np.diff(target) > 0])[0]
        out[target[first]] = np.add.reduceat(a, first, axis=0, dtype=np.int64)
    return out


def water_share(transform, shape):
    """Share of water (0-1) in each cell: the ~80 m WorldCover pixels whose centre falls in it. Open sea is 1."""
    WATER_CACHE.mkdir(parents=True, exist_ok=True)
    lon, lat = cell_centres(transform, shape)
    wet, seen = np.zeros(shape, dtype=np.int64), np.zeros(shape, dtype=np.int64)
    keys = [(la, lo) for la in range(int(lat[-1] // 3 * 3), int(lat[0]) + 1, 3)
            for lo in range(int(lon[0] // 3 * 3), int(lon[-1]) + 1, 3)]
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(lambda k: water_tile(*k) is None, keys))   # fill the cache
    step = (np.arange(WATER_N) + 0.5) * 3 / WATER_N
    for la, lo in keys:
        a = water_tile(la, lo)
        if a is None:
            continue
        x = (lo + step) / 180 * HALF
        y = np.arcsinh(np.tan(np.radians(la + 3 - step))) / np.pi * HALF
        col = np.floor((x - transform.c) / transform.a).astype(int)
        row = np.floor((y - transform.f) / transform.e).astype(int)
        wet += sum_into(sum_into(a, row, shape[0]).T, col, shape[1]).T
        n_row, n_col = (np.bincount(t[(t >= 0) & (t < n)], minlength=n) for t, n in ((row, shape[0]), (col, shape[1])))
        seen += np.outer(n_row, n_col)
    return np.where(seen > 0, wet / np.maximum(seen, 1), 1.0).astype(np.float32)


def defects(transform, shape):
    lon, lat = cell_centres(transform, shape)
    bad = np.zeros(shape, dtype=bool)
    for a, b, c, d in DEM_DEFECTS:
        bad |= ((lat >= b) & (lat <= d))[:, None] & ((lon >= a) & (lon <= c))[None]
    return bad


def burn(geo, col, keys, transform, shape):
    """Number (from 1) of the key whose polygon holds the cell centre; 0 outside. geo in EPSG:3857."""
    idx = {k: i + 1 for i, k in enumerate(keys)}
    shapes = ((g, idx[k]) for g, k in zip(geo.geometry, geo[col].fillna("")) if k in idx)
    return rasterize(shapes, out_shape=shape, transform=transform, fill=0, dtype="uint16")


def quantiles(v, w, q):
    return np.quantile(v, q, weights=w, method="inverted_cdf")


def stats(v, area, valid):
    """Statistics of the valid cells of one class: v elevation (m), area cell area (km2), valid True where it counts."""
    n_all, v, w = v.size, v[valid].astype(np.float64), area[valid].astype(np.float64)
    if v.size == 0:
        return None
    p = [round(float(x)) for x in quantiles(v, w, [0, 0.1, 0.5, 0.9, 1])]
    mean = np.average(v, weights=w)
    return {
        "min": p[0], "p10": p[1], "median": p[2], "mean": round(float(mean)), "p90": p[3], "max": p[4],
        "sd": round(float(np.sqrt(np.average((v - mean) ** 2, weights=w)))),
        "area_km2": round(float(w.sum())), "n_px": int(v.size), "n_excluded": int(n_all - v.size),
        "n_neg": int((v < 0).sum()),
    }


def check_geology(geo, classes):
    """Stop on a wrong CRS, swapped axes, missing or duplicate pids, or an unknown class. geo as read (lon/lat)."""
    if geo.crs is None or geo.crs.to_epsg() != 4326:
        sys.exit(f"geology: CRS is {geo.crs}, expected EPSG:4326")
    a, b, c, d = geo.total_bounds
    if not (34 <= a < c <= 61 and 11 <= b < d <= 33.5):
        sys.exit(f"geology: bounds {geo.total_bounds} are not lon/lat of the Arabian Peninsula (axes swapped?)")
    if geo.pid.isna().any() or (geo.pid == "").any():
        sys.exit("geology: some polygons have no pid")
    if geo.pid.duplicated().any():
        sys.exit(f"geology: duplicate pids {sorted(geo.pid[geo.pid.duplicated()].unique())[:10]}")
    unknown = set(geo.level1_class) - set(classes)
    if unknown:
        sys.exit(f"classes not in units.json: {unknown}")


def check_alignment(dem, water):
    """Stop unless the below-sea-level cells fit the water best with no shift between the two rasters."""
    sea, wet = dem < 0, water > 0.5
    n = {(di, dj): int((np.roll(sea, (di, dj), (0, 1)) == wet)[2:-2, 2:-2].sum())
         for di in (-1, 0, 1) for dj in (-1, 0, 1)}
    best = max(n, key=n.get)
    if best != (0, 0):
        sys.exit(f"elevation and water rasters are misaligned: best fit at a shift of {best} cells (row, column)")


def check_area(got, want):
    """Stop if the cells of a class (km2, valid or not) do not add up to its polygons."""
    for k in want:
        d = got[k] / want[k] - 1
        print(f"{k:<40} cells {got[k]:>9.0f} km2, polygons {want[k]:>9.0f} km2, {100 * d:+.2f} %")
        if abs(d) > AREA_TOL:
            sys.exit(f"{k}: cell area differs from the polygon area by more than {100 * AREA_TOL:.0f} %")
    print()


def main():
    geo = gpd.read_file(GEOLOGY)
    classes = [c["name"] for c in json.loads(UNITS.read_text())["classes"]]
    check_geology(geo, classes)
    geo = source_geology(geo)
    labels = sorted(l for l in geo.level2_label.fillna("").unique() if l)
    polygon_area = (geo.to_crs(6933).area / 1e6).groupby(geo.level1_class).sum().to_dict()

    dem, transform = mosaic(geo.total_bounds)
    water = water_share(transform, dem.shape)
    check_alignment(dem, water)
    lon, lat = cell_centres(transform, dem.shape)
    area = np.broadcast_to(cell_area(lat, transform.a)[:, None], dem.shape)
    bad = defects(transform, dem.shape)
    valid = (water <= WATER_MAX) & ~bad

    geo = geo.to_crs(3857)
    r1 = burn(geo, "level1_class", classes, transform, dem.shape)
    r2 = burn(geo, "level2_label", labels, transform, dem.shape)
    check_area({c: float(area[r1 == i].sum()) for i, c in enumerate(classes, 1)}, polygon_area)
    on = r1 > 0
    print(f"{on.sum()} cells on the geology: {(on & (water > WATER_MAX)).sum()} left out as water, "
          f"{(on & bad & (water <= WATER_MAX)).sum()} as terrain defects\n")

    def cells(m):
        return stats(dem[m], area[m], valid[m])

    out = {
        "source": "AWS Terrain Tiles (Terrarium), z7, EPSG:3857 grid, ~1.2 km/px; water: ESA WorldCover 10 m 2021 v200",
        "geology": "geo2bg outlines, simplified; without the contacts and outlines later fitted to terrain or images",
        "method": "statistics of the cells whose centre falls inside the polygons, weighted by true cell area; cells "
                  f"with more than {100 * WATER_MAX:.0f} % water and known terrain-tile defects are left out",
        "level1": {c: cells(r1 == i) for i, c in enumerate(classes, 1)},
        "level2": {l: cells(r2 == i) for i, l in enumerate(labels, 1)},
    }
    LON, LAT = np.meshgrid(lon, lat)
    out["regions"] = REGIONS
    out["regional"] = {}
    for level, name, regions in REGIONAL:
        m = r1 == classes.index(name) + 1 if level == "level1" else r2 == labels.index(name) + 1
        rest, split = m.copy(), {}
        for reg in regions:
            a, b, c, d = REGIONS[reg]
            box = (LON >= a) & (LON < c) & (LAT >= b) & (LAT < d)
            split[reg] = cells(m & box)
            rest &= ~box
        split["rest"] = cells(rest)
        out["regional"][name] = split
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}\n")

    def table(title, d):
        cols = ["min", "p10", "median", "mean", "p90", "max", "sd", "area_km2", "n_px", "n_excluded", "n_neg"]
        print(f"{title:<40}" + "".join(f"{c:>11}" for c in cols))
        for k, s in d.items():
            print(f"{k:<40}" + "".join(f"{s[c]:>11}" for c in cols))
        print()

    table("Level 1 class", out["level1"])
    table("Level 2 label", out["level2"])
    for name, split in out["regional"].items():
        table(f"{name}, by region", {k: s for k, s in split.items() if s})

    # Sanity checks.
    L1, L2 = out["level1"], out["level2"]
    pg = L1["Paleogene-Neogene sedimentary"]["median"]
    checks = [
        ("Precambrian median > Paleogene-Neogene median + 300 m",
         L1["Precambrian basement"]["median"] > pg + 300),
        ("Cenozoic igneous median > Paleogene-Neogene median + 300 m",
         L1["Cenozoic igneous rocks"]["median"] > pg + 300),
        ("Sabkha median within ±30 m of 0", abs(L2["Sabkha"]["median"]) <= 30),
    ]
    for name, ok in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}")
    sab = L2["Sabkha"]
    print(f"      Sabkha p10 = {sab['p10']} m, median = {sab['median']} m. Coastal sabkhas sit at 0-10 m; inland\n"
          "      sabkhas (Umm as Samim, landward Sabkha Matti, Rub' al Khali interdune flats, Al Jafr playa)\n"
          "      raise the median, so a failure here is expected and is not a processing error.")


if __name__ == "__main__":
    main()
