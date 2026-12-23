"""Report what is wrong with a talk before anyone looks at it."""

from __future__ import annotations

import re
from collections import Counter

from talk_build.deck import SPOKEN_WORDS_PER_MINUTE, Beat, Deck, Figure, plain, walk

LONG_NOTE_WORDS = 45


def svg_ids(figure: Figure) -> set[str]:
    return set(re.findall(r'<g\b[^>]*?\bid="([^"]+)"', figure.src.read_text()))


def tbds(beat: Beat) -> list[str]:
    spans = [i for i in walk(beat.stage_blocks()) if i["t"] == "Span"]
    return [plain(s["c"][1]) for s in spans if "tbd" in s["c"][0][1]]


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
        figures = {s.id: s for s in beat.stage if isinstance(s, Figure)}
        parts: dict[str, set[str]] = {}
        for figure in figures.values():
            if not figure.src.is_file():
                report("error", beat, "missing-figure", f"no file {figure.src}")
            elif figure.src.suffix == ".svg":
                parts[figure.id] = svg_ids(figure)
            if not figure.alt:
                report("error", beat, "no-alt", f"{figure.src.name} needs alt text")
        targets = {t for n in beat.notes for t in n.targets}
        for target in sorted(targets):
            name, _, piece = target.partition(".")
            if name not in beat.names:
                report("error", beat, "unknown-target", f"nothing here is #{name}")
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
        if not beat.refs:
            report("warning", beat, "no-ref", "no <!-- ref: ... --> names its evidence")
        for text in tbds(beat):
            report("tbd", beat, "tbd", text)
    return found


def spoken_minutes(deck: Deck) -> float:
    words = sum(n.words for b in deck.beats if not b.down for n in b.notes)
    return words / SPOKEN_WORDS_PER_MINUTE
