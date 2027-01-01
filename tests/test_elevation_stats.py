"""Unit tests of scripts/04_elevation_stats.py on made-up grids with known answers. No network.

Run from the repo root:  python -m pytest tests
"""
import importlib.util
import re
from pathlib import Path

import geopandas as gpd
import numpy as np
import pytest
from pyproj import Geod, Transformer
from rasterio.transform import from_origin
from shapely.geometry import box

spec = importlib.util.spec_from_file_location("es", Path(__file__).resolve().parents[1] / "scripts/04_elevation_stats.py")
es = importlib.util.module_from_spec(spec)
spec.loader.exec_module(es)

RES = 2 * es.HALF / (es.TILE * 2**7)


def grid(lon, lat, res=RES):
    """Transform whose corner is the z7 cell corner next to lon/lat."""
    x, y = Transformer.from_crs(4326, 3857, always_xy=True).transform(lon, lat)
    return from_origin(round(x / res) * res, round(y / res) * res, res, res)


def all_true(v):
    return np.ones(len(v), dtype=bool)


def test_cell_centres_match_pyproj():
    t = grid(45, 30)
    lon, lat = es.cell_centres(t, (1500, 40))
    x, y = t.c + 39.5 * t.a, t.f + 1499.5 * t.e
    want = Transformer.from_crs(3857, 4326, always_xy=True).transform(x, y)
    assert (lon[39], lat[1499]) == pytest.approx(want, abs=1e-9)


@pytest.mark.parametrize("latitude", [0, 13, 24, 32])
def test_cell_area_matches_geodesic_area(latitude):
    t = grid(45, latitude)
    _, lat = es.cell_centres(t, (1, 1))
    to_lonlat = Transformer.from_crs(3857, 4326, always_xy=True)
    lons, lats = zip(*(to_lonlat.transform(t.c + i * t.a, t.f + j * t.e) for i, j in ((0, 0), (0, 1), (1, 1), (1, 0))))
    want = abs(Geod(ellps="WGS84").polygon_area_perimeter(lons, lats)[0]) / 1e6
    assert es.cell_area(lat, RES)[0] == pytest.approx(want, rel=1e-4)


def test_equal_weights_give_the_plain_statistics():
    v = np.arange(1, 1002, dtype=float)
    s = es.stats(v, np.full(v.size, 2.0), all_true(v))
    assert [s[k] for k in ("min", "p10", "median", "mean", "p90", "max")] == [1, 101, 501, 501, 901, 1001]
    assert s["sd"] == round(v.std()) and s["area_km2"] == 2002


def test_weights_count_as_repeated_cells():
    rng = np.random.default_rng(0)
    v, w = rng.integers(-50, 3000, 400).astype(float), rng.integers(1, 6, 400)
    repeated = np.repeat(v, w)
    a = es.stats(v, w.astype(float), all_true(v))
    b = es.stats(repeated, np.ones(repeated.size), all_true(repeated))
    for k in ("min", "p10", "median", "mean", "p90", "max", "sd"):
        assert a[k] == b[k]


def test_known_weighted_answer():
    # 100 m over 3 km2 and 500 m over 1 km2: unweighted mean 300, weighted 200; sd = sqrt(3 * 100^2 + 300^2) / 2 = 173
    s = es.stats(np.array([100.0, 500.0]), np.array([3.0, 1.0]), np.array([True, True]))
    assert (s["median"], s["mean"], s["p90"], s["sd"]) == (100, 200, 500, 173)


def test_sea_floor_is_left_out_but_land_below_sea_level_stays():
    v = np.array([-3740.0, -13.0, 0.0, 20.0])
    s = es.stats(v, np.ones(4), np.array([False, True, True, True]))
    assert (s["min"], s["n_px"], s["n_excluded"], s["n_neg"], s["area_km2"]) == (-13, 3, 1, 1, 3)


def test_class_without_valid_cells_has_no_statistics():
    assert es.stats(np.array([5.0]), np.ones(1), np.array([False])) is None


