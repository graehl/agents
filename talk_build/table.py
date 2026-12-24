"""Turn the marks an author puts in a Markdown table into rows, columns and bars.

`[name]{.row}` speaks for its whole row, `[head]{.col}` for the cells under it, and
`[head]{.bars}` draws each number under it as a bar. `[name]{.apart}` starts a new
group of rows. `[head]{better=lower}` sets the best number under it in bold, and
`.estimated` marks a number that was not measured. The table stays text: it wraps,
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
    cells_named,
    dom_id,
    lit_columns,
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


def dress(blocks: list, targets: set[str]) -> list:
    blocks = copy.deepcopy(blocks)
    for item in walk(blocks):
        if item["t"] == "Table":
            dress_table(item, targets)
    return blocks


def dress_table(table: dict, targets: set[str]) -> None:
    _, _, columns, head, *_ = table["c"]
    # Pandoc fixes the widths of a table with long lines from its dashes. Equal dashes
    # mean the author chose nothing, so let the words decide.
    if len({str(width) for _, width in columns}) == 1:
        for column in columns:
            column[1] = {"t": "ColWidthDefault"}
    rows, owned, drawn = body_rows(table), owners(table, targets), []
    # Without a named column a row is lit whole; with one, cell by cell.
    whole = not lit_columns(table, targets)
    pointed = cells_named(table, targets)
    mark_best(table, rows)
    for row in head[1]:
        for _, span in marked(row[1], "col"):
            _, classes, pairs = span["c"][0]
            span["c"][0] = ["", [c for c in classes if c != "col"], pairs]
        drawn += [column for column, _ in marked(row[1], "bars")]
    for index, (row, names) in enumerate(zip(rows, owned, strict=True)):
        for at, span in marked(row[1], "row"):
            row[1][at][0][1].append("name")
            ident, classes, pairs = span["c"][0]
            span["c"][0] = ["", [c for c in classes if c == "apart"], pairs]
            row[0] = ["", [c for c in classes if c in {*ROLES, "estimated"}], []]
            if whole:
                row[0][0] = ident
        for column, (cell, own) in enumerate(zip(row[1], names, strict=True)):
            alone = pointed.get((index, column))
            part = alone or (own[0] if own and not whole else None)
            if part:  # an element can say only once what it is part of
                cell[0][2].append(["part", dom_id(part)])
            if alone:
                cell[0][2].append(["cell", "alone"])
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


def amounts(rows: list, columns: list[int], mark: str) -> list[tuple]:
    """The (cell, value, unit) of every number under these columns, or why they fail."""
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
                    f"“{words}”: {mark} needs one number; put the range in a .sub line"
                )
            unit = amount[3] or ""
            if units.setdefault(column, unit) != unit:
                raise DeckError(
                    f"“{words}”: its unit is “{unit}”, but the {mark} column started "
                    f"with “{units[column]}”; give every number in it the same unit"
                )
            value = float(amount[2].replace(",", ""))
            found.append((cell, -value if amount[1] else value, unit))
    if not found:
        raise DeckError(f"a {mark} column has no numbers")
    return found


def estimated(cell: list) -> bool:
    return any(True for _ in marked([cell], "estimated"))


def mark_best(table: dict, rows: list) -> None:
    """Set the best measured number in bold under each head that says which way is better."""
    for head in table["c"][3][1]:
        for column, cell in enumerate(head[1]):
            for span in (i for i in walk(cell[4]) if i["t"] == "Span"):
                better = attributes(span)[2].get("better")
                if better is None:
                    continue
                if better not in ("lower", "higher"):
                    raise DeckError(f"better={better}: say lower or higher")
                measured = [
                    row
                    for row in rows
                    if not estimated(row[1][column])
                    and not any(
                        "estimated" in attributes(name)[1]
                        for _, name in marked(row[1], "row")
                    )
                ]
                found = amounts(measured, [column], "better=")
                best = (min if better == "lower" else max)(v for _, v, _ in found)
                for won, value, _ in found:
                    if value == best:
                        won[0][1].append("best")


def draw_bars(table: dict, rows: list, columns: list[int]) -> None:
    found = amounts(rows, columns, ".bars")
    for cell, value, _ in found:
        if value < 0:
            raise DeckError(
                f"“{plain(cell[4])}”: a bar starts at zero, so it cannot be negative"
            )
    most: dict[str, float] = {}
    for _, value, unit in found:
        most[unit] = max(most.get(unit, 0), value)
    longest = LONGEST.get(len(columns), 5)
    for cell, value, unit in found:
        long = longest * value / (most[unit] or 1)
        bar = f'<i class="bar" style="width:{long:.2f}em"></i>'
        cell[4][-1]["c"].append({"t": "RawInline", "c": ["html", bar]})
