"""Parse talk.md into beats, and compute what is lit at each click.

Pandoc does all Markdown parsing. This module only reads its JSON tree, so every
output (Markdown, stage, reading page) sees the same beats, notes and targets.
"""

from __future__ import annotations

import json
import re
import subprocess
import urllib.parse
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

from talk_build import chart

READER = (
    "markdown+tex_math_single_backslash-implicit_figures-smart"
    "-markdown_in_html_blocks-tex_math_dollars"
)
REF = re.compile(r"<!--\s*(?:refs?|runs?):\s*(.*?)\s*-->", re.S)
SPOKEN_WORDS_PER_MINUTE = 140
SPEAKING_SHARE = 0.7  # of a slot; the rest is pauses and looking at the picture
PRIORITIES = {"1": 1, "2": 2, "3": 3}  # always said, can be cut, is cut first
# A target becomes an HTML id, a CSS selector and a script string, and "." splits
# a figure from its part, so names keep to characters that are safe in all four.
NAME = re.compile(r"[A-Za-z][A-Za-z0-9_-]*\Z")
LOOKS = {"quiet", "outline", "mark", "big", "sub", "label", "card", "columns"}
TABLE_MARKS = {"row", "col", "bars", "apart"}
OLD_LOOKS = {"card-muted"} | {
    f"{kind}-{name}"
    for kind in ("tone", "accent")
    for name in (*chart.ROLES, "shrink", "log", "back", "muted")
}
CLASSES = {*chart.ROLES, *LOOKS, *TABLE_MARKS, *OLD_LOOKS, "tbd"}


def dom_id(target: str) -> str:
    """The page id of a target; the first part keeps it clear of the beats' ids."""
    return "t-" + target.replace(".", "--")


class DeckError(ValueError):
    """The source cannot be read as a talk; the message names the beat."""


@dataclass
class Figure:
    id: str
    src: Path
    alt: str
    chart: chart.Chart | None = None  # drawn here, from its numbers
    by_hand: bool = False  # the author says this has to be a drawing

    def is_svg(self) -> bool:
        return bool(self.chart) or self.src.suffix.lower() == ".svg"

    def svg(self) -> str:
        return self.chart.svg if self.chart else self.src.read_text()


@dataclass
class Note:
    """One spoken bullet, which is one click."""

    blocks: list
    targets: list[str]
    words: int


@dataclass
class Beat:
    id: str
    title: list
    title_text: str
    down: bool
    priority: int | None = 1  # None for a detail that is outside the planned talk
    stage: list = field(default_factory=list)  # Figure or a Pandoc block
    notes: list[Note] = field(default_factory=list)
    refs: list[str] = field(default_factory=list)
    names: list[str] = field(default_factory=list)  # ids on stage, in order

    def stage_blocks(self) -> list:
        return [item for item in self.stage if not isinstance(item, Figure)]

    def is_tbd(self, name: str) -> bool:
        spans = [i for i in walk(self.stage_blocks()) if i["t"] == "Span"]
        return any(s["c"][0][0] == name and "tbd" in s["c"][0][1] for s in spans)


@dataclass
class Deck:
    path: Path
    text: str  # exactly what was parsed
    title: str
    subtitle: str
    minutes: float | None
    beats: list[Beat]

    def spoken_minutes(self, lowest: int = 3) -> float:
        """How long the words of the planned beats take, down to this priority.

        A detour is given up with the beat it hangs from.
        """

        def said(beat: Beat) -> bool:
            over = self.parent(beat)
            kept = beat.priority is not None and beat.priority <= lowest
            return kept and (over is None or said(over))

        planned = [b for b in self.beats if said(b)]
        words = sum(n.words for b in planned for n in b.notes)
        return words / SPOKEN_WORDS_PER_MINUTE

    def target_minutes(self) -> float:
        """The time to speak for: the author's, or a slot the words would fill."""
        return self.minutes or max(1, round(self.spoken_minutes() / SPEAKING_SHARE))

    def parent(self, beat: Beat) -> Beat | None:
        """The main beat a detour hangs from; None for a main beat."""
        if not beat.down:
            return None
        return next(b for b in self.beats[self.beats.index(beat) :: -1] if not b.down)

    def detours(self, beat: Beat) -> list[Beat]:
        return [b for b in self.beats if b.down and self.parent(b) is beat]


