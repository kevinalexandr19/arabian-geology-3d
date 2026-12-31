"""3D-view check: scale-aware vertical exaggeration, Display sliders, 2D / 3D and Orbit buttons, flags on terrain,
popups and the profile tool on the exaggerated terrain.

Serve the site first:  python -m http.server -d docs 8000
Then:                  python notebooks/view3d_check.py
Prints one PASS/FAIL line per check, with the measured values, and writes notebooks/view3d_*.png.
With software rendering the run takes about eleven minutes (terrain tiles decode slowly).

The exaggeration law is written out again here (LAW), so the viewer is checked against the documented
formula, not against itself.
"""

import json
import math
import sys
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "http://localhost:8000/"
OUT = Path(__file__).resolve().parent
CHROMIUM = "/opt/pw-browsers/chromium" if Path("/opt/pw-browsers/chromium").is_file() else None
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
errors, dropped, results, not_idle = [], [], [], []


def LAW(z):
    """Documented Auto law: 1.5x from zoom 9.9 inwards, x2^0.74 per zoom level outwards, capped at 16x."""
    return min(16.0, max(1.5, 1.5 * 2 ** (0.74 * (9.9 - z))))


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
    print("PASS" if ok else "FAIL", name, json.dumps(info, ensure_ascii=False))


def near(a, b, tol):
    return abs(a - b) <= tol


# Idle = camera still and no tile still loading (three polls in a row), then MapLibre's own 'idle' event (the
# viewer re-seats the flags there). mapIdle is false if that event does not come within a minute: map.loaded()
# is then stuck, which is what a reloaded raster-dem source does in MapLibre 5.6.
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

STATE = """() => ({
  z: map.getZoom(), p: map.getPitch(), b: map.getBearing(), c: map.getCenter().toArray(), E: map.terrain.exaggeration,
  lab: document.getElementById('exag-val').textContent, chip: document.getElementById('ve-chip').textContent,
  tilt: document.getElementById('tilt-btn').textContent, slider: +document.getElementById('exag').value,
  auto: document.getElementById('exag-auto').checked, orbit: document.getElementById('orbit-btn').classList.contains('on'),
  rebuilds: window.__rebuilds,
})"""

# Foot of the first tour flag (bottom of its pole) against the projected position of its summit.
FLAG = """(ll) => {
  const r = document.querySelector('.flag .flag-pole').getBoundingClientRect();
  const m = document.getElementById('map').getBoundingClientRect();
  const p = map.project(ll);
  return { foot: [r.left + r.width / 2 - m.left, r.bottom - m.top], proj: [p.x, p.y] };
}"""


def idle(page, what, limit=150_000, settle=1200):
    r = page.evaluate(IDLE, limit)
    if not r["mapIdle"]:
        not_idle.append(what)
    page.wait_for_timeout(settle)
    return r["ms"]


def still(page):
    page.wait_for_function("!map.isMoving()", timeout=120_000, polling=200)
    page.wait_for_timeout(500)


# A wheel notch just before the end of an orbit leg. MapLibre takes 40 ms to recognise the wheel and then waits for a
# frame; the next leg starts in between, as the moveend handler would start it. Blocking the page makes both timers
# due together, so that no frame gets between them.
WHEEL_AT_LEG_END = """([x, y]) => new Promise((done) => {
  const zoom = map.getZoom();
  map.getCanvas().dispatchEvent(new WheelEvent('wheel', { deltaY: -120, clientX: x, clientY: y, bubbles: true, cancelable: true }));
  setTimeout(() => { if (orbit.on) orbitLeg(false); done(zoom); }, 40);
  for (const t = performance.now(); performance.now() - t < 80;);
})"""

