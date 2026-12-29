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
from talk_build.shots import installed_browser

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
    page.set_default_timeout(8000)
    page.on("pageerror", lambda e: seen["errors"].append((e.stack or str(e))[:600]))

    async def look(name: str) -> None:
        await page.wait_for_timeout(200)
        seen[name] = await page.evaluate(WHERE)

    await page.goto(address)
    await look("opened")
    await page.click('[data-view="slides"]')
    await page.wait_for_function("document.querySelector('#ui-step').textContent")
    for _ in range(4):  # the first beat, then three notes
        await page.keyboard.press("ArrowRight")
    await look("third_note")
    for _ in range(2):  # the last note, then the detour after it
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
    await reading(page, seen)
    await page.click("#ui-present")
    await page.wait_for_timeout(300)
    seen["refused"] = await page.inner_text("#ui-hint")


async def reading(page, seen: dict) -> None:
    """The keyboard steps through the notes, opens a detail and brings it into view."""
    lit = (
        "() => document.querySelector('#ui-read .notes .lit')?.textContent.trim() ?? ''"
    )
    await page.set_viewport_size({"width": 1400, "height": 420})
    await page.goto(page.url.split("?")[0].split("#")[0])
    await page.click('[data-view="read"]')
    seen["focus_after_bar"] = await page.evaluate("document.activeElement.tagName")
    seen["stepped_to"] = []
    for key in ("ArrowRight", "ArrowRight", "ArrowLeft"):
        await page.keyboard.press(key)
        seen["stepped_to"].append(await page.evaluate(lit))
    seen["dimmed"] = await page.locator("#ui-read .dim").count()
    await page.keyboard.press("Tab")
    await page.keyboard.press("Enter")
    await page.wait_for_timeout(200)
    seen["detail"] = await page.evaluate("""() => {
      const box = document.querySelector('#how').getBoundingClientRect();
      const top = document.querySelector('#ui-views').getBoundingClientRect().bottom;
      return {open: document.querySelector('#how').open, summary: box.top >= top,
              seen: box.bottom <= innerHeight + 1 || box.top <= top + 20};
    }""")
    await page.keyboard.press("ArrowRight")
    seen["stepped_to"].append(await page.evaluate(lit))
    # From in a detail, on through the slide's other details, out, and back again.
    where = """() => {
      const note = document.querySelector('#ui-read .notes .lit');
      const box = note.getBoundingClientRect();
      const bar = document.querySelector('#ui-views').getBoundingClientRect().bottom;
      const seen = box.top >= bar - 1 && box.bottom <= innerHeight + 1;
      return note.closest('details, section').id + (seen ? '' : ' out of view');
    }"""
    opened = (
        "() => [...document.querySelectorAll('.talk details[open]')].map((d) => d.id)"
    )
    seen["walk"] = [await page.evaluate(opened)]
    for key in ["ArrowRight"] * 3 + ["ArrowLeft"] * 5:
        await page.keyboard.press(key)
        seen["walk"].append(await page.evaluate(where))
    seen["walk"].append(await page.evaluate(opened))
    # From outside, closed details are passed over both ways.
    await page.evaluate(
        "document.querySelectorAll('.talk details').forEach((d) => (d.open = false))"
    )
    for key in ("ArrowRight", "ArrowRight", "ArrowLeft"):
        await page.keyboard.press(key)
        seen["walk"].append(await page.evaluate(where))
    seen["walk"].append(await page.evaluate(opened))
    await page.evaluate("document.querySelector('#how').open = true")
    await page.keyboard.press("Escape")
    seen["stepped_to"].append(await page.evaluate(lit))
    # Tab goes on from what the reader last pointed at or scrolled to.
    tab = "() => document.activeElement.closest('details')?.id || document.activeElement.tagName"
    seen["tabbed_to"] = []
    for selector in ("#fades > .pair li:last-child", "#three li"):
        await page.hover(selector)
        await page.keyboard.press("Tab")
        seen["tabbed_to"].append(await page.evaluate(tab))
    await page.evaluate("scrollTo(0, 0)")
    await page.mouse.move(5, 200)
    await page.keyboard.press("Tab")
    seen["tabbed_to"].append(await page.evaluate(tab))
    # An open detail with links gives Tab to them first.
    await page.keyboard.press("Enter")
    await page.keyboard.press("Tab")
    seen["tabbed_to"].append(await page.evaluate("document.activeElement.hash"))
    await page.hover("#how [data-tip]")
    seen["tip"] = await page.inner_text(".tip")
    await page.set_viewport_size({"width": 1400, "height": 900})


