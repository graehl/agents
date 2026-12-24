"""Write a talk as review Markdown, a reading page, or a click-through stage."""

from __future__ import annotations

import base64
import json
import mimetypes
import re
import tempfile
from html import escape
from pathlib import Path

from talk_build import mathfont, slipshow
from talk_build.deck import Beat, Deck, DeckError, Figure, fragments, lighting

ASSETS = Path(__file__).resolve().parent
# The look of each lighting state on stage. "future" is blurred, so the audience
# sees that something is coming but cannot read ahead of the speaker.
LIGHT = {
    "future": {"filter": "blur(18px)", "opacity": "0.18"},
    "current": {"filter": "none", "opacity": "1"},
    "past": {"filter": "none", "opacity": "0.5"},
}


def dom_id(target: str) -> str:
    return "t-" + target.replace(".", "--")


def inline_svg(figure: Figure, ident: str) -> str:
    """The SVG itself, with its ids prefixed so figures cannot collide."""
    svg = figure.src.read_text()
    svg = re.sub(
        r"^\s*(<\?xml.*?\?>|<!DOCTYPE.*?>|<!--.*?-->|\s)*", "", svg, flags=re.S
    )
    prefix = ident + "--"
    ids = sorted(re.findall(r"""\bid=["']([^"']+)["']""", svg), key=len, reverse=True)
    svg = re.sub(r"""\bid=(["'])([^"']+)\1""", rf'id="{prefix}\2"', svg)
    svg = re.sub(r"""href=(["'])#([^"']+)\1""", rf'href="#{prefix}\2"', svg)
    svg = re.sub(r"""url\((["']?)#([^)"']+)\1\)""", rf"url(#{prefix}\2)", svg)

    def own_style(found: re.Match) -> str:
        """A style element applies to the whole page unless it is scoped."""
        css = re.sub(r"<!\[CDATA\[|\]\]>", "", found[2])
        if ids:
            any_id = "|".join(map(re.escape, ids))
            css = re.sub(rf"(?<!url\()#({any_id})(?![\w-])", rf"#{prefix}\1", css)
        return f"{found[1]}@scope (#{ident}) {{{css}}}</style>"

    svg = re.sub(r"(<style\b[^>]*>)(.*?)</style>", own_style, svg, flags=re.S)
    svg = re.sub(
        r"^(<svg\b[^>]*?)\s+\bid=[\"'][^\"']*[\"']", r"\1", svg, count=1, flags=re.S
    )
    opening = f'<svg id="{ident}" role="img" aria-label="{escape(figure.alt)}"'
    return svg.replace("<svg", opening, 1)


def figure_html(figure: Figure, ident: str) -> str:
    if figure.src.suffix == ".svg":
        return f"<figure>{inline_svg(figure, ident)}</figure>"
    kind = mimetypes.guess_type(figure.src.name)[0] or "application/octet-stream"
    data = base64.b64encode(figure.src.read_bytes()).decode()
    return (
        f'<figure><img id="{ident}" alt="{escape(figure.alt)}" '
        f'src="data:{kind};base64,{data}"></figure>'
    )


