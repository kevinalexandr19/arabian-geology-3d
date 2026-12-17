"""Check: sensitivity of the elevation stats to the Terrarium sampling zoom (z6, z7, z8).

Reruns the scripts/04_elevation_stats.py sampling with Z as a parameter and writes to
data/interim/elev_sens/ (gitignored): elev_stats_z{6,7,8}.json (adds IQR and a combined
"Harrats (all)"), poly_px.csv (pixels per polygon per zoom) and comparison.csv.
docs/data/elev_stats.json is never written. Also checks that z7 reproduces it exactly.
Run from the repo root: python notebooks/elev_sensitivity.py  (z8 downloads ~300 tiles)
"""
import importlib.util, json, sys
from pathlib import Path
import numpy as np, pandas as pd, geopandas as gpd
from rasterio.features import rasterize
from rasterio.transform import from_origin

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("es", ROOT / "scripts/04_elevation_stats.py")
es = importlib.util.module_from_spec(spec); spec.loader.exec_module(es)
OUTD = ROOT / "data/interim/elev_sens"; OUTD.mkdir(parents=True, exist_ok=True)
es.CACHE.mkdir(parents=True, exist_ok=True)

def ext_stats(v):
    s = es.stats(v)
    if s is None: return None
    q = np.percentile(v, [25, 75]); s["iqr"] = round(float(q[1] - q[0]))
    return s

geo0 = gpd.read_file(es.GEOLOGY)
geo = geo0.to_crs(3857)
geo["area_km2"] = geo0.to_crs(6933).area / 1e6
classes = [c["name"] for c in json.loads(es.UNITS.read_text())["classes"]]
labels = sorted(l for l in geo.level2_label.fillna("").unique() if l)
poly = pd.DataFrame({"pid": geo.pid, "level1_class": geo.level1_class,
                     "level2_label": geo.level2_label.fillna(""), "area_km2": geo.area_km2.round(2)})

for Z in (6, 7, 8):
    es.Z = Z
    lon0, lat0, lon1, lat1 = geo0.total_bounds
    x0, y0 = es.lonlat_to_tile(lon0, lat1, Z); x1, y1 = es.lonlat_to_tile(lon1, lat0, Z)
    nx, ny = x1 - x0 + 1, y1 - y0 + 1
    dem = np.empty((ny * 256, nx * 256), dtype=np.float32)
    for j in range(ny):
        for i in range(nx):
            dem[j*256:(j+1)*256, i*256:(i+1)*256] = es.get_tile(x0 + i, y0 + j)
    res = 2 * es.HALF / (256 * 2**Z)
    tr = from_origin(-es.HALF + x0*256*res, es.HALF - y0*256*res, res, res)
    def burn(col, keys):
        idx = {k: i+1 for i, k in enumerate(keys)}
        sh = ((g, idx[k]) for g, k in zip(geo.geometry, geo[col].fillna("")) if k in idx)
        return rasterize(sh, out_shape=dem.shape, transform=tr, fill=0, dtype="uint16")
    r1, r2 = burn("level1_class", classes), burn("level2_label", labels)
    rp = rasterize(((g, i+1) for i, g in enumerate(geo.geometry)), out_shape=dem.shape,
                   transform=tr, fill=0, dtype="uint32")
    out = {"zoom": Z, "res_m": res, "tiles": nx*ny, "level1": {}, "level2": {}}
    for i, c in enumerate(classes, 1): out["level1"][c] = ext_stats(dem[r1 == i])
    for i, l in enumerate(labels, 1): out["level2"][l] = ext_stats(dem[r2 == i])
    hl = [i for i, l in enumerate(labels, 1) if l.startswith("Harrats")]
    out["level2"]["Harrats (all)"] = ext_stats(dem[np.isin(r2, hl)])
    (OUTD / f"elev_stats_z{Z}.json").write_text(json.dumps(out, indent=1) + "\n")
    cnt = np.bincount(rp.ravel(), minlength=len(geo) + 1)[1:]
    poly[f"px_z{Z}"] = cnt
    print(f"z{Z}: {nx*ny} tiles, {res:.0f} m/px, mosaic {dem.shape}")
poly.to_csv(OUTD / "poly_px.csv", index=False)

