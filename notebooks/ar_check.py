"""Check of the Arabic interface (?lang=ar), desktop (1400 x 900) and phone (390 x 844).

Serve the site first:  python -m http.server -d docs 8000
Then:                  python notebooks/ar_check.py            (or one half: ... ar_check.py desktop | phone)
Prints one PASS/FAIL line per check and exits with status 1 if one failed. Writes notebooks/ar_terms.csv, the
list of geological terms and place names for review by an Arabic-speaking geologist (from docs/ar.js).

Checked: page language and direction, every text the page asks for has Arabic, no English left in the interface,
place names on the map, mirrored layout inside the screen, the four windows, tour card, place card, popup and profile,
the language button both ways, and that the English page has no Arabic apart from its language button.
"""

import csv
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "http://localhost:8000/"
OUT = Path(__file__).resolve().parent
CHROMIUM = "/opt/pw-browsers/chromium" if Path("/opt/pw-browsers/chromium").is_file() else None
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
HALF = sys.argv[1] if len(sys.argv) > 1 else "all"
results, errors = [], []

# Visible Latin text outside elements marked as English. Codes, keys, authors and product names are expected.
LATIN = """() => { const out = new Set(), w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) { const n = w.currentNode, e = n.parentElement;
    if (!/[A-Za-z]{3}/.test(n.data) || !e.offsetParent || e.closest('script, [lang="en"], [translate="no"], kbd, bdi, .maplibregl-ctrl-attrib')) continue;
    out.add(n.data.trim()); }
  return [...out]; }"""
ALLOWED = re.compile(r"USGS|KFUPM|AWS|Enter|Shift|Powers|Smithsonian|2D|3D")
BOX = """(s) => { const e = document.querySelector(s); if (!e || e.hidden) return null; const b = e.getBoundingClientRect();
  return { in: b.left >= -1 && b.right <= innerWidth + 1 && b.top >= -1 && b.bottom <= innerHeight + 1, left: Math.round(b.left), right: Math.round(b.right), wide: e.scrollWidth - e.clientWidth }; }"""
CLICK = """(ll) => { const q = map.project(ll), r = map.getCanvas().getBoundingClientRect();
  map.fire(new maplibregl.MapMouseEvent('click', map, new MouseEvent('click', { clientX: r.left + q.x, clientY: r.top + q.y }))); return true; }"""
ARABIC = re.compile(r"[\u0600-\u06ff]")


def check(name, ok, **info):
    results.append((name, bool(ok)))
    print("PASS" if ok else "FAIL", name, json.dumps(info, ensure_ascii=False), flush=True)


def ready(page):
    page.wait_for_function("typeof map !== 'undefined' && map.loaded() && document.querySelectorAll('#volcs button').length > 0 && document.querySelectorAll('#caps button').length > 0",
                           timeout=240_000, polling=300)


def english_left(page):
    return [s for s in page.evaluate(LATIN) if not ALLOWED.search(s)]


