"""Build the data of the polygon review page (index.html in this folder), round 2.

Items: the polygons the owner marked "change" in round 1 (data/polygon_review_2026-12-29.csv), with the outline before
(git, BEFORE) and after (docs/data/geology.geojson). Images: relief and slope from Terrarium tiles, plus the Sentinel-2
picture if notebooks/redraw_polygons/src.py has been run. Writes build/ (gitignored): index.html, items.json,
img/<pid>.jpg. Publish that folder. Answers are stored in the page database as reviews/r2-<pid>; round 1 is reviews/<pid>.
"""
import io
import json
import math
import os
import shutil
import subprocess
import sys
import threading
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import requests
import shapely
from PIL import Image
from pyproj import Geod

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import contacts as C  # noqa: E402

OUT = HERE / "build"
CACHE = ROOT / "data" / "interim" / "terrarium"
BEFORE = "0445a0c"          # last commit before the polygons were redrawn
W, H = 1100, 825
HALF = C.HALF
GEOD = Geod(ellps="WGS84")

DATE = "2026-12-29"
REVIEW = ROOT / f"data/polygon_review_{DATE}.csv"          # the owner's answers of round 1
SHAPES = ROOT / "scripts/polygon_shapes.geojson"
SAT = ROOT / "data/interim/redraw/sat"                     # written by notebooks/redraw_polygons/src.py
SAT_FROM = {"AG03222": "AG03178", "AG03203": "AG03178"}      # the wider picture covers the whole dome
PLACES = {"AG01838": "Valley near AlUla", "AG01877": "Valley near AlUla", "AG01889": "Hills near AlUla",
          "AG03178": "Jabal Akhdar, Jurassic", "AG03203": "Jabal Akhdar, Permian-Triassic", "AG03222": "Jabal Akhdar, Paleozoic core",
          "AG03076": "Saih Hatat", "AG04197": "Red Sea coast north of Jeddah"}
# method -> (group, what was done, question)
METHODS = {
    "island": (0, "Redrawn around the land seen in satellite land cover (ESA WorldCover, 10 m).", "Does the outline fit the island?"),
    "reef": (0, "There is no dry land here in the satellite land cover, only shallow reef. The outline follows the bright shallow water in the satellite image. Approximate.",
             "Keep this as a reef, or remove it?"),
    "coast": (1, "This coastal strip was drawn a few kilometres out at sea. The strip and the coast beside it were moved onto the real shoreline.",
              "Does the strip now sit on the coast?"),
    "terrain": (1, "Redrawn along the landform in the elevation data, checked against satellite images. It is a terrain fit, not a mapped contact.",
                "Does the outline follow the landform?"),
    "traced": (2, "Approximate. Traced by eye on satellite colour ratios and relief, not taken from a detailed geological map.",
               "Is this good enough for a regional map?"),
}
NOTES = {
    "AG01643": "This polygon and its neighbour AG01625 are two parts of one real island, so AG01625 was trimmed too.",
    "AG06447": "The source calls this unit Quaternary (Q), but these islets are probably volcanic. The class was not changed.",
    "AG03222": "The core now has two parts: the main bowl and the Ghubrah bowl to the east. The Jabal Shams summit is now Cretaceous.",
    "AG03178": "Shown as a band about 1 km wide, wider than on the ground in places, so that it stays visible.",
}
KEPT = {
    "AG02379": ("Not changed. There is open water here, with no land or reef within about 5 km in the satellite data.", "Remove this polygon?"),
    "AG01889": ("Not changed. No separate landform shows here, and the neighbours have the same class and label, so its outline is not drawn on the map.", "Leave it as it is?"),
}


def merc(lon, lat):
    return HALF * lon / 180, HALF * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)) / math.pi


def lonlat(x, y):
    return x / HALF * 180, math.degrees(2 * math.atan(math.exp(y / HALF * math.pi)) - math.pi / 2)


def tile(z, x, y):
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / f"{z}_{x}_{y}.png"
    if not p.exists():
        for attempt in range(4):
            try:
                r = requests.get(C.URL.format(z=z, x=x, y=y), timeout=60)
                r.raise_for_status()
                break
            except requests.RequestException:
                if attempt == 3:
                    raise
        tmp = p.with_suffix(f".{os.getpid()}.{threading.get_ident()}.tmp")
        tmp.write_bytes(r.content)
        tmp.replace(p)      # atomic: several processes share the cache
    v = np.asarray(Image.open(p).convert("RGB"), dtype=np.float32)
    return v[..., 0] * 256 + v[..., 1] + v[..., 2] / 256 - 32768


