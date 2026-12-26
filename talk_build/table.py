"""Turn the marks an author puts in a Markdown table into rows, columns and bars.

`[name]{.row}` speaks for its whole row, `[head]{.col}` for the cells under it, and
`[head]{.bars}` draws each number under it as a bar. `[name]{.apart}` starts a new
group of rows. `[head]{better=lower}` sets the best number under it in bold, and
`.estimated` marks a number that was not measured. The table stays text: it wraps,
reads aloud and can be searched, which a drawing of a table cannot.
"""

from __future__ import annotations

import copy
from html import escape
import re

from talk_build.chart import ROLES, number as fmt_number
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


def miscounted(table: dict) -> bool:
    """Whether merged cells keep a marked head from standing over the cells it counts to."""
    head = table["c"][3][1]

    def marks_columns(row: list) -> bool:
        spans = [attributes(i) for i in walk(row[1]) if i["t"] == "Span"]
        return any({"col", "bars"} & set(s[1]) or "better" in s[2] for s in spans)

    marks = [number for number, row in enumerate(head) if marks_columns(row)]
    if not marks:
        return False
    if any(cell[2] > 1 or cell[3] > 1 for row in body_rows(table) for cell in row[1]):
        return True
    return any(
        cell[3] > 1 if above == number else above + cell[2] > number
        for number in marks
        for above, row in enumerate(head[: number + 1])
        for cell in row[1]
    )


def dress_table(table: dict, targets: set[str]) -> None:
    _, _, columns, head, *_ = table["c"]
    # Pandoc fixes the widths of a table with long lines from its dashes. Equal dashes
    # mean the author chose nothing, so let the words decide.
    if len({str(width) for _, width in columns}) == 1:
        for column in columns:
            column[1] = {"t": "ColWidthDefault"}
    if miscounted(table):
        raise DeckError(
            "merged cells in the body, or in or into the head row with .col, .bars or "
            "better=, leave it unclear which cells are under that head"
        )
    rows, owned, drawn = body_rows(table), owners(table, targets), []
    # Without a named column a row is lit whole; with one, cell by cell.
    whole = not lit_columns(table, targets)
    pointed = cells_named(table, targets)
    mark_best(table, rows)
    refs: dict[int, tuple[float, str, str, list]] = {}
    col_roles: dict[int, str] = {}
    for row in head[1]:
        for _, span in marked(row[1], "col"):
            _, classes, pairs = span["c"][0]
            span["c"][0] = ["", [c for c in classes if c != "col"], pairs]
        for column, span in marked(row[1], "bars"):
            drawn.append(column)
            ident, classes, pairs = span["c"][0]
            col_role = next((c for c in classes if c in ROLES), "")
            if col_role:
                col_roles[column] = col_role
                classes = [c for c in classes if c not in ROLES]
                span["c"][0] = [ident, classes, pairs]
            kv = dict(pairs)
            if "ref" in kv or "reference" in kv:
                raw_ref = kv.get("ref") if "ref" in kv else kv.get("reference")
                m = AMOUNT.fullmatch((raw_ref or "").strip())
                if not m:
                    raise DeckError(f"ref={raw_ref!r}: give a number, such as ref=50%")
                val = float(m[2].replace(",", ""))
                if m[1] or val < 0:
                    raise DeckError(
                        f"ref={raw_ref!r}: a bar reference cannot be negative"
                    )
                refs[column] = (
                    val,
                    m[3] or "",
                    kv.get("ref-label", ""),
                    row[1][column],
                )
                cleaned = [
                    [k, v]
                    for k, v in pairs
                    if k not in ("ref", "reference", "ref-label")
                ]
                span["c"][0] = [ident, classes, cleaned]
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
            parts = [alone] if alone else []
            parts += own[:1] if not whole else []
            if parts:
                cell[0][2].append(["part", " ".join(map(dom_id, parts))])
            if alone:
                cell[0][2].append(["cell", "alone"])
        for _, span in marked(row[1], "apart"):
            span["c"][0][1].remove("apart")
            row[0][1].append("apart")
    if drawn:
        draw_bars(table, rows, drawn, refs, col_roles)


def main_words(cell: list) -> str:
    """A cell's words without its small second line, whose numbers are not its amount."""
    blocks = copy.deepcopy(cell[4])
    for _, span in marked([[*cell[:4], blocks]], "sub"):
        span["c"][1] = []
    return plain(blocks)


def amounts(rows: list, columns: list[int], mark: str) -> list[tuple]:
    """The (cell, value, unit) of every number under these columns, or why one fails."""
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
                if not measured:
                    continue
                found = amounts(measured, [column], "better=")
                pick = min if better == "lower" else max
                if not found and len(measured) == len(rows):
                    raise DeckError("a better= column has no numbers")
                best = pick((value for _, value, _ in found), default=None)
                for won, value, _ in found:
                    if value == best:
                        won[0][1].append("best")


def draw_bars(
    table: dict,
    rows: list,
    columns: list[int],
    refs: dict[int, tuple[float, str, str, list]] | None = None,
    col_roles: dict[int, str] | None = None,
) -> None:
    refs = refs or {}
    col_roles = col_roles or {}
    found = amounts(rows, columns, ".bars")
    if not found:
        raise DeckError("a .bars column has no numbers")
    for cell, value, _ in found:
        if value < 0:
            raise DeckError(
                f"“{plain(cell[4])}”: a bar starts at zero, so it cannot be negative"
            )
    col_of: dict[int, int] = {}
    col_unit: dict[int, str] = {}
    for row in rows:
        for column in columns:
            cell = row[1][column]
            col_of[id(cell)] = column
    most: dict[str, float] = {}
    for cell, value, unit in found:
        col_unit[col_of[id(cell)]] = unit
        most[unit] = max(most.get(unit, 0), value)
    for column, (ref_val, ref_unit, _, _) in refs.items():
        unit = col_unit.get(column, ref_unit)
        if ref_unit and column in col_unit and ref_unit != col_unit[column]:
            raise DeckError(
                f"ref={ref_val}{ref_unit}: its unit does not match the column's “{col_unit[column]}”"
            )
        most[unit] = max(most.get(unit, 0), ref_val)
    longest = LONGEST.get(len(columns), 5)
    for cell, value, unit in found:
        column = col_of[id(cell)]
        denom = most[unit] or 1
        long = longest * value / denom
        if column in col_roles:
            cell[0][1].append(f"col-{col_roles[column]}")
        if column in refs:
            ref_pos = longest * refs[column][0] / denom
            wrap_w = max(long, ref_pos) + 0.2
            bar = (
                f'<span class="bar-wrap" style="min-width:{wrap_w:.2f}em">'
                f'<i class="bar" style="width:{long:.2f}em"></i>'
                f'<i class="bar-ref" style="left:{ref_pos:.2f}em"></i>'
                f"</span>"
            )
        else:
            bar = f'<i class="bar" style="width:{long:.2f}em"></i>'
        cell[4][-1]["c"].append({"t": "RawInline", "c": ["html", bar]})
    if refs:
        for column, (ref_val, ref_unit, ref_label, head_cell) in refs.items():
            if not head_cell[4]:
                continue
            unit = col_unit.get(column, ref_unit)
            num_val = int(ref_val) if float(ref_val).is_integer() else ref_val
            num = fmt_number(num_val, unit)
            caption = escape(f"{ref_label}: {num}" if ref_label else f"ref: {num}")
            head_cell[4][-1]["c"].append(
                {
                    "t": "RawInline",
                    "c": ["html", f'<span class="sub bar-ref-note">{caption}</span>'],
                }
            )
