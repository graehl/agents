# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright==1.58.0"]
# ///
"""Step through a built stage in a real browser and photograph every click.

Run by `talk shots`; it needs its own environment because nothing else in the
tool uses a browser. Prints one JSON object: the images, any page error, any
network request (a talk must play offline), and any text that leaves the slide.
"""

from __future__ import annotations

import argparse
import asyncio
import glob
import json
import os
from pathlib import Path

from playwright.async_api import async_playwright

PAGES = 7  # open at once
SIZE = {"width": 1280, "height": 720}
# Text and pictures on the beat now showing that fall outside the window, or
# outside the drawing that holds them.
OUTSIDE = """(id) => {
  const beat = document.getElementById(id);
  if (!beat) return {missing: id};
  const out = [];
  const seen = (e) => (e.getAttribute('aria-label') || e.textContent).trim().replace(/\\s+/g, ' ').slice(0, 60);
  const over = (r, b) => Math.max(b.left - r.left, b.top - r.top, r.right - b.right, r.bottom - b.bottom);
  const window_ = {left: 0, top: 0, right: innerWidth, bottom: innerHeight};
  for (const e of beat.querySelectorAll('h1, p, ul, ol, pre, table, svg, img, math, .tbd')) {
    const by = over(e.getBoundingClientRect(), window_);
    if (by > 2) out.push({text: seen(e), leaves: 'slide', by: Math.round(by)});
  }
  for (const e of beat.querySelectorAll('svg text')) {
    const by = over(e.getBoundingClientRect(), e.ownerSVGElement.getBoundingClientRect());
    if (by > 1) out.push({text: seen(e), leaves: 'figure', by: Math.round(by)});
  }
  return out;
}"""


def installed_browser() -> str | None:
    """A headless Chromium already on this machine, else Playwright's own."""
    found = glob.glob(
        os.path.expanduser("~/.cache/ms-playwright/chromium_headless_shell-*/*/*")
    )
    names = ("headless_shell", "chrome-headless-shell")
    return max((p for p in found if os.path.basename(p) in names), default=None)


async def photograph(stage: Path, out: Path, plan: list[tuple[str, int]]) -> dict:
    """Split the beats over a few pages; Slipshow opens at any step given as #step."""
    result: dict = {"images": [], "errors": [], "requests": [], "outside": []}
    steps, at = [], 0
    for number, (beat, clicks) in enumerate(plan, 1):
        steps.append((number, beat, clicks, at))
        at += clicks + 1

    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=installed_browser())
        context = await browser.new_context(offline=True, viewport=SIZE)

        async def shoot(page, name: str) -> None:
            image = out / f"{name}.png"
            await page.screenshot(path=image)
            result["images"].append(str(image))

        async def play(share: list) -> None:
            page = await context.new_page()
            page.on("pageerror", lambda e: result["errors"].append(str(e)[:300]))
            page.on(  # Slipshow reports an error in a step's script here
                "console",
                lambda m: (
                    result["errors"].append(m.text[:300]) if m.type == "error" else None
                ),
            )
            page.on(
                "request",
                lambda r: (
                    result["requests"].append(r.url)
                    if r.url.startswith("http")
                    else None
                ),
            )
            await page.goto(f"{stage.resolve().as_uri()}#{share[0][3]}")
            await page.wait_for_timeout(1200)
            for frame in page.frames:
                await frame.add_style_tag(
                    content="#slipshow-drawing-toolbar { display: none !important; }"
                )
            if share[0][0] == 1:
                await shoot(page, "00-opening")
            for number, beat, clicks, _ in share:
                for click in range(clicks + 1):
                    await page.keyboard.press("ArrowRight")
                    await page.wait_for_timeout(450)
                    await shoot(page, f"{number:02d}-{beat}-{click}")
                for frame in page.frames:
                    found = await frame.evaluate(OUTSIDE, f"b-{beat}")
                    if isinstance(found, list):
                        result["outside"] += [{"beat": beat, **o} for o in found]
                        break
                else:
                    result["errors"].append(f"beat {beat} is not on the stage")

        size = -(-len(steps) // PAGES)
        await asyncio.gather(
            *(play(steps[i : i + size]) for i in range(0, len(steps), size))
        )
        await browser.close()
    result["images"].sort()
    return result


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("plan", help='JSON [["beat id", clicks], ...] in playing order')
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    print(
        json.dumps(asyncio.run(photograph(args.stage, args.out, json.loads(args.plan))))
    )


if __name__ == "__main__":
    main()
