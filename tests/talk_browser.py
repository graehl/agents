# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright==1.58.0"]
# ///
"""Drive a built talk.html through its views; print what was seen as JSON.

Run by test_talk.py, which holds the expectations. The talk is the small one written
there. It is served twice: plainly, and under the restrictions YA puts on an artifact.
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
WHERE = """() => [document.querySelector('#ui-views [aria-pressed="true"]').dataset.view,
  location.search + location.hash]"""
PLACE = "() => talk.at.beat + '.' + talk.at.click"


class Server(http.server.SimpleHTTPRequestHandler):
    policy = ""

    def end_headers(self) -> None:
        if self.policy:
            self.send_header("Content-Security-Policy", self.policy)
        super().end_headers()

    def log_message(self, *args) -> None:
        pass


class Restricted(Server):
    policy = POLICY


def serve(handler, directory: str) -> str:
    server = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(handler, directory=directory)
    )
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}/talk.html"


async def views(context, address: str, seen: dict) -> None:
    page = await context.new_page()
    page.on("pageerror", lambda e: seen["errors"].append((e.stack or str(e))[:600]))

    async def look(name: str) -> None:
        await page.wait_for_timeout(200)
        seen[name] = await page.evaluate(WHERE)

    await page.goto(address)
    await look("opened")
    await page.click('[data-view="slides"]')
    await page.evaluate("talk.ready")
    for _ in range(4):  # the first beat, then three notes
        await page.keyboard.press("ArrowRight")
    await look("third_note")
    await page.keyboard.press("ArrowDown")
    await look("down")
    entries = await page.evaluate("history.length")
    await page.evaluate(
        "document.querySelector('#ui-panel-body a[href=\"#fades\"]').click()"
    )
    await look("followed")
    seen["entries"] = await page.evaluate("history.length") - entries
    await page.go_back()
    await look("went_back")
    await page.keyboard.press("ArrowRight")
    await page.keyboard.press("ArrowRight")
    await look("after_detour")
    await page.click('[data-view="clicks"]')
    await look("clicks")
    seen["frames"] = await page.locator("#ui-clicks .frame").count()
    await page.click('[data-view="read"]')
    await look("reading")
    await page.emulate_media(media="print")
    detail = page.locator("#ui-read details .picture").first
    seen["printed"] = await detail.is_visible()
    await page.emulate_media(media="screen")
    seen["closed"] = not await detail.is_visible()
    await page.click("#ui-views .dismiss")
    seen["bar_hidden"] = await page.is_hidden("#ui-views")
    await page.reload()
    seen["bar_hidden_after_reload"] = await page.is_hidden("#ui-views")
    await page.click("#ui-views-show")
    await page.click("#ui-present")
    await page.wait_for_timeout(300)
    seen["refused"] = await page.inner_text("#ui-hint")


async def presenting(context, address: str, seen: dict) -> None:
    page = await context.new_page()
    page.on("pageerror", lambda e: seen["errors"].append((e.stack or str(e))[:600]))
    await page.goto(address + "?view=slides#fades.2")
    await page.evaluate("talk.ready")
    async with context.expect_page() as opened:
        await page.click("#ui-present")
    speaker = await opened.value
    await speaker.wait_for_timeout(4000)  # two frames load, connect and settle

    async def frames() -> list[str]:
        return [await f.evaluate(PLACE) for f in speaker.frames[1:]]

    notes = await speaker.inner_text(".speaker-controls-notes")
    seen["presenting"] = {
        "audience": await page.evaluate(PLACE),
        "speaker": await frames(),
        "notes": "Nothing to point at" in notes,
        "bare": await page.is_hidden("#ui-views") and await page.is_hidden(".panel"),
    }
    await page.keyboard.press("PageDown")
    await speaker.wait_for_timeout(1000)
    seen["stepped"] = [await page.evaluate(PLACE), (await frames())[0]]


async def drive(directory: str) -> dict:
    seen: dict = {"errors": []}
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=installed_browser())
        size = {"width": 1400, "height": 900}
        await asyncio.gather(
            views(
                await browser.new_context(viewport=size),
                serve(Restricted, directory),
                seen,
            ),
            presenting(
                await browser.new_context(viewport=size), serve(Server, directory), seen
            ),
        )
        await browser.close()
    return seen


if __name__ == "__main__":
    print(json.dumps(asyncio.run(drive(sys.argv[1]))))
