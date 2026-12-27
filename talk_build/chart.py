"""Draw the charts most slides need from their numbers.

A `.chart` block in talk.md gives series, values and roles; type, spacing,
label placement and color are decided here, once, so every talk gets the same
careful picture and a theme can change it. Each series is a group with its own
id, so a note can point at it. Charts to be compared are drawn together, on one
scale. A chart with `states` is drawn once in each, and the page moves between
them. Any other picture is an SVG file or a scene, drawn by hand.
"""

from __future__ import annotations

import copy
import hashlib
import math
import re
from dataclasses import dataclass, replace
from decimal import Decimal
from html import escape

from talk_build.motion import Motion, MotionError, changes, reconcile, staged_windows

WIDTH = 1700
BETWEEN = 60  # the room between charts drawn together
START = "start"  # the state a chart with states has before any note moves it
# What a thing is to the argument. Charts, words, rows and cards share these colors.
ROLES = ("focus", "rival", "good", "worse", "wrong", "context")
NAME, VALUE, SMALL = 36, 38, 30  # type sizes: a name, a value, an axis
KEYS = {
    "bars": {"max", "rows", "states"},
    "lines": {"x", "y", "log", "series", "states"},
    "dots": {"scale", "series", "rows", "states", "connect"},
    "dumbbell": {"scale", "series", "rows", "states", "connect"},
    "slope": {"scale", "series", "rows", "states"},
    "pareto": {"x", "y", "rows", "states", "budget", "budgets", "iso", "frontier"},
    "waterfall": {"y", "rows", "states"},
    "stacked": {"mode", "max", "series", "rows", "states"},
}
for _form, _keys in KEYS.items():
    _keys |= {"form", "title", "alt", "unit", "better"}
    if _form not in ("slope", "stacked"):
        _keys |= {"reference"}

ITEM_KEYS = {"id", "name", "role", "note", "value", "values", "points", "labels"}
ITEM_KEYS |= {"estimated", "x", "y", "delta", "total", "group", "from"}

# Words on a white edge, where a line may pass behind them.
HALO = (
    '<g stroke-width="10" stroke-linejoin="round" '
    'style="stroke:#fff;paint-order:stroke">'
)


class ChartError(ValueError):
    """The block does not describe a chart; the message says what is wrong."""


@dataclass(frozen=True)
class Chart:
    """A drawn chart, and what a check needs to know about it."""

    svg: str
    alt: str
    series: frozenset[str]  # the ids a note can point at
    rows: frozenset[str]  # the same for rows, and for a reference
    crowded: tuple[str, ...]  # rows with too many dots to follow
    reference: str = ""  # the id of its reference line, which is no row
    motion: Motion | None = None  # how it moves; the svg shows its last state
    wide: float = WIDTH
    focus: frozenset[str] = frozenset()  # row/series ids with role: focus
    collisions: tuple[str, ...] = ()  # inter-label collisions detected at build time
    annotations: frozenset[str] = (
        frozenset()
    )  # non-row target ids (budget/iso/frontier)


@dataclass(frozen=True)
class Layout:
    """What is settled for a chart beyond its own numbers, by its states and neighbors."""

    wide: float = WIDTH
    named: bool = True  # False when the chart beside it names the same rows
    over: bool = False  # leave the room of a reference's label, to line up with it
    heading: int = 0  # the height to leave for a title
    slots: tuple[int, ...] = ()  # where each row stands, when states reorder them
    also: tuple[float, ...] = ()  # what else the scale must hold: other states, ranges
    also_x: tuple[float, ...] = ()  # same for x in 2D charts (pareto)
    also_neg: float = 0.0  # shared left bound for diverging stacked across states
    also_pos: float = 0.0  # shared right bound for diverging stacked across states
    delta_col: float = 0.0  # shared right delta column width for dumbbell across states
    printed: tuple[float, ...] = ()  # what else is written, for one count of decimals
    first: dict | None = None  # {(row, series): value at the start} for what moves
    # What charts drawn together share, so that a unit is one length in all of them:
    column: float | None = None  # the width of the names, 0 where they are not drawn
    again: float = 0  # how far to the left the names are, where they are not drawn
    across: tuple[float, float] | None = None  # the x range of lines
    trail: float = 0  # the width of what stands after the lines


def width(text: str, size: float) -> float:
    """About how wide Inter sets the text; generous, since a label must not collide."""
    narrow = sum(c in "iljtfrI.,:;'|()[] " for c in text)
    wide = sum(c in "mwMW%—" for c in text)
    return size * (0.6 * len(text) - 0.27 * narrow + 0.3 * wide)


def number(value: float, unit: str, places: int | None = None) -> str:
    """The value as the audience reads it, with `places` decimals when given."""
    text = f"{Decimal(str(value)):,f}" if places is None else f"{value:,.{places}f}"
    return f"{text}{unit if unit in ('%', '×', '') else ' ' + unit}"


def decimals(values: list[float]) -> int:
    """The decimals of the most exact value, so that 18.0 stands beside 20.5."""
    return max(0, *(-Decimal(str(v)).normalize().as_tuple().exponent for v in values))


OPTICAL_SUFFIX = re.compile(r"^[+−-]?\d[\d,]*(?:\.\d+)?([%×])$")
OPTICAL_SHIFT = {"%": 0.22, "×": 0.12}


def optical_center_x(
    x: float, words: object, size: float, *, max_x: float | None = None
) -> float:
    """Shift a centered numeric label with a light trailing unit (% or ×) right
    so the heavy digits sit optically centered over the mark underneath."""
    s = str(words)
    m = OPTICAL_SUFFIX.match(s)
    if not m:
        return x
    factor = OPTICAL_SHIFT[m.group(1)]
    if s[0] in "+−-":
        factor *= 0.45
    shifted = x + factor * size
    if max_x is not None:
        limit = max_x - width(s, size) / 2 - 2
        if shifted > limit:
            shifted = max(x, limit)
    return shifted


def text(
    x,
    y,
    words,
    size,
    *,
    weight=400,
    tone="ink",
    anchor="start",
    max_x: float | None = None,
) -> str:
    if anchor == "middle":
        x = optical_center_x(x, words, size, max_x=max_x)
    return (
        f'<text x="{x:.0f}" y="{y:.0f}" font-size="{size}" font-weight="{weight}" '
        f'text-anchor="{anchor}" style="fill:var(--{tone})">{escape(str(words))}</text>'
    )


def color(item: dict) -> str:
    role = item.get("role", "context")
    if role not in ROLES:
        raise ChartError(f"role {role!r}: use {', '.join(ROLES)}")
    return f"var(--{role})"


# How a line of each role is drawn, so that it is told apart without its color.
STROKES = {
    "focus": 'stroke-width="7"',
    "rival": 'stroke-width="5" stroke-dasharray="26 13"',
    "context": 'stroke-width="5" stroke-dasharray="1 12"',
    "good": 'stroke-width="3"',
    "worse": 'stroke-width="5" stroke-dasharray="14 8"',
    "wrong": 'stroke-width="5" stroke-dasharray="26 12 1 12"',
}


def dashed(item: dict, x: float, y: float) -> str:
    """The mark of an estimate, whatever its role: a dashed ring, since nothing was measured."""
    return (
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="15.0" stroke-width="4" stroke-dasharray="6 5" '
        f'style="fill:#fff;stroke:{color(item)}"/>'
    )


def marker(item: dict, x: float, y: float, size: float = 16) -> str:
    """A point whose shape and fill say its role, so that color only repeats it."""
    ink, role = color(item), item.get("role", "context")
    hollow = f'stroke-width="{size * 0.32:.1f}" style="fill:#fff;stroke:{ink}"'
    solid = f'stroke-width="4" style="fill:{ink};stroke:#fff"'
    if role == "focus":
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{size:.1f}" {solid}/>'
    if role == "context":
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{size * 0.6:.1f}" {hollow}/>'
    if role == "rival":
        a = size * 0.95
        return f'<path d="M{x:.1f} {y - a:.1f}l{a:.1f} {a:.1f}l-{a:.1f} {a:.1f}l-{a:.1f} -{a:.1f}z" {hollow}/>'
    a = size * 0.8
    if role == "good":
        return f'<path d="M{x - a:.1f} {y - a:.1f}h{2 * a:.1f}v{2 * a:.1f}h-{2 * a:.1f}z" {solid}/>'
    if role == "worse":
        return f'<path d="M{x - a:.1f} {y - a * 0.7:.1f}h{2 * a:.1f}l-{a:.1f} {1.7 * a:.1f}z" {hollow}/>'
    cross = f"M{x - a:.1f} {y - a:.1f}l{2 * a:.1f} {2 * a:.1f}m0 -{2 * a:.1f}l-{2 * a:.1f} {2 * a:.1f}"
    return (
        f'<path d="{cross}" stroke-width="{size * 0.8:.1f}" style="fill:none;stroke:#fff"/>'
        f'<path d="{cross}" stroke-width="{size * 0.4:.1f}" style="fill:none;stroke:{ink}"/>'
    )


def distinct(series: list[dict]) -> None:
    """A role decides a series' mark, so two of one role could not be told apart."""
    owners: dict[str, str] = {}
    for item in series:
        role = item.get("role", "context")
        if role in owners:
            raise ChartError(
                f"series: {owners[role]} and {item['name']} are both {role}, so they "
                "would look the same; give one another role, or split the slide"
            )
        owners[role] = item["name"]


def group(item: dict, marks: list[str]) -> str:
    ident = f' id="{escape(str(item["id"]))}"' if item.get("id") else ""
    return f"<g{ident}>{''.join(marks)}</g>"


def reals(values, where: str) -> list[float]:
    values = list(values)
    if not values or not all(
        isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
        for v in values
    ):
        raise ChartError(f"{where}: every value must be a number")
    return values


def spanned(value, where: str) -> list[float]:
    """A value with the lowest and highest seen, which are itself unless given."""
    three = value if isinstance(value, list) else [value] * 3
    reals(three, where)
    if len(three) != 3 or not three[1] <= three[0] <= three[2]:
        raise ChartError(f"{where}: give a value, or [value, low, high]")
    return three


def ticks(low: float, high: float) -> list[float]:
    """Four to six round numbers across the range."""
    rough = (high - low) / 4
    power = 10 ** math.floor(math.log10(rough))
    step = next(m * power for m in (1, 2, 2.5, 5, 10) if m * power >= rough * 0.8)
    first = math.ceil(low / step - 1e-9)
    found = [
        round(i * step, 10) for i in range(first, math.floor(high / step + 1e-9) + 1)
    ]
    return [int(t) if float(t).is_integer() else t for t in found]


def naming(rows: list[dict]) -> float:
    """The width of a column that names these rows."""
    indent = 22 if any(r.get("group") for r in rows) else 0
    return max(
        max(
            width(str(r["name"]), NAME) + (indent if r.get("group") else 0),
            width(r.get("note", ""), SMALL) + (indent if r.get("group") else 0),
            width(str(r.get("group", "")), SMALL),
        )
        for r in rows
    )


def naming_marks(
    row: dict, middle: float, layout: Layout, indent: float = 0
) -> list[str]:
    note = row.get("note")
    marks = [text(indent, middle + (-4 if note else 12), row["name"], NAME, weight=600)]
    if note:
        marks.append(text(indent, middle + 34, note, SMALL, tone="muted"))
    if layout.named:
        return [f'<g class="name">{"".join(marks)}</g>']
    # Named by the chart before it. On a phone the two are stacked, and these then
    # show in the margin where that chart has its names.
    away = f'transform="translate({-layout.again:.0f} 0)"'
    return [f'<g class="name again" {away}>{"".join(marks)}</g>']


def row_positions(
    rows: list[dict],
    start: float,
    pitch: float,
    slots: tuple[int, ...],
    group_h: float = 48.0,
) -> tuple[list[float], list[tuple[str, float, bool]], float]:
    """Vertical centers for rows, plus (group_name, y_top, has_rule) headers when grouped."""
    if not any(r.get("group") for r in rows):
        order = slots or tuple(range(len(rows)))
        centers = [start + pitch * (slot + 0.5) for slot in order]
        return centers, [], start + pitch * len(rows)
    if slots and slots != tuple(range(len(rows))):
        raise ChartError("group: cannot reorder grouped rows with states: order")
    centers: list[float] = []
    headers: list[tuple[str, float, bool]] = []
    y = float(start)
    current: str | None = None
    seen_group = False
    for row in rows:
        grp = row.get("group") or ""
        if grp and grp != current:
            if seen_group:
                y += 14
            headers.append((grp, y, seen_group))
            y += group_h
            current = grp
            seen_group = True
        elif not grp:
            current = None
        centers.append(y + pitch * 0.5)
        y += pitch
    return centers, headers, y


def group_header_marks(
    headers: list[tuple[str, float, bool]], wide: float, layout: Layout
) -> list[str]:
    """Draw shared group labels once above their member rows."""
    marks: list[str] = []
    for name, y_top, has_rule in headers:
        if has_rule:
            marks.append(
                f'<path d="M0 {y_top - 6:.0f}H{wide:.0f}" stroke-width="2" '
                'style="stroke:var(--rule)"/>'
            )
        if layout.named:
            marks.append(text(0, y_top + 28, name, SMALL, weight=700, tone="muted"))
    return marks


