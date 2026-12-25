"""Pictures that a note can move: what differs between drawings of the same marks.

A picture is drawn in full for every position it can take, before the page is made.
The page holds one drawing and what the others change in it, so any click has its
picture whether it is stepped to, jumped to or paged back to.
"""

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

SCENE = ".scene.js"
TAIL = "#tail"  # stands where an attribute does, for the words after an element
LONGEST = 60  # seconds a scene may take to draw
SECONDS = 0.8  # what a move takes unless a scene says otherwise


class MotionError(ValueError):
    """The drawings are not one picture in several positions."""


@dataclass(frozen=True)
class Motion:
    states: tuple[str, ...]  # what a note can move it to; the first is shown until then
    stops: tuple[int, ...]  # the drawing that each state is
    # What differs: [element, attribute, or None for its words or TAIL for those after it,
    # its value in each drawing]
    changes: tuple[tuple[int, str | None, tuple[str, ...]], ...]
    smooth: bool = True  # the page draws what is between two drawings
    seconds: float = SECONDS

    def data(self) -> dict:
        return {
            "stops": self.stops,
            "changes": self.changes,
            "smooth": self.smooth,
            "seconds": self.seconds,
        }


def changes(svgs: list[str]) -> tuple:
    """What differs between drawings, which must be of the same elements."""
    trees = [list(ET.fromstring(svg).iter()) for svg in svgs]

    def shape(tree: list) -> list:
        return [
            (e.tag, e.get("id"), e.get("data-part"), sorted(e.keys())) for e in tree
        ]

    first = shape(trees[0])
    for number, tree in enumerate(trees[1:], 2):
        other = shape(tree)
        if len(other) != len(first):
            raise MotionError(
                f"drawing {number} has {len(other)} elements and the first has {len(first)}; "
                "hide a mark with opacity instead of leaving it out"
            )
        for was, now in zip(first, other, strict=True):
            if was != now:
                raise MotionError(
                    f"drawing {number} has <{plain_tag(now[0])}> with {now[1:]} where the "
                    f"first has <{plain_tag(was[0])}> with {was[1:]}"
                )
    found = []
    for index, same in enumerate(zip(*trees, strict=True)):
        for key in same[0].keys():
            given = tuple(e.get(key) for e in same)
            if len(set(given)) == 1:
                continue
            refers = key == "href" or any("url(" in value for value in given)
            if "{" in key or refers:
                raise MotionError(f"{key} must stay the same in every drawing")
            found.append((index, key, given))
        words = tuple(e.text or "" for e in same)
        if len(set(words)) > 1 and plain_tag(same[0].tag) == "style":
            # The page keeps a style element to its own picture only as first written.
            raise MotionError(
                "its <style> must stay the same in every drawing; "
                "change attributes of the marks instead"
            )
        if len(set(words)) > 1:
            found.append((index, None, words))
        after = tuple(e.tail or "" for e in same)
        if len(set(after)) > 1:
            found.append((index, TAIL, after))
    return tuple(found)


UNSEEN = {"style", "defs", "desc", "title", "metadata"}
HIDDEN = re.compile(
    r"(?<![\w-])(opacity:\s*0(\.0*)?%?\s*(;|$)|display:\s*none|visibility:\s*hidden)"
)


def words(svg: str, motion: Motion, state: int) -> list[str]:
    """What can be read in a picture in one of its states."""
    drawing = motion.stops[state]
    changed = {(i, key): given[drawing] for i, key, given in motion.changes}
    root = ET.fromstring(svg)
    order = {element: index for index, element in enumerate(root.iter())}
    out = []

    def now(element: ET.Element, key: str | None, as_drawn: str | None) -> str:
        return changed.get((order[element], key), as_drawn) or ""

    def visit(element: ET.Element) -> None:
        look = [
            f"{key}:{now(element, key, element.get(key))}"
            for key in ("opacity", "display", "visibility")
        ]
        look.append(now(element, "style", element.get("style")))
        if plain_tag(element.tag) in UNSEEN or any(map(HIDDEN.search, look)):
            return
        out.append(now(element, None, element.text))
        for child in element:
            visit(child)
            # These words are in this element, whether or not the child is seen.
            out.append(now(child, TAIL, child.tail))

    visit(root)
    return out


def plain_tag(tag: str) -> str:
    return tag.rpartition("}")[2]


def run(command: list[str]) -> subprocess.CompletedProcess:
    """Run a command, and leave none of what it started behind if it takes too long."""
    with subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,  # quarto starts others, which would outlive it
    ) as running:
        try:
            out, err = running.communicate(timeout=LONGEST)
        except BaseException as error:
            os.killpg(running.pid, signal.SIGKILL)
            if isinstance(error, subprocess.TimeoutExpired):
                raise MotionError(f"it was not drawn in {LONGEST} seconds") from error
            raise
    return subprocess.CompletedProcess(command, running.returncode, out, err)


def scene(path: Path) -> tuple[str, Motion | None]:
    """Draw a scene: its last state, and how it gets there from the others."""
    runner = Path(__file__).with_name("scene.js")
    done = run(["quarto", "run", str(runner), str(path.resolve())])
    if done.returncode:
        said = re.sub(r"\x1b\[[\d;]*m", "", done.stderr).strip()
        raise MotionError(said[:400] or "the scene could not be run")
    made = json.loads(done.stdout.splitlines()[-1])
    # The page leaves these out, and the changes count elements.
    drawn = [
        re.sub(r"<!--.*?-->|<metadata\b.*?</metadata>", "", svg, flags=re.S)
        for svg in made["drawings"]
    ]
    try:
        found = changes(drawn)
    except ET.ParseError as error:
        raise MotionError(f"it does not draw an SVG: {error}") from error
    if len(made["states"]) == 1:
        return drawn[-1], None
    motion = Motion(
        tuple(made["states"]), tuple(made["stops"]), found, False, made["seconds"]
    )
    return drawn[-1], motion
