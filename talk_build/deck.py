"""Parse talk.md into beats, and compute what is lit at each click.

Pandoc does all Markdown parsing. This module only reads its JSON tree, so every
output (Markdown, stage, reading page) sees the same beats, notes and targets.
"""

from __future__ import annotations

import json
import re
import subprocess
import urllib.parse
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

from talk_build import chart, diagram, diff, evidence, typography
from talk_build.motion import SCENE, Motion, MotionError, scene

READER = (
    "markdown+tex_math_single_backslash-implicit_figures-smart"
    "-markdown_in_html_blocks-tex_math_dollars"
)
REF = re.compile(r"<!--\s*(?:refs?|runs?)\s*:\s*(.*?)\s*-->", re.S)
SPOKEN_WORDS_PER_MINUTE = 140
SPEAKING_SHARE = 0.7  # of a slot; the rest is pauses and looking at the picture
AHEAD = {"blur", "dim"}  # how what is still to be said looks, where the author says
PRIORITIES = {"1": 1, "2": 2, "3": 3}  # always said, can be cut, is cut first
# A target becomes an HTML id, a CSS selector and a script string, and "." splits
# a figure from its part, so names keep to characters that are safe in all four.
NAME = re.compile(r"[A-Za-z][A-Za-z0-9_-]*\Z")
LOOKS = {"quiet", "outline", "mark", "big", "unit", "sub", "label", "card", "columns", "surprising"}
LOOKS |= {"compare", "own-scales", "estimated", "d2", "diff", "magic-move"}
TABLE_MARKS = {"row", "col", "bars", "apart"}
OLD_LOOKS = {"card-muted"} | {
    f"{kind}-{name}"
    for kind in ("tone", "accent")
    for name in (*chart.ROLES, "shrink", "log", "back", "muted")
}
CLASSES = {*chart.ROLES, *LOOKS, *TABLE_MARKS, *OLD_LOOKS, "tbd"}


def dom_id(target: str) -> str:
    """The page id of a target; the first part keeps it clear of the beats' ids."""
    return "t-" + target.replace(".", "--").replace(":", "---")


class DeckError(ValueError):
    """The source cannot be read as a talk; the message names the beat."""


@dataclass
class Figure:
    id: str
    src: Path
    alt: str
    chart: chart.Chart | None = None  # drawn here, from its numbers
    by_hand: bool = False  # the author says this has to be a drawing
    label: str = ""  # the line above it among pictures to compare
    drawn: str = ""  # a scene in its last state
    motion: Motion | None = None
    source: str = ""  # raw YAML/D2 source for `# ref:` harvesting

    def is_svg(self) -> bool:
        return bool(self.chart or self.drawn) or self.src.suffix.lower() == ".svg"

    def svg(self) -> str:
        return self.chart.svg if self.chart else self.drawn or self.src.read_text()

    def parts(self) -> set[str]:
        """The ids inside it that a note can point at."""
        if self.chart:
            return {*self.chart.series, *self.chart.rows, *self.chart.annotations}
        if not self.is_svg() or not (self.drawn or self.src.is_file()):
            return set()
        found = re.findall(r"""<g\b[^>]*?\bid=(["'])(.+?)\1""", self.svg())
        return {name for _, name in found}


@dataclass
class Compare:
    """Two or three pictures side by side, because the point is the difference."""

    id: str
    figures: list[Figure]
    own_scales: bool


@dataclass
class Note:
    """One spoken bullet, which is one click."""

    blocks: list
    targets: list[str]
    words: int
    moves: list[str] = field(default_factory=list)  # states it moves pictures to