# ---- Comparison ----
R = ROOT; D = OUTD
S = {z: json.loads((D / f"elev_stats_z{z}.json").read_text()) for z in (6, 7, 8)}
committed = json.loads((R / "docs/data/elev_stats.json").read_text())

# 1. z7 reproduces committed file?
keys = ["min", "p10", "median", "p90", "max", "n_px", "n_neg"]
bad = [(lvl, k, f) for lvl in ("level1", "level2") for k, v in committed[lvl].items()
       for f in keys if v[f] != S[7][lvl][k][f]]
print("z7 vs committed elev_stats.json mismatches:", bad or "none")

rows = []
SEL2 = ["Harrats (Quaternary)", "Harrats (Oligocene-Quaternary)", "Harrats (all)", "Sabkha"]
for lvl, names in (("level1", list(S[7]["level1"])), ("level2", SEL2)):
    for n in names:
        for z in (6, 7, 8):
            s = S[z][lvl][n]
            rows.append(dict(name=n, z=z, n_px=s["n_px"], min=s["min"], p10=s["p10"], median=s["median"],
                             p90=s["p90"], max=s["max"], iqr=s["iqr"]))
t = pd.DataFrame(rows)
b = t[t.z == 7].set_index("name")
t["d_med"] = t["median"] - t["name"].map(b["median"]); t["d_iqr"] = t.iqr - t["name"].map(b["iqr"])
t["d_med_pct"] = (100 * t.d_med / t["name"].map(b["median"]).abs()).round(1)
t["d_iqr_pct"] = (100 * t.d_iqr / t["name"].map(b["iqr"])).round(1)
t["d_p10"] = t.p10 - t["name"].map(b["p10"]); t["d_p90"] = t.p90 - t["name"].map(b["p90"]); t["d_max"] = t["max"] - t["name"].map(b["max"])
t["flag"] = ((t.d_med.abs() > 50) | (t.d_med_pct.abs() > 10) | (t.d_iqr.abs() > 50) | (t.d_iqr_pct.abs() > 10)) & (t.z != 7)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print(t.to_string(index=False))
t.to_csv(D / "comparison.csv", index=False)

# 2. Under-sampled polygons
p = pd.read_csv(D / "poly_px.csv")
print("\nPolygons with 0 pixels at z7, by class:")
z0 = p[p.px_z7 == 0]
print(z0.groupby("level1_class").agg(n=("pid", "size"), area_km2=("area_km2", "sum")).round(0))
print("total polygons", len(p), "| zero px z6/z7/z8:", (p.px_z6 == 0).sum(), (p.px_z7 == 0).sum(), (p.px_z8 == 0).sum())
cls_area = p.groupby("level1_class").area_km2.sum()
print("\nShare of class area in polygons with 0 px at z7 / <5 px at z7 (%):")
print(pd.DataFrame({"zero": 100 * z0.groupby("level1_class").area_km2.sum() / cls_area,
                    "lt5": 100 * p[p.px_z7 < 5].groupby("level1_class").area_km2.sum() / cls_area}).round(1).fillna(0))
for lab in ["Harrats (Quaternary)", "Harrats (Oligocene-Quaternary)", "Sabkha"]:
    q = p[p.level2_label == lab]
    print(f"\n{lab}: {len(q)} polygons, {q.area_km2.sum():.0f} km2; 0 px at z7: {(q.px_z7==0).sum()} "
          f"({q[q.px_z7==0].area_km2.sum():.0f} km2); <5 px at z7: {(q.px_z7<5).sum()}")
print("\nLargest polygons with <5 px at z7 (likely narrow strips):")
print(p[(p.px_z7 < 5)].sort_values("area_km2", ascending=False).head(12).to_string(index=False))
# Elongation: area per z8 pixel vs expected. Strips = px_z8 / px_z7 far from 4
p["ratio87"] = p.px_z8 / p.px_z7.where(p.px_z7 > 0)
print("\nTriassic and Jurassic polygons by z7 px:")
for c in ["Triassic", "Jurassic"]:
    q = p[p.level1_class == c]
    print(c, "n", len(q), "area", round(q.area_km2.sum()), "| px z6/z7/z8", q.px_z6.sum(), q.px_z7.sum(), q.px_z8.sum(),
          "| polys with <5 px at z7:", (q.px_z7 < 5).sum())
