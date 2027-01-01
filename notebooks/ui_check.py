"""Interface check, desktop (1400 x 900) and phone (390 x 844).

Serve the site first:  python -m http.server -d docs 8000
Then:                  python notebooks/ui_check.py            (or only one half: ... ui_check.py desktop | phone)
Prints one PASS/FAIL line per check, with the measured values, writes the screenshots listed below to notebooks/
and exits with status 1 if a check failed. With software rendering the run takes about seven minutes for each half (every
frame of the terrain takes more than a second). The 3D view itself (exaggeration, shading, Orbit, popups against point-in-polygon) is
checked by view3d_check.py.

Checked: loading message, intro card, sources and attribution, cursor readout against the terrain tile (at 16x
and at 1.5x), legend toggles, the three windows (elevation statistics against data/elev_stats.json, stratigraphic
column, about), overlay toggles, popup, Explore lists and cards, tour (start, automatic advance, stop,
Prev / Next, bookmarks, Home), profile tool, and the same interface at phone width, where a place must end in the
middle of the map below its card. Keyboard alone, at both widths: tab order, names and focus rings, windows, cards,
tour, map buttons, popup and profile at the crosshair, and MapLibre's own arrow keys. Share of the screen that the
panel, windows and cards take on phones (two upright sizes and sideways).

Expected values that do not come from the viewer are written out here: the eight Level 1 classes and colours
(CLAUDE.md), the Terrarium decoding (TERRARIUM), the profile sampling zoom and two published elevations.

Screenshots: ui_loading, ui_first_view, ui_panel_open, ui_stats_window, ui_strat_column, ui_about_window,
ui_overlays_home, ui_tour_shield, ui_tour_platform, ui_explore_volcano, ui_profile_asir, ui_phone_first_view,
ui_phone_panel, ui_phone_about, ui_phone_tour_prevnext, ui_phone_place_*, ui_phone_profile_hajar, ui_phone_sideways.
"""

import json
import math
import re
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "http://localhost:8000/"
OUT = Path(__file__).resolve().parent
CHROMIUM = "/opt/pw-browsers/chromium" if Path("/opt/pw-browsers/chromium").is_file() else None
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
errors, dropped, results, not_idle = [], [], [], []

# Level 1 classes and colours as decided by the owner (CLAUDE.md), in legend order.
CLASSES = [
    ("Precambrian basement", "#E8456B"),
    ("Paleozoic", "#9DBF95"),
    ("Triassic", "#8B3A9A"),
    ("Jurassic", "#2BA6C9"),
    ("Cretaceous", "#097F08"),
    ("Paleogene-Neogene sedimentary", "#EE8E4A"),
    ("Cenozoic igneous rocks", "#D9B400"),
    ("Neogene-Quaternary surficial deposits", "#F5EFAA"),
]
VOLCANICS = "Cenozoic igneous rocks"
# Level 2 features drawn in the second chart of the statistics window (keys of elev_stats.json).
L2_KEYS = ["Yemen traps (Oligocene-Miocene)", "Harrats (Oligocene-Quaternary)", "Alluvium and gravel", "Eolian sand",
           "Neogene-Quaternary gravels", "Sabkha"]
# Published elevations (m) and tolerance: the tiles are about 30 m data, so a summit reads low.
REFERENCE = [("Jabal Shams", 57.2629, 23.2370, 3009, 75), ("Riyadh", 46.7, 24.65, 600, 50)]
ATTRIBUTION = ["Natural Earth", "USGS OFR 97-470B", "OpenStreetMap contributors", "Mapzen Terrain Tiles",
               "Smithsonian Global Volcanism Program", "Bird (2003)"]
CREDITS = ["USGS Open-File Report 97-470-B", "AWS Terrain Tiles", "OpenStreetMap contributors", "ODbL", "Natural Earth",
           "Smithsonian Global Volcanism Program", "PB2002", "MapLibre GL JS"]
TERRARIUM_URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
OVERLAYS = {"sites": ["sites", "sites-label"], "volcs": ["volcs", "volcs-label"], "plates": ["plates", "plates-conv", "plates-casing"]}
READOUT = re.compile(r"^(\d{1,2}\.\d{4})° [NS], (\d{1,3}\.\d{4})° [EW] · (−?[\d,]+) m$")
PROFILE_INFO = re.compile(r"^([\d,.]+) km · (−?[\d,]+) to (−?[\d,]+) m · vertical exaggeration ≈ [\d,.]+×$")


def is_dropped(m):
    """A download from another server (tiles, glyphs, MapLibre) cut off by the network, not refused with an HTTP status."""
    return m.text.startswith("Failed to load resource: net::ERR_") and not m.location["url"].startswith(URL)


def still_failing(urls):
    """Dropped downloads are tried again: a passing network fault is only reported, a dead address is an error."""
    bad = []
    for u in dict.fromkeys(urls):
        try:
            urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).close()
        except OSError as e:
            bad.append(f"{u}: {e}")
    return bad


def watch(page):
    page.set_default_timeout(120_000)   # a click waits for rendered frames, which take seconds on a CI machine without a GPU
    page.on("console", lambda m: m.type == "error" and (dropped if is_dropped(m) else errors).append(m.location["url"] if is_dropped(m) else m.text))
    page.on("pageerror", lambda e: errors.append(str(e)))


def check(name, ok, **info):
    results.append((name, bool(ok)))
    print("PASS" if ok else "FAIL", name, json.dumps(info, ensure_ascii=False), flush=True)


def run(name, part, *args):
    """A part that raises (timeout, missing element) counts as one failed check; the parts after it still run."""
    try:
        part(*args)
    except Exception as e:  # noqa: BLE001
        check(f"{name}: ran to the end", False, error=str(e).strip().splitlines()[0][:300])


def near(a, b, tol):
    return abs(a - b) <= tol


def num(s):
    """'1,234' or '−12' (the viewer prints a real minus sign) -> int."""
    return int(s.replace(",", "").replace("−", "-"))


def rgb(colour):
    h = colour.lstrip("#")
    return "rgb({}, {}, {})".format(*(int(h[i:i + 2], 16) for i in (0, 2, 4)))


def js_round(v):
    return math.floor(v + 0.5)