class Html:
    """Every piece of a deck as HTML, rendered with a single Pandoc call."""

    def __init__(self, deck: Deck) -> None:
        groups: list[list] = []
        for beat in deck.beats:
            groups.append([{"t": "Plain", "c": beat.title}])
            groups += [[block] for block in beat.stage_blocks()]
            groups += [n.blocks for n in beat.notes]
        made = iter(fragments(groups, "-t", "html", "--mathml", "--wrap=none"))
        self.unnamed = 0
        self.title: dict[str, str] = {}
        self.stage: dict[str, str] = {}
        self.notes: dict[str, list[str]] = {}
        for beat in deck.beats:
            self.title[beat.id] = next(made)
            shown = [
                figure_html(item, self.figure_id(item))
                if isinstance(item, Figure)
                else self.named(next(made), beat)
                for item in beat.stage
            ]
            self.stage[beat.id] = "\n".join(shown)
            self.notes[beat.id] = [next(made) for _ in beat.notes]

            ids = set(re.findall(r'\bid="([^"]+)"', self.stage[beat.id]))
            lost = {t for n in beat.notes for t in n.targets if dom_id(t) not in ids}
            if lost:
                raise DeckError(
                    f"#{beat.id}: {', '.join(sorted(lost))} is not in the page"
                )

    def figure_id(self, figure: Figure) -> str:
        """An unnamed figure still needs an id of its own, to keep its styles to itself."""
        self.unnamed += not figure.id
        return dom_id(figure.id) if figure.id else f"unnamed-{self.unnamed}"

    @staticmethod
    def named(html: str, beat: Beat) -> str:
        """Give targets their page ids; a .row span names the table row it is in."""
        for name in filter(None, beat.names):
            row = re.compile(
                rf'<tr([^>]*)>((?:(?!</tr>).)*?)<span id="{re.escape(name)}" class="row">',
                re.S,
            )
            html = row.sub(rf'<tr id="{dom_id(name)}"\1>\2<span>', html)
            html = html.replace(f'id="{name}"', f'id="{dom_id(name)}"')
        return html


def markdown(deck: Deck, only: str | None = None) -> str:
    """Plain Markdown for reading in a chat: figures, notes in order, detours."""
    beats = [b for b in deck.beats if only in (None, b.id)]
    groups = [
        g
        for b in beats
        for g in (*([x] for x in b.stage_blocks()), *(n.blocks for n in b.notes))
    ]
    form = "markdown_strict+pipe_tables+grid_tables+tex_math_single_backslash-raw_html"
    made = iter(fragments(groups, "-t", form, "--wrap=none"))
    out = [f"# {deck.title}", ""] if only is None else []
    if only is None and deck.subtitle:
        out += [deck.subtitle, ""]
    for beat in beats:
        out += [f"{'### Down:' if beat.down else '##'} {beat.title_text}", ""]
        for item in beat.stage:
            shown = (
                f"![{item.alt}]({item.src})" if isinstance(item, Figure) else next(made)
            )
            out += [shown.strip("\n"), ""]
        for number, spoken in enumerate(beat.notes, 1):
            look = f" *(look: {', '.join(spoken.targets)})*" if spoken.targets else ""
            words = next(made).strip().replace("\n", "\n   ")
            out.append(f"{number}. {words}{look}")
        out.append("")
    return "\n".join(out)


def page(deck: Deck, html: Html | None = None) -> str:
    """One scrolling page: each picture beside what is said about it."""
    html = html or Html(deck)
    out = []
    open_detour = False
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
            out.append(
                f'<details id="{beat.id}"><summary>{title}</summary>{body}</details>'
            )
        else:
            out.append("</section>" if open_detour else "")
            out.append(f'<section id="{beat.id}"><h2>{title}</h2>{body}')
            open_detour = True
    out.append("</section>")
    subtitle = f"<p>{escape(deck.subtitle)}</p>" if deck.subtitle else ""
    body = "\n".join(out)
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{escape(deck.title)}</title><style>{(ASSETS / 'common.css').read_text()}"
        f"{(ASSETS / 'page.css').read_text()}{mathfont.css(body)}</style></head><body>"
        f"<header><h1>{escape(deck.title)}</h1>{subtitle}</header><main>"
        + body
        + f"</main><script>{(ASSETS / 'page.js').read_text()}</script></body></html>\n"
    )


