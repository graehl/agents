"""Report what is wrong with a talk before anyone looks at it."""

from __future__ import annotations

import re
from collections import Counter

from talk_build.deck import (
    CLASSES,
    NAME,
    SPOKEN_WORDS_PER_MINUTE,
    Beat,
    Deck,
    Figure,
    attributes,
    owners,
    plain,
    walk,
)

LONG_NOTE_WORDS = 45
PICTURES = {".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp"}


def svg_ids(figure: Figure) -> set[str]:
    """The parts of a figure that a note can point at."""
    if figure.chart:
        return {*figure.chart.series, *figure.chart.rows}
    svg = figure.svg()
    found = re.findall(r"""<g\b[^>]*?\bid=(["'])(.+?)\1""", svg)
    return {name for _, name in found}


def could_be_written(figure: Figure) -> str:
    """What to write instead of a drawing that only sets words, bars or dots."""
    if figure.chart or figure.by_hand or not figure.is_svg():
        return ""
    svg = figure.svg()
    count = {t: len(re.findall(rf"<{t}\b", svg)) for t in ("text", "rect", "circle")}
    freehand = re.search(r"<(?:image|ellipse|polygon)\b", svg)
    curves = len(re.findall(r'\bd="[^"]*[CcSsQqAa]', svg))
    if freehand or count["text"] < 6 or curves > 2:
        return ""
    if count["circle"] >= 3:
        return "a .chart block (form: dots or lines) or a table with .bars can show these numbers"
    if len(re.findall(r"<(?:path|polyline)\b", svg)) <= 8:
        return "this is a table or a list; write it in Markdown, with .bars for bars"
    return ""


def tbds(beat: Beat) -> list[str]:
    said = [n.blocks for n in beat.notes]
    spans = [
        i for i in walk([beat.title, beat.stage_blocks(), said]) if i["t"] == "Span"
    ]
    return [plain(s["c"][1]) for s in spans if "tbd" in s["c"][0][1]]


def visible(beat: Beat) -> str:
    """Every word the audience can read. A photo's text is unknown, so its alt text stands in."""
    words = [plain(beat.title), plain(beat.stage_blocks())]
    for figure in (item for item in beat.stage if isinstance(item, Figure)):
        if figure.chart or (figure.is_svg() and figure.src.is_file()):
            shown = re.sub(
                r"<(style|defs|desc|title|metadata)\b.*?</\1>",
                "",
                figure.svg(),
                flags=re.S,
            )
            words += re.findall(r">([^<>]+)<", shown)
        else:
            words.append(figure.alt)
    return " ".join(words)


def unseen_percentages(beat: Beat) -> list[tuple[int, str]]:
    """Percentages a note says that its slide does not show, with the note's number."""
    percentage = re.compile(
        # "72 to 82%" and "12.0 and 24.2%" say two.
        r"(?<![\d.])\d+(?:\.\d+)?(?=(?:\s?(?:to|and|against|–\u2060?|-)\s?\d+(?:\.\d+)?)?\s?\\?%)"
    )
    shown = {float(n) for n in re.findall(r"(?<![\d.])\d+(?:\.\d+)?", visible(beat))}
    return [
        (index, number)
        for index, note in enumerate(beat.notes, 1)
        for number in percentage.findall(plain(note.blocks))
        if float(number) not in shown
    ]