def pandoc(source: str, *args: str) -> str:
    """Quarto bundles Pandoc; every paper build here already depends on it."""
    done = subprocess.run(
        ["quarto", "pandoc", *args], input=source, capture_output=True, text=True
    )
    if done.returncode or "[WARNING]" in done.stderr:
        raise DeckError(f"pandoc: {done.stderr.strip()[:400]}")
    return done.stdout


def walk(node):
    """Yield every Pandoc element below node, depth first."""
    if isinstance(node, dict):
        if "t" in node:
            yield node
        for value in node.values():
            yield from walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from walk(value)


BLOCKS = {"Para", "Plain", "Div", "Table", "BulletList", "OrderedList", "BlockQuote"}
BLOCKS |= {"CodeBlock", "Header", "LineBlock", "DefinitionList"}


def plain(node) -> str:
    """The words of a piece of the document, as they would be read."""
    if isinstance(node, dict) and node.get("t") == "Table":
        _, caption, _, head, bodies, foot = node["c"]
        rows = [*head[1], *(r for b in bodies for r in [*b[2], *b[3]]), *foot[1]]
        cells = [cell[4] for row in rows for cell in row[1]]
        return " ".join(map(plain, [caption, *cells]))
    if isinstance(node, dict) and node.get("t") in ("Div", "BlockQuote"):
        return plain(node["c"][-1] if node["t"] == "Div" else node["c"])
    if isinstance(node, dict) and node.get("t") in ("BulletList", "OrderedList"):
        items = node["c"] if node["t"] == "BulletList" else node["c"][1]
        return " ".join(map(plain, items))
    if isinstance(node, list) and any(
        isinstance(i, dict) and i.get("t") in BLOCKS for i in node
    ):
        return " ".join(map(plain, node))
    out = []
    for item in walk(node):
        if item["t"] in ("Str",):
            out.append(item["c"])
        elif item["t"] in ("Space", "SoftBreak", "LineBreak"):
            out.append(" ")
        elif item["t"] in ("Code", "CodeBlock", "Math"):
            out.append(item["c"][1])
    return "".join(out)


def attributes(node: dict) -> tuple[str, list[str], dict[str, str]]:
    """The (id, classes, key-values) of an element that has them."""
    position = {"Header": 1}.get(node["t"], 0)
    ident, classes, pairs = node["c"][position]
    return ident, classes, dict(pairs)


CODE = r"""
    ^[ \t]*(?P<fence>`{3,}(?=[^`\n]*\n)|~{3,})[^\n]*\n .*? ^[ \t]*(?P=fence)
  | (?<!`)(?P<ticks>`+)(?!`) (?:(?!\n\s*\n).)*? (?<!`)(?P=ticks)(?!`)
"""
CODE_OR_TBD = re.compile(rf"(?P<code>{CODE})|(?<!\w)TBD\[", re.M | re.S | re.X)


def mark_tbd(source: str) -> str:
    """Turn `TBD[text]` and `TBD[text]{#id}`, outside code, into a Pandoc span of class tbd."""
    out, at = [], 0
    for found in CODE_OR_TBD.finditer(source):
        if found["code"]:
            continue
        depth, end = 1, found.end()
        while depth and end < len(source):
            depth += {"[": 1, "]": -1}.get(source[end], 0)
            end += 1
        if depth or found.start() < at:
            continue
        out += [source[at : found.start()], source[found.end() - 1 : end]]
        attributed = source[end : end + 1] == "{"
        out.append("{.tbd " if attributed else "{.tbd}")
        at = end + attributed
    return "".join(out) + source[at:]


# Markup that can carry attributes in Markdown, with their position in the element.
ATTRIBUTED = {"Header": 1} | dict.fromkeys(
    ("Span", "Div", "Code", "CodeBlock", "Link", "Image", "Table", "Figure"), 0
)
DROPPED = object()  # None is a value in Pandoc's tree


def take_refs(node, refs: list[str], where: str):
    """Collect evidence references, and return the tree without any trace of them.

    References name local paths, so they must not reach a built page. Markup that
    no output can show is refused here, because dropping it would go unnoticed.
    """
    if isinstance(node, list):
        kept = (take_refs(item, refs, where) for item in node)
        return [item for item in kept if item is not DROPPED]
    if not isinstance(node, dict):
        return node
    kind = node.get("t")
    if kind in ("RawBlock", "RawInline"):
        refs += REF.findall(node["c"][1])
        if re.sub(r"<!--.*?-->", "", node["c"][1], flags=re.S).strip():
            raise DeckError(
                f"“{where}”: raw HTML is not supported: {node['c'][1][:60]}"
            )
        return DROPPED
    if kind == "Note":
        raise DeckError(f"“{where}”: footnotes are not supported; use a detour")
    if kind in ATTRIBUTED:
        held = node["c"][ATTRIBUTED[kind]]
        refs += [value for key, value in held[2] if key == "ref"]
        held[2] = [[k, v] for k, v in held[2] if k != "ref"]
    return {key: take_refs(value, refs, where) for key, value in node.items()}


