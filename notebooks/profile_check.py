"""Check of the elevation profile when terrain tiles fail, with made-up tiles, so every expected value is known.

Serve the site first:  python -m http.server -d docs 8000
Then:                  python notebooks/profile_check.py            (or only one half: ... profile_check.py desktop | phone)
Prints one PASS/FAIL line per check and exits with status 1 if one failed. Takes about a minute.

Every Terrarium request is answered here: each tile is flat, at a height set per test, or fails. Covered: all tiles,
some, none; real 0 m and negative heights (on land and at sea); tiles that fail at first and then load; a tile that
does not exist; the repair of the two bad strips of the real tiles; Retry; a new line while an old one is loading; a geology file that fails; the warning in Arabic on a phone.
Screenshots: ui_profile_gap, ui_profile_gap_ar_phone.
"""
import json
import math
import re
import struct
import sys
import zlib
from collections import Counter
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "http://localhost:8000/"
OUT = Path(__file__).resolve().parent
CHROMIUM = "/opt/pw-browsers/chromium" if Path("/opt/pw-browsers/chromium").is_file() else None
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
CLICK = """(ll) => { const q = map.project(ll), r = map.getCanvas().getBoundingClientRect();
  map.fire(new maplibregl.MapMouseEvent('click', map, new MouseEvent('click', { clientX: r.left + q.x, clientY: r.top + q.y }))); return true; }"""
STATE = """() => { const svg = document.querySelector('#prof-chart svg'), w = document.getElementById('prof-warn'); return {
  h: (prof.data || []).map((d) => d.h), x: (prof.data || []).map((d) => d.x), cls: [...new Set((prof.data || []).map((d) => d.cls))],
  info: document.getElementById('prof-info').textContent, warn: w.hidden ? '' : document.getElementById('prof-warn-text').textContent,
  retry: !!document.getElementById('prof-retry').offsetParent, chart: !!svg, gaps: svg ? svg.querySelectorAll('.gap').length : 0,
  pieces: svg ? svg.querySelector('.ln').getAttribute('d').split('M').length - 1 : 0, hint: document.getElementById('prof-hint').textContent }; }"""
# West-east line on the Shield, about 200 km: sampled at z9, where it crosses these three tile columns.
LINE, Z, COLS = ([43.0, 21.0], [44.9, 21.0]), 9, (317, 318, 319)
HALF = sys.argv[1] if len(sys.argv) > 1 else "all"   # the halves share nothing, so they can run side by side
results, errors = [], []


def check(name, ok, **info):
    results.append((name, bool(ok)))
    print("PASS" if ok else "FAIL", name, json.dumps(info, ensure_ascii=False), flush=True)


def png(height):
    """A 256 x 256 Terrarium tile, flat or with one height per row: height = R * 256 + G + B / 256 - 32768."""
    def row(h):
        v = round((h + 32768) * 256)
        return b"\0" + bytes((v >> 16, v >> 8 & 255, v & 255)) * 256
    rows = b"".join(map(row, height)) if isinstance(height, list) else row(height) * 256
    part = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
    return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">2I5B", 256, 256, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(rows)) + part(b"IEND", b"")


class Tiles:
    """Answers the tile requests. answer(z, x, y, n) gives a height, an HTTP status as 'HTTP 503', 'drop' or 'hold'; n counts requests."""

    def __init__(self, page):
        self.seen, self.held = Counter(), []
        self.answer = lambda *_: 100
        page.route("**/elevation-tiles-prod/terrarium/**", self.serve)

    def serve(self, route):
        z, x, y = map(int, re.search(r"/(\d+)/(\d+)/(\d+)\.png", route.request.url).groups())
        self.seen[z, x, y] += 1
        a = self.answer(z, x, y, self.seen[z, x, y])
        if a == "hold":
            self.held.append(route)
        else:
            self.reply(route, a)

    @staticmethod
    def reply(route, a):
        cors = {"access-control-allow-origin": "*"}
        if a == "drop":
            route.abort("connectionfailed")
        elif isinstance(a, str):
            route.fulfill(status=int(a.split()[1]), headers=cors)
        else:
            route.fulfill(status=200, content_type="image/png", headers=cors, body=png(a))

    def use(self, page, answer):
        page.evaluate("resetProfile(); tileCache.clear()")
        self.seen.clear()
        self.answer = answer

    def column(self, x):
        return [n for (z, c, _), n in self.seen.items() if z == Z and c == x]


