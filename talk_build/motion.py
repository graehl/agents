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
    # Optional Gemini-style per-change [start, end] sub-intervals in [0, 1]
    stages: tuple[tuple[float, float], ...] = ()

    def data(self) -> dict:
        out = {
            "stops": self.stops,
            "changes": self.changes,
            "smooth": self.smooth,
            "seconds": self.seconds,
        }
        if self.stages:
            out["stages"] = self.stages
        return out


ATTR_DEFAULTS = {
    "opacity": "1",
    "fill-opacity": "1",
    "stroke-opacity": "1",
    "stroke-dasharray": "none",
    "stroke-width": "0",
    "transform": "translate(0 0)",
    "style": "",
}


def _strip_ns(elem: ET.Element) -> None:
    """Remove SVG XML namespace prefixes so reconciled trees serialize cleanly."""
    elem.tag = plain_tag(elem.tag)
    for child in elem:
        _strip_ns(child)


def _child_key(
    elem: ET.Element, counts: dict[tuple[str, str | None, str | None], int]
) -> tuple[str, str | None, str | None, int]:
    base = (plain_tag(elem.tag), elem.get("id"), elem.get("data-part"))
    idx = counts.get(base, 0)
    counts[base] = idx + 1
    return (*base, idx)


def _set_hidden_opacity(elem: ET.Element, hidden: bool) -> None:
    """Hide/show an element via opacity on non-id descendants (so talk.js lighting()
    on any `<g id=...>` multiplies with 0 and never unhides it), normalizing inline
    `opacity:` in `style` identically in both hidden and visible states."""
    val = "0" if hidden else "1"

    def apply(node: ET.Element) -> None:
        if node.get("id") and list(node):
            for child in node:
                apply(child)
            return
        node.set(
            "opacity",
            val
            if (hidden or "opacity" not in node.attrib)
            else node.get("opacity", val),
        )
        if style := node.get("style"):
            cleaned = re.sub(r"\bopacity\s*:[^;]+;?", "", style).strip(" ;")
            node.set("style", cleaned)

    apply(elem)


def _clone_hidden(elem: ET.Element) -> ET.Element:
    copy_el = ET.fromstring(ET.tostring(elem, encoding="unicode"))
    _set_hidden_opacity(copy_el, True)
    return copy_el


def _reconcile_pair(containers: list[ET.Element]) -> None:
    """Align children and attribute keys across matching container elements in-place."""
    # Harmonize attributes on the container itself, copying present values for
    # non-numeric / structural attrs (marker-end, href, stroke-width) instead of "" or "0".
    all_keys = sorted({k for el in containers for k in el.keys()})
    for k in all_keys:
        present = next((el.get(k) for el in containers if k in el.attrib), None)
        for el in containers:
            if k not in el.attrib:
                if k in ("opacity", "fill-opacity", "stroke-opacity"):
                    el.set(k, "1")
                elif k in ATTR_DEFAULTS and k != "stroke-width":
                    el.set(k, ATTR_DEFAULTS[k])
                elif present is not None:
                    el.set(k, present)
                else:
                    el.set(k, "")

    # Build ordered union of child keys across all states
    ordered_keys: list[tuple[str, str | None, str | None, int]] = []
    seen_keys: set[tuple[str, str | None, str | None, int]] = set()
    by_state: list[dict[tuple[str, str | None, str | None, int], ET.Element]] = []
    prototypes: dict[tuple[str, str | None, str | None, int], ET.Element] = {}
    for el in containers:
        counts: dict[tuple[str, str | None, str | None], int] = {}
        mapping: dict[tuple[str, str | None, str | None, int], ET.Element] = {}
        for child in list(el):
            key = _child_key(child, counts)
            if key not in seen_keys:
                seen_keys.add(key)
                ordered_keys.append(key)
                prototypes[key] = child
            mapping[key] = child
        by_state.append(mapping)

    if not ordered_keys:
        return

    # Rebuild each container's children in unified order, inserting hidden clones where absent
    for el, mapping in zip(containers, by_state, strict=True):
        el[:] = []
        for key in ordered_keys:
            if key in mapping:
                child = mapping[key]
                # Ensure opacity exists if any state hides this child
                if any(key not in m for m in by_state):
                    _set_hidden_opacity(child, False)
                el.append(child)
            else:
                el.append(_clone_hidden(prototypes[key]))

    # Recurse into aligned children
    for idx in range(len(ordered_keys)):
        _reconcile_pair([el[idx] for el in containers])