# Bearing change in degrees per second over at least `ms`, sampled on the map's own move events (0 if it does not
# move). Two things distort it when a frame takes seconds (no GPU), and are kept out:
# - the recorder goes first in the listener list, because the listeners before it (markers reading the depth
#   buffer) can block for a second or more and make the clock late;
# - only samples of one orbit leg are compared (`orbit.until` is the end of the leg), because the orbit waits one
#   frame between two legs. Sampling goes on, up to 40 s, until one leg has given three samples.
RATE = """(ms) => new Promise((res) => {
  const S = [], t0 = performance.now(), rec = () => S.push([performance.now(), map.getBearing(), orbit.until]);
  map.on('move', rec);
  const L = map._listeners.move; L.unshift(L.splice(L.indexOf(rec), 1)[0]);
  const longest = () => {
    const legs = new Map();
    for (const s of S) if (s[0] < s[2]) legs.set(s[2], [...(legs.get(s[2]) || []), s]);
    return [...legs.values()].sort((a, b) => b.length - a.length)[0] || [];
  };
  const poll = () => {
    const t = performance.now() - t0, leg = longest();
    if (t < ms || (S.length && leg.length < 3 && t < 40000 && map.isMoving())) return setTimeout(poll, 100);
    map.off('move', rec);
    if (S.length < 2) return res(0);
    const g = leg.length > 1 ? leg : S, a = g[0], b = g[g.length - 1];   // outside an orbit leg: any movement counts
    res((((b[1] - a[1]) % 360) + 360) % 360 / ((b[0] - a[0]) / 1000));
  };
  poll();
})"""


def orbit_stopped(page):
    """Give a click, drag or wheel time to get through: without a GPU it can wait 8 s for a frame. An orbit that does
    not stop within a minute is still turning when the check after this measures it, and fails there."""
    try:
        page.wait_for_function("!orbit.on && !map.isMoving()", timeout=60_000, polling=100)
    except Exception:  # noqa: BLE001
        pass


def turn_rate(page, wait_ms):
    return page.evaluate(RATE, wait_ms)


# Longitude/latitude grid over the view, for the popup check: points on mapped geology, on the bare map canvas,
# not where a click opens a place card or a plate-boundary note, and not hidden behind relief. The polygon that
# contains each point comes from the viewer's own point-in-polygon index (geologyAt), not from the rendering.
GRID = """async () => {
  const idx = await loadGeoIndex();
  const r = document.getElementById('map').getBoundingClientRect(), b = map.getBounds(), out = [];
  const mpp = 78271.5 * Math.cos(map.getCenter().lat * Math.PI / 180) / 2 ** map.getZoom();
  const cards = [...visibleLayers(PLACE_LAYERS), ...visibleLayers(CITY_LAYERS), ...visibleLayers(['plates', 'plates-conv'])];
  const NX = 12, NY = 9;
  for (let i = 0; i < NX; i++) for (let j = 0; j < NY; j++) {
    const lon = b.getWest() + (b.getEast() - b.getWest()) * (i + 0.5) / NX, lat = b.getSouth() + (b.getNorth() - b.getSouth()) * (j + 0.5) / NY;
    const g = geologyAt(idx, lon, lat);
    if (!g) continue;
    const p = map.project([lon, lat]);
    if (p.x < 20 || p.y < 20 || p.x > r.width - 20 || p.y > r.height - 20) continue;
    const el = document.elementFromPoint(r.left + p.x, r.top + p.y);
    if (!el || !el.classList.contains('maplibregl-canvas')) continue;
    if (map.queryRenderedFeatures([[p.x - 9, p.y - 9], [p.x + 9, p.y + 9]], { layers: cards }).length) continue;
    const back = map.unproject(p);
    if (haversineKm([lon, lat], [back.lng, back.lat]) * 1000 > 4 * mpp) continue;
    out.push({ lon, lat, pid: g.pid, x: r.left + p.x, y: r.top + p.y });
  }
  return out;
}"""
# Is the expected polygon within 3 px of the click? (a point beside a contact)
NEAR = """([x, y, pid]) => {
  const r = document.getElementById('map').getBoundingClientRect();
  return map.queryRenderedFeatures([[x - r.left - 3, y - r.top - 3], [x - r.left + 3, y - r.top + 3]], { layers: ['geology-fill'] }).some((f) => f.properties.pid === pid);
}"""
NO_POPUP = "document.querySelectorAll('.maplibregl-popup').forEach((e) => e.remove())"