def prefix_ids(fragment: str, prefix: str) -> str:
    """Namespace local HTML/SVG ids and references so one beat can appear many times."""
    code_re = re.compile(r"(<pre\b.*?</pre>|<code\b.*?</code>)", flags=re.S)
    parts = code_re.split(fragment)
    non_code = "".join(parts[0::2])
    ids = sorted(
        set(re.findall(r"""\bid=["']([^"']+)["']""", non_code)), key=len, reverse=True
    )
    if not ids:
        return fragment
    id_set = set(ids)
    any_id = "|".join(map(re.escape, ids))

    def rewrite_style(found: re.Match) -> str:
        def sub_sel(m: re.Match) -> str:
            return re.sub(rf"(?<!url\()#({any_id})(?![\w-])", rf"#{prefix}\1", m[0])

        css = re.sub(r"[^{}]+(?=\{)", sub_sel, found[2])
        return f"{found[1]}{css}</style>"

    def rewrite_href(found: re.Match) -> str:
        return f'href="#{prefix}{found[2]}"' if found[2] in id_set else found[0]

    def rewrite_url(found: re.Match) -> str:
        return f"url(#{prefix}{found[2]})" if found[2] in id_set else found[0]

    for i in range(0, len(parts), 2):
        chunk = re.sub(r"""\bid=(["'])([^"']+)\1""", rf'id="{prefix}\2"', parts[i])
        chunk = re.sub(r"""href=(["'])#([^"']+)\1""", rewrite_href, chunk)
        chunk = re.sub(r"""url\((["']?)#([^)"']+)\1\)""", rewrite_url, chunk)
        chunk = re.sub(
            r"(<style\b[^>]*>)(.*?)</style>", rewrite_style, chunk, flags=re.S
        )
        parts[i] = chunk
    return "".join(parts)


def steps_page(deck: Deck, html: Html | None = None) -> str:
    """The 16:9 stage unrolled in pure HTML/SVG/MathML (no screenshots), with expandable detours."""
    html = html or Html(deck)
    steps_index = first_steps(deck)
    main_beats = [b for b in deck.beats if not b.down]
    detour_count = sum(b.down for b in deck.beats)

    def page_link(beat: Beat) -> str:
        return f'<a href="#{beat.id}">{link_words(html.title[beat.id])}</a>'

    def beat_way_back(beat: Beat) -> str:
        parent = deck.parent(beat)
        return f'<p class="detour">Detail of: {page_link(parent)}</p>' if parent else ""

    def beat_details(beat: Beat) -> str:
        found = " · ".join(page_link(d) for d in deck.detours(beat))
        return f'<p class="details">Details: {found}</p>' if found else ""

    def render_step_row(
        slide_inner: str, said: str, step_num: int, style_rules: str = ""
    ) -> str:
        style_tag = f"<style>{style_rules}</style>" if style_rules else ""
        return (
            '<div class="step">'
            '<div class="slide-frame">'
            f'<div class="slide-canvas">{style_tag}{slide_inner}'
            f'<span class="slide-num">{step_num}</span></div>'
            "</div>"
            f'<div class="step-note">{said}</div>'
            "</div>"
        )

    def render_beat_steps(beat: Beat, b_idx: int) -> str:
        states = lighting(beat)
        label = beat_way_back(beat)
        foot = beat_details(beat)
        base_step = steps_index[beat.id]
        items = []
        for click, said in enumerate(
            ["<em>Before the first note</em>", *html.notes[beat.id]]
        ):
            prefix = f"s{b_idx}-{click}--"
            stage_html = prefix_ids(html.stage[beat.id], prefix)
            rules = "".join(
                f"#{prefix}{dom_id(t)}{{"
                + ";".join(f"{k}:{v}" for k, v in LIGHT[st].items())
                + "}"
                for t, st in states[click].items()
            )
            inner = (
                f'<div class="beat">{label}'
                f"<h1>{html.title[beat.id]}</h1>"
                f'<div class="picture">{stage_html}</div>'
                f"{foot}</div>"
            )
            items.append(render_step_row(inner, said, base_step + click, rules))
        return "\n".join(items)

    outline_items = []
    for beat in main_beats:
        sub = deck.detours(beat)
        sub_html = (
            ' <span class="sub">(' + " · ".join(page_link(d) for d in sub) + ")</span>"
            if sub
            else ""
        )
        outline_items.append(f"<li>{page_link(beat)}{sub_html}</li>")
    outline = (
        '<details class="outline" open>'
        f"<summary>Outline ({len(main_beats)} beats, {detour_count} detours)</summary>"
        f"<ol>{''.join(outline_items)}</ol></details>"
    )

    subtitle = f"<p>{escape(deck.subtitle)}</p>" if deck.subtitle else ""
    opening_inner = (
        '<div class="opening"><h1>'
        + escape(deck.title)
        + "</h1>"
        + (f"<p>{escape(deck.subtitle)}</p>" if deck.subtitle else "")
        + "</div>"
    )
    sections = [
        f"<header><h1>{escape(deck.title)}</h1>{subtitle}</header>",
        outline,
        render_step_row(opening_inner, "<em>Title slide</em>", 0),
    ]
    open_section = False
    for b_idx, beat in enumerate(deck.beats):
        rendered_steps = render_beat_steps(beat, b_idx)
        if beat.down:
            n_notes = len(beat.notes)
            sections.append(
                f'<details class="down" id="{beat.id}">'
                f"<summary>Detail: {link_words(html.title[beat.id])} ({n_notes} notes)</summary>"
                f'<div class="steps">{rendered_steps}</div></details>'
            )
        else:
            if open_section:
                sections.append("</section>")
            sections.append(
                f'<section id="{beat.id}"><h2>{html.title[beat.id]}</h2>{rendered_steps}'
            )
            open_section = True
    if open_section:
        sections.append("</section>")

    body = "\n".join(sections)
    css = (
        (ASSETS / "common.css").read_text()
        + (ASSETS / "stage.css").read_text()
        + (ASSETS / "steps.css").read_text()
        + mathfont.css(body)
    )
    script_js = (ASSETS / "steps.js").read_text()
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{escape(deck.title)}: every click</title>"
        f"<style>{css}</style></head><body>{body}"
        f"<script>{script_js}</script></body></html>\n"
    )


