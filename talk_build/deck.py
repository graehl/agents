"""Parse talk.md into beats, and compute what is lit at each click.

Pandoc does all Markdown parsing. This module only reads its JSON tree, so every
output (Markdown, stage, reading page) sees the same beats, notes and targets.
"""

from __future__ import annotations

import json
import re
import subprocess
import urllib.parse
from dataclasses import dataclass, field
from pathlib import Path

from talk_build import chart

READER = (
    "markdown+tex_math_single_backslash-implicit_figures-smart"
    "-markdown_in_html_blocks-tex_math_dollars"
)
REF = re.compile(r"<!--\s*(?:refs?|runs?):\s*(.*?)\s*-->", re.S)
SPOKEN_WORDS_PER_MINUTE = 140
# A target becomes an HTML id, a CSS selector and a script string, and "." splits
# a figure from its part, so names keep to characters that are safe in all four.
NAME = re.compile(r"[A-Za-z][A-Za-z0-9_-]*\Z")
LOOKS = {"quiet", "outline", "mark", "big", "sub", "label", "card", "columns"}
TABLE_MARKS = {"row", "col", "bars"}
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
    drawn: str = ""  # the SVG itself, for a chart given by its numbers
    by_hand: bool = False  # the author says this has to be a drawing

    def is_svg(self) -> bool:
        return bool(self.drawn) or self.src.suffix.lower() == ".svg"

    def svg(self) -> str:
        return self.drawn or self.src.read_text()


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


def plain(node) -> str:
    out = []
    for item in walk(node):
        if item["t"] in ("Str",):
            out.append(item["c"])
        elif item["t"] in ("Space", "SoftBreak", "LineBreak"):
            out.append(" ")
        elif item["t"] in ("Code", "Math"):
            out.append(item["c"][1])
    return "".join(out)


def attributes(node: dict) -> tuple[str, list[str], dict[str, str]]:
    """The (id, classes, key-values) of an element that has them."""
    position = {"Header": 1}.get(node["t"], 0)
    ident, classes, pairs = node["c"][position]
    return ident, classes, dict(pairs)


CODE = r"""
    ^[ \t]*(?P<fence>`{3,}|~{3,})[^\n]*\n .*? ^[ \t]*(?P=fence)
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
            drawn, alt = chart.draw(block["c"][1])
        except chart.ChartError as error:
            raise DeckError(f"“{where}”: chart #{ident}: {error}") from error
        return Figure(ident, base / f"chart #{ident}", alt, drawn)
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
            level, (ident, classes, _), inlines = block["c"]
            title = plain(inlines).strip()
            down = "down" in classes
            if level > 2 or (level == 2) != down:
                raise DeckError(
                    f"“{title}”: use # for a main beat and ## with .down for a detour"
                )
            if down and not beats:
                raise DeckError(f"“{title}”: a detour needs a main beat before it")
            beats.append(Beat(ident, inlines, title, down, refs=refs))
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
    return Deck(
        path,
        text,
        meta.get("title", path.stem),
        meta.get("subtitle", ""),
        minutes,
        beats,
    )


def lighting(beat: Beat) -> list[dict[str, str]]:
    """For arrival and then each note, the state of every target the beat names.

    A state is computed from the notes so far, never from the previous state, so
    jumping to a click gives the same picture as stepping there. A target on a
    whole figure lights all of its named parts.
    """
    named = [t for n in beat.notes for t in n.targets]
    parts = {t for t in named if "." in t}
    split = {t.split(".")[0] for t in parts}
    lit = [t for t in dict.fromkeys(named) if t not in split]

    def covers(note: Note, target: str) -> bool:
        return target in note.targets or target.split(".")[0] in note.targets

    states = [dict.fromkeys(lit, "future")]
    for click, now in enumerate(beat.notes):
        seen = beat.notes[: click + 1]
        states.append(
            {
                t: "current"
                if covers(now, t)
                else "past"
                if any(covers(n, t) for n in seen)
                else "future"
                for t in lit
            }
        )
        # A note that points at nothing leaves the picture as it was.
        if not now.targets:
            states[-1] = dict(states[-2])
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
