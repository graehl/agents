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
import math
from dataclasses import dataclass, replace
from decimal import Decimal
from html import escape

from talk_build.motion import Motion, MotionError, changes

WIDTH = 1700
BETWEEN = 60  # the room between charts drawn together
START = "start"  # the state a chart with states has before any note moves it
# What a thing is to the argument. Charts, words, rows and cards share these colors.
ROLES = ("focus", "rival", "good", "wrong", "context")
NAME, VALUE, SMALL = 36, 38, 30  # type sizes: a name, a value, an axis
KEYS = {
    "bars": {"max", "rows", "states"},
    "lines": {"x", "y", "log", "series"},
    "dots": {"scale", "series", "rows", "states"},
}
for _keys in KEYS.values():
    _keys |= {"form", "title", "alt", "unit", "better", "reference"}

ITEM_KEYS = {"id", "name", "role", "note", "value", "values", "points", "labels"}
ITEM_KEYS |= {"estimated"}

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


@dataclass(frozen=True)
class Layout:
    """What is settled for a chart beyond its own numbers, by its states and neighbors."""

    wide: float = WIDTH
    named: bool = True  # False when the chart beside it names the same rows
    over: bool = False  # leave the room of a reference's label, to line up with it
    heading: int = 0  # the height to leave for a title
    slots: tuple[int, ...] = ()  # where each row stands, when states reorder them
    also: tuple[float, ...] = ()  # what else the scale must hold: other states, ranges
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


def text(x, y, words, size, *, weight=400, tone="ink", anchor="start") -> str:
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
    return max(
        max(width(str(r["name"]), NAME), width(r.get("note", ""), SMALL)) for r in rows
    )


def naming_marks(row: dict, middle: float, layout: Layout) -> list[str]:
    note = row.get("note")
    marks = [text(0, middle + (-4 if note else 12), row["name"], NAME, weight=600)]
    if note:
        marks.append(text(0, middle + 34, note, SMALL, tone="muted"))
    if layout.named:
        return [f'<g class="name">{"".join(marks)}</g>']
    # Named by the chart before it. On a phone the two are stacked, and these then
    # show in the margin where that chart has its names.
    away = f'transform="translate({-layout.again:.0f} 0)"'
    return [f'<g class="name again" {away}>{"".join(marks)}</g>']


def fitting(rows: list[dict], most: float, pitch: float) -> None:
    """Refuse rows whose words would run into each other or into the marks."""
    for row in rows:
        if width(str(row["name"]), NAME) > most:
            raise ChartError(f"{row['name']}: shorten the name, or move part to a note")
        if width(str(row.get("note", "")), SMALL) > most:
            raise ChartError(f"{row['name']}: shorten its note")
    if pitch < (76 if any(r.get("note") for r in rows) else 44):
        raise ChartError(f"{len(rows)} rows do not fit on a slide; split it")


def bars(spec: dict, layout: Layout) -> tuple[list[str], int, list[str]]:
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
    pitch = min(130 if has_note else 104, 660 / len(rows))
    if layout.named:
        fitting(rows, left, pitch)
    thick = min(44, pitch * 0.45)
    out, start = [], 62 if reference or layout.over else 8
    slots = layout.slots or range(len(rows))
    wins = winners(rows, values, spec.get("better"))
    for row, value, label, slot, won in zip(
        rows, values, shown, slots, wins, strict=True
    ):
        middle = start + pitch * (slot + 0.5)
        long = max(room * value / top, 3)
        curve = min(6, long)  # round at the value, square at zero
        marks = naming_marks(row, middle, layout)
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
    y = start + pitch * len(rows)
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
    return out, math.ceil(y + 8), []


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


def lines(spec: dict, layout: Layout) -> tuple[list[str], int, list[str]]:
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
    last_ones = [line[-1][1] for line in points]
    every += reals([reference.get("value")], "reference") if reference else []
    labeled = [
        y
        for item, line in zip(series, points, strict=True)
        for x, y in line
        if x in item.get("labels", [])
    ]
    places = decimals(last_ones + labeled + ([reference["value"]] if reference else []))
    low, high = axis.get("min", min(0, *every)), axis.get("max", max(every))
    if low > min(every) or high < max(every) or low >= high:
        raise ChartError(f"y: {low} to {high} does not hold every value")
    marks_y = ticks(low, high)
    every_x = [x for line in points for x, _ in line]
    left_x, right_x = layout.across or (min(every_x), max(every_x))

    ends = [
        (item["name"], number(line[-1][1], unit, places))
        for item, line in zip(series, points, strict=True)
    ]
    if reference:
        ends.append((reference["name"], number(reference["value"], unit, places)))
    left = max(width(number(t, unit), SMALL) for t in marks_y) + 24
    aside = max(max(width(n, SMALL), width(v, VALUE)) for n, v in ends)
    aside, wide = max(aside, layout.trail), layout.wide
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
        if any(least < most for _, least, most in bands[i]):
            edge = [(x, most) for x, _, most in bands[i]]
            edge += [(x, least) for x, least, _ in reversed(bands[i])]
            outline = "L".join(f"{px(x):.1f} {py(y):.1f}" for x, y in edge)
            band = f'<path d="M{outline}z" opacity="0.14" style="fill:{ink}"/>'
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
    return out, height, []