def one_line(html: str) -> str:
    """CommonMark ends a raw HTML block at a blank line. Code keeps its line breaks."""
    html = re.sub(
        r"<pre\b.*?</pre>", lambda m: m[0].replace("\n", "&#10;"), html, flags=re.S
    )
    return re.sub(r"\s*\n\s*", " ", html)


def script(state: dict[str, str], before: dict[str, str] | None) -> str:
    calls = [
        f"slip.setStyle(document.getElementById({json.dumps(dom_id(target))}), "
        f"{json.dumps(style)}, {json.dumps(value)});"
        for target, name in state.items()
        if before is None or before[target] != name
        for style, value in LIGHT[name].items()
    ]
    return "\n".join(calls)


def playing_order(deck: Deck) -> list[Beat]:
    """Slipshow plays a single line of slides, so detours follow the main talk."""
    return sorted(deck.beats, key=lambda b: b.down)


def first_steps(deck: Deck) -> dict[str, int]:
    """The step that opens each beat. The opening slide is 0 and every note is one more."""
    steps, at = {}, 1
    for beat in playing_order(deck):
        steps[beat.id] = at
        at += len(beat.notes) + 1
    return steps


def link_words(title: str) -> str:
    """A title without links of its own, which cannot nest inside another link."""
    return re.sub(r"</?a\b[^>]*>", "", title)


def link(beat: Beat, deck: Deck, html: Html) -> str:
    step = first_steps(deck)[beat.id]
    return f'<a href="#{step}" data-step="{step}">{link_words(html.title[beat.id])}</a>'


def way_back(beat: Beat, deck: Deck, html: Html) -> str:
    """Above a detour's title: the beat it belongs to, which is also the way back."""
    parent = deck.parent(beat)
    return (
        f'<p class="detour">Detail of: {link(parent, deck, html)}</p>' if parent else ""
    )


def details(beat: Beat, deck: Deck, html: Html) -> str:
    """Below a beat's picture: its detours."""
    found = " · ".join(link(d, deck, html) for d in deck.detours(beat))
    return f'<p class="details">Details: {found}</p>' if found else ""