def note(blocks: list) -> Note:
    targets: list[str] = []
    for item in walk(blocks):
        if item["t"] == "Span":
            for target in attributes(item)[2].get("at", "").split():
                if target not in targets:
                    targets.append(target)
    return Note(blocks, targets, len(plain(blocks).split()))


def figure(block: dict, base: Path, where: str) -> Figure | None:
    if block["t"] == "CodeBlock" and "chart" in block["c"][0][1]:
        ident = block["c"][0][0]
        try:
            drawn = chart.draw(block["c"][1])
        except chart.ChartError as error:
            raise DeckError(f"“{where}”: chart #{ident}: {error}") from error
        return Figure(ident, base / f"chart #{ident}", drawn.alt, drawn)
    if block["t"] != "Para" or [i["t"] for i in block["c"]] != ["Image"]:
        return None
    (ident, classes, _), alt, (src, _) = block["c"][0]["c"]
    src = base / urllib.parse.unquote(src)
    return Figure(ident, src, plain(alt), by_hand="by-hand" in classes)


def load(path: Path) -> Deck:
    text = path.read_text()
    tree = json.loads(pandoc(mark_tbd(text), "-f", READER, "-t", "json"))
    beats: list[Beat] = []
    for block in tree["blocks"]:
        if block["t"] == "Header":
            refs: list[str] = []
            block = take_refs(block, refs, plain(block["c"][2]))
            level, (ident, classes, pairs), inlines = block["c"]
            title = plain(inlines).strip()
            down = "down" in classes
            if level > 2 or (level == 2) != down:
                raise DeckError(
                    f"“{title}”: use # for a main beat and ## with .down for a detour"
                )
            if down and not beats:
                raise DeckError(f"“{title}”: a detour needs a main beat before it")
            given = dict(pairs).get("priority")
            if given is not None and given not in PRIORITIES:
                raise DeckError(f"“{title}”: priority={given} is not 1, 2 or 3")
            priority = PRIORITIES[given] if given else None if down else 1
            beats.append(Beat(ident, inlines, title, down, priority, refs=refs))
            continue
        if not beats:
            raise DeckError("content before the first # heading")
        beat = beats[-1]
        block = take_refs(block, beat.refs, beat.title_text)
        if block is DROPPED:
            continue
        if block["t"] == "BulletList":
            beat.notes += [note(item) for item in block["c"]]
            continue
        shown = figure(block, path.parent, beat.title_text)
        beat.stage.append(shown or block)
        if shown:
            beat.names += [shown.id] if shown.id else []
        else:
            beat.names += [
                attributes(item)[0]
                for item in walk(block)
                if item["t"] in ("Span", "Div", "Table") and attributes(item)[0]
            ]
    if not beats:
        raise DeckError("no # heading, so there are no beats")
    for key, value in tree["meta"].items():
        if any(i["t"] == "Span" and "tbd" in i["c"][0][1] for i in walk(value)):
            raise DeckError(f"{key}: a TBD belongs on a beat, where it is listed")
    meta = {k: plain(v) for k, v in tree["meta"].items()}
    try:
        minutes = float(meta["minutes"]) if "minutes" in meta else None
    except ValueError as error:
        raise DeckError(f"minutes: {meta['minutes']!r} is not a number") from error
    if minutes is not None and not 0 < minutes < float("inf"):
        raise DeckError(f"minutes: {meta['minutes']!r} is not a length of time")
    return Deck(
        path,
        text,
        meta.get("title", path.stem),
        meta.get("subtitle", ""),
        minutes,
        beats,
    )


def marked(cells: list, name: str) -> Iterator[tuple[int, dict]]:
    """The (column, span) of every span of this class in a row's cells."""
    for column, cell in enumerate(cells):
        for item in walk(cell[4]):
            if item["t"] == "Span" and name in attributes(item)[1]:
                yield column, item