def dots(spec: dict, layout: Layout) -> tuple[list[str], int, list[str]]:
    """Rows of dots on one scale, each with the range it was seen in when given."""
    unit, rows, scale = spec.get("unit", ""), spec["rows"], spec.get("scale") or {}
    all_wide = layout.wide
    series = spec.get("series")
    if series and len(series) > 4:
        raise ChartError("series: at most four can be told apart; split the slide")
    distinct(series or [])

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
    right = all_wide - (widest / 2 if series else widest + 56)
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
        for item, (x, _) in zip(series, named, strict=True):
            out.append(marker(item, x + 12, top + 16, 13))
            out.append(text(x + 34, top + 26, item["name"], SMALL))
        top += 44
    bottom = top + pitch * len(rows)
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
    for i, (row, found) in enumerate(zip(rows, shown, strict=True)):
        slot = layout.slots[i] if layout.slots else i
        y = top + pitch * (slot + 0.5) + (14 if series else 0)
        marks = naming_marks(row, y, layout)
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
            strong = winners([{}] * len(found), [v[0] for _, v in found], better)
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
        if series and len(found) > 1:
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
            if least < most:
                mark = (
                    f'<path d="M{px(least):.1f} {level:.1f}H{px(most):.1f}" stroke-width="7" '
                    f'stroke-linecap="round" opacity="0.45" style="stroke:{color(item)}"/>'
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
                )
                mark = f'<g data-part="{escape(str(item["id"]))}">{mark}</g>'
            else:
                heavy = 700 if wins[i] else 400
                mark += text(right + 40, y + 13, words[k], VALUE, weight=heavy)
            marks.append(mark)
        out.append(group(row, marks))
    return out, math.ceil(bottom + 56), crowded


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
        ("y", dict, "{min: ..., max: ...}; name the measure in the title"),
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
    spec["unit"] = str(spec.get("unit") or "")
    if spec.get("better") not in (None, "lower", "higher"):
        raise ChartError("better: say lower or higher")
    items = spec.get("series" if form == "lines" else "rows")
    if not isinstance(items, list) or not items:
        raise ChartError(
            f"{form} needs a list of {'series' if form == 'lines' else 'rows'}"
        )
    beside = spec.get("series") if form == "dots" else None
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
        for key in {"id", "note"} & set(item):
            item[key] = "" if item[key] is None else str(item[key])
        if item.get("estimated") and (form == "lines" or item not in items):
            raise ChartError(f"{item['name']}: estimated marks a row of bars or dots")
        if not isinstance(item.get("labels", []), list):
            raise ChartError(f"{item['name']}: labels: give a list, as [1, 5]")
    shapes(spec)
    return spec


def shapes(spec: dict) -> None:
    """Refuse items whose numbers are not in the shape that everything after relies on."""
    if spec["form"] == "lines":
        for item in spec["series"]:
            given = item.get("points")
            if not isinstance(given, dict) or len(given) < 2:
                raise ChartError("points: give at least two, as {x: y, x: y}")
            if spec.get("log") and min(reals(given, "points")) <= 0:
                raise ChartError("log: every x must be above zero")
        return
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


def posed(spec: dict) -> list[tuple[dict, tuple[int, ...]]]:
    """The chart at its start and in each state, with where its rows then stand.

    A state says what changes from the one before it.
    """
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
            if spec.get("series"):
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
    for row in spec.get("rows") or []:
        for series, value in (row.get("values") or {None: row.get("value")}).items():
            found[row.get("id"), series] = (
                value[0] if isinstance(value, list) else value
            )
    return found


def compose(spec: dict, layout: Layout) -> tuple[str, list[str]]:
    """The drawing of one state, with its title."""
    body, height, crowded = {"bars": bars, "lines": lines, "dots": dots}[spec["form"]](
        spec, layout
    )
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
    if above:
        body = [
            *above,
            f'<g transform="translate(0 {layout.heading})">',
            *body,
            "</g>",
        ]
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" class="chart" '
        f'viewBox="0 0 {layout.wide:.0f} {height + layout.heading}" '
        f'style="font-family:var(--sans)">{"".join(body)}</svg>'
    )
    return svg, crowded


def heading(spec: dict, wide: float) -> int:
    title, better = spec.get("title"), spec.get("better")
    if title and better:
        long = width(title, NAME) + 30 + width("higher is better", SMALL)
        return 74 if long <= wide else 112
    return 74 if title or better else 0


