"""M2: simplify the peninsula geology for the web, without dissolving, and export GeoJSON.

Input:  data/interim/geology_peninsula.gpkg   (from 01_download.py; one row per pid)
Output: docs/data/geology.geojson             (EPSG:4326; pid, GLG, level1_class, level1_colour, level2_label)
        docs/data/contacts.geojson            (boundary lines the viewer draws from zoom 8, see contact_lines)
        data/geology_source_outlines.geojson  (outlines of every polygon that steps 4-6 changed, as they were before,
                                               with the steps that changed it; source_geology() puts them back)

Steps
1. coverage_clean: geo2bg's neighbouring polygons share edges geometrically but not vertex-for-vertex,
   so they are not a valid coverage and simplifying them separately would open gaps. GEOS CoverageCleaner
   snaps/nodes shared edges (snap 1e-6 deg ~ 0.1 m; slivers < 1e-4 deg wide merged). Area change is
   negligible (checked below).
2. coverage_simplify: topology-preserving simplification of each polygon; shared edges are simplified
   once, so neighbours stay gap- and overlap-free. Every pid is kept.
3. Coordinates rounded to PRECISION decimals (1e-4 deg ~ 11 m, far below TOLERANCE).
4. Bedrock/alluvium contacts at mountain fronts are moved to the foot of the slope in the terrain
   (scripts/contacts.py; regions and parameters there). Junctions stay fixed, so the result is still a
   coverage and every pid keeps one polygon. Adjusted polygons get contact_adjusted = 1. The unadjusted
   version is saved to data/interim/geology_web_unadjusted.gpkg. Skip with --no-adjust.
5. Isolated ridges mapped beside their real position (contacts.REFIT: Jebel Hafeet) are redrawn along the
   foot of the slope; the polygon around them takes up the difference. Also skipped by --no-adjust.
   --refit-only applies just this step to the published GeoJSON (no data/interim needed).
6. Outlines from the owner's review of 2026-12-29 (scripts/polygon_shapes.geojson, made by
   notebooks/redraw_polygons/) replace the polygons with those pids. The file is one patch: it holds the redrawn
   polygons and the neighbours that gave or took ground, so all of it is applied or none. Skipped by --no-adjust.
   --shapes-only applies just this step to the published GeoJSON.

Steps 4-6 fit outlines to the terrain or to satellite images. They are for display: statistics that compare geology
with elevation use source_geology(), which has none of them (04_elevation_stats.py).

Checks (script stops if any fails): file < 8 MB; pid set == data/geology_polygons.csv; no empty or
invalid geometries; output is a valid coverage (no overlaps, shared edges identical); the union of all
polygons has no new holes beyond MAX_NEW_HOLES_KM2 (no gaps opened between neighbours).
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

import contacts

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "interim" / "geology_peninsula.gpkg"
POLY_TABLE = ROOT / "data" / "geology_polygons.csv"
OUT = ROOT / "docs" / "data" / "geology.geojson"
LINES = ROOT / "docs" / "data" / "contacts.geojson"
OVERRIDES = ROOT / "scripts/polygon_overrides.csv"
UNADJUSTED = ROOT / "data" / "interim" / "geology_web_unadjusted.gpkg"   # before/after maps

TOLERANCE = 0.004  # deg (~400 m); coverage_simplify tolerance
PRECISION = 4  # decimals kept in the GeoJSON
MAX_MB = 8.0
MAX_NEW_HOLES_KM2 = 0.01   # the review outlines leave two slivers of 0.002 and 0.003 km2 between redrawn neighbours
FIELDS = ["pid", "GLG", "level1_class", "level1_colour", "level2_label"]
SHAPES = ROOT / "scripts" / "polygon_shapes.geojson"
SOURCE = ROOT / "data" / "geology_source_outlines.geojson"
# 1 = contact moved to the foot of the slope; 2 = redrawn from terrain and satellite images; 3 = traced on images, approximate
FLAG = "contact_adjusted"
SHAPE_FLAG = {"neighbour": 0, "traced": 3}   # every other method: 2
EQUAL_AREA = 6933


def round_coords(geoms: np.ndarray, decimals: int) -> np.ndarray:
    # Deterministic per-vertex rounding: identical shared vertices stay identical.
    out = shapely.transform(geoms, lambda xy: np.round(xy, decimals))
    bad = ~shapely.is_valid(out)
    if bad.any():  # rare self-touch after rounding; make_valid keeps the polygon
        out[bad] = shapely.make_valid(out[bad], method="structure", keep_collapsed=False)
    return out


def area_km2(geoms) -> np.ndarray:
    return gpd.GeoSeries(geoms, crs=4326).to_crs(EQUAL_AREA).area.to_numpy() / 1e6


def contact_lines(geoms, gdf) -> dict:
    """Boundaries that mean something: between polygons with a different code or label, plus the outer edge.

    geo2bg merged many 1963 units, so about a third of the shared boundary separates two polygons with the same
    code and label; drawn, it looks like a geological contact. The polygons keep their pids; only the lines go.
    One MultiLineString per pair of Level 1 classes (a, b), so the legend toggles can filter it."""
    rings, poly = shapely.get_rings(geoms, return_index=True)
    xy, r = shapely.get_coordinates(rings, return_index=True)
    k = np.flatnonzero(r[1:] == r[:-1])
    ij = np.round(xy * 10**PRECISION).astype(np.int64)
    p, q = ij[k], ij[k + 1]
    swap = (p[:, 0] > q[:, 0]) | ((p[:, 0] == q[:, 0]) & (p[:, 1] > q[:, 1]))
    p[swap], q[swap] = q[swap], p[swap].copy()
    s = pd.DataFrame(np.hstack([p, q]), columns=["x0", "y0", "x1", "y1"])
    s["i"] = poly[r[k]]
    s = s[(s.x0 != s.x1) | (s.y0 != s.y1)]
    e = s.groupby(["x0", "y0", "x1", "y1"]).i.agg(["min", "max", "size"]).reset_index()
    assert e["size"].max() <= 2, "a boundary segment is shared by more than two polygons"
    unit = (gdf["GLG"] + "|" + gdf["level2_label"].fillna("")).to_numpy()
    cls = gdf["level1_class"].to_numpy()
    lo, hi = e["min"].to_numpy(), e["max"].to_numpy()
    # A polygon corrected by hand keeps its source code, so compare it with its neighbours by class and label only.
    named = (gdf["level1_class"] + "|" + gdf["level2_label"].fillna("")).to_numpy()
    fixed = gdf["pid"].isin(pd.read_csv(OVERRIDES)["pid"]).to_numpy()
    same = (unit[lo] == unit[hi]) | ((fixed[lo] | fixed[hi]) & (named[lo] == named[hi]) & gdf["level2_label"].fillna("").ne("").to_numpy()[lo])
    keep = (e["size"].to_numpy() == 1) | ~same
    seg = shapely.linestrings(e[["x0", "y0", "x1", "y1"]].to_numpy().reshape(-1, 2, 2) / 10**PRECISION)
    print(f"Contact lines: {keep.sum():,} of {len(e):,} boundary segments kept (the rest separate identical units)")
    pairs = pd.Series([tuple(sorted(c)) for c in zip(cls[lo], cls[hi])])
    feats = []
    for (a, b), idx in pairs[keep].groupby(pairs[keep]).groups.items():
        line = shapely.line_merge(shapely.multilinestrings(seg[idx]))
        feats.append({"type": "Feature", "properties": {"a": a, "b": b}, "geometry": shapely.geometry.mapping(line)})
    return {"type": "FeatureCollection", "features": feats}


def write_geojson(props, geoms) -> None:
    feats = [{"type": "Feature", "properties": p, "geometry": shapely.geometry.mapping(g)} for p, g in zip(props, geoms)]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w") as f:
        json.dump({"type": "FeatureCollection", "features": feats}, f, separators=(",", ":"))


def apply_shapes(geoms, pids, flags):
    """Replace the polygons listed in SHAPES; returns new geometries and flags."""
    out, flags, at = np.asarray(geoms, dtype=object).copy(), np.asarray(flags, dtype=int).copy(), {p: i for i, p in enumerate(pids)}
    feats = json.loads(SHAPES.read_text())["features"]
    for f in feats:
        i, m = at[f["properties"]["pid"]], f["properties"]["method"]
        out[i] = shapely.geometry.shape(f["geometry"])
        flags[i] = SHAPE_FLAG.get(m, 2) or flags[i]
    print(f"Review outlines applied: {len(feats)} polygons, {sum(f['properties']['method'] != 'neighbour' for f in feats)} of them redrawn")
    return out, flags


def differs(a, b) -> np.ndarray:
    return ~shapely.equals_exact(shapely.normalize(a), shapely.normalize(b), 0)


def write_source(pids, before, steps: dict, keep: dict | None = None) -> None:
    """Save the outlines that polygons had before steps 4-6. steps: pid -> names of the steps that changed it.
    keep: features already in the file (--refit-only, --shapes-only); their outlines stay, their steps are added to."""
    feats, at = dict(keep or {}), {p: i for i, p in enumerate(pids)}
    for p, new in steps.items():
        if p in feats:
            new = feats[p]["properties"]["changed_by"].split("+") + list(new)
        geom = feats[p]["geometry"] if p in feats else shapely.geometry.mapping(before[at[p]])
        feats[p] = {"type": "Feature", "properties": {"pid": p, "changed_by": "+".join(dict.fromkeys(new))}, "geometry": geom}
    lines = ",\n".join(json.dumps(feats[p], separators=(",", ":")) for p in sorted(feats))
    SOURCE.write_text('{"type":"FeatureCollection","features":[\n' + lines + "\n]}\n")
    print(f"Wrote {SOURCE.relative_to(ROOT)}: {len(feats)} outlines, {SOURCE.stat().st_size / 1e6:.2f} MB")


def read_source() -> dict:
    return {f["properties"]["pid"]: f for f in json.loads(SOURCE.read_text())["features"]}


def shape_steps() -> dict:
    """pid -> "review:<method>" for the polygons in SHAPES."""
    return {f["properties"]["pid"]: f"review:{f['properties']['method']}" for f in json.loads(SHAPES.read_text())["features"]}


def source_geology(published: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """The published polygons with the outlines of geo2bg (simplified, step 2): nothing fitted to terrain or images."""
    src, out = read_source(), published.copy()
    missing = set(src) - set(out.pid)
    assert not missing, f"pids in {SOURCE.name} that are not in the geology: {sorted(missing)[:10]}"
    geoms = np.array([shapely.geometry.shape(src[p]["geometry"]) if p in src else g for p, g in zip(out.pid, out.geometry)], dtype=object)
    assert shapely.is_valid(geoms).all() and shapely.coverage_is_valid(geoms), "the source outlines are not a valid coverage"
    return out.set_geometry(gpd.GeoSeries(geoms, index=out.index, crs=out.crs))


def shapes_only() -> None:
    fc = json.loads(OUT.read_text())["features"]
    props = [f["properties"] for f in fc]
    before = np.array([shapely.geometry.shape(f["geometry"]) for f in fc], dtype=object)
    after, flags = apply_shapes(before, [p["pid"] for p in props], [p.get(FLAG, 0) for p in props])
    assert shapely.is_valid(after).all() and shapely.coverage_is_valid(after), "output is not a valid coverage"
    for p, v in zip(props, flags):
        if v:
            p[FLAG] = int(v)
    write_geojson(props, after)
    LINES.write_text(json.dumps(contact_lines(after, pd.DataFrame(props)), separators=(",", ":")))
    method, pids = shape_steps(), [p["pid"] for p in props]
    write_source(pids, before, {p: [method[p]] for p, d in zip(pids, differs(before, after)) if d}, read_source())
    print(f"Updated {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1e6:.2f} MB) and {LINES.relative_to(ROOT)}; "
          f"total area {area_km2(before).sum():,.0f} -> {area_km2(after).sum():,.0f} km2")
    assert OUT.stat().st_size / 1e6 < MAX_MB


def refit_only() -> None:
    fc = json.loads(OUT.read_text())["features"]
    props = [f["properties"] for f in fc]
    before = np.array([shapely.geometry.shape(f["geometry"]) for f in fc], dtype=object)
    after, done = contacts.refit(before, [p["pid"] for p in props])
    assert shapely.is_valid(after).all() and shapely.coverage_is_valid(after), "output is not a valid coverage"
    assert abs(area_km2(after).sum() - area_km2(before).sum()) < 0.01, "total area changed"
    for i in np.flatnonzero(done):
        props[i][FLAG] = 1
    write_geojson(props, after)
    LINES.write_text(json.dumps(contact_lines(after, pd.DataFrame(props)), separators=(",", ":")))
    write_source([p["pid"] for p in props], before,
                 {p["pid"]: ["ridge"] for p, d in zip(props, differs(before, after)) if d}, read_source())
    print(f"Updated {OUT.relative_to(ROOT)} ({OUT.stat().st_size / 1e6:.2f} MB) and {LINES.relative_to(ROOT)}")
    assert OUT.stat().st_size / 1e6 < MAX_MB


def main() -> None:
    gdf = gpd.read_file(SRC)
    assert gdf.crs.to_epsg() == 4326, gdf.crs
    geoms = gdf.geometry.to_numpy()
    n_in = shapely.get_num_coordinates(geoms).sum()
    print(f"Input: {len(gdf)} polygons, {n_in:,} vertices; valid coverage: {shapely.coverage_is_valid(geoms)}")

    cleaned = shapely.coverage_clean(geoms, gap_width=1e-4, snapping_distance=1e-6)
    a0, a1 = area_km2(geoms), area_km2(cleaned)
    print(f"Cleaned: valid coverage {shapely.coverage_is_valid(cleaned)}; "
          f"max per-polygon area change {np.abs(a1 - a0).max():.4f} km2")

    simple = shapely.coverage_simplify(cleaned, TOLERANCE, simplify_boundary=True)
    simple = round_coords(simple, PRECISION)

    # 4. DEM-guided adjustment of bedrock/alluvium contacts at mountain fronts (scripts/contacts.py)
    gpd.GeoDataFrame(gdf[FIELDS], geometry=simple, crs=4326).to_file(UNADJUSTED, driver="GPKG")
    a_before = area_km2(simple)
    source, steps = simple.copy(), {p: [] for p in gdf["pid"]}
    if "--no-adjust" in sys.argv:
        adjusted = np.zeros(len(simple), bool)
        print("Contact adjustment skipped (--no-adjust)")
    else:
        print("Adjusting bedrock/alluvium contacts to the foot of slope (z10 Terrarium):")
        simple, adjusted, _ = contacts.adjust(simple, gdf["level1_class"], gdf["level2_label"].fillna(""))
        for p in gdf["pid"][differs(source, simple)]:
            steps[p].append("contact")
        moved = simple
        simple, redrawn = contacts.refit(simple, gdf["pid"])
        for p in gdf["pid"][differs(moved, simple)]:
            steps[p].append("ridge")
        adjusted = (adjusted | redrawn).astype(int)
        d = area_km2(simple) - a_before
        print(f"  polygons changed: {int((adjusted > 0).sum())}; area moved between polygons: "
              f"{np.abs(d).sum() / 2:,.0f} km2; total area change {d.sum():+.2f} km2")
        simple, adjusted = apply_shapes(simple, gdf["pid"], adjusted)
        method, final = shape_steps(), differs(source, simple)
        for p in gdf["pid"][final]:
            steps[p] += [method[p]] if p in method else []

    # --- checks -------------------------------------------------------------------------------
    assert not shapely.is_empty(simple).any(), "empty geometry after simplification"
    assert shapely.is_valid(simple).all(), "invalid geometry after simplification"
    assert set(shapely.get_type_id(simple)) <= {3, 6}, "non-polygonal output"
    assert shapely.coverage_is_valid(simple), "output is not a valid coverage (overlap/edge mismatch)"
    # Gaps: compare holes in the union before and after (excluded H2O/U units are legitimate holes).
    u_in = shapely.coverage_union_all(cleaned)
    u_out = shapely.coverage_union_all(simple)
    def holes(u):
        rings = [shapely.polygons(h) for part in shapely.get_parts(u) for h in part.interiors]
        return len(rings), float(area_km2(rings).sum()) if rings else 0.0
    (n_in_holes, km_in), (n_out_holes, km_out) = holes(u_in), holes(u_out)
    new_gap_area = area_km2([shapely.difference(u_in, u_out)])[0]
    print(f"Union holes before/after: {n_in_holes} ({km_in:.3f} km2)/{n_out_holes} ({km_out:.3f} km2); "
          f"area in input not covered by output: {new_gap_area:.1f} km2 "
          f"(coastline/hole simplification, not inter-polygon gaps)")
    assert km_out <= km_in + MAX_NEW_HOLES_KM2, "gaps opened between polygons"
    tot0, tot1 = a0.sum(), area_km2(simple).sum()
    print(f"Total area {tot0:,.0f} -> {tot1:,.0f} km2 ({100 * (tot1 - tot0) / tot0:+.3f} %)")

    ref = pd.read_csv(POLY_TABLE)
    assert len(ref) == len(gdf) and set(ref.pid) == set(gdf.pid), "pid set differs from geology_polygons.csv"

    # --- export -------------------------------------------------------------------------------
    props = gdf[FIELDS].astype(object).where(gdf[FIELDS].notna(), "").to_dict("records")
    for p, a in zip(props, adjusted):
        if a:
            p[FLAG] = int(a)
    write_geojson(props, simple)
    if "--no-adjust" not in sys.argv:
        write_source(gdf["pid"], source, {p: steps[p] for p in gdf["pid"][final]})

    LINES.write_text(json.dumps(contact_lines(simple, gdf), separators=(",", ":")))
    print(f"Wrote {LINES.relative_to(ROOT)}: {LINES.stat().st_size / 1e6:.2f} MB")

    mb = OUT.stat().st_size / 1e6
    n_out = shapely.get_num_coordinates(simple).sum()
    print(f"\nTolerance: {TOLERANCE} deg (~{TOLERANCE * 111:.2f} km); coordinates rounded to {PRECISION} decimals")
    print(f"Vertices: {n_in:,} -> {n_out:,}")
    print(f"Wrote {OUT.relative_to(ROOT)}: {len(props)} features, {mb:.2f} MB")
    assert mb < MAX_MB, f"geology.geojson is {mb:.2f} MB (limit {MAX_MB} MB)"

    # Re-read check: what the viewer will get
    back = gpd.read_file(OUT)
    assert len(back) == len(ref) and set(back.pid) == set(ref.pid)
    assert back.is_valid.all() and not back.is_empty.any()
    assert [c for c in back.columns if c != FLAG] == FIELDS + ["geometry"], list(back.columns)
    print("Checks passed: pid set matches data/geology_polygons.csv; no empty/invalid geometries; "
          "valid coverage (no overlaps/gaps).")


if __name__ == "__main__":
    refit_only() if "--refit-only" in sys.argv else shapes_only() if "--shapes-only" in sys.argv else main()