@dataclass
class Beat:
    id: str
    title: list
    title_text: str
    down: bool
    priority: int | None = 1  # None for a detail that is outside the planned talk
    label: str = ""  # optional short chip label for detour navigation
    stage: list = field(default_factory=list)  # Figure, Compare or a Pandoc block
    notes: list[Note] = field(default_factory=list)
    refs: list[str] = field(default_factory=list)
    names: list[str] = field(default_factory=list)  # ids on stage, in order
    # Names on stage, and "" for the whole slide, with a word of AHEAD.
    ahead: dict[str, str] = field(default_factory=dict)
    comes_from: dict[str, str] = field(default_factory=dict)  # likewise, of from=

    def stage_blocks(self) -> list:
        return [
            i
            for i in self.stage
            if not isinstance(i, (Figure, Compare, diff.DiffBlock))
        ]

    def diffs(self) -> list[diff.DiffBlock]:
        return [i for i in self.stage if isinstance(i, diff.DiffBlock)]

    def figures(self) -> list[Figure]:
        out: list[Figure] = []
        for item in self.stage:
            if isinstance(item, Compare):
                out += item.figures
            elif isinstance(item, Figure):
                out.append(item)
        return out

    def targets(self) -> set[str]:
        return {target for note in self.notes for target in note.targets}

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
    evidence: tuple[evidence.Entry, ...] = ()
    typography: typography.Typography | None = None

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


def take_refs(node, refs: list[str], where: str, in_table_head: bool = False):
    """Collect evidence references, and return the tree without any trace of them.

    References name local paths, so they must not reach a built page. Markup that
    no output can show is refused here, because dropping it would go unnoticed.
    """
    if isinstance(node, list):
        kept = (take_refs(item, refs, where, in_table_head) for item in node)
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
        is_bar_head = in_table_head and kind == "Span" and "bars" in held[1]
        if not is_bar_head:
            refs += [value for key, value in held[2] if key == "ref"]
            held[2] = [[k, v] for k, v in held[2] if k != "ref"]
    if kind == "Table":
        parts = list(node["c"])
        out_parts = []
        for idx, val in enumerate(parts):
            out_parts.append(take_refs(val, refs, where, in_table_head=(idx == 3)))
        return {"t": "Table", "c": out_parts}
    return {
        key: take_refs(value, refs, where, in_table_head) for key, value in node.items()
    }


def note(blocks: list) -> Note:
    targets: list[str] = []
    moves: list[str] = []
    for item in walk(blocks):
        if item["t"] == "Span":
            given = attributes(item)[2]
            targets += given.get("at", "").split()
            moves += given.get("to", "").split()
    words = len(plain(blocks).split())
    return Note(blocks, list(dict.fromkeys(targets)), words, moves)


def is_chart(block: dict) -> bool:
    return block["t"] == "CodeBlock" and "chart" in block["c"][0][1]


def is_d2(block: dict) -> bool:
    return block["t"] == "CodeBlock" and "d2" in block["c"][0][1]


def d2_figure(block: dict, base: Path, where: str) -> Figure:
    ident, classes, pairs = attributes(block)
    layout = pairs.get("layout", "dagre")
    sketch = "sketch" in classes or pairs.get("sketch") == "true"
    alt = pairs.get("alt", "")
    try:
        svg, motion, _ = diagram.compile_d2(
            block["c"][1], layout=layout, sketch=sketch, cwd=base
        )
    except diagram.DiagramError as error:
        raise DeckError(f"“{where}”: d2 #{ident}: {error}") from error
    return Figure(
        ident,
        base / f"d2 #{ident}",
        alt,
        by_hand=True,
        drawn=svg,
        motion=motion,
    )


def diff_block(block: dict, where: str) -> diff.DiffBlock | None:
    if block["t"] != "Div":
        return None
    ident, classes, _ = attributes(block)
    if "diff" in classes:
        entries: list[tuple[str, str, str, str]] = []
        for idx, child in enumerate(block["c"][1]):
            if child["t"] == "Div":
                cid, ccls, _ = attributes(child)
                role = next((c for c in ccls if c in chart.ROLES), "")
                raw = plain(child["c"][1]).strip()
                label = ""
                inlines = (
                    child["c"][1][0]["c"]
                    if child["c"][1] and child["c"][1][0]["t"] in ("Para", "Plain")
                    else []
                )
                if inlines and inlines[0]["t"] in ("Strong", "Span"):
                    label = plain(inlines[0]).strip()
                    raw = plain(inlines[1:]).strip()
                entries.append((cid or f"v{idx + 1}", label, role, raw))
            elif child["t"] in ("Para", "Plain"):
                inlines = child["c"]
                cid, label, role = f"v{idx + 1}", "", ""
                if inlines and inlines[0]["t"] == "Span":
                    sid, scls, _ = attributes(inlines[0])
                    if "label" in scls or sid:
                        cid = sid or cid
                        role = next((c for c in scls if c in chart.ROLES), "")
                        label = plain(inlines[0]).strip()
                        inlines = inlines[1:]
                elif inlines and inlines[0]["t"] == "Strong":
                    label = plain(inlines[0]).strip()
                    inlines = inlines[1:]
                entries.append((cid, label, role, plain(inlines).strip()))
        try:
            return diff.render_text_diff(ident, entries, contrast="contrast" in classes)
        except diff.DiffError as error:
            raise DeckError(f"“{where}”: diff #{ident}: {error}") from error
    if "magic-move" in classes:
        if not ident:
            raise DeckError(
                f"“{where}”: .magic-move needs an id (e.g. {{#code .magic-move}})"
            )
        steps: list[tuple[str, str]] = []
        for idx, child in enumerate(block["c"][1]):
            if child["t"] != "CodeBlock":
                continue
            cid, _, _ = attributes(child)
            steps.append((cid or f"step{idx + 1}", child["c"][1]))
        try:
            return diff.render_magic_move(ident, steps)
        except diff.DiffError as error:
            raise DeckError(f"“{where}”: magic-move #{ident}: {error}") from error
    return None