def moving(spec: dict, svgs: list[str]) -> Motion:
    try:
        found = changes(svgs)
    except MotionError as error:
        raise ChartError(
            f"states: a mark or a range is in one state and not in another: {error}"
        ) from error
    return Motion((START, *map(str, spec["states"])), tuple(range(len(svgs))), found)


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
        written = [v for pose, _ in poses for v in printed(pose)]
        layout = replace(
            layout,
            also=(*layout.also, *ends),
            printed=(*layout.printed, *written),
            first=moved,
        )
    drawn = [compose(pose, replace(layout, slots=slots)) for pose, slots in poses]
    svgs = [svg for svg, _ in drawn]

    def ids(of: list[dict] | None) -> frozenset[str]:
        return frozenset(item["id"] for item in of or [] if item.get("id"))

    reference = [spec["reference"]] if spec.get("reference") else []
    return Chart(
        svgs[-1],
        str(spec.get("alt") or ""),
        ids(spec.get("series")),
        ids([*(spec.get("rows") or []), *reference]),
        tuple(dict.fromkeys(name for _, crowd in drawn for name in crowd)),
        str((spec.get("reference") or {}).get("id") or ""),
        moving(spec, svgs) if len(poses) > 1 else None,
        layout.wide,
    )


def draw(source: str) -> Chart:
    """Draw one `.chart` block."""
    return finish(read(source), Layout())


def extent(spec: dict) -> list[float]:
    """Every value a chart must have room for, its ranges and reference too."""
    if spec["form"] == "lines":
        given = [v for s in spec["series"] for v in (s.get("points") or {}).values()]
    else:
        given = [
            v
            for row in spec["rows"]
            for v in (row.get("values") or {None: row.get("value")}).values()
        ]
    flat = [v for one in given for v in (one if isinstance(one, list) else [one])]
    if spec.get("reference"):
        flat.append(spec["reference"].get("value"))
    return reals(flat, "values")


def printed(spec: dict) -> list[float]:
    """The values themselves, without their ranges: what is written beside the marks."""
    if spec["form"] == "lines":
        given = [v for s in spec["series"] for v in s["points"].values()]
        values = [v[0] if isinstance(v, list) and v else v for v in given]
    else:
        given = [
            v
            for row in spec["rows"]
            for v in (
                row["values"].values() if spec.get("series") else [row.get("value")]
            )
        ]
        values = [v[0] if isinstance(v, list) and v else v for v in given]
    if spec.get("reference"):
        values.append(spec["reference"].get("value"))
    return reals(values, "values")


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
    if len(forms) == 1 and not own_scales:
        key = {"bars": "max", "lines": "y", "dots": "scale"}[form]
        ends = [v for poses in posing for pose, _ in poses for v in extent(pose)]
        written = [v for poses in posing for pose, _ in poses for v in printed(pose)]
        for spec in specs:
            given = spec.get(key)
            ends += given.values() if isinstance(given, dict) else [given or ends[0]]
        low = min(0, *ends) if form == "lines" else min(ends)
        for spec in specs:
            spec[key] = max(ends) if form == "bars" else {"min": low, "max": max(ends)}
        if form == "lines":
            xs = [x for spec in specs for s in spec["series"] for x in s["points"]]
            across = (min(xs), max(xs))
            last = [
                *(item for spec in specs for item in spec["series"]),
                *(spec["reference"] for spec in specs if spec.get("reference")),
            ]
            places = decimals(written)
            values = [number(v, specs[0]["unit"], places) for v in written]
            trail = max(width(item["name"], SMALL) for item in last)
            trail = max(trail, *(width(value, VALUE) for value in values))
        also = ends
    elif not own_scales:
        raise ChartError(
            "compare: these charts differ in form, unit or log; mark the block .own-scales"
        )
    names = [
        [(row["name"], row.get("note")) for row in spec.get("rows") or []]
        for spec in specs
    ]
    panels = max(panels, len(specs))
    # Rows of two forms are not equally far apart, so each then needs its names.
    forms = {(spec["form"], bool(spec.get("series"))) for spec in specs}
    same = len(specs) == panels and len(forms) == 1 and names == names[:1] * panels
    # Rows that trade places in one chart would leave its names beside the other's bars.
    traded = any(slots != poses[0][1] for poses in posing for _, slots in poses)
    once = form != "lines" and same and not traded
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
                over=form != "lines"
                and same
                and any(s.get("reference") for s in specs),
                heading=head,
                also=tuple(also),
                printed=tuple(written),
                column=0 if once and index else column,
                again=column,
                across=across,
                trail=trail,
            ),
        )
        for index, (spec, wide) in enumerate(zip(specs, wides, strict=True))
    ]
