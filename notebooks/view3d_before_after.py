"""Before/after figure for the 3D view: the same cameras on an earlier commit and on the current site.

Serve the current site on port 8000 and the site of the earlier commit on port 8001:
    python -m http.server -d docs 8000
    git worktree add /tmp/arabia_before 90f4c1f
    python -m http.server -d /tmp/arabia_before/docs 8001
Then:  python notebooks/view3d_before_after.py
Writes notebooks/view3d_before_after.png. Each panel is labelled with the vertical exaggeration read from the page.
"""

from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

SITES = [("before", "http://localhost:8001/"), ("after", "http://localhost:8000/")]
OUT = Path(__file__).resolve().parent / "view3d_before_after.png"
CHROMIUM = "/opt/pw-browsers/chromium" if Path("/opt/pw-browsers/chromium").is_file() else None
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
VIEWPORT = {"width": 1100, "height": 700}
CLIP = {"x": 345, "y": 0, "width": 755, "height": 700}   # the map, right of the side panel
# None = the first view as loaded (whole peninsula).
VIEWS = [
    ("Whole peninsula (first view)", None),
    ("Hijaz–Asir escarpment, zoom 8", {"center": [42.6, 18.8], "zoom": 8, "pitch": 62, "bearing": 65}),
    ("Yemen highlands to the Shield, zoom 6.3, pitch 75", {"center": [43.5, 16.5], "zoom": 6.3, "pitch": 75, "bearing": 20}),
]

IDLE = """(limit) => new Promise((res) => {
  const t0 = performance.now();
  const busy = () => Object.values(map.style.sourceCaches).some((sc) => Object.values(sc._tiles).some((t) => t.state === 'loading'));
  let quiet = 0;
  const poll = () => {
    quiet = (!map.isMoving() && !busy()) ? quiet + 1 : 0;
    if (quiet >= 3 || performance.now() - t0 > limit) res(Math.round(performance.now() - t0)); else setTimeout(poll, 200);
  };
  poll();
})"""


def font(size):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
    except OSError:
        return ImageFont.load_default()


shots = {}
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=CHROMIUM, args=ARGS)
    for tag, url in SITES:
        page = browser.new_page(viewport=VIEWPORT)
        page.goto(url)
        page.wait_for_function("typeof map !== 'undefined' && map.loaded()", timeout=180_000)
        page.evaluate("document.getElementById('intro').hidden = true")
        for i, (title, cam) in enumerate(VIEWS):
            if cam:
                page.evaluate("(c) => map.jumpTo(c)", cam)
            ms = page.evaluate(IDLE, 240_000)
            page.wait_for_timeout(1500)
            exag = page.evaluate("map.terrain.exaggeration")
            print(f"{tag}: {title}: idle after {ms} ms, vertical exaggeration {exag:.2f}")
            shots[tag, i] = (Image.open(BytesIO(page.screenshot(clip=CLIP))).convert("RGB"), exag)
        page.close()
    browser.close()

W, H, BAR, GAP = CLIP["width"], CLIP["height"], 34, 6
sheet = Image.new("RGB", (len(VIEWS) * W + (len(VIEWS) - 1) * GAP, len(SITES) * (H + BAR) + GAP), "white")
draw = ImageDraw.Draw(sheet)
for r, (tag, _) in enumerate(SITES):
    for c, (title, _) in enumerate(VIEWS):
        im, exag = shots[tag, c]
        x, y = c * (W + GAP), r * (H + BAR + GAP)
        draw.text((x + 6, y + 8), f"{tag.upper()} · {title} · vertical {exag:.1f}×", fill="black", font=font(17))
        sheet.paste(im, (x, y + BAR))
sheet = sheet.resize((1800, round(sheet.height * 1800 / sheet.width)), Image.LANCZOS)
sheet.save(OUT, optimize=True)
print(OUT, sheet.size)
