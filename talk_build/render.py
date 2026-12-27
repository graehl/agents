"""Write a talk as review Markdown, or as one page to read, step through and present."""

from __future__ import annotations

import base64
import copy
import hashlib
import json
import mimetypes
import re
import struct
from html import escape
from pathlib import Path

from talk_build import chart, diff, fonts, mathfont, reveal, table, typography
from talk_build.deck import (
    Beat,
    Compare,
    Deck,
    DeckError,
    Figure,
    arrivals,
    attributes,
    dom_id,
    fragments,
    lighting,
    poses,
    plain,
    walk,
)

ASSETS = Path(__file__).resolve().parent
# The look of each lighting state on a slide. "future" is blurred, so the audience
# sees that something is coming but cannot read ahead of the speaker. "marked" is one
# cell of a table, whose outline the style sheets draw; "unmarked" is that cell with
# the light of its row or column, which is set before it.
LIGHT = {
    "future": {"filter": "blur(18px)", "opacity": "0.18"},
    "current": {"filter": "none", "opacity": "1"},
    "past": {"filter": "none", "opacity": "0.67"},
    "marked": {"filter": "none", "opacity": "1"},
    "unmarked": {},
}


TONES = {
    "#1d4ed8": "shrink",
    "#0891b2": "log",
    "#15803d": "back",
    "#c2410c": "wrong",
    "#5b6169": "muted",
}
DRAWN_TONES = re.compile("|".join(TONES), re.I)


def themed(svg: str) -> str:
    """Let a hand-drawn figure follow the theme: these are the colors that figures
    drew the talk's tones with before the tones could change."""
    return DRAWN_TONES.sub(lambda found: f"var(--tone-{TONES[found[0].lower()]})", svg)


def inline_svg(figure: Figure, ident: str) -> str:
    """The SVG itself, with its ids prefixed so figures cannot collide."""
    # A drawing tool may leave local paths where no reader sees them.
    hidden = r"<!--.*?-->|<metadata\b.*?</metadata>"
    svg = themed(re.sub(hidden, "", figure.svg(), flags=re.S))
    root = re.match(r"[^>]*<svg\b[^>]*?\bid=[\"']([^\"']+)", svg)
    svg = re.sub(r"^\s*(<\?xml.*?\?>|<!DOCTYPE.*?>|\s)*", "", svg, flags=re.S)
    prefix = ident + "--"
    ids = sorted(re.findall(r"""\bid=["']([^"']+)["']""", svg), key=len, reverse=True)
    svg = re.sub(r"""\bid=(["'])([^"']+)\1""", rf'id="{prefix}\2"', svg)
    svg = re.sub(r'\bdata-part="([^"]+)"', rf'data-part="{prefix}\1"', svg)
    svg = re.sub(r"""href=(["'])#([^"']+)\1""", rf'href="#{prefix}\2"', svg)
    svg = re.sub(r"""url\((["']?)#([^)"']+)\1\)""", rf"url(#{prefix}\2)", svg)

    def own_style(found: re.Match) -> str:
        """A style element applies to the whole page unless it is scoped."""
        css = re.sub(r"<!\[CDATA\[|\]\]>", "", found[2])
        if ids:
            any_id = "|".join(map(re.escape, ids))
            css = re.sub(
                rf"(?<!url\()#({any_id})(?![\w-])",
                lambda i: ":scope" if root and i[1] == root[1] else f"#{prefix}{i[1]}",
                css,
            )
        return f"{found[1]}@scope (#{ident}) {{{css}}}</style>"

    svg = re.sub(r"(<style\b[^>]*>)(.*?)</style>", own_style, svg, flags=re.S)
    svg = re.sub(
        r"^(<svg\b[^>]*?)\s+\bid=[\"'][^\"']*[\"']",
        r"\1",
        svg,
        count=1,
        flags=re.S,
    )
    dim_attrs = ""
    tag_match = re.match(r"^<svg\b([^>]*)>", svg, flags=re.S)
    if tag_match:
        attrs = tag_match.group(1)
        has_w = re.search(r"(?<![\w-])width\s*=", attrs)
        has_h = re.search(r"(?<![\w-])height\s*=", attrs)
        vb = re.search(r'\bviewBox\s*=\s*["\']\s*([^"\']+)\s*["\']', attrs)
        if vb and not (has_w and has_h):
            parts = re.split(r"[\s,]+", vb.group(1).strip())
            if len(parts) == 4:
                try:
                    vw, vh = float(parts[2]), float(parts[3])
                    if vw > 0 and vh > 0:
                        if not has_w:
                            dim_attrs += f' width="{vw:g}"'
                        if not has_h:
                            dim_attrs += f' height="{vh:g}"'
                except ValueError:
                    pass
    opening = (
        f'<svg id="{ident}" role="img" aria-label="{escape(figure.alt)}"{dim_attrs}'
    )
    return svg.replace("<svg", opening, 1)