async def between_notes(context, address: str, seen: dict) -> None:
    """Whether anything is dimmed, at every moment of the mouse's way to the next note."""
    page = await context.new_page()
    page.set_default_timeout(8000)
    await page.goto(address)
    await page.evaluate("talk.ready")
    notes = page.locator("#moves .notes > li")
    first, second = [await notes.nth(i).bounding_box() for i in (0, 1)]
    x, y = first["x"] + 30, first["y"] + 5
    await page.mouse.move(x, y)
    states = []
    while y < second["y"] + 8:
        dimmed = "document.querySelectorAll('#ui-read .dim').length > 0"
        states.append(await page.evaluate(dimmed))
        y += 2
        await page.mouse.move(x, y)
    seen["between_notes"] = sorted(set(states))
    # A note in the reading page shows the state it speaks of, and slides made later
    # from that page still start at their own.
    number = "document.querySelector('#moves [id=\"t-error--b\"] > text').textContent"
    seen["read_states"] = []
    for index in (1, 0):
        await notes.nth(index).hover()
        wanted = ("40.5%", "10.5%")[index]
        await page.wait_for_function(f"{number} === '{wanted}'")
        seen["read_states"].append(await page.evaluate(number))
    seen["read_cell"] = []
    for index in (0, 1):
        await page.locator("#cells .notes > li").nth(index).hover()
        look = """() => {
          const cell = document.querySelector('#cells [data-cell]');
          return [getComputedStyle(cell).outlineStyle, !!cell.closest('.dim')];
        }"""
        seen["read_cell"].append(await page.evaluate(look))
    # Paper gets the last state, whichever the reader left.
    await page.evaluate("dispatchEvent(new Event('beforeprint'))")
    seen["printed_state"] = await page.evaluate(number)
    await page.click('[data-view="slides"]')
    await page.evaluate("talk.ready")
    await page.wait_for_function("document.querySelector('#ui-step').textContent")
    await page.evaluate("talk.go('moves', 2)")
    seen["read_states"].append((await page.evaluate(BAR))[1])


