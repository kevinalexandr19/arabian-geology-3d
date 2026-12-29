"""Check the review page (build/) with a stand-in for the shared store. Screenshots go to argv[1]."""
import functools, http.server, json, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

shots = Path(sys.argv[1])
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(Path(__file__).parent / "build")))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{srv.server_port}/"
MOCK = """window.store={AG03076:{pid:'AG03076',decision:'change',comment:'round one',drawn:''},'r2-AG01489':{pid:'AG01489',decision:'ok',comment:'earlier',drawn:''}};window.fail=0;
window.claude={use:async()=>({collection:()=>({get:async()=>({docs:Object.entries(store).map(([id,d])=>({id,data:()=>Object.freeze({...d})}))})}),
doc:p=>({set:async d=>{if(window.fail)throw 1;store[p.split('/')[1]]=JSON.parse(JSON.stringify(d))}})})}"""
bad = 0
def ok(name, v):
    global bad; bad += not v; print("ok  " if v else "FAIL", name)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=sys.argv[2] if len(sys.argv) > 2 else None)
    pg = b.new_page(viewport={"width": 1440, "height": 860}); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e))); pg.add_init_script(MOCK)
    pg.goto(URL); pg.wait_for_selector("#list button"); pg.wait_for_timeout(1500)
    n = len(json.loads((Path(__file__).parent / "build/items.json").read_text()))
    ok("every polygon listed", pg.locator("#list button").count() == n)
    ok("starts at the first unanswered", pg.inner_text("#name") == "AG01365")
    pg.screenshot(path=shots / "desk.png")
    store = lambda k: pg.evaluate("k=>store['r2-'+k]", k)
    pg.click("[data-d=change]"); pg.fill("#comment", "test note"); pg.select_option("#cls", "Jurassic"); pg.fill("#lab", "Reef"); pg.wait_for_timeout(900)
    d = store("AG01365")
    ok("form saved", (d["decision"], d["comment"], d["level1_class"], d["level2_label"]) == ("change", "test note", "Jurassic", "Reef"))
    bx = pg.locator("#map").bounding_box(); P = lambda x, y: (bx["x"] + bx["width"] * x, bx["y"] + bx["height"] * y)
    pg.click("#draw")
    for q in ((.4, .4), (.6, .4), (.6, .6), (.4, .6)): pg.mouse.click(*P(*q))
    pg.click("#undo"); pg.mouse.move(*P(.6, .6)); pg.mouse.down(); pg.mouse.move(*P(.7, .7), steps=5); pg.mouse.up(); pg.wait_for_timeout(900)
    d = store("AG01365"); dr = json.loads(d["drawn"])
    ok("outline: 3 points, dragged, inside the frame", len(dr) == 3 and d["outline"] == "drawn" and dr[2][0] > dr[1][0] and all(34 < x < 38 and 24 < y < 29 for x, y in dr))
    pg.select_option("#base", "1"); pg.mouse.move(*P(.5, .3)); pg.wait_for_timeout(200); pg.screenshot(path=shots / "draw.png"); pg.click("#draw")
    pg.mouse.click(*P(.39, .87)); pg.wait_for_timeout(200)
    nb = pg.inner_text("#name"); ok("neighbour selected", pg.is_visible("#other") and nb.startswith("AG") and nb != "AG01365")
    pg.evaluate("fail=1"); pg.fill("#comment", "neighbour"); pg.wait_for_timeout(900)
    ok("failed save is reported", "Not saved" in pg.inner_text("#save"))
    pg.evaluate("fail=0"); pg.wait_for_timeout(8500); ok("retry saves it", (store(nb) or {}).get("comment") == "neighbour")
    pg.click("#i-AG01489"); ok("earlier answer loaded", pg.input_value("#comment") == "earlier")
    pg.click("#i-AG03076"); ok("round 1 answer kept apart", pg.input_value("#comment") == "" and store("AG03076") is None)
    pg.reload(); pg.wait_for_selector("#list button"); pg.wait_for_timeout(800); pg.click("#i-AG01365")
    ok("answer survives reload", pg.input_value("#comment") == "test note")
    for d_ in ("AG03076", "AG03222", "AG03178", "AG05801", "AG01838", "AG05811", "AG02379"): pg.click(f"#i-{d_}"); pg.wait_for_timeout(700); pg.screenshot(path=shots / f"{d_}.png")
    ph = b.new_page(viewport={"width": 390, "height": 844}); ph.on("pageerror", lambda e: errs.append(str(e)))
    ph.goto(URL); ph.wait_for_function("document.querySelector('#pick').options.length>0"); ph.wait_for_timeout(1000)
    ok("phone: no sideways scroll", ph.evaluate("document.documentElement.scrollWidth<=innerWidth")); ok("no store: says so", "Not connected" in ph.inner_text("#save"))
    ph.screenshot(path=shots / "phone.png"); ok(f"no script errors {errs}", not errs); b.close()
sys.exit(bool(bad))
