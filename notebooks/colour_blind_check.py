"""Colour-vision check of the eight Level 1 colours.

Simulates full protanopia, deuteranopia and tritanopia (Machado et al. 2009, severity 1.0, linear RGB) and measures
the CIEDE2000 difference of all 28 class pairs, twice: the legend colours, and the colours as drawn on the map (fill
opacity 0.75 over the page background). Pairs are read together with how many kilometres of boundary the two classes
share on the map (docs/data/geology.geojson), because a similar pair matters most where the classes touch.

LIMIT is a working threshold for this map, not a standard: below it, two fills are hard to tell apart when they are
not side by side, e.g. when matching a polygon to the legend.

Run from the repo root: python notebooks/colour_blind_check.py
Writes notebooks/colour_blind_check.csv and notebooks/colour_blind_check.png.
"""
import itertools
import json
from pathlib import Path

import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd
import shapely

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
LIMIT = 15
PROPOSED = {"Cretaceous": "#097F08"}   # candidate, not applied: colours are the owner's decision (CLAUDE.md)
OPACITY, BACKGROUND = 0.75, "#d7dde2"   # DEFAULT_OPACITY and the page background in docs/app.js
CVD = {
    "normal": np.eye(3),
    "protan": np.array([[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]]),
    "deutan": np.array([[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]]),
    "tritan": np.array([[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]]),
}


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255


def to_linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def simulate(c, kind):
    return to_srgb(CVD[kind] @ to_linear(c))


def lab(c):
    M = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
    t = M @ to_linear(c) / np.array([0.95047, 1.0, 1.08883])
    f = np.where(t > (6 / 29) ** 3, np.cbrt(t), t / (3 * (6 / 29) ** 2) + 4 / 29)
    return np.array([116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])])


def de2000(p, q):
    (L1, a1, b1), (L2, a2, b2) = p, q
    Cm = (np.hypot(a1, b1) + np.hypot(a2, b2)) / 2
    G = 0.5 * (1 - np.sqrt(Cm**7 / (Cm**7 + 25**7)))
    a1, a2 = a1 * (1 + G), a2 * (1 + G)
    C1, C2 = np.hypot(a1, b1), np.hypot(a2, b2)
    h1, h2 = np.degrees(np.arctan2(b1, a1)) % 360, np.degrees(np.arctan2(b2, a2)) % 360
    dh = 0 if C1 * C2 == 0 else (h2 - h1 + 180) % 360 - 180
    dH = 2 * np.sqrt(C1 * C2) * np.sin(np.radians(dh / 2))
    Lm, Cm = (L1 + L2) / 2, (C1 + C2) / 2
    hm = h1 + h2 if C1 * C2 == 0 else (h1 + dh / 2) % 360
    T = (1 - 0.17 * np.cos(np.radians(hm - 30)) + 0.24 * np.cos(np.radians(2 * hm))
         + 0.32 * np.cos(np.radians(3 * hm + 6)) - 0.20 * np.cos(np.radians(4 * hm - 63)))
    SL = 1 + 0.015 * (Lm - 50) ** 2 / np.sqrt(20 + (Lm - 50) ** 2)
    SC, SH = 1 + 0.045 * Cm, 1 + 0.015 * Cm * T
    RT = -2 * np.sqrt(Cm**7 / (Cm**7 + 25**7)) * np.sin(np.radians(60 * np.exp(-((hm - 275) / 25) ** 2)))
    l, c, h = (L2 - L1) / SL, (C2 - C1) / SC, dH / SH
    return float(np.sqrt(l * l + c * c + h * h + RT * c * h))