def charts(
    blocks: list[dict], base: Path, where: str, own_scales=False, panels=0
) -> list[Figure]:
    """The charts of these blocks, drawn to stand together."""
    names = [block["c"][0][0] for block in blocks]
    sources = [block["c"][1] for block in blocks]
    try:
        if panels:
            drawn = chart.draw_together(sources, own_scales, panels)
        else:
            drawn = [chart.draw(source) for source in sources]
    except chart.ChartError as error:
        said = ", ".join(f"#{name}" for name in names)
        raise DeckError(f"“{where}”: chart {said}: {error}") from error
    return [
        Figure(
            name,
            base / f"chart #{name}",
            made.alt,
            made,
            motion=made.motion,
            source=src_text,
        )
        for name, made, src_text in zip(names, drawn, sources, strict=True)
    ]


def figure(block: dict, base: Path, where: str) -> Figure | None:
    if is_chart(block):
        return charts([block], base, where)[0]
    if is_d2(block):
        return d2_figure(block, base, where)
    if block["t"] != "Para" or [i["t"] for i in block["c"]] != ["Image"]:
        return None
    (ident, classes, pairs), alt, (src, label) = block["c"][0]["c"]
    src = base / urllib.parse.unquote(src)
    made = Figure(ident, src, plain(alt), by_hand="by-hand" in classes, label=label)
    if src.name.endswith(SCENE) and src.is_file():
        made.by_hand = True
        try:
            made.drawn, made.motion = scene(src)
        except MotionError as error:
            raise DeckError(f"“{where}”: scene {src.name}: {error}") from error
    elif src.suffix.lower() == diagram.D2_EXT and src.is_file():
        made.by_hand = True
        try:
            made.drawn, made.motion, _ = diagram.compile_d2(
                src.read_text(),
                layout=dict(pairs).get("layout", "dagre"),
                sketch="sketch" in classes,
                cwd=src.parent,
            )
        except diagram.DiagramError as error:
            raise DeckError(f"“{where}”: d2 {src.name}: {error}") from error
    return made


def compare(block: dict, base: Path, where: str) -> Compare | None:
    if block["t"] != "Div" or "compare" not in attributes(block)[1]:
        return None
    ident, classes, _ = attributes(block)
    inside = block["c"][1]
    drawn = [b for b in inside if is_chart(b)]
    own = "own-scales" in classes
    made = iter(charts(drawn, base, where, own, len(inside)) if drawn else [])
    figures = [next(made) if is_chart(b) else figure(b, base, where) for b in inside]
    if None in figures or not 2 <= len(figures) <= 3:
        raise DeckError(f"“{where}”: .compare holds two or three charts or images")
    return Compare(ident, figures, own)


