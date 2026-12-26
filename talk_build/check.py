"""Report what is wrong with a talk before anyone looks at it."""

from __future__ import annotations

import re
from collections import Counter

from talk_build.deck import (
    CLASSES,
    NAME,
    Beat,
    Compare,
    Deck,
    DeckError,
    Figure,
    around,
    arrivals,
    attributes,
    body_rows,
    cell_at,
    lighting,
    marked,
    owners,
    plain,
    poses,
    walk,
)
from talk_build.motion import SCENE, words
from talk_build.table import dress, main_words

LONG_NOTE_WORDS = 45
MOVING = 10  # generous motion allowance; warn only when motion loses focus
PICTURES = {".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp"}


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


def visible(beat: Beat, states: list[dict[str, int]] = ()) -> str:
    """Every word the audience can read while its pictures are in these states.

    A photo's text is unknown, so its alt text stands in.
    """
    out = [plain(beat.title), plain(beat.stage_blocks())]
    for node in walk(beat.stage_blocks()):
        if node.get("t") == "Span":
            _, cls, kvs = attributes(node)
            if "bars" in cls and "ref" in kvs:
                out.append(kvs["ref"])
    for d in beat.diffs():
        out.append(d.plain_text)
    for figure in beat.figures():
        out.append(figure.label)
        if figure.motion:
            for state in states:
                out += words(figure.svg(), figure.motion, state[figure.id])
        elif figure.chart or (figure.is_svg() and figure.src.is_file()):
            shown = re.sub(
                r"<(style|defs|desc|title|metadata)\b.*?</\1>",
                "",
                figure.svg(),
                flags=re.S,
            )
            out += re.findall(r">([^<>]+)<", shown)
        else:
            out.append(figure.alt)
    return " ".join(out)


BYTE_GLOSS = re.compile(
    r"\b(?:GB|MB)\s*\((?:binary|1024\^?[23]|=\s*GiB|=\s*MiB|GiB|MiB)[^)]*\)|"
    r"\b(?:GB|MB)\s*=\s*(?:GiB|MiB)\b",
    re.IGNORECASE,
)
BYTE_UNIT = re.compile(r"(?<![A-Za-z])(GB|GiB|MB|MiB)\b")
BARE_KM = re.compile(r"(?<![$€£\w.])(\d+(?:\.\d+)?[kM])(?![A-Za-z0-9_])")
PRIMARY_DECIMAL = re.compile(
    r"^[~≈±≤≥+−-]?\s*\d[\d,]*\.(\d+)\s*(%|×|ms|s|GB|GiB|MB|MiB|KB|B|M|k|pts?|pp)?$"
)


def _sig_figs(num_text: str) -> int:
    digits = re.sub(r"[^0-9]", "", num_text).lstrip("0")
    return len(digits) or 1


def _sub_text_without_code(inlines: list) -> str:
    parts: list[str] = []
    for item in walk(inlines):
        t = item.get("t")
        if t == "Str":
            parts.append(item["c"])
        elif t in ("Space", "SoftBreak", "LineBreak"):
            parts.append(" ")
    return "".join(parts)


def bare_sub_counts(beat: Beat) -> list[str]:
    """Return bare k/M tokens inside `.sub` spans that lack a following unit/noun."""
    found: list[str] = []
    for node in walk(beat.stage_blocks()):
        if node.get("t") != "Span" or "sub" not in attributes(node)[1]:
            continue
        text = _sub_text_without_code(node["c"][1])
        for m in BARE_KM.finditer(text):
            before = text[: m.start()]
            after = text[m.end() :]
            # Skip currency ("US$ 1.5k", "€ 5k") or unit-before-count ("steps: 1.5k", "N = 1.5k")
            if re.search(r"(?:[$€£]|:\s*|N\s*=\s*)\s*$", before):
                continue
            # Skip non-final bound of a range/list ("5k–20k pairs", "1.5k, 3k and 6k steps", "1.5k → 3k steps")
            if re.match(r"\s*(?:[-–—/→,]|and\b)\s*\d+(?:\.\d+)?[kM]\b", after):
                continue
            # Allow hyphenated noun ("1.5k-step warmup"), multiplier ("2k× fewer"), or following unit word
            rest = after.lstrip("+×")
            if re.match(r"(?:-[A-Za-z]|\s+[A-Za-zµ%])", rest):
                continue
            found.append(m.group(1))
    return found