def row_collisions(
    rows: list[dict], pitch: float, slots: tuple[int, ...] = ()
) -> list[str]:
    """Flag rows whose note subtitle nearly collides with the next row's label."""
    ordered = (
        [rows[i] for i in sorted(range(len(rows)), key=slots.__getitem__)]
        if slots
        else rows
    )
    tight: list[str] = []
    for i, row in enumerate(ordered[:-1]):
        if (row.get("group") or "") != (ordered[i + 1].get("group") or ""):
            continue
        needed = 86.0 if row.get("note") else 50.0
        if pitch < needed:
            tight.append(row["name"])
    return tight


def fitting(rows: list[dict], most: float, pitch: float) -> None:
    """Refuse rows whose words would run into each other or into the marks."""
    for row in rows:
        indent = 22.0 if row.get("group") else 0.0
        if width(str(row["name"]), NAME) + indent > most:
            raise ChartError(f"{row['name']}: shorten the name, or move part to a note")
        if width(str(row.get("note", "")), SMALL) + indent > most:
            raise ChartError(f"{row['name']}: shorten its note")
    if pitch < (76 if any(r.get("note") for r in rows) else 44):
        raise ChartError(f"{len(rows)} rows do not fit on a slide; split it")


def bars(spec: dict, layout: Layout) -> tuple[list[str], int, list[str], list[str]]:
    """One bar per row, its name at the left and its value at its end."""
    unit, rows, wide = spec.get("unit", ""), spec["rows"], layout.wide
    values = reals((r.get("value") for r in rows), "rows")
    reference = spec.get("reference")
    extra = reals([reference.get("value")], "reference") if reference else []
    every = [*values, *layout.also]
    top = spec.get("max") or max(every + extra) or 1
    if min(every) < 0:
        raise ChartError("rows: a bar starts at zero, so no value may be below it")
    if max(every) > top:
        raise ChartError(f"max: {top} is below the largest value")
    if extra and not 0 <= extra[0] <= top:
        raise ChartError(f"reference: {extra[0]} is outside 0 to {top}")
    left = min(naming(rows) + 36, wide * 0.45)
    if layout.column is not None:
        left = layout.column + 4
    written = [*values, *layout.printed]
    places = decimals(written + extra)
    shown = [number(v, unit, places) for v in values]
    widest = max(width(number(v, unit, places), VALUE) for v in written)
    room = wide - left - widest - 30
    has_note = any(r.get("note") for r in rows)
    has_groups = any(r.get("group") for r in rows)
    pitch = min(130 if has_note else 104, 660 / len(rows))
    if layout.named:
        fitting(rows, left, pitch)
    thick = min(44, pitch * 0.45)
    out, start = [], 62 if reference or layout.over else 8
    centers, headers, y = row_positions(rows, start, pitch, layout.slots)
    out += group_header_marks(headers, wide, layout)
    wins = winners(rows, values, spec.get("better"))
    indent = 22.0 if has_groups else 0.0
    for row, value, label, middle, won in zip(
        rows, values, shown, centers, wins, strict=True
    ):
        long = max(room * value / top, 3)
        curve = min(6, long)  # round at the value, square at zero
        marks = naming_marks(row, middle, layout, indent if row.get("group") else 0.0)
        shape = (
            f'<path d="M{left:.0f} {middle - thick / 2:.1f}h{long - curve:.1f}'
            f"q{curve} 0 {curve} {curve}v{thick - 2 * curve:.1f}q0 {curve} -{curve} {curve}"
            f'h-{long - curve:.1f}z"'
        )
        if row.get("estimated"):
            shape += ' stroke-width="4" stroke-dasharray="12 9"'
            marks.append(f'{shape} style="fill:#fff;stroke:{color(row)}"/>')
        else:
            marks.append(f'{shape} style="fill:{color(row)}"/>')
        began = (layout.first or {}).get((row.get("id"), None))
        if began is not None:  # a tick where a bar that moves began
            at = left + room * began / top
            marks.append(
                f'<path d="M{at:.1f} {middle - thick / 2 - 9:.1f}v{thick + 18:.1f}" stroke-width="5" '
                f'opacity="{int(value != began)}" style="stroke:var(--muted)"/>'
            )
        beside = left + long + 16
        if began not in (None, value) and beside - 32 < at < beside + width(
            label, VALUE
        ):
            beside = at + 16  # past the tick, which would run through the number
        marks.append(
            text(beside, middle + 13, label, VALUE, weight=700 if won else 400)
        )
        out.append(group(row, marks))
    if reference:
        at = left + room * reals([reference.get("value")], "reference")[0] / top
        words = f"{reference['name']}: {number(reference['value'], unit, places)}"
        anchor = "end" if at + width(words, SMALL) / 2 > wide else "middle"
        out.append(
            group(
                reference,
                [
                    text(at, 32, words, SMALL, tone="muted", anchor=anchor),
                    f'<path d="M{at:.0f} 46V{y:.0f}" stroke-width="3" stroke-dasharray="10 7" '
                    'style="fill:none;stroke:var(--muted)"/>',
                ],
            )
        )
    out.insert(
        0,
        f'<path d="M{left:.0f} {start}V{y:.0f}" stroke-width="2" style="stroke:var(--rule)"/>',
    )
    return out, math.ceil(y + 8), [], row_collisions(rows, pitch, layout.slots)


def spread(wanted: list[float], gap: float, low: float, high: float) -> list[float]:
    """Move label heights apart as little as keeps `gap` between them, in order."""
    order = sorted(range(len(wanted)), key=wanted.__getitem__)
    placed = [0.0] * len(wanted)
    last = low - gap
    for i in order:
        last = placed[i] = max(wanted[i], last + gap)
    last = high + gap
    for i in reversed(order):
        last = placed[i] = min(placed[i], last - gap)
    return placed


def endings(spec: dict) -> tuple[list[tuple[str, str]], int]:
    """The name and number at the end of each line, and how many decimals numbers have."""
    ends, labeled = [], []
    for item in spec["series"]:
        line = {x: spanned(y, item["name"])[0] for x, y in item["points"].items()}
        ends.append((item["name"], line[max(line)]))
        labeled += [y for x, y in line.items() if x in item.get("labels", [])]
    if reference := spec.get("reference"):
        ends.append((reference["name"], *reals([reference.get("value")], "reference")))
    places = decimals([value for _, value in ends] + labeled)
    unit = spec.get("unit", "")
    return [(name, number(value, unit, places)) for name, value in ends], places


def trailing(spec: dict) -> float:
    """The width of what stands after the lines."""
    ends, _ = endings(spec)
    return max(max(width(name, SMALL), width(value, VALUE)) for name, value in ends)


def lines(spec: dict, layout: Layout) -> tuple[list[str], int, list[str], list[str]]:
    """Up to four lines, each named at its right end with its last value."""
    unit, series, axis = spec.get("unit", ""), spec["series"], spec.get("y") or {}
    if len(series) > 4:
        raise ChartError(
            "series: at most four lines can be told apart; split the slide"
        )
    distinct(series)
    points, bands = [], []
    for item in series:
        given = item["points"]
        xs = reals(given, "points")
        seen = {x: spanned(given[x], f"{item['name']} at {x}") for x in xs}
        points.append(sorted((x, three[0]) for x, three in seen.items()))
        bands.append(sorted((x, *three[1:]) for x, three in seen.items()))
    reference = spec.get("reference")
    every = [y for band in bands for _, *ends in band for y in ends]
    every += reals([reference.get("value")], "reference") if reference else []
    every += [*layout.also]
    ends, places = endings(spec)
    low, high = axis.get("min", min(0, *every)), axis.get("max", max(every))
    if low > min(every) or high < max(every) or low >= high:
        raise ChartError(f"y: {low} to {high} does not hold every value")
    marks_y = ticks(low, high)
    every_x = [x for line in points for x, _ in line]
    left_x, right_x = layout.across or (min(every_x), max(every_x))

    left = max(width(number(t, unit), SMALL) for t in marks_y) + 24
    aside, wide = max(trailing(spec), layout.trail), layout.wide
    right, top, bottom = wide - min(aside + 44, wide * 0.42), 24, 600
    height = bottom + (112 if spec.get("x") else 60)

    along = math.log if spec.get("log") else float

    def px(x: float) -> float:
        share = (along(x) - along(left_x)) / (along(right_x) - along(left_x))
        return left + share * (right - left)

    def py(y: float) -> float:
        return bottom - (y - low) / (high - low) * (bottom - top)

    out = []
    for t in marks_y:
        out.append(
            f'<path d="M{left:.0f} {py(t):.1f}H{right:.0f}" stroke-width="2" style="stroke:var(--rule)"/>'
            + text(
                left - 16,
                py(t) + 10,
                number(t, unit),
                SMALL,
                tone="muted",
                anchor="end",
            )
        )
    seen = sorted({x for line in points for x, _ in line})
    marks_x = seen if len(seen) <= 6 or spec.get("log") else ticks(left_x, right_x)
    last = -math.inf
    for x in marks_x:
        words = number(x, "") if x >= 10_000 else number(x, "").replace(",", "")
        if px(x) - width(words, SMALL) / 2 > last + 18:
            out.append(
                text(px(x), bottom + 44, words, SMALL, tone="muted", anchor="middle")
            )
            last = px(x) + width(words, SMALL) / 2
    if spec.get("x"):
        out.append(
            text(
                (left + right) / 2,
                bottom + 96,
                spec["x"],
                SMALL,
                tone="muted",
                anchor="middle",
            )
        )

    def beside(i: int) -> tuple[float, float] | None:
        """Where a line that stops early can be named at its end, clear of the rest."""
        x, y = px(points[i][-1][0]), py(points[i][-1][1])
        long = width("  ".join(reversed(ends[i])), VALUE)
        if x + 24 + long > right:
            return None
        others = [line for k, line in enumerate(points) if k != i]
        if reference:
            others.append([(left_x, reference["value"]), (right_x, reference["value"])])
        for base in (y - 20, y + 48):  # above the end, else below it
            box = (base - 0.75 * VALUE, base + 10)
            if (
                box[0] > top
                and box[1] < bottom
                and not any(
                    crosses(line, x + 10, x + 24 + long, *box) for line in others
                )
            ):
                return x + 14, base
        return None

    def crosses(line, from_x: float, to_x: float, over: float, under: float) -> bool:
        for (x1, y1), (x2, y2) in zip(line, line[1:]):
            a, b, c, d = px(x1), py(y1), px(x2), py(y2)
            start, stop = max(a, from_x), min(c, to_x)
            if start > stop:
                continue
            ys = [b + (d - b) * (x - a) / ((c - a) or 1) for x in (start, stop)]
            if min(ys) < under + 8 and max(ys) > over - 8:
                return True
        return False

    inside: list[tuple[float, float] | None] = []
    for i in range(len(points)):
        spot = beside(i)
        for k, other in enumerate(inside):  # two lines may end at one place
            if spot and other and abs(spot[1] - other[1]) < 40:
                across = width("  ".join(reversed(ends[k])), VALUE)
                if other[0] - across < spot[0] < other[0] + across:
                    spot = None
        inside.append(spot)

    def labels(i: int) -> str:
        """The values of the points a series asks to have named, clear of its neighbors."""
        out = []
        for x in series[i].get("labels", []):
            at_x = [dict(line).get(x) for line in points]
            if at_x[i] is None:
                raise ChartError(f"{series[i]['name']}: labels: no point at {x}")
            higher = any(v is not None and v > at_x[i] for v in at_x)
            base = py(at_x[i]) + (46 if higher else -24)
            words = number(at_x[i], unit, places)
            before = [y for at, y in points[i] if at < x]
            # The side a falling line comes from is taken; so is the axis's.
            aside = not before or before[-1] > at_x[i]
            out.append(
                text(
                    px(x) + 16 * aside,
                    base,
                    words,
                    SMALL,
                    weight=600,
                    anchor="start" if aside else "middle",
                )
            )
        return HALO + "".join(out) + "</g>" if out else ""

    at = [py(line[-1][1]) for line in points] + (
        [py(reference["value"])] if reference else []
    )
    outer = [i for i in range(len(ends)) if i >= len(points) or not inside[i]]
    for name in (ends[i][0] for i in outer):
        if right + 44 + width(name, SMALL) > wide:
            raise ChartError(f"{name}: shorten the name, or say part of it in a note")
    heights = dict(
        zip(
            outer,
            spread([at[i] for i in outer], 92, top + 20, bottom - 20),
            strict=True,
        )
    )

    def end(i: int, stop: float) -> list[str]:
        name, value = ends[i]
        if i not in heights:
            x, y = inside[i]
            return [
                HALO,
                text(x, y, value, VALUE, weight=700),
                text(x + width(value, VALUE) + 16, y, name, SMALL, tone="muted"),
                "</g>",
            ]
        lead = ""
        if (
            abs(heights[i] - at[i]) > 6 or stop < right - 1
        ):  # tie a moved label to its line
            lead = (
                f'<path d="M{stop + 14:.0f} {at[i]:.1f}L{right + 34:.0f} {heights[i]:.1f}" '
                'stroke-width="2" style="fill:none;stroke:var(--rule)"/>'
            )
        return [
            lead,
            text(right + 44, heights[i] - 2, value, VALUE, weight=700),
            text(right + 44, heights[i] + 34, name, SMALL, tone="muted"),
        ]

    if reference:
        y = py(reference["value"])
        out.append(
            group(
                reference,
                [
                    f'<path d="M{left:.0f} {y:.1f}H{right:.0f}" stroke-width="3" stroke-dasharray="10 7" '
                    'style="stroke:var(--muted)"/>',
                    *end(len(series), right),
                ],
            )
        )
    for i, (item, line) in enumerate(zip(series, points, strict=True)):
        path = "L".join(f"{px(x):.1f} {py(y):.1f}" for x, y in line)
        ink = color(item)
        band = ""
        has_band = any(least < most for _, least, most in bands[i])
        if has_band or layout.first is not None:
            edge = [(x, most) for x, _, most in bands[i]]
            edge += [(x, least) for x, least, _ in reversed(bands[i])]
            outline = "L".join(f"{px(x):.1f} {py(y):.1f}" for x, y in edge)
            b_op = "0.14" if has_band else "0"
            band = f'<path d="M{outline}z" opacity="{b_op}" style="fill:{ink}"/>'
        dots = "".join(marker(item, px(x), py(y), 11) for x, y in line)
        out.append(
            group(
                item,
                [
                    band,
                    f'<path d="M{path}" {STROKES[item.get("role", "context")]} stroke-linejoin="round" stroke-linecap="round" '
                    f'style="fill:none;stroke:{ink}"/>',
                    dots,
                    labels(i),
                    *end(i, px(line[-1][0])),
                ],
            )
        )
    return out, height, [], []