def shared_km():
    g = gpd.read_file(ROOT / "docs/data/geology.geojson").to_crs(6933)
    v, cls = g.geometry.values, g.level1_class.values
    i, j = shapely.STRtree(v).query(v, predicate="intersects")
    k = (i < j) & (cls[i] != cls[j])
    i, j = i[k], j[k]
    b = shapely.boundary(v)
    d = pd.DataFrame({"p": [tuple(sorted(x)) for x in zip(cls[i], cls[j])],
                      "km": shapely.length(shapely.intersection(b[i], b[j])) / 1e3})
    return d.groupby("p").km.sum()


def main():
    # Reference pairs from Sharma et al. (2005), Table 1
    for p, q, want in [((50, 2.6772, -79.7751), (50, 0, -82.7485), 2.0425), ((50, 2.5, 0), (73, 25, -18), 27.1492),
                       ((2.0776, 0.0795, -1.1350), (0.9033, -0.0636, -0.5514), 0.9082)]:
        assert abs(de2000(p, q) - want) < 1e-4, (p, q, de2000(p, q))
    classes = {c["name"]: c["colour"] for c in json.loads((ROOT / "docs/data/units.json").read_text())["classes"]}
    bg = rgb(BACKGROUND)
    looks = {"legend": {n: rgb(c) for n, c in classes.items()},
             "map": {n: OPACITY * rgb(c) + (1 - OPACITY) * bg for n, c in classes.items()}}
    km = shared_km()
    rows = []
    for a, b in itertools.combinations(classes, 2):
        r = {"class_a": a, "class_b": b, "shared_boundary_km": round(km.get(tuple(sorted((a, b))), 0))}
        for look, cols in looks.items():
            for kind in CVD:
                r[f"{look}_{kind}"] = round(de2000(lab(simulate(cols[a], kind)), lab(simulate(cols[b], kind))), 1)
        r["map_worst"] = min(r[f"map_{k}"] for k in CVD)
        rows.append(r)
    t = pd.DataFrame(rows).sort_values("map_worst")
    t.to_csv(OUT / "colour_blind_check.csv", index=False)
    pd.set_option("display.width", 250)
    print(f"Pairs below {LIMIT} on the map in at least one kind of vision:")
    print(t[t.map_worst < LIMIT].to_string(index=False))
    for k in CVD:
        r = t.loc[t[f"map_{k}"].idxmin()]
        print(f"{k:7} pairs < {LIMIT}: {(t[f'map_{k}'] < LIMIT).sum()}; closest: {r.class_a} / {r.class_b} = {r[f'map_{k}']}")

    # The candidate change: every pair that involves a changed class, before and after
    new = {**looks["map"], **{n: OPACITY * rgb(c) + (1 - OPACITY) * bg for n, c in PROPOSED.items()}}
    print(f"\nCandidate {PROPOSED}: worst difference on the map over the four kinds of vision")
    for a, b in itertools.combinations(classes, 2):
        if a in PROPOSED or b in PROPOSED:
            w = [min(de2000(lab(simulate(s[a], k)), lab(simulate(s[b], k))) for k in CVD) for s in (looks["map"], new)]
            print(f"  {a} / {b}: {w[0]:.1f} -> {w[1]:.1f}")

    fig, ax = plt.subplots(figsize=(11, 4.2))
    for y, kind in enumerate(CVD):
        for x, (n, c) in enumerate(looks["map"].items()):
            ax.add_patch(plt.Rectangle((x, -y), 1, 0.92, color=simulate(c, kind)))
    for x, n in enumerate(classes):
        ax.text(x + 0.5, 1.05, n.replace(" (Arabian Shield)", "").replace(" ", "\n"), ha="center", va="bottom", fontsize=8)
    for y, n in enumerate(["Normal", "Protanopia", "Deuteranopia", "Tritanopia"]):
        ax.text(-0.1, -y + 0.46, n, ha="right", va="center")
    ax.set(xlim=(-1.3, 8), ylim=(-3.1, 1.9))
    ax.axis("off")
    fig.savefig(OUT / "colour_blind_check.png", dpi=130, bbox_inches="tight")


if __name__ == "__main__":
    main()
