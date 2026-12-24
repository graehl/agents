"""Report what is wrong with a talk before anyone looks at it."""

from __future__ import annotations

import re
from collections import Counter

from talk_build.deck import (
    NAME,
    SPOKEN_WORDS_PER_MINUTE,
    Beat,
    Deck,
    Figure,
    plain,
    walk,
)

LONG_NOTE_WORDS = 45
PICTURES = {".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp"}


def svg_ids(figure: Figure) -> set[str]:
    return set(re.findall(r'<g\b[^>]*?\bid="([^"]+)"', figure.svg()))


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
        if figure.drawn or (figure.is_svg() and figure.src.is_file()):
            words += re.findall(r">([^<>]+)<", figure.svg())
        else:
            words.append(figure.alt)
    return " ".join(words)


def unseen_percentages(beat: Beat) -> list[tuple[int, str]]:
    """Percentages a note says that its slide does not show, with the note's number."""
    percentage = re.compile(r"(?<![\d.])\d+(?:\.\d+)?(?=\s?%)")
    shown = set(re.findall(r"(?<![\d.])\d+(?:\.\d+)?", visible(beat)))
    return [
        (index, number)
        for index, note in enumerate(beat.notes, 1)
        for number in percentage.findall(plain(note.blocks))
        if number not in shown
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
        figures = {s.id or str(s.src): s for s in beat.stage if isinstance(s, Figure)}
        parts: dict[str, set[str]] = {}
        for figure in figures.values():
            if figure.drawn:
                parts[figure.id] = svg_ids(figure)
            elif figure.src.suffix.lower() not in PICTURES:
                report(
                    "error", beat, "figure-type", f"no browser shows {figure.src.name}"
                )
            elif not figure.src.is_file():
                report("error", beat, "missing-figure", f"no file {figure.src}")
            elif figure.is_svg():
                parts[figure.id] = svg_ids(figure)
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
        spoken_of = {t.split(".")[0] for t in targets}
        for name in beat.names:
            if name and name not in spoken_of and not beat.is_tbd(name):
                report("warning", beat, "unmentioned", f"no note points at #{name}")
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