def interface(page, kind):
    page.goto(URL + "?lang=ar")
    ready(page)
    html = page.evaluate("[document.documentElement.lang, document.documentElement.dir, document.title]")
    check(f"{kind}: page is Arabic, right to left", html[:2] == ["ar", "rtl"] and ARABIC.search(html[2]), html=html)
    page.evaluate("document.querySelectorAll('.panel details').forEach((d) => { d.open = true; })")
    check(f"{kind}: no English left in the panel and on the first view", not (left := english_left(page)), left=left)
    if kind == "desktop":
        overlap = page.evaluate("""() => { const r = document.createRange(); r.selectNodeContents(document.querySelector('#panel h1'));
          const a = r.getBoundingClientRect(), b = document.querySelector('.panel-head .lang:not([hidden])').getBoundingClientRect(); return a.left < b.right && a.right > b.left; }""")
        check("desktop: the language button is clear of the title", not overlap)
        panel = page.evaluate(BOX, "#panel")
        check("desktop: panel on the right, map buttons on the left", panel["right"] == 1400 and page.evaluate(BOX, "#tilt-btn")["right"] < 200, panel=panel)

    names = page.evaluate("""() => map.queryRenderedFeatures({ layers: ['city-label-a'] }).map((f) => f.layer.layout['text-field']).map((v) => String(v.sections ? v.sections.map((s) => s.text).join('') : v))""")
    check(f"{kind}: city labels on the map are Arabic", names and all(ARABIC.search(n) for n in names), labels=names[:5])

    for win in ("stats-win", "strat-win", "about-win", "keys-win"):
        page.evaluate("(w) => document.querySelector(`[data-open=\"${w}\"]`).click()", win)
        page.wait_for_timeout(400)
        box, left = page.evaluate(BOX, f"#{win} .win"), english_left(page)
        check(f"{kind}: {win} fits and has no unmarked English", box["in"] and box["wide"] <= 1 and not left, box=box, left=left)
        page.evaluate("closeWins()")

    for what, selector in (("tour card", "#bookmarks button:nth-child(5)"), ("volcano card", "#volcs button:nth-child(4)"),
                           ("geopark card", "#sites button:nth-child(3)"), ("capital card", "#caps button")):
        page.evaluate("(s) => { document.querySelector(s).click(); }", selector)
        page.wait_for_timeout(1200)
        title, box, left = page.inner_text("#cap-title"), page.evaluate(BOX, "#caption"), english_left(page)
        check(f"{kind}: {what} fits, title in Arabic, no unmarked English", ARABIC.search(title) and box["in"] and not left, title=title, box=box, left=left)
    page.evaluate("goHome()")
    page.evaluate("map.jumpTo({ center: [43.5, 21.0], zoom: 8, pitch: 0 })")   # close in: from afar a point can fall between simplified polygons
    page.wait_for_function("!map.isMoving() && map.queryRenderedFeatures(map.project([43.5, 21.0]), { layers: ['geology-fill'] }).length > 0", polling=300)

    page.evaluate(CLICK, [43.5, 21.0])
    page.wait_for_selector(".pop.geo")
    page.evaluate("document.querySelector('.pop details').open = true")
    pop, left = page.inner_text(".pop.geo"), english_left(page)
    check(f"{kind}: popup in Arabic, no unmarked English", ARABIC.search(pop) and not left, first=pop.splitlines()[0], left=left)
    page.evaluate("document.querySelector('.maplibregl-popup-close-button').click()")

    page.evaluate("openProfile()")
    for ll in ([41.4, 18.6], [44.5, 18.9]):
        page.evaluate(CLICK, ll)
    page.wait_for_function("prof.data", timeout=60_000)
    page.wait_for_timeout(300)
    info, box, left = page.inner_text("#prof-info"), page.evaluate(BOX, "#profile"), english_left(page)
    check(f"{kind}: profile in Arabic and inside the screen", ARABIC.search(info) and box["in"] and not left, info=info, left=left)
    page.evaluate("closeProfile()")
    missing = page.evaluate("[...untranslated]")
    check(f"{kind}: every text asked for has Arabic", not missing, missing=missing)

    # Back to English and to Arabic with the button; the choice is remembered, the view is kept.
    before = page.evaluate("location.hash")
    with page.expect_navigation():
        page.locator('[data-lang="en"]:visible').first.click()
    page.wait_for_function("typeof map !== 'undefined' && document.querySelectorAll('#legend li').length === 8")
    page.evaluate("document.querySelectorAll('[data-lang]').forEach((e) => e.remove())")
    en = page.evaluate("[document.documentElement.lang, document.documentElement.dir, location.search, location.hash, document.body.innerText]")
    check(f"{kind}: button back to English; the English page has no Arabic; view kept",
          en[0] == "en" and not en[1] and en[2] == "" and en[3] == before and not ARABIC.search(en[4]), html=en[:4])
    page.reload()
    page.wait_for_function("typeof map !== 'undefined' && document.querySelectorAll('#legend li').length === 8")
    page.locator('[data-lang="ar"]:visible').first.click()
    page.wait_for_function("document.documentElement.lang === 'ar'")
    page.goto(URL)
    check(f"{kind}: the choice of Arabic is remembered", page.evaluate("document.documentElement.lang") == "ar")


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROMIUM, args=ARGS)
    for kind, opts in (("desktop", {"viewport": {"width": 1400, "height": 900}}),
                       ("phone", {"viewport": {"width": 390, "height": 844}, "is_mobile": True, "has_touch": True})):
        if HALF not in ("all", kind):
            continue
        page = browser.new_context(reduced_motion="reduce", **opts).new_page()   # reduced motion: no flights to wait for
        page.set_default_timeout(60_000)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: m.type == "error" and "net::ERR_" not in m.text and errors.append(m.text))
        try:
            interface(page, kind)
        except Exception as e:  # noqa: BLE001
            check(f"{kind}: ran to the end", False, error=str(e)[:300])
        if kind == "desktop" or HALF == "phone":
            terms = page.evaluate("Object.entries(AR_TERMS)")
        page.close()
    browser.close()

if HALF != "phone":
    with open(OUT / "ar_terms.csv", "w", newline="", encoding="utf-8-sig") as f:   # utf-8-sig: Excel reads the Arabic
        w = csv.writer(f)
        w.writerow(["english", "arabic", "reviewer_correction"])
        w.writerows([en, ar, ""] for en, ar in terms)
check("no console errors", not errors, errors=errors[:5])
failed = [n for n, ok in results if not ok]
print(f"SUMMARY {len(results) - len(failed)}/{len(results)} passed", json.dumps(failed, ensure_ascii=False))
sys.exit(1 if failed else 0)