def dots(spec: dict, layout: Layout) -> tuple[list[str], int, list[str], list[str]]:
    """Rows of dots on one scale, each with the range it was seen in when given.

    When `connect: [from_id, to_id]` (or `form: dumbbell`) is given, draws a
    directional connector with arrowhead and signed delta column between the two series.
    """
    unit, rows, scale = spec.get("unit", ""), spec["rows"], spec.get("scale") or {}
    all_wide = layout.wide
    series = spec.get("series")
    if series and len(series) > 4:
        raise ChartError("series: at most four can be told apart; split the slide")
    distinct(series or [])

    connect: tuple[str, str] | None = None
    raw_connect = spec.get("connect")
    if spec["form"] == "dumbbell" and raw_connect is None:
        if not series or len(series) != 2:
            raise ChartError("dumbbell: give two series (before and after)")
        connect = (series[0]["id"], series[1]["id"])
    elif raw_connect is True:
        if not series or len(series) != 2:
            raise ChartError("connect: true needs exactly two series")
        connect = (series[0]["id"], series[1]["id"])
    elif raw_connect:
        if (
            not isinstance(raw_connect, list)
            or len(raw_connect) != 2
            or not series
            or str(raw_connect[0]) == str(raw_connect[1])
            or set(map(str, raw_connect)) - {s["id"] for s in series}
        ):
            raise ChartError("connect: give [from_series_id, to_series_id]")
        connect = (str(raw_connect[0]), str(raw_connect[1]))

    def seen(row: dict) -> list[tuple[dict, list[float]]]:
        """What to color each dot by, and its [value, low, high]."""
        given = [(row, row.get("value"))]
        if series:
            known = {s["id"]: s for s in series}
            given = [(known[k], v) for k, v in row["values"].items()]
        return [(item, spanned(value, row["name"])) for item, value in given]

    shown = [seen(row) for row in rows]
    reference = spec.get("reference")
    extra = reals([reference.get("value")], "reference") if reference else []
    every = [v for row in shown for _, three in row for v in three]
    every += [*extra, *layout.also]
    places = decimals(
        [three[0] for row in shown for _, three in row] + extra + [*layout.printed]
    )
    low, high = scale.get("min", min(every)), scale.get("max", max(every))
    if low > min(every) or high < max(every) or low >= high:
        raise ChartError(f"scale: {low} to {high} does not hold every value")
    left = min(naming(rows) + 60, all_wide * 0.5)
    if layout.column is not None:
        left = layout.column + 30
    widest = max(width(number(v, unit, places), VALUE) for v in every)
    delta_col = 0.0
    if connect:
        deltas = []
        for row_items in shown:
            by_id = {item["id"]: three[0] for item, three in row_items}
            if connect[0] in by_id and connect[1] in by_id:
                deltas.append(by_id[connect[1]] - by_id[connect[0]])
        delta_words = [
            f"{'+' if d > 0 else '−' if d < 0 else ''}{number(abs(d), unit, places)}"
            for d in (deltas or [0.0])
        ]
        delta_col = max(
            max(width(w, SMALL) for w in delta_words) + 44, layout.delta_col
        )
    opt_pad = OPTICAL_SHIFT.get(unit, 0.0) * SMALL
    right = all_wide - (
        max(delta_col, widest / 2 + opt_pad)
        if connect
        else (widest / 2 + opt_pad if series else widest + 56)
    )
    has_groups = any(r.get("group") for r in rows)
    pitch = min(116, (820 if series else 700) / len(rows))
    if layout.named:
        fitting(rows, left, pitch - (28 if series else 0))
    out, top, crowded = [], 0.0, []

    def px(value: float) -> float:
        return left + (value - low) / (high - low) * (right - left)

    named: list[tuple[float, float]] = []
    if series:
        # Each name with its mark, over its own dot in the first row where all fit.
        wide = [width(item["name"], SMALL) + 34 for item in series]
        first = {item["id"]: px(three[0]) for item, three in shown[0]}
        wanted = [
            first.get(item["id"], right) - w / 2
            for item, w in zip(series, wide, strict=True)
        ]
        order = sorted(range(len(series)), key=wanted.__getitem__)
        room = all_wide - left - sum(wide)
        if room < 16 * (len(series) - 1):
            raise ChartError("series: their names do not fit in one line; shorten them")
        gap = min(48.0, room / max(1, len(series) - 1))
        x = left
        placed = [0.0] * len(series)
        for i in order:
            x = placed[i] = max(wanted[i], x)
            x += wide[i] + gap
        stop = float(all_wide)
        for i in reversed(order):
            placed[i] = min(placed[i], stop - wide[i])
            stop = placed[i] - gap
        named = [(x, x + w) for x, w in zip(placed, wide, strict=True)]
    if reference:
        words = f"{reference['name']}: {number(reference['value'], unit, places)}"
        half = width(words, SMALL) / 2
        at = min(max(px(extra[0]), half), all_wide - half)
        out.append(text(at, 26, words, SMALL, tone="muted", anchor="middle"))
        # A chart that moves keeps the room in every state, or it would jump.
        still = layout.first is None
        if not (named and still) or any(
            a - 24 < at + half and at - half - 24 < b for a, b in named
        ):
            top = 44
    if layout.over:
        top = 44
    if series:
        if top < 6:
            top = 6.0
        for item, (x, _) in zip(series, named, strict=True):
            out.append(marker(item, x + 12, top + 16, 13))
            out.append(text(x + 34, top + 26, item["name"], SMALL))
        top += 44
    centers, headers, bottom = row_positions(rows, top, pitch, layout.slots)
    out += group_header_marks(headers, all_wide, layout)
    for t in ticks(low, high):
        out.append(
            f'<path d="M{px(t):.1f} {top:.0f}V{bottom:.0f}" stroke-width="2" style="stroke:var(--rule)"/>'
            + text(
                px(t),
                bottom + 40,
                number(t, unit),
                SMALL,
                tone="muted",
                anchor="middle",
                max_x=all_wide,
            )
        )
    if reference:
        out.append(
            group(
                reference,
                [
                    f'<path d="M{px(extra[0]):.1f} {top:.0f}V{bottom:.0f}" stroke-width="3" '
                    'stroke-dasharray="10 7" style="stroke:var(--muted)"/>'
                ],
            )
        )
    better = spec.get("better")
    alone = [found[0][1][0] for found in shown]
    wins = winners(rows, alone, None if series else better)
    indent = 22.0 if has_groups else 0.0
    for i, (row, found, center) in enumerate(zip(rows, shown, centers, strict=True)):
        y = center + (14 if series else 0)
        marks = naming_marks(row, y, layout, indent if row.get("group") else 0.0)
        words = [number(three[0], unit, places) for _, three in found]
        at = [px(three[0]) for _, three in found]
        # Marks that would cover each other are stacked, each still at its value.
        off, stack = [0.0] * len(found), []
        stacks = [stack]
        for k in sorted(range(len(found)), key=at.__getitem__):
            if stack and at[k] - at[stack[-1]] >= 30:
                stack = []
                stacks.append(stack)
            stack.append(k)
        for stack in stacks:
            for n, k in enumerate(stack):
                off[k] = (n - (len(stack) - 1) / 2) * 30
        tallest = max(map(len, stacks))
        if series and (tallest > 2 or len(series) > 3):
            crowded.append(row["name"])
        main = any(item.get("role") == "focus" for item, _ in found)
        strong = [not main or item.get("role") == "focus" for item, _ in found]
        if series and better:
            strong = winners([row] * len(found), [v[0] for _, v in found], better)
        # Equal values of equal weight share one label.
        labels = list(dict.fromkeys(zip(words, strong, strict=True)))
        gap = max(width(w, SMALL) for w in words) + 8
        above = dict(
            zip(
                labels,
                spread(
                    [
                        at[list(zip(words, strong, strict=True)).index(k)]
                        for k in labels
                    ],
                    gap,
                    left,
                    right,
                ),
                strict=True,
            )
        )
        if connect:
            by_id = {item["id"]: (item, three[0]) for item, three in found}
            if connect[0] in by_id and connect[1] in by_id:
                v_from, v_to = by_id[connect[0]][1], by_id[connect[1]][1]
                x_from, x_to = px(v_from), px(v_to)
                delta = v_to - v_from
                if better == "lower":
                    tone = "good" if delta < 0 else "wrong" if delta > 0 else "muted"
                elif better == "higher":
                    tone = "good" if delta > 0 else "wrong" if delta < 0 else "muted"
                else:
                    tone = "focus" if delta != 0 else "muted"
                sign = 1.0 if x_to >= x_from else -1.0
                span = abs(x_to - x_from)
                tip = x_to - sign * min(18.0, span * 0.45)
                head = (
                    f"M{tip - sign * 12:.1f} {y - 8:.1f}"
                    f"L{tip:.1f} {y:.1f}"
                    f"L{tip - sign * 12:.1f} {y + 8:.1f}"
                )
                d_label = (
                    f"{'+' if delta > 0 else '−' if delta < 0 else ''}"
                    f"{number(abs(delta), unit, places)}"
                )
                marks.append(
                    f'<g data-part="{escape(connect[1])}">'
                    f'<path d="M{x_from:.1f} {y:.1f}H{x_to:.1f}" stroke-width="6" '
                    f'opacity="0.78" style="stroke:var(--{tone})"/>'
                    f'<path d="{head}" stroke-width="4" stroke-linecap="round" '
                    f'stroke-linejoin="round" opacity="{int(span >= 28)}" '
                    f'style="fill:none;stroke:var(--{tone})"/>'
                    + text(
                        all_wide,
                        y + 11,
                        d_label,
                        SMALL,
                        weight=700,
                        tone=tone,
                        anchor="end",
                    )
                    + "</g>"
                )
        elif series and len(found) > 1:
            # It belongs to what the talk argues for, so it gives nothing away early.
            owner = next(
                (m for m, _ in found if m.get("role") == "focus"), found[-1][0]
            )
            marks.append(
                f'<g data-part="{escape(str(owner["id"]))}"><path d="M{min(at):.1f} {y:.1f}H{max(at):.1f}" '
                'stroke-width="4" style="stroke:var(--rule)"/></g>'
            )
        for k, (item, (value, least, most)) in enumerate(found):
            level = y + off[k]
            mark = ""
            if least < most or layout.first is not None:
                r_op = "0.45" if least < most else "0"
                mark = (
                    f'<path d="M{px(least):.1f} {level:.1f}H{px(most):.1f}" stroke-width="7" '
                    f'stroke-linecap="round" opacity="{r_op}" style="stroke:{color(item)}"/>'
                )
            began = (layout.first or {}).get(
                (row.get("id"), item.get("id") if series else None)
            )
            if (
                began is not None
            ):  # where a dot that moves began, and its way from there
                gone = 0.5 * (value != began)
                mark += (
                    f'<g opacity="{gone:.1f}"><path d="M{px(began):.1f} {level:.1f}H{px(value):.1f}" '
                    f'stroke-width="5" style="stroke:{color(item)}"/>'
                    f'<circle cx="{px(began):.1f}" cy="{level:.1f}" r="9" style="fill:{color(item)}"/></g>'
                )
            mark += (dashed if row.get("estimated") else marker)(item, px(value), level)
            if series:
                mark += text(
                    above[words[k], strong[k]],
                    y - 28 + min(off),
                    words[k],
                    SMALL,
                    weight=700 if strong[k] else 400,
                    anchor="middle",
                    max_x=all_wide,
                )
                mark = f'<g data-part="{escape(str(item["id"]))}">{mark}</g>'
            else:
                heavy = 700 if wins[i] else 400
                mark += text(right + 40, y + 13, words[k], VALUE, weight=heavy)
            marks.append(mark)
        out.append(group(row, marks))
    return (
        out,
        math.ceil(bottom + 56),
        crowded,
        row_collisions(rows, pitch - (28 if series else 0), layout.slots),
    )