def body_rows(table: dict) -> list:
    return [row for body in table["c"][4] for row in body[3]]


def owners(table: dict) -> list[list[list[str]]]:
    """For each body row and column, the names of the row and columns the cell is part of.

    A named column has the cells under its head. A row has its other cells; where a
    table names both, the row's own name belongs to neither and stays readable.
    """
    columns: dict[int, list[str]] = {}
    for row in table["c"][3][1]:
        for column, span in marked(row[1], "col"):
            columns[column] = list(filter(None, [attributes(span)[0]]))
    found = []
    for row in body_rows(table):
        names = [(at, attributes(span)[0]) for at, span in marked(row[1], "row")]
        found.append(
            [
                columns[column]
                if column in columns
                else [n for at, n in names if n and not (columns and at == column)]
                for column in range(len(row[1]))
            ]
        )
    return found


def around(beat: Beat) -> dict[str, list[str]]:
    """For each name on stage, the names it is inside: a figure, card, table, row or column."""
    found: dict[str, list[str]] = {}

    def visit(node, outer: list[str]) -> None:
        if isinstance(node, list):
            for item in node:
                visit(item, outer)
        elif isinstance(node, dict):
            if node.get("t") == "Table":
                name = attributes(node)[0]
                outer = [*outer, name] if name else outer
                visit(node["c"][3][1], outer)
                for row, names in zip(body_rows(node), owners(node), strict=True):
                    for cell, own in zip(row[1], names, strict=True):
                        visit(cell, [*outer, *own])
                return
            if node.get("t") in ("Span", "Div"):
                name = attributes(node)[0]
                if name:
                    found[name] = [n for n in outer if n != name]
                    outer = [*found[name], name]
            visit(node.get("c"), outer)

    visit(beat.stage_blocks(), [])
    for target in {t for note in beat.notes for t in note.targets if "." in t}:
        found[target] = [target.split(".")[0]]
    return found


def lighting(beat: Beat) -> list[dict[str, str]]:
    """For arrival and then each note, the state of every target the beat names.

    A state is computed from the notes so far, never from the previous state, so
    jumping to a click gives the same picture as stepping there. A target lights
    all that is inside it. What holds other targets is hidden only until it or one
    of them is named, and not at all when a part is named first: its axes and
    headings are then there to be read from the start.
    """
    holders = around(beat)
    lit = list(dict.fromkeys(t for n in beat.notes for t in n.targets))

    def covers(note: Note, target: str) -> bool:
        return bool({target, *holders.get(target, [])} & set(note.targets))

    def within(note: Note, target: str) -> bool:
        return any(target in holders.get(t, []) for t in note.targets)

    def part_first(target: str) -> bool:
        for note in beat.notes:
            if covers(note, target):
                return False
            if within(note, target):
                return True
        return False

    def state(target: str, now: Note | None, seen: list[Note]) -> str:
        if now and (covers(now, target) or within(now, target)):
            return "current"
        if any(covers(note, target) for note in seen):
            return "past"
        return "current" if part_first(target) else "future"

    states = [{t: state(t, None, []) for t in lit}]
    for click, now in enumerate(beat.notes):
        # A note that points at nothing leaves the picture as it was.
        if not now.targets:
            states.append(dict(states[-1]))
            continue
        lights = {t: state(t, now, beat.notes[: click + 1]) for t in lit}
        # Dimming a part again inside something dimmed would all but hide it.
        dimmed = {t for t in lit if lights[t] == "past"}
        for target in dimmed:
            if dimmed & set(holders.get(target, [])):
                lights[target] = "current"
        states.append(lights)
    return states


def fragments(groups: list[list], *args: str) -> list[str]:
    """Render many small block lists with one Pandoc call."""
    mark = "talk-fragment-boundary"
    blocks = []
    for group in groups:
        blocks += [*group, {"t": "Para", "c": [{"t": "Str", "c": mark}]}]
    tree = {"pandoc-api-version": api_version(), "meta": {}, "blocks": blocks}
    out = pandoc(json.dumps(tree), "-f", "json", *args)
    pieces = re.split(rf"\n?(?:<p>)?{mark}(?:</p>)?\n?", out)
    return [piece.strip("\n") for piece in pieces[:-1]]


def api_version() -> list[int]:
    if not _VERSION:
        _VERSION.extend(json.loads(pandoc("", "-t", "json"))["pandoc-api-version"])
    return _VERSION


_VERSION: list[int] = []
