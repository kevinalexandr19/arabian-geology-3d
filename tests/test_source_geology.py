"""The statistics must not use outlines that were fitted to the terrain. Reads the committed files only; no network.

Run from the repo root:  python -m pytest tests
"""
import importlib.util
import json
from pathlib import Path

import geopandas as gpd
import pytest
import shapely

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("es", ROOT / "scripts/04_elevation_stats.py")
es = importlib.util.module_from_spec(spec)
spec.loader.exec_module(es)


def features(path):
    return json.loads((ROOT / path).read_text())["features"]


@pytest.fixture(scope="module")
def published():
    return gpd.read_file(es.GEOLOGY)


@pytest.fixture(scope="module")
def source(published):
    return es.source_geology(published)


@pytest.fixture(scope="module")
def history():
    return {f["properties"]["pid"]: f["properties"]["changed_by"] for f in features("data/geology_source_outlines.geojson")}


def test_only_the_recorded_polygons_differ(published, source, history):
    same = shapely.equals(published.geometry.values, source.geometry.values)
    assert set(published.pid[~same]) == set(history)
    assert source.drop(columns="geometry").equals(published.drop(columns="geometry"))


def test_every_adjusted_polygon_has_a_source_outline(published, history):
    flagged = set(published.pid[published.contact_adjusted.fillna(0) > 0])
    assert flagged and flagged <= set(history)


def test_every_review_outline_is_in_the_history(history):
    for f in features("scripts/polygon_shapes.geojson"):
        p = f["properties"]
        assert f"review:{p['method']}" in history[p["pid"]].split("+"), p["pid"]


def test_every_redrawn_outline_says_so_in_the_popup(published):
    """contact_adjusted drives the Outline line of the popup: 2 = redrawn, 3 = traced."""
    flag = published.set_index("pid").contact_adjusted
    method = {f["properties"]["pid"]: f["properties"]["method"] for f in features("scripts/polygon_shapes.geojson")}
    assert {"AG01625", "AG05072", "AG05755"} <= {p for p, m in method.items() if m != "neighbour"}
    for p, m in method.items():
        if m != "neighbour":
            assert flag[p] == (3 if m == "traced" else 2), p


def test_redrawn_ridge_is_back_in_its_source_position(published, source):
    """Jebel Hafeet was moved 4.6 km onto its ridge; the statistics use the place where geo2bg has it."""
    a, b = (g.set_index("pid").to_crs(6933).geometry["AG02883"].centroid for g in (published, source))
    assert 4000 < a.distance(b) < 5500


def test_statistics_use_the_source_outlines():
    areas = json.loads(es.OUT.read_text())["level1"]
    src = es.source_geology(gpd.read_file(es.GEOLOGY))
    km2 = src.to_crs(6933).area.groupby(src.level1_class).sum() / 1e6
    # Triassic: 10,351 km2 in the source, 10,662 km2 on the map. Left-out cells are added back (cells are ~1.2 km2).
    t = areas["Triassic"]
    whole = t["area_km2"] * (1 + t["n_excluded"] / t["n_px"])
    assert whole == pytest.approx(km2["Triassic"], rel=0.01)