def _axis_dict(raw, default_better: str | None = None) -> dict:
    """Normalize an axis specification (string label or dict) for 2D charts."""
    if raw is None:
        return {"better": default_better}
    if isinstance(raw, str):
        return {"label": raw, "better": default_better}
    if isinstance(raw, dict):
        out = dict(raw)
        if "better" not in out and default_better is not None:
            out["better"] = default_better
        return out
    raise ChartError("axis: give a label or {label, unit, better, log, min, max}")


def _pareto_frontier(
    pts: list[tuple[int, float, float, bool]], x_better: str, y_better: str
) -> set[int]:
    """Indices of non-dominated points (measured points dominate; estimated do not)."""
    measured = [(i, x, y) for i, x, y, est in pts if not est]

    def beats(ax: float, ay: float, bx: float, by: float) -> bool:
        x_ok = ax <= bx if x_better == "lower" else ax >= bx
        y_ok = ay <= by if y_better == "lower" else ay >= by
        x_strict = ax < bx if x_better == "lower" else ax > bx
        y_strict = ay < by if y_better == "lower" else ay > by
        return x_ok and y_ok and (x_strict or y_strict)

    front = set()
    for i, x, y, _ in pts:
        if not any(j != i and beats(mx, my, x, y) for j, mx, my in measured):
            front.add(i)
    return front


def pareto(spec: dict, layout: Layout) -> tuple[list[str], int, list[str], list[str]]:
    """2D Pareto scatter with step frontier, budget/iso curves, and direct labels."""
    rows, wide = spec["rows"], layout.wide
    x_ax = _axis_dict(spec.get("x"), "lower")
    y_ax = _axis_dict(spec.get("y"), spec.get("better") or "higher")
    x_unit = str(x_ax.get("unit") or "")
    y_unit = str(y_ax.get("unit") or spec.get("unit") or "")
    x_better = x_ax.get("better") or "lower"
    y_better = y_ax.get("better") or "higher"
    x_log = bool(x_ax.get("log"))
    y_log = bool(y_ax.get("log"))

    xs = reals((r.get("x") for r in rows), "rows x")
    ys = reals((r.get("y") for r in rows), "rows y")
    budgets_raw = spec.get("budgets") or (
        [spec["budget"]] if spec.get("budget") else []
    )
    if isinstance(budgets_raw, dict):
        budgets_raw = [budgets_raw]
    elif not isinstance(budgets_raw, list):
        raise ChartError("pareto budget/budgets: must be a mapping or list of mappings")
    norm_budgets: list[dict] = []
    for b in budgets_raw:
        if not isinstance(b, dict):
            raise ChartError(
                "pareto budget: each entry must be a mapping with x and/or y"
            )
        if "x" not in b and "y" not in b:
            raise ChartError("pareto budget: give x and/or y")
        if "x" in b:
            reals([b["x"]], "budget x")
        if "y" in b:
            reals([b["y"]], "budget y")
        norm_budgets.append(b)
    ref = spec.get("reference")
    if isinstance(ref, dict):
        if "x" in ref or "y" in ref:
            norm_budgets.append(ref)
        elif "value" in ref:
            reals([ref["value"]], "reference value")
            norm_budgets.append({**ref, "y": ref["value"]})
    budgets_raw = norm_budgets

    all_x = [*xs, *layout.also_x, *(b["x"] for b in budgets_raw if "x" in b)]
    all_y = [*ys, *layout.also, *(b["y"] for b in budgets_raw if "y" in b)]
    if x_log and min(all_x) <= 0:
        raise ChartError("pareto x log: every x must be above zero")
    if y_log and min(all_y) <= 0:
        raise ChartError("pareto y log: every y must be above zero")

    x_lo, x_hi = x_ax.get("min"), x_ax.get("max")
    y_lo, y_hi = y_ax.get("min"), y_ax.get("max")
    if x_log:
        x_lo = x_lo if x_lo is not None else min(all_x) * 0.82
        x_hi = x_hi if x_hi is not None else max(all_x) * 1.22
    else:
        span_x = (max(all_x) - min(all_x)) or abs(max(all_x)) or 1.0
        x_lo = x_lo if x_lo is not None else min(all_x) - span_x * 0.1
        x_hi = x_hi if x_hi is not None else max(all_x) + span_x * 0.12
    if y_log:
        y_lo = y_lo if y_lo is not None else min(all_y) * 0.85
        y_hi = y_hi if y_hi is not None else max(all_y) * 1.18
    else:
        span_y = (max(all_y) - min(all_y)) or abs(max(all_y)) or 1.0
        y_lo = y_lo if y_lo is not None else min(all_y) - span_y * 0.12
        y_hi = y_hi if y_hi is not None else max(all_y) + span_y * 0.12
    if x_lo > min(all_x) or x_hi < max(all_x) or x_lo >= x_hi:
        raise ChartError(f"x: {x_lo} to {x_hi} does not hold every value")
    if y_lo > min(all_y) or y_hi < max(all_y) or y_lo >= y_hi:
        raise ChartError(f"y: {y_lo} to {y_hi} does not hold every value")
    if x_log and x_lo <= 0:
        raise ChartError("pareto x log: min must be above zero")
    if y_log and y_lo <= 0:
        raise ChartError("pareto y log: min must be above zero")

    def log_ticks(lo: float, hi: float) -> list[float]:
        p0, p1 = math.floor(math.log10(lo)), math.ceil(math.log10(hi))
        cands = [
            m * (10.0**p)
            for p in range(p0, p1 + 1)
            for m in (1, 2, 5)
            if lo * (1 - 1e-9) <= m * (10.0**p) <= hi * (1 + 1e-9)
        ]
        if len(cands) < 3:
            return [lo, math.sqrt(lo * hi), hi]
        return [int(t) if t >= 1 and float(t).is_integer() else t for t in cands]

    marks_y = log_ticks(y_lo, y_hi) if y_log else ticks(y_lo, y_hi)
    marks_x = log_ticks(x_lo, x_hi) if x_log else ticks(x_lo, x_hi)

    left = max(width(number(t, y_unit), SMALL) for t in marks_y) + (
        82 if y_ax.get("label") else 28
    )
    right, top, bottom = wide - 44, 34, 600
    height = bottom + (110 if x_ax.get("label") else 62)

    fx = math.log10 if x_log else float
    fy = math.log10 if y_log else float

    def px(v: float) -> float:
        return left + (fx(v) - fx(x_lo)) / (fx(x_hi) - fx(x_lo)) * (right - left)

    def py(v: float) -> float:
        return bottom - (fy(v) - fy(y_lo)) / (fy(y_hi) - fy(y_lo)) * (bottom - top)

    out: list[str] = []
    # Gridlines & axes
    for t in marks_y:
        yt = py(t)
        out.append(
            f'<path d="M{left:.0f} {yt:.1f}H{right:.0f}" stroke-width="2" style="stroke:var(--rule)"/>'
            + text(
                left - 14, yt + 10, number(t, y_unit), SMALL, tone="muted", anchor="end"
            )
        )
    last_x = -math.inf
    for t in marks_x:
        xt = px(t)
        out.append(
            f'<path d="M{xt:.1f} {top:.0f}V{bottom:.0f}" stroke-width="1.5" '
            'opacity="0.55" style="stroke:var(--rule)"/>'
        )
        lbl = number(t, x_unit)
        if xt - width(lbl, SMALL) / 2 > last_x + 16:
            out.append(
                text(
                    xt,
                    bottom + 42,
                    lbl,
                    SMALL,
                    tone="muted",
                    anchor="middle",
                    max_x=wide,
                )
            )
            last_x = xt + width(lbl, SMALL) / 2
    if x_ax.get("label"):
        arrow = " ←" if x_better == "lower" else " →"
        out.append(
            text(
                (left + right) / 2,
                bottom + 94,
                f"{x_ax['label']}{arrow}",
                SMALL,
                tone="muted",
                anchor="middle",
            )
        )
    if y_ax.get("label"):
        # Inside rotate(-90) (reading bottom-to-top), "← " points down and " →" points up.
        y_text = f"← {y_ax['label']}" if y_better == "lower" else f"{y_ax['label']} →"
        mid_y = (top + bottom) / 2
        out.append(
            f'<text x="34" y="{mid_y:.0f}" font-size="{SMALL}" text-anchor="middle" '
            f'transform="rotate(-90 34 {mid_y:.0f})" style="fill:var(--muted)">'
            f"{escape(y_text)}</text>"
        )

    # Budget lines & subtle feasible-region shading
    for b in budgets_raw:
        b_marks: list[str] = []
        bx = b.get("x")
        by = b.get("y")
        if bx is not None and by is not None:
            rx = left if x_better == "lower" else px(bx)
            rw = (px(bx) - left) if x_better == "lower" else (right - px(bx))
            ry = py(by) if y_better == "lower" else top
            rh = (bottom - py(by)) if y_better == "lower" else (py(by) - top)
            b_marks.append(
                f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{max(0, rw):.1f}" '
                f'height="{max(0, rh):.1f}" opacity="0.06" style="fill:var(--good)"/>'
            )
        elif bx is not None:
            rx = left if x_better == "lower" else px(bx)
            rw = (px(bx) - left) if x_better == "lower" else (right - px(bx))
            b_marks.append(
                f'<rect x="{rx:.1f}" y="{top:.1f}" width="{max(0, rw):.1f}" '
                f'height="{bottom - top:.1f}" opacity="0.05" style="fill:var(--good)"/>'
            )
        elif by is not None:
            ry = py(by) if y_better == "lower" else top
            rh = (bottom - py(by)) if y_better == "lower" else (py(by) - top)
            b_marks.append(
                f'<rect x="{left:.1f}" y="{ry:.1f}" width="{right - left:.1f}" '
                f'height="{max(0, rh):.1f}" opacity="0.05" style="fill:var(--good)"/>'
            )
        if bx is not None:
            xb = px(bx)
            b_marks.append(
                f'<path d="M{xb:.1f} {top:.0f}V{bottom:.0f}" stroke-width="3" '
                'stroke-dasharray="10 7" style="fill:none;stroke:var(--muted)"/>'
            )
            lbl = (
                f"{b['name']}: {number(bx, x_unit)}"
                if b.get("name")
                else number(bx, x_unit)
            )
            anchor = "end" if xb + width(lbl, SMALL) + 12 > right else "start"
            dx = -10 if anchor == "end" else 10
            b_marks.append(
                HALO
                + text(xb + dx, top + 28, lbl, SMALL, tone="muted", anchor=anchor)
                + "</g>"
            )
        if by is not None:
            yb = py(by)
            b_marks.append(
                f'<path d="M{left:.0f} {yb:.1f}H{right:.0f}" stroke-width="3" '
                'stroke-dasharray="10 7" style="fill:none;stroke:var(--muted)"/>'
            )
            lbl = (
                f"{b['name']}: {number(by, y_unit)}"
                if b.get("name")
                else number(by, y_unit)
            )
            b_marks.append(
                HALO
                + text(right - 8, yb - 10, lbl, SMALL, tone="muted", anchor="end")
                + "</g>"
            )
        out.append(group(b, b_marks))

    # Iso-slope reference curves clipped to plot box
    for iso in spec.get("iso") or []:
        if (
            not isinstance(iso, dict)
            or "slope" not in iso
            or not isinstance(iso.get("through"), list)
            or len(iso["through"]) != 2
        ):
            raise ChartError("iso: give {slope: ..., through: [x, y]}")
        slope_val = reals([iso["slope"]], "iso slope")[0]
        x0, y0 = reals(iso["through"], "iso through")
        if (x_log and x0 <= 0) or (y_log and y0 <= 0):
            raise ChartError(
                "iso: through coordinates must be above zero on a log axis"
            )
        # Sample 2 points in transformed coordinates and clip to [fx(x_lo), fx(x_hi)] x [fy(y_lo), fy(y_hi)]
        u0, v0 = fx(x0), fy(y0)
        u_lo, u_hi = fx(x_lo), fx(x_hi)
        v_lo, v_hi = fy(y_lo), fy(y_hi)
        pts_uv = []
        for u in (u_lo, u_hi):
            v = v0 + slope_val * (u - u0)
            if v_lo - 1e-9 <= v <= v_hi + 1e-9:
                pts_uv.append((u, v))
        if abs(slope_val) > 1e-12:
            for v in (v_lo, v_hi):
                u = u0 + (v - v0) / slope_val
                if u_lo - 1e-9 <= u <= u_hi + 1e-9:
                    pts_uv.append((u, v))
        # Deduplicate & sort by u
        uniq: list[tuple[float, float]] = []
        for u, v in sorted(pts_uv):
            if not uniq or abs(u - uniq[-1][0]) > 1e-6 or abs(v - uniq[-1][1]) > 1e-6:
                uniq.append((u, v))
        if len(uniq) >= 2:
            (ua, va), (ub, vb) = uniq[0], uniq[-1]
            xa = left + (ua - u_lo) / (u_hi - u_lo) * (right - left)
            ya = bottom - (va - v_lo) / (v_hi - v_lo) * (bottom - top)
            xb = left + (ub - u_lo) / (u_hi - u_lo) * (right - left)
            yb = bottom - (vb - v_lo) / (v_hi - v_lo) * (bottom - top)
            imarks = [
                f'<path d="M{xa:.1f} {ya:.1f}L{xb:.1f} {yb:.1f}" stroke-width="2.5" '
                'stroke-dasharray="6 8" style="fill:none;stroke:var(--muted)" opacity="0.65"/>'
            ]
            if iso.get("name"):
                imarks.append(
                    HALO
                    + text(
                        xb - 8,
                        max(top + 28, yb - 10),
                        iso["name"],
                        SMALL,
                        tone="muted",
                        anchor="end",
                    )
                    + "</g>"
                )
            out.append(group(iso, imarks))
        elif iso.get("id"):
            out.append(group(iso, []))

    # Pareto frontier step-line
    pts_meta = [
        (i, xs[i], ys[i], bool(rows[i].get("estimated"))) for i in range(len(rows))
    ]
    front_idx = _pareto_frontier(pts_meta, x_better, y_better)
    if spec.get("frontier", True) is not False:
        f_cfg = (
            spec.get("frontier")
            if isinstance(spec.get("frontier"), dict)
            else {"id": "frontier"}
        )
        front_pts = sorted(
            [(px(xs[i]), py(ys[i])) for i in front_idx], key=lambda p: p[0]
        )
        if front_pts:
            # Pad to len(rows) vertices so path command count stays constant across states
            while len(front_pts) < len(rows):
                front_pts.append(front_pts[-1])
            cmds = [f"M{front_pts[0][0]:.1f} {front_pts[0][1]:.1f}"]
            for x_next, y_next in front_pts[1:]:
                if x_better == "lower":
                    cmds.append(f"H{x_next:.1f}V{y_next:.1f}")
                else:
                    cmds.append(f"V{y_next:.1f}H{x_next:.1f}")
            out.append(
                group(
                    f_cfg,
                    [
                        f'<path d="{"".join(cmds)}" stroke-width="3.5" stroke-dasharray="10 6" '
                        'opacity="0.7" style="fill:none;stroke:var(--focus)"/>'
                    ],
                )
            )

    # Direct label placement with 8-direction collision avoidance
    point_coords = [(px(xs[i]), py(ys[i])) for i in range(len(rows))]
    placed_boxes: list[tuple[float, float, float, float]] = []
    collisions: list[str] = []

    def overlap_area(
        a: tuple[float, float, float, float], b: tuple[float, float, float, float]
    ) -> float:
        dx = min(a[2], b[2]) - max(a[0], b[0])
        dy = min(a[3], b[3]) - max(a[1], b[1])
        return max(0.0, dx) * max(0.0, dy)

    for i, row in enumerate(rows):
        cx, cy = point_coords[i]
        on_front = i in front_idx
        est = bool(row.get("estimated"))
        ink = color(row)
        r = 14.0 if on_front else 11.0
        if est:
            dash, style = "6 5", f"fill:#fff;stroke:{ink}"
            sw = 4.0
        elif on_front:
            dash, style = "none", f"fill:{ink};stroke:#fff"
            sw = 3.5
        else:
            dash, style = "none", f"fill:#fff;stroke:{ink}"
            sw = 4.0

        note = row.get("note") or ""
        w_name = width(row["name"], SMALL)
        w_note = width(note, SMALL - 4) if note else 0.0
        bw = max(w_name, w_note) + 8
        bh = 62.0 if note else 34.0
        # 8 candidate anchor offsets: (x_anchor_pos, y_text_baseline, anchor, box)
        cands = [
            (
                cx + r + 10,
                cy + 10,
                "start",
                (cx + r + 8, cy - 22, cx + r + 8 + bw, cy - 22 + bh),
            ),
            (
                cx,
                cy - r - 12 - (28 if note else 0),
                "middle",
                (cx - bw / 2, cy - r - 10 - bh, cx + bw / 2, cy - r - 10),
            ),
            (
                cx - r - 10,
                cy + 10,
                "end",
                (cx - r - 8 - bw, cy - 22, cx - r - 8, cy - 22 + bh),
            ),
            (
                cx,
                cy + r + 32,
                "middle",
                (cx - bw / 2, cy + r + 4, cx + bw / 2, cy + r + 4 + bh),
            ),
            (
                cx + r + 8,
                cy - r - 8 - (28 if note else 0),
                "start",
                (cx + r + 6, cy - r - 6 - bh, cx + r + 6 + bw, cy - r - 6),
            ),
            (
                cx + r + 8,
                cy + r + 30,
                "start",
                (cx + r + 6, cy + r + 2, cx + r + 6 + bw, cy + r + 2 + bh),
            ),
            (
                cx - r - 8,
                cy - r - 8 - (28 if note else 0),
                "end",
                (cx - r - 6 - bw, cy - r - 6 - bh, cx - r - 6, cy - r - 6),
            ),
            (
                cx - r - 8,
                cy + r + 30,
                "end",
                (cx - r - 6 - bw, cy + r + 2, cx - r - 6, cy + r + 2 + bh),
            ),
        ]
        best_cost = math.inf
        best = cands[0]
        for cand in cands:
            bx0, by0, bx1, by1 = cand[3]
            oob = (
                max(0.0, left - bx0) * 50
                + max(0.0, bx1 - right) * 50
                + max(0.0, top - by0) * 50
                + max(0.0, by1 - bottom) * 50
            )
            box_pen = sum(overlap_area(cand[3], pb) for pb in placed_boxes) * 4
            pt_pen = (
                sum(
                    overlap_area(cand[3], (ox - 16, oy - 16, ox + 16, oy + 16))
                    for j, (ox, oy) in enumerate(point_coords)
                    if j != i
                )
                * 8
            )
            cost = oob + box_pen + pt_pen
            if cost < best_cost:
                best_cost = cost
                best = cand
        bx0, by0, bx1, by1 = best[3]
        best_oob = (
            bx0 < left - 2 or bx1 > right + 2 or by0 < top - 2 or by1 > bottom + 2
        )
        if best_oob or any(overlap_area(best[3], pb) > 20 for pb in placed_boxes):
            collisions.append(row["name"])
        placed_boxes.append(best[3])
        tx, ty, anchor, _ = best
        lbl_marks = [
            text(
                tx,
                ty,
                row["name"],
                SMALL,
                weight=700 if on_front else 500,
                anchor=anchor,
            )
        ]
        if note:
            lbl_marks.append(
                text(tx, ty + 30, note, SMALL - 4, tone="muted", anchor=anchor)
            )
        marks = [
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" stroke-width="{sw:.1f}" '
            f'stroke-dasharray="{dash}" style="{style}"/>',
            HALO + "".join(lbl_marks) + "</g>",
        ]
        out.append(group(row, marks))
    return out, math.ceil(height), [], collisions