def reconcile(svgs: list[str]) -> list[str]:
    """Align SVG element trees across states by fading entering/exiting elements.

    Returns the input unchanged when all drawings already share identical structure.
    """
    if len(svgs) <= 1:
        return svgs
    roots = [ET.fromstring(svg) for svg in svgs]

    def shape(root: ET.Element) -> list:
        return [
            (plain_tag(e.tag), e.get("id"), e.get("data-part"), sorted(e.keys()))
            for e in root.iter()
        ]

    first = shape(roots[0])
    if all(shape(r) == first for r in roots[1:]):
        return svgs
    for root in roots:
        _strip_ns(root)
    _reconcile_pair(roots)
    out = []
    for root in roots:
        if "xmlns" not in root.attrib:
            root.set("xmlns", "http://www.w3.org/2000/svg")
        out.append(ET.tostring(root, encoding="unicode"))
    return out


def staged_windows(
    found: tuple[tuple[int, str | None, tuple[str, ...]], ...],
) -> tuple[tuple[float, float], ...]:
    """Assign Gemini-style [start, end] sub-intervals when enter/exit or rescale occur.

    Returns () when all changes are plain moves or when a 3+-state track toggles both
    in and out (keeping single-stage timing rather than mis-timing intermediate states).
    """
    exits, enters, moves = [], [], []
    for i, (_, key, given) in enumerate(found):
        if key == "opacity" and len(set(given)) > 1:
            is_zero = [v in ("0", "0.0") for v in given]
            # Monotone enter (0 -> non-0) vs monotone exit (non-0 -> 0)
            transitions = [(a, b) for a, b in zip(is_zero, is_zero[1:]) if a != b]
            if transitions == [(False, True)]:
                exits.append(i)
            elif transitions == [(True, False)]:
                enters.append(i)
            else:
                moves.append(i)
        else:
            moves.append(i)
    if not (exits or enters) or not moves:
        return ()
    windows: list[tuple[float, float]] = [(0.0, 1.0)] * len(found)
    for i in exits:
        windows[i] = (0.0, 0.35)
    for i in moves:
        windows[i] = (0.20 if exits else 0.0, 0.80 if enters else 1.0)
    for i in enters:
        windows[i] = (0.65, 1.0)
    return tuple(windows)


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


def run(
    command: list[str], *, cwd: Path | None = None, timeout: int | None = None
) -> subprocess.CompletedProcess:
    """Run a command, and leave none of what it started behind if it takes too long."""
    limit = LONGEST if timeout is None else timeout
    with subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        cwd=str(cwd) if cwd else None,
        start_new_session=True,  # quarto starts others, which would outlive it
    ) as running:
        try:
            out, err = running.communicate(timeout=limit)
        except BaseException as error:
            os.killpg(running.pid, signal.SIGKILL)
            if isinstance(error, subprocess.TimeoutExpired):
                raise MotionError(f"it was not drawn in {limit} seconds") from error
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
        drawn = reconcile(drawn)
        found = changes(drawn)
    except ET.ParseError as error:
        raise MotionError(f"it does not draw an SVG: {error}") from error
    if len(made["states"]) == 1:
        return drawn[-1], None
    motion = Motion(
        tuple(made["states"]),
        tuple(made["stops"]),
        found,
        False,
        made["seconds"],
    )
    return drawn[-1], motion
