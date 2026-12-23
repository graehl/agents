"""Parse talk.md into beats, and compute what is lit at each click.

Pandoc does all Markdown parsing. This module only reads its JSON tree, so every
output (Markdown, stage, reading page) sees the same beats, notes and targets.
"""

from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

READER = (
    "markdown+tex_math_single_backslash-implicit_figures-smart"
    "-markdown_in_html_blocks-tex_math_dollars"
)
REF = re.compile(r"<!--\s*(?:refs?|runs?):\s*(.*?)\s*-->", re.S)
SPOKEN_WORDS_PER_MINUTE = 140


class DeckError(ValueError):
    """The source cannot be read as a talk; the message names the beat."""


@dataclass
class Figure:
    id: str
    src: Path
    alt: str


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
    title: str
    subtitle: str
    minutes: float | None
    beats: list[Beat]


def pandoc(source: str, *args: str) -> str:
    """Quarto bundles Pandoc; every paper build here already depends on it."""
    done = subprocess.run(
        ["quarto", "pandoc", *args], input=source, capture_output=True, text=True
    )
    if done.returncode:
        raise DeckError(f"pandoc failed: {done.stderr.strip()[:400]}")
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


def join_tbd(inlines: list) -> list:
    """Turn `TBD` + `[text]{#id}` into one span of class tbd.

    Pandoc reads `TBD[text]{#id}` as the word TBD followed by a span, and a bare
    `TBD[text]` as plain words, which are left alone.
    """
    out: list = []
    for item in inlines:
        if item["t"] == "Span" and out and out[-1] == {"t": "Str", "c": "TBD"}:
            ident, classes, pairs = item["c"][0]
            out[-1] = {
                "t": "Span",
                "c": [[ident, [*classes, "tbd"], pairs], item["c"][1]],
            }
        else:
            out.append(item)
    return out


def note(blocks: list) -> Note:
    targets: list[str] = []
    for item in walk(blocks):
        if item["t"] == "Span":
            for target in attributes(item)[2].get("at", "").split():
                if target not in targets:
                    targets.append(target)
    return Note(blocks, targets, len(plain(blocks).split()))


def figure(block: dict, base: Path) -> Figure | None:
    if block["t"] != "Para" or [i["t"] for i in block["c"]] != ["Image"]:
        return None
    (ident, _, _), alt, (src, _) = block["c"][0]["c"]
    return Figure(ident, base / src, plain(alt))


def load(path: Path) -> Deck:
    tree = json.loads(pandoc(path.read_text(), "-f", READER, "-t", "json"))
    beats: list[Beat] = []
    for block in tree["blocks"]:
        if block["t"] == "Header":
            level, (ident, classes, _), inlines = block["c"]
            title = plain(inlines)
            down = "down" in classes
            if level > 2 or (level == 2) != down:
                raise DeckError(
                    f"“{title}”: use # for a main beat and ## with .down for a detour"
                )
            if down and not beats:
                raise DeckError(f"“{title}”: a detour needs a main beat before it")
            beats.append(Beat(ident, inlines, title, down))
            continue
        if not beats:
            raise DeckError("content before the first # heading")
        beat = beats[-1]
        comments = [
            c["c"][1] for c in walk(block) if c["t"] in ("RawBlock", "RawInline")
        ]
        beat.refs += [ref for text in comments for ref in REF.findall(text)]
        if block["t"] == "RawBlock":
            continue
        if block["t"] == "BulletList":
            beat.notes += [note(item) for item in block["c"]]
            continue
        if block["t"] in ("Para", "Plain"):
            block = {"t": block["t"], "c": join_tbd(block["c"])}
        shown = figure(block, path.parent)
        beat.stage.append(shown or block)
        if shown:
            beat.names.append(shown.id)
        else:
            beat.names += [
                attributes(item)[0]
                for item in walk(block)
                if item["t"] in ("Span", "Div", "Table") and attributes(item)[0]
            ]
    meta = {k: plain(v) for k, v in tree["meta"].items()}
    try:
        minutes = float(meta["minutes"]) if "minutes" in meta else None
    except ValueError as error:
        raise DeckError(f"minutes: {meta['minutes']!r} is not a number") from error
    return Deck(
        path, meta.get("title", path.stem), meta.get("subtitle", ""), minutes, beats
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