def _waterfall_levels_with_parents(
    rows: list[dict],
) -> list[tuple[float, float, float, bool, int | None]]:
    """Compute (prior, accu, delta, is_total, parent_idx) for every waterfall row."""
    levels: list[tuple[float, float, float, bool, int | None]] = []
    idx_by_id: dict[str, int] = {}
    running = 0.0
    for i, row in enumerate(rows):
        has_val = row.get("value") is not None
        has_delta = row.get("delta") is not None
        is_total = bool(row.get("total")) or (i == 0 and has_val and not has_delta)
        from_id = row.get("from")
        if from_id is not None:
            ref = str(from_id)
            if ref not in idx_by_id:
                raise ChartError(
                    f"{row['name']}: from: {ref!r} must name an earlier row id"
                )
            parent_idx: int | None = idx_by_id[ref]
            base = levels[parent_idx][1]
        else:
            parent_idx = i - 1 if i > 0 else None
            base = running
        if is_total:
            accu = float(reals([row["value"]], row["name"])[0]) if has_val else base
            levels.append((0.0, accu, accu, True, parent_idx))
            running = accu
        elif has_delta:
            delta = float(reals([row["delta"]], row["name"])[0])
            prior = base
            accu = prior + delta
            levels.append((prior, accu, delta, False, parent_idx))
            running = accu
        elif has_val:
            accu = float(reals([row["value"]], row["name"])[0])
            prior = base
            levels.append((prior, accu, accu - prior, False, parent_idx))
            running = accu
        else:
            raise ChartError(f"{row['name']}: give value: or delta: (or total: true)")
        if row.get("id"):
            idx_by_id[str(row["id"])] = i
    return levels


def _waterfall_levels(rows: list[dict]) -> list[tuple[float, float, float, bool]]:
    """Compute (prior, accu, delta, is_total) for every row of a waterfall bridge."""
    return [
        (prior, accu, delta, is_tot)
        for prior, accu, delta, is_tot, _ in _waterfall_levels_with_parents(rows)
    ]


def _wrap_two(words: str, max_w: float, size: float) -> tuple[str, str]:
    """Split a step label into at most two balanced lines when wider than its column."""
    if width(words, size) <= max_w or " " not in words:
        return words, ""
    parts = words.split()
    best = (words, "")
    best_max = math.inf
    for k in range(1, len(parts)):
        a, b = " ".join(parts[:k]), " ".join(parts[k:])
        m = max(width(a, size), width(b, size))
        if m < best_max:
            best_max = m
            best = (a, b)
    return best


def waterfall(
    spec: dict, layout: Layout
) -> tuple[list[str], int, list[str], list[str]]:
    """Floating prior -> accu delta bars with dashed connectors and start/end totals."""
    unit, rows, wide = spec.get("unit", ""), spec["rows"], layout.wide
    better = spec.get("better")
    axis = spec.get("y") or {}
    levels_p = _waterfall_levels_with_parents(rows)
    levels = [(p, a, d, t) for p, a, d, t, _ in levels_p]
    reference = spec.get("reference")
    extra = reals([reference.get("value")], "reference") if reference else []
    vals = [
        v
        for prior, accu, _, is_tot in levels
        for v in ([accu] if is_tot else [prior, accu])
    ]
    every = [*vals, *extra, *layout.also]
    span = (max(every) - min(every)) or abs(max(every)) or 1.0
    auto_lo = (
        0.0
        if min(every) >= 0 and min(every) < max(every) * 0.25
        else min(every) - span * 0.16
    )
    auto_hi = max(every) + span * 0.16
    low = axis.get("min", auto_lo)
    high = axis.get("max", auto_hi)
    if low > min(every) or high < max(every) or low >= high:
        raise ChartError(f"y: {low} to {high} does not hold every value")
    marks_y = ticks(low, high)
    shown_vals = [d if not is_tot else accu for _, accu, d, is_tot in levels]
    places = decimals(shown_vals + extra + [*layout.printed])

    left = max(width(number(t, unit), SMALL) for t in marks_y) + 24
    right, top, bottom = wide - 28, 54, 560
    col_w = (right - left) / len(rows)
    bar_w = min(130.0, col_w * 0.56)

    def py(v: float) -> float:
        return bottom - (v - low) / (high - low) * (bottom - top)

    out: list[str] = []
    for t in marks_y:
        yt = py(t)
        out.append(
            f'<path d="M{left:.0f} {yt:.1f}H{right:.0f}" stroke-width="2" style="stroke:var(--rule)"/>'
            + text(
                left - 14, yt + 10, number(t, unit), SMALL, tone="muted", anchor="end"
            )
        )
    if reference:
        yr = py(extra[0])
        words = f"{reference['name']}: {number(extra[0], unit, places)}"
        out.append(
            group(
                reference,
                [
                    f'<path d="M{left:.0f} {yr:.1f}H{right:.0f}" stroke-width="3" '
                    'stroke-dasharray="10 7" style="fill:none;stroke:var(--muted)"/>',
                    HALO
                    + text(right - 4, yr - 10, words, SMALL, tone="muted", anchor="end")
                    + "</g>",
                ],
            )
        )

    has_two_lines = any(
        width(r["name"], SMALL) > col_w - 14 and " " in r["name"] for r in rows
    )
    has_note = any(r.get("note") for r in rows)
    pat_prefix = f"wf-{hashlib.sha1((spec.get('title') or '').encode()).hexdigest()[:6]}"
    used_hatch_roles: list[str] = []
    for i, (row, (prior, accu, delta, is_tot, parent_idx)) in enumerate(
        zip(rows, levels_p, strict=True)
    ):
        cx = left + col_w * (i + 0.5)
        x0 = cx - bar_w / 2
        y_start = (
            py(0.0)
            if (is_tot and low <= 0 <= high)
            else (bottom if is_tot else py(prior))
        )
        y_end = py(accu)
        y_top, y_bot = min(y_start, y_end), max(y_start, y_end)
        bh = max(y_bot - y_top, 4.0)
        if row.get("role"):
            role = row["role"]
            if role not in ROLES:
                raise ChartError(f"role {role!r}: use {', '.join(ROLES)}")
        elif is_tot:
            role = "context"
        elif better == "lower":
            role = "good" if delta < 0 else "wrong" if delta > 0 else "context"
        elif better == "higher":
            role = "good" if delta > 0 else "wrong" if delta < 0 else "context"
        else:
            role = "focus" if delta >= 0 else "rival"
        ink = f"var(--{role})"
        est = bool(row.get("estimated"))
        if est:
            bar_style = f"fill:#fff;stroke:{ink}"
            bar_dash = "10 7"
            bar_sw = "4"
        elif is_tot:
            bar_style = f"fill:{ink};stroke:none"
            bar_dash = "none"
            bar_sw = "0"
        else:
            if role not in used_hatch_roles:
                used_hatch_roles.append(role)
            bar_style = f"fill:url(#{pat_prefix}-{role});stroke:{ink}"
            bar_dash = "none"
            bar_sw = "2.5"

        # Dashed connector from this bar's parent end level to this bar's left edge
        if parent_idx is not None:
            px_right = left + col_w * (parent_idx + 0.5) + bar_w / 2
            y_conn = py(levels[parent_idx][1])
            conn = (
                f'<path d="M{px_right:.1f} {y_conn:.1f}H{x0:.1f}" '
                'stroke-width="2.5" stroke-dasharray="6 5" opacity="1" '
                'style="fill:none;stroke:var(--muted)"/>'
            )
        else:
            conn = (
                f'<path d="M{x0:.1f} {y_end:.1f}H{x0:.1f}" '
                'stroke-width="2.5" stroke-dasharray="6 5" opacity="0" '
                'style="fill:none;stroke:var(--muted)"/>'
            )

        if is_tot:
            lbl = number(accu, unit, places)
            ly = y_top - 12
            tone = "ink"
        else:
            sign = "+" if delta > 0 else "−" if delta < 0 else ""
            lbl = f"{sign}{number(abs(delta), unit, places)}"
            ly = (y_top - 12) if (delta >= 0 or y_bot + 36 > bottom) else (y_bot + 34)
            tone = role if role in ("good", "worse", "wrong", "focus") else "ink"

        line1, line2 = _wrap_two(row["name"], col_w - 14, SMALL)
        x_labels = [text(cx, bottom + 38, line1, SMALL, weight=600, anchor="middle")]
        if has_two_lines:
            x_labels.append(
                text(cx, bottom + 72, line2, SMALL, weight=600, anchor="middle")
            )
        if has_note:
            ny = bottom + (104 if has_two_lines else 70)
            x_labels.append(
                text(
                    cx,
                    ny,
                    row.get("note", ""),
                    SMALL - 4,
                    tone="muted",
                    anchor="middle",
                )
            )
        marks = [
            f'<rect x="{x0:.1f}" y="{y_top:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" '
            f'rx="5" stroke-width="{bar_sw}" stroke-dasharray="{bar_dash}" style="{bar_style}"/>',
        ]
        # Tasteful zigzag break across truncated total bars when the y-axis omits 0
        if is_tot and not est and (low > 0 or high < 0) and bh >= 18.0:
            x_l, x_r = x0 - 2.0, x0 + bar_w + 2.0
            n_half = 8
            step = (x_r - x_l) / n_half
            amp = 3.6 if bh >= 34.0 else 2.4
            gap = 5.5 if bh >= 34.0 else 3.8
            yc = (
                (y_bot - 18.0 if bh >= 40.0 else y_bot - bh * 0.35)
                if low > 0
                else (y_top + 18.0 if bh >= 40.0 else y_top + bh * 0.35)
            )
            xs = [x_l + k * step for k in range(n_half + 1)]
            offs = [0.0 if k in (0, n_half) else (amp if k % 2 else -amp) for k in range(n_half + 1)]
            top_pts = " ".join(f"{x:.1f} {yc - gap / 2 + o:.1f}" for x, o in zip(xs, offs, strict=True))
            bot_pts = " ".join(f"{x:.1f} {yc + gap / 2 + o:.1f}" for x, o in zip(reversed(xs), reversed(offs), strict=True))
            marks.append(f'<path d="M{top_pts} L{bot_pts} Z" style="fill:#fff;stroke:none"/>')
        marks.extend(
            [
                conn,
                HALO
                + text(cx, ly, lbl, SMALL, weight=700, tone=tone, anchor="middle")
                + "</g>",
                *x_labels,
            ]
        )
        out.append(group(row, marks))

    if used_hatch_roles:
        hatches = "".join(
            f'<pattern id="{pat_prefix}-{r}" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            f'<path d="M0 0h12v12H0z" style="fill:var(--{r})" fill-opacity="0.18"/>'
            f'<line x1="0" y1="0" x2="0" y2="12" stroke-width="5" style="stroke:var(--{r})" stroke-opacity="0.62"/>'
            "</pattern>"
            for r in used_hatch_roles
        )
        out.insert(0, f"<defs>{hatches}</defs>")

    foot = 56 + (34 if has_two_lines else 0) + (32 if has_note else 0)
    return out, math.ceil(bottom + foot), [], []