async def presenting(context, address: str, seen: dict) -> None:
    page = await context.new_page()
    page.set_default_timeout(8000)
    page.on("pageerror", lambda e: seen["errors"].append((e.stack or str(e))[:600]))
    await page.goto(address + "?view=slides#fades.2")
    await page.evaluate("talk.ready")
    async with context.expect_page() as opened:
        await page.click("#ui-present")
    speaker = await opened.value
    await page.evaluate("talk.speaker().ready")
    speaker.on("pageerror", lambda e: seen["errors"].append(str(e)[:600]))
    place = """(id) => {
      const root = document.querySelector(id + ' .slide').shadowRoot;
      return [root.querySelector('h1').textContent,
        ['t-curve--high', 't-curve--low'].map((part) => root.getElementById(part).style.opacity)];
    }"""
    notes = """() => [...document.querySelectorAll('.script .here .notes li')].map((li) => li.className)"""
    drift = "() => document.querySelector('#drift').textContent"
    seen["presenting"] = {
        "audience": await page.evaluate(PLACE),
        "now": await speaker.evaluate(place, "#on-screen"),
        "next": await speaker.evaluate(place, "#up-next"),
        "notes": await speaker.evaluate(notes),
        "minutes": await speaker.input_value("#minutes"),
        "drift": await speaker.evaluate(drift),
        "bare": await page.is_hidden("#ui-views") and await page.is_hidden(".panel"),
    }
    seen["stepped"] = []
    for window in (page, speaker):  # either window moves both
        await window.keyboard.press("PageDown")
        seen["stepped"].append(
            [await page.evaluate(PLACE), await speaker.evaluate(notes)]
        )
    seen["pace"] = []
    for minutes in (4.4, 30, 0):  # the note being said is due from 4.3 to 4.6
        await page.evaluate(
            "(m) => talk.speaker().startedAt(Date.now() - m * 60000)", minutes
        )
        seen["pace"].append(await speaker.evaluate(drift))
    late = "talk.speaker().startedAt(Date.now() - 30 * 60000)"
    marked = "() => [...document.querySelectorAll('.script .cut h2 a')].map((a) => a.textContent)"
    await page.evaluate(late)
    seen["cut"] = await speaker.evaluate(marked)
    # A question takes the talk back; what was shown is still done.
    await speaker.keyboard.press("Shift+ArrowRight")
    seen["skipped_to"] = [await page.evaluate(PLACE)]
    for beat in ("two", "three", "four"):
        await page.evaluate("(beat) => talk.go(beat, 1)", beat)
    await page.evaluate("talk.go('fades', 1)")
    seen["cut_after_going_back"] = await speaker.evaluate(marked)
    seen["said"] = [
        await speaker.evaluate("document.querySelector('#said').style.width")
    ]
    # Starting again counts from this note, and a detail outside the plan adds nothing.
    await page.evaluate("talk.go('fades', 4)")
    await speaker.focus("#restart")
    await speaker.keyboard.press("Space")
    seen["restarted_at"] = await page.evaluate(PLACE)
    for key in (None, "ArrowDown"):
        if key:
            await speaker.keyboard.press(key)
        seen["said"].append(
            await speaker.evaluate("document.querySelector('#said').style.width")
        )
        seen["said"].append(await speaker.evaluate(drift))
    await speaker.keyboard.press("ArrowUp")
    await page.evaluate(late)
    await speaker.fill("#minutes", "90")
    await speaker.keyboard.press("Enter")
    seen["target"] = await page.evaluate("location.search")
    await page.mouse.move(700, 500)
    seen["audience_tip"] = await page.is_visible(".tip")
    # A closed window leaves no advice behind, and a new one goes on with its clock.
    await page.evaluate("talk.speaker().startedAt(Date.now() - 88 * 60000)")
    await speaker.close()
    await page.wait_for_function("talk.speaker().win.closed")
    await page.keyboard.press("Shift+ArrowRight")
    seen["skipped_to"].append(await page.evaluate(PLACE))
    async with context.expect_page() as opened:
        await page.keyboard.press("s")
    speaker = await opened.value
    await page.evaluate("talk.speaker().ready")
    seen["reopened"] = await speaker.inner_text("#elapsed")
    before = await speaker.evaluate("document.querySelector('.script').scrollTop")
    await speaker.set_viewport_size({"width": 1100, "height": 300})
    await speaker.hover(".script")
    await speaker.mouse.wheel(0, 120)
    await speaker.wait_for_timeout(300)
    after = await speaker.evaluate("document.querySelector('.script').scrollTop")
    seen["wheel"] = [after != before, await page.evaluate(PLACE)]


# How long the bar of #error.b is, and the number beside it. The path is "M x y h long ...".
BAR = """() => {
  const root = document.querySelector('#ui-slides section.present:not(.stack) .slide').shadowRoot;
  const row = root.getElementById('t-error--b');
  const long = Number(row.querySelector('path').getAttribute('d').match(/h([\\d.]+)/)[1]);
  return [long, row.querySelector(':scope > text').textContent];
}"""