def inconsistent_table_decimals(table: dict) -> list[tuple[str, list[str]]]:
    """Return (col_name, examples) for table columns mixing decimal counts in one regime."""
    head_rows = table["c"][3][1]
    headers: list[str] = []
    if head_rows:
        headers = [
            main_words(cell) or f"col {i + 1}"
            for i, cell in enumerate(head_rows[-1][1])
        ]
    rows = body_rows(table)
    # Skip tables with merged body cells (colspan/rowspan > 1) where column indices shift
    if any(cell[2] != 1 or cell[3] != 1 for row in rows for cell in row[1]):
        return []
    # Split by `.apart` so mid-table regime switches are checked independently.
    segments: list[list] = []
    for row in rows:
        is_apart = any(True for _ in marked(row[1], "apart"))
        if not segments or is_apart:
            segments.append([])
        segments[-1].append(row)

    issues: list[tuple[str, list[str]]] = []
    seen_cols: set[tuple[int, str]] = set()
    for seg in segments:
        by_col_unit: dict[tuple[int, str], list[tuple[int, int, str]]] = {}
        for row in seg:
            for col_i, cell in enumerate(row[1]):
                txt = main_words(cell)
                # Strip trailing parentheticals (e.g. "(p = 0.37)", "(CI incl. 0)")
                txt = re.sub(r"\s*\([^)]*\)\s*$", "", txt).strip()
                m = PRIMARY_DECIMAL.match(txt)
                if not m:
                    continue
                unit = m.group(2) or ""
                by_col_unit.setdefault((col_i, unit), []).append(
                    (len(m.group(1)), _sig_figs(txt), txt)
                )
        for (col_i, unit), items in by_col_unit.items():
            counts = {c for c, _, _ in items}
            sfigs = {sf for _, sf, _ in items}
            # Allow matching significant figures (e.g. 16.4% beside 6.82% = 3 sig figs)
            if (
                len(items) >= 2
                and len(counts) > 1
                and len(sfigs) > 1
                and (col_i, unit) not in seen_cols
            ):
                seen_cols.add((col_i, unit))
                col_name = (
                    headers[col_i] if col_i < len(headers) else f"col {col_i + 1}"
                )
                ex_by_c: dict[int, str] = {}
                for c, _, raw in items:
                    ex_by_c.setdefault(c, raw)
                issues.append((col_name, [ex_by_c[c] for c in sorted(ex_by_c)]))
    return issues


def mixed_byte_units(deck: Deck) -> list[tuple[Beat, str, str]]:
    """Return (beat, si_unit, iec_unit) when a deck mixes GB+GiB or MB+MiB."""
    seen: dict[str, Beat] = {}
    for beat in deck.beats:
        chunks = [
            visible(beat),
            *(plain(n.blocks) for n in beat.notes),
        ]
        cleaned = BYTE_GLOSS.sub("", " ".join(chunks))
        for unit in BYTE_UNIT.findall(cleaned):
            seen.setdefault(unit, beat)
    found: list[tuple[Beat, str, str]] = []
    for si, iec in (("GB", "GiB"), ("MB", "MiB")):
        if si in seen and iec in seen:
            found.append((seen[iec], si, iec))
    return found