def slope(spec: dict, layout: Layout) -> tuple[list[str], int, list[str], list[str]]:
    """Two-column slopegraph for paired before/after or rank-crossing comparisons."""
    unit, rows, wide = spec.get("unit", ""), spec["rows"], layout.wide
    series = spec.get("series") or []
    if len(series) != 2:
        raise ChartError("slope: give exactly two series (left and right columns)")
    s0, s1 = series[0], series[1]
    scale = spec.get("scale") or {}
    better = spec.get("better")
    pairs = [
        (
            spanned(r["values"][s0["id"]], r["name"])[0],
            spanned(r["values"][s1["id"]], r["name"])[0],
        )
        for r in rows
    ]
    every = [v for pair in pairs for v in pair] + [*layout.also]
    places = decimals(every + [*layout.printed])
    low = scale.get("min", min(every))
    high = scale.get("max", max(every))
    if low > min(every) or high < max(every) or low >= high:
        raise ChartError(f"scale: {low} to {high} does not hold every value")

    pad_v = (high - low) * 0.06 if "min" not in scale and "max" not in scale else 0.0
    lo_d, hi_d = low - pad_v, high + pad_v
    widest_val = max(
        width(number(v, unit, places), SMALL) for v in (*every, *layout.printed)
    )
    widest_name = max(width(r["name"], SMALL) for r in rows)
    lbl_w = widest_name + widest_val + width("  ", SMALL)
    x0 = min(lbl_w + 36, wide * 0.36)
    x1 = wide - min(lbl_w + 36, wide * 0.36)
    top, bottom = 74.0, max(440.0, 74.0 + len(rows) * 76.0)

    def py(v: float) -> float:
        return bottom - (v - lo_d) / (hi_d - lo_d) * (bottom - top)

    out: list[str] = [
        text(x0, 36, s0["name"], NAME, weight=700, anchor="middle"),
        text(x1, 36, s1["name"], NAME, weight=700, anchor="middle"),
        f'<path d="M{x0:.1f} {top - 12:.0f}V{bottom + 12:.0f}" stroke-width="2" style="stroke:var(--rule)"/>',
        f'<path d="M{x1:.1f} {top - 12:.0f}V{bottom + 12:.0f}" stroke-width="2" style="stroke:var(--rule)"/>',
    ]
    y0_raw = [py(p[0]) for p in pairs]
    y1_raw = [py(p[1]) for p in pairs]
    y0_lbl = spread(y0_raw, 42, top, bottom)
    y1_lbl = spread(y1_raw, 42, top, bottom)

    for row, (v0, v1), ya, yb, lya, lyb in zip(
        rows, pairs, y0_raw, y1_raw, y0_lbl, y1_lbl, strict=True
    ):
        if row.get("role"):
            role = row["role"]
            if role not in ROLES:
                raise ChartError(f"role {role!r}: use {', '.join(ROLES)}")
        elif better == "lower":
            role = "good" if v1 < v0 else "wrong" if v1 > v0 else "context"
        elif better == "higher":
            role = "good" if v1 > v0 else "wrong" if v1 < v0 else "context"
        else:
            role = "focus"
        ink = f"var(--{role})"
        w_line = 6 if role == "focus" else 4
        marks = [
            f'<path d="M{x0:.1f} {ya:.1f}L{x1:.1f} {yb:.1f}" stroke-width="{w_line}" '
            f'stroke-linecap="round" style="fill:none;stroke:{ink}"/>',
            f'<circle cx="{x0:.1f}" cy="{ya:.1f}" r="9" style="fill:{ink};stroke:#fff" stroke-width="3"/>',
            f'<circle cx="{x1:.1f}" cy="{yb:.1f}" r="9" style="fill:{ink};stroke:#fff" stroke-width="3"/>',
            text(
                x0 - 18,
                lya + 10,
                f"{row['name']}  {number(v0, unit, places)}",
                SMALL,
                weight=600 if role == "focus" else 400,
                anchor="end",
            ),
            text(
                x1 + 18,
                lyb + 10,
                f"{number(v1, unit, places)}  {row['name']}",
                SMALL,
                weight=700 if role == "focus" else 400,
                anchor="start",
            ),
        ]
        out.append(group(row, marks))
    return out, math.ceil(bottom + 32), [], []


def stacked(spec: dict, layout: Layout) -> tuple[list[str], int, list[str], list[str]]:
    """Horizontal stacked bars: mode parts | 100% | diverging (win/tie/loss)."""
    unit, rows, wide = spec.get("unit", ""), spec["rows"], layout.wide
    series = spec["series"]
    mode = spec.get("mode") or "parts"
    if mode not in ("parts", "100%", "diverging"):
        raise ChartError("mode: use parts, 100%, or diverging")
    if len(series) > 5:
        raise ChartError("series: at most five stacked segments; split or group them")
    distinct(series)

    raw_rows = [
        [
            float(
                reals(
                    [
                        r["values"][s["id"]],
                    ],
                    f"{r['name']}.{s['id']}",
                )[0]
            )
            for s in series
        ]
        for r in rows
    ]
    if any(v < 0 for vals in raw_rows for v in vals):
        raise ChartError("stacked: every segment value must be zero or above")

    if mode == "100%":
        norm_rows = []
        for vals in raw_rows:
            total = sum(vals) or 1.0
            norm_rows.append([round(100.0 * v / total, 1) for v in vals])
        eff_unit = unit or "%"
    elif mode == "diverging":
        # Normalize to % when unit is % and rows don't sum to 100; otherwise keep raw values
        norm_rows = []
        for vals in raw_rows:
            total = sum(vals) or 1.0
            if unit == "%" and abs(total - 100.0) > 1.5:
                norm_rows.append([round(100.0 * v / total, 1) for v in vals])
            else:
                norm_rows.append(vals)
        eff_unit = unit
    else:
        norm_rows = raw_rows
        eff_unit = unit

    places = decimals([v for vals in norm_rows for v in vals] + [*layout.printed])
    left = min(naming(rows) + 40, wide * 0.42)
    if layout.column is not None:
        left = layout.column + 4
    right = wide - 32
    has_note = any(r.get("note") for r in rows)
    has_groups = any(r.get("group") for r in rows)
    pitch = min(124 if has_note else 96, 640 / len(rows))
    if layout.named:
        fitting(rows, left, pitch)
    thick = min(48.0, pitch * 0.54)

    out: list[str] = []
    # Compact legend strip above bars
    lx = left
    for s in series:
        out.append(
            f'<rect x="{lx:.1f}" y="6" width="22" height="22" rx="4" style="fill:{color(s)}"/>'
            + text(lx + 30, 27, s["name"], SMALL)
        )
        lx += width(s["name"], SMALL) + 64
    top = 54.0
    centers, headers, bottom = row_positions(rows, top, pitch, layout.slots)
    out += group_header_marks(headers, wide, layout)

    if mode == "diverging":
        n = len(series)
        mid_i = n // 2 if n % 2 == 1 else -1

        def seg_bounds(vals: list[float]) -> list[tuple[float, float]]:
            if mid_i >= 0:
                half = vals[mid_i] / 2.0
                bounds = [(0.0, 0.0)] * n
                bounds[mid_i] = (-half, half)
                cur = -half
                for k in range(mid_i - 1, -1, -1):
                    bounds[k] = (cur - vals[k], cur)
                    cur -= vals[k]
                cur = half
                for k in range(mid_i + 1, n):
                    bounds[k] = (cur, cur + vals[k])
                    cur += vals[k]
                return bounds
            split = n // 2
            bounds = [(0.0, 0.0)] * n
            cur = 0.0
            for k in range(split - 1, -1, -1):
                bounds[k] = (cur - vals[k], cur)
                cur -= vals[k]
            cur = 0.0
            for k in range(split, n):
                bounds[k] = (cur, cur + vals[k])
                cur += vals[k]
            return bounds

        all_bounds = [seg_bounds(vals) for vals in norm_rows]
        max_neg = max(
            [abs(b[0]) for row_b in all_bounds for b in row_b]
            + ([layout.also_neg] if layout.also_neg else [])
            + [1.0]
        )
        max_pos = max(
            [max(0.0, b[1]) for row_b in all_bounds for b in row_b]
            + ([layout.also_pos] if layout.also_pos else [])
            + [1.0]
        )
        # Keep symmetric padding for outside labels on outer segments
        pad_side = 70.0
        plot_l, plot_r = left + pad_side, right - pad_side
        scale_span = max_neg + max_pos
        zero_x = plot_l + (max_neg / scale_span) * (plot_r - plot_l)

        def sx(v: float) -> float:
            return zero_x + (v / scale_span) * (plot_r - plot_l)

        out.append(
            f'<path d="M{zero_x:.1f} {top - 6:.0f}V{bottom + 6:.0f}" stroke-width="2.5" '
            'style="stroke:var(--ink)" opacity="0.45"/>'
        )
    else:
        raw_max = spec.get("max")
        row_max = max(sum(v) for v in norm_rows)
        if raw_max is not None:
            if raw_max <= 0 or raw_max < row_max:
                raise ChartError(f"max: {raw_max} is below the largest row sum")
        max_sum = float(raw_max or (100.0 if mode == "100%" else row_max) or 1.0)
        if layout.also:
            max_sum = max(max_sum, max(layout.also))
        plot_l, plot_r = left, right - 64

        def sx(v: float) -> float:
            return plot_l + (v / max_sum) * (plot_r - plot_l)

        out.append(
            f'<path d="M{plot_l:.1f} {top:.0f}V{bottom:.0f}" stroke-width="2" style="stroke:var(--rule)"/>'
        )
        all_bounds = []
        for vals in norm_rows:
            cur = 0.0
            row_b = []
            for v in vals:
                row_b.append((cur, cur + v))
                cur += v
            all_bounds.append(row_b)

    indent = 22.0 if has_groups else 0.0
    for row, vals, bounds, middle in zip(
        rows, norm_rows, all_bounds, centers, strict=True
    ):
        marks = naming_marks(row, middle, layout, indent if row.get("group") else 0.0)
        for k, (s, val, (v0, v1)) in enumerate(zip(series, vals, bounds, strict=True)):
            x0, x1 = sx(v0), sx(v1)
            seg_w = max(0.0, x1 - x0)
            lbl = number(val, eff_unit, places)
            lbl_w = width(lbl, SMALL - 2)
            fits_inside = seg_w >= lbl_w + 18 and val > 0
            if fits_inside:
                tx = optical_center_x((x0 + x1) / 2, lbl, SMALL - 2, max_x=x1 - 2)
                anchor, fill_t, op = "middle", "#fff", "1"
            elif k == 0 and mode == "diverging" and val > 0:
                tx, anchor, fill_t, op = x0 - 10, "end", "var(--ink)", "1"
            elif k == len(series) - 1 and val > 0:
                tx, anchor, fill_t, op = x1 + 10, "start", "var(--ink)", "1"
            else:
                tx, anchor, fill_t, op = (x0 + x1) / 2, "middle", "#fff", "0"
            marks.append(
                f'<g data-part="{escape(str(s["id"]))}">'
                f'<rect x="{x0:.1f}" y="{middle - thick / 2:.1f}" width="{seg_w:.1f}" '
                f'height="{thick:.1f}" rx="3" style="fill:{color(s)}"/>'
                f'<text x="{tx:.0f}" y="{middle + 10:.0f}" font-size="{SMALL - 2}" '
                f'font-weight="600" text-anchor="{anchor}" opacity="{op}" '
                f'style="fill:{fill_t}">{escape(lbl)}</text></g>'
            )
        out.append(group(row, marks))
    return out, math.ceil(bottom + 24), [], row_collisions(rows, pitch, layout.slots)