async def copied(page) -> list:
    """How far the second row is from the first, and its number, all the way of its coming."""
    await page.evaluate(
        """() => {
          const root = document.querySelector('#ui-slides section.present:not(.stack) .slide').shadowRoot;
          const [one, two] = ['t-one', 't-two'].map((id) => root.getElementById(id));
          const top = (row) => row.cells[1].getBoundingClientRect().top;
          window.copy = [];
          const look = () => {
            const cell = two.cells[1];
            if (two.style.filter === 'none') copy.push([Math.round(top(two) - top(one)), cell.textContent]);
            window.looking = requestAnimationFrame(look);
          };
          look();
        }"""
    )
    await page.keyboard.press("ArrowRight")
    await page.wait_for_function("copy.length > 20 && copy.at(-1)[1] === '10.0%'")
    await page.wait_for_timeout(200)
    return await page.evaluate("cancelAnimationFrame(looking), copy")


async def mixed(page, beat: str, click: int, was: str, now: str) -> list:
    """How far each mark and number of a row is from that of the row before.

    All the way of its coming, and when all is still.
    """
    await page.evaluate("([beat, click]) => talk.go(beat, click)", [beat, click])
    await page.evaluate(
        """([was, now]) => {
          const root = document.querySelector('#ui-slides section.present:not(.stack) .slide').shadowRoot;
          const places = (id) => {
            const row = root.getElementById(id);
            const series = [...row.querySelectorAll(':scope > [data-part]')].filter((e) => e.querySelector('text'));
            return (series.length ? series : [row]).flatMap((part) => {
              const own = [...part.querySelectorAll('*')].filter((e) => !e.closest('.name'));
              const mark = own.filter((e) => ['circle', 'path', 'rect'].includes(e.tagName)).at(-1);
              return [mark, own.find((e) => e.tagName === 'text')].map((e) => {
                const box = e.getBoundingClientRect();
                return [box.x + box.width / 2, box.y + box.height / 2];
              });
            });
          };
          window.apart = () => {
            const start = places(was);
            return places(now).map(([x, y], i) => [Math.round(x - start[i][0]), Math.round(y - start[i][1])]);
          };
          window.way = [];
          const look = () => {
            if (root.getElementById(now).style.filter === 'none') way.push(apart());
            window.looking = requestAnimationFrame(look);
          };
          look();
        }""",
        [was, now],
    )
    await page.keyboard.press("ArrowRight")
    await page.wait_for_function("way.length > 5")
    await page.wait_for_timeout(1000)
    way = await page.evaluate("cancelAnimationFrame(looking), way")
    await page.evaluate(
        "([beat, click]) => { talk.go(beat, 0); talk.go(beat, click); }",
        [beat, click + 1],
    )
    return [now, way, await page.evaluate("apart()")]