def frame(deck: Deck, html: Html) -> str:
    """What the stage page holds around the player: speaker notes and the way to detours."""
    order = playing_order(deck)
    index = {beat.id: i for i, beat in enumerate(order)}
    steps = first_steps(deck)
    beats = [
        {
            "title": link_words(html.title[beat.id]),
            "step": steps[beat.id],
            "notes": html.notes[beat.id],
            "parent": index[deck.parent(beat).id] if beat.down else None,
            "downs": [index[d.id] for d in deck.detours(beat)],
        }
        for beat in order
    ]
    said = "".join(n for b in beats for n in b["notes"]) + "".join(html.title.values())
    data = json.dumps(beats).replace("<", "\\u003c")
    css = (ASSETS / "common.css").read_text() + (ASSETS / "stage-frame.css").read_text()
    return (
        f"<style>{css}{mathfont.css(said)}</style>"
        '<aside id="talk-notes" aria-label="Speaker notes"></aside>'
        '<button id="talk-notes-toggle" type="button">Notes (n)</button>'
        f'<script type="application/json" id="talk-beats">{data}</script>'
        f"<script>{(ASSETS / 'stage.js').read_text()}</script>"
    )


def stage_source(deck: Deck, html: Html | None = None) -> str:
    """The talk in Slipshow's own syntax: one slide per beat, one click per note."""
    html = html or Html(deck)
    names = " ".join(
        dom_id(t)
        for b in deck.beats
        for t in dict.fromkeys(x for n in b.notes for x in n.targets)
    )
    slides = [
        '<div class="opening"><h1>'
        + escape(deck.title)
        + "</h1><p>"
        + escape(deck.subtitle)
        + "</p></div>"
    ]
    for number, beat in enumerate(playing_order(deck)):
        states = lighting(beat)
        first = "".join(
            f"#{dom_id(t)}{{" + ";".join(f"{k}:{v}" for k, v in LIGHT[s].items()) + "}"
            for t, s in states[0].items()
        )
        label = way_back(beat, deck, html)
        parts = [
            one_line(
                f'<div class="beat" id="b-{beat.id}"><style>{first}</style>{label}'
                f"<h1>{html.title[beat.id]}</h1>"
                f'<div class="picture">{html.stage[beat.id]}</div>'
                f"{details(beat, deck, html)}</div>"
            )
        ]
        for click, text in enumerate(html.notes[beat.id]):
            key = f"{number}-{click}"
            run = script(states[click + 1], states[click])
            action = f'exec="s{key}" ' if run else ""
            parts += [
                f'{{{action}speaker-note="n{key}"}}',
                f"{{#n{key}}}\n" + one_line(f"<div>{text}</div>"),
            ]
            if run:
                parts.append(f"{{#s{key}}}\n```slip-script\n{run}\n```")
        slides.append("\n\n".join(parts))
    head = (
        "---\n"
        "dimension: 16:9\n"
        "attributes: { children:slide children:enter=~duration:0 }\n"
        "toplevel-attributes: {}\n"
        "css: stage.css\n"
        f"external-ids: {names}\n"
        "---\n\n"
    )
    return head + "\n\n---\n\n".join(slides) + "\n"


def write_stage(deck: Deck, output: Path, html: Html | None = None) -> None:
    html = html or Html(deck)
    text = stage_source(deck, html)
    with tempfile.TemporaryDirectory() as scratch:
        source = Path(scratch) / "stage.md"
        source.write_text(text)
        css = [(ASSETS / name).read_text() for name in ("common.css", "stage.css")]
        css.append(mathfont.css(text))
        (Path(scratch) / "stage.css").write_text("\n".join(css))
        slipshow.compile_html(source, output)
    made, closing, rest = output.read_text().rpartition("</body>")
    if not closing:
        raise slipshow.SlipshowError(
            "the compiled stage has no </body> to add notes to"
        )
    output.write_text(made + frame(deck, html) + closing + rest)