def read(source: str) -> dict:
    """The numbers of one `.chart` block, checked and in one spelling."""
    try:
        import yaml
    except ImportError as error:
        raise ChartError("reading a chart needs PyYAML in this Python") from error
    try:
        spec = yaml.safe_load(source)
    except yaml.YAMLError as error:
        raise ChartError(f"not YAML: {' '.join(str(error).split())[:200]}") from error
    form = spec.get("form") if isinstance(spec, dict) else None
    if form not in KEYS:
        raise ChartError(f"form: use one of {', '.join(KEYS)}")
    unknown = set(spec) - KEYS[form]
    if unknown:
        raise ChartError(f"{', '.join(sorted(unknown))}: not a key of {form}")
    for key, kind, words in (
        ("max", (int, float), "a number"),
        ("scale", dict, "{min: ..., max: ...}"),
    ):
        given = spec.get(key)
        if given is None:
            continue
        ends = given.values() if isinstance(given, dict) else []
        if (
            not isinstance(given, kind)
            or (isinstance(given, dict) and set(given) - {"min", "max"})
            or not all(isinstance(end, (int, float)) for end in ends)
        ):
            raise ChartError(f"{key}: give {words}")
    if form in ("lines", "waterfall"):
        given = spec.get("y")
        if given is not None and (
            not isinstance(given, dict)
            or set(given) - {"min", "max"}
            or not all(isinstance(end, (int, float)) for end in given.values())
        ):
            raise ChartError(
                "y: give {min: ..., max: ...}; name the measure in the title"
            )
    spec["unit"] = str(spec.get("unit") or "")
    if spec.get("better") not in (None, "lower", "higher"):
        raise ChartError("better: say lower or higher")
    items = spec.get("series" if form == "lines" else "rows")
    if not isinstance(items, list) or not items:
        raise ChartError(
            f"{form} needs a list of {'series' if form == 'lines' else 'rows'}"
        )
    beside = (
        spec.get("series") if form in ("dots", "dumbbell", "slope", "stacked") else None
    )
    if beside is not None and not isinstance(beside, list):
        raise ChartError("series: give a list")
    reference = [spec["reference"]] if spec.get("reference") else []
    for item in [*items, *(beside or []), *reference]:
        if not isinstance(item, dict) or not item.get("name"):
            raise ChartError("every series, row and reference needs a name")
        item["name"] = str(item["name"])
        stray = set(item) - ITEM_KEYS
        if stray:  # an unquoted comma in a name ends the name and starts a key
            raise ChartError(
                f"{item['name']}: {', '.join(map(str, stray))} is not a key; "
                "quote a name that has a comma"
            )
        for key in {"id", "note", "group"} & set(item):
            item[key] = "" if item[key] is None else str(item[key])
        if item.get("from") is not None and (form != "waterfall" or item not in items):
            raise ChartError(f"{item['name']}: from: is only supported on waterfall rows")
        if item.get("estimated") and (
            form in ("lines", "slope", "stacked") or item not in items
        ):
            raise ChartError(f"{item['name']}: estimated is not supported on {form}")
        if not isinstance(item.get("labels", []), list):
            raise ChartError(f"{item['name']}: labels: give a list, as [1, 5]")
    shapes(spec)
    return spec


def shapes(spec: dict) -> None:
    """Refuse items whose numbers are not in the shape that everything after relies on."""
    form = spec["form"]
    if form == "lines":
        for item in spec["series"]:
            given = item.get("points")
            if not isinstance(given, dict) or len(given) < 2:
                raise ChartError("points: give at least two, as {x: y, x: y}")
            if spec.get("log") and min(reals(given, "points")) <= 0:
                raise ChartError("log: every x must be above zero")
        return
    if form == "pareto":
        for row in spec["rows"]:
            if row.get("x") is None or row.get("y") is None:
                raise ChartError(f"{row['name']}: pareto row needs x: and y:")
        return
    if form == "waterfall":
        _waterfall_levels(spec["rows"])
        return
    if form in ("dumbbell", "slope", "stacked") and not spec.get("series"):
        raise ChartError(f"{form}: give a list of series:")
    series = spec.get("series")
    if series and not all(s.get("id") for s in series):
        raise ChartError("series: each needs an id, which the rows' values name")
    known = [s["id"] for s in series or []]
    for row in spec["rows"]:
        values = row.get("values")
        if not series:
            if values is not None:
                raise ChartError(
                    f"{row['name']}: values goes with series:; give one value:, "
                    "or in dots [value, lowest, highest]"
                )
            continue
        if isinstance(values, dict):
            values = row["values"] = {str(k): v for k, v in values.items()}
        if not isinstance(values, dict) or not values or set(values) - set(known):
            raise ChartError(f"{row['name']}: values must be {{{', '.join(known)}}}")
        if form in ("slope", "stacked") and set(values) != set(known):
            raise ChartError(
                f"{row['name']}: {form} requires every series {{{', '.join(known)}}}"
            )


def posed(spec: dict) -> list[tuple[dict, tuple[int, ...]]]:
    """The chart at its start and in each state, with where its rows then stand.

    A state says what changes from the one before it.
    """
    form = spec["form"]
    if form == "lines":
        series = spec.get("series") or []
        known = [s.get("id") for s in series]
        out = [(spec, tuple(range(len(series))))]
        states = spec.get("states")
        if states is None:
            return out
        if not isinstance(states, dict) or not states or START in states:
            raise ChartError(
                "states: give {name: {series id: {x: y, ...}}}; `start` is taken"
            )
        for name, change in states.items():
            if not isinstance(change, dict) or not change:
                raise ChartError(f"states: {name}: give {{series id: {{x: y, ...}}}}")
            cur = copy.deepcopy(out[-1][0])
            for ident, pts in change.items():
                ident = str(ident)
                if ident not in known:
                    raise ChartError(f"states: {name}: no series has the id {ident}")
                if not isinstance(pts, dict) or not pts:
                    raise ChartError(f"states: {name}: {ident}: give {{x: y, ...}}")
                cur["series"][known.index(ident)]["points"] |= pts
            out.append((cur, out[-1][1]))
        return out
    rows = spec.get("rows") or []
    known = [row.get("id") for row in rows]
    out = [(spec, tuple(range(len(rows))))]
    states = spec.get("states")
    if states is None:
        return out
    if not isinstance(states, dict) or not states or START in states:
        raise ChartError("states: give {name: {row id: new value}}; `start` is taken")
    for name, change in states.items():
        if not isinstance(change, dict) or not change:
            raise ChartError(f"states: {name}: give {{row id: new value}}")
        spec, slots = copy.deepcopy(out[-1][0]), out[-1][1]
        change = {str(k): v for k, v in change.items()}
        order = change.pop("order", None)
        if order is not None:
            order = [str(i) for i in order] if isinstance(order, list) else []
            if sorted(order) != sorted(map(str, known)):
                raise ChartError(f"states: {name}: order must name every row id once")
            slots = tuple(order.index(ident) for ident in known)
        for ident, value in change.items():
            if ident not in known:
                raise ChartError(f"states: {name}: no row has the id {ident}")
            row = spec["rows"][known.index(ident)]
            if form == "pareto":
                if not isinstance(value, dict) or not (
                    set(value) <= {"x", "y"} and value
                ):
                    raise ChartError(
                        f"states: {name}: {ident}: give {{x: ..., y: ...}}"
                    )
                row |= value
            elif form == "waterfall":
                if isinstance(value, dict):
                    if not (set(value) <= {"value", "delta"} and value):
                        raise ChartError(
                            f"states: {name}: {ident}: give {{delta: ...}} or a number"
                        )
                    if "value" in value and "delta" not in value:
                        row.pop("delta", None)
                    elif "delta" in value and "value" not in value:
                        row.pop("value", None)
                    row |= value
                elif "delta" in row and not row.get("total"):
                    row["delta"] = value
                else:
                    row["value"] = value
            elif spec.get("series"):
                if not isinstance(value, dict) or set(value) - set(row["values"]):
                    raise ChartError(
                        f"states: {name}: {ident}: give {{series id: value}}"
                    )
                row["values"] |= value
            else:
                row["value"] = value
        out.append((spec, slots))
    return out


def values_of(spec: dict) -> dict[tuple[str | None, str | None], float]:
    """Each value a chart of rows shows, by its row and series."""
    found = {}
    form = spec["form"]
    if form == "pareto":
        for row in spec.get("rows") or []:
            found[row.get("id"), "x"] = row.get("x")
            found[row.get("id"), "y"] = row.get("y")
        return found
    if form == "waterfall":
        for row, (_, accu, delta, is_tot) in zip(
            spec["rows"], _waterfall_levels(spec["rows"]), strict=True
        ):
            found[row.get("id"), None] = accu if is_tot else delta
        return found
    for row in spec.get("rows") or []:
        for series, value in (row.get("values") or {None: row.get("value")}).items():
            found[row.get("id"), series] = (
                value[0] if isinstance(value, list) else value
            )
    return found


DRAWERS = {
    "bars": bars,
    "lines": lines,
    "dots": dots,
    "dumbbell": dots,
    "slope": slope,
    "pareto": pareto,
    "waterfall": waterfall,
    "stacked": stacked,
}


def compose(spec: dict, layout: Layout) -> tuple[str, list[str], list[str]]:
    """The drawing of one state, with its title."""
    body, height, crowded, collisions = DRAWERS[spec["form"]](spec, layout)
    title, better = spec.get("title"), spec.get("better")
    above = []
    if title:
        if layout.wide < WIDTH and width(title, NAME) > layout.wide:
            raise ChartError(f"title: shorten “{title}” to fit beside the others")
        above.append(text(0, 36, title, NAME, weight=600))
    if better:
        aside = width(title, NAME) + 30 if title else 0
        words = f"{better} is better"
        below = title and aside + width(words, SMALL) > layout.wide
        spot = (0, 78) if below else (aside, 36)
        above.append(text(*spot, words, SMALL, tone="muted"))
    if layout.heading:  # a chart with no title of its own leaves room for the others'
        body = [
            *above,
            f'<g transform="translate(0 {layout.heading})">',
            *body,
            "</g>",
        ]
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" class="chart" '
        f'viewBox="0 0 {layout.wide:.0f} {height + layout.heading}" '
        f'style="font-family:var(--font-chart, var(--sans))">{"".join(body)}</svg>'
    )
    return svg, crowded, collisions


def heading(spec: dict, wide: float) -> int:
    title, better = spec.get("title"), spec.get("better")
    if title and better:
        long = width(title, NAME) + 30 + width("higher is better", SMALL)
        return 74 if long <= wide else 112
    return 74 if title or better else 0