def dem_window(ext, z):
    """Elevation on the image grid (W x H, Web Mercator), bilinear from zoom z."""
    res = 2 * HALF / (256 * 2 ** z)
    x0, y0, x1, y1 = ext
    a, b = int((x0 + HALF) / res // 256), int((x1 + HALF) / res // 256)
    c, d = int((HALF - y1) / res // 256), int((HALF - y0) / res // 256)
    jobs = [(z, x, y) for y in range(c, d + 1) for x in range(a, b + 1)]
    with ThreadPoolExecutor(12) as ex:
        tiles = list(ex.map(lambda t: tile(*t), jobs))
    n = b - a + 1
    big = Image.fromarray(np.vstack([np.hstack(tiles[i * n:(i + 1) * n]) for i in range(d - c + 1)]))
    box = ((x0 + HALF) / res - a * 256, (HALF - y1) / res - c * 256,
           (x1 + HALF) / res - a * 256, (HALF - y0) / res - c * 256)
    return np.asarray(big.resize((W, H), Image.BICUBIC, box=box), dtype=np.float32)


def render(pid, ext, lat):
    ground = (ext[2] - ext[0]) / W * math.cos(math.radians(lat))      # m per pixel
    z = min(12, math.ceil(math.log2(2 * HALF / 256 / ((ext[2] - ext[0]) / W)) - 0.6))
    dem = dem_window(ext, z)
    gy, gx = np.gradient(dem, ground)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    f = 2.0 * max(1, (ground / 30) ** 0.35)
    sl, asp = np.arctan(np.hypot(gx, gy) * f), np.arctan2(-gx, gy)
    s45 = math.sqrt(0.5)
    hs = s45 * np.cos(sl) + s45 * np.sin(sl) * np.cos(math.radians(315) - asp)
    hs = np.clip(55 + 235 * np.clip(hs, 0, 1), 0, 255)
    stops = [0, 3, 6, 12, 25, 45]
    cols = np.array([[250, 250, 248], [232, 232, 226], [250, 196, 112], [222, 110, 48], [130, 36, 40], [50, 10, 40]])
    rgb = np.stack([np.interp(slope, stops, cols[:, k]) for k in range(3)], -1)
    parts = [np.repeat(hs[..., None], 3, 2), rgb]
    sat = SAT / f"{SAT_FROM.get(pid, pid)}.npz"
    if sat.exists():
        z = np.load(sat)
        (bx0, by0, bx1, by1), pic = z["b"], z["rgb"]
        n = pic.shape[0]
        gap = pic.max(-1) == 0                 # no Sentinel-2 picture here: show ESA WorldCover land (tan) and water (blue)
        pic = np.where(gap[..., None], np.where(((z["wc"] == 80) | (z["wc"] == 0))[..., None], (40, 62, 92), (226, 200, 150)), pic)
        lon = np.array([lonlat(x, 0)[0] for x in np.linspace(ext[0], ext[2], W)])
        lt = np.array([lonlat(0, y)[1] for y in np.linspace(ext[3], ext[1], H)])
        c, r = ((lon - bx0) / (bx1 - bx0) * n).astype(int), ((by1 - lt) / (by1 - by0) * n).astype(int)
        img = pic[np.clip(r, 0, n - 1)][:, np.clip(c, 0, n - 1)].astype(float)
        img[(r < 0) | (r >= n)] = 200
        img[:, (c < 0) | (c >= n)] = 200
        parts.append(img)
    both = np.vstack(parts).astype(np.uint8)
    Image.fromarray(both).save(OUT / "img" / f"{pid}.jpg", quality=80)


def rings(geom):
    polys = [p for p in shapely.get_parts(geom) if p.geom_type == "Polygon"]
    return [[[[round(x, 5), round(y, 5)] for x, y in r.coords] for r in (p.exterior, *p.interiors)] for p in polys]


def km2(geom):
    return sum(abs(GEOD.geometry_area_perimeter(shapely.geometry.polygon.orient(p))[0]) for p in shapely.get_parts(geom)) / 1e6


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    (OUT / "img").mkdir(parents=True)
    g = gpd.read_file(ROOT / "docs/data/geology.geojson").set_index("pid", drop=False)
    old = gpd.read_file(io.BytesIO(subprocess.check_output(
        ["git", "show", f"{BEFORE}:docs/data/geology.geojson"], cwd=ROOT))).set_index("pid")
    review = pd.read_csv(REVIEW, keep_default_na=False).query("decision == 'change'").set_index("pid")
    method = {f["properties"]["pid"]: f["properties"]["method"] for f in json.loads(SHAPES.read_text())["features"]}
    todo = sorted(((pid, METHODS[method[pid]][0] if pid in method else 3, method.get(pid, "kept")) for pid in review.index),
                  key=lambda t: (t[1], t[0]))
    sidx = g.sindex
    items, jobs = [], []
    pool = ProcessPoolExecutor(min(4, os.cpu_count() or 1))
    for pid, grp, issue in todo:
        r = g.loc[pid]
        geom, before = r.geometry, None
        frame = geom
        if issue == "kept":
            why, ask = KEPT[pid]
            facts = [["Area", f"{km2(geom):,.2f} km²"]]
        else:
            before = old.loc[pid].geometry
            frame = geom.union(before)
            a, b = before.centroid, geom.centroid
            facts = [["Area before", f"{km2(before):,.2f} km²"], ["Area now", f"{km2(geom):,.2f} km²"],
                     ["Centre moved", f"{GEOD.inv(a.x, a.y, b.x, b.y)[2] / 1000:.1f} km"]]
            _, why, ask = METHODS[issue]
            sat = SAT / f"{pid}.npz"
            gap = sat.exists() and (np.load(sat)["rgb"].max(-1) == 0).mean() > .1 and issue != "traced"
            why = " ".join(filter(None, [why, NOTES.get(pid), gap and "Flat blue and tan fill gaps in the satellite picture with land-cover data (water and land)."]))
        x0, y0, x1, y1 = frame.bounds
        lat = (y0 + y1) / 2
        (mx0, my0), (mx1, my1) = merc(x0, y0), merc(x1, y1)
        w = max((mx1 - mx0) * 1.7, (my1 - my0) * 1.7 * W / H, 9000 / math.cos(math.radians(lat)))
        cx, cy = (mx0 + mx1) / 2, (my0 + my1) / 2
        ext = (cx - w / 2, cy - w * H / W / 2, cx + w / 2, cy + w * H / W / 2)
        jobs.append(pool.submit(render, pid, ext, lat))
        a, b = lonlat(cx - w * .52, cy - w * H / W * .52), lonlat(cx + w * .52, cy + w * H / W * .52)
        box = shapely.box(*a, *b)
        tol = (b[0] - a[0]) / 5000
        near = []
        for i in sidx.query(box, predicate="intersects"):
            q = g.iloc[i]
            c = q.geometry if q.pid == pid else shapely.intersection(shapely.simplify(q.geometry, tol), box)
            rr = rings(c)
            if rr:
                near.append([q.pid, q.GLG, q.level1_class, q.level2_label or "", rr])
        p = geom.representative_point()
        items.append(dict(pid=pid, group=grp, issue=issue, place=PLACES.get(pid, ""), why=why, ask=ask, facts=facts, sat=(SAT / f"{pid}.npz").exists(),
                          said=review.comment[pid],
                          ext=[round(v, 1) for v in ext], at=[round(p.x, 5), round(p.y, 5)],
                          before=rings(before) if before is not None else None, near=near))
        print(grp, issue, pid, facts, len(near), flush=True)
    for j in jobs:
        j.result()          # raises if a render failed
    pool.shutdown()
    items.sort(key=lambda d: d["group"])
    (OUT / "items.json").write_text(
        "[\n" + ",\n".join(json.dumps(d, ensure_ascii=False, separators=(",", ":")) for d in items) + "\n]\n")
    shutil.copy(HERE / "index.html", OUT / "index.html")
    print(len(items), "items;", (OUT / "items.json").stat().st_size, "bytes items.json;",
          sum(p.stat().st_size for p in (OUT / "img").iterdir()), "bytes images")


if __name__ == "__main__":
    main()
