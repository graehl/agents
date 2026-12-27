"""Build-time Myers/token diffs and progressive code magic-move blocks.

Zero external dependencies, 100% offline:
- `::: {#id .diff}`: computes word/token diffs between consecutive labeled
  text/transcript versions and renders static semantic HTML cards with
  `.diff-del` / `.diff-ins` highlights (0 JS required).
- `::: {#id .magic-move}`: tokenizes multi-step code/pseudocode blocks,
  assigns persistent `data-tok` IDs to unchanged tokens across steps via
  token-level diffing, renders the final step statically for reading/print
  views, and embeds pre-tokenized step HTML for `talk.js` FLIP morphing.
"""

from __future__ import annotations

import difflib
import json
import re
from dataclasses import dataclass
from html import escape

WORD_TOKEN = re.compile(r"\s+|\w+|[^\s\w]")
CODE_TOKEN = re.compile(
    r"(?P<nl>\n)"
    r"|(?P<ws>[ \t]+)"
    r"|(?P<cmt>#[^\n]*|//[^\n]*)"
    r"|(?P<str>'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\")"
    r"|(?P<num>\b\d+(?:\.\d+)?(?:e[+-]?\d+)?\b)"
    r"|(?P<id>[A-Za-z_][A-Za-z0-9_]*)"
    r"|(?P<op>==|!=|<=|>=|->|=>|::|\*\*|//|[^\s\w])"
)
KEYWORDS = frozenset(
    {
        "def",
        "class",
        "return",
        "if",
        "elif",
        "else",
        "for",
        "while",
        "in",
        "not",
        "and",
        "or",
        "import",
        "from",
        "as",
        "with",
        "try",
        "except",
        "raise",
        "yield",
        "lambda",
        "None",
        "True",
        "False",
        "const",
        "let",
        "var",
        "function",
        "async",
        "await",
        "fn",
        "pub",
        "struct",
        "enum",
        "match",
    }
)


class DiffError(ValueError):
    """A .diff or .magic-move block is malformed."""


@dataclass(frozen=True)
class DiffBlock:
    """Rendered static HTML for a `.diff` or `.magic-move` block."""

    id: str
    html: str
    plain_text: str
    parts: frozenset[str] = frozenset()
    states: tuple[str, ...] = ()  # non-empty for .magic-move
    steps_html: tuple[str, ...] = ()  # per-state inner <code> HTML for .magic-move


def tokenize_words(text: str) -> list[str]:
    return WORD_TOKEN.findall(text)


def diff_pair_html(before: str, after: str) -> tuple[str, str]:
    """Return (before_html, after_html) with minimal token-level diff highlights."""
    a = tokenize_words(before)
    b = tokenize_words(after)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    out_a: list[str] = []
    out_b: list[str] = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        seg_a = escape("".join(a[i1:i2]))
        seg_b = escape("".join(b[j1:j2]))
        if tag == "equal":
            out_a.append(seg_a)
            out_b.append(seg_b)
        elif tag == "delete":
            out_a.append(f'<span class="diff-del wrong">{seg_a}</span>')
        elif tag == "insert":
            out_b.append(f'<span class="diff-ins good">{seg_b}</span>')
        elif tag == "replace":
            out_a.append(f'<span class="diff-del wrong">{seg_a}</span>')
            out_b.append(f'<span class="diff-ins good">{seg_b}</span>')
    return "".join(out_a), "".join(out_b)


VALID_ROLES = frozenset({"", "focus", "rival", "good", "worse", "wrong", "context", "estimated"})


def render_text_diff(
    ident: str, entries: list[tuple[str, str, str, str]], *, contrast: bool = False
) -> DiffBlock:
    """Build a static annotated diff block from [(row_id, label, role, text), ...].

    Each entry after the first is diffed against the first entry (the reference/before).
    """
    if len(entries) < 2:
        raise DiffError("diff: give at least two labeled lines/paragraphs to compare")
    seen_ids: set[str] = set()
    for row_id, _, role, _ in entries:
        if row_id:
            if row_id in seen_ids:
                raise DiffError(f"diff: duplicate row id {row_id!r}")
            seen_ids.add(row_id)
        if role and role not in VALID_ROLES:
            raise DiffError(f"diff: unknown role {role!r}")
    base_id, base_lbl, base_role, base_txt = entries[0]
    # Diff the base against the final entry so deletions highlight on the base too
    base_html, _ = diff_pair_html(base_txt, entries[-1][3])
    cards: list[str] = []
    parts: set[str] = set()
    plain_parts: list[str] = []

    def make_card(
        row_id: str, label: str, role: str, body_html: str, raw_txt: str
    ) -> None:
        cls = f"card diff-row {escape(role)}".strip()
        id_attr = (
            f' id="{escape(ident)}--{escape(row_id)}"' if (ident and row_id) else ""
        )
        if row_id:
            parts.add(row_id)
        hdr = f'<span class="diff-label">{escape(label)}</span> ' if label else ""
        cards.append(f'<div class="{cls}"{id_attr}><p>{hdr}{body_html}</p></div>')
        plain_parts.append(f"{label}: {raw_txt}" if label else raw_txt)

    make_card(base_id, base_lbl, base_role or "context", base_html, base_txt)
    for idx, (row_id, label, role, txt) in enumerate(entries[1:], 1):
        _, after_html = diff_pair_html(base_txt, txt)
        default_role = "good" if idx == len(entries) - 1 else "wrong"
        eff_role = role or default_role
        if eff_role == "wrong":
            after_html = after_html.replace(
                'class="diff-ins good"', 'class="diff-ins wrong"'
            )
        make_card(row_id, label, eff_role, after_html, txt)

    outer_id = f' id="{escape(ident)}"' if ident else ""
    outer_cls = "diff-block contrast" if contrast else "diff-block"
    html = f'<div class="{outer_cls}"{outer_id}>{"".join(cards)}</div>'
    return DiffBlock(ident, html, " ".join(plain_parts), frozenset(parts))


