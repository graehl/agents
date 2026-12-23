# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright==1.58.0"]
# ///
"""Drive a built stage.html under YA's artifact restrictions; print what was seen as JSON.

Run by test_talk.py, which holds the expectations. The talk is the small one written there.
"""

import asyncio
import functools
import http.server
import json
import sys
import threading
from pathlib import Path

from playwright.async_api import async_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from talk_build.shots import installed_browser  # noqa: E402

POLICY = (
    "sandbox allow-scripts allow-same-origin allow-downloads; default-src 'self' data: blob:; "
    "script-src 'self' 'unsafe-inline' 'unsafe-eval' data: blob:; "
    "style-src 'self' 'unsafe-inline' data: blob:; frame-src 'none'; object-src 'none'"
)
LOOK = """() => ({
  hash: location.hash, query: location.search,
  title: document.querySelector('#talk-notes h2')?.textContent,
  now: document.querySelector('#talk-notes .now')?.textContent,
  layout: document.body.className.replace('mouse-moving', '').trim(),
  button: getComputedStyle(document.getElementById('talk-notes-toggle')).opacity,
})"""


class Restricted(http.server.SimpleHTTPRequestHandler):
    def end_headers(self) -> None:
        self.send_header("Content-Security-Policy", POLICY)
        super().end_headers()

    def log_message(self, *args) -> None:
        pass


async def drive(address: str) -> dict:
    seen: dict = {"errors": []}
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=installed_browser())
        page = await browser.new_page(viewport={"width": 1400, "height": 900})
        page.on("pageerror", lambda e: seen["errors"].append(str(e)[:300]))

        async def look(name: str, wait: int = 400) -> None:
            await page.wait_for_timeout(wait)
            seen[name] = await page.evaluate(LOOK)

        async def follow(selector: str) -> None:
            await page.frames[1].evaluate(
                f"document.querySelector('{selector}').click()"
            )

        await page.goto(address + "?notes=side")
        await page.wait_for_timeout(1000)
        await page.keyboard.press("ArrowRight")
        await page.keyboard.press("ArrowRight")
        await look("second_step")
        await page.mouse.click(1300, 400)
        await page.keyboard.press("ArrowRight")
        await look("key_after_click_in_notes")
        await look("mouse_at_rest", 1800)
        await page.keyboard.press("n")
        await look("closed")
        await page.keyboard.press("n")
        await look("reopened")
        await follow(".details a")
        await look("detour", 1500)
        await follow(".detour a")
        await look("back", 1500)
        seen["history"] = await page.evaluate("history.length")
        await browser.close()
    return seen


def main() -> None:
    handler = functools.partial(Restricted, directory=sys.argv[1])
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(
        json.dumps(
            asyncio.run(drive(f"http://127.0.0.1:{server.server_port}/stage.html"))
        )
    )


if __name__ == "__main__":
    main()