def draw(page, line=LINE):
    for ll in line:
        page.evaluate(CLICK, ll)


def finish(page):
    page.wait_for_function("prof.pts.length === 2 && !prof.busy", timeout=60_000)
    return page.evaluate(STATE)


def col(lon):
    return math.floor((lon + 180) / 360 * 2**Z)


def by_column(heights):
    """One answer per tile column of LINE at z9; 100 m everywhere else (the map's own terrain)."""
    return lambda z, x, y, n: heights.get(x, 100) if z == Z else 100


def as_expected(s, heights):
    """Every sample has the height of its tile, and null where the tile failed."""
    return len(s["h"]) == 400 and all(h == (None if isinstance(heights[col(x)], str) else heights[col(x)]) for h, x in zip(s["h"], s["x"]))


def span(info):
    return re.search(r"· (\S+) to (\S+) m ·", info).groups()


def open_site(browser, url=URL, **kw):
    page = browser.new_page(**kw)
    page.on("pageerror", lambda e: errors.append(str(e)))
    tiles = Tiles(page)
    page.goto(url)
    page.wait_for_function("typeof map !== 'undefined' && map.getSource('profile') && map.isSourceLoaded('geology')", timeout=120_000)
    page.evaluate("openProfile()")
    return page, tiles


def repair(page, tiles):
    """Made-up slope of 1 m per pixel row, with -5,000 m in the bad strips: the strips must be back on the slope."""
    strips = page.evaluate("TERRAIN_DEFECTS")
    wrong, unmapped = [], []
    for s in strips:
        lon = sum(s["lon"]) / 2
        for z, (a, b) in ((int(z), r) for z, r in s["rows"].items()):
            x, y = math.floor((lon + 180) / 360 * 2**z), a // 256
            slope = [1000 + r - (6000 + r if a <= y * 256 + r <= b else 0) for r in range(256)]
            tiles.use(page, lambda *k, want=(z, x, y), h=slope: h if k[:3] == want else 100)
            got = page.evaluate("""async ([z, x, y]) => { const d = (await getTile(z, x, y)).data, [c0, c1] = terrainDefects(z, x, y)[0], c = c0 + c1 >> 1;
              return Array.from({ length: 256 }, (_, r) => { const i = (r * 256 + c) * 4; return d[i] * 256 + d[i + 1] + d[i + 2] / 256 - 32768; }); }""", [z, x, y])
            if any(abs(h - 1000 - r) > 0.01 for r, h in enumerate(got)):
                wrong.append([z, x, y])
            url = f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
            if page.evaluate("(u) => repairedTileRequest(u)?.url", url) != f"repaired://{z}/{x}/{y}":
                unmapped.append([z, x, y])
    other = page.evaluate("(u) => repairedTileRequest(u) ?? null", "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/9/318/225.png")
    check("bad strips of the terrain tiles are interpolated at zoom 7-15; only those tiles take the detour",
          len(strips) == 2 and not wrong and not unmapped and other is None, wrong=wrong, unmapped=unmapped)

    # The 3D terrain itself, not only the readout: real request path of the map, over the north-west strip.
    bad = {int(z): r for z, r in strips[0]["rows"].items()}
    tiles.use(page, lambda z, x, y, n: [-5000 if z in bad and bad[z][0] <= y * 256 + r <= bad[z][1] else 800 for r in range(256)])
    page.evaluate("map.jumpTo({ center: [36.5, 29.031], zoom: 9.2, pitch: 0, bearing: 0 })")
    page.wait_for_function("map.loaded() && map.areTilesLoaded()", timeout=60_000)
    got = page.evaluate("""() => { const e = map.terrain.exaggeration, out = [];
      for (let la = 29.02; la < 29.045; la += .001) out.push(map.terrain.getElevationForLngLatZoom(new maplibregl.LngLat(36.5, la), 9) / e);
      return out; }""")
    check("the 3D terrain is drawn from the repaired tile", all(abs(h - 800) < 1 for h in got) and any(z in bad and y == bad[z][0] // 256 for z, _, y in tiles.seen),
          lowest=min(got), highest=max(got))


PART = {317: 500, 318: "HTTP 503", 319: 300}   # the middle column fails


def desktop(browser):
    page, tiles = open_site(browser, viewport={"width": 1400, "height": 900})
    full = {317: 500, 318: 800, 319: 300}

    page.route("**/data/geology.geojson", lambda r: r.abort())
    tiles.use(page, by_column(full))
    draw(page)
    s = finish(page)
    page.unroute("**/data/geology.geojson")
    page.click("#prof-retry")
    s2 = finish(page)
    check("geology file fails: message instead of an endless 'Sampling', and Retry draws the profile",
          "geology" in s["warn"] and not s["chart"] and s["hint"] == "" and as_expected(s2, full) and not s2["warn"], warning=s["warn"])

    tiles.use(page, by_column(full))
    draw(page)
    s = finish(page)
    check("all tiles load: every sample drawn, no warning", as_expected(s, full) and span(s["info"]) == ("300", "800") and not s["warn"] and not s["retry"]
          and s["gaps"] == 0 and s["pieces"] == 1, heading=s["info"])

    tiles.use(page, by_column(PART))
    draw(page)
    s = finish(page)
    valid = sum(h is not None for h in s["h"])
    check("one tile fails: a gap, not 0 m; heights, share and warning leave it out",
          as_expected(s, PART) and 0 < valid < 400 and span(s["info"]) == ("300", "500") and f"{valid * 100 // 400}%" in s["warn"] and s["retry"]
          and s["gaps"] == 1 and s["pieces"] == 2, heading=s["info"], warning=s["warn"], valid=valid)
    check("a failing tile is asked for three times, a good one once", set(tiles.column(318)) == {3} and set(tiles.column(317)) == {1},
          failing=tiles.column(318), good=tiles.column(317))
    hit = page.locator("#prof-chart svg .hit").bounding_box()
    gap = (s["h"].index(None) + 20) / 399
    page.mouse.move(hit["x"] + hit["width"] * gap, hit["y"] + hit["height"] / 2)
    hint = page.evaluate(STATE)["hint"]
    dot = page.evaluate("document.querySelector('#prof-chart .hover circle').getAttribute('visibility')")
    check("reading the gap says there is no elevation, and still names the geology", re.fullmatch(r"[\d.,]+ km · No elevation data · \S.*", hint) and dot == "hidden", hint=hint)
    page.screenshot(path=OUT / "ui_profile_gap.png")
    tiles.seen.clear()
    tiles.answer = by_column(full)
    page.focus("#prof-retry")
    page.keyboard.press("Enter")
    s = finish(page)
    focus = page.evaluate("document.activeElement.id")
    check("Retry fetches only the missing tile, completes the profile and keeps the focus in the window",
          as_expected(s, full) and not s["warn"] and s["gaps"] == 0 and tiles.column(318) and not tiles.column(317) and focus == "profile", focus=focus)

    zero = {317: 0, 318: "HTTP 503", 319: 40}
    tiles.use(page, by_column(zero))
    draw(page)
    s = finish(page)
    check("real 0 m is kept and told apart from a missing tile", as_expected(s, zero) and s["h"].count(0) > 50 and span(s["info"]) == ("0", "40"),
          zeros=s["h"].count(0), missing=s["h"].count(None))

    low = {317: -50, 318: -20, 319: 10}
    tiles.use(page, by_column(low))
    draw(page)
    s = finish(page)
    check("negative heights on land are kept, with their geology", as_expected(s, low) and "Sea" not in s["cls"] and not s["warn"], classes=s["cls"], heading=s["info"])
    tiles.use(page, lambda *_: -700)
    draw(page, ([37.6, 20.5], [38.1, 20.5]))
    s = finish(page)
    check("negative heights offshore are sea", set(s["h"]) == {-700} and s["cls"] == ["Sea"], classes=s["cls"])

    tiles.use(page, lambda z, x, y, n: "drop" if z == Z else 100)
    draw(page)
    s = finish(page)
    tiles.answer = by_column(full)
    page.click("#prof-retry")
    s2 = finish(page)
    check("no tile loads: a message and Retry, no chart; Retry then draws it", "No terrain data" in s["warn"] and s["retry"] and not s["chart"] and s["info"] == ""
          and as_expected(s2, full) and not s2["warn"], warning=s["warn"])

    tiles.use(page, lambda z, x, y, n: ("drop" if n == 1 else full.get(x, 100)) if z == Z else 100)
    draw(page)
    s = finish(page)
    check("tiles that fail once load on the second attempt, without a warning", as_expected(s, full) and not s["warn"] and {n for x in COLS for n in tiles.column(x)} == {2})

    none = {317: 500, 318: "HTTP 404", 319: 300}
    tiles.use(page, by_column(none))
    draw(page)
    s = finish(page)
    check("a tile that does not exist is asked for once", as_expected(s, none) and set(tiles.column(318)) == {1}, requests=tiles.column(318))

    tiles.use(page, lambda z, x, y, n: "hold" if z == Z and x in COLS else 250 if z == Z else 100)
    draw(page)
    page.wait_for_function("prof.busy")
    page.wait_for_timeout(300)
    draw(page, ([46.0, 24.0], [47.9, 24.0]))
    s = finish(page)
    held = len(tiles.held)
    for r in tiles.held:
        tiles.reply(r, 999)
    page.wait_for_timeout(1000)
    after = page.evaluate(STATE)
    check("a new line drawn while the first is loading is not overwritten by it", held > 0 and set(s["h"]) == {250} and after["h"] == s["h"] and after["x"] == s["x"]
          and after["info"] == s["info"], held_tiles=held)
    repair(page, tiles)
    page.close()


def phone(browser):
    page, tiles = open_site(browser, URL + "?lang=ar", viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    tiles.use(page, by_column(PART))
    draw(page)
    s = finish(page)
    page.evaluate("document.querySelector('#prof-chart svg').focus()")
    fit = page.evaluate("""() => { const b = document.getElementById('profile').getBoundingClientRect(), r = document.getElementById('prof-retry').getBoundingClientRect();
      return { inside: b.left >= 0 && b.right <= innerWidth && b.bottom <= innerHeight && r.left >= b.left && r.right <= b.right, share: Math.round(b.height / innerHeight * 100) }; }""")
    page.screenshot(path=OUT / "ui_profile_gap_ar_phone.png")
    tiles.use(page, lambda z, x, y, n: "HTTP 404" if z == Z else 100)
    draw(page)
    s2 = finish(page)
    missing = page.evaluate("[...untranslated]")
    arabic = re.compile(r"[\u0600-\u06ff]")
    check("phone, Arabic: warnings translated and inside the screen", arabic.search(s["warn"]) and arabic.search(s2["warn"]) and arabic.search(page.inner_text("#prof-retry"))
          and not missing and fit["inside"] and fit["share"] <= 50, warning=s["warn"], untranslated=missing[:5], **fit)
    page.close()


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROMIUM, args=ARGS)
    for name, part in [("desktop", desktop), ("phone", phone)]:
        if HALF not in ("all", name):
            continue
        try:
            part(browser)
        except Exception as e:  # noqa: BLE001
            check(f"{name}: ran to the end", False, error=str(e)[:400])
    browser.close()
check("no script errors", not errors, errors=errors[:5])
failed = [n for n, ok in results if not ok]
print(f"SUMMARY {len(results) - len(failed)}/{len(results)} passed", json.dumps(failed, ensure_ascii=False))
sys.exit(1 if failed else 0)
