"""Compare two settings of the web viewer on one build: the pictures, the drawing orders, the speed.

    python tools/viewer_check.py output/bodjantouna-42 "view=souk;view=aerial&light=night" --a join=0 --b join=1
    python tools/viewer_check.py output/bodjantouna-42 "view=aerial" --a join=0 --b join=1 --perf

Each view is a piece of viewer address. Without --perf it prints the draw calls and triangles of one frame and the
pixel difference; --a and --b alike (join=0 twice) measure the grain of the High quality, which is new at each load, so
use quality=fast for a difference of 0. --save FOLDER keeps the pictures (0a.png, 0b.png for the first view). With
--perf it prints the milliseconds from picture to picture (a screen shows at most one per 16.7 ms): close other heavy
programs and give it more than one run.
Starts a browser: run outside the Claude sandbox.
"""
from __future__ import annotations

import argparse
import io
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))

from snapshot import _launch, _wait_ready, start_server  # noqa: E402

COUNT = """(() => { window.drawCalls = window.corners = 0; const gl = WebGL2RenderingContext.prototype;
  const copies = { drawElements: -1, drawArrays: -1, drawElementsInstanced: 4, drawArraysInstanced: 3 };
  for (const [name, at] of Object.entries(copies)) {
    const draw = gl[name], count = name.startsWith('drawElements') ? 1 : 2;
    gl[name] = function (...a) {
      window.drawCalls++;
      window.corners += a[count] * (at < 0 ? 1 : a[at]);
      return draw.apply(this, a); }; } })()"""
ONE_FRAME = """async () => { const next = () => new Promise((r) => requestAnimationFrame(r));
  await next(); window.drawCalls = window.corners = 0; window.dispatchEvent(new Event('resize'));
  await next(); await next(); await next(); return [window.drawCalls, window.corners / 3e6]; }"""


# The time from picture to picture while every one is drawn anew. Not `?perf=1`: it makes the graphics card finish
# each frame first, which more than doubled the gap in the full capital.
GAP = """async () => { const v = window.citygen, gaps = []; let last = 0;
  for (let k = 0; k < 90; k++) {
    const now = await new Promise((r) => requestAnimationFrame(r));
    if (k > 9) gaps.push(now - last);
    last = now;
    v.applyQuality(v.quality); }
  gaps.sort((a, b) => a - b); return [gaps.reduce((a, b) => a + b) / gaps.length, gaps[gaps.length >> 1]]; }"""


def open_view(browser, url: str):
    page = browser.new_page(viewport={"width": 1600, "height": 900})
    page.on("pageerror", lambda e: print("browser:", e, file=sys.stderr))
    page.add_init_script(COUNT)
    page.goto(url, wait_until="commit")
    _wait_ready(page, 120)
    return page


def frame_cost(browser, url: str) -> str:
    page = open_view(browser, url)
    page.wait_for_timeout(1000)
    mean, middle = page.evaluate(GAP)
    page.close()
    return f"{mean:.1f} ms a picture on average, {middle:.1f} ms the middle one"


def picture(browser, url: str) -> tuple[np.ndarray, int, float]:
    page = open_view(browser, url)
    page.wait_for_timeout(500)
    calls, triangles = page.evaluate(ONE_FRAME)
    shot = np.asarray(Image.open(io.BytesIO(page.screenshot())).convert("RGB")).astype(int)
    page.close()
    return shot, calls, triangles


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out_dir", help="build folder (contains tiles/index.json)")
    ap.add_argument("views", help='viewer addresses between ";", e.g. "view=souk;view=aerial&light=night"')
    ap.add_argument("--a", default="join=0", help="first setting")
    ap.add_argument("--b", default="join=1", help="second setting")
    ap.add_argument("--perf", action="store_true", help="measure the frame time instead of the pictures")
    ap.add_argument("--save", type=Path, help="folder for the pictures")
    args = ap.parse_args()
    from playwright.sync_api import sync_playwright

    _, base = start_server(args.out_dir)
    with sync_playwright() as pw:
        browser = _launch(pw, gpu=True)
        for k, view in enumerate(args.views.split(";")):
            urls = [f"{base}/?{view}&ui=0&{setting}" for setting in (args.a, args.b)]
            if args.perf:
                for setting, url in zip((args.a, args.b), urls):
                    print(f"{view}  {setting}: {frame_cost(browser, url)}", flush=True)
                continue
            (one, calls_a, tri_a), (two, calls_b, tri_b) = (picture(browser, url) for url in urls)
            for name, shot in (("a", one), ("b", two)) if args.save else ():
                args.save.mkdir(parents=True, exist_ok=True)
                Image.fromarray(shot.astype(np.uint8)).save(args.save / f"{k}{name}.png")
            diff = np.abs(one - two)
            print(f"{view}  draw calls {calls_a} -> {calls_b}, "
                  f"triangles {tri_a:.1f} -> {tri_b:.1f} M, mean pixel difference {diff.mean():.5f}, "
                  f"{int((diff.max(axis=2) > 8).sum())} pixels differ", flush=True)
        sys.stdout.flush()
        os._exit(0)   # closing a browser can hang and the server's threads never end; the browser ends with its driver


if __name__ == "__main__":
    main()
