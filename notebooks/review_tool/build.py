"""Build the data of the polygon review page (index.html in this folder).

Items: the polygons redrawn by contacts.REFIT, plus every polygon with status LEFT, or with an approximate
label, in data/geology_polygons_flags.csv. For each one: a relief + slope image from Terrarium tiles and the
polygons around it. The outline before the redraw comes from git (BEFORE).
Writes build/ (gitignored): index.html, items.json, img/<pid>.jpg. Publish that folder.
Answers are stored per pid in the page database (collection "reviews"); drawn outlines are lon/lat JSON text.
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
BEFORE = "90339f7"          # last commit before any ridge was redrawn
W, H = 1100, 825
HALF = C.HALF
GEOD = Geod(ellps="WGS84")

PLACES = {"AG02883": "Jebel Hafeet", "AG03597": "Ridge in the Oman interior", "AG02575": "Ridge in the UAE",
          "AG03994": "Ridge east of Jeddah", "AG05848": "Ridge in Yemen", "AG04320": "Masirah",
          "AG01838": "Valley near AlUla", "AG01877": "Valley near AlUla", "AG01889": "Hills near AlUla",
          "AG00825": "Al Jubah, Sakakah", "AG03178": "Jabal Akhdar core", "AG03203": "Jabal Akhdar core",
          "AG03222": "Jabal Akhdar core", "AG04197": "Red Sea coast"}
# issue -> (group, why it is listed, question)
ISSUES = {
    "sabkha-alula": (1, "geo2bg maps a sabkha here. Imagery showed no salt crust, so it was relabelled Alluvium and gravel. The outline also covers sandstone hills.",
                     "Is the label good enough, or should the outline be redrawn around the valley floor?"),
    "sabkha-hills": (1, "geo2bg maps a sabkha here, but imagery shows bedrock hills. It was moved to Paleozoic (Cambrian-Ordovician) because its neighbours are Cambrian sandstone. No detailed map was checked.",
                     "Do you agree with Cambrian-Ordovician?"),
    "sakakah": (1, "One polygon covers Devonian rocks in the west and Middle Cretaceous(?) in the east (USGS OFR 89-342). It is coloured Paleozoic throughout.",
                "Keep one polygon, or draw the Cretaceous part?"),
    "akhdar-core": (1, "The core of Jabal Akhdar is too simple. The Jabal Shams summit shows as Paleozoic, although Cretaceous limestone caps it.",
                    "Leave it, or draw a better outline from a larger-scale map?"),
    "sabkha-coast": (1, "Mapped as sabkha, but the terrain inside is uneven.", "Is this a sabkha?"),
    "undivided": (2, "The source gives only a very broad age for this unit.",
                  "If you know the unit, choose a class or type a label."),
    "offshore": (2, "This polygon lies mostly over the sea in the terrain data. Most of these are small islands.",
                 "Keep it, or remove it?"),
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
    both = np.vstack([np.repeat(hs[..., None], 3, 2), rgb]).astype(np.uint8)
    Image.fromarray(both).save(OUT / "img" / f"{pid}.jpg", quality=80)


def rings(geom):
    polys = [p for p in shapely.get_parts(geom) if p.geom_type == "Polygon"]
    return [[[[round(x, 5), round(y, 5)] for x, y in r.coords] for r in (p.exterior, *p.interiors)] for p in polys]


def km2(geom):
    return abs(GEOD.geometry_area_perimeter(shapely.geometry.polygon.orient(geom))[0]) / 1e6


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    (OUT / "img").mkdir(parents=True)
    g = gpd.read_file(ROOT / "docs/data/geology.geojson").set_index("pid", drop=False)
    old = gpd.read_file(io.BytesIO(subprocess.check_output(
        ["git", "show", f"{BEFORE}:docs/data/geology.geojson"], cwd=ROOT))).set_index("pid")
    table = pd.read_csv(ROOT / "data/geology_polygons_flags.csv")     # a polygon can carry two flags
    flags = table.drop_duplicates("pid").set_index("pid")

    todo = [(pid, 0, "redrawn") for pid in C.REFIT]
    for issue, (grp, *_ ) in ISSUES.items():
        todo += [(pid, grp, issue) for pid in table.pid[table.issue == issue]
                 if pid not in {t[0] for t in todo}]
    sidx = g.sindex
    items, jobs = [], []
    pool = ProcessPoolExecutor(min(4, os.cpu_count() or 1))
    for pid, grp, issue in todo:
        r = g.loc[pid]
        geom, before = r.geometry, None
        frame = geom
        facts = [["Area", f"{km2(geom):,.1f} km²"]]
        if issue == "redrawn":
            before = old.loc[pid].geometry
            frame = geom.union(before)
            a, b = before.centroid, geom.centroid
            shift = GEOD.inv(a.x, a.y, b.x, b.y)[2] / 1000
            facts = [["Area before", f"{km2(before):,.1f} km²"], ["Area now", f"{km2(geom):,.1f} km²"],
                     ["Centre moved", f"{shift:.1f} km"]]
            why = "geo2bg places this ridge beside its real position. The outline was redrawn along the foot of the slope in the terrain data. It is a terrain fit, not a mapped contact."
            ask = "Does the new outline follow the ridge?"
        else:
            _, why, ask = ISSUES[issue]
            if flags.loc[pid, "relief_p90_p10_m"] == flags.loc[pid, "relief_p90_p10_m"]:
                facts.append(["Relief inside (P90 − P10)", f"{int(flags.loc[pid, 'relief_p90_p10_m']):,} m"])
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
        items.append(dict(pid=pid, group=grp, issue=issue, place=PLACES.get(pid, ""), why=why, ask=ask, facts=facts,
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