def problems(deck: Deck) -> list[dict]:
    found: list[dict] = []

    def report(level: str, beat: Beat, code: str, message: str) -> None:
        found.append(
            {"level": level, "beat": beat.id, "code": code, "message": message}
        )

    names = Counter(n for b in deck.beats for n in [b.id, *b.names])
    for beat in deck.beats:
        for name in {n for n in [beat.id, *beat.names] if names[n] > 1}:
            report("error", beat, "duplicate-id", f"#{name} is used more than once")
        for name in [beat.id, *beat.names]:
            if not NAME.match(name):
                report(
                    "error", beat, "bad-name", f"#{name}: use letters, digits, - and _"
                )
        for image in walk([beat.stage_blocks(), [n.blocks for n in beat.notes]]):
            if image["t"] == "Image":
                source = image["c"][2][0]
                report(
                    "error",
                    beat,
                    "inline-image",
                    f"{source} must be a paragraph of its own",
                )
        for block in walk(beat.stage_blocks()):
            if block["t"] == "CodeBlock" and "chart" in attributes(block)[1]:
                message = (
                    f"chart #{attributes(block)[0]} must not be inside a ::: block"
                )
                report("error", beat, "nested-chart", message)
        figures = [s for s in beat.stage if isinstance(s, Figure)]
        parts: dict[str, set[str]] = {}
        for figure in figures:
            if figure.chart:
                parts[figure.id] = svg_ids(figure)
            elif figure.src.suffix.lower() not in PICTURES:
                report(
                    "error", beat, "figure-type", f"no browser shows {figure.src.name}"
                )
            elif not figure.src.is_file():
                report("error", beat, "missing-figure", f"no file {figure.src}")
            elif figure.is_svg():
                parts[figure.id] = svg_ids(figure)
            if figure.is_svg() and (figure.chart or figure.src.is_file()):
                instead = could_be_written(figure)
                if instead:
                    report(
                        "warning", beat, "drawn-words", f"{figure.src.name}: {instead}"
                    )
            if not figure.alt:
                report("error", beat, "no-alt", f"{figure.src.name} needs alt text")
        targets = {t for n in beat.notes for t in n.targets}
        for target in sorted(targets):
            name, _, piece = target.partition(".")
            if name not in beat.names:
                report("error", beat, "unknown-target", f"nothing here is #{name}")
            elif piece and not NAME.match(piece):
                report(
                    "error",
                    beat,
                    "bad-name",
                    f"{target}: part ids use letters, digits, - and _",
                )
            elif piece and piece not in parts.get(name, set()):
                report(
                    "error", beat, "unknown-part", f"{name} has no part id “{piece}”"
                )
        for table in (b for b in walk(beat.stage_blocks()) if b["t"] == "Table"):
            owned = {name for row in owners(table) for cell in row for name in cell}
            marks = [i for i in walk(table) if i["t"] == "Span"]
            for name, classes, _ in map(attributes, marks):
                if name in targets - owned and {"row", "col"} & set(classes):
                    message = (
                        f"#{name} has no cells of its own to light: a named column has "
                        "every cell under it, so leave one column unnamed"
                    )
                    report("error", beat, "no-cells", message)
        spoken_of = {t.split(".")[0] for t in targets}
        for name in beat.names:
            if name and name not in spoken_of and not beat.is_tbd(name):
                report("warning", beat, "unmentioned", f"no note points at #{name}")
        for figure in figures:
            named = {t.split(".")[1] for t in targets if t.startswith(figure.id + ".")}
            # Parts that notes name stay hidden until named, so the others would lead.
            if not figure.chart:
                continue
            if figure.chart.crowded:
                message = (
                    f"{figure.id}: too many dots to follow in {', '.join(figure.chart.crowded)}; "
                    "split the slide, or write a table with the best value marked"
                )
                report("warning", beat, "crowded-chart", message)
            if named:
                # A row that is named shows its series with it.
                by_row = not named & figure.chart.series
                rest = figure.chart.rows if by_row else svg_ids(figure)
                for part in sorted(rest - named):
                    message = (
                        f"no note points at {figure.id}.{part}, so it shows "
                        "before the parts notes name"
                    )
                    report("warning", beat, "unmentioned", message)
        if not beat.stage:
            message = "the slide is blank: bullets are only spoken, so show something"
            report("warning", beat, "empty-slide", message)
        for item in walk([beat.stage_blocks(), [n.blocks for n in beat.notes]]):
            if item["t"] in ("Span", "Div"):
                for name in set(attributes(item)[1]) - CLASSES:
                    report("warning", beat, "unknown-class", f".{name} has no look")
        if not beat.notes:
            report("error", beat, "no-notes", "nothing is said on this beat")
        for index, note in enumerate(beat.notes, 1):
            if note.words > LONG_NOTE_WORDS:
                report(
                    "warning", beat, "long-note", f"note {index}: {note.words} words"
                )
        for index, number in unseen_percentages(beat):
            message = f"note {index} says {number}%, which is not on the slide"
            report("warning", beat, "unseen-number", message)
        if not beat.refs:
            report("warning", beat, "no-ref", "no <!-- ref: ... --> names its evidence")
        for text in tbds(beat):
            report("tbd", beat, "tbd", text)
    return found


def spoken_minutes(deck: Deck) -> float:
    words = sum(n.words for b in deck.beats if not b.down for n in b.notes)
    return words / SPOKEN_WORDS_PER_MINUTE