def popup_check(page, name):
    pts = page.evaluate(GRID)
    exact, near, wrong = 0, 0, []
    for q in pts:
        page.evaluate(NO_POPUP)
        page.mouse.click(q["x"], q["y"])
        page.wait_for_timeout(150)
        got = page.evaluate("document.querySelector('.maplibregl-popup .pid')?.textContent ?? null")
        if got == q["pid"]:
            exact += 1
        elif got and page.evaluate(NEAR, [q["x"], q["y"], q["pid"]]):
            near += 1
        else:
            wrong.append({"lonlat": [round(q["lon"], 3), round(q["lat"], 3)], "expected": q["pid"], "got": got})
    page.evaluate(NO_POPUP)
    s = page.evaluate(STATE)
    check(f"popup gives the polygon that contains the clicked point ({name})",
          len(pts) >= 8 and not wrong and exact >= 0.8 * len(pts),
          E=round(s["E"], 2), pitch=round(s["p"]), points=len(pts), exact=exact, beside_a_contact_within_3px=near, wrong=wrong[:5])


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROMIUM, args=ARGS)

    # ---------------- Desktop ----------------
    page = browser.new_page(viewport={"width": 1400, "height": 900})
    watch(page)
    page.goto(URL)
    page.wait_for_function("typeof map !== 'undefined' && map.loaded()", timeout=180_000)
    idle(page, "first view")
    # Count terrain rebuilds from here on: zooming must not call setTerrain again.
    page.evaluate("() => { window.__rebuilds = 0; const st = map.setTerrain.bind(map); map.setTerrain = (...a) => { window.__rebuilds++; return st(...a); }; }")

    s = page.evaluate(STATE)
    check("home: Auto, 16x for the whole peninsula, shown in the panel and in the chip",
          near(s["E"], LAW(s["z"]), 0.01) and near(s["E"], 16, 0.01) and s["lab"] == "auto · 16×"
          and s["chip"] == "Vertical 16×" and s["tilt"] == "2D" and s["auto"],
          zoom=round(s["z"], 2), E=s["E"], label=s["lab"], chip=s["chip"], tilt=s["tilt"])
    page.screenshot(path=OUT / "view3d_home.png")
    popup_check(page, "first view")

    # Flight to tour stop 2 (Hijaz-Asir): the factor follows the zoom on every rendered frame.
    page.evaluate("() => { window.__F = []; window.__rec = () => window.__F.push([map.getZoom(), map.terrain.exaggeration]);"
                  " map.on('render', window.__rec); goTo(1, 3500); }")
    still(page)
    frames = page.evaluate("() => { map.off('render', window.__rec); return window.__F; }")
    dev = max(abs(e - LAW(z)) / LAW(z) for z, e in frames)
    s = page.evaluate(STATE)
    check("flight: E = law(zoom) on every rendered frame (relative deviation <= 0.5 %)", len(frames) > 2 and dev <= 0.005,
          frames=len(frames), max_rel_dev=round(dev, 5), zoom_range=[round(min(f[0] for f in frames), 2), round(max(f[0] for f in frames), 2)])
    check("flight lands on the stop camera, E = law(8) = 3.98",
          near(s["c"][0], 42.6, 0.03) and near(s["c"][1], 18.8, 0.03) and near(s["z"], 8, 0.06) and near(s["p"], 62, 0.5)
          and near(s["b"], 65, 0.5) and near(s["E"], LAW(8), 0.03) and s["chip"] == "Vertical 4.0×",
          center=[round(v, 3) for v in s["c"]], zoom=round(s["z"], 3), pitch=round(s["p"], 1), bearing=round(s["b"], 1),
          E=round(s["E"], 3), law=round(LAW(8), 3), chip=s["chip"])
    at_end = page.evaluate(FLAG, [42.369, 18.266])
    idle(page, "tour stop 2")
    f1 = page.evaluate(FLAG, [42.369, 18.266])
    check("flag stays on its summit when finer terrain tiles arrive after the flight",
          near(f1["foot"][0], f1["proj"][0], 2) and near(f1["foot"][1], f1["proj"][1], 2),
          foot=[round(v) for v in f1["foot"]], summit=[round(v) for v in f1["proj"]],
          summit_moved_px=round(math.dist(f1["proj"], at_end["proj"]), 1))
    page.screenshot(path=OUT / "view3d_asir.png")

    # Display: the slider takes over from Auto; Auto comes back with the checkbox.
    page.evaluate("document.querySelector('details.controls').open = true")
    page.locator("#exag").fill("3")
    page.wait_for_timeout(500)
    s = page.evaluate(STATE)
    f2 = page.evaluate(FLAG, [42.369, 18.266])
    check("slider: fixed 3.0x, Auto off", near(s["E"], 3, 1e-6) and not s["auto"] and s["lab"] == "3.0×" and s["chip"] == "Vertical 3.0×",
          E=s["E"], label=s["lab"], chip=s["chip"], auto=s["auto"])
    check("flag follows a change of the factor at rest",
          near(f2["foot"][0], f2["proj"][0], 2) and near(f2["foot"][1], f2["proj"][1], 2) and math.dist(f2["proj"], f1["proj"]) > 3,
          foot=[round(v) for v in f2["foot"]], summit=[round(v) for v in f2["proj"]], summit_moved_px=round(math.dist(f2["proj"], f1["proj"]), 1))
    page.evaluate("map.jumpTo({ zoom: 6.5 })")
    page.wait_for_timeout(400)
    s = page.evaluate(STATE)
    check("fixed factor is kept when the zoom changes", near(s["E"], 3, 1e-6) and s["lab"] == "3.0×", zoom=s["z"], E=s["E"])
    page.locator("#exag-auto").check()
    page.wait_for_timeout(400)
    s = page.evaluate(STATE)
    check("Auto on again: E = law(6.5) = 8.58", near(s["E"], LAW(6.5), 0.03) and s["lab"] == "auto · 8.6×" and near(s["slider"], s["E"], 0.06),
          E=round(s["E"], 3), law=round(LAW(6.5), 3), label=s["lab"], slider=s["slider"])
    page.locator("#exag").fill("0")
    page.wait_for_timeout(300)
    s = page.evaluate(STATE)
    check("slider at 0: flat terrain", s["E"] == 0 and s["lab"] == "0.0×", E=s["E"], label=s["lab"])
    page.locator("#exag-auto").check()

    # Display: relief shading and light direction.
    page.locator("#shade").fill("0.5")
    page.locator("#light").fill("90")
    page.wait_for_timeout(400)
    r = page.evaluate("({ ex: map.getPaintProperty('hillshade', 'hillshade-exaggeration'), dir: map.getPaintProperty('hillshade', 'hillshade-illumination-direction'),"
                      " sv: document.getElementById('shade-val').textContent, lv: document.getElementById('light-val').textContent })")
    check("shading 50 % and light from the east",
          r["ex"] == ["interpolate", ["linear"], ["zoom"], 5, 0.35, 8, 0.35, 10, 0.26, 12, 0.19] and r["dir"] == [0, 45, 90, 135]
          and r["sv"] == "50%" and r["lv"] == "from east", **r)
    page.locator("#shade").fill("1")
    page.locator("#light").fill("315")
    idle(page, "shading and light sliders")
    page.locator("details.controls").scroll_into_view_if_needed()
    page.locator("details.controls").screenshot(path=OUT / "view3d_display.png")

    # 2D / 3D button.
    page.evaluate("map.jumpTo({ center: [42.6, 18.8], zoom: 8, pitch: 62, bearing: 65 })")
    page.locator("#tilt-btn").click()
    still(page)
    s = page.evaluate(STATE)
    check("2D button: pitch 0, button now reads 3D", near(s["p"], 0, 0.01) and s["tilt"] == "3D", pitch=s["p"], button=s["tilt"])
    page.locator("#tilt-btn").click()
    still(page)
    s = page.evaluate(STATE)
    check("3D button: pitch 60, button now reads 2D", near(s["p"], 60, 0.01) and s["tilt"] == "2D", pitch=s["p"], button=s["tilt"])

    # Orbit: rate, second leg, and everything that must stop it.
    orbit = page.locator("#orbit-btn")
    is_on = "document.getElementById('orbit-btn').classList.contains('on')"
    orbit.click()
    page.wait_for_timeout(1500)
    rate = turn_rate(page, 5000)
    check("orbit turns at 6 deg/s", page.evaluate(is_on) and near(rate, 6, 0.6), deg_per_s=round(rate, 2))
    first_leg = page.evaluate("orbit.until")
    page.wait_for_function("(u) => orbit.until > u", arg=first_leg, polling=200)   # the first 120-degree leg (20 s) is over
    rate = turn_rate(page, 5000)
    check("orbit chains into the next leg", page.evaluate(is_on) and near(rate, 6, 0.6), deg_per_s=round(rate, 2))
    orbit.click()
    orbit_stopped(page)
    rate = turn_rate(page, 1200)
    check("second click stops the orbit", not page.evaluate(is_on) and near(rate, 0, 0.01), deg_per_s=round(rate, 3))

    box = page.locator("#map").bounding_box()
    px, py = box["x"] + box["width"] * 0.78, box["y"] + box["height"] * 0.72   # clear of the caption card
    orbit.click()
    page.wait_for_timeout(1500)
    page.mouse.move(px, py)
    page.mouse.down()
    page.mouse.move(px - 60, py - 20, steps=6)
    page.mouse.up()
    orbit_stopped(page)
    rate = turn_rate(page, 1200)
    check("a drag stops the orbit", not page.evaluate(is_on) and near(rate, 0, 0.01), deg_per_s=round(rate, 3))

    orbit.click()
    page.wait_for_timeout(1500)
    page.mouse.move(px, py)
    page.mouse.wheel(0, -120)
    orbit_stopped(page)
    rate = turn_rate(page, 1200)
    check("a wheel zoom stops the orbit", not page.evaluate(is_on) and near(rate, 0, 0.01), deg_per_s=round(rate, 3))

    orbit.click()
    page.wait_for_timeout(1500)
    before = page.evaluate(WHEEL_AT_LEG_END, [px, py])
    page.wait_for_timeout(1000)
    orbit_stopped(page)
    after = page.evaluate("map.getZoom()")
    check("a wheel zoom at the end of an orbit leg is not lost", not page.evaluate(is_on) and after > before + 0.01,
          zoom=[round(before, 2), round(after, 2)])

    orbit.click()
    page.wait_for_timeout(1200)
    page.evaluate("goTo(4)")
    page.wait_for_timeout(300)
    off_at_once = not page.evaluate(is_on)
    still(page)
    s = page.evaluate(STATE)
    check("a tour stop takes over from the orbit and reaches its camera",
          off_at_once and not s["orbit"] and near(s["c"][0], 46.4, 0.03) and near(s["c"][1], 24.3, 0.03) and near(s["z"], 8, 0.06)
          and near(s["p"], 62, 0.5) and near(s["b"], 90, 0.5),
          center=[round(v, 3) for v in s["c"]], zoom=round(s["z"], 3), pitch=round(s["p"], 1), bearing=round(s["b"], 1))

    page.evaluate("goTo(1, 6000)")
    page.wait_for_timeout(700)
    orbit.click()                     # orbit started while the flight is still running
    page.wait_for_timeout(3500)
    rate = turn_rate(page, 5000)
    check("orbit started during a flight stays on", page.evaluate(is_on) and near(rate, 6, 0.6), deg_per_s=round(rate, 2))
    page.locator("#cap-home").click()
    page.wait_for_timeout(600)
    off_at_once = not page.evaluate(is_on)
    still(page)
    s = page.evaluate(STATE)
    check("Home stops the orbit and returns to the first view",
          off_at_once and near(s["p"], 45, 0.5) and near(abs(s["b"]), 0, 0.5) and near(s["E"], 16, 0.01),
          pitch=round(s["p"], 1), bearing=round(s["b"], 1), E=s["E"])

    page.evaluate("map.jumpTo({ center: [45, 24], zoom: 5.5, pitch: 0, bearing: 0 })")
    orbit.click()
    page.wait_for_timeout(4000)
    s = page.evaluate(STATE)
    check("orbit from a flat view tilts it first", s["orbit"] and near(s["p"], 55, 0.5), pitch=round(s["p"], 1))
    orbit.click()

    # Chip beside the scale bar opens Display.
    page.evaluate("document.querySelector('details.controls').open = false")
    page.locator("#ve-chip").click()
    check("exaggeration chip opens the Display section", page.evaluate("document.querySelector('details.controls').open"))

    # Sea-floor toggle: by opacity, so the DEM source is not reloaded and the map still reports its tiles loaded.
    page.evaluate("document.querySelector('details.key').open = true")
    sea = page.locator('input[data-layer="sea"]')
    sea.uncheck()
    page.wait_for_timeout(400)
    off = page.evaluate("map.getPaintProperty('sea-depth', 'color-relief-opacity')")
    sea.check()
    page.wait_for_timeout(400)
    on = page.evaluate("map.getPaintProperty('sea-depth', 'color-relief-opacity')")
    idle(page, "sea-floor toggle")
    try:
        page.wait_for_function("map.areTilesLoaded()", timeout=90_000, polling=500)
        loaded = True
    except Exception:
        loaded = False
    check("sea-floor toggle switches opacity and map.areTilesLoaded() stays true", off == 0 and on == 1 and loaded, off=off, on=on, areTilesLoaded=loaded)

    # Oblique regional view: sky above the horizon and haze over distant terrain.
    page.evaluate("() => { hideCaption(); clearMarks(); map.jumpTo({ center: [43.5, 16.5], zoom: 6.3, pitch: 75, bearing: 20 }); }")
    idle(page, "oblique view")
    page.screenshot(path=OUT / "view3d_horizon.png")

    # Popups and the profile tool on tilted, exaggerated terrain (Hijaz-Asir camera, Auto).
    page.evaluate("map.jumpTo({ center: [42.6, 18.8], zoom: 8, pitch: 62, bearing: 65 })")
    idle(page, "Asir view")
    popup_check(page, "Asir, tilted")
    ends = [[42.05, 18.55], [43.0, 18.25]]   # Tihamah plain to the plateau east of Abha
    page.locator(".profile-ctrl button").click()
    for ll in ends:
        xy = page.evaluate("(ll) => { const r = document.getElementById('map').getBoundingClientRect(), p = map.project(ll); return [r.left + p.x, r.top + p.y]; }", ll)
        page.mouse.click(*xy)
        page.wait_for_timeout(400)
    page.wait_for_function("prof.data && prof.data.length > 0", timeout=120_000, polling=500)
    r = page.evaluate("""(ends) => { const hs = prof.data.map((d) => d.h); return { E: map.terrain.exaggeration,
      off_km: prof.pts.map((p, i) => haversineKm(p, ends[i])), min_m: Math.min(...hs), max_m: Math.max(...hs),
      info: document.getElementById('prof-info').textContent }; }""", ends)
    check("profile clicked on the 4.0x terrain: ends where clicked, heights in true metres",
          near(r["E"], LAW(8), 0.03) and max(r["off_km"]) < 1.5 and 2000 < r["max_m"] < 3200 and 0 <= r["min_m"] < 1000,
          E=round(r["E"], 2), ends_off_km=[round(v, 2) for v in r["off_km"]], min_m=round(r["min_m"]), max_m=round(r["max_m"]), info=r["info"])
    page.locator("#prof-close").click()

    s = page.evaluate(STATE)
    check("terrain was never rebuilt after load (setTerrain calls)", s["rebuilds"] == 0, setTerrain_calls=s["rebuilds"])
    page.close()

    # ---------------- Phone ----------------
    phone = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    watch(phone)
    phone.goto(URL)
    phone.wait_for_function("typeof map !== 'undefined' && map.loaded()", timeout=180_000)
    idle(phone, "phone first view")
    r = phone.evaluate("""() => {
      const rect = (q) => { const b = document.querySelector(q).getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom].map(Math.round); };
      const hit = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];
      const boxes = { nav: rect('.maplibregl-ctrl-top-right .maplibregl-ctrl-group:not(.view-ctrl):not(.profile-ctrl)'), view: rect('.view-ctrl'), profile: rect('.profile-ctrl'), chip: rect('#ve-chip'), scale: rect('.maplibregl-ctrl-scale'), attribution: rect('.maplibregl-ctrl-attrib'), intro: rect('#intro') };
      const k = Object.keys(boxes), overlaps = [];
      for (let i = 0; i < k.length; i++) for (let j = i + 1; j < k.length; j++) if (hit(boxes[k[i]], boxes[k[j]])) overlaps.push(k[i] + '/' + k[j]);
      return { boxes, overlaps, orbitText: getComputedStyle(document.querySelector('#orbit-btn span')).display, E: map.terrain.exaggeration,
        chip: document.getElementById('ve-chip').textContent, pitch: map.getPitch(), introShown: !document.getElementById('intro').hidden, inView: Object.values(boxes).every((b) => b[0] >= 0 && b[2] <= innerWidth && b[1] >= 0 && b[3] <= innerHeight) };
    }""")
    check("phone: map buttons, chip, scale bar, attribution and intro card on screen without overlap; Orbit label hidden",
          not r["overlaps"] and r["inView"] and r["introShown"] and r["orbitText"] == "none" and near(r["E"], 16, 0.01) and r["chip"] == "Vertical 16×", **r)
    phone.screenshot(path=OUT / "view3d_phone.png")
    phone.locator("#orbit-btn").tap()
    phone.wait_for_timeout(4000)
    s = phone.evaluate(STATE)
    check("phone: Orbit tilts the flat home view and turns", s["orbit"] and near(s["p"], 55, 0.5), pitch=round(s["p"], 1))
    phone.locator("#tilt-btn").tap()
    phone.wait_for_function("!map.isMoving()", timeout=60_000, polling=200)
    s = phone.evaluate(STATE)
    check("phone: 2D button stops the orbit and looks straight down", not s["orbit"] and near(s["p"], 0, 0.01) and s["tilt"] == "3D", pitch=s["p"], button=s["tilt"])
    phone.close()
    browser.close()

check("the map reaches MapLibre's idle state after every step (map.loaded() not stuck)", not not_idle, not_idle=not_idle)
errors += still_failing(dropped)
check("no console errors", not errors, errors=errors[:6], dropped_downloads_that_work_on_retry=[] if errors else dropped[:6])
failed = [n for n, ok in results if not ok]
print(f"SUMMARY {len(results) - len(failed)}/{len(results)} passed", json.dumps(failed, ensure_ascii=False))
sys.exit(1 if failed else 0)