def km_between(a, b):
    r = math.pi / 180
    h = math.sin((b[1] - a[1]) * r / 2) ** 2 + math.cos(a[1] * r) * math.cos(b[1] * r) * math.sin((b[0] - a[0]) * r / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def profile_zoom(km):
    """Tile zoom the profile tool samples at, by line length (README, Elevation profile)."""
    return 12 if km < 25 else 11 if km < 60 else 10 if km < 150 else 9 if km < 350 else 8 if km < 800 else 7


# Idle = camera still and no tile still loading (three polls in a row), then MapLibre's own 'idle' event.
# mapIdle is false if that event does not come within a minute (map.loaded() stuck).
IDLE = """(limit) => new Promise((res) => {
  const t0 = performance.now();
  const busy = () => Object.values(map.style.sourceCaches).some((sc) => Object.values(sc._tiles).some((t) => t.state === 'loading'));
  const done = (mapIdle) => res({ ms: Math.round(performance.now() - t0), mapIdle });
  let quiet = 0;
  const poll = () => {
    quiet = (!map.isMoving() && !busy()) ? quiet + 1 : 0;
    if (performance.now() - t0 > limit) return done(false);
    if (quiet < 3) return setTimeout(poll, 200);
    const giveUp = setTimeout(() => done(false), 60000);
    map.once('idle', () => { clearTimeout(giveUp); done(true); });
    map.triggerRepaint();
  };
  poll();
})"""

# Elevation of a point decoded here from its Terrarium tile: the readout and the profile are checked against the
# tile, not against the viewer's own function.
TERRARIUM = """async ([lng, lat, z, url]) => {
  const n = 2 ** z, s = Math.sin(lat * Math.PI / 180);
  const fx = (lng + 180) / 360 * n, fy = (0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * n;
  const x = Math.floor(fx), y = Math.floor(fy);
  const img = await createImageBitmap(await (await fetch(url.replace('{z}', z).replace('{x}', x).replace('{y}', y))).blob());
  const g = new OffscreenCanvas(img.width, img.height).getContext('2d');
  g.drawImage(img, 0, 0);
  const d = g.getImageData(Math.min(img.width - 1, Math.floor((fx - x) * img.width)), Math.min(img.height - 1, Math.floor((fy - y) * img.height)), 1, 1).data;
  return d[0] * 256 + d[1] + d[2] / 256 - 32768;
}"""

# The point under the last pointer event, from the map's own event.
HOOK = """() => {
  if (window.__hook) return;
  window.__hook = true;
  const rec = (e) => { window.__ll = e.lngLat.toArray(); };
  map.on('mousemove', rec);
  map.on('click', rec);
}"""
# The readout on screen belongs to that event (coordinates to four decimals) and has its elevation.
SETTLED = """() => {
  const ll = window.__ll, t = document.getElementById('readout').textContent, f = (v) => Math.abs(v).toFixed(4);
  return !!ll && / m$/.test(t) && t.startsWith(f(ll[1]) + '°') && t.includes(', ' + f(ll[0]) + '°');
}"""

STYLE = """() => { const s = map.getStyle(); return {
  sources: Object.fromEntries(Object.entries(s.sources).map(([k, v]) => [k, v.type === 'geojson' ? (typeof v.data === 'string' ? v.data : 'inline') : `${v.type}:${(v.tiles || [v.url]).join(',')}`])),
  layerTypes: [...new Set(s.layers.map((l) => l.type))].sort(),
  attribution: document.querySelector('.maplibregl-ctrl-attrib').textContent }; }"""

LEGEND = """() => ({
  items: [...document.querySelectorAll('#legend li')].map((li) => [li.dataset.cls, getComputedStyle(li.querySelector('.swatch')).backgroundColor, li.querySelector('input').checked, li.classList.contains('off')]),
  filter: map.getFilter('geology-fill')[2][1] })"""
RENDERED = """() => { const n = {}; for (const f of map.queryRenderedFeatures({ layers: ['geology-fill'] })) n[f.properties.level1_class] = (n[f.properties.level1_class] || 0) + 1; return n; }"""

WIN = """(id) => { const w = document.getElementById(id), x = w.querySelector('.win'), b = x.getBoundingClientRect(); return {
  open: !w.hidden, focusOnClose: document.activeElement === w.querySelector('.win-close'), opener: document.activeElement?.dataset?.open ?? null,
  inView: !w.hidden && b.left >= 0 && b.top >= 0 && b.right <= innerWidth && b.bottom <= innerHeight, fitsWidth: x.scrollWidth <= x.clientWidth + 1,
  panelShown: document.body.classList.contains('panel-visible') }; }"""
STATS = """() => ({
  table: [...document.querySelectorAll('#stats-table tbody tr')].map((tr) => [...tr.cells].map((c) => c.textContent.trim())),
  l1: [...document.querySelectorAll('#stats-chart .srow:not(.saxis)')].map((r) => ({ name: r.querySelector('.slabel').textContent.trim(), med: r.querySelector('.smed').textContent,
    medLeft: parseFloat(r.querySelector('.med').style.left), boxLeft: parseFloat(r.querySelector('.box').style.left), boxWidth: parseFloat(r.querySelector('.box').style.width) })),
  l2: [...document.querySelectorAll('#stats-chart-l2 .srow:not(.saxis)')].map((r) => r.querySelector('.smed').textContent),
  ticks: [...document.querySelectorAll('#stats-chart .sticks span')].map((s) => [s.textContent, parseFloat(s.style.left)]),
  notes: document.querySelectorAll('#stats-notes li').length })"""
STRAT = """() => { const svg = document.querySelector('#strat-col svg.strat-svg'); return {
  svg: !!svg, periods: svg ? [...new Set([...svg.querySelectorAll(':scope > rect')].map((r) => getComputedStyle(r).fill))] : [],
  units: svg ? svg.querySelectorAll('text.un').length : 0, key: document.querySelectorAll('#strat-col .strat-key span').length,
  volcanics: getComputedStyle(document.querySelector('#strat-col .strat-vol i')).backgroundColor }; }"""
ABOUT = """() => { const w = document.getElementById('about-win'), t = w.querySelector('time'); return {
  text: w.textContent, doi: !!w.querySelector('a[href="https://doi.org/10.3133/ofr97470B"]'), osm: !!w.querySelector('a[href="https://www.openstreetmap.org/copyright"]'),
  date: t ? [t.getAttribute('datetime'), t.textContent] : null }; }"""

SHOWN = """() => ({ sites: map.queryRenderedFeatures({ layers: ['sites'] }).length, volcs: map.queryRenderedFeatures({ layers: ['volcs'] }).length,
  plates: map.queryRenderedFeatures({ layers: ['plates', 'plates-conv'] }).length })"""
VISIBILITY = "(ids) => ids.map((l) => map.getLayoutProperty(l, 'visibility') ?? 'visible')"

# A point well inside one polygon, on the bare map canvas, nearest the middle of the map, with the polygon's
# attributes from the GeoJSON (the popup must show them).
INSIDE = """async () => {
  const idx = await loadGeoIndex(), r = document.getElementById('map').getBoundingClientRect(), b = map.getBounds(), out = [];
  const cards = [...visibleLayers(PLACE_LAYERS), ...visibleLayers(CITY_LAYERS), ...visibleLayers(['plates', 'plates-conv'])];
  for (let i = 0; i < 10; i++) for (let j = 0; j < 8; j++) {
    const lon = b.getWest() + (b.getEast() - b.getWest()) * (i + 0.5) / 10, lat = b.getSouth() + (b.getNorth() - b.getSouth()) * (j + 0.5) / 8;
    const g = geologyAt(idx, lon, lat);
    if (!g) continue;
    const p = map.project([lon, lat]), el = document.elementFromPoint(r.left + p.x, r.top + p.y);
    if (!el || !el.classList.contains('maplibregl-canvas')) continue;
    if (map.queryRenderedFeatures([[p.x - 9, p.y - 9], [p.x + 9, p.y + 9]], { layers: cards }).length) continue;
    const here = map.queryRenderedFeatures([[p.x - 4, p.y - 4], [p.x + 4, p.y + 4]], { layers: ['geology-fill'] });
    if (!here.length || here.some((f) => f.properties.pid !== g.pid)) continue;
    out.push({ x: r.left + p.x, y: r.top + p.y, d: Math.hypot(p.x - r.width / 2, p.y - r.height / 2), p: g });
  }
  return out.sort((a, b) => a.d - b.d)[0] ?? null;
}"""
POPUP = """() => { const p = document.querySelector('.maplibregl-popup:not(.road-tip) .pop'); if (!p) return null;
  const a = p.querySelector('details a'), text = (s) => p.querySelector(s)?.textContent ?? null; return { label: text('.label'), age: text('.age'), lith: text('.lith'), closed: !p.querySelector('details').open, cls: p.querySelector('h3').textContent, swatch: getComputedStyle(p.querySelector('h3 .swatch')).backgroundColor,
    rows: Object.fromEntries([...p.querySelectorAll('tr')].map((tr) => [tr.cells[0].textContent, tr.cells[1].textContent])),
    link: a ? [a.textContent, a.href] : null }; }"""
POPUPS = "document.querySelectorAll('.maplibregl-popup:not(.road-tip)').length"
# A volcano symbol on the bare map canvas with no geoheritage site within the click box.
SYMBOL = """() => { const r = document.getElementById('map').getBoundingClientRect();
  for (const f of map.queryRenderedFeatures({ layers: ['volcs'] })) {
    const p = map.project(f.geometry.coordinates), x = r.left + p.x, y = r.top + p.y, el = document.elementFromPoint(x, y);
    if (el && el.classList.contains('maplibregl-canvas') && !map.queryRenderedFeatures([[p.x - 8, p.y - 8], [p.x + 8, p.y + 8]], { layers: ['sites'] }).length) return { name: f.properties.name, x, y };
  }
  return null; }"""

# Tour stops as defined in the viewer: the interface is checked against these definitions.
STOPS = """() => STOPS.map((s) => ({ title: s.title, pitch: s.pitch ?? s.camera.pitch, bearing: s.bearing ?? s.camera.bearing,
  areas: ((s.marks || {}).areas || []).map((a) => a[0]).sort(), lines: ((s.marks || {}).lines || []).length, dim: (s.marks || {}).dim || [] }))"""
TOUR = """() => { const c = document.getElementById('caption'), g = (id) => document.getElementById(id), img = c.querySelector('.cap-photo img'), b = c.getBoundingClientRect(); return {
  intro: !g('intro').hidden, caption: !c.hidden, kind: c.dataset.kind ?? null, place: c.classList.contains('place'), kicker: c.querySelector('.cap-kicker').textContent,
  title: c.querySelector('h3').textContent, text: c.querySelector('.cap-body').textContent, count: g('cap-count').textContent,
  prevOff: g('cap-prev').disabled, nextOff: g('cap-next').disabled, navShown: getComputedStyle(g('cap-prev')).display !== 'none',
  playOff: g('tour-play').disabled, stopOff: g('tour-stop').disabled, capStop: !g('cap-stop').hidden,
  bookmark: [...document.querySelectorAll('#bookmarks button')].map((e, i) => (e.classList.contains('active') ? i : -1)).filter((i) => i >= 0),
  listed: [...document.querySelectorAll('.placelist button.active')].map((e) => e.dataset.name),
  labels: [...document.querySelectorAll('.area-label')].map((e) => e.textContent).sort(), lines: (map.getSource('tour').serialize().data.features || []).length,
  drawn: map.queryRenderedFeatures({ layers: ['tour-line'] }).length, dim: JSON.stringify(map.getPaintProperty('geology-fill', 'fill-opacity')),
  photo: !!img && img.complete && img.naturalWidth > 0, credit: c.querySelector('.cap-photo figcaption')?.textContent ?? '',
  outline: map.getLayoutProperty('focus-line', 'visibility') === 'visible' ? map.getFilter('focus-line') : null, outlined: map.queryRenderedFeatures({ layers: ['focus-line'] }).length,
  inView: !c.hidden && b.left >= 0 && b.top >= 0 && b.right <= innerWidth && b.bottom <= innerHeight, pageWidth: [document.documentElement.scrollWidth, innerWidth],
  pitch: map.getPitch(), bearing: map.getBearing() }; }"""
PHOTO_LOADED = "(() => { const i = document.querySelector('#caption .cap-photo img'); return !i || (i.complete && i.naturalWidth > 0); })()"

# Vertices of the outlined polygons: how many are on screen, and how many lie under the card.
FIELD = """async (pids) => { const idx = await loadGeoIndex(), r = document.getElementById('map').getBoundingClientRect(), c = document.getElementById('caption').getBoundingClientRect();
  let vertices = 0, onScreen = 0, underCard = 0;
  for (const f of idx) if (pids.includes(f.p.pid)) for (const pl of f.polys) for (const v of pl[0]) { const p = map.project(v), x = p.x + r.left, y = p.y + r.top; vertices++;
    if (p.x >= 0 && p.y >= 0 && p.x <= r.width && p.y <= r.height) onScreen++;
    if (x >= c.left && x <= c.right && y >= c.top && y <= c.bottom) underCard++; }
  return { vertices, onScreen, underCard }; }"""

# Screen position of a point; free = on the bare map canvas; road = a road within the tooltip's reach.
XY = """(ll) => { const r = document.getElementById('map').getBoundingClientRect(), p = map.project(ll), x = r.left + p.x, y = r.top + p.y, el = document.elementFromPoint(x, y);
  return { x, y, free: !!el && el.classList.contains('maplibregl-canvas'),
    road: map.queryRenderedFeatures([[p.x - 6, p.y - 6], [p.x + 6, p.y + 6]], { layers: ROAD_LAYERS.filter((l) => map.getLayer(l)) }).length > 0 }; }"""
PROFILE = """() => { const hs = (prof.data || []).map((d) => d.h), svg = document.querySelector('#prof-chart svg'), el = document.getElementById('profile'), b = el.getBoundingClientRect(); return {
  on: prof.on, shown: !el.hidden, button: document.querySelector('.profile-ctrl button').classList.contains('on'), pts: prof.pts, n: hs.length,
  min: hs.length ? Math.min(...hs) : null, max: hs.length ? Math.max(...hs) : null, samples: hs.length ? [0, Math.floor(hs.length / 2), hs.length - 1].map((i) => [prof.data[i].x, prof.data[i].y, prof.data[i].h]) : [],
  info: document.getElementById('prof-info').textContent, hint: document.getElementById('prof-hint').hidden ? '' : document.getElementById('prof-hint').textContent,
  pins: [...document.querySelectorAll('.prof-pin')].map((e) => e.textContent), chart: !!svg, chartWidth: svg ? Math.round(svg.getBoundingClientRect().width) : 0,
  legend: [...document.querySelectorAll('#prof-legend span')].map((s) => s.textContent.trim()), newLine: !document.getElementById('prof-new').hidden,
  cross: svg ? svg.querySelector('.hover').getAttribute('visibility') : null, dot: document.querySelectorAll('.prof-hover').length,
  popups: document.querySelectorAll('.maplibregl-popup:not(.road-tip)').length,
  inView: !el.hidden && b.left >= 0 && b.top >= 0 && b.right <= innerWidth && b.bottom <= innerHeight, width: innerWidth }; }"""


def idle(page, what, limit=150_000, settle=1200):
    r = page.evaluate(IDLE, limit)
    if not r["mapIdle"]:
        not_idle.append(what)
    page.wait_for_timeout(settle)


def still(page):
    page.wait_for_function("!map.isMoving()", timeout=120_000, polling=200)
    page.wait_for_timeout(500)


def shot(page, name, target=None):
    """Screenshot of the page (or of one element), with CSS animations run to their end (windows fade in)."""
    (target or page).screenshot(path=OUT / f"{name}.png", animations="disabled")


def settle(page, condition, timeout=30_000):
    """Give the page time to react: a gesture takes effect on the next rendered frame, which is slow in software
    rendering. The check that follows reports the state either way."""
    try:
        page.wait_for_function(condition, timeout=timeout, polling=100)
    except Exception:  # noqa: BLE001
        pass


def at_rest(page, selector):
    """Wait until the CSS transition or animation of an element has run to its end (panel sheet, window)."""
    page.wait_for_function("(s) => { const e = document.querySelector(s); return !e || e.getAnimations().length === 0; }", arg=selector, timeout=30_000, polling=100)


def park(page):
    """Mouse off the map, so no road tooltip or readout is in a screenshot."""
    page.mouse.move(8, 892)


def spot(page, lon, lat):
    """A clickable point at or beside (lon, lat), off the roads if possible (a road under the pointer pops up its tooltip)."""
    near_by = [page.evaluate(XY, [lon + dx, lat + dy]) for dx, dy in ((0, 0), (0.05, 0.05), (-0.05, -0.05), (0.05, -0.05), (-0.05, 0.05))]
    free = [q for q in near_by if q["free"]]
    return next((q for q in free if not q["road"]), free[0] if free else near_by[0])


def tile_m(page, lon, lat, z):
    return page.evaluate(TERRARIUM, [lon, lat, z, TERRARIUM_URL])


def readout(page, act):
    """Do a pointer action on the map. Returns the point under it, the readout text and its metres, and the elevation
    decoded here from the tile at the zoom the readout samples (two levels finer than the view, z7 to z12)."""
    page.evaluate(HOOK)
    page.evaluate("() => { window.__ll = null; document.getElementById('readout').textContent = ''; }")
    act()
    page.wait_for_function(SETTLED, timeout=60_000, polling=200)
    r = page.evaluate("({ ll: window.__ll, text: document.getElementById('readout').textContent, zoom: map.getZoom(), E: map.terrain.exaggeration })")
    m = READOUT.match(r["text"])
    r["m"] = num(m.group(3)) if m else None
    r["tile_m"] = js_round(tile_m(page, *r["ll"], max(7, min(12, math.floor(r["zoom"]) + 2))))
    return r


def load(page, what):
    """Open the site; screenshot the loading message; wait for the first view. Returns whether the message was seen."""
    page.goto(URL, wait_until="domcontentloaded")
    page.wait_for_function("typeof map !== 'undefined'", timeout=60_000)
    seen = page.locator("#loading").is_visible()
    if what == "first view":
        shot(page, "ui_loading")
    page.wait_for_function("map.loaded()", timeout=240_000, polling=500)
    idle(page, what)
    return seen


def window_state(page, win):
    at_rest(page, f"#{win} .win")
    return page.evaluate(WIN, win)


# ---------------------------------------------------------------- desktop
def first_view(page):
    seen = load(page, "first view")
    r = page.evaluate("({ loading: !document.getElementById('loading').hidden, intro: !document.getElementById('intro').hidden, caption: !document.getElementById('caption').hidden })")
    check("loading message while the geology loads, gone at the first view; intro card shown",
          seen and not r["loading"] and r["intro"] and not r["caption"], seen_while_loading=seen, **r)

    s = page.evaluate(STYLE)
    dem = "raster-dem:" + TERRARIUM_URL
    own = all(v == "inline" or v == dem or re.fullmatch(r"data/[\w-]+\.geojson", v) for v in s["sources"].values())
    check("no basemap: the sources are the site's GeoJSON files and the Terrarium DEM, and no raster layer is drawn",
          own and "raster" not in s["layerTypes"], sources=s["sources"], layer_types=s["layerTypes"])
    check("attribution names every data source", all(a in s["attribution"] for a in ATTRIBUTION),
          missing=[a for a in ATTRIBUTION if a not in s["attribution"]], attribution=s["attribution"])

    # Cursor readout: coordinates and true metres of the ground point under the cursor.
    box = page.locator("#map").bounding_box()
    for fx, fy in [(0.53, 0.5), (0.5, 0.56), (0.58, 0.44)]:
        x, y = box["x"] + box["width"] * fx, box["y"] + box["height"] * fy
        a = readout(page, lambda: (page.mouse.move(x + 25, y + 25), page.mouse.move(x, y)))
        if not page.locator(".road-tip").count():
            break
    check("cursor readout shows the tile elevation of the point under the cursor (Auto, 16x)",
          a["m"] is not None and a["m"] == a["tile_m"] and near(a["E"], 16, 0.01), readout=a["text"], tile_m=a["tile_m"], E=a["E"])
    shot(page, "ui_first_view")

    # The same pixel at a fixed 1.5x: another ground point is under the cursor, and the readout is its tile value.
    page.locator("details.controls > summary").click()
    page.locator("#exag").fill("1.5")
    idle(page, "fixed 1.5x")
    b = readout(page, lambda: (page.mouse.move(x + 25, y + 25), page.mouse.move(x, y)))
    check("readout is still the tile elevation at a fixed 1.5x (independent of the exaggeration)",
          b["m"] is not None and b["m"] == b["tile_m"] and near(b["E"], 1.5, 1e-6), readout=b["text"], tile_m=b["tile_m"], E=b["E"],
          ground_point_moved_km=round(km_between(a["ll"], b["ll"]), 2))
    page.locator("#exag-auto").check()
    page.locator("details.controls > summary").click()
    park(page)

    got = []
    for name, lon, lat, ref, tol in REFERENCE:
        v = page.evaluate("([x, y]) => elevationAt(x, y, 12)", [lon, lat])
        got.append({"place": name, "viewer_m": round(v, 1), "tile_m": round(tile_m(page, lon, lat, 12), 1), "published_m": ref, "tolerance_m": tol})
    check("elevationAt returns the tile value, close to the published elevation",
          all(near(g["viewer_m"], g["tile_m"], 0.1) and near(g["viewer_m"], g["published_m"], g["tolerance_m"]) for g in got), points=got)
    idle(page, "Auto again")


def legend(page):
    names = [n for n, _ in CLASSES]
    s, n0 = page.evaluate(LEGEND), page.evaluate(RENDERED)
    check("legend lists the eight Level 1 classes in the owner's colours, all on and all drawn",
          [i[:2] for i in s["items"]] == [[n, rgb(c)] for n, c in CLASSES] and all(i[2] and not i[3] for i in s["items"]) and sorted(n0) == sorted(names),
          classes=len(s["items"]), polygons_drawn=n0)
    page.locator("#legend li input").first.uncheck()
    idle(page, "one class off")
    s, n1 = page.evaluate(LEGEND), page.evaluate(RENDERED)
    check("switching a class off removes it from the map and greys its legend entry",
          names[0] not in n1 and len(n1) == 7 and s["items"][0][2:] == [False, True] and sorted(s["filter"]) == sorted(names[1:]),
          off=names[0], classes_drawn=len(n1), first_item=s["items"][0][2:])
    page.locator("#all-off").click()
    idle(page, "all classes off")
    s, n2 = page.evaluate(LEGEND), page.evaluate(RENDERED)
    all_off = not n2 and not any(i[2] for i in s["items"]) and s["filter"] == []
    page.locator("#all-on").click()
    idle(page, "all classes on")
    s, n3 = page.evaluate(LEGEND), page.evaluate(RENDERED)
    check("'All off' empties the map and 'All on' brings the eight classes back",
          all_off and sorted(n3) == sorted(names) and all(i[2] and not i[3] for i in s["items"]), drawn_all_off=len(n2), polygons_drawn=n3)

    page.evaluate("document.querySelectorAll('details.sec').forEach((d) => { d.dataset.was = d.open; d.open = true; })")
    shot(page, "ui_panel_open", page.locator(".panel"))
    page.evaluate("document.querySelectorAll('details.sec').forEach((d) => { d.open = d.dataset.was === 'true'; delete d.dataset.was; })")
    page.evaluate("document.querySelector('.panel').scrollTop = 0")


def windows(page):
    # Elevation statistics: every number on screen against data/elev_stats.json.
    page.locator('[data-open="stats-win"]').click()
    w, t = window_state(page, "stats-win"), page.evaluate(STATS)
    e = page.evaluate("async () => (await fetch('data/elev_stats.json')).json()")
    L1, L2 = e["level1"], e["level2"]
    want = [[L1[n][k] for k in ("min", "p10", "median", "p90", "max", "area_km2")] for n, _ in CLASSES]
    table = [[num(c) for c in row[1:]] for row in t["table"]]
    named = len(t["table"]) == 8 and all(n.startswith(row[0]) for (n, _), row in zip(CLASSES, t["table"]))
    check("statistics window opens with the keyboard focus on its close button; table = elev_stats.json",
          w["open"] and w["focusOnClose"] and w["inView"] and named and table == want, cells=sum(len(r) for r in table),
          mismatches=[r[0] for r, a, b in zip(t["table"], table, want) if a != b])
    per_pct = 3000 / next(left for text, left in t["ticks"] if text.startswith("3,000"))     # metres per 1 % of the axis
    full = {r["name"]: n for r in t["l1"] for n, _ in CLASSES if n.startswith(r["name"])}
    off = []
    for r in t["l1"]:
        st = L1[full[r["name"]]]
        got = [num(r["med"]), r["medLeft"] * per_pct, r["boxLeft"] * per_pct, (r["boxLeft"] + r["boxWidth"]) * per_pct]
        if not (got[0] == st["median"] and near(got[1], st["median"], 2) and near(got[2], max(st["p10"], 0), 2) and near(got[3], st["p90"], 2)):
            off.append({r["name"]: [round(g) for g in got]})
    medians = [num(r["med"]) for r in t["l1"]]
    l2 = sorted((L2[k]["median"] for k in L2_KEYS), reverse=True)
    check("box plots: median tick and 10th-90th percentile box sit at the JSON values on the axis; rows by falling median",
          len(t["l1"]) == 8 and not off and medians == sorted(medians, reverse=True) and [num(v) for v in t["l2"]] == l2 and t["notes"] >= 3,
          classes=len(t["l1"]), off=off, medians=medians, level2_medians=[num(v) for v in t["l2"]], observations=t["notes"])
    shot(page, "ui_stats_window")
    page.keyboard.press("Escape")
    w = window_state(page, "stats-win")
    check("Esc closes the window and returns the focus to its button", not w["open"] and w["opener"] == "stats-win", **w)

    # Stratigraphic column: drawn in the legend's colours.
    page.locator('[data-open="strat-win"]').click()
    w, s = window_state(page, "strat-win"), page.evaluate(STRAT)
    check("stratigraphic column window: column drawn in the Level 1 colours, with its key",
          w["open"] and w["inView"] and s["svg"] and sorted(s["periods"]) == sorted(rgb(c) for n, c in CLASSES if n != VOLCANICS)
          and s["volcanics"] == rgb(dict(CLASSES)[VOLCANICS]) and s["units"] >= 20 and s["key"] == 7, period_colours=len(s["periods"]), units=s["units"], key=s["key"])
    shot(page, "ui_strat_column", page.locator("#strat-win .win"))
    page.locator("#strat-win .win-close").click()
    closed = not window_state(page, "strat-win")["open"]

    # About: credits and licences, and the date written twice by hand.
    page.locator('[data-open="about-win"]').click()
    w, a = window_state(page, "about-win"), page.evaluate(ABOUT)
    same_day = bool(a["date"]) and datetime.strptime(a["date"][1], "%d %B %Y").date().isoformat() == a["date"][0]
    check("About window: credits for every source, DOI and OpenStreetMap links, 'Last updated' date consistent",
          w["open"] and w["inView"] and all(c in a["text"] for c in CREDITS) and a["doi"] and a["osm"] and same_day,
          missing=[c for c in CREDITS if c not in a["text"]], last_updated=a["date"])
    shot(page, "ui_about_window")
    page.mouse.click(12, 12)      # on the backdrop, outside the window
    check("windows also close with their × button and with a click outside", closed and not window_state(page, "about-win")["open"])


def overlays(page):
    page.locator("details.explore > summary").click()      # Explore folded, so Geology and Overlays fit in one screenshot
    page.locator("details.key > summary").click()
    boxes = {k: page.locator(f'input[data-layer="{k}"]') for k in [*OVERLAYS, "sea"]}
    n_on = page.evaluate(SHOWN)
    for b in boxes.values():
        b.uncheck()
    idle(page, "overlays off")
    off = {k: page.evaluate(VISIBILITY, v) for k, v in OVERLAYS.items()}
    sea_off, n_off = page.evaluate("map.getPaintProperty('sea-depth', 'color-relief-opacity')"), page.evaluate(SHOWN)
    for b in boxes.values():
        b.check()
    idle(page, "overlays on")
    on = {k: page.evaluate(VISIBILITY, v) for k, v in OVERLAYS.items()}
    sea_on, n_back = page.evaluate("map.getPaintProperty('sea-depth', 'color-relief-opacity')"), page.evaluate(SHOWN)
    check("overlay toggles switch geoheritage sites, volcanoes, plate boundaries and sea-floor shading off and on",
          all(n_on.values()) and not any(n_off.values()) and n_back == n_on and sea_off == 0 and sea_on == 1
          and all(set(v) == {"none"} for v in off.values()) and all(set(v) == {"visible"} for v in on.values()),
          drawn_on=n_on, drawn_off=n_off, sea_opacity=[sea_off, sea_on])
    page.locator("#intro .intro-close").click()
    park(page)
    settle(page, "document.getElementById('intro').hidden")
    check("× hides the intro card", page.locator("#intro").is_hidden())
    shot(page, "ui_overlays_home")
    page.locator("details.key > summary").click()
    page.locator("details.explore > summary").click()
    page.evaluate("document.querySelector('.panel').scrollTop = 0")

    # Popup of a polygon: the attributes of that polygon in the GeoJSON, unit description and source.
    q = page.evaluate(INSIDE)
    page.mouse.click(q["x"], q["y"])
    page.wait_for_function(POPUPS + " === 1", timeout=30_000)
    p, g = page.evaluate(POPUP), q["p"]
    rows, l2 = p["rows"], g.get("level2_label") or ""
    check("popup shows Level 1 class, Level 2 label (unless it repeats the age), age and rock type; ID, GLG unit and source with its DOI are folded under Details",
          rows.get("ID") == g["pid"] and p["closed"] and p["cls"] == g["level1_class"] and p["swatch"] == rgb(dict(CLASSES)[g["level1_class"]])
          and rows.get("Unit", "").startswith(g["GLG"] + " — ") and len(rows["Unit"]) > len(g["GLG"]) + 5 and len(p["age"] or "") > 3 and len(p["lith"] or "") > 3
          and p["label"] == (None if l2.replace("-", " – ") == p["age"] else l2 or None) and p["link"] == ["USGS OFR 97-470B (geo2bg)", "https://doi.org/10.3133/ofr97470B"],
          heading=p["cls"], label=p["label"], age=p["age"], lithology=p["lith"], rows=rows)
    page.locator(".maplibregl-popup:not(.road-tip) .maplibregl-popup-close-button").click()

    # A volcano symbol on the map opens its card; Home brings the first view back.
    v = page.evaluate(SYMBOL)
    page.mouse.click(v["x"], v["y"])
    page.wait_for_function("!document.getElementById('caption').hidden", timeout=30_000)
    s = page.evaluate(TOUR)
    check("a click on a volcano symbol opens its card, not a geology popup",
          s["kind"] == "volc" and s["title"] == v["name"] and s["kicker"] == "Holocene volcano" and not s["intro"] and page.evaluate(POPUPS) == 0,
          volcano=v["name"], card=s["title"], kicker=s["kicker"])
    page.locator("#cap-home").click()
    park(page)
    s = page.evaluate(TOUR)
    still(page)
    check("Home closes the card and shows the intro card again", not s["caption"] and s["intro"] and not s["listed"], caption=s["caption"], intro=s["intro"])


def tour(page):
    stops = page.evaluate(STOPS)
    n = len(stops)

    def title(i):
        return f"{i + 1}. {stops[i]['title']}"

    def marks(s, i):
        d = stops[i]["dim"]
        return (s["labels"] == stops[i]["areas"] and s["lines"] == stops[i]["lines"] and (s["drawn"] > 0) == (stops[i]["lines"] > 0)
                and (('"case"' in s["dim"] and all(c in s["dim"] for c in d)) if d else '"case"' not in s["dim"]))

    t0 = time.time()
    page.locator("#intro-tour").click()
    s = page.evaluate(TOUR)
    check("'Take the tour' starts at stop 1: caption with Stop, panel buttons switched, intro hidden",
          not s["intro"] and s["caption"] and s["kicker"] == "Tour" and s["title"] == title(0) and s["count"] == f"1 / {n}" and s["prevOff"] and not s["nextOff"]
          and s["navShown"] and s["playOff"] and not s["stopOff"] and s["capStop"] and s["bookmark"] == [0], title=s["title"], count=s["count"], stops=n)
    page.wait_for_function("document.getElementById('cap-count').textContent.startsWith('2 /')", timeout=90_000, polling=100)
    seconds = time.time() - t0
    s = page.evaluate(TOUR)
    check("the tour moves on to stop 2 by itself (3.5 s flight + 4.5 s pause)",
          s["title"] == title(1) and s["bookmark"] == [1] and s["capStop"] and 7.9 <= seconds <= 90, seconds=round(seconds, 1), title=s["title"])

    # One wheel notch stops the tour. (A dragged mouse is no use here: in software rendering every mouse event waits
    # for a frame, the gesture takes tens of seconds and the tour flies on in the middle of it.)
    box = page.locator("#map").bounding_box()
    page.mouse.move(box["x"] + box["width"] * 0.78, box["y"] + box["height"] * 0.72)      # clear of the caption card
    page.mouse.wheel(0, -120)
    settle(page, "document.getElementById('tour-stop').disabled")
    s = page.evaluate(TOUR)
    k = int(s["count"].split(" /")[0])
    check("a wheel zoom on the map stops the tour and keeps the caption",
          not s["playOff"] and s["stopOff"] and not s["capStop"] and s["caption"] and k >= 2 and s["title"] == title(k - 1), stopped_at=s["title"], stop_in_caption=s["capStop"])
    page.locator("#cap-prev").click()
    s = page.evaluate(TOUR)
    check("Prev steps back one stop", s["title"] == title(k - 2) and s["count"] == f"{k - 1} / {n}" and s["bookmark"] == [k - 2] and not s["playOff"], title=s["title"], count=s["count"])

    page.locator("#bookmarks button").first.click()
    park(page)
    still(page)
    idle(page, "tour stop 1")
    page.wait_for_function(PHOTO_LOADED, timeout=30_000)
    s = page.evaluate(TOUR)
    check("bookmark 1 opens stop 1: its camera, area labels, faded classes and credited photo; Prev greyed out",
          s["title"] == title(0) and s["count"] == f"1 / {n}" and s["prevOff"] and not s["nextOff"] and s["bookmark"] == [0] and marks(s, 0)
          and near(s["pitch"], stops[0]["pitch"], 0.5) and near(s["bearing"], stops[0]["bearing"], 0.5) and s["photo"] and "Photo:" in s["credit"],
          title=s["title"], labels=s["labels"], pitch=round(s["pitch"], 1), bearing=round(s["bearing"], 1), credit=s["credit"][:90])
    shot(page, "ui_tour_shield")

    page.locator("#bookmarks button").nth(3).click()
    park(page)
    still(page)
    idle(page, "tour stop 4")
    s = page.evaluate(TOUR)
    check("bookmark 4 opens stop 4: labels, escarpment trace drawn, classes faded",
          s["title"] == title(3) and s["count"] == f"4 / {n}" and not s["prevOff"] and not s["nextOff"] and s["bookmark"] == [3] and marks(s, 3) and s["playOff"] is False,
          title=s["title"], labels=s["labels"], traces=s["lines"], trace_features_drawn=s["drawn"])
    shot(page, "ui_tour_platform")

    page.locator("#cap-next").click()
    s = page.evaluate(TOUR)
    ok_next = s["title"] == title(4) and s["count"] == f"5 / {n}" and s["bookmark"] == [4]
    page.locator("#caption .caption-close").click()
    hidden = page.locator("#caption").is_hidden()
    page.locator("#tour-home").click()
    still(page)
    s = page.evaluate(TOUR)
    check("Next steps on; × hides the caption; Home in the panel clears the marks and returns to the first view",
          ok_next and hidden and not s["caption"] and s["intro"] and not s["labels"] and s["lines"] == 0 and '"case"' not in s["dim"] and not s["bookmark"]
          and near(s["pitch"], 45, 0.5) and near(abs(s["bearing"]), 0, 0.5), next_ok=ok_next, labels=s["labels"], pitch=round(s["pitch"], 1), bearing=round(s["bearing"], 1))


def explore(page):
    for box in ("sites", "caps", "volcs"):
        page.locator(f"details.subsec:has(#{box}) > summary").click()
    data = page.evaluate("""async () => { const g = async (u) => (await (await fetch(u)).json()).features.map((f) => f.properties);
      return { sites: await g('data/geoheritage.geojson'), caps: await g('data/capitals.geojson'), volcs: await g('data/volcanoes.geojson') }; }""")
    listed = page.evaluate("Object.fromEntries(['sites', 'caps', 'volcs'].map((k) => [k, [...document.querySelectorAll(`#${k} button`)].map((b) => b.dataset.name)]))")
    check("Explore lists every geoheritage site, capital and Holocene volcano of the data files",
          all(listed[k] == [p["name"] for p in data[k]] for k in data) and all(data.values()), listed={k: len(v) for k, v in listed.items()})

    geopark = next(p for p in data["sites"] if p["kind"] == "Geopark")
    page.locator(f'#sites button[data-name="{geopark["name"]}"]').click()
    page.wait_for_function(PHOTO_LOADED, timeout=30_000)
    s = page.evaluate(TOUR)
    check("geopark card: UNESCO designation year, credited photo, no tour buttons, entry marked in the list",
          s["caption"] and s["kind"] == "site" and s["place"] and s["title"] == geopark["name"] and s["kicker"] == f"UNESCO Global Geopark · designated {geopark['unesco_year']}"
          and s["photo"] and geopark["photo_author"] in s["credit"] and not s["navShown"] and s["listed"] == [geopark["name"]] and not s["capStop"],
          title=s["title"], kicker=s["kicker"], credit=s["credit"][:90])

    cap = data["caps"][0]
    page.locator(f'#caps button[data-name="{cap["name"]}"]').click()
    s = page.evaluate(TOUR)
    check("capital card: country in the heading line, description shown",
          s["kind"] == "cap" and s["title"] == cap["name"] and s["kicker"] == f"Capital · {cap['country']}" and cap["description"][:60] in s["text"] and s["listed"] == [cap["name"]],
          title=s["title"], kicker=s["kicker"])

    v = next(p for p in data["volcs"] if p["name"] == "Harrat Rahat")
    page.locator(f'#volcs button[data-name="{v["name"]}"]').click()
    park(page)
    still(page)
    idle(page, "Harrat Rahat")
    s = page.evaluate(TOUR)
    f = page.evaluate(FIELD, v["pids"])
    check("volcano card: last eruption and GVP source; the mapped lava field is outlined, all on screen and clear of the card",
          s["kind"] == "volc" and s["title"] == v["name"] and s["kicker"] == "Holocene volcano" and f"Last eruption: AD {v['last_eruption']}" in s["text"]
          and f"Smithsonian GVP, volcano {v['vnum']}" in s["text"] and s["outline"] is not None and sorted(s["outline"][2][1]) == sorted(v["pids"]) and s["outlined"] > 0
          and f["vertices"] > 0 and f["onScreen"] == f["vertices"] and f["underCard"] == 0 and s["listed"] == [v["name"]],
          title=s["title"], last_eruption=v["last_eruption"], polygons=len(v["pids"]), outline_features_drawn=s["outlined"], **f)
    shot(page, "ui_explore_volcano")


def profile(page):
    page.locator("#cap-home").click()      # leave the card; the jump below cuts the flight home short
    page.evaluate("map.jumpTo({ center: [42.2, 18.0], zoom: 7.6, pitch: 35, bearing: 0 })")
    park(page)
    idle(page, "Asir view")
    page.locator(".profile-ctrl button").click()
    s = page.evaluate(PROFILE)
    opened = s["on"] and s["shown"] and s["button"] and s["hint"] == "Click the start point on the map." and not page.locator("#intro").is_visible()
    ends = [spot(page, 41.0, 19.2), spot(page, 43.2, 18.4)]      # Red Sea off Al Qunfudhah, across the Tihamah and the escarpment, to the plateau
    for i, q in enumerate(ends, 1):
        page.mouse.click(q["x"], q["y"])
        settle(page, f"prof.pts.length >= {i}")
    page.wait_for_function("prof.data && prof.data.length > 0", timeout=180_000, polling=500)
    s = page.evaluate(PROFILE)
    m = PROFILE_INFO.match(s["info"])
    km = km_between(*s["pts"])
    z = profile_zoom(km)
    own = [tile_m(page, x, y, z) for x, y, _ in s["samples"]]
    shares = [int(t.rsplit(" ", 1)[1].rstrip("%")) for t in s["legend"]]
    check("profile: two clicks draw the line (no popup); length and height range in the heading; heights are the tile values",
          opened and all(q["free"] for q in ends) and s["n"] == 400 and s["pins"] == ["A", "B"] and s["chart"] and s["newLine"] and s["popups"] == 0 and m is not None
          and near(float(m.group(1).replace(",", "")), km, 0.06) and num(m.group(2)) == js_round(s["min"]) and num(m.group(3)) == js_round(s["max"])
          and all(near(h, o, 0.01) for (_, _, h), o in zip(s["samples"], own)) and len(shares) >= 2 and 97 <= sum(shares) <= 103,
          heading=s["info"], ends=[[round(v, 4) for v in pt] for pt in s["pts"]], km=round(km, 2), sampling_zoom=z, samples_m=[round(h, 1) for _, _, h in s["samples"]],
          tile_m=[round(o, 1) for o in own], classes=s["legend"])
    idle(page, "Asir profile")
    hit = page.locator("#prof-chart svg .hit").bounding_box()
    page.mouse.move(hit["x"] + hit["width"] * 0.42, hit["y"] + hit["height"] * 0.5)
    settle(page, "document.querySelector('#prof-chart svg .hover')?.getAttribute('visibility') === 'visible' && document.querySelectorAll('.prof-hover').length === 1")
    s = page.evaluate(PROFILE)
    check("hovering the chart shows the crosshair, a dot on the map and the sample under the cursor",
          s["cross"] == "visible" and s["dot"] == 1 and re.match(r"^[\d,.]+ km · −?[\d,]+ m · \S", s["hint"]) is not None, hint=s["hint"])
    shot(page, "ui_profile_asir")
    page.locator("#prof-new").click()
    s = page.evaluate(PROFILE)
    cleared = s["on"] and not s["pts"] and not s["pins"] and not s["chart"] and s["hint"] == "Click the start point on the map."
    page.keyboard.press("Escape")
    s = page.evaluate(PROFILE)
    check("'New line' clears the profile; Esc closes the tool", cleared and not s["on"] and not s["shown"] and not s["button"], cleared=cleared, open=s["on"])


# ---------------------------------------------------------------- keyboard
KEYFOCUS = """() => { const e = document.activeElement; if (!e || e === document.body) return null;
  const b = e.getBoundingClientRect(), s = getComputedStyle(e), at = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
  return { id: e.id || e.dataset.open || e.dataset.name || (e.getAttribute('class') || '').split(' ')[0] || e.tagName.toLowerCase(),
    name: (e.getAttribute('aria-label') || (e.getAttribute('aria-labelledby') && document.getElementById(e.getAttribute('aria-labelledby')).textContent) || e.labels?.[0]?.textContent || e.textContent || e.querySelector('img')?.alt || '').trim().replace(/\\s+/g, ' ').slice(0, 60),
    ring: (s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 2) || (!!e.closest('.maplibregl-ctrl') && s.boxShadow !== 'none'),
    seen: b.width > 0 && b.bottom > 0 && b.top < innerHeight && !!at && (e.contains(at) || at.contains(e)),
    where: ['panel', 'map', 'intro', 'caption', 'profile', 'stats-win', 'strat-win', 'keys-win', 'about-win'].find((i) => document.getElementById(i).contains(e)) ?? 'page' }; }"""


def focus(page):
    return page.evaluate(KEYFOCUS) or {"id": None, "name": "", "ring": False, "seen": False, "where": None}


def press(page, selector, key="Enter"):
    """Focus a control and work it with the keyboard. Returns what has the focus afterwards."""
    page.locator(selector).first.focus()
    page.keyboard.press(key)
    page.wait_for_timeout(100)
    return focus(page)


def tab_round(page, start=None, limit=90):
    """Press Tab from the start of the page (or from an element) until the focus leaves the page. Returns the stops."""
    if start:
        page.locator(start).focus()
    else:
        # The browser starts from the last focused or clicked place: put that at the top of the page.
        page.evaluate("() => { const t = document.createElement('i'); t.tabIndex = -1; document.body.prepend(t); t.focus(); t.remove(); }")
    stops = []
    for _ in range(limit):
        page.keyboard.press("Tab")
        f = page.evaluate(KEYFOCUS)
        if f is None:
            break
        stops.append(f)
    return stops


def bad_stops(stops):
    """Stops without a name or a visible ring, or that are hidden, off the screen or covered."""
    return [s for s in stops if not (s["name"] and s["ring"] and s["seen"])]


def key_windows(page, opener_back):
    """Each window by keyboard: focus moves in, Tab stays in, Esc closes, focus goes to opener_back(window)."""
    got = {}
    for win in ("stats-win", "strat-win", "about-win") if opener_back("") == "panel-open" else ("stats-win", "strat-win", "keys-win", "about-win"):
        if opener_back(win) == "panel-open":
            press(page, "#panel-open")
            at_rest(page, "#panel")
        page.locator(f'[data-open="{win}"]').focus()
        page.keyboard.press("Enter")
        at_rest(page, f"#{win} .win")
        first = focus(page)
        stops = [first]
        for _ in range(16):
            page.keyboard.press("Tab")
            stops.append(page.evaluate(KEYFOCUS))
        inside = [s for s in stops if s]      # None: the focus is in the browser's own controls, between two rounds
        page.keyboard.press("Escape")
        back = focus(page)
        got[win] = {"first": first["id"], "stops": len({s["name"] for s in inside}), "outside": [s["id"] for s in inside if s["where"] != win],
                    "bad": bad_stops(inside), "closed": page.locator(f"#{win}").is_hidden(), "back": back["id"], "back_ok": back["id"] == opener_back(win) and back["ring"]}
    ok = all(g["first"] == "win-close" and not g["outside"] and not g["bad"] and g["closed"] and g["back_ok"] for g in got.values())
    return ok, got


def key_card(page, selector, back_to):
    """A card opened from a list button by keyboard: focus moves in, Tab reaches its buttons, Esc closes it, focus goes back."""
    opened = press(page, selector)
    stops = [opened]
    for _ in range(12):
        if stops[-1]["id"] == "cap-home" or stops[-1]["where"] != "caption":
            break
        page.keyboard.press("Tab")
        stops.append(focus(page))
    page.keyboard.press("Escape")
    back = focus(page)
    ok = (opened["id"] == "caption" and len(opened["name"]) > 3 and all(s["where"] == "caption" for s in stops) and stops[-1]["id"] == "cap-home"
          and not bad_stops(stops) and page.locator("#caption").is_hidden() and back["id"] == back_to)
    return ok, {"card": opened["name"], "stops": [s["id"] for s in stops], "bad": bad_stops(stops), "back": back["id"]}


def key_tour(page, stops):
    """Tour by keyboard, started from the intro card: Stop, Next, Prev at the ends, Home; the focus is never lost."""
    started = press(page, "#intro-tour")
    running = page.evaluate(TOUR)["capStop"]
    after = {"start": started["id"], "stop": press(page, "#cap-stop")["id"]}
    stopped = not page.evaluate(TOUR)["capStop"]
    page.evaluate("goTo(1)")
    after["prev to 1"] = press(page, "#cap-prev")["id"]
    after["next to 2"] = press(page, "#cap-next")["id"]
    page.evaluate("(i) => goTo(i)", stops - 2)
    after["next to last"] = press(page, "#cap-next", "Space")["id"]
    after["home"] = press(page, "#cap-home")["id"]
    want = {"start": "caption", "stop": "cap-next", "prev to 1": "cap-next", "next to 2": "cap-next", "next to last": "cap-prev", "home": "intro-tour"}
    return running and stopped and after == want, {"running": running, "stopped": stopped, "focus_after": after}


def key_popup(page):
    """Enter on the map opens the popup of the polygon at the crosshair; Esc closes it and returns to the map."""
    page.evaluate("map.jumpTo({ center: [43.6, 23.6], zoom: 7.5, pitch: 0, bearing: 0 })")      # inside the Shield
    idle(page, "keyboard popup")
    page.locator(".maplibregl-canvas").focus()
    page.keyboard.press("Shift")
    cross = page.locator(".crosshair").is_visible()
    want = page.evaluate("async () => { const c = map.unproject([map.getCanvas().clientWidth / 2, map.getCanvas().clientHeight / 2]); return geologyAt(await loadGeoIndex(), c.lng, c.lat); }")
    opened = press(page, ".maplibregl-canvas")
    pid = page.evaluate("document.querySelector('.maplibregl-popup:not(.road-tip) .pid')?.textContent ?? null")
    page.keyboard.press("Escape")
    back = focus(page)
    ok = cross and pid == want["pid"] and opened["name"] == want["level1_class"] and opened["ring"] and page.evaluate(POPUPS) == 0 and back["id"] == "maplibregl-canvas"
    return ok, {"crosshair": cross, "pid": pid, "expected_pid": want["pid"], "popup": opened["name"], "back": back["id"]}


def key_profile_line(page):
    """A whole profile by keyboard: Profile button, Enter for each end, arrow keys on the chart, Esc back to the button."""
    page.evaluate("map.jumpTo({ center: [41.5, 19.0], zoom: 8, pitch: 0, bearing: 0 })")
    idle(page, "keyboard profile")
    at = press(page, ".profile-ctrl button")["id"]
    hint = page.evaluate(PROFILE)["hint"]
    page.keyboard.press("Enter")
    page.keyboard.press("ArrowRight")
    page.wait_for_timeout(300)
    still(page)
    page.keyboard.press("Enter")
    page.wait_for_function("prof.data && prof.data.length > 0", timeout=180_000, polling=500)
    s = page.evaluate(PROFILE)
    spoken = page.locator("#live").text_content()
    km = km_between(*s["pts"])
    end = press(page, "#prof-chart svg", "End")
    page.keyboard.press("ArrowLeft")
    text = page.locator("#prof-chart svg").get_attribute("aria-valuetext")
    q = page.evaluate("(() => { const p = prof.data[prof.data.length - 5]; return [p.d, p.h]; })()")
    dot = page.evaluate(PROFILE)["dot"]
    page.locator(".maplibregl-canvas").focus()
    page.keyboard.press("Escape")
    back = focus(page)
    read = re.match(r"^([\d,.]+) km · (−?[\d,]+) m · ", text or "")
    ok = (at == "maplibregl-canvas" and "press Enter" in hint and s["pins"] == ["A", "B"] and s["chart"] and km > 20 and s["info"] in spoken and end["ring"] and end["name"]
          and read is not None and near(float(read.group(1).replace(",", "")), q[0], 0.06) and num(read.group(2)) == js_round(q[1]) and dot == 1
          and page.locator("#profile").is_hidden() and back["name"] == "Elevation profile")
    return ok, {"focus_after_button": at, "hint": hint, "km": round(km, 1), "heading": s["info"], "chart_reads": text, "sample": [round(v, 2) for v in q], "back": back["name"]}


def key_profile(page):
    """Profile window: does not hold the focus, which starts on the map; Esc closes it and returns to its button."""
    opened = press(page, ".profile-ctrl button")
    pressed = page.locator(".profile-ctrl button").get_attribute("aria-pressed")
    limit = 40
    stops = tab_round(page, ".profile-ctrl button", limit)      # through the window and out of it
    page.locator("#prof-close").focus()
    page.keyboard.press("Escape")
    back = focus(page)
    ok = (opened["id"] == "maplibregl-canvas" and pressed == "true" and stops[-1]["id"] == "prof-close" and len(stops) < limit and not bad_stops(stops)
          and page.locator("#profile").is_hidden() and back["name"] == "Elevation profile" and back["ring"]
          and page.locator(".profile-ctrl button").get_attribute("aria-pressed") == "false")
    return ok, {"opened": opened["id"], "stops_after_button": [s["id"] for s in stops], "bad": bad_stops(stops), "back": back["name"]}


def key_map(page):
    """MapLibre's own keys: the arrow keys pan the map and + zooms in when the map has the focus."""
    page.evaluate("map.jumpTo({ bearing: 0 })")      # north up: the Orbit check before this can leave the map turned, and 'right' is then not east
    page.locator(".maplibregl-canvas").focus()
    ring = focus(page)["ring"]
    a = page.evaluate("({ c: map.getCenter().toArray(), z: map.getZoom() })")
    page.keyboard.press("ArrowRight")
    page.wait_for_timeout(300)
    still(page)
    b = page.evaluate("({ c: map.getCenter().toArray(), z: map.getZoom() })")
    page.keyboard.press("Equal")
    page.wait_for_timeout(300)
    still(page)
    z = page.evaluate("map.getZoom()")
    return ring and b["c"][0] > a["c"][0] + 0.1 and z > b["z"] + 0.5, {"ring": ring, "lon": [round(a["c"][0], 2), round(b["c"][0], 2)], "zoom": [round(b["z"], 2), round(z, 2)]}


def keyboard(page):
    page.evaluate("() => { goHome(); document.querySelectorAll('details').forEach((d) => { d.open = true; }); document.querySelector('.panel').scrollTop = 0; }")
    still(page)
    stops = tab_round(page, limit=200)
    ids, order = [s["id"] for s in stops], [k for k, prev in zip([s["where"] for s in stops], [None, *[s["where"] for s in stops]]) if k != prev]
    want = page.evaluate("""() => ['#legend input', '#bookmarks button', '.placelist button', '#panel input[type=range]', '.toggles input', '#panel summary', '[data-open]'].map((s) => document.querySelectorAll(s).length)""")
    n_panel = sum(s["where"] == "panel" for s in stops)
    check("keyboard: Tab goes through the skip button, panel, map, map buttons and intro card in that order; every stop has a name and a focus ring and is in view",
          order == ["page", "panel", "map", "intro"] and ids[0] == "skip" and not bad_stops(stops) and all(want) and n_panel == sum(want) + 6      # + language button, All on, All off, Play tour, Home, Auto
          and {"exag", "exag-auto", "shade", "light", "opacity", "tour-play", "tour-home", "all-on", "all-off", "tilt-btn", "orbit-btn", "ve-chip"} <= set(ids),
          stops=len(stops), in_panel=n_panel, expected_in_panel=sum(want) + 6, order=order, bad=bad_stops(stops))

    press(page, "#legend input", "Space")
    off = page.evaluate(LEGEND)["items"][0][2:]
    press(page, "#legend input", "Space")
    on = page.evaluate(LEGEND)["items"][0][2:]
    press(page, "#opacity", "ArrowLeft")
    opacity = page.locator("#opacity-val").text_content()
    press(page, "#opacity", "ArrowRight")
    press(page, 'input[data-layer="plates"]', "Space")
    plates = page.evaluate(VISIBILITY, OVERLAYS["plates"])
    press(page, 'input[data-layer="plates"]', "Space")
    press(page, "details.explore > summary")
    folded = page.evaluate("document.querySelector('details.explore').open")
    hidden = [s["id"] for s in tab_round(page, "details.explore > summary", 3)]
    press(page, "details.explore > summary")
    check("keyboard: Space switches a class and an overlay, arrows move a slider, Enter folds Explore and its lists leave the tab order",
          off == [False, True] and on == [True, False] and opacity == "0.70" and set(plates) == {"none"} and not folded and hidden[1] == "exag",
          class_off=off, class_on=on, opacity=opacity, plates=plates, stops_after_folded_explore=hidden)

    ok, got = key_windows(page, lambda win: win)
    check("keyboard: windows take the focus, keep Tab inside, close with Esc and return the focus to their button", ok, **got)

    page.evaluate("document.querySelectorAll('.stable-wrap').forEach((d) => { d.open = false; })")
    cards = {}
    for sel in ("#bookmarks button", "#sites button", "#caps button", "#volcs button"):
        ok, got = key_card(page, sel, page.locator(sel).first.get_attribute("data-name") or "button")      # bookmarks have no name attribute
        cards[sel] = (ok and page.evaluate("(s) => document.activeElement === document.querySelector(s)", sel), got)
    current_of = "[...document.querySelectorAll('#panel [aria-current]')].map((b) => b.textContent)"
    page.locator("#bookmarks button").nth(2).press("Enter")
    marked = page.evaluate(current_of)
    page.keyboard.press("Escape")
    check("keyboard: tour stop, geosite, capital and volcano cards take the focus, close with Esc and return it to their list entry; the open entry is aria-current",
          all(ok for ok, _ in cards.values()) and len(marked) == 1 and marked[0].startswith("3. ") and not page.evaluate(current_of), marked=marked, **{k: v for k, (_, v) in cards.items()})

    page.evaluate("goHome()")
    ok, got = key_tour(page, len(page.evaluate(STOPS)))
    check("keyboard: tour started from the intro card; Stop, Prev, Next and Home never lose the focus", ok, **got)

    states = []
    for _ in range(2):
        press(page, "#orbit-btn")
        states.append(page.locator("#orbit-btn").get_attribute("aria-pressed"))
    before = page.locator("#tilt-btn").get_attribute("aria-label")
    press(page, "#tilt-btn")
    page.wait_for_function("map.getPitch() < 5 && !map.isMoving()", timeout=60_000, polling=200)
    after = page.locator("#tilt-btn").get_attribute("aria-label")
    chip = press(page, "#ve-chip")
    check("keyboard: Orbit reports pressed, 2D / 3D names the view it switches to, the exaggeration chip moves the focus to Display",
          states == ["true", "false"] and before == "Switch to 2D view" and after == "Switch to 3D view" and chip["name"].startswith("Display") and chip["seen"],
          orbit=states, tilt=[before, after], chip_focus=chip["name"][:20])
    ok, got = key_profile(page)
    check("keyboard: the Profile button sends the focus to the map, the window does not trap it; Esc closes it and returns to the Profile button", ok, **got)
    ok, got = key_map(page)
    check("keyboard: arrow keys and + still move the map when it has the focus", ok, **got)
    skip = press(page, "#skip")
    check("keyboard: 'Skip to the map' puts the focus on the map", skip["id"] == "maplibregl-canvas" and skip["ring"], focus=skip["id"])
    ok, got = key_popup(page)
    check("keyboard: Enter on the map opens the popup of the polygon at the crosshair; Esc returns to the map", ok, **got)
    ok, got = key_profile_line(page)
    check("keyboard: a profile can be drawn and read without a mouse", ok, **got)

    page.emulate_media(reduced_motion="reduce")
    page.evaluate("() => { window.__moves = 0; map.on('move', () => { window.__moves++; }); }")
    press(page, "#bookmarks button")
    still(page)
    r = page.evaluate("({ moves: window.__moves, pitch: map.getPitch(), want: STOPS[0].pitch ?? STOPS[0].camera.pitch })")
    page.emulate_media(reduced_motion="no-preference")
    check("with the system's 'reduce motion' setting a tour stop is reached without a flight", 1 <= r["moves"] <= 4 and near(r["pitch"], r["want"], 0.5), **r)


# ---------------------------------------------------------------- phone
def phone_first_view(phone):
    load(phone, "phone first view")
    r = phone.evaluate("""() => { const b = document.getElementById('panel').getBoundingClientRect(); return { intro: !document.getElementById('intro').hidden,
      panelOnScreen: b.top < innerHeight && b.bottom > 0 && b.left < innerWidth && b.right > 0, legendButton: getComputedStyle(document.getElementById('panel-open')).display !== 'none',
      pageWidth: [document.documentElement.scrollWidth, innerWidth] }; }""")
    check("phone first view: panel folded away behind the Legend button, intro card shown, no sideways scroll",
          r["intro"] and not r["panelOnScreen"] and r["legendButton"] and r["pageWidth"][0] <= r["pageWidth"][1], **r)
    shot(phone, "ui_phone_first_view")

    q = phone.evaluate(XY, [45.5, 23.0])
    a = readout(phone, lambda: phone.touchscreen.tap(q["x"], q["y"]))
    pid = phone.evaluate("document.querySelector('.maplibregl-popup .pid')?.textContent ?? null")
    check("phone: a tap shows the readout with the tile elevation and opens the popup",
          q["free"] and a["m"] is not None and a["m"] == a["tile_m"] and phone.locator("#readout").is_visible() and bool(pid), readout=a["text"], tile_m=a["tile_m"], pid=pid)
    phone.locator(".maplibregl-popup-close-button").tap()


def phone_panel(phone):
    phone.locator("#panel-open").tap()
    settle(phone, "document.body.classList.contains('panel-visible')")
    at_rest(phone, "#panel")
    r = phone.evaluate("""() => { const b = document.getElementById('panel').getBoundingClientRect(); return { shown: document.body.classList.contains('panel-visible'),
      box: [b.left, b.top, b.right, b.bottom].map(Math.round), inView: b.left >= 0 && b.top >= 0 && b.right <= innerWidth && b.bottom <= innerHeight,
      classes: document.querySelectorAll('#legend li').length, legendButton: getComputedStyle(document.getElementById('panel-open')).display !== 'none' }; }""")
    check("phone: the Legend button opens the panel as a sheet inside the screen", r["shown"] and r["inView"] and r["classes"] == 8 and not r["legendButton"], **r)
    shot(phone, "ui_phone_panel")

    phone.locator('[data-open="stats-win"]').tap()
    w = window_state(phone, "stats-win")
    stats_ok = w["open"] and w["inView"] and w["fitsWidth"] and not w["panelShown"]
    phone.locator("#stats-win .win-close").tap()
    stats_ok = stats_ok and not window_state(phone, "stats-win")["open"]
    phone.locator("#panel-open").tap()
    settle(phone, "document.body.classList.contains('panel-visible')")
    at_rest(phone, "#panel")
    phone.locator('[data-open="about-win"]').tap()
    w = window_state(phone, "about-win")
    check("phone: statistics and About windows open from the panel, fit the screen and fold the panel away",
          stats_ok and w["open"] and w["inView"] and w["fitsWidth"] and not w["panelShown"], statistics_ok=stats_ok, about=w)
    shot(phone, "ui_phone_about")
    phone.locator("#about-win .win-close").tap()


def phone_tour(phone):
    stops = phone.evaluate(STOPS)
    n = len(stops)
    phone.locator("#intro-tour").tap()
    s = phone.evaluate(TOUR)
    running = s["caption"] and s["title"] == f"1. {stops[0]['title']}" and s["capStop"] and s["playOff"] and not s["intro"]
    phone.locator("#cap-stop").tap()
    s = phone.evaluate(TOUR)
    check("phone: 'Take the tour' starts the tour and Stop in the caption stops it",
          running and not s["capStop"] and not s["playOff"] and s["stopOff"] and s["caption"], running=running, stop_in_caption=s["capStop"])
    if not s["count"].startswith("1 /"):      # a tap can take longer than a stop in software rendering: the tour had moved on
        phone.evaluate("goTo(0)")
    still(phone)
    idle(phone, "phone tour stop 1")
    phone.wait_for_function(PHOTO_LOADED, timeout=30_000)
    s = phone.evaluate(TOUR)
    check("phone: caption with Prev / Next inside the screen, no sideways scroll",
          s["inView"] and s["navShown"] and s["count"] == f"1 / {n}" and s["prevOff"] and not s["nextOff"] and s["photo"] and s["pageWidth"][0] <= s["pageWidth"][1],
          count=s["count"], in_view=s["inView"], page_width=s["pageWidth"])
    shot(phone, "ui_phone_tour_prevnext")
    phone.locator("#cap-next").tap()
    s = phone.evaluate(TOUR)
    stepped = s["title"] == f"2. {stops[1]['title']}" and s["count"] == f"2 / {n}"
    phone.locator("#cap-home").tap()
    s = phone.evaluate(TOUR)
    check("phone: Next steps on and Home returns to the intro card", stepped and not s["caption"] and s["intro"], stepped=stepped, intro=s["intro"])


def phone_places(phone):
    """The card covers the top of the map: a place must end in the middle of the free part below it, whatever the
    ground height, and a lava field must end wholly below the card."""
    data = phone.evaluate("""async () => { const g = async (f) => (await (await fetch(f)).json()).features;
      return { cap: await g('data/capitals.geojson'), site: await g('data/geoheritage.geojson'), volc: await g('data/volcanoes.geojson') }; }""")
    # A plateau city, a zoom-13 site (off the bottom of the screen before v1.1.1), and a mapped lava field.
    for kind, box, name in [("cap", "caps", "Riyadh"), ("site", "sites", "Wabar impact craters"), ("volc", "volcs", "Harrat Kishb")]:
        f = next(f for f in data[kind] if f["properties"]["name"] == name)
        phone.evaluate("([b, n]) => document.querySelector(`#${b} button[data-name=\"${n}\"]`).click()", [box, name])
        phone.wait_for_timeout(300)
        still(phone)
        idle(phone, f"phone {name}")
        r = phone.evaluate("""(ll) => { const p = map.project(ll), h = map.getContainer().clientHeight, b = document.getElementById('caption').getBoundingClientRect().bottom;
          return { x: Math.round(p.x), y: Math.round(p.y), card: Math.round(b), middle: Math.round((b + h) / 2), h }; }""", f["geometry"]["coordinates"])
        if kind == "volc":
            v = phone.evaluate(FIELD, f["properties"]["pids"])
            check(f"phone: {name}: the whole lava field is on screen below the card", v["vertices"] > 0 and v["onScreen"] == v["vertices"] and v["underCard"] == 0, **v)
        else:
            check(f"phone: {name} is in the middle of the map below its card", near(r["y"], r["middle"], 60) and near(r["x"], 195, 10), **r)
        shot(phone, f"ui_phone_place_{kind}")
    # Tour stops: every flag and area label below the card and on screen (Asir, Hajar, Dhofar: the widest ones).
    for i in (1, 7, 9):
        phone.evaluate("(i) => document.querySelectorAll('#bookmarks button')[i].click()", i)
        phone.wait_for_timeout(300)
        still(phone)
        idle(phone, f"phone tour stop {i + 1}")
        r = phone.evaluate("""(i) => { const m = STOPS[i].marks, c = document.getElementById('caption').getBoundingClientRect(), W = map.getContainer().clientWidth, H = map.getContainer().clientHeight;
          const pts = [...(m.flags || []).map((f) => [f[0], [f[2], f[3]]]), ...(m.areas || []).map((a) => [a[0], [a[1], a[2]]])];
          return { marks: pts.length, hidden: pts.filter(([, ll]) => { const p = map.project(ll); return p.x < 0 || p.x > W || p.y > H || p.y < c.bottom; }).map((p) => p[0]) }; }""", i)
        check(f"phone: tour stop {i + 1}: flags and area labels on screen below the card", r["marks"] > 1 and not r["hidden"], **r)
    phone.locator("#cap-home").tap()


def phone_profile(phone):
    phone.evaluate("map.jumpTo({ center: [57.28, 22.75], zoom: 7.3, pitch: 30, bearing: 0 })")
    idle(phone, "phone Hajar view")
    phone.locator(".profile-ctrl button").tap()
    ends = [spot(phone, 57.0, 23.8), spot(phone, 57.55, 22.75)]      # Batinah coast, across Jabal Shams, to the interior
    for i, q in enumerate(ends, 1):
        phone.touchscreen.tap(q["x"], q["y"])
        settle(phone, f"prof.pts.length >= {i}")
    phone.wait_for_function("prof.data && prof.data.length > 0", timeout=180_000, polling=500)
    idle(phone, "phone Hajar profile")
    s = phone.evaluate(PROFILE)
    check("phone: profile across the Hajar; window and chart inside the screen",
          all(q["free"] for q in ends) and s["n"] == 400 and s["pins"] == ["A", "B"] and PROFILE_INFO.match(s["info"]) is not None and s["inView"] and 0 < s["chartWidth"] <= s["width"]
          and s["max"] > 2000 and s["popups"] == 0, heading=s["info"], chart_width=s["chartWidth"], screen_width=s["width"], classes=s["legend"])
    shot(phone, "ui_phone_profile_hajar")
    phone.locator("#prof-close").tap()
    check("phone: × closes the profile tool", not phone.evaluate(PROFILE)["shown"])


def phone_keyboard(phone):
    phone.evaluate("() => { goHome(); document.body.classList.remove('panel-visible'); }")
    still(phone)
    at_rest(phone, "#panel")
    folded = tab_round(phone)
    check("phone, keyboard: the folded panel takes no focus: Tab goes from the skip button to Legend and Explore; every stop is named, ringed and in view",
          len(folded) > 2 and [s["id"] for s in folded[:3]] == ["skip", "panel-open", "explore-open"] and not any(s["where"] == "panel" for s in folded) and not bad_stops(folded),
          stops=[s["id"] for s in folded], bad=bad_stops(folded))

    phone.evaluate("document.getElementById('panel').scrollTop = 300")      # left scrolled down, as after a visit to its last sections
    press(phone, "#panel-open")
    at_rest(phone, "#panel")      # the sheet slides in: measure where the focus is once it is up
    first = focus(phone)
    stops = [first, *tab_round(phone, "#panel-close")]
    in_panel = [s for s in stops if s["where"] == "panel"]
    left = phone.evaluate("document.body.classList.contains('panel-visible')")
    press(phone, "#panel-open")
    at_rest(phone, "#panel")
    phone.keyboard.press("Escape")
    back = focus(phone)
    check("phone, keyboard: Legend moves the focus into the panel; tabbing out or Esc folds it away, Esc returns the focus to Legend",
          first["id"] == "panel-close" and len(in_panel) >= 18 and not bad_stops(in_panel) and not left and back["id"] == "panel-open" and not phone.evaluate("document.body.classList.contains('panel-visible')"),
          first=first["id"], in_panel=len(in_panel), bad=bad_stops(in_panel), open_after_tabbing_out=left, back=back["id"])
    at_rest(phone, "#panel")

    ok, got = key_windows(phone, lambda win: "panel-open")
    check("phone, keyboard: windows take the focus, keep Tab inside, close with Esc; the focus goes to Legend (their button is in the folded panel)", ok, **got)

    summary = press(phone, "#explore-open")
    at_rest(phone, "#panel")
    ok, got = key_card(phone, "#bookmarks button", "explore-open")
    check("phone, keyboard: Explore opens the panel at that section; a tour stop's card takes the focus, closes with Esc and hands the focus to Explore",
          ok and summary["name"] == "Explore", section=summary["name"], **got)
    phone.evaluate("goHome()")
    ok, got = key_tour(phone, len(phone.evaluate(STOPS)))
    check("phone, keyboard: tour started from the intro card; Stop, Prev, Next and Home never lose the focus", ok, **got)
    ok, got = key_profile(phone)
    check("phone, keyboard: the Profile button sends the focus to the map, the window does not trap it; Esc returns to the Profile button", ok, **got)
    ok, got = key_map(phone)
    check("phone, keyboard: arrow keys and + still move the map", ok, **got)


SHARE = """(s) => { const e = document.querySelector(s), b = e.getBoundingClientRect(); return {
  share: Math.round(100 * (Math.min(innerWidth, b.right) - Math.max(0, b.left)) * (Math.min(innerHeight, b.bottom) - Math.max(0, b.top)) / innerWidth / innerHeight),
  inView: b.left >= -1 && b.top >= -1 && b.right <= innerWidth + 1 && b.bottom <= innerHeight + 1, noSideScroll: e.scrollWidth <= e.clientWidth + 1 && document.documentElement.scrollWidth <= innerWidth }; }"""
OVER_BUTTONS = """(s) => { const a = document.querySelector(s).getBoundingClientRect(); return [...document.querySelectorAll('.maplibregl-ctrl-top-right button, .pills button')].filter((e) => {
  const b = e.getBoundingClientRect(); return b.width && a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom; }).length; }"""


def phone_space(phone):
    """The map keeps most of the screen: share of the screen taken by each thing, upright, small and sideways."""
    limits = {"panel": 51, "win": 73, "card": 23, "details": 51}      # per cent
    for w, h in ((390, 844), (360, 640), (844, 390)):
        phone.set_viewport_size({"width": w, "height": h})
        phone.evaluate("() => { goHome(); }")
        still(phone)
        got = {}
        phone.locator("#panel-open").tap()
        at_rest(phone, "#panel")
        got["panel"] = phone.evaluate(SHARE, "#panel")
        one = phone.evaluate("[...document.querySelectorAll('.sec')].filter((s) => s.open).length")
        phone.locator("details.key > summary").tap()
        settle(phone, "document.querySelector('details.key').open")
        two = phone.evaluate("[...document.querySelectorAll('.sec')].filter((s) => s.open).map((s) => s.className)")
        phone.evaluate("document.getElementById('panel').scrollTop = 9999")
        x_panel = phone.evaluate("(() => { const b = document.getElementById('panel-close').getBoundingClientRect(); return document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2)?.id; })()")
        phone.locator("#panel-close").tap()
        at_rest(phone, "#panel")
        x_win = []
        for win in ("stats-win", "strat-win", "about-win"):
            phone.evaluate("(w) => document.querySelector(`[data-open=\"${w}\"]`).click()", win)
            at_rest(phone, f"#{win} .win")
            got[win] = phone.evaluate(SHARE, f"#{win} .win")
            x_win.append(phone.evaluate("""(w) => { const x = document.querySelector(`#${w} .win`); x.scrollTop = 9999; const b = x.querySelector('.win-close').getBoundingClientRect();
              return document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2) === x.querySelector('.win-close') && b.width >= 40; }""", win))
            phone.locator(f"#{win} .win-close").tap()
        phone.evaluate("document.querySelector('#sites button').click()")
        got["card"], over = phone.evaluate(SHARE, "#caption"), phone.evaluate(OVER_BUTTONS, "#caption")
        still(phone)
        phone.locator("#cap-more").tap()
        got["details"], over2 = phone.evaluate(SHARE, "#caption"), phone.evaluate(OVER_BUTTONS, "#caption")
        photo = phone.locator("#caption .cap-photo img").is_visible()
        phone.locator("#cap-more").tap()
        folded = not phone.locator("#caption .cap-photo").is_visible() and phone.locator("#cap-more").get_attribute("aria-expanded") == "false"
        phone.locator("#cap-home").tap()
        phone.evaluate("startTour()")      # most buttons at once: Prev, Next, Details, Stop
        rows = phone.evaluate("new Set([...document.querySelectorAll('.caption-actions button')].filter((e) => e.offsetWidth).map((e) => e.offsetTop)).size")
        phone.evaluate("stopTour()")
        rows = max(rows, phone.evaluate("new Set([...document.querySelectorAll('.caption-actions button')].filter((e) => e.offsetWidth).map((e) => e.offsetTop)).size"))
        phone.evaluate("goHome()")
        fits = rows == 1 and all(g["inView"] and g["noSideScroll"] and g["share"] <= limits.get(k, limits["win"]) for k, g in got.items())
        check(f"phone {w} x {h}: panel, windows and cards leave the map in view; × always in reach; one panel section open at a time; Details unfolds the card",
              fits and one == 1 and two == ["sec key"] and x_panel == "panel-close" and all(x_win) and not over and not over2 and photo and folded,
              share_percent={k: g["share"] for k, g in got.items()}, not_fitting=[k for k, g in got.items() if not (g["inView"] and g["noSideScroll"])], sections=[one, two],
              close_in_reach=[x_panel, *x_win], map_buttons_covered=[over, over2], photo_in_details=photo, folded_again=folded, button_rows=rows)
        if w == 844:
            phone.evaluate("document.querySelector('#bookmarks button').click()")
            still(phone)
            idle(phone, "phone sideways tour stop 1")
            shot(phone, "ui_phone_sideways")
            phone.locator("#cap-home").tap()
    phone.set_viewport_size({"width": 390, "height": 844})


HALF = sys.argv[1] if len(sys.argv) > 1 else "all"   # the halves share nothing, so they can run side by side

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROMIUM, args=ARGS)

    page = browser.new_page(viewport={"width": 1400, "height": 900})
    watch(page)
    for name, part in [("first view", first_view), ("legend", legend), ("windows", windows), ("overlays, popup and symbols", overlays),
                       ("tour", tour), ("Explore", explore), ("profile", profile), ("keyboard", keyboard)] if HALF != "phone" else []:
        run(name, part, page)
    page.close()

    phone = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    watch(phone)
    for name, part in [("phone first view", phone_first_view), ("phone panel and windows", phone_panel), ("phone tour", phone_tour), ("phone places", phone_places),
                       ("phone profile", phone_profile), ("phone keyboard", phone_keyboard), ("phone space", phone_space)] if HALF != "desktop" else []:
        run(name, part, phone)
    phone.close()
    browser.close()

check("the map reaches MapLibre's idle state after every step (map.loaded() not stuck)", not not_idle, not_idle=not_idle)
errors += still_failing(dropped)
check("no console errors", not errors, errors=errors[:6], dropped_downloads_that_work_on_retry=[] if errors else dropped[:6])
failed = [n for n, ok in results if not ok]
print(f"SUMMARY {len(results) - len(failed)}/{len(results)} passed", json.dumps(failed, ensure_ascii=False))
sys.exit(1 if failed else 0)