def _image_dimensions(raw: bytes) -> tuple[int, int] | None:
    """Read intrinsic (width, height) from PNG, GIF, WebP, or JPEG headers."""
    if len(raw) >= 24 and raw[:8] == b"\x89PNG\r\n\x1a\n" and raw[12:16] == b"IHDR":
        return struct.unpack(">II", raw[16:24])
    if len(raw) >= 10 and raw[:6] in (b"GIF87a", b"GIF89a"):
        return struct.unpack("<HH", raw[6:10])
    if len(raw) >= 30 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        chunk = raw[12:16]
        if chunk == b"VP8X" and len(raw) >= 30:
            w = 1 + int.from_bytes(raw[24:27], "little")
            h = 1 + int.from_bytes(raw[27:30], "little")
            return (w, h)
        if chunk == b"VP8 " and len(raw) >= 30 and raw[23:26] == b"\x9d\x01\x2a":
            w, h = struct.unpack("<HH", raw[26:30])
            return (w & 0x3FFF, h & 0x3FFF)
        if chunk == b"VP8L" and len(raw) >= 25 and raw[20] == 0x2F:
            bits = struct.unpack("<I", raw[21:25])[0]
            return ((bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1)
    if len(raw) >= 4 and raw[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(raw):
            if raw[i] != 0xFF:
                break
            while i < len(raw) and raw[i] == 0xFF:
                i += 1
            if i >= len(raw):
                break
            marker = raw[i]
            i += 1
            if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
                continue
            if i + 2 > len(raw):
                break
            seg_len = struct.unpack(">H", raw[i : i + 2])[0]
            if seg_len < 2 or i + seg_len > len(raw):
                break
            if marker in (0xC0, 0xC1, 0xC2, 0xC3) and seg_len >= 7:
                h, w = struct.unpack(">HH", raw[i + 3 : i + 7])
                return (w, h)
            i += seg_len
    return None


def figure_html(figure: Figure, ident: str) -> str:
    if figure.is_svg():
        return f"<figure>{inline_svg(figure, ident)}</figure>"
    kind = mimetypes.guess_type(figure.src.name)[0] or "application/octet-stream"
    raw = figure.src.read_bytes()
    dims = _image_dimensions(raw)
    size_attrs = f' width="{dims[0]}" height="{dims[1]}"' if dims else ""
    data = base64.b64encode(raw).decode()
    return (
        f'<figure><img id="{ident}" alt="{escape(figure.alt)}"{size_attrs} '
        f'src="data:{kind};base64,{data}"></figure>'
    )


class Html:
    """Every piece of a deck as HTML, rendered with a single Pandoc call."""

    def __init__(self, deck: Deck) -> None:
        groups: list[list] = []
        for beat in deck.beats:
            groups.append([{"t": "Plain", "c": beat.title}])
            dressed = table.dress(beat.stage_blocks(), beat.targets())
            groups += [[block] for block in dressed]
            groups += [n.blocks for n in beat.notes]
        parts = fragments(groups, "-t", "html", "--mathml", "--wrap=none")
        # Pandoc writes tip="..." as data-tip. A title shows it where no script runs.
        parts = [
            re.sub(r' data-tip=("[^"]*")', r" data-tip=\1 title=\1", p) for p in parts
        ]
        # A range such as 3–6x stays on one line.
        made = (re.sub(r"(?<=\d)–(?=\d)", "–\u2060", part) for part in parts)
        self.unnamed = 0
        self.title: dict[str, str] = {}
        self.stage: dict[str, str] = {}
        self.notes: dict[str, list[str]] = {}
        for beat in deck.beats:
            self.title[beat.id] = next(made)
            shown = [
                figure_html(item, self.figure_id(item))
                if isinstance(item, Figure)
                else self.compare(item)
                if isinstance(item, Compare)
                else self.diff_html(item)
                if isinstance(item, diff.DiffBlock)
                else self.named(next(made), beat)
                for item in beat.stage
            ]
            self.stage[beat.id] = "\n".join(shown)
            self.notes[beat.id] = [next(made) for _ in beat.notes]

            said = re.findall(r'\b(?:id|data-part)="([^"]+)"', self.stage[beat.id])
            ids = {ident for names in said for ident in names.split()}
            lost = {t for n in beat.notes for t in n.targets if dom_id(t) not in ids}
            if lost:
                raise DeckError(
                    f"#{beat.id}: {', '.join(sorted(lost))} is not in the page"
                )

    def compare(self, side: Compare) -> str:
        """Pictures side by side. Charts keep the widths they were drawn for, so that
        their words are one size and their scales one length."""
        drawn = [f.chart.wide if f.chart else 0 for f in side.figures]
        spare = [chart.WIDTH - chart.BETWEEN * (len(drawn) - 1) - sum(drawn)]
        images = drawn.count(0)
        wides = [wide or spare[0] / images for wide in drawn]
        columns = " ".join(f"{wide:.0f}fr" for wide in wides)
        panels = ""
        for picture, wide in zip(side.figures, wides, strict=True):
            made = figure_html(picture, self.figure_id(picture))
            label = f'<p class="panel">{escape(picture.label)}</p>'
            share = f' style="--share:{100 * wide / max(wides):.1f}%"'
            panels += made.replace(
                "<figure>", f"<figure{share}>{label if picture.label else ''}", 1
            )
        ident = f' id="{dom_id(side.id)}"' if side.id else ""
        return f'<div class="compare"{ident} style="grid-template-columns:{columns}">{panels}</div>'

    def figure_id(self, figure: Figure) -> str:
        """An unnamed figure still needs an id of its own, to keep its styles to itself."""
        self.unnamed += not figure.id
        return dom_id(figure.id) if figure.id else f"unnamed-{self.unnamed}"

    @staticmethod
    def diff_html(block: diff.DiffBlock) -> str:
        """Prefix DiffBlock outer and part ids with dom_id()."""
        html = block.html
        if block.id:
            html = html.replace(f'id="{block.id}--', f'id="{dom_id(block.id)}--')
            html = html.replace(f'id="{block.id}"', f'id="{dom_id(block.id)}"')
        return html

    @staticmethod
    def named(html: str, beat: Beat) -> str:
        """Give targets their page ids."""
        for name in filter(None, beat.names):
            html = html.replace(f'id="{name}"', f'id="{dom_id(name)}"')
        return html


TBD_OPEN, TBD_CLOSE = (
    "\ue000",
    "\ue001",
)  # private characters, which Pandoc leaves alone


def spell_tbds(tree):
    """Write each TBD as its source has it, so that a gap never reads as a claim."""
    tree = copy.deepcopy(tree)
    for item in walk(tree):
        if item["t"] == "Span" and "tbd" in attributes(item)[1]:
            words = item["c"][1]
            item["c"][1] = [
                {"t": "Str", "c": TBD_OPEN},
                *words,
                {"t": "Str", "c": TBD_CLOSE},
            ]
    return tree


def tips(block: dict) -> list[str]:
    """What a block says only on pointing, so that a review of the talk sees it too."""
    spans = [i for i in walk(block) if i["t"] == "Span" and "tip" in attributes(i)[2]]
    return [f"- *{plain(s['c'][1])}:* {attributes(s)[2]['tip']}" for s in spans]


def told(figure: Figure) -> str:
    """A picture for a reader who sees only text."""
    if not figure.chart:
        return f"![{figure.alt}]({figure.src})"
    return f"[Chart: {figure.alt}]"


def markdown(deck: Deck, only: str | None = None) -> str:
    """Plain Markdown for reading in a chat: figures, notes in order, detours."""
    beats = [b for b in deck.beats if only in (None, b.id)]
    groups = [
        g
        for b in beats
        for g in (*([x] for x in b.stage_blocks()), *(n.blocks for n in b.notes))
    ]
    form = "markdown_strict+pipe_tables+grid_tables+tex_math_single_backslash-raw_html"
    made = iter(fragments(spell_tbds(groups), "-t", form, "--wrap=none"))
    out = [f"# {deck.title}", ""] if only is None else []
    if only is None and deck.subtitle:
        out += [deck.subtitle, ""]
    for beat in beats:
        ranked = beat.priority and (beat.down or beat.priority > 1)
        out += [
            f"{'### Down:' if beat.down else '##'} {plain(spell_tbds(beat.title))}"
            + (f" *(priority {beat.priority})*" if ranked else ""),
            "",
        ]
        for item in beat.stage:
            if isinstance(item, (Figure, Compare)):
                figures = item.figures if isinstance(item, Compare) else [item]
                out += [*map(told, figures), ""]
                continue
            if isinstance(item, diff.DiffBlock):
                if item.states:
                    body_txt = item.plain_text.rstrip()
                    fence = "````" if "```" in body_txt else "```"
                    out += [f"{fence}text\n{body_txt}\n{fence}", ""]
                else:
                    out += [item.plain_text, ""]
                continue
            out += [next(made).strip("\n"), ""]
            if said := tips(item):
                out += [*said, ""]
        for number, spoken in enumerate(beat.notes, 1):
            look = f" *(look: {', '.join(spoken.targets)})*" if spoken.targets else ""
            look += f" *(moves to: {', '.join(spoken.moves)})*" if spoken.moves else ""
            words = next(made).strip().replace("\n", "\n   ").replace(r"\[?\]", "[?]")
            out.append(f"{number}. {words}{look}")
        out.append("")
    return "\n".join(out).replace(TBD_OPEN, "TBD[").replace(TBD_CLOSE, "]")


def link_words(title: str) -> str:
    """A title without links of its own, which cannot nest inside another link."""
    return re.sub(r"</?a\b[^>]*>", "", title)


def outline(deck: Deck, html: Html) -> str:
    def entry(beat: Beat) -> str:
        return f'<a href="#{beat.id}">{link_words(html.title[beat.id])}</a>'

    main = [b for b in deck.beats if not b.down]
    items = ""
    for beat in main:
        details = " · ".join(map(entry, deck.detours(beat)))
        items += f"<li>{entry(beat)}"
        items += f'<div class="sub">{details}</div></li>' if details else "</li>"
    down = len(deck.beats) - len(main)
    count = f"{len(main)} slide{'s' * (len(main) != 1)}"
    count += f", {down} detail{'s' * (down != 1)}" if down else ""
    return (
        f'<details class="contents"><summary>Contents ({count})</summary>'
        f"<ol>{items}</ol></details>"
    )


def reading(deck: Deck, html: Html) -> str:
    """Each picture beside what is said about it. The other views copy from this."""
    out = []
    in_section = False
    for beat in deck.beats:
        notes = "".join(
            f'<li data-at="{" ".join(map(dom_id, n.targets))}">{text}</li>'
            for n, text in zip(beat.notes, html.notes[beat.id], strict=True)
        )
        body = (
            f'<div class="pair"><div class="picture">{html.stage[beat.id]}</div>'
            f'<ol class="notes">{notes}</ol></div>'
        )
        title = html.title[beat.id]
        if beat.down:
            summary = (
                f"<strong>{escape(beat.label)}</strong> — {title}"
                if beat.label and beat.label != beat.title_text
                else title
            )
            out.append(
                f'<details id="{beat.id}"><summary>{summary}</summary>{body}</details>'
            )
        else:
            out.append("</section>" if in_section else "")
            out.append(f'<section class="talk" id="{beat.id}"><h2>{title}</h2>{body}')
            in_section = True
    subtitle = f"<p>{escape(deck.subtitle)}</p>" if deck.subtitle else ""
    return (
        f"<header><h1>{escape(deck.title)}</h1>{subtitle}</header>"
        f"{outline(deck, html)}" + "\n".join(out) + "</section>"
    )


def slide_data(
    deck: Deck,
    html: Html,
    *,
    include_evidence: bool = True,
    typo: typography.Typography | None = None,
) -> str:
    """What talk.js needs beyond the reading page: the order, lighting and look of slides."""
    beats = []
    for beat in deck.beats:
        parent = deck.parent(beat)
        states = [{dom_id(t): name for t, name in s.items()} for s in lighting(beat)]
        beat_tbds = [
            plain(s["c"][1])
            for s in walk(
                [beat.title, beat.stage_blocks(), [n.blocks for n in beat.notes]]
            )
            if s["t"] == "Span" and "tbd" in s["c"][0][1]
        ]
        beat_hyps = [
            plain(n.blocks).strip()
            for n in beat.notes
            if plain(n.blocks).lstrip().startswith(("[?]", "[hyp]"))
        ]
        notes_text = " ".join(plain(n.blocks).strip() for n in beat.notes)
        alt_text = " ".join(f.alt for f in beat.figures() if f.alt)
        tips_text = " ".join(
            f"{plain(s['c'][1])} {attributes(s)[2]['tip']}"
            for s in walk([beat.stage_blocks(), [n.blocks for n in beat.notes]])
            if s["t"] == "Span" and "tip" in attributes(s)[2]
        )
        beats.append(
            {
                "id": beat.id,
                "title": link_words(html.title[beat.id]),
                "titleText": beat.title_text,
                "label": beat.label,
                "chip": beat.label or beat.id,
                "parent": parent.id if parent else None,
                "downs": [d.id for d in deck.detours(beat)],
                "notes": len(beat.notes),
                "words": [n.words for n in beat.notes],
                "priority": beat.priority,
                "states": states,
                "tbds": beat_tbds,
                "hyps": beat_hyps,
                "notesText": notes_text,
                "altText": alt_text,
                "tipsText": tips_text,
            }
        )
        if coming := arrivals(beat):
            beats[-1]["arrivals"] = {dom_id(t): dom_id(s) for t, s in coming.items()}
        moving = {dom_id(f.id): f.motion.data() for f in beat.figures() if f.motion}
        for motion in moving.values():  # as inline_svg does with the drawing itself
            motion["changes"] = [
                (index, key, [themed(value) for value in given])
                for index, key, given in motion["changes"]
            ]
        magic = [dom_id(d.id) for d in beat.diffs() if d.states and d.id]
        if moving or magic:
            places = [{dom_id(f): s for f, s in pose.items()} for pose in poses(beat)]
            beats[-1]["poses"] = places
            if moving:
                beats[-1]["motions"] = moving
            if magic:
                beats[-1]["magic"] = magic
    css = [(ASSETS / name).read_text() for name in ("common.css", "stage.css")]
    active_typo = (
        typo
        if typo is not None
        else (deck.typography if deck.typography is not None else typography.default())
    )
    if typo_slide_css := typography.css(active_typo, target="slide"):
        css.append(typo_slide_css)
    ev_items = (
        [
            entry.data() | {"domTarget": dom_id(entry.target) if entry.target else ""}
            for entry in deck.evidence
        ]
        if include_evidence
        else []
    )
    data = {
        "title": deck.title,
        "subtitle": deck.subtitle,
        "slug": hashlib.sha1(str(deck.path.resolve()).encode()).hexdigest()[:10],
        "minutes": deck.target_minutes(),
        "beats": beats,
        "evidence": ev_items,
        "light": LIGHT,
        "css": "\n".join(css),
    }
    return json.dumps(data).replace("<", "\\u003c")


CHROME = """
<nav id="ui-views" aria-label="Views">
<span class="title">{title}</span>
<button type="button" data-view="read" title="→ / ← top-level notes · ↓ / ↑ all notes incl. details · [/] skip slide · ⌫/u up">Reading</button>
<button type="button" data-view="slides" title="→ / ← follow top-level slides; ↓ / ↑ walk every slide and detail leaf in order">Slides</button>
<button type="button" data-view="clicks" title="All frames across every click">Storyboard</button>
<button type="button" data-view="evidence" title="Provenance, runs, caveats and open items by beat">Evidence</button>
<button type="button" data-view="presenter" title="In-tab Presenter HUD (P); works even when popups are blocked">Presenter HUD</button>
<button type="button" id="ui-jump" title="Search slides, detours, and evidence (/ or Ctrl+K)">Jump (/)</button>
<button type="button" id="ui-spotlight" data-mode="full" title="Cycle defocus/blur & dimming: Full → 50% (no blur) → Off">Spotlight: Full</button>
<button type="button" id="ui-review" aria-pressed="false" title="Highlight provenance-backed figures and tables; hover for source, click to open Evidence">Provenance</button>
<button type="button" id="ui-present" title="Slides here, your notes and the pace in a second window (S in the slides)">Pop-out</button>
<button type="button" class="dismiss" aria-label="Hide this bar" title="Hide this bar">×</button>
</nav>
<button type="button" id="ui-views-show" aria-label="Show the view bar" title="Show the view bar" hidden>☰</button>
"""
PLAYER = """
<div id="ui-slides" hidden><div class="player">
<div class="reveal"><div class="slides"></div></div>
<aside class="panel" aria-label="Speaker notes"><div class="panel-body" id="ui-panel-body"></div>
<div class="steps"><button type="button" id="ui-back">← Back</button><span id="ui-step"></span>
<button type="button" id="ui-forward">Next →</button></div></aside>
</div></div>
<div id="ui-clicks" hidden></div>
<div id="ui-evidence" hidden></div>
<div id="ui-presenter" hidden></div>
<div id="ui-ev-pop" class="ev-pop" role="tooltip" hidden></div>
<div id="ui-palette" class="palette-backdrop" hidden>
  <div class="palette" role="dialog" aria-modal="true" aria-label="Jump to slide, detour, or evidence">
    <div class="palette-head">
      <input type="search" id="ui-palette-input" placeholder="Search slides, detours, notes, or refs… (e.g. lao, csf)" autocomplete="off">
      <button type="button" id="ui-palette-close" aria-label="Close">Esc</button>
    </div>
    <ul id="ui-palette-list" role="listbox"></ul>
    <div class="palette-foot"><span>↑↓ select</span><span>Enter jump</span><span>Tab preview</span><span>Alt+← return</span></div>
  </div>
</div>
<button type="button" id="ui-return" class="return-pill" hidden></button>
<button type="button" id="ui-exit" hidden>Exit audience screen (Esc)</button>
<div id="ui-hint" role="status" hidden></div>
"""


def page(
    deck: Deck,
    html: Html | None = None,
    *,
    include_evidence: bool = True,
    typo: typography.Typography | None = None,
) -> str:
    """The whole talk in one file. Without scripts it is still the reading page."""
    html = html or Html(deck)
    body = reading(deck, html)
    active_typo = (
        typo
        if typo is not None
        else (deck.typography if deck.typography is not None else typography.default())
    )
    typo_page_css = typography.css(active_typo, target="page", html=body)
    inter_css = fonts.css(body) if typography.uses_inter(active_typo) else ""
    styles = "\n".join(
        filter(
            None,
            [
                (ASSETS / "common.css").read_text(),
                reveal.css(),
                (ASSETS / "talk.css").read_text(),
                inter_css,
                mathfont.css(body),
                typo_page_css,
            ],
        )
    )
    scripts = "".join(
        f"<script>{(ASSETS / name).read_text()}</script>"
        for name in ("tips.js", "speaker.js", "talk.js")
    )
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{escape(deck.title)}</title><style>{styles}</style></head><body>"
        f'{CHROME.format(title=escape(deck.title))}<main id="ui-read">{body}</main>{PLAYER}'
        f'<script type="application/json" id="talk-data">{slide_data(deck, html, include_evidence=include_evidence, typo=active_typo)}</script>'
        f"{reveal.script()}{scripts}"
        "</body></html>\n"
    )
