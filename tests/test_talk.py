"""Tests for talk_build and scripts/talk on a small talk written to a temp dir.

Parsing needs the Pandoc that Quarto bundles, so everything skips without it.
The stage test also needs the pinned Slipshow already unpacked, to stay offline.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from talk_build import check, deck, mathfont, pinned, render, slipshow  # noqa: E402

BROWSERS = list(Path.home().glob(".cache/ms-playwright/chromium_headless_shell-*"))
pytestmark = pytest.mark.skipif(shutil.which("quarto") is None, reason="needs quarto")

SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">'
    '<g id="low"><path d="M0 0"/></g><g id="high"><path d="M1 1"/></g></svg>'
)
TALK = """---
title: "Two curves"
minutes: 2
---

# Loss fades {#fades}

![Loss falls.](curve.svg){#curve}

TBD[Repeat over seeds.]{#seeds}

- [It starts high.]{at="curve.high"}
- Nothing to point at here.
- [Then it falls.]{at="curve.low"}
- [Both.]{at="curve"}

<!-- ref: data/secret-path.csv; one seed -->

## How it works {#how .down}

| Rule | Score |
|:--|--:|
| [Shrink]{#shrink .row} | \\(x^2\\) |

- [Shrink it.]{at="shrink"}

<!-- ref: run.py -->
"""


@pytest.fixture
def talk(tmp_path):
    (tmp_path / "curve.svg").write_text(SVG)

    def write(source: str = TALK) -> deck.Deck:
        (tmp_path / "talk.md").write_text(source)
        return deck.load(tmp_path / "talk.md")

    return write


def codes(found, level="error"):
    return {p["code"] for p in found if p["level"] == level}


def test_beats_notes_and_evidence(talk):
    fades, how = talk().beats
    assert (fades.down, how.down) == (False, True)
    assert [n.targets for n in fades.notes] == [
        ["curve.high"],
        [],
        ["curve.low"],
        ["curve"],
    ]
    assert fades.names == ["curve", "seeds"]
    assert fades.refs == ["data/secret-path.csv; one seed"]


def test_lighting_depends_only_on_the_notes_so_far(talk):
    arrive, high, silent, low, both = deck.lighting(talk().beats[0])
    assert arrive == {"curve.high": "future", "curve.low": "future"}
    assert high == {"curve.high": "current", "curve.low": "future"}
    assert silent == high  # a note that points at nothing leaves the picture alone
    assert low == {"curve.high": "past", "curve.low": "current"}
    assert both == {"curve.high": "current", "curve.low": "current"}


def test_a_good_talk_reports_only_its_open_item(talk):
    found = check.problems(talk())
    assert [(p["level"], p["message"]) for p in found] == [
        ("tbd", "Repeat over seeds.")
    ]


@pytest.mark.parametrize(
    ("old", "new", "code"),
    [
        ("curve.high", "curve.hihg", "unknown-part"),
        ('at="shrink"', 'at="shrnk"', "unknown-target"),
        ("{#shrink .row}", "{#curve .row}", "duplicate-id"),
        ("curve.svg", "missing.svg", "missing-figure"),
        ("![Loss falls.]", "![]", "no-alt"),
        ('- [Shrink it.]{at="shrink"}', "", "no-notes"),
        ("curve.high", "curve.hi.gh", "bad-name"),
        ("{#shrink .row}", "{#fig:shrink .row}", "bad-name"),
        ("{#curve}", "{#curve} and words", "inline-image"),
        ("curve.svg", "curve.pdf", "figure-type"),
    ],
)
def test_check_names_each_mistake(talk, old, new, code):
    assert old in TALK
    assert code in codes(check.problems(talk(TALK.replace(old, new, 1))))


@pytest.mark.parametrize(
    "heading", ["## How it works {#how}", "# How it works {#how .down}"]
)
def test_a_detour_needs_both_marks(talk, heading):
    with pytest.raises(deck.DeckError, match="How it works"):
        talk(TALK.replace("## How it works {#how .down}", heading))


@pytest.mark.parametrize(
    ("extra", "complaint"),
    [
        ("<video src='x.mp4'></video>", "raw HTML"),
        ("A claim.[^1]\n\n[^1]: Its footnote.", "footnotes"),
        (r"\(\undefinedmacro{x\)", "pandoc"),
    ],
)
def test_content_no_output_can_show_is_refused(talk, extra, complaint):
    with pytest.raises(deck.DeckError, match=complaint):
        deck_ = talk(TALK.replace("TBD[Repeat", f"{extra}\n\nTBD[Repeat"))
        render.page(deck_)


def test_a_file_without_beats_is_not_a_talk(talk):
    with pytest.raises(deck.DeckError, match="no beats"):
        talk("---\ntitle: x\n---\n")


def test_tbd_is_found_wherever_it_is_written(talk):
    source = TALK.replace(
        "TBD[Repeat over seeds.]{#seeds}", "TBD[Bare [with] brackets.]"
    )
    source = source.replace(
        "Nothing to point at here.", "About (TBD[five]{#n}) of them."
    )
    source = source.replace("\\(x^2\\)", "TBD[a cell]")
    open_items = [
        p["message"] for p in check.problems(talk(source)) if p["level"] == "tbd"
    ]
    assert open_items == ["Bare [with] brackets.", "five", "a cell"]


def test_evidence_never_reaches_a_page(talk):
    source = TALK.replace(
        "# Loss fades {", "# Loss fades <!-- ref: secret-path/title.csv --> {"
    )
    source = source.replace(
        "[Shrink it.]{", '[80%]{ref="secret-path.json#/x"} [Shrink it.]{'
    )
    talk_ = talk(source)
    assert talk_.beats[0].refs[0] == "secret-path/title.csv"
    assert "secret-path.json#/x" in talk_.beats[1].refs
    assert "secret-path" not in render.page(talk_) + render.stage_source(talk_)


def test_figure_styles_and_ids_stay_inside_their_figure(talk, tmp_path):
    styled = SVG.replace(
        '<g id="low">',
        "<style>.a{fill:red} #low .b{fill:url('#high')}</style><g id='low'>",
    )
    (tmp_path / "curve.svg").write_text(styled)
    html = render.page(talk())
    assert (
        "@scope (#t-curve) {.a{fill:red} #t-curve--low .b{fill:url(#t-curve--high)}}"
        in html
    )
    assert 'id="t-curve--low"' in html


def test_code_keeps_its_lines_on_the_stage(talk):
    source = render.stage_source(
        talk(TALK.replace("TBD[Rep", "```\none\n\n  two\n```\n\nTBD[Rep"))
    )
    assert "one&#10;&#10;  two" in source


def test_reading_page_is_self_contained_and_hides_evidence(talk):
    html = render.page(talk())
    assert "secret-path" not in html
    assert not re.search(r"""(?:src|href)=["'](?!#|data:)""", html)
    assert '<details id="how">' in html
    assert "<math" in html
    ids = re.findall(r'\bid="([^"]+)"', html)
    assert len(ids) == len(set(ids))
    for targets in re.findall(r'<li data-at="([^"]+)"', html):
        assert set(targets.split()) <= set(ids)


def test_row_target_names_the_whole_row(talk):
    html = render.page(talk())
    row = re.search(r'<tr id="t-shrink"[^>]*>.*?</tr>', html, re.S)
    assert row and "<math" in row[0]


def test_stage_has_one_step_per_note_and_detours_last(talk):
    talk_ = talk(TALK.replace("## How", "# More {#more}\n\nText\n\n- Said.\n\n## How"))
    source = render.stage_source(talk_)
    assert source.count("speaker-note=") == sum(len(b.notes) for b in talk_.beats)
    assert [b.id for b in render.playing_order(talk_)] == ["fades", "more", "how"]
    assert "secret-path" not in source


def test_markdown_view_keeps_order_and_targets(talk):
    text = render.markdown(talk())
    assert text.index("It starts high") < text.index("Then it falls")
    assert "*(look: curve.high)*" in text
    assert "### Down: How it works" in text


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [REPO / "scripts/talk", *args], capture_output=True, text=True
    )


def test_check_exit_code_follows_errors(talk, tmp_path):
    talk()
    good = run("check", str(tmp_path), "--json")
    assert good.returncode == 0, good.stderr
    assert json.loads(good.stdout)["detours"] == 1
    talk(TALK.replace("curve.high", "curve.nope"))
    assert run("check", str(tmp_path), "--json").returncode == 1
    assert run("build", str(tmp_path)).returncode == 3
    assert run("check", str(tmp_path / "absent.md")).returncode == 4


@pytest.mark.skipif(not slipshow.installed(), reason="pinned Slipshow is not unpacked")
def test_build_writes_both_pages_and_a_receipt(talk, tmp_path):
    talk()
    done = run("build", str(tmp_path), "--json")
    assert done.returncode == 0, done.stderr
    receipt = json.loads((tmp_path / "_build/talk.receipt.json").read_text())
    assert [i["path"] for i in receipt["inputs"]] == ["talk.md", "curve.svg"]
    assert "steps" in receipt and (tmp_path / "_build/steps.html").is_file()
    assert "secret-path" not in (tmp_path / "_build/stage.html").read_text()
    assert "secret-path" not in (tmp_path / "_build/steps.html").read_text()


def test_detour_and_its_beat_link_to_each_other(talk):
    talk_ = talk(TALK.replace("## How", "# More {#more}\n\nText\n\n- Said.\n\n## How"))
    source = render.stage_source(talk_)
    steps = render.first_steps(talk_)
    assert steps == {"fades": 1, "more": 6, "how": 8}  # one per beat, one per note
    parent = source[source.index('id="b-more"') : source.index('id="b-how"')]
    assert f'data-step="{steps["how"]}"' in parent
    detour = source[source.index('id="b-how"') :]
    assert f'Detail of: <a href="#{steps["more"]}"' in detour


def test_stage_frame_carries_every_note_without_references(talk):
    talk_ = talk(TALK.replace("Then it falls.", "Then *it* falls."))
    framed = render.frame(talk_, render.Html(talk_))
    data = re.search(r'id="talk-beats">(.*?)</script>', framed, re.S)[1]
    assert "<" not in data  # so nothing said can close the script early
    beats = json.loads(data)
    assert [len(b["notes"]) for b in beats] == [4, 1]
    assert "falls" in beats[0]["notes"][2]
    assert beats[1]["parent"] == 0 and beats[0]["downs"] == [1]
    assert "secret-path" not in framed


def test_math_font_is_embedded_only_when_needed(talk, monkeypatch):
    monkeypatch.setattr(mathfont, "css", lambda html: "MATHFONT" * ("<math" in html))
    assert "MATHFONT" in render.page(talk())
    assert "MATHFONT" not in render.page(talk(TALK.replace("\\(x^2\\)", "2")))


def test_evidence_paths_are_stripped_from_every_kind_of_markup(talk):
    talk_ = talk(
        TALK.replace("# Loss fades {#fades}", '# Loss fades {#fades ref="p0.json"}')
        .replace("It starts high.", 'It [is](https://x.org){ref="p1.json"} high.')
        .replace("Nothing to point", '`f(x)`{ref="p2.json"} Nothing to point')
    )
    assert set(talk_.beats[0].refs) >= {"p0.json", "p1.json", "p2.json"}
    built = render.page(talk_) + render.stage_source(talk_)
    assert not re.search(r"p\d\.json", built)


@pytest.mark.parametrize("code", ["`a TBD[1]`", "``TBD[1]``", "```\nx = TBD[1]\n```"])
def test_code_may_say_tbd(talk, code):
    talk_ = talk(TALK.replace("TBD[Repeat over seeds.]{#seeds}", f"See {code}\n\nEnd."))
    assert "TBD[1]" in render.page(talk_)
    assert not check.tbds(talk_.beats[0])


def test_a_tbd_in_the_front_matter_is_refused(talk):
    with pytest.raises(deck.DeckError, match="subtitle"):
        talk(TALK.replace("minutes: 2", 'minutes: 2\nsubtitle: "TBD[venue]"'))


def test_unnamed_figures_keep_apart(talk):
    source = TALK.replace(
        "TBD[Repeat over seeds.]{#seeds}", "![One.](curve.svg)\n\n![Two.](curve.svg)"
    )
    html = render.page(talk(source))
    ids = re.findall(r'\bid="([^"]+)"', html)
    assert len(ids) == len(set(ids))


def test_a_link_in_a_title_does_not_nest(talk):
    source = render.stage_source(
        talk(TALK.replace("How it works", "See [it](https://x.org)"))
    )
    details = re.search(r'<p class="details">.*?</p>', source)[0]
    assert details.count("<a ") == 1 and "See it" in details


def test_a_failed_download_is_reported_as_such():
    with pytest.raises(pinned.PinnedFileError, match="cannot download"):
        pinned.download("http://127.0.0.1:9/none", "0" * 64)


@pytest.mark.skipif(
    not (slipshow.installed() and shutil.which("uv") and BROWSERS),
    reason="needs the pinned Slipshow, uv and an installed Chromium",
)
def test_notes_and_jumps_work_inside_an_artifact(talk, tmp_path):
    render.write_stage(talk(), tmp_path / "stage.html")
    driver = REPO / "tests/talk_stage_browser.py"
    done = subprocess.run(
        ["uv", "run", "-q", "--script", driver, tmp_path],
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr[-800:]
    seen = json.loads(done.stdout)
    assert not seen["errors"]
    assert (seen["second_step"]["hash"], seen["second_step"]["layout"]) == (
        "#2",
        "notes-side",
    )
    assert "starts high" in seen["second_step"]["now"]
    assert seen["key_after_click_in_notes"]["hash"] == "#3"
    assert seen["mouse_at_rest"]["button"] == "0"
    assert seen["closed"]["layout"] == "" and seen["closed"]["query"] == ""
    assert seen["reopened"]["query"] == "?notes=side"
    assert (seen["detour"]["hash"], seen["detour"]["title"]) == ("#6", "How it works")
    assert (seen["back"]["hash"], seen["back"]["title"]) == ("#1", "Loss fades")
    assert (
        seen["history"] <= 2
    )  # about:blank and the talk: a jump adds nothing to go back to


def test_a_note_may_not_quote_a_percentage_the_slide_lacks(talk):
    source = TALK.replace("It starts high.", "It starts at 92%.")
    found = check.problems(talk(source))
    assert [p["message"] for p in found if p["code"] == "unseen-number"] == [
        "note 1 says 92%, which is not on the slide"
    ]
    shown = talk(source.replace("TBD[Repeat over seeds.]", "TBD[Repeat the 92%.]"))
    assert "unseen-number" not in codes(check.problems(shown), "warning")


def test_steps_page_unrolls_without_screenshots_and_has_unique_ids(talk):
    html = render.steps_page(talk())
    assert "data:image/png" not in html
    assert '<details class="outline"' in html
    assert '<details class="down" id="how">' in html
    assert '<div class="slide-canvas">' in html
    assert "secret-path" not in html
    ids = re.findall(r'\bid="([^"]+)"', html)
    assert len(ids) == len(set(ids))


def test_native_card_divs_and_note_tones_have_parity(talk):
    source = """---
title: "Cards"
minutes: 1
---

# Three modes {#modes}

::: {#c1 .card .accent-log}
**First mode**

Verdict [80%]{.tone-log}
:::

::: {#c2 .card .accent-wrong}
**Second mode**

Verdict [40%]{.tone-wrong}
:::

- [First mode gets [80%]{.tone-log}.]{at="c1"}
- [Second mode drops to [40%]{.tone-wrong}.]{at="c2"}

<!-- ref: data/example.csv -->
"""
    deck_ = talk(source)
    assert not check.problems(deck_)
    for built in (
        render.page(deck_),
        render.steps_page(deck_),
        render.stage_source(deck_),
    ):
        assert "card accent-log" in built
        assert 'class="tone-log"' in built
        assert 'class="tone-wrong"' in built
    assert 'id="t-c1"' in render.page(deck_)
    assert 'id="s0-1--t-c1"' in render.steps_page(deck_)


def test_prefix_ids_keeps_external_anchors_hex_colors_and_code_intact():
    frag = (
        '<a href="#how">detour</a>'
        '<svg id="fff" fill="#fff"><style>#fff{stroke:#fff}</style>'
        '<defs><clipPath id="c1"></clipPath></defs>'
        '<g clip-path="url(#c1)"><use href="#c1"/></g></svg>'
        '<code>id="fff" #fff</code>'
    )
    out = render.prefix_ids(frag, "s0-1--")
    assert '<a href="#how">detour</a>' in out
    assert 'fill="#fff"' in out
    assert "<style>#s0-1--fff{stroke:#fff}</style>" in out
    assert 'clip-path="url(#s0-1--c1)"' in out
    assert 'href="#s0-1--c1"' in out
    assert '<code>id="fff" #fff</code>' in out


def test_inline_svg_replaces_existing_root_id(tmp_path):
    svg = tmp_path / "rooted.svg"
    svg.write_text('<svg id="old-root" viewBox="0 0 10 10"><g id="p1"/></svg>')
    out = render.inline_svg(deck.Figure("rooted", svg, "alt"), "t-rooted")
    opening = out[: out.index(">") + 1]
    assert opening.count("id=") == 1
    assert 'id="t-rooted"' in opening
    assert 'id="t-rooted--p1"' in out