def moving(spec: dict, svgs: list[str]) -> tuple[str, Motion]:
    try:
        aligned = reconcile(svgs)
        found = changes(aligned)
    except MotionError as error:
        raise ChartError(
            f"states: a mark or a range is in one state and not in another: {error}"
        ) from error
    return aligned[-1], Motion(
        (START, *map(str, spec["states"])),
        tuple(range(len(aligned))),
        found,
        stages=staged_windows(found),
    )


def winners(items: list[dict], values: list[float], better: str | None) -> list[bool]:
    """Which values to set in bold: the best, or all where nothing is said to be better.

    An estimate cannot win over what was measured.
    """
    real = [v for i, v in zip(items, values, strict=True) if not i.get("estimated")]
    if not better:
        return [True] * len(values)
    if not real:
        return [False] * len(values)
    best = (min if better == "lower" else max)(real)
    return [
        v == best and not i.get("estimated") for i, v in zip(items, values, strict=True)
    ]


def finish(spec: dict, layout: Layout) -> Chart:
    """Draw a chart that has been read, in every state it has."""
    poses = posed(spec)
    values = [values_of(pose) for pose, _ in poses]
    layout = replace(layout, heading=layout.heading or heading(spec, layout.wide))
    if len(poses) > 1:
        moved = {k: v for k, v in values[0].items() if any(at[k] != v for at in values)}
        ends = [e for pose, _ in poses for e in extent(pose)]
        ends_x = (
            reals(
                [r.get("x") for pose, _ in poses for r in pose["rows"]],
                "pareto states x",
            )
            if spec["form"] == "pareto"
            else []
        )
        written = [v for pose, _ in poses for v in printed(pose)]
        also_neg = layout.also_neg
        also_pos = layout.also_pos
        delta_col = layout.delta_col
        if spec["form"] == "stacked" and (spec.get("mode") or "parts") == "diverging":
            sids = [s["id"] for s in spec["series"]]
            n_s = len(sids)
            mid_i = n_s // 2 if n_s % 2 == 1 else -1
            for pose, _ in poses:
                for row in pose["rows"]:
                    vals = [
                        reals([row["values"][sid]], f"{row['name']}.{sid}")[0]
                        for sid in sids
                    ]
                    tot = sum(vals) or 1.0
                    if spec.get("unit") == "%" and abs(tot - 100.0) > 1.5:
                        vals = [100.0 * v / tot for v in vals]
                    if mid_i >= 0:
                        neg = vals[mid_i] / 2.0 + sum(vals[:mid_i])
                        pos = vals[mid_i] / 2.0 + sum(vals[mid_i + 1 :])
                    else:
                        neg = sum(vals[: n_s // 2])
                        pos = sum(vals[n_s // 2 :])
                    also_neg = max(also_neg, neg)
                    also_pos = max(also_pos, pos)
        if spec["form"] in ("dots", "dumbbell") and (
            spec["form"] == "dumbbell" or spec.get("connect")
        ):
            raw_c = spec.get("connect")
            series_list = spec.get("series") or []
            if (spec["form"] == "dumbbell" and raw_c is None) or raw_c is True:
                if len(series_list) < 2:
                    raise ChartError(
                        f"{spec['form']}: connect needs at least two series"
                    )
                c_pair = (series_list[0]["id"], series_list[1]["id"])
            elif isinstance(raw_c, list) and len(raw_c) == 2:
                c_pair = (str(raw_c[0]), str(raw_c[1]))
            else:
                raise ChartError("connect: use true or [from_id, to_id]")
            places_all = decimals(written) if written else 0
            u = spec.get("unit", "")
            for pose, _ in poses:
                for row in pose["rows"]:
                    rv = row.get("values") or {}
                    if isinstance(rv, dict) and c_pair[0] in rv and c_pair[1] in rv:
                        v0 = spanned(rv[c_pair[0]], row["name"])[0]
                        v1 = spanned(rv[c_pair[1]], row["name"])[0]
                        d = v1 - v0
                        w_txt = f"{'+' if d > 0 else '−' if d < 0 else ''}{number(abs(d), u, places_all)}"
                        delta_col = max(delta_col, width(w_txt, SMALL) + 44)
        across = layout.across
        trail = layout.trail
        if spec["form"] == "lines":
            if across is None:
                xs_all = [
                    x
                    for pose, _ in poses
                    for s in pose["series"]
                    for x in reals(s["points"], "points")
                ]
                across = (min(xs_all), max(xs_all))
            trail = max(trail, *(trailing(pose) for pose, _ in poses))
        layout = replace(
            layout,
            also=(*layout.also, *ends),
            also_x=(*layout.also_x, *ends_x),
            also_neg=also_neg,
            also_pos=also_pos,
            delta_col=delta_col,
            across=across,
            trail=trail,
            printed=(*layout.printed, *written),
            first=moved,
        )
    drawn = [compose(pose, replace(layout, slots=slots)) for pose, slots in poses]
    svgs = [svg for svg, _, _ in drawn]

    def ids(of: list[dict] | None) -> frozenset[str]:
        return frozenset(item["id"] for item in of or [] if item.get("id"))

    def focus_ids(of: list[dict] | None) -> frozenset[str]:
        return frozenset(
            item["id"]
            for item in of or []
            if item.get("id") and item.get("role") == "focus"
        )

    reference = [spec["reference"]] if spec.get("reference") else []
    extra_parts: list[dict] = []
    if spec["form"] == "pareto":
        b_raw = spec.get("budgets") or ([spec["budget"]] if spec.get("budget") else [])
        if isinstance(b_raw, dict):
            b_raw = [b_raw]
        extra_parts += list(b_raw) + list(spec.get("iso") or [])
        if spec.get("frontier", True) is not False:
            f_cfg = (
                spec.get("frontier")
                if isinstance(spec.get("frontier"), dict)
                else {"id": "frontier"}
            )
            extra_parts.append(f_cfg)
    final_svg, motion = moving(spec, svgs) if len(poses) > 1 else (svgs[-1], None)
    return Chart(
        final_svg,
        str(spec.get("alt") or ""),
        frozenset() if spec["form"] == "slope" else ids(spec.get("series")),
        ids([*(spec.get("rows") or []), *reference]),
        tuple(dict.fromkeys(name for _, crowd, _ in drawn for name in crowd)),
        str((spec.get("reference") or {}).get("id") or ""),
        motion,
        layout.wide,
        focus_ids(spec.get("series")) | focus_ids(spec.get("rows")),
        tuple(dict.fromkeys(name for _, _, coll in drawn for name in coll)),
        ids(extra_parts),
    )


def draw(source: str) -> Chart:
    """Draw one `.chart` block."""
    return finish(read(source), Layout())


def extent(spec: dict) -> list[float]:
    """Every value a chart must have room for, its ranges and reference too."""
    form = spec["form"]
    if form == "lines":
        given = [v for s in spec["series"] for v in (s.get("points") or {}).values()]
    elif form == "pareto":
        given = [row["y"] for row in spec["rows"]]
    elif form == "waterfall":
        given = [
            v
            for prior, accu, _, is_tot in _waterfall_levels(spec["rows"])
            for v in ([accu] if is_tot else [prior, accu])
        ]
    elif form == "stacked":
        mode = spec.get("mode") or "parts"
        if mode == "100%":
            return [0.0, 100.0]
        given = [sum(row["values"].values()) for row in spec["rows"]]
    else:
        given = [
            v
            for row in spec["rows"]
            for v in (row.get("values") or {None: row.get("value")}).values()
        ]
    flat = [v for one in given for v in (one if isinstance(one, list) else [one])]
    if spec.get("reference") and "value" in spec["reference"]:
        flat.append(spec["reference"].get("value"))
    return reals(flat, "values")


def printed(spec: dict) -> list[float]:
    """The values that bars and dots have written beside them, without their ranges."""
    form = spec["form"]
    if form == "pareto":
        return []
    if form == "waterfall":
        values = [
            accu if is_tot else delta
            for _, accu, delta, is_tot in _waterfall_levels(spec["rows"])
        ]
        if spec.get("reference") and "value" in spec["reference"]:
            values.append(spec["reference"]["value"])
        return reals(values, "values")
    given = [
        v
        for row in spec.get("rows") or []
        for v in (row["values"].values() if spec.get("series") else [row.get("value")])
    ]
    values = [v[0] if isinstance(v, list) and v else v for v in given]
    if spec.get("reference") and "value" in spec["reference"]:
        values.append(spec["reference"].get("value"))
    return reals(values, "values") if values else []


def draw_together(
    sources: list[str], own_scales: bool = False, panels: int = 0
) -> list[Chart]:
    """Draw charts to stand side by side: one scale, and rows named once if they agree.

    `panels` counts pictures that are not charts, too.
    """
    specs = [read(source) for source in sources]
    posing = [posed(spec) for spec in specs]
    forms = {(spec["form"], spec["unit"], bool(spec.get("log"))) for spec in specs}
    form = specs[0]["form"]
    also: list[float] = []
    written: list[float] = []
    across, trail = None, 0.0
    shared_neg, shared_pos = 0.0, 0.0
    if (
        len(forms) == 1
        and not own_scales
        and form
        in ("bars", "lines", "dots", "dumbbell", "slope", "waterfall", "stacked")
    ):
        key = {
            "bars": "max",
            "stacked": "max",
            "lines": "y",
            "waterfall": "y",
            "dots": "scale",
            "dumbbell": "scale",
            "slope": "scale",
        }[form]
        ends = [v for poses in posing for pose, _ in poses for v in extent(pose)]
        written = [v for poses in posing for pose, _ in poses for v in printed(pose)]
        if form == "stacked":
            if len({s.get("mode") or "parts" for s in specs}) > 1:
                raise ChartError(
                    "compare: stacked charts differ in mode; mark the block .own-scales"
                )
            mode = specs[0].get("mode") or "parts"
            if mode == "parts":
                for spec in specs:
                    given = spec.get("max")
                    if given is not None:
                        ends.append(given)
                for spec in specs:
                    spec["max"] = max(ends)
            elif mode == "diverging":
                for poses in posing:
                    for pose, _ in poses:
                        sids = [s["id"] for s in pose["series"]]
                        n_s = len(sids)
                        mid_i = n_s // 2 if n_s % 2 == 1 else -1
                        for row in pose["rows"]:
                            vals = [
                                reals([row["values"][sid]], f"{row['name']}.{sid}")[0]
                                for sid in sids
                            ]
                            tot = sum(vals) or 1.0
                            if pose.get("unit") == "%" and abs(tot - 100.0) > 1.5:
                                vals = [100.0 * v / tot for v in vals]
                            if mid_i >= 0:
                                neg = vals[mid_i] / 2.0 + sum(vals[:mid_i])
                                pos = vals[mid_i] / 2.0 + sum(vals[mid_i + 1 :])
                            else:
                                neg = sum(vals[: n_s // 2])
                                pos = sum(vals[n_s // 2 :])
                            shared_neg = max(shared_neg, neg)
                            shared_pos = max(shared_pos, pos)
        else:
            for spec in specs:
                given = spec.get(key)
                ends += (
                    given.values() if isinstance(given, dict) else [given or ends[0]]
                )
            low = min(0, *ends) if form == "lines" else min(ends)
            for spec in specs:
                spec[key] = (
                    max(ends) if form == "bars" else {"min": low, "max": max(ends)}
                )
            if form == "lines":
                xs = [
                    x
                    for poses in posing
                    for pose, _ in poses
                    for s in pose["series"]
                    for x in reals(s["points"], "points")
                ]
                across = (min(xs), max(xs))
                trail = max(trailing(pose) for poses in posing for pose, _ in poses)
        also = ends
    elif not own_scales:
        if form == "pareto" and len(forms) == 1:
            raise ChartError(
                "compare: pareto charts use independent 2D scales; mark the block .own-scales"
            )
        raise ChartError(
            "compare: these charts differ in form, unit or log; mark the block .own-scales"
        )
    names = [
        [
            (row.get("group"), row["name"], row.get("note"))
            for row in spec.get("rows") or []
        ]
        for spec in specs
    ]
    panels = max(panels, len(specs))
    # Rows of two forms are not equally far apart, so each then needs its names.
    forms = {(spec["form"], bool(spec.get("series"))) for spec in specs}
    same = len(specs) == panels and len(forms) == 1 and names == names[:1] * panels
    # Rows that trade places in one chart would leave its names beside the other's bars.
    traded = any(slots != poses[0][1] for poses in posing for _, slots in poses)
    once = form in ("bars", "dots", "dumbbell", "stacked") and same and not traded
    room = WIDTH - BETWEEN * (panels - 1)
    # One column of names, before the first chart or in each.
    column = max(naming(spec.get("rows") or [{"name": ""}]) for spec in specs) + 32
    column = min(column, room * 0.4 if once else room / panels * 0.45)
    each = (room - (column if once else 0)) / panels
    wides = [(column if once else 0) + each, *[each] * (len(specs) - 1)]
    head = max(heading(spec, wide) for spec, wide in zip(specs, wides, strict=True))
    return [
        finish(
            spec,
            Layout(
                wide=wide,
                named=not (once and index),
                over=any(s.get("reference") for s in specs if s["form"] != "lines"),
                heading=head,
                also=tuple(also),
                also_neg=shared_neg,
                also_pos=shared_pos,
                printed=tuple(written),
                column=0 if once and index else column,
                again=column,
                across=across,
                trail=trail,
            ),
        )
        for index, (spec, wide) in enumerate(zip(specs, wides, strict=True))
    ]