def everywhere(beat: Beat) -> None:
    """`*.x` is part x of every picture that has one."""
    held = {figure.id: figure.parts() for figure in beat.figures() if figure.id}
    for note in beat.notes:
        targets: list[str] = []
        for target in note.targets:
            name = target.removeprefix("*.")
            found = [f"{i}.{name}" for i, parts in held.items() if name in parts]
            targets += found if name != target and found else [target]
        note.targets = list(dict.fromkeys(targets))
    # Where rows are shown one by one, a cell that is named brings its row with it.
    named = beat.targets()
    for table in (i for i in walk(beat.stage_blocks()) if i["t"] == "Table"):
        rows = {name for row in owners(table, named) for cell in row for name in cell}
        if lit_columns(table, named) or not rows & named:
            continue
        for note in beat.notes:
            for target in list(note.targets):
                row = target.partition(":")[0]
                if cell_at(table, target) and row not in note.targets:
                    note.targets.append(row)


def said_of(node: dict, key: str, where: str) -> dict[str, str]:
    """The value of this attribute for each name in a piece of the document that has it."""
    found = {}
    for item in walk(node):
        if item["t"] not in ATTRIBUTED:
            continue
        name, _, pairs = item["c"][ATTRIBUTED[item["t"]]]
        value = dict(pairs).get(key)
        if value is None:
            continue
        if key == "ahead" and value not in AHEAD:
            raise DeckError(f"“{where}”: ahead={value}: say blur or dim")
        if not name:
            raise DeckError(f"“{where}”: {key}={value} needs an id beside it")
        found["" if item["t"] == "Header" else name] = value
    return found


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
            kv = dict(pairs)
            given = kv.get("priority")
            if given is not None and given not in PRIORITIES:
                raise DeckError(f"“{title}”: priority={given} is not 1, 2 or 3")
            priority = PRIORITIES[given] if given else None if down else 1
            label = (kv.get("label") or "").strip()
            beats.append(
                Beat(ident, inlines, title, down, priority, label=label, refs=refs)
            )
            beats[-1].ahead = said_of(block, "ahead", title)
            beats[-1].comes_from = said_of(block, "from", title)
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
        beat.ahead |= said_of(block, "ahead", beat.title_text)
        beat.comes_from |= said_of(block, "from", beat.title_text)
        side = compare(block, path.parent, beat.title_text)
        shown = (
            side
            or figure(block, path.parent, beat.title_text)
            or diff_block(block, beat.title_text)
        )
        beat.stage.append(shown or block)
        if shown:
            made = [side, *side.figures] if side else [shown]
            beat.names += [item.id for item in made if item.id]
        else:
            beat.names += [
                attributes(item)[0]
                for item in walk(block)
                if item["t"] in ("Span", "Div", "Table") and attributes(item)[0]
            ]
    if not beats:
        raise DeckError("no # heading, so there are no beats")
    for beat in beats:
        everywhere(beat)
        if any(figure.motion and not figure.id for figure in beat.figures()):
            raise DeckError(f"“{beat.title_text}”: a picture that moves needs an id")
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
    try:
        ev_entries = evidence.collect(path, beats)
    except evidence.EvidenceError as error:
        raise DeckError(str(error)) from error
    has_style = "style" in tree["meta"]
    has_typo = "typography" in tree["meta"]
    if has_style and has_typo:
        raise DeckError("frontmatter: use either style: or typography:, not both")
    typo = (
        _frontmatter_typography(text, path.parent) if (has_style or has_typo) else None
    )
    return Deck(
        path,
        text,
        meta.get("title", path.stem),
        meta.get("subtitle", ""),
        minutes,
        beats,
        ev_entries,
        typo,
    )


def _frontmatter_typography(text: str, base_dir: Path) -> typography.Typography | None:
    """Parse optional `style:` (or `typography:` alias) from leading frontmatter."""
    m = re.match(r"\A\s*---\s*\n(.*?)\n(?:---|\.\.\.)\s*(?:\n|\Z)", text, re.S)
    if not m:
        raise DeckError("frontmatter style: could not locate YAML frontmatter block")
    try:
        import yaml

        fm = yaml.safe_load(m.group(1))
    except Exception as error:
        raise DeckError(f"frontmatter style: {error}") from error
    if not isinstance(fm, dict):
        return None
    raw = fm.get("style") if fm.get("style") is not None else fm.get("typography")
    if raw is None:
        return None
    try:
        return typography.load(raw, base_dir=base_dir)
    except typography.TypographyError as error:
        raise DeckError(str(error)) from error


def marked(cells: list, name: str) -> Iterator[tuple[int, dict]]:
    """The (column, span) of every span of this class in a row's cells."""
    for column, cell in enumerate(cells):
        for item in walk(cell[4]):
            if item["t"] == "Span" and name in attributes(item)[1]:
                yield column, item