def tokenize_code(code: str) -> list[tuple[str, str]]:
    """Lightweight offline code tokenizer returning [(kind, text), ...]."""
    out: list[tuple[str, str]] = []
    pos = 0
    for m in CODE_TOKEN.finditer(code):
        if m.start() > pos:
            out.append(("op", code[pos : m.start()]))
        kind = m.lastgroup or "op"
        txt = m.group()
        if kind == "id" and txt in KEYWORDS:
            kind = "kw"
        out.append((kind, txt))
        pos = m.end()
    if pos < len(code):
        out.append(("op", code[pos:]))
    return out


def render_magic_move(ident: str, steps: list[tuple[str, str]]) -> DiffBlock:
    """Build a multi-step FLIP code morph block from [(step_name, code_str), ...]."""
    if len(steps) < 2:
        raise DiffError("magic-move: give at least two fenced code blocks")
    tokenized = [tokenize_code(code.rstrip("\n")) for _, code in steps]

    # Assign persistent token IDs across consecutive steps on non-whitespace tokens
    next_id = 1
    # Each step stores list of (kind, text, tok_id | None, is_new)
    assigned: list[list[tuple[str, str, int | None, bool]]] = []
    first_step: list[tuple[str, str, int | None, bool]] = []
    for kind, txt in tokenized[0]:
        if kind in ("ws", "nl"):
            first_step.append((kind, txt, None, False))
        else:
            first_step.append((kind, txt, next_id, False))
            next_id += 1
    assigned.append(first_step)

    for step_tokens in tokenized[1:]:
        prev_nonws = [(k, t, tid) for k, t, tid, _ in assigned[-1] if tid is not None]
        cur_nonws = [
            (idx, k, t)
            for idx, (k, t) in enumerate(step_tokens)
            if k not in ("ws", "nl")
        ]
        sm = difflib.SequenceMatcher(
            None,
            [(k, t) for k, t, _ in prev_nonws],
            [(k, t) for _, k, t in cur_nonws],
            autojunk=False,
        )
        cur_ids: dict[int, tuple[int, bool]] = {}
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == "equal":
                for pi, cj in zip(range(i1, i2), range(j1, j2), strict=True):
                    cur_ids[cur_nonws[cj][0]] = (prev_nonws[pi][2], False)
            elif tag in ("insert", "replace"):
                for cj in range(j1, j2):
                    cur_ids[cur_nonws[cj][0]] = (next_id, True)
                    next_id += 1
        cur_assigned: list[tuple[str, str, int | None, bool]] = []
        for idx, (kind, txt) in enumerate(step_tokens):
            if idx in cur_ids:
                tid, is_new = cur_ids[idx]
                cur_assigned.append((kind, txt, tid, is_new))
            else:
                cur_assigned.append((kind, txt, None, False))
        assigned.append(cur_assigned)

    def render_tokens(items: list[tuple[str, str, int | None, bool]]) -> str:
        parts: list[str] = []
        for kind, txt, tid, is_new in items:
            if kind in ("ws", "nl"):
                parts.append(escape(txt))
            else:
                cls = f"tok tok-{kind}" + (" mm-new" if is_new else "")
                parts.append(
                    f'<span class="{cls}" data-tok="{tid}">{escape(txt)}</span>'
                )
        return "".join(parts)

    steps_html = tuple(render_tokens(step) for step in assigned)
    state_names = ("start", *(name for name, _ in steps[1:]))
    outer_id = f' id="{escape(ident)}"' if ident else ""
    payload = escape(json.dumps(list(steps_html)), quote=True)
    max_lines = max(code.rstrip("\n").count("\n") + 1 for _, code in steps)
    min_h = max_lines * 1.5 + 1.8
    html = (
        f'<div class="magic-move"{outer_id} data-mm="{payload}">'
        f'<pre class="mm-pre" style="min-height:{min_h:.1f}em"><code>{steps_html[-1]}</code></pre>'
        f"</div>"
    )
    plain_text = "\n\n".join(
        f"# --- {name} ---\n{code.rstrip()}" for name, code in steps
    )
    return DiffBlock(ident, html, plain_text, frozenset(), state_names, steps_html)
