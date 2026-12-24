"""Turn the marks an author puts in a Markdown table into rows, columns and bars.

`[name]{.row}` speaks for its whole row, `[head]{.col}` for the cells under it, and
`[head]{.bars}` draws each number under it as a bar. `[name]{.apart}` starts a new
group of rows. The table stays text: it wraps,
reads aloud and can be searched, which a drawing of a table cannot.
"""

from __future__ import annotations

import copy
import re

from talk_build.chart import ROLES
from talk_build.deck import (
    DeckError,
    attributes,
    body_rows,
    dom_id,
    marked,
    owners,
    plain,
    walk,
)

AMOUNT = re.compile(r"([-−]?)(\d[\d,]*(?:\.\d+)?|\.\d+)\s*(%|×|[^\W\d_]+)?")
RANGE = re.compile(r"\s*(?:[-–−]\u2060?|to\b|±)\s*\d")
# The longest bar, by how many columns have them. Every column uses the same length,
# since bars of one unit are compared across columns.
LONGEST = {1: 15, 2: 9, 3: 6}


def dress(blocks: list) -> list:
    blocks = copy.deepcopy(blocks)
    for item in walk(blocks):
        if item["t"] == "Table":
            dress_table(item)
    return blocks


def dress_table(table: dict) -> None:
    _, _, columns, head, *_ = table["c"]
    # Pandoc fixes the widths of a table with long lines from its dashes. Equal dashes
    # mean the author chose nothing, so let the words decide.
    if len({str(width) for _, width in columns}) == 1:
        for column in columns:
            column[1] = {"t": "ColWidthDefault"}
    rows, owned, drawn = body_rows(table), owners(table), []
    # Without a named column a row is lit whole; with one, cell by cell.
    whole = not any(True for row in head[1] for _ in marked(row[1], "col"))
    for row in head[1]:
        for _, span in marked(row[1], "col"):
            _, classes, pairs = span["c"][0]
            span["c"][0] = ["", [c for c in classes if c != "col"], pairs]
        drawn += [column for column, _ in marked(row[1], "bars")]
    for row, names in zip(rows, owned, strict=True):
        for _, span in marked(row[1], "row"):
            ident, classes, pairs = span["c"][0]
            span["c"][0] = ["", [c for c in classes if c == "apart"], pairs]
            row[0] = ["", [c for c in classes if c in ROLES], []]
            if whole:
                row[0][0] = ident
        if not whole:
            for cell, own in zip(row[1], names, strict=True):
                if own:  # an element can say only once what it is part of
                    cell[0][2].append(["part", dom_id(own[0])])
        for _, span in marked(row[1], "apart"):
            span["c"][0][1].remove("apart")
            row[0][1].append("apart")
    if drawn:
        draw_bars(table, rows, drawn)


def main_words(cell: list) -> str:
    """A cell's words without its small second line, whose numbers are not its amount."""
    blocks = copy.deepcopy(cell[4])
    for _, span in marked([[*cell[:4], blocks]], "sub"):
        span["c"][1] = []
    return plain(blocks)


def draw_bars(table: dict, rows: list, columns: list[int]) -> None:
    found, units = [], {}
    for row in rows:
        for column in columns:
            cell = row[1][column]
            words = main_words(cell)
            amount = AMOUNT.search(words)
            if not amount:
                continue
            if RANGE.match(words, amount.end()):
                raise DeckError(
                    f"“{words}”: a bar shows one number; put the range in a .sub line"
                )
            unit = amount[3] or ""
            if units.setdefault(column, unit) != unit:
                raise DeckError(
                    f"“{words}”: its unit is “{unit}”, but the .bars column started "
                    f"with “{units[column]}”; give every number in it the same unit"
                )
            if amount[1]:
                raise DeckError(
                    f"“{plain(cell[4])}”: a bar starts at zero, so it cannot be negative"
                )
            found.append((cell, float(amount[2].replace(",", "")), unit))
    if not found:
        raise DeckError("a .bars column has no numbers")
    most: dict[str, float] = {}
    for _, value, unit in found:
        most[unit] = max(most.get(unit, 0), value)
    longest = LONGEST.get(len(columns), 5)
    for cell, value, unit in found:
        long = longest * value / (most[unit] or 1)
        bar = f'<i class="bar" style="width:{long:.2f}em"></i>'
        cell[4][-1]["c"].append({"t": "RawInline", "c": ["html", bar]})