def unseen_percentages(beat: Beat) -> list[tuple[int, str]]:
    """Percentages a note says that its slide does not show, with the note's number."""
    percentage = re.compile(
        # "72 to 82%" and "12.0 and 24.2%" say two.
        r"(?<![\d.])\d+(?:\.\d+)?(?=(?:\s?(?:to|and|against|–\u2060?|-)\s?\d+(?:\.\d+)?)?\s?\\?%)"
    )
    found, places = [], poses(beat)
    for index, note in enumerate(beat.notes, 1):
        # A note can say what the picture moves from, and what it moves to.
        readable = visible(beat, places[index - 1 : index + 1])
        shown = {float(n) for n in re.findall(r"(?<![\d.])\d+(?:\.\d+)?", readable)}
        said = percentage.findall(plain(note.blocks))
        found += [(index, number) for number in said if float(number) not in shown]
    return found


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
                    f"chart #{attributes(block)[0]} must not be inside a ::: block "
                    "other than .compare"
                )
                report("error", beat, "nested-chart", message)
        figures = beat.figures()
        parts: dict[str, set[str]] = {d.id: set(d.parts) for d in beat.diffs() if d.id}
        for figure in figures:
            if figure.chart or figure.drawn:
                parts[figure.id] = figure.parts()
            elif (
                figure.src.suffix.lower() not in PICTURES
                and not figure.src.name.endswith(SCENE)
            ):
                report(
                    "error", beat, "figure-type", f"no browser shows {figure.src.name}"
                )
            elif not figure.src.is_file():
                report("error", beat, "missing-figure", f"no file {figure.src}")
            elif figure.is_svg():
                parts[figure.id] = figure.parts()
            if figure.is_svg() and (figure.chart or figure.src.is_file()):
                instead = could_be_written(figure)
                if instead:
                    report(
                        "warning", beat, "drawn-words", f"{figure.src.name}: {instead}"
                    )
            if not figure.alt:
                report("error", beat, "no-alt", f"{figure.src.name} needs alt text")
        targets = {t for n in beat.notes for t in n.targets}
        try:
            dress(beat.stage_blocks(), beat.targets())
        except DeckError as error:
            report("error", beat, "bad-table", str(error))
        tables = [b for b in walk(beat.stage_blocks()) if b["t"] == "Table"]
        for target in sorted(targets):
            if ":" in target:
                if not any(cell_at(table, target) for table in tables):
                    message = (
                        f"{target}: no table here has a .row and a .col of these names"
                    )
                    report("error", beat, "unknown-cell", message)
                continue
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
        for table in tables:
            cells = (cell for row in owners(table, targets) for cell in row)
            owned = {name for cell in cells for name in cell}
            marks = [i for i in walk(table) if i["t"] == "Span"]
            for name, classes, _ in map(attributes, marks):
                if name in targets - owned and {"row", "col"} & set(classes):
                    message = (
                        f"#{name} has no cells of its own to light: a named column has "
                        "every cell under it, so leave one column unnamed"
                    )
                    report("error", beat, "no-cells", message)
        coming = arrivals(beat)
        for name, source in beat.comes_from.items():
            if (source != "previous" and coming.get(name) != source) or not coming:
                message = (
                    f"from={source}: it needs rows of a table or of bars or dots, and "
                    "notes that name the earlier row first"
                )
                report("error", beat, "no-source", message)
        spoken_of = {name for t in targets for name in re.split("[.:]", t)}
        spoken_of |= {
            side.id
            for side in beat.stage
            if isinstance(side, Compare) and spoken_of & {f.id for f in side.figures}
        }
        motions = {f.id: f.motion.states for f in figures if f.motion}
        motions |= {d.id: d.states for d in beat.diffs() if d.states and d.id}
        reached = set()
        for index, note in enumerate(beat.notes, 1):
            for move in note.moves:
                only, _, state = move.rpartition(".")
                to = {n for n, s in motions.items() if only in ("", n) and state in s}
                reached |= {(name, state) for name in to}
                if not to:
                    message = f"note {index}: no picture here has a state “{move}”"
                    report("error", beat, "unknown-state", message)
        for name, states in motions.items():
            for state in states[1:]:
                if (name, state) not in reached:
                    message = f'no note says to="{state}", which #{name} has'
                    report("warning", beat, "unused-state", message)
        for name in beat.names:
            if name and name not in spoken_of and not beat.is_tbd(name):
                report("warning", beat, "unmentioned", f"no note points at #{name}")
        for figure in figures:
            named = {t.split(".")[1] for t in targets if t.startswith(figure.id + ".")}
            # Parts that notes name dim in turn, so one that none names would lead.
            if not figure.chart:
                continue
            if figure.chart.crowded:
                message = (
                    f"{figure.id}: too many dots to follow in {', '.join(figure.chart.crowded)}; "
                    "split the slide, or write a table with the best value marked"
                )
                report("warning", beat, "crowded-chart", message)
            if figure.chart.collisions:
                message = (
                    f"{figure.id}: tight/colliding labels near {', '.join(figure.chart.collisions)}; "
                    "shorten notes, group rows, or split the slide"
                )
                report("warning", beat, "label-collision", message)
            if named:
                # A row that is named shows its series with it.
                by_row = not named & figure.chart.series
                rest = figure.chart.rows if by_row else figure.parts()
                for part in sorted(rest - named):
                    message = (
                        f"no note points at {figure.id}.{part}, so it stays bright "
                        "while the parts notes name are dimmed"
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
        if len(beat.notes) >= 2:
            focus_targets: set[str] = set()
            for item in walk(beat.stage_blocks()):
                if item["t"] in ("Span", "Div"):
                    ident, classes, _ = attributes(item)
                    if ident and "focus" in classes:
                        focus_targets.add(ident)
            for figure in figures:
                if figure.chart and figure.id:
                    for fid in figure.chart.focus:
                        focus_targets.add(f"{figure.id}.{fid}")
                elif figure.id and figure.drawn and 'class="focus' in figure.drawn:
                    for p in figure.parts():
                        if re.search(
                            rf'id="{re.escape(p)}"[^>]*class="[^"]*\bfocus\b',
                            figure.drawn,
                        ):
                            focus_targets.add(f"{figure.id}.{p}")
            for d in beat.diffs():
                if d.id and "focus" in d.html:
                    for m in re.finditer(
                        rf'class="[^"]*\bfocus\b[^"]*"[^>]*id="{re.escape(d.id)}--([^"]+)"',
                        d.html,
                    ):
                        focus_targets.add(f"{d.id}.{m.group(1)}")
            if focus_targets:
                final = lighting(beat)[-1]
                holders = around(beat)

                def effective_state(target: str) -> str | None:
                    if target in final:
                        return final[target]
                    parent = target.partition(".")[0]
                    if parent != target and parent in final:
                        return final[parent]
                    for anc in holders.get(target, []):
                        if anc in final:
                            return final[anc]
                    return None

                dimmed = sorted(
                    t for t in focus_targets if effective_state(t) == "past"
                )
                active = any(effective_state(t) == "current" for t in focus_targets)
                if dimmed and not active:
                    report(
                        "warning",
                        beat,
                        "focus-dimmed",
                        f"final click dims .focus target(s) {', '.join(dimmed)}; "
                        "end on the claim or light it in the last note",
                    )
        for index, note in enumerate(beat.notes, 1):
            if note.words > LONG_NOTE_WORDS:
                report(
                    "warning", beat, "long-note", f"note {index}: {note.words} words"
                )
        for index, number in unseen_percentages(beat):
            message = f"note {index} says {number}%, which is not on the slide"
            report("warning", beat, "unseen-number", message)
        for tok in bare_sub_counts(beat):
            report(
                "warning",
                beat,
                "bare-sub-count",
                f".sub span has bare count {tok!r} without a following unit/noun "
                f"(e.g. '{tok} steps' or '{tok} pairs')",
            )
        for tbl in tables:
            for col_name, examples in inconsistent_table_decimals(tbl):
                report(
                    "warning",
                    beat,
                    "inconsistent-decimals",
                    f"table column {col_name!r} mixes decimal precision "
                    f"({', '.join(examples)}); align decimals to the last informative digit",
                )
        if not beat.refs:
            report("warning", beat, "no-ref", "no <!-- ref: ... --> names its evidence")
        for text in tbds(beat):
            report("tbd", beat, "tbd", text)
        downs = deck.detours(beat)
        if len(downs) > 2:
            for d in downs:
                if not d.label:
                    report(
                        "warning",
                        d,
                        "missing-detour-label",
                        f'detour #{d.id} has no label="..." code name ({len(downs)} detours on #{beat.id})',
                    )
        seen_labels: dict[str, str] = {}
        for d in downs:
            if d.label:
                key = d.label.lower()
                if key in seen_labels:
                    report(
                        "warning",
                        d,
                        "duplicate-detour-label",
                        f'detour #{d.id} reuses label="{d.label}" already used by #{seen_labels[key]}',
                    )
                else:
                    seen_labels[key] = d.id
    for beat, si, iec in mixed_byte_units(deck):
        report(
            "warning",
            beat,
            "mixed-byte-units",
            f"deck mixes {si} and {iec}; pick one byte-unit convention deck-wide "
            "(or define a binary convention once in a parenthetical)",
        )
    moving = [
        beat
        for beat in deck.beats
        if any(f.motion for f in beat.figures()) or any(d.states for d in beat.diffs())
    ]
    for beat in moving[MOVING:]:
        message = (
            f"{len(moving)} slides have pictures that move; keep it for the {MOVING} "
            "where the move itself is the point"
        )
        report("warning", beat, "much-motion", message)
    return found