def body_rows(table: dict) -> list:
    return [row for body in table["c"][4] for row in body[3]]


def cell_at(table: dict, target: str) -> tuple[int, int] | None:
    """The body row and column of `row:column`, by the names the table gives them."""
    row_name, _, column_name = target.partition(":")
    columns = [
        column
        for row in table["c"][3][1]
        for column, span in marked(row[1], "col")
        if attributes(span)[0] == column_name
    ]
    rows = [
        index
        for index, row in enumerate(body_rows(table))
        if any(attributes(span)[0] == row_name for _, span in marked(row[1], "row"))
    ]
    if not rows or not columns or columns[0] >= len(body_rows(table)[rows[0]][1]):
        return None
    return rows[0], columns[0]


def cells_named(table: dict, targets: Iterable[str]) -> dict[tuple[int, int], str]:
    """The cells that notes point at one by one."""
    found = {cell_at(table, target): target for target in targets if ":" in target}
    return {cell: target for cell, target in found.items() if cell}


def lit_columns(table: dict, targets: set[str]) -> dict[int, list[str]]:
    """The columns that light as one, with their names.

    A column named only to point at one of its cells leaves its cells to their rows.
    """
    for_cells = {t.partition(":")[2] for t in targets if ":" in t} - targets
    found: dict[int, list[str]] = {}
    for row in table["c"][3][1]:
        for column, span in marked(row[1], "col"):
            name = attributes(span)[0]
            if name not in for_cells:
                found[column] = [name] if name else []
    return found


def owners(table: dict, targets: set[str]) -> list[list[list[str]]]:
    """For each body row and column, the names of the row and columns the cell is part of.

    A named column has the cells under its head. A row has its other cells; where a
    table names both, the row's own name belongs to neither and stays readable.
    """
    columns = lit_columns(table, targets)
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
    targets = beat.targets()

    def visit(node, outer: list[str]) -> None:
        if isinstance(node, list):
            for item in node:
                visit(item, outer)
        elif isinstance(node, dict):
            if node.get("t") == "Table":
                name = attributes(node)[0]
                outer = [*outer, name] if name else outer
                visit(node["c"][3][1], outer)
                owned = owners(node, targets)
                for row, names in zip(body_rows(node), owned, strict=True):
                    for cell, own in zip(row[1], names, strict=True):
                        visit(cell, [*outer, *own])
                # A cell is inside its row's element, but only beside its column's others.
                whole = not lit_columns(node, targets)
                for (row, column), target in cells_named(node, targets).items():
                    found[target] = [*outer, *(owned[row][column] if whole else [])]
                return
            if node.get("t") in ("Span", "Div"):
                name = attributes(node)[0]
                if name:
                    found[name] = [n for n in outer if n != name]
                    outer = [*found[name], name]
            visit(node.get("c"), outer)

    visit(beat.stage_blocks(), [])
    sides = [i for i in beat.stage if isinstance(i, Compare) and i.id]
    beside = {figure.id: [side.id] for side in sides for figure in side.figures}
    found |= beside
    for target in {t for t in targets if "." in t}:
        name = target.split(".")[0]
        found[target] = [name, *beside.get(name, [])]
    return found


def arrivals(beat: Beat) -> dict[str, str]:
    """For each row that comes from an earlier one, that one: it starts as its copy.

    `from=previous` pairs the rows of a note with those of the note before, in order,
    or all with its last one where the numbers of rows differ.
    """
    return {row: source for row, source in sources(beat).items() if source}


