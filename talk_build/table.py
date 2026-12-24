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
from talk_build.deck import DeckError, attributes, dom_id, plain, walk

AMOUNT = re.compile(r"([-−]?)(\d[\d,]*(?:\.\d+)?)\s*([^\s\d]*)")
# The longest bar, by how many columns have them. Every column uses the same length,
# since bars of one unit are compared across columns.
LONGEST = {1: 15, 2: 9, 3: 6}


def marked(cells: list, name: str):
    """The (column, span) of every span of this class in a row's cells."""
    for column, cell in enumerate(cells):
        for item in walk(cell[4]):
            if item["t"] == "Span" and name in attributes(item)[1]:
                yield column, item


def dress(blocks: list) -> list:
    blocks = copy.deepcopy(blocks)
    for item in walk(blocks):
        if item["t"] == "Table":
            dress_table(item)
    return blocks


def dress_table(table: dict) -> None:
    _, _, columns, head, bodies, _ = table["c"]
    # Pandoc fixes the widths of a table with long lines from its dashes. Equal dashes
    # mean the author chose nothing, so let the words decide.
    if len({str(width) for _, width in columns}) == 1:
        for column in columns:
            column[1] = {"t": "ColWidthDefault"}
    rows = [row for body in bodies for row in body[3]]
    drawn, named = [], []
    for row in head[1]:
        for column, span in marked(row[1], "col"):
            ident, classes, pairs = span["c"][0]
            span["c"][0] = ["", [c for c in classes if c != "col"], pairs]
            for body_row in rows:
                body_row[1][column][0][2].append(["part", dom_id(ident)])
            named.append(column)
        drawn += [column for column, _ in marked(row[1], "bars")]
    for row in rows:
        for at, span in marked(row[1], "row"):
            ident, classes, pairs = span["c"][0]
            span["c"][0] = ["", [c for c in classes if c == "apart"], pairs]
            row[0] = ["", [c for c in classes if c in ROLES], []]
            if not named:
                row[0][0] = ident
                continue
            # A column speaks for its own cells, so the row has the others. Its name
            # stays readable, as the column's does.
            for column, cell in enumerate(row[1]):
                if column != at and column not in named:
                    cell[0][2].append(["part", dom_id(ident)])
        for _, span in marked(row[1], "apart"):
            span["c"][0][1].remove("apart")
            row[0][1].append("apart")
    if drawn:
        draw_bars(table, rows, drawn)


def draw_bars(table: dict, rows: list, columns: list[int]) -> None:
    found = []
    for row in rows:
        for column in columns:
            cell = row[1][column]
            amount = AMOUNT.search(plain(cell[4]))
            if not amount:
                continue
            if amount[1]:
                raise DeckError(
                    f"“{plain(cell[4])}”: a bar starts at zero, so it cannot be negative"
                )
            found.append((cell, float(amount[2].replace(",", "")), amount[3]))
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