def test_water_share_places_the_coast(monkeypatch, tmp_path):
    """Made-up WorldCover: water west of 46.5°E, no tile (open sea) south of 24°N."""
    def tile(lat, lon):
        if lat < 24:
            return None
        east = lon + (np.arange(es.WATER_N) + 0.5) * 3 / es.WATER_N
        return np.broadcast_to((east < 46.5).astype(np.uint8), (es.WATER_N, es.WATER_N))
    monkeypatch.setattr(es, "water_tile", tile)
    monkeypatch.setattr(es, "WATER_CACHE", tmp_path)
    t, shape = grid(46, 24.5), (120, 100)
    share = es.water_share(t, shape)
    lon, lat = es.cell_centres(t, shape)
    half = 180 * RES / es.HALF / 2
    north = lat > 24 + half
    assert (share[np.ix_(north, lon < 46.5 - half)] == 1).all()
    assert (share[np.ix_(north, lon > 46.5 + half)] == 0).all()
    coast = np.argmin(abs(lon - 46.5))
    assert share[np.ix_(north, [coast])].mean() == pytest.approx((46.5 - lon[coast] + half) / (2 * half), abs=0.1)
    assert (share[lat < 24 - half] == 1).all()


def test_known_defects_are_marked():
    t, shape = grid(35.9, 29.1), (20, 130)
    bad = es.defects(t, shape)
    lon, lat = es.cell_centres(t, shape)
    rows = np.nonzero(bad.any(1))[0]
    assert len(rows) == 1 and lat[rows[0]] == pytest.approx(29.032, abs=0.001)
    assert lon[bad[rows[0]]].min() > 36 and lon[bad[rows[0]]].max() < 37


def test_defects_match_the_rows_the_viewer_repairs():
    """docs/app.js repairs the same zoom-7 rows that the statistics leave out."""
    js = (Path(es.ROOT) / "docs/app.js").read_text(encoding="utf-8")
    found = re.findall(r"lon: \[([\d.]+), ([\d.]+)\], rows: \{ 7: \[(\d+), (\d+)\]", js)
    assert len(found) == len(es.DEM_DEFECTS)
    for (west, east, first, last), (a, south, c, north) in zip(found, es.DEM_DEFECTS):
        y = es.HALF - (np.arange(int(first) - 2, int(last) + 3) + 0.5) * RES
        lat = np.degrees(np.arctan(np.sinh(y / es.HALF * np.pi)))
        assert ((lat >= south) & (lat <= north)).tolist() == [False] * 2 + [True] * (len(lat) - 4) + [False] * 2
        assert (float(west), float(east)) == pytest.approx((a, c), abs=0.02)


def test_misaligned_rasters_stop():
    rng = np.random.default_rng(1)
    wet = rng.random((60, 60)) > 0.5
    dem = np.where(wet, -100.0, 100.0)
    es.check_alignment(dem, wet.astype(float))
    with pytest.raises(SystemExit, match="misaligned"):
        es.check_alignment(np.roll(dem, 1, axis=0), wet.astype(float))


def test_area_difference_stops():
    es.check_area({"Jurassic": 101.0}, {"Jurassic": 100.0})
    with pytest.raises(SystemExit, match="Jurassic"):
        es.check_area({"Jurassic": 97.0}, {"Jurassic": 100.0})


def geology(pids=("AG1", "AG2"), cls=("Triassic", "Jurassic"), swap=False, crs=4326):
    shapes = [box(25, 45, 26, 46), box(26, 45, 27, 46)] if swap else [box(45, 25, 46, 26), box(46, 25, 47, 26)]
    return gpd.GeoDataFrame({"pid": pids, "level1_class": cls}, geometry=shapes, crs=crs)


def test_good_geology_passes():
    es.check_geology(geology(), ["Triassic", "Jurassic"])


@pytest.mark.parametrize("bad, message", [
    (dict(crs=3857), "CRS"), (dict(swap=True), "axes swapped"), (dict(pids=("AG1", "AG1")), "duplicate pids"),
    (dict(pids=("AG1", None)), "no pid"), (dict(cls=("Triassic", "Tertiary")), "not in units.json")])
def test_bad_geology_stops(bad, message):
    with pytest.raises(SystemExit, match=message):
        es.check_geology(geology(**bad), ["Triassic", "Jurassic"])
