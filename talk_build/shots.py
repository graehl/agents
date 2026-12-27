# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright==1.58.0"]
# ///
"""Step through a built talk in a real browser and photograph every click.

Run by `talk shots`; it needs its own environment because nothing else in the
tool uses a browser. Prints one JSON object: the images, any page error, any
network request (a talk must play offline), any text that leaves the slide, and
any picture that the reading view cannot hold at common window widths.
"""

from __future__ import annotations

import argparse
import asyncio
import glob
import json
import os
from pathlib import Path

from playwright.async_api import async_playwright

PAGES = 4  # open at once
SIZE = {"width": 1280, "height": 720}
# Text and pictures on the slide now showing that fall outside it, or outside the
# drawing that holds them, and how far its picture was shrunk to fit.
OUTSIDE = """() => {
  const host = document.querySelector('#ui-slides section.present:not(.stack) .slide');
  const beat = host.shadowRoot;
  const out = [];
  const seen = (e) => (e.getAttribute('aria-label') || e.textContent).trim().replace(/\\s+/g, ' ').slice(0, 60);
  const over = (r, b) => Math.max(b.left - r.left, b.top - r.top, r.right - b.right, r.bottom - b.bottom);
  const slide = host.getBoundingClientRect();
  for (const e of beat.querySelectorAll('h1, p, ul, ol, pre, table, svg, img, math, .tbd')) {
    const by = over(e.getBoundingClientRect(), slide);
    if (by > 2) out.push({text: seen(e), leaves: 'slide', by: Math.round(by)});
  }
  for (const e of beat.querySelectorAll('svg text')) {
    if (!e.getClientRects().length) continue;
    const by = over(e.getBoundingClientRect(), e.ownerSVGElement.getBoundingClientRect());
    if (by > 1) out.push({text: seen(e), leaves: 'figure', by: Math.round(by)});
  }
  return {outside: out, scale: Number(host.dataset.scale)};
}"""
WIDTHS = (1440, 1195, 1000, 800, 375)  # of a window showing the reading view
# Pictures that run past their column, where notes or the page edge would cover them.
CRAMPED = """(wide) => {
  for (const d of document.querySelectorAll('#ui-read details')) d.open = true;
  return new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(() => {
    const out = [];
    const stacked = [];
    for (const picture of document.querySelectorAll('#ui-read .pair > .picture')) {
      const beat = picture.closest('[id]').id;
      const by = picture.scrollWidth - picture.clientWidth;
      const mobileScroll = wide < 800 && getComputedStyle(picture).overflowX !== 'visible';
      if (by > 1 && !mobileScroll)
        out.push({beat, text: picture.textContent.trim().slice(0, 60), by});
      else if (picture.closest('.pair').classList.contains('stack'))
        stacked.push({beat, text: picture.textContent.trim().slice(0, 60), width: Math.round(picture.clientWidth)});
    }
    const page = document.documentElement.scrollWidth - innerWidth;
    if (page > 1) out.push({beat: '', text: 'the whole page', by: page});
    return done({out, stacked});
  })));
}"""
SMALLEST = 0.8  # a picture shrunk below this to fit its slide is reported


def installed_browser() -> str | None:
    """A headless Chromium already on this machine, else Playwright's own."""
    found = glob.glob(
        os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-*/*/*")
    )
    names = ("headless_shell", "chrome-headless-shell")
    return max((p for p in found if os.path.basename(p) in names), default=None)


async def photograph(talk: Path, out: Path, plan: list[tuple[str, int]]) -> dict:
    """Split the beats over a few pages; the talk opens at any beat."""
    lists = ("images", "errors", "requests", "outside", "shrunk", "stacked_read")
    result: dict = {name: [] for name in lists}
    steps = [("", 0), *plan]  # "" is the opening slide

    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=installed_browser())
        context = await browser.new_context(
            offline=True, viewport=SIZE, reduced_motion="reduce"
        )

        def on_request(request) -> None:
            if request.url.startswith("http"):
                result["requests"].append(request.url)

        def on_console(message) -> None:
            if message.type == "error":
                result["errors"].append(message.text[:300])

        async def play(first: int) -> None:
            page = await context.new_page()
            page.on("pageerror", lambda e: result["errors"].append(str(e)[:300]))
            page.on("console", on_console)
            page.on("request", on_request)
            await page.goto(f"{talk.resolve().as_uri()}?view=slides&bare")
            await page.evaluate("talk.ready")
            for number in range(first, len(steps), PAGES):
                beat, clicks = steps[number]
                for click in range(clicks + 1):
                    await page.evaluate("([b, c]) => talk.go(b, c)", [beat, click])
                    await page.wait_for_timeout(60)
                    image = out / f"{number:02d}-{beat or 'opening'}-{click}.png"
                    await page.screenshot(path=image)
                    result["images"].append(str(image))
                found = await page.evaluate(OUTSIDE)
                result["outside"] += [{"beat": beat, **o} for o in found["outside"]]
                if (found["scale"] or 1) < SMALLEST:
                    result["shrunk"].append({"beat": beat, "scale": found["scale"]})

        async def read(wide: int) -> None:
            page = await context.new_page()
            await page.set_viewport_size({"width": wide, "height": 800})
            await page.goto(f"{talk.resolve().as_uri()}?view=read")
            res = await page.evaluate(CRAMPED, wide)
            for found in res["out"]:
                leaves = f"its column in a window {wide} px wide"
                result["outside"].append({**found, "leaves": leaves})
            if wide >= 1195:
                for found in res["stacked"]:
                    result["stacked_read"].append({**found, "window": wide})

        await asyncio.gather(
            *(play(i) for i in range(min(PAGES, len(steps)))), *map(read, WIDTHS)
        )
        await browser.close()
    result["images"].sort()
    return result


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("talk", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("plan", help='JSON [["beat id", clicks], ...] in playing order')
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    print(
        json.dumps(asyncio.run(photograph(args.talk, args.out, json.loads(args.plan))))
    )


if __name__ == "__main__":
    main()