def sources(beat: Beat) -> dict[str, str | None]:
    """The rows of arrivals, and with None those beside them that a note about the whole
    picture puts on show, so that they can no longer arrive. Until then they wait, too.
    """
    if not beat.comes_from:
        return {}
    targets, holders = beat.targets(), around(beat)
    rows: dict[str, str] = {}  # each row with the picture or table it is in
    for picture in beat.figures():
        if picture.chart and not picture.motion:
            names = picture.chart.rows - {picture.chart.reference}
            rows |= {f"{picture.id}.{name}": picture.id for name in names}
    for number, table in enumerate(
        i for i in walk(beat.stage_blocks()) if i["t"] == "Table"
    ):
        if not lit_columns(table, targets):
            owned = owners(table, targets)
            rows |= {name: f"table {number}" for row in owned for name in row[0]}
    found: dict[str, str | None] = {}
    last: dict[str, list[str]] = {}  # the rows of the note before, in each picture
    named: set[str] = set()
    whole: set[str] = set()  # rows shown already, as all of their picture was named
    for note in beat.notes:
        new: dict[str, list[str]] = {}
        for target in note.targets:
            if target in rows and target not in named:
                new.setdefault(rows[target], []).append(target)
        whole |= {t for t in rows if set(holders.get(t, [])) & set(note.targets)}
        for place, group in new.items():
            before = last.get(place, [])
            for index, target in enumerate(group):
                around_it = [target, *holders.get(target, []), ""]
                says = [beat.comes_from[n] for n in around_it if n in beat.comes_from]
                if says and target in whole:
                    found[target] = None
                elif says and says[0] != "previous":
                    if says[0] in named and rows[says[0]] == place:
                        found[target] = says[0]
                elif says and before:
                    paired = len(before) == len(group)
                    found[target] = before[index if paired else -1]
        named |= {target for group in new.values() for target in group}
        last |= new
    arriving = {rows[target] for target, source in found.items() if source}
    return {t: source for t, source in found.items() if rows[t] in arriving}


def poses(beat: Beat) -> list[dict[str, int]]:
    """For arrival and then each note, the state every picture that moves is in."""
    moving = {f.id: f.motion.states for f in beat.figures() if f.motion}
    moving |= {d.id: d.states for d in beat.diffs() if d.states and d.id}
    now = dict.fromkeys(moving, 0)
    out = [dict(now)]
    for note in beat.notes:
        for move in note.moves:
            only, _, state = move.rpartition(".")
            for name, states in moving.items():
                if only in ("", name) and state in states:
                    now[name] = states.index(state)
        out.append(dict(now))
    return out


def lighting(beat: Beat) -> list[dict[str, str]]:
    """For arrival and then each note, the state of every target the beat names.

    A state is computed from the notes so far, never from the previous state, so
    jumping to a click gives the same picture as stepping there. A target lights
    all that is inside it. What holds other targets is hidden only until it or one
    of them is named, and not at all when a part is named first: its axes and
    headings are then there to be read from the start. A single cell gets an outline
    while it is named, and otherwise has the light of its row or column.

    A picture is taken in as one thing. All of the one that the first note is about
    is there from the start, so that the audience can begin to read it, and another
    one is hidden until a note first points into it. `ahead=` on a slide or on one
    thing decides otherwise: blur hides each part until its note, dim hides none.
    """
    holders = around(beat)
    named = list(dict.fromkeys(t for n in beat.notes for t in n.targets))
    lit = [target for target in named if ":" not in target]
    within_picture = {figure.id: {figure.id} for figure in beat.figures()}
    for side in beat.stage:
        if isinstance(side, Compare):
            within_picture[side.id] = {figure.id for figure in side.figures}

    def pictures(targets: Iterable[str]) -> set[str]:
        parts = (within_picture.get(t.split(".")[0], set()) for t in targets)
        return set().union(*parts)

    waiting = sources(beat)
    opening = pictures(next((n.targets for n in beat.notes if n.targets), []))
    cells = [t for t in named if ":" in t]

    def with_cells(lights: dict[str, str], now: Note | None) -> dict[str, str]:
        """The cells come last: they are also part of a row or column, and overrule it."""
        for cell in cells:
            lights[cell] = "marked" if now and cell in now.targets else "unmarked"
        return lights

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
        named_here = [target, *holders.get(target, []), ""]
        look = next((beat.ahead[n] for n in named_here if n in beat.ahead), None)
        if target in waiting:  # it cannot come from anywhere if it is there already
            return "future"
        if look == "dim":
            return "past" if now else "current"
        if look is None and (drawn := pictures([target])):
            reached = opening.union(*(pictures(note.targets) for note in seen))
            shown = "past" if now else "current"
            return shown if drawn & reached else "future"
        return "current" if part_first(target) else "future"

    states = [with_cells({t: state(t, None, []) for t in lit}, None)]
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
        states.append(with_cells(lights, now))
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