async def moving(context, address: str, seen: dict) -> None:
    """A picture moves on a step, moves back on a step back, and jumps on a jump."""
    page = await context.new_page()
    page.set_default_timeout(8000)
    page.on("pageerror", lambda e: seen["errors"].append((e.stack or str(e))[:600]))
    await page.goto(address + "?view=slides#moves")
    await page.wait_for_function("document.querySelector('#ui-step').textContent")

    async def path(key: str) -> list:
        """Every length the bar has, from before the key is pressed until it rests."""
        await page.evaluate(
            f"""() => {{
              const read = {BAR};
              window.path = [[...read(), 1]];
              const root = document.querySelector('#ui-slides section.present:not(.stack) .slide').shadowRoot;
              const number = root.querySelector('[id="t-error--b"] > text');
              const look = () => {{
                path.push([...read(), +getComputedStyle(number).opacity]);
                window.looking = requestAnimationFrame(look);
              }};
              look();
            }}"""
        )
        await page.keyboard.press(key)
        await page.wait_for_function(  # it has moved, and then not for a while
            "path.at(-1)[0] !== path[0][0] && path.length > 20 && "
            "path.slice(-15).every(([long]) => long === path.at(-1)[0])"
        )
        return await page.evaluate("cancelAnimationFrame(looking), path")

    seen["start"] = await page.evaluate(BAR)
    await page.keyboard.press("ArrowRight")
    seen["held"] = await page.evaluate(BAR)
    seen["there"] = await path("ArrowRight")
    seen["back"] = await path("ArrowLeft")
    await page.evaluate("talk.go('moves', 3)")
    seen["jumped"] = await page.evaluate(BAR)
    await page.keyboard.press("ArrowLeft")  # turned round in the middle of a move
    await page.wait_for_timeout(200)
    await page.keyboard.press("ArrowRight")
    at_rest = "() => ({})()[1] === '10.5%'".format(BAR)
    await page.wait_for_function(at_rest)
    seen["turned"] = await page.evaluate(BAR)
    # A row that comes from another: on it at first, with no number that is neither's.
    await page.evaluate("talk.go('steps', 1)")
    seen["copied"] = await copied(page)
    await page.evaluate("talk.go('steps', 2)")
    await page.keyboard.press("ArrowLeft")
    await page.keyboard.press("ArrowLeft")
    await page.keyboard.press("ArrowRight")
    seen["copied_again"] = await copied(page)
    seen["mixed"] = [
        await mixed(page, "mixed", 1, "t-dots--a", "t-dots--b"),
        await mixed(page, "mixed", 2, "t-dots--b", "t-dots--c"),
        await mixed(page, "ranges", 1, "t-dots2--a", "t-dots2--b"),
    ]
    await page.evaluate("talk.go('scene', 1)")
    label = """() => {
      const root = document.querySelector('#ui-slides section.present:not(.stack) .slide').shadowRoot;
      const label = root.querySelector('[id$="label"]');
      return [label.textContent, Math.round(getComputedStyle(label).opacity),
        root.querySelector('[id$="named"]').parentNode.textContent,
        root.querySelector('[id$="bare"]').parentNode.textContent];
    }"""
    seen["labels"] = [await page.evaluate(label)]
    for key, word in (("ArrowRight", "late"), ("ArrowLeft", "soon")):
        await page.keyboard.press(key)
        await page.wait_for_function(f"({label})()[0] === '{word}'")
        await page.wait_for_timeout(300)
        seen["labels"].append(await page.evaluate(label))
    cell = """() => {
      const root = document.querySelector('#ui-slides section.present:not(.stack) .slide').shadowRoot;
      const look = getComputedStyle(root.querySelector('[data-cell]'));
      return [look.outlineStyle, look.filter.replace(/\\(.*/, '')];
    }"""
    seen["cell"] = []
    for click in (1, 2, 0):
        await page.evaluate("(click) => talk.go('cells', click)", click)
        await page.wait_for_timeout(600)  # the light changes slowly
        seen["cell"].append(await page.evaluate(cell))
    await page.evaluate("talk.go('moves', 0)")
    await page.evaluate("location.hash = '#moves.3'")
    await page.wait_for_function("talk.at.click === 3")
    seen["address"] = [(await page.evaluate(BAR))[1]]
    await page.evaluate("talk.go('moves', 1)")
    await page.wait_for_function("talk.at.click === 1")
    await page.evaluate("location.hash = '#moves.2'")  # the next note, but no step
    await page.wait_for_function("talk.at.click === 2")
    seen["address"].append((await page.evaluate(BAR))[1])
    await page.evaluate("talk.go('moves', 3)")
    await page.emulate_media(reduced_motion="reduce")
    await page.keyboard.press("ArrowLeft")
    await page.keyboard.press("ArrowLeft")
    seen["calm"] = await page.evaluate(BAR)
    await page.keyboard.press("ArrowRight")
    seen["calm"] += await page.evaluate(BAR)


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
            between_notes(
                await browser.new_context(viewport=size),
                serve(Server, directory).replace("talk.html", "moving.html"),
                seen,
            ),
            moving(
                await browser.new_context(viewport=size),
                serve(Server, directory).replace("talk.html", "moving.html"),
                seen,
            ),
        )
        await browser.close()
    return seen


if __name__ == "__main__":
    print(json.dumps(asyncio.run(drive(sys.argv[1]))))
