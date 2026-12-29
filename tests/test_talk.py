"""Tests for talk_build and scripts/talk on a small talk written to a temp dir.

Parsing needs the Pandoc that Quarto bundles, so everything skips without it.
The browser test also needs uv and an installed Chromium.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from talk_build import chart, check, deck, mathfont, pinned, render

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
    states = deck.lighting(talk().beats[0])
    # The figure itself, named last, never dims: its axes are there from the start.
    assert {state.pop("curve") for state in states} == {"current"}
    arrive, high, silent, low, both = states
    assert arrive == {"curve.high": "current", "curve.low": "current"}
    assert high == {"curve.high": "current", "curve.low": "past"}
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
    html = render.page(talk_)
    read_part = re.search(r'<main id="ui-read">.*?</main>', html, re.S)[0]
    assert "secret-path" not in read_part
    assert "secret-path" not in render.page(talk_, include_evidence=False)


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


def test_reading_page_is_self_contained_and_hides_evidence(talk):
    d = talk()
    html = render.page(d)
    read_section = re.search(r'<main id="ui-read">.*?</main>', html, re.S)
    assert read_section and "secret-path" not in read_section[0]
    assert "secret-path" not in render.page(d, include_evidence=False)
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


def test_markdown_view_keeps_order_and_targets(talk):
    text = render.markdown(talk())
    assert text.index("It starts high") < text.index("Then it falls")
    assert "*(look: curve.high)*" in text
    assert "### Down: How it works" in text


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [REPO / "scripts/talk", *args], capture_output=True, text=True
    )


def test_range_stays_on_one_line(talk):
    source = re.sub(r"(?m)^# .*?(?= \{#|$)", "# Runs 3–6x shorter", TALK, count=1)
    assert "3–\u20606x" in render.page(talk(source))


def test_check_exit_code_follows_errors(talk, tmp_path):
    talk()
    good = run("check", str(tmp_path), "--json")
    assert good.returncode == 0, good.stderr
    assert json.loads(good.stdout)["detours"] == 1
    talk(TALK.replace("curve.high", "curve.nope"))
    assert run("check", str(tmp_path), "--json").returncode == 1
    assert run("build", str(tmp_path)).returncode == 3
    assert run("check", str(tmp_path / "absent.md")).returncode == 4


def test_build_writes_the_page_and_a_receipt(talk, tmp_path):
    talk()
    (tmp_path / "_build").mkdir()
    (tmp_path / "_build/stage.html").write_text("from an older build")
    (tmp_path / ".git").mkdir()  # so paths are shown relative to this directory
    done = run("build", str(tmp_path), "--json")
    assert done.returncode == 0, done.stderr
    receipt = json.loads((tmp_path / "_build/talk.receipt.json").read_text())
    assert [i["path"] for i in receipt["inputs"]] == ["talk.md", "curve.svg"]
    # The user is told the page's own path, never through JSON on stdout.
    page = tmp_path / "_build/talk.html"
    assert f"# _acli.commentary: Built [_build/talk.html](<{page}>)" in done.stderr
    quiet = run("build", str(tmp_path), "--json", "--no-commentary")
    assert "_acli.commentary" not in quiet.stderr
    assert not (tmp_path / "_build/stage.html").exists()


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
    built = render.page(talk_)
    read_part = re.search(r'<main id="ui-read">.*?</main>', built, re.S)[0]
    assert not re.search(r"p\d\.json", read_part)
    assert not re.search(r"p\d\.json", render.page(talk_, include_evidence=False))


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


def test_a_failed_download_is_reported_as_such():
    with pytest.raises(pinned.PinnedFileError, match="cannot download"):
        pinned.download("http://127.0.0.1:9/none", "0" * 64)


def test_a_note_may_not_quote_a_percentage_the_slide_lacks(talk):
    source = TALK.replace("It starts high.", "It starts at 92%.")
    found = check.problems(talk(source))
    assert [p["message"] for p in found if p["code"] == "unseen-number"] == [
        "note 1 says 92%, which is not on the slide"
    ]
    shown = talk(source.replace("TBD[Repeat over seeds.]", "TBD[Repeat the 92%.]"))
    assert "unseen-number" not in codes(check.problems(shown), "warning")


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
    built = render.page(deck_)
    assert "card accent-log" in built
    assert 'class="tone-log"' in built
    assert 'class="tone-wrong"' in built
    assert 'id="t-c1"' in built


def test_inline_svg_replaces_existing_root_id(tmp_path):
    svg = tmp_path / "rooted.svg"
    svg.write_text('<svg id="old-root" viewBox="0 0 10 10"><g id="p1"/></svg>')
    out = render.inline_svg(deck.Figure("rooted", svg, "alt"), "t-rooted")
    opening = out[: out.index(">") + 1]
    assert opening.count("id=") == 1
    assert 'id="t-rooted"' in opening
    assert 'id="t-rooted--p1"' in out


def slide_data(html: str) -> dict:
    data = re.search(r'id="talk-data">(.*?)</script>', html, re.S)[1]
    assert "<" not in data  # so no title can close the script early
    return json.loads(data)


def test_slides_know_their_detours_and_the_light_of_every_click(talk):
    source = TALK.replace("## How it works", "## See [it](https://x.org)")
    source = source.replace("## See", "# More {#more}\n\nText\n\n- Said.\n\n## See")
    beats = {b["id"]: b for b in slide_data(render.page(talk(source)))["beats"]}
    assert beats["more"]["downs"] == ["how"] and beats["how"]["parent"] == "more"
    assert "<a" not in beats["how"]["title"]  # a link cannot hold another
    for beat in beats.values():
        assert len(beat["states"]) == beat["notes"] + 1
    assert beats["fades"]["states"][1]["t-curve--low"] == "past"


CHART = """
```{#wer .chart}
form: lines
alt: Healing ends lower.
unit: "%"
series:
  - {id: joint, name: Joint, role: rival, points: {500: 27.6, 3000: 20.5}}
  - {id: heal, name: "Average, then heal", role: focus, points: {0: 30.6, 1000: 18.0}}
reference: {id: limit, name: Separate, value: 16.4}
```

- [It is slow.]{at="wer.joint"}
- [It is quick, 18.0%.]{at="wer.heal"}
"""


def with_chart(old: str = "", new: str = "") -> str:
    assert old in CHART
    body = CHART.replace(old, new) if old else CHART
    return f"---\ntitle: T\n---\n\n# Healing wins {{#a}}\n{body}"


def test_a_chart_is_drawn_from_its_numbers_and_each_series_is_a_target(talk):
    deck_ = talk(with_chart())
    assert not codes(check.problems(deck_))
    assert "unseen-number" not in codes(check.problems(deck_), "warning")
    html = render.page(deck_)
    assert 'id="t-wer--heal"' in html and "Average, then heal" in html
    assert "18.0%" in html  # as exact as the values beside it
    assert "stroke:var(--focus)" in html
    assert codes(check.problems(talk(with_chart('"wer.heal"', '"wer.no"'))))


@pytest.mark.parametrize(
    ("old", "new", "complaint"),
    [
        ('"Average, then heal"', "Average, then heal", "quote a name"),
        ("form: lines", "form: pie", "form"),
        ("role: focus", "role: blue", "role"),
        ("30.6", "high", "number"),
        ("unit:", "colour: red\nunit:", "colour"),
    ],
)
def test_a_chart_that_would_mislead_is_refused(talk, old, new, complaint):
    with pytest.raises(deck.DeckError, match=complaint):
        talk(with_chart(old, new))


def test_bars_start_at_zero_and_grow_with_their_values():
    rows = "form: bars\nalt: A.\nrows: [{name: A, value: 10}, {name: B, value: 5}]"
    svg = chart.draw(rows).svg
    found = re.findall(r'<path d="M\d+ [\d.]+h([\d.]+)q', svg)
    long, short = (float(x) for x in found)
    assert long / short == pytest.approx(2, rel=0.03)
    with pytest.raises(chart.ChartError, match="zero"):
        chart.draw(rows.replace("5", "-5"))


def test_hand_drawn_figures_follow_the_theme(talk, tmp_path):
    talk_ = talk()
    svg = tmp_path / "curve.svg"
    svg.write_text(SVG.replace("<path", '<path fill="#1D4ED8"', 1))
    assert 'fill="var(--tone-shrink)"' in render.page(talk_)


MOVING = """---
title: Moves
---

# One bar gets shorter {#moves}

```{#error .chart}
form: bars
alt: B falls from 40 to 10.5%.
unit: "%"
better: lower
rows: [{id: a, name: A, value: 20}, {id: b, name: B, value: 40.5}]
states:
  after: {b: 10.5}
  sorted: {order: [b, a]}
```

- [Before.]{at="error.b"}
- [After.]{at="error.b" to="after"}
- [Sorted.]{at="error.a" to="sorted"}

<!-- ref: x -->
"""


@pytest.mark.skipif(
    not (shutil.which("uv") and BROWSERS), reason="needs uv and an installed Chromium"
)
def test_the_views_and_the_speaker_window_agree(talk, tmp_path):
    source = TALK.replace("minutes: 2", "minutes: 10").replace(
        "[Shrink]{#shrink .row}", '[Shrink]{#shrink .row tip="Pull it to zero."}'
    )
    source += "\n## More {#more .down}\n\nWords.\n\n- One more.\n- And another.\n"
    source += "\n".join(
        f"\n# Beat {name} {{#{name} priority={rank}}}\n\nWords.\n\n- Some words to say here.\n"
        for name, rank in (("two", 2), ("three", 3), ("four", 1))
    )
    source += "\n## Last {#last .down}\n\nWords.\n\n- The last words.\n"
    (tmp_path / "talk.html").write_text(render.page(talk(source)))
    steps = STEPS.split("---\n\n", 1)[1].replace("#a ", "#steps ")
    # Each role has a mark of its own, and the label in the scene is hidden at first.
    mixed = """
# Mixed {#mixed}

```{#dots .chart from=previous}
form: dots
alt: Three rows.
rows:
  - {id: a, name: A, value: 10, role: focus}
  - {id: b, name: B, value: 40, role: rival}
  - {id: c, name: C, value: 70, role: good}
```

- [A.]{at="dots.a"}
- [B.]{at="dots.b"}
- [C.]{at="dots.c"}

<!-- ref: x -->

# Ranges {#ranges}

```{#dots2 .chart from=previous}
form: dots
alt: Two rows of two series.
series: [{id: s, name: S, role: focus}, {id: t, name: T}]
rows:
  - {id: a, name: A, values: {s: 10, t: 40}}
  - {id: b, name: B, values: {s: [50, 45, 55], t: 90}}
```

- [A.]{at="dots2.a"}
- [B.]{at="dots2.b"}

<!-- ref: x -->

# Scene {#scene}

![A dot.](one.scene.js){#s}

- [Left.]{at="s.dot"}
- [Right.]{at="s.dot" to="b"}

<!-- ref: x -->
"""
    label = '<text><tspan id="named">It is</tspan> ${x > 9 ? "late" : "soon"}</text>'
    # At the end, which is what the page holds, nothing stands after this one.
    label += '<text><tspan id="bare">bare</tspan>${x > 9 ? "" : " then"}</text>'
    label += '<text id="label" style="opacity:${x > 9 ? 1 : 0}">${x > 9 ? "late" : "soon"}</text>'
    (tmp_path / "one.scene.js").write_text(SCENE.replace("<g id", label + "<g id"))
    cells = CELLS.split("---\n\n", 1)[1].replace("#a}", "#cells}")
    for name, other in (("one", "uno"), ("two", "due"), ("three", "tre")):
        cells = cells.replace(f"#{name}", f"#{other}").replace(f'"{name}', f'"{other}')
    cells = cells.replace("noisy", "loud").replace('at="uno"', 'at="loud"')
    pages = MOVING + "\n" + steps + mixed + "\n" + cells
    (tmp_path / "moving.html").write_text(render.page(talk(pages)))
    driver = REPO / "tests/talk_browser.py"
    done = subprocess.run(
        ["uv", "run", "-q", "--script", driver, tmp_path],
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr[-1500:]
    seen = json.loads(done.stdout)
    assert not seen["errors"]
    # A move passes through what is between, and a step back is the same move reversed.
    assert seen["start"] == seen["held"] and seen["start"][1] == "40.5%"
    there, back = ([long for long, *_ in seen[way]] for way in ("there", "back"))
    assert there == sorted(there, reverse=True) and back == sorted(back)
    assert len(set(there)) > 2 and len(set(back)) > 2  # however few frames
    assert seen["back"][-1][:2] == seen["start"] and seen["there"][-1][1] == "10.5%"
    assert seen["read_states"] == ["10.5%", "40.5%", "10.5%"]
    places = [place for place, _ in seen["copied"]]
    assert places == sorted(places) and places[0] == 0 and len(set(places)) > 2
    # Two quick steps back take the row away for good, so it can come again.
    again = [place for place, _ in seen["copied_again"]]
    assert again == sorted(again) and again[0] == 0 and len(set(again)) > 2
    # A number is out of sight while it changes.
    ends = sorted({there[0], there[-1]})
    margin = (ends[1] - ends[0]) * 0.2
    between = [
        faint
        for long, _, faint in [*seen["there"], *seen["back"]]
        if ends[0] + margin < long < ends[1] - margin
    ]
    assert not between or max(between) < 0.05
    # Marks of other shapes, and each of several series, set out from the place of the
    # one before, and so does the number.
    for name, way, apart in seen["mixed"]:
        for start, end in zip(way[0], apart, strict=True):
            assert start == pytest.approx([0, 0], abs=1), name
            assert max(map(abs, end)) > 20, name
        assert way[-1] == apart, name
        for one in zip(*way, strict=True):  # each moves, and none jumps halfway
            assert len({tuple(place) for place in one}) > 3, name
    assert seen["address"] == ["10.5%", "10.5%"]  # an address is a jump, however near
    assert seen["labels"] == [
        ["soon", 0, "It is soon", "bare then"],
        ["late", 1, "It is late", "bare"],
        ["soon", 0, "It is soon", "bare then"],
    ]
    # One cell has its outline, and before that the light of its column; also when read.
    assert seen["cell"] == [["none", "none"], ["solid", "none"], ["none", "blur"]]
    assert seen["read_cell"] == [["none", False], ["solid", False]]
    assert seen["printed_state"] == "10.5%"
    assert {number for _, number in seen["copied"]} == {"9.0%", "10.0%"}
    assert seen["jumped"][1] == seen["turned"][1] == "10.5%"
    assert seen["calm"] == [*seen["start"], *seen["there"][-1][:2]]
    assert seen["opened"] == ["read", ""]
    assert seen["third_note"] == ["slides", "?view=slides#fades.3"]
    # Forward ends a detour where the talk left off.
    assert seen["down"] == ["slides", "?view=slides#how"]
    assert seen["after_detour"] == ["slides", "?view=slides#fades.4"]
    # Following a link is one step to go back over.
    assert seen["followed"] == ["slides", "?view=slides#fades"]
    assert seen["entries"] == 1
    assert seen["went_back"] == ["slides", "?view=slides#how"]
    # Paper cannot be opened, so it has the details that the screen keeps closed.
    assert seen["printed"] and seen["closed"]
    assert seen["clicks"] == ["clicks", "?view=clicks#fades.4"]
    assert (
        seen["frames"] == 1 + 5 + 2 + 3 + 3 * 2 + 2
    )  # the title, then each beat before and at its notes
    assert seen["reading"] == ["read", "#fades"]
    assert seen["bar_hidden"] and seen["bar_hidden_after_reload"]
    # Under YA's artifact policy a second window is refused, and the page says so.
    assert "second window" in seen["refused"]
    # A click on the bar leaves the keyboard with the page, which steps by note.
    assert seen["focus_after_bar"] == "BODY"
    first, second = "It starts high.", "Nothing to point at here."
    assert seen["stepped_to"] == [first, second, first, "Shrink it.", ""]
    assert seen["dimmed"]
    assert seen["between_notes"] == [True]  # no flash of everything lit
    assert seen["walk"] == [
        ["how"],
        *("more", "more", "two"),
        *("more", "more", "how", "fades", "fades"),
        ["how", "more"],
        *("fades", "two", "fades"),
        [],
    ]
    assert seen["detail"] == {"open": True, "summary": True, "seen": True}
    assert seen["tabbed_to"] == ["how", "last", "SUMMARY", "#fades"]
    assert seen["tip"] == "Pull it to zero."
    # The audience window kept its click; the speaker sees it and the next one.
    assert seen["presenting"] == {
        "audience": "fades.2",
        "now": ["Loss fades", ["1", "0.67"]],
        "next": ["Loss fades", ["0.67", "1"]],
        "notes": ["said", "now", "later", "later"],
        "minutes": "10",
        "drift": "The clock starts at your first step",
        "bare": True,
    }
    assert seen["stepped"] == [
        ["fades.3", ["said", "said", "now", "later"]],
        ["fades.4", ["said", "said", "said", "now"]],
    ]
    on_pace, behind, ahead = seen["pace"]
    assert on_pace == "On pace"
    assert "min behind" in behind and "min ahead" in ahead
    # Far behind, everything that can be cut is, and a skip passes it.
    assert seen["cut"] == ["Beat two", "Beat three"]
    assert seen["skipped_to"] == ["four.0", "two.0"]
    assert seen["cut_after_going_back"] == []
    assert seen["restarted_at"] == "fades.4"
    everything, said, pace, said_in_detail, pace_in_detail = seen["said"]
    assert everything == "100%"
    assert said == said_in_detail != "0%"
    assert pace == "On pace" and "behind" not in pace_in_detail
    assert "minutes=90" in seen["target"]
    assert not seen["audience_tip"]
    assert seen["reopened"] == "88"
    assert seen["wheel"] == [True, "two.0"]


def test_priorities_plan_the_time(talk):
    planned = TALK.replace("{#how .down}", "{#how .down priority=3}")
    assert [b.priority for b in talk().beats] == [1, None]
    deck_ = talk(planned)
    assert [b.priority for b in deck_.beats] == [1, 3]
    assert deck_.spoken_minutes() > deck_.spoken_minutes(lowest=1)
    assert talk().spoken_minutes() == deck_.spoken_minutes(lowest=1)
    # A detail goes with its beat, whatever its own priority.
    both = planned.replace("{#fades}", "{#fades priority=2}").replace(
        "priority=3", "priority=1"
    )
    assert talk(both).spoken_minutes(lowest=1) == 0
    with pytest.raises(deck.DeckError, match="not 1, 2 or 3"):
        talk(TALK.replace("{#how .down}", "{#how .down priority=high}"))


def test_a_talk_without_minutes_gets_a_target(talk):
    assert talk().target_minutes() == 2
    assert talk(TALK.replace("minutes: 2\n", "")).target_minutes() == 1
    with pytest.raises(deck.DeckError, match="length of time"):
        talk(TALK.replace("minutes: 2", "minutes: 0"))


def test_a_tip_is_on_the_page_and_in_the_review(talk):
    source = TALK.replace(
        "| Rule |", '| [Rule]{tip="What is done to \\"every\\" weight."} |'
    )
    page = render.page(talk(source))
    words = "What is done to &quot;every&quot; weight."
    assert f'data-tip="{words}" title="{words}"' in page
    assert '*Rule:* What is done to "every" weight.' in render.markdown(talk(source))


def test_the_specimen_shows_every_mark_and_has_no_problems():
    path = REPO / "talk_build/specimen/talk.md"
    deck_ = deck.load(path)
    assert not check.problems(deck_)
    unseen = deck.CLASSES - deck.OLD_LOOKS - {"tbd", "context"}
    assert not [name for name in unseen if f".{name}" not in path.read_text()]
    assert all(f"form: {form}" in path.read_text() for form in chart.KEYS)


TABLE = """---
title: T
---

# Merging works {#a}

| Rate | [Clean]{#clean .col .bars} | [Size]{.bars} |
|:--|:--|--:|
| [Stock]{#stock .row} | 20.0% [worst]{.outline .wrong} | 1,000 MB |
| [Merged]{#merged .row .focus} | 10.0% | 500 MB |
| [Unknown]{#none .row} | — | 250 MB |

- [Clean.]{at="clean"}
- [Rows.]{at="stock merged none"}

<!-- ref: x -->
"""


def test_a_table_draws_its_numbers_and_lights_rows_and_columns(talk):
    deck_ = talk(TABLE)
    assert not check.problems(deck_)
    html = render.page(deck_)
    # Each unit has its own scale, and the longest bar is the same length in each.
    lengths = re.findall(r'class="bar" style="width:([\d.]+)em"', html)
    assert [float(x) for x in lengths] == [9, 9, 4.5, 4.5, 2.25]
    # A row leaves its name and the named columns alone: here, only its last cell.
    assert html.count('data-part="t-merged"') == 1
    alone = render.page(talk(TABLE.replace("{#clean .col .bars}", "{#clean .bars}")))
    assert re.search(r'<tr id="t-merged" class="[^"]*focus', alone)
    assert html.count("<td") and html.count('data-part="t-clean"') == 3
    assert "bar" not in render.markdown(deck_)
    with pytest.raises(deck.DeckError, match="zero"):
        render.page(talk(TABLE.replace("10.0%", "-10.0%")))


def test_a_drawing_of_words_or_dots_is_named_unless_meant(talk, tmp_path):
    words = "".join(f"<text>{i}</text>" for i in range(6))
    source = TALK.replace(".row", ".row .shiny")
    for marks, advice in (("<rect/>" * 3, "Markdown"), ("<circle/>" * 3, "dots")):
        talk_ = talk(source)
        svg = SVG.replace("</svg>", words + marks + "</svg>")
        (tmp_path / "curve.svg").write_text(svg)
        found = {p["code"]: p["message"] for p in check.problems(talk_)}
        assert advice in found["drawn-words"]
        assert ".shiny" in found["unknown-class"]
    meant = talk(TALK.replace("{#curve}", "{#curve .by-hand}"))
    assert "drawn-words" not in codes(check.problems(meant), "warning")


def test_a_slide_with_only_bullets_is_reported_blank(talk):
    talk_ = talk("---\ntitle: T\n---\n\n# Said only {#a}\n\n- Words.\n")
    assert "empty-slide" in codes(check.problems(talk_), "warning")


def test_both_ends_of_a_spoken_range_are_checked(talk):
    found = check.problems(talk(TALK.replace("It starts high.", "From 71 to 92%.")))
    said = [p["message"] for p in found if p["code"] == "unseen-number"]
    assert [m.split()[3] for m in said] == ["71%,", "92%,"]


def test_series_are_told_apart_without_color():
    def bare(form: str, role: str) -> str:
        given = "points: {1: 5, 2: 6}" if form == "lines" else "x: 0"
        given = given if form == "lines" else ""
        series = f"{{id: a, name: A, role: {role}{', ' * bool(given)}{given}}}"
        rows = "" if form == "lines" else "rows: [{name: R, values: {a: 5}}]\n"
        spec = (
            f"form: {form}\nalt: x\ny: {{min: 0, max: 9}}\nseries: [{series}]\n{rows}"
        )
        if form == "dots":
            spec = spec.replace("y: {", "scale: {")
        return re.sub(r"var\(--[a-z]+\)", "", chart.draw(spec).svg)

    for form in ("dots", "lines"):
        assert len({bare(form, role) for role in chart.ROLES}) == len(chart.ROLES)


def test_two_series_of_one_role_are_refused():
    spec = """form: dots
series: [{id: a, name: A, role: rival}, {id: b, name: B, role: rival}]
rows: [{name: R, values: {a: 1, b: 2}}]"""
    with pytest.raises(chart.ChartError, match="A and B are both rival"):
        chart.draw(spec)


def test_equal_dots_are_both_seen_and_share_a_label():
    spec = """form: dots
unit: "%"
scale: {min: 0, max: 100}
series: [{id: a, name: A}, {id: b, name: B, role: rival}, {id: c, name: C, role: focus}]
rows: [{name: R, values: {a: 87, b: 87, c: 99}}]"""
    svg = chart.draw(spec).svg
    row = svg[svg.index(">R<") :]
    small, large = re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)"', row)
    diamond = re.search(r'<path d="M([\d.]+) ([\d.]+)l', row)
    assert diamond[1] == small[0] and float(diamond[2]) > float(small[1])
    line = re.search(r'<path d="M[\d.]+ ([\d.]+)H', row)
    assert line[1] == large[1]  # the dot that stands alone stays on the row's line
    assert len(set(re.findall(r'<text x="(\d+)"[^>]*>87%<', row))) == 1


def test_four_series_of_dots_suggest_a_table(talk):
    roles = ("focus", "rival", "wrong", "context")
    series = ", ".join(f"{{id: {r}, name: {r}, role: {r}}}" for r in roles)
    values = ", ".join(f"{r}: {n}" for n, r in enumerate(roles))
    drawn = f"form: dots\nalt: x\nseries: [{series}]\nrows: [{{name: R, values: {{{values}}}}}]"
    source = f'---\ntitle: T\nminutes: 1\n---\n\n# One {{#one}}\n\n```{{#c .chart}}\n{drawn}\n```\n\n- [A.]{{at="c"}}\n'
    assert "crowded-chart" in codes(check.problems(talk(source)), "warning")


def test_chart_part_no_note_names_is_reported(talk):
    rows = "rows: [{id: a, name: A, value: 1}, {id: b, name: B, value: 2}]"
    drawn = f"```{{#c .chart}}\nform: bars\nalt: A is less.\n{rows}\n```"
    source = f"---\ntitle: T\nminutes: 1\n---\n\n# One {{#one}}\n\n{drawn}\n\n"
    half = check.problems(talk(source + '- [A.]{at="c.a"}\n'))
    assert [p["message"][:22] for p in half if p["code"] == "unmentioned"] == [
        "no note points at c.b,"
    ]
    both = check.problems(talk(source + '- [A, B.]{at="c.a c.b"}\n'))
    assert "unmentioned" not in codes(both, "warning")


def test_dots_need_a_value_inside_its_range():
    spec = (
        "form: dots\nalt: A.\nrows: [{name: A, value: [5, 4, 6]}, {name: B, value: 9}]"
    )
    assert chart.draw(spec).svg.count("<circle") == 2
    with pytest.raises(chart.ChartError, match="low, high"):
        chart.draw(spec.replace("5, 4, 6", "5, 6, 7"))


def test_lines_can_have_a_band_and_equal_ratios_equally_apart():
    spec = (
        "form: lines\nalt: A.\nlog: true\n"
        "series: [{name: A, points: {1: 5, 2: [6, 5, 7], 4: 7}}]"
    )
    svg = chart.draw(spec).svg
    assert svg.count('opacity="0.14"') == 1
    one, two, four = (float(x) for x in re.findall(r'<circle cx="([\d.]+)"', svg))
    assert two - one == pytest.approx(four - two, abs=0.2)
    named = chart.draw(spec.replace("4: 7}", "4: 7}, labels: [2]")).svg
    assert named.count(">6<") == svg.count(">6<") + 1
    with pytest.raises(chart.ChartError, match="no point"):
        chart.draw(spec.replace("4: 7}", "4: 7}, labels: [3]"))
    with pytest.raises(chart.ChartError, match="above zero"):
        chart.draw(spec.replace("1: 5", "0: 5"))


def test_a_part_is_lit_inside_what_holds_it(talk):
    whole_first = talk(TALK.replace('{at="curve.high"}', '{at="curve"}', 1))
    states = deck.lighting(whole_first.beats[0])
    # A picture named whole is all there from the start, and it stays lit while a
    # later note is about one of its parts.
    assert set(states[0].values()) == {"current"}
    assert states[3]["curve"] == states[3]["curve.low"] == "current"

    rows = TABLE.replace("{#clean .col .bars}", "{#clean}")
    rows = rows.replace("[worst]{", "[worst]{#worst ")
    rows = rows.replace('at="clean"', 'at="stock"').replace(
        "stock merged none", "worst"
    )
    states = deck.lighting(talk(rows).beats[0])
    assert states[0] == {"stock": "future", "worst": "future"}
    assert states[2] == {"stock": "current", "worst": "current"}


def test_no_beat_can_take_the_name_of_a_control(talk):
    html = render.page(talk(TALK.replace("{#fades}", "{#step}")))
    ids = re.findall(r'\bid="([^"]+)"', html)
    assert "step" in ids and len(ids) == len(set(ids))


def test_a_drawing_does_not_carry_its_tools_notes(talk, tmp_path):
    talk_ = talk()
    hidden = "<!-- /secret/run --><metadata>/secret/run</metadata>"
    (tmp_path / "curve.svg").write_text(SVG.replace("<g", hidden + "<g", 1))
    built = render.page(talk_)
    read_part = re.search(r'<main id="ui-read">.*?</main>', built, re.S)[0]
    assert "/secret" not in read_part
    assert "/secret" not in render.page(talk_, include_evidence=False)


@pytest.mark.parametrize(
    ("change", "complaint"),
    [
        (("max: 9", 'max: "9"'), "max"),
        (("name: A", f"name: {'long ' * 20}"), "shorten"),
        (("value: 5}", "value: 5}" + ", {name: C, value: 1}" * 30), "split"),
    ],
)
def test_a_chart_that_cannot_be_read_is_refused(change, complaint):
    good = "form: bars\nalt: A.\nmax: 9\nrows: [{name: A, value: 5}]"
    chart.draw(good)
    with pytest.raises(chart.ChartError, match=complaint):
        chart.draw(good.replace(*change))


def test_a_chart_in_a_block_is_reported(talk):
    nested = (
        with_chart()
        .replace("```{", "::: {.card}\n```{")
        .replace("```\n\n-", "```\n:::\n\n-")
    )
    assert "nested-chart" in codes(check.problems(talk(nested)))


def test_numbers_are_shown_as_given():
    assert chart.number(0.00004, "") == "0.00004"
    assert chart.decimals([0.00004, 0.00001]) == 5
    assert chart.decimals([18.0, 20.5]) == 1


def test_a_row_set_apart_keeps_its_name_and_role(talk):
    deck = talk(
        "# Two groups {#t}\n\n| Kind | Size |\n|:--|--:|\n| [Human]{#a .row} | 1 |\n"
        "| [Synthetic]{#b .row .focus .apart} | 2 |\n| [Plain]{.apart} | 3 |\n\n"
        '- [Both.]{at="a b"}\n'
    )
    page = render.page(deck)
    assert re.search(
        r'<tr[^>]*id="t-b"[^>]*class="[^"]*focus apart|<tr[^>]*class="[^"]*focus apart[^>]*id="t-b"',
        page,
    )
    assert len(re.findall(r'<tr[^>]*class="[^"]*apart', page)) == 2
    assert not re.search(r'<span[^>]*class="[^"]*apart', page)


@pytest.mark.parametrize(
    "cell",
    ["12–15%", "12 to 15%", "1.5k", "3.9 GB", "3 ± 1%"],
)
def test_a_bar_column_refuses_what_it_would_draw_wrong(talk, cell):
    source = TABLE.replace("20.0% [worst]{.outline .wrong}", cell)
    with pytest.raises(deck.DeckError, match="unit|range"):
        render.page(talk(source))


def test_a_mark_after_a_number_is_not_its_unit_and_a_small_line_has_no_bar(talk):
    for cell in ("20.0%\\*", "20.0%,", "20.0% [12–15%]{.sub}"):
        html = render.page(talk(TABLE.replace("20.0% [worst]{.outline .wrong}", cell)))
        lengths = re.findall(r'class="bar" style="width:([\d.]+)em"', html)
        assert [float(x) for x in lengths] == [9, 9, 4.5, 4.5, 2.25]


def test_a_part_of_a_named_column_lights_with_it(talk):
    source = TABLE.replace("20.0% [", "[20.0%]{#worst} [")
    for first, second in (("worst", "clean"), ("clean", "worst")):
        deck_ = talk(
            source.replace(
                '- [Clean.]{at="clean"}',
                f'- [One.]{{at="{first}"}}\n- [Two.]{{at="{second}"}}',
            )
        )
        states = deck.lighting(deck_.beats[0])
        assert states[1]["worst"] == states[1]["clean"] == "current"
        assert "past" not in (states[2]["worst"], states[2]["clean"])


def test_a_row_whose_cells_all_belong_to_columns_is_an_error(talk):
    source = TABLE.replace("[Size]{.bars}", "[Size]{#size .col .bars}")
    found = check.problems(talk(source))
    assert "no-cells" in codes(found)
    with pytest.raises(deck.DeckError, match="not in the page"):
        render.page(talk(source))


def test_chat_review_keeps_the_mark_of_missing_evidence(talk):
    source = TALK.replace("Nothing to point", "TBD[five] things to point")
    text = render.markdown(talk(source))
    assert "TBD[Repeat over seeds.]" in text and "TBD[five] things" in text


LINES = """form: lines
alt: a
unit: "%"
series:
  - {id: a, name: A, role: focus, points: {1: 27.6, 2: 0.4, 3: 18}, labels: [1, 2]}
"""


def test_a_labeled_point_keeps_its_decimals():
    svg = chart.draw(LINES).svg
    assert "27.6%" in svg and "0.4%" in svg


def test_yaml_of_another_type_is_read_or_refused():
    rows = "form: bars\nalt: a\nunit:\nrows:\n  - {id: 7, name: 2023, note: 2024, value: 5}\n"
    drawn = chart.draw(rows)
    assert "2024" in drawn.svg and drawn.rows == {"7"}
    with pytest.raises(chart.ChartError, match="labels"):
        chart.draw(LINES.replace("[1, 2]", "1000"))


def test_nothing_is_drawn_off_the_slide():
    rows = "form: bars\nalt: a\nmax: 10\nrows:\n  - {name: A, value: 5}\nreference: {name: R, value: 20}\n"
    chart.draw(rows.replace("20", "8"))
    for value in ("20", "-20"):
        with pytest.raises(chart.ChartError, match="reference"):
            chart.draw(rows.replace("20", value))
    with pytest.raises(chart.ChartError, match="shorten"):
        chart.draw(LINES.replace("name: A", "name: " + "Long name " * 6))


def test_notes_may_point_at_rows_of_several_series(talk):
    source = """# Dots {#d}

```{#c .chart}
form: dots
alt: a
series:
  - {id: x, name: X, role: focus}
  - {id: y, name: Y, role: rival}
rows:
  - {id: one, name: One, values: {x: 1, y: 2}}
  - {id: two, name: Two, values: {x: 2, y: 3}}
```

- [One.]{at="c.one"}
- [Two.]{at="c.two"}

<!-- ref: x -->
"""
    assert not check.problems(talk(source))
    found = check.problems(talk(source.replace("c.two", "c.one")))
    assert [p["message"] for p in found if "c.two" in p["message"]]


def test_every_figure_is_checked_and_either_quote_names_a_part(talk, tmp_path):
    two = TALK.replace(
        "![Loss falls.](curve.svg){#curve}",
        "![](curve.svg)\n\n![Loss falls.](curve.svg)\n\n![Loss falls.](curve.svg){#curve}",
    )
    assert "no-alt" in codes(check.problems(talk(two)))
    deck_ = talk()
    (tmp_path / "curve.svg").write_text(SVG.replace('id="low"', "id='low'"))
    assert not codes(check.problems(deck_))
    render.page(deck_)


SIDES = """---
title: T
---

# Side by side {#a}

::: {#both .compare}
```{#clean .chart}
form: bars
title: Clean
alt: A 10, B 20.
rows: [{id: x, name: A, value: 10}, {id: y, name: B, value: 20}]
```

```{#noisy .chart}
form: bars
title: Noisy
alt: A 20, B 40.
rows: [{id: x, name: A, value: 20}, {id: y, name: B, value: 40}]
```
:::

- [A.]{at="*.x"}
- [B.]{at="*.y"}

<!-- ref: x -->
"""


def bar_lengths(svg: str) -> list[float]:
    return [float(x) + 6 for x in re.findall(r'<path d="M\d+ [\d.]+h([\d.]+)', svg)]


def test_charts_side_by_side_share_a_scale_and_light_together(talk):
    deck_ = talk(SIDES)
    assert not check.problems(deck_)
    clean, noisy = deck_.beats[0].figures()
    assert bar_lengths(clean.svg())[1] == pytest.approx(bar_lengths(noisy.svg())[0])
    assert "again" not in clean.svg() and noisy.svg().count("again") == 2
    assert deck_.beats[0].notes[0].targets == ["clean.x", "noisy.x"]
    assert 'class="compare" id="t-both"' in render.page(deck_)


@pytest.mark.parametrize(
    "old, new, complaint",
    [
        ("title: Noisy", 'title: Noisy\nunit: "%"', "own-scales"),
        ("title: Noisy", "title: " + "Noisy " * 20, "shorten"),
        ("- [A.]", "- [A.]", None),
        (":::\n\n-", "Words.\n:::\n\n-", "two or three"),
    ],
)
def test_pictures_that_cannot_be_compared_are_refused(talk, old, new, complaint):
    source = SIDES.replace(old, new)
    if complaint:
        with pytest.raises(deck.DeckError, match=complaint):
            talk(source)
    own = SIDES.replace(" .compare}", " .compare .own-scales}")
    small, large = talk(own).beats[0].figures()
    assert bar_lengths(small.svg())[1] == pytest.approx(bar_lengths(large.svg())[1])


def test_a_unit_is_one_length_in_every_panel():
    """Names, numbers and line ends of other widths must not change the scale."""
    bars = "form: bars\nalt: A.\nrows: [{{name: {}, value: {}}}, {{name: B, value: 7}}]"
    pair = [bars.format("A", 100), bars.format("A much longer name", 2.25)]
    drawn = chart.draw_together(pair)
    assert bar_lengths(drawn[0].svg)[1] == pytest.approx(bar_lengths(drawn[1].svg)[1])
    lines = "form: lines\nalt: A.\nseries: [{{name: {}, points: {{0: 0, 10: {}}}}}]"
    pair = [lines.format("A", 100), lines.format("A longer name", 2.25)]
    ends = [
        max(float(x) for x in re.findall(r"[ML]([\d.]+) ", one.svg))
        for one in chart.draw_together(pair)
    ]
    assert ends[0] == ends[1]


def test_a_name_no_picture_has_is_reported_with_its_star(talk):
    assert "unknown-target" in codes(check.problems(talk(SIDES.replace("*.y", "*.z"))))


CELLS = """---
title: T
---

# Cells {#a}

| Rate | [Clean]{better=lower} | [Noisy]{#noisy .col better=higher} |
|:--|--:|--:|
| [One]{#one .row} | 9.0% | 30% |
| [Two]{#two .row} | 10.0% | 1,200% |
| [Three]{#three .row .estimated} | 8.0% | 2,000% |

- [One.]{at="one"}
- [Two.]{at="two:noisy"}
- [Three.]{at="three"}

<!-- ref: x -->
"""


def test_a_picture_opens_clear_and_the_next_one_waits(talk):
    states = deck.lighting(talk(MOVING).beats[0])
    assert states[0] == {"error.b": "current", "error.a": "current"}
    assert states[1] == {"error.b": "current", "error.a": "past"}
    together = deck.lighting(talk(SIDES).beats[0])[0]
    assert set(together.values()) == {"current"}
    # The second of two pictures is hidden, and then all of it is there at once.
    in_turn = SIDES.replace("*.x", "clean.x").replace(
        '- [B.]{at="*.y"}', '- [B.]{at="noisy.x"}\n- [C.]{at="noisy.y"}'
    )
    states = deck.lighting(talk(in_turn).beats[0])
    assert [s["clean.x"] for s in states] == ["current", "current", "past", "past"]
    assert [s["noisy.x"] for s in states] == ["future", "future", "current", "past"]
    assert [s["noisy.y"] for s in states] == ["future", "future", "past", "current"]


def test_the_author_decides_what_shows_ahead(talk):
    def arrival(source: str) -> list[str]:
        return list(deck.lighting(talk(source).beats[0])[0].values())

    assert arrival(MOVING.replace("{#moves", "{#moves ahead=blur")) == ["future"] * 2
    assert arrival(MOVING.replace("{#error", "{#error ahead=blur")) == ["future"] * 2
    assert arrival(CELLS)[0] == "future"
    states = deck.lighting(talk(CELLS.replace("{#a}", "{#a ahead=dim}")).beats[0])
    assert [s["two"] for s in states] == ["current", "past", "current", "past"]
    # One thing overrules its slide.
    one = CELLS.replace("{#a}", "{#a ahead=dim}").replace("{#two", "{#two ahead=blur")
    states = deck.lighting(talk(one).beats[0])[0]
    assert (states["one"], states["two"]) == ("current", "future")
    for wrong in ("{#a ahead=no}", "{ahead=no}"):
        with pytest.raises(deck.DeckError, match="blur or dim"):
            talk(CELLS.replace("{#a}", wrong))


STEPS = CELLS.replace("{#a}", "{#a from=previous}").replace("two:noisy", "two")
STEPS = STEPS.replace("{#noisy .col better", "{better")


def test_a_row_comes_from_the_row_before(talk):
    deck_ = talk(STEPS)
    assert not check.problems(deck_)
    beat = deck_.beats[0]
    assert deck.arrivals(beat) == {"two": "one", "three": "two"}
    # The first is there to be read, and the others wait, or they could not arrive.
    first = deck.lighting(beat)[0]
    assert (first["two"], first["three"]) == ("future", "future")
    assert slide_data(render.page(deck_))["beats"][0]["arrivals"] == {
        "t-two": "t-one",
        "t-three": "t-two",
    }
    named = STEPS.replace("{#a from=previous}", "{#a}")
    named = named.replace("{#three", "{#three from=one")
    assert deck.arrivals(talk(named).beats[0]) == {"three": "one"}
    lost = CELLS.replace("{#one", "{#one from=three")
    assert "no-source" in codes(check.problems(talk(lost)))


def test_rows_of_a_note_come_from_those_of_the_note_before_in_order(talk):
    rows = "".join(f"  - {{id: r{i}, name: R{i}, value: {i}}}\n" for i in range(1, 6))
    source = "---\ntitle: T\n---\n\n# A {#a}\n\n```{#c .chart from=previous}\n"
    source += f"form: bars\nalt: A.\nrows:\n{rows}```\n\n"
    source += (
        '- [One.]{at="c.r1 c.r2"}\n- [Two.]{at="c.r3 c.r4"}\n- [Last.]{at="c.r5"}\n'
    )
    assert deck.arrivals(talk(source).beats[0]) == {
        "c.r3": "c.r1",
        "c.r4": "c.r2",
        "c.r5": "c.r4",
    }


def test_the_best_measured_number_is_marked(talk):
    html = render.page(talk(CELLS))
    best = re.findall(r'<td[^>]*class="best"[^>]*>([^<]+)<', html)
    assert best == ["9.0%", "1,200%"]  # not the estimates, which are better
    with pytest.raises(deck.DeckError, match="lower or higher"):
        render.page(talk(CELLS.replace("better=lower", "better=low")))
    svg = chart.draw(
        "form: bars\nalt: A.\nbetter: lower\n"
        "rows: [{name: A, value: 3}, {name: B, value: 5}, {name: C, value: 1, estimated: true}]"
    ).svg
    weights = dict(
        reversed(p) for p in re.findall(r'font-weight="(\d+)"[^>]*>(\d)<', svg)
    )
    assert weights == {"3": "700", "5": "400", "1": "400"}
    assert "stroke-dasharray" in svg and "lower is better" in svg


def test_one_cell_is_marked_inside_its_row(talk):
    deck_ = talk(CELLS)
    assert not check.problems(deck_)
    beat = deck_.beats[0]
    states = deck.lighting(beat)
    assert [s["two:noisy"] for s in states] == [
        "unmarked",
        "unmarked",
        "marked",
        "unmarked",
    ]
    assert [s["two"] for s in states] == ["future", "future", "current", "past"]
    assert render.page(deck_).count('data-part="t-two---noisy"') == 1
    lost = talk(CELLS.replace("two:noisy", "two:clean"))
    assert "unknown-cell" in codes(check.problems(lost))


def test_one_cell_is_marked_beside_the_rest_of_its_column(talk):
    source = CELLS.replace('at="one"', 'at="noisy"').replace('at="three"', 'at="noisy"')
    states = deck.lighting(talk(source).beats[0])
    assert [s["two:noisy"] for s in states] == [
        "unmarked",
        "unmarked",
        "marked",
        "unmarked",
    ]
    assert [s["noisy"] for s in states] == ["future", "current", "past", "current"]


def test_a_moving_chart_has_a_place_for_every_click(talk):
    deck_ = talk(MOVING)
    assert not check.problems(deck_)
    beat = deck_.beats[0]
    assert deck.poses(beat) == [{"error": i} for i in (0, 0, 1, 2)]
    assert beat.figures()[0].motion.states == ("start", "after", "sorted")
    # Each state is on one scale, and the page is left with the last.
    assert "10.5%" in beat.figures()[0].svg() and "40.5%" not in beat.figures()[0].svg()
    assert slide_data(render.page(deck_))["beats"][0]["poses"][2] == {"t-error": 1}


@pytest.mark.parametrize(
    "old, new, complaint",
    [
        ("after: {b", "start: {b", "start"),
        ("{b: 10.5}", "{c: 10.5}", "no row"),
        ("[b, a]", "[b]", "every row"),
        ("{b: 10.5}", "{b: many}", "must be a number"),
        ("```{#error .chart}", "```{.chart}", "needs an id"),
    ],
)
def test_a_move_that_cannot_be_drawn_is_refused(talk, old, new, complaint):
    with pytest.raises(deck.DeckError, match=complaint):
        talk(MOVING.replace(old, new))


def test_moves_are_checked(talk):
    assert "unknown-state" in codes(
        check.problems(talk(MOVING.replace('"after"', '"then"')))
    )
    still = check.problems(talk(MOVING.replace(' to="sorted"', "")))
    assert "unused-state" in codes(still, "warning")
    beat = MOVING.split("---\n\n", 1)[1]
    many = MOVING + "".join(
        beat.replace("#moves", f"#m{i}").replace("error", f"e{i}")
        for i in range(2, check.MOVING + 2)
    )
    assert "much-motion" in codes(check.problems(talk(many)), "warning")


SCENE = """export const states = { a: { x: 0 }, b: { x: 10 } };
export const seconds = 0.2;
export default ({ x }) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 9"><g id="dot"><circle cx="${x}" cy="1" r="1"/></g></svg>`;
"""


def with_scene(tmp_path, scene: str) -> str:
    (tmp_path / "one.scene.js").write_text(scene)
    return MOVING[: MOVING.index("```{")] + (
        '![A dot.](one.scene.js){#s}\n\n- [It is left.]{at="s.dot"}\n'
        '- [Then right.]{at="s.dot" to="b"}\n\n<!-- ref: x -->\n'
    )


def test_a_scene_is_drawn_at_every_position(talk, tmp_path):
    deck_ = talk(with_scene(tmp_path, SCENE))
    assert not check.problems(deck_)
    motion = deck_.beats[0].figures()[0].motion
    assert (motion.states, motion.stops) == (("a", "b"), (0, 6))
    ((_, key, given),) = motion.changes
    assert key == "cx" and [float(x) for x in given][::3] == pytest.approx([0, 5, 10])
    assert "one.scene" not in render.page(deck_)


@pytest.mark.parametrize(
    "old, new, complaint",
    [
        ("${x}", "${Math.random()}", "same picture"),
        ("b: { x", "b: { y", "same parameters"),
        ("</svg>", "", "does not draw an SVG"),
    ],
)
def test_a_scene_that_is_not_one_picture_is_refused(
    talk, tmp_path, old, new, complaint
):
    with pytest.raises(deck.DeckError, match=complaint):
        talk(with_scene(tmp_path, SCENE.replace(old, new)))


def side(old: str, new: str) -> str:
    """The two charts side by side, with a change in the second alone."""
    first, second = SIDES.split("```\n\n", 1)
    assert old in second
    return first + "```\n\n" + second.replace(old, new)


def test_rows_that_trade_places_keep_their_names_in_every_chart(talk):
    rows = "rows: [{id: x, name: A, value: 20}, {id: y, name: B, value: 40}]\n"
    source = side(rows, rows + "states:\n  sorted: {order: [y, x]}\n")
    source = source.replace('{at="*.y"}', '{at="*.y" to="sorted"}')
    together = talk(SIDES).beats[0].figures()
    apart = talk(source).beats[0].figures()
    assert ["name again" in f.svg() for f in together] == [False, True]
    assert ["name again" in f.svg() for f in apart] == [False, False]
    # And a reference over one leaves its room in the other, so that rows stay level.
    source = source.replace(
        "alt: A 10, B 20.\n", "alt: A 10, B 20.\nreference: {name: R, value: 15}\n"
    )
    level = [
        sorted(set(re.findall(r'<text x="0" y="(\d+)"', figure.svg())))
        for figure in talk(source).beats[0].figures()
    ]
    assert len(level[0]) == 3 and level[0] == level[1]  # the title, and two rows


def test_a_range_does_not_add_decimals_to_what_is_written():
    source = (
        'form: dots\nalt: A.\nunit: "%"\n'
        "rows: [{id: a, name: A, value: [91, 90.125, 92.5]}, {id: b, name: B, value: 80}]\n"
    )
    for more in ("", "states:\n  after: {b: 85}\n"):
        assert ">91%<" in chart.draw(source + more).svg
    for one in chart.draw_together([source, source]):
        assert ">91%<" in one.svg
    # But a state with decimals gives them to every state.
    halves = source.replace("value: 80", "value: 80.5") + "states:\n  after: {b: 85}\n"
    assert ">91.0%<" in chart.draw(halves).svg


def test_a_reference_leaves_a_moving_chart_in_its_place():
    moved = chart.draw(
        "form: dots\nalt: A.\nreference: {name: Chance, value: 50}\n"
        "series: [{id: s, name: One, role: focus}, {id: t, name: Two}]\n"
        "rows: [{id: a, name: A, values: {s: 10, t: 90}}]\n"
        "states:\n  after: {a: {s: 50, t: 52}}\n"
    ).motion
    keys = {key for _, key, _ in moved.changes}
    assert "viewBox" not in keys and "cx" in keys


@pytest.mark.parametrize(
    "source, complaint",
    [
        ("form: bars\nalt: A.\nrows: [{name: A, values: [1, 2]}]", "goes with series"),
        ("form: dots\nalt: A.\nrows: [{name: A, values: [1, 2]}]", "goes with series"),
        (
            "form: dots\nalt: A.\nseries: [{id: s, name: S}]\n"
            "rows: [{id: a, name: A}]\nstates:\n  b: {a: {s: 2}}",
            "values must be",
        ),
        (
            "form: lines\nalt: A.\nlog: true\nseries: [{name: A, points: {0: 1, 10: 2}}]",
            "above zero",
        ),
        (
            "form: dots\nalt: A.\nseries: [{id: s, name: A very long name of a series, "
            "role: focus}, {id: t, name: Another very long name of a series}]\n"
            "rows: [{name: A, values: {s: 1, t: 2}}]",
            "one line",
        ),
    ],
)
def test_items_of_the_wrong_shape_are_refused_alone_and_together(source, complaint):
    with pytest.raises(chart.ChartError, match=complaint):
        chart.draw_together([source, source])
    if complaint != "one line":  # alone there is room
        with pytest.raises(chart.ChartError, match=complaint):
            chart.draw(source)


def test_equal_ratios_are_not_compared_with_equal_steps():
    lines = "form: lines\nalt: A.\nseries: [{name: A, points: {1: 1, 10: 2}}]\n"
    with pytest.raises(chart.ChartError, match="differ in form, unit or log"):
        chart.draw_together([lines, lines + "log: true\n"])


def test_words_after_an_element_move_with_the_scene(talk, tmp_path):
    words = '<text><tspan>x</tspan> ${x > 5 ? "right" : "left"}</text><circle'
    deck_ = talk(with_scene(tmp_path, SCENE.replace("<circle", words)))
    changes = deck_.beats[0].figures()[0].motion.changes
    ((_, _, said),) = [change for change in changes if change[1] == "#tail"]
    assert (said[0], said[-1]) == (" left", " right")


def test_a_scene_may_change_a_color_but_not_what_it_refers_to(talk, tmp_path):
    color = '<circle fill="${x > 5 ? "#ff0000" : "#00ff00"}"'
    assert talk(with_scene(tmp_path, SCENE.replace("<circle", color)))
    link = '<use href="${x > 5 ? "#a" : "#b"}"/><circle'
    with pytest.raises(deck.DeckError, match="href must stay"):
        talk(with_scene(tmp_path, SCENE.replace("<circle", link)))


def test_a_scene_that_never_ends_is_reported(talk, tmp_path, monkeypatch):
    monkeypatch.setattr("talk_build.motion.LONGEST", 3)
    # Its own process group is stopped whole: quarto runs the scene two processes down.
    with pytest.raises(deck.DeckError, match="not drawn in 3 seconds"):
        talk(
            with_scene(
                tmp_path, SCENE.replace("({ x }) =>", "({ x }) => { for (;;); } //")
            )
        )
    # What was killed may be listed for a moment more.
    for _ in range(50):
        ps = ["ps", "-ww", "-eo", "args"]
        running = subprocess.run(ps, capture_output=True, text=True).stdout
        if str(tmp_path) not in running:
            break
        time.sleep(0.1)
    assert str(tmp_path) not in running


def test_a_scene_follows_the_theme_in_every_state(talk, tmp_path):
    color = '<circle fill="${x > 5 ? "#c2410c" : "#00ff00"}"'
    deck_ = talk(with_scene(tmp_path, SCENE.replace("<circle", color)))
    (motion,) = slide_data(render.page(deck_))["beats"][0]["motions"].values()
    (given,) = [values for _, key, values in motion["changes"] if key == "fill"]
    assert given[0] == "#00ff00" and given[-1].startswith("var(--tone-")


def test_a_scene_is_read_in_the_state_of_its_note(talk, tmp_path):
    words = (
        "<title>77%</title><defs><text>66%</text></defs>"
        '<text><tspan>x</tspan> ${x > 5 ? "20%" : "10%"}</text><circle'
    )
    source = with_scene(tmp_path, SCENE.replace("<circle", words))
    for said, missing in (("10%", ""), ("20%", "20%"), ("77%", "77%"), ("66%", "66%")):
        found = check.problems(talk(source.replace("It is left.", f"It is {said}.")))
        assert missing in " ".join(
            p["message"] for p in found if p["code"] == "unseen-number"
        )
        assert bool(missing) == ("unseen-number" in codes(found, "warning"))


def test_a_cell_lights_with_its_column_too(talk):
    source = CELLS.replace('at="one"', 'at="noisy"')
    assert 'data-part="t-two---noisy t-noisy"' in render.page(talk(source))


def test_a_number_must_show_in_the_state_its_note_is_about(talk):
    # The note with a move may say both what it starts from and where it ends.
    move = MOVING.replace("[After.]", "[From 40.5% to 10.5%.]")
    assert "unseen-number" not in codes(check.problems(talk(move)), "warning")
    for note, number in (("Before", "10.5%"), ("Sorted", "40.5%")):
        wrong = MOVING.replace(f"[{note}.]", f"[It is {number}.]")
        assert "unseen-number" in codes(check.problems(talk(wrong)), "warning")


def test_rows_on_show_already_do_not_arrive(talk):
    source = MOVING.replace("{#error .chart}", "{#error .chart from=previous}")
    source = source.replace(' to="after"', "").replace(' to="sorted"', "")
    source = re.sub("states:.*?```", "```", source, flags=re.S)
    assert deck.arrivals(talk(source).beats[0]) == {"error.a": "error.b"}
    shown = talk(source.replace('[Before.]{at="error.b"}', '[Before.]{at="error"}'))
    assert deck.arrivals(shown.beats[0]) == {}
    assert "no-source" in codes(check.problems(shown))
    # Nothing arrives there, so nothing waits either: the chart opens clear.
    assert "future" not in deck.lighting(shown.beats[0])[0].values()
    rows = "".join(f"  - {{id: {i}, name: {i}, value: 1}}\n" for i in "abde")
    source = "---\ntitle: T\n---\n\n# A {#x}\n\n```{#c .chart from=previous}\n"
    source += f"form: bars\nalt: A.\nrows:\n{rows}```\n\n"
    source += "".join(f'- [N.]{{at="{at}"}}\n' for at in ("c.a", "c.b", "c", "c.d"))
    beat = talk(source).beats[0]
    assert deck.arrivals(beat) == {"c.b": "c.a"}
    # A row that a note about the whole chart shows waits for that note.
    looks = [state["c.d"] for state in deck.lighting(beat)]
    assert looks[:3] == ["future"] * 3 and "future" not in looks[3:]


def test_a_best_number_needs_plain_columns_and_something_measured(talk):
    guessed = CELLS.replace("#one .row", "#one .row .estimated")
    guessed = guessed.replace("#two .row", "#two .row .estimated")
    assert 'class="best"' not in render.page(talk(guessed))
    svg = chart.draw(
        "form: bars\nalt: A.\nbetter: lower\nrows: [{name: A, value: 3, estimated: true}]"
    ).svg
    assert 'font-weight="700"' not in svg
    grid = (
        "---\ntitle: T\n---\n\n# A {#a}\n\n+-----+---------------------+\n"
        "| A   | [B]{better=higher}  |\n+=====+=====================+\n"
        "| x   | 1                   |\n+-----+---------------------+\n"
        "| both together             |\n+---------------------------+\n\n- Note.\n"
    )
    assert "bad-table" in codes(check.problems(talk(grid)))


def two_heads(first: str, line: str, second: str) -> str:
    rows = [
        "+-----+---------------+-------------------+",
        f"| {first:3} | Errors                            |",
        f"{line}---------------+-------------------+",
        f"| {second:3} | [E]{{#e .col}}  | [H]{{better=lower}} |",
        "+=====+===============+===================+",
        "| x   | 1             | 5                 |",
        "+-----+---------------+-------------------+",
        "| y   | 2             | 4                 |",
        "+-----+---------------+-------------------+",
    ]
    return (
        "---\ntitle: T\n---\n\n# A {#a}\n\n" + "\n".join(rows) + '\n\n- [N.]{at="e"}\n'
    )


def test_merged_cells_are_refused_only_where_they_shift_the_columns(talk):
    above = talk(two_heads("", "+-----+", "M"))
    assert "bad-table" not in codes(check.problems(above))
    html = render.page(above)
    assert re.findall(r'class="best"[^>]*>([^<]+)<', html) == ["4"]
    assert html.count('data-part="t-e"') == 2
    into = talk(two_heads("M", "|     +", ""))
    assert "bad-table" in codes(check.problems(into))
    spanning = two_heads("", "+-----+", "M").replace(
        "Errors         ", "[Errors]{.bars}"
    )
    assert "[Errors]{.bars}" in spanning
    assert "bad-table" in codes(check.problems(talk(spanning)))


def test_an_estimate_is_left_out_of_the_best_whatever_it_says(talk):
    table = (
        "---\ntitle: T\n---\n\n# A {#a}\n\n| M | [E]{better=lower} |\n|:--|--:|\n"
        "| a | 7% |\n| b | [CELL]{.estimated} |\n\n- N.\n"
    )
    for cell in ("~3%", "~3–6%", "~40 h"):
        html = render.page(talk(table.replace("CELL", cell)))
        assert re.findall(r'class="best"[^>]*>([^<]+)<', html) == ["7%"]
    # A missing measurement beside an estimate leaves nothing to win, which is no error.
    missing = talk(table.replace("CELL", "~3%").replace("7%", "—"))
    assert "bad-table" not in codes(check.problems(missing))
    assert 'class="best"' not in render.page(missing)
    empty = table.replace("[CELL]{.estimated}", "—").replace("7%", "—")
    assert "bad-table" in codes(check.problems(talk(empty)))


def test_an_estimated_row_of_several_series_has_no_winner():
    source = (
        "form: dots\nalt: A.\nbetter: lower\n"
        "series: [{id: s, name: S, role: focus}, {id: t, name: T}]\n"
        "rows: [{name: R, values: {s: 10, t: 20}}]\n"
    )
    bold = r'font-weight="700"[^>]*>([^<]+)<'
    assert re.findall(bold, chart.draw(source).svg) == ["10"]
    guessed = source.replace("{name: R,", "{name: R, estimated: true,")
    assert re.findall(bold, chart.draw(guessed).svg) == []


def row_lines(figure) -> list[float]:
    """How far down each row's name is in the whole picture."""
    svg = figure.svg()
    moved = re.search(r"translate\(0 (\d+)\)", svg)
    names = re.findall(r'<g class="name[^>]*><text x="0" y="(\d+)"', svg)
    return sorted(int(y) + int(moved[1] if moved else 0) for y in names)


def test_rows_stay_level_beside_a_title_or_a_reference(talk):
    untitled = talk(side("title: Noisy\n", "")).beats[0].figures()
    assert row_lines(untitled[0]) == row_lines(untitled[1]) != []
    # Also where the rows have other names.
    other = side("name: B,", "name: C,").replace(
        "alt: A 10, B 20.\n", "alt: A 10, B 20.\nreference: {name: R, value: 15}\n"
    )
    first, second = talk(other).beats[0].figures()
    assert row_lines(first) == row_lines(second) != []


def test_only_what_is_written_after_lines_takes_room_beside_them():
    lines = (
        "form: lines\nalt: A.\nseries: [{name: A, points: {1: START, 2: 2, 3: 3}}]\n"
    )
    plain, long = (lines.replace("START", v) for v in ("1", "1.123456789123"))

    def edge(svg: str) -> float:
        return max(float(x) for x in re.findall(r"[ML]([\d.]+) ", svg))

    ends = [edge(one.svg) for one in chart.draw_together([plain, long])]
    assert ends == [edge(chart.draw_together([plain, plain])[0].svg)] * 2


def test_a_scene_may_not_change_its_style(talk, tmp_path):
    style = "<style>p { letter-spacing: ${x}px }</style><circle"
    with pytest.raises(deck.DeckError, match="style.*must stay the same"):
        talk(with_scene(tmp_path, SCENE.replace("<circle", style)))


def test_a_number_hidden_in_a_scene_is_not_seen(talk, tmp_path):
    words = (
        '<text opacity="${x > 5 ? 0 : 1}">11%</text>'
        '<g style="opacity: ${x > 5 ? 1 : 0}"><text>22%</text></g>'
        "<defs><text><tspan>x</tspan> 33%</text></defs><circle"
    )
    source = with_scene(tmp_path, SCENE.replace("<circle", words))
    for number, seen in (("11%", True), ("22%", False), ("33%", False)):
        deck_ = talk(source.replace("It is left.", f"It is {number}."))
        assert seen != ("unseen-number" in codes(check.problems(deck_), "warning"))


def test_pareto_chart_frontier_budget_iso_and_states():
    source = """form: pareto
title: Quality vs latency
alt: Pruned wins on the frontier.
x: {label: "RTF", unit: "×", better: lower, log: true}
y: {label: "Error", better: lower}
budget: {id: cap, name: "Cap", x: 0.20}
iso: [{id: iso1, name: "Iso", slope: -1.0, through: [0.2, 2.5]}]
rows:
  - {id: dom, name: "Dominated", role: rival, x: 0.50, y: 3.5}
  - {id: est, name: "Estimated", role: rival, x: 0.90, y: 3.1, estimated: true}
  - {id: win, name: "Pruned", role: focus, x: 0.16, y: 2.1}
states:
  faster: {win: {x: 0.12, y: 2.15}}
"""
    built = chart.draw(source)
    assert {"dom", "est", "win"} <= built.rows
    assert {"cap", "iso1", "frontier"} <= built.annotations
    assert built.focus == frozenset({"win"})
    assert built.motion is not None and built.motion.states == ("start", "faster")
    # Frontier point is solid fill:var(--focus); dominated is hollow fill:#fff; estimated has dashed ring
    assert 'style="fill:var(--focus);stroke:#fff"' in built.svg
    assert 'stroke-dasharray="6 5"' in built.svg
    assert "Handset" not in built.svg and "Cap: 0.2×" in built.svg


def test_waterfall_chart_deltas_auto_roles_and_states():
    source = """form: waterfall
title: Ablation bridge
better: lower
alt: Drops from 2.57 to 1.97.
rows:
  - {id: start, name: "Stock", value: 2.57, total: true}
  - {id: good, name: "Filter", delta: -0.50}
  - {id: bad, name: "Noise", delta: 0.05}
  - {id: key, name: "Stage C", delta: -0.15, role: focus}
  - {id: end, name: "Final", total: true, role: focus}
states:
  v2: {key: -0.20}
"""
    built = chart.draw(source)
    assert {"start", "good", "bad", "key", "end"} <= built.rows
    assert built.focus == frozenset({"key", "end"})
    assert built.motion is not None and built.motion.states == ("start", "v2")
    assert "var(--good)" in built.svg
    assert "var(--wrong)" in built.svg
    assert "var(--focus)" in built.svg
    assert "−0.50" in built.svg and "+0.05" in built.svg


def test_waterfall_branch_from_earlier_row():
    source = """form: waterfall
title: Branched ablation bridge
better: lower
alt: Failed side-step branches from hygiene and repaired step returns to hygiene.
rows:
  - {id: base, name: "Base", value: 2.00, total: true}
  - {id: hyg, name: "Hygiene", delta: -0.02}
  - {id: fail, name: "+HPLT raw", delta: 0.01}
  - {id: fix, name: "+HPLT dir-gated", from: hyg, delta: -0.03}
  - {id: end, name: "Final", total: true}
"""
    built = chart.draw(source)
    assert "−0.03" in built.svg and "+0.01" in built.svg and "1.95" in built.svg
    with pytest.raises(chart.ChartError, match="earlier row id"):
        chart.draw(
            """form: waterfall
alt: Bad ref.
rows:
  - {id: a, name: "A", value: 1.0, total: true}
  - {id: b, name: "B", from: missing, delta: -0.1}
"""
        )


def test_dumbbell_slope_and_stacked_charts():
    dumb = chart.draw(
        """form: dumbbell
better: lower
alt: Drops from 20 to 12.
unit: "%"
series:
  - {id: a, name: Before, role: rival}
  - {id: b, name: After, role: focus}
rows:
  - {id: r1, name: Task 1, values: {a: [20, 18, 22], b: [12, 11, 13]}}
"""
    )
    assert "−8%" in dumb.svg and "var(--good)" in dumb.svg
    assert dumb.focus == frozenset({"b"})

    slp = chart.draw(
        """form: slope
better: lower
alt: Crossing.
unit: "%"
series:
  - {id: c, name: Clean}
  - {id: n, name: Noisy}
rows:
  - {id: m1, name: Merged, role: focus, values: {c: 15.5, n: 19.2}}
  - {id: m2, name: Spec, role: rival, values: {c: 14.7, n: 19.4}}
"""
    )
    assert {"m1", "m2"} <= slp.rows and "Clean" in slp.svg and "Noisy" in slp.svg

    stk = chart.draw(
        """form: stacked
mode: diverging
alt: Win tie loss.
unit: "%"
series:
  - {id: l, name: Loss, role: wrong}
  - {id: t, name: Tie, role: context}
  - {id: w, name: Win, role: good}
rows:
  - {id: all, name: All, values: {l: 20, t: 15, w: 65}}
states:
  better: {all: {l: 15, t: 10, w: 75}}
"""
    )
    assert stk.motion is not None and stk.motion.states == ("start", "better")
    assert 'data-part="w"' in stk.svg and "75%" in stk.svg


def test_grouped_rows_in_dots_and_bars():
    src = """form: dots
alt: Grouped.
unit: "%"
series:
  - {id: a, name: A, role: rival}
  - {id: b, name: B, role: focus}
rows:
  - {group: "Model X", name: Task 1, values: {a: 50, b: 80}}
  - {group: "Model X", name: Task 2, values: {a: 55, b: 85}}
  - {group: "Model Y", name: Task 1, values: {a: 60, b: 90}}
"""
    built = chart.draw(src)
    assert built.svg.count(">Model X<") == 1
    assert built.svg.count(">Model Y<") == 1


def test_table_bar_reference_line_renders_and_validates(talk):
    source = """---
title: T
---

# Chance baseline {#a}

| Method | [AUROC]{.bars better=higher ref=50% ref-label=chance} |
|:--|:--|
| [Weak]{#w .row} | 44% |
| [Strong]{#s .row .focus} | 82% |

- [Weak is below chance.]{at="w"}
- [Strong is well above.]{at="s"}

<!-- ref: test -->
"""
    d = talk(source)
    assert check.problems(d) == []
    html = render.page(d)
    assert 'class="bar-ref"' in html
    assert "chance: 50%" in html
    # Evidence ref= on non-.bars span still works as a provenance locator
    bad_unit = source.replace("ref=50%", "ref=50ms")
    assert "bad-table" in codes(check.problems(talk(bad_unit)))


def test_check_warns_on_final_click_dimming_focus_and_label_collisions(talk):
    dimmed = """---
title: T
---

# Claim {#a}

| Method | Score |
|:--|--:|
| [Ours]{#ours .row .focus} | 90% |
| [Rival]{#riv .row .rival} | 70% |

- [Ours wins at 90%.]{at="ours"}
- [Rival trails at 70%.]{at="riv"}

<!-- ref: test -->
"""
    assert "focus-dimmed" in codes(check.problems(talk(dimmed)), "warning")
    ok = dimmed.replace('{at="riv"}', '{at="ours riv"}')
    assert "focus-dimmed" not in codes(check.problems(talk(ok)), "warning")

    crowded_notes = (
        "---\ntitle: T\n---\n\n# Dense {#d}\n\n```{#c .chart}\nform: dots\nalt: A.\nunit: '%'\nrows:\n"
        + "".join(
            f"  - {{id: r{i}, name: Row {i}, note: 'sub {i}', value: {10 + i}}}\n"
            for i in range(9)
        )
        + '```\n\n- [All rows.]{at="c"}\n\n<!-- ref: test -->\n'
    )
    assert "label-collision" in codes(check.problems(talk(crowded_notes)), "warning")


def test_tier1_edge_cases_and_regressions(talk):
    # 1. Missing series key in slope / stacked raises ChartError (not KeyError)
    with pytest.raises(chart.ChartError, match="requires every series"):
        chart.draw(
            "form: slope\nalt: A.\nseries: [{id: a, name: A}, {id: b, name: B}]\n"
            "rows: [{name: R, values: {a: 1}}]\n"
        )
    with pytest.raises(chart.ChartError, match="requires every series"):
        chart.draw(
            "form: stacked\nalt: A.\nseries: [{id: a, name: A, role: good}, {id: b, name: B, role: wrong}]\n"
            "rows: [{name: R, values: {a: 10}}]\n"
        )

    # 2. Pareto log axis rejects min <= 0 and iso through <= 0
    with pytest.raises(chart.ChartError, match="above zero"):
        chart.draw(
            "form: pareto\nalt: A.\nx: {log: true, min: 0, max: 10}\n"
            "rows: [{name: A, x: 1, y: 2}]\n"
        )
    with pytest.raises(chart.ChartError, match="above zero"):
        chart.draw(
            "form: pareto\nalt: A.\nx: {log: true}\niso: [{slope: -1, through: [0, 2]}]\n"
            "rows: [{name: A, x: 1, y: 2}]\n"
        )

    # 3. Waterfall states: {value: ...} on a delta: row actually updates the chart
    wf = chart.draw(
        "form: waterfall\nalt: A.\nbetter: lower\n"
        "rows:\n"
        "  - {id: s, name: Start, value: 10, total: true}\n"
        "  - {id: d, name: Step, delta: -2}\n"
        "states:\n"
        "  alt_val: {d: {value: 5}}\n"
    )
    assert wf.motion is not None and wf.motion.changes
    assert "−5" in wf.svg

    # 4. Diverging stacked zero-axis stays anchored across states
    stk = chart.draw(
        "form: stacked\nmode: diverging\nalt: A.\nunit: '%'\n"
        "series: [{id: l, name: L, role: wrong}, {id: t, name: T, role: context}, {id: w, name: W, role: good}]\n"
        "rows: [{id: r, name: R, values: {l: 20, t: 10, w: 70}}]\n"
        "states:\n  flipped: {r: {l: 70, t: 10, w: 20}}\n"
    )
    assert stk.motion is not None
    # The zero-line path is element index 7 (after svg/g/legend); none of its d changes across states
    zero_changes = [c for c in stk.motion.changes if c[1] == "d" and "V" in str(c[2])]
    assert not zero_changes

    # 5. draw_together works on identical stacked charts
    s_src = (
        "form: stacked\nalt: A.\nunit: '%'\n"
        "series: [{id: a, name: A, role: good}, {id: b, name: B, role: wrong}]\n"
        "rows: [{name: R, values: {a: 60, b: 40}}]\n"
    )
    assert len(chart.draw_together([s_src, s_src])) == 2

    # 6. Table ref= unit mismatch on unitless column, HTML escaping, and non-table .bars ref stripping
    unitless_bad = (
        "---\ntitle: T\n---\n\n# A {#a}\n\n| M | [Score]{.bars ref=50%} |\n|:--|:--|\n"
        "| [x]{#x .row} | 40 |\n\n- [X.]{at='x'}\n\n<!-- ref: t -->\n"
    )
    assert "bad-table" in codes(check.problems(talk(unitless_bad)))

    escaped_lbl = (
        "---\ntitle: T\n---\n\n# A {#a}\n\n| M | [Score]{.bars ref=50% ref-label='a<b&c'} |\n|:--|:--|\n"
        "| [x]{#x .row} | 40% |\n\n- [X.]{at='x'}\n\n<!-- ref: t -->\n"
    )
    html = render.page(talk(escaped_lbl))
    assert "a&lt;b&amp;c: 50%" in html

    leak_check = "---\ntitle: T\n---\n\n# A {#a}\n\n[secret]{.bars ref='/private/run.json'}\n\n- N.\n\n<!-- ref: t -->\n"
    leak_html = render.page(talk(leak_check))
    assert (
        "/private/run.json"
        not in re.search(r'<main id="ui-read">.*?</main>', leak_html, re.S)[0]
    )
    assert "/private/run.json" not in render.page(
        talk(leak_check), include_evidence=False
    )

    # 7. Diverging stacked draw_together shares bounds so equal values have equal widths
    d1 = (
        "form: stacked\nmode: diverging\nalt: A.\nunit: '%'\n"
        "series: [{id: l, name: L, role: wrong}, {id: w, name: W, role: good}]\n"
        "rows: [{name: R, values: {l: 20, w: 80}}]\n"
    )
    d2 = (
        "form: stacked\nmode: diverging\nalt: B.\nunit: '%'\n"
        "series: [{id: l, name: L, role: wrong}, {id: w, name: W, role: good}]\n"
        "rows: [{name: R, values: {l: 80, w: 20}}]\n"
    )
    c1, c2 = chart.draw_together([d1, d2])
    w_80_a = float(re.search(r'data-part="w"><rect[^>]*width="([\d.]+)"', c1.svg)[1])
    w_80_b = float(re.search(r'data-part="l"><rect[^>]*width="([\d.]+)"', c2.svg)[1])
    assert abs(w_80_a - w_80_b) < 2.0

    # 8. Negative waterfall total anchored at y=0 when y.max == 0
    neg_wf = chart.draw(
        "form: waterfall\nalt: A.\ny: {min: -10, max: 0}\n"
        "rows: [{id: a, name: Start, value: -10, total: true}]\n"
    )
    h_neg = float(re.search(r'<rect[^>]*height="([\d.]+)"', neg_wf.svg)[1])
    assert h_neg > 100.0

    # 9. Small positive pareto log values (1e-12) do not crash, and off-plot iso emits target
    tiny_p = chart.draw(
        "form: pareto\nalt: A.\nx: {log: true}\n"
        "iso: [{id: iso_off, slope: 0, through: [1.0e-12, 999]}]\n"
        "rows: [{name: A, x: 1.0e-12, y: 1}, {name: B, x: 2.0e-12, y: 2}]\n"
    )
    assert 'id="iso_off"' in tiny_p.svg

    # 10. Dumbbell range widening from zero preserves DOM invariance
    widening = chart.draw(
        "form: dumbbell\nalt: A.\nseries: [{id: a, name: A, role: rival}, {id: b, name: B, role: focus}]\n"
        "rows: [{id: r, name: R, values: {a: [10, 10, 10], b: [20, 20, 20]}}]\n"
        "states:\n  spread: {r: {a: [11, 10, 12]}}\n"
    )
    assert widening.motion is not None

    # 11. Grouped bars work cleanly and focus-dimmed catches span inside dimmed parent card
    gbars = chart.draw(
        "form: bars\nalt: A.\nrows:\n"
        "  - {group: G1, name: A, value: 10}\n"
        "  - {group: G1, name: B, value: 20}\n"
    )
    assert gbars.svg.count(">G1<") == 1

    parent_dim = (
        "---\ntitle: T\n---\n\n# A {#a}\n\n"
        "::: {#card1 .card}\n[Win]{#win .focus}\n:::\n\n"
        "::: {#card2 .card}\nRival\n:::\n\n"
        '- [First.]{at="card1"}\n- [Second.]{at="card2"}\n\n<!-- ref: t -->\n'
    )
    assert "focus-dimmed" in codes(check.problems(talk(parent_dim)), "warning")

    # 12. .bars ref= sets min-width so ref=100% does not spill out of its cell
    wide_ref = (
        "---\ntitle: T\n---\n\n# A {#a}\n\n| M | [Score]{.bars ref=100%} |\n|:--|:--|\n"
        "| [x]{#x .row} | 1% |\n\n- [X.]{at='x'}\n\n<!-- ref: t -->\n"
    )
    assert 'class="bar-wrap" style="min-width:' in render.page(talk(wide_ref))


def test_motion_reconcile_enter_exit_and_staged_windows():
    from talk_build import motion

    s1 = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><g id="a"><circle cx="10" cy="10" r="5"/></g></svg>'
    s2 = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><g id="a"><circle cx="50" cy="10" r="5"/></g><g id="b"><rect x="60" y="5" width="10" height="10"/></g></svg>'
    aligned = motion.reconcile([s1, s2])
    found = motion.changes(aligned)
    # Entering group "b" fades opacity 0 -> 1 while "a" moves cx 10 -> 50
    assert any(k == "opacity" and vals == ("0", "1") for _, k, vals in found)
    assert any(k == "cx" and vals == ("10", "50") for _, k, vals in found)
    stages = motion.staged_windows(found)
    assert len(stages) == len(found)
    # Entering element starts later than moving element
    enter_i = next(
        i for i, (_, k, v) in enumerate(found) if k == "opacity" and v == ("0", "1")
    )
    move_i = next(i for i, (_, k, _) in enumerate(found) if k == "cx")
    assert stages[enter_i][0] > stages[move_i][0]


def test_lines_states_with_range_bands():
    src = """form: lines
alt: Curve drops from 25% to 15%.
unit: "%"
x: Steps
y: {min: 10, max: 30}
series:
  - {id: a, name: Model A, role: focus, points: {1: [25, 24, 26], 2: [22, 21, 23]}}
states:
  better:
    a: {1: [18, 17, 19], 2: [15, 14, 16]}
"""
    built = chart.draw(src)
    assert built.motion is not None and built.motion.states == ("start", "better")
    assert "15%" in built.svg


def test_d2_diagram_postprocess_steps_and_missing_binary(monkeypatch, talk):
    from talk_build import diagram

    # Mocked runner test (works even without d2 binary)
    b64_a = "YQ=="  # "a"
    b64_b = "Yg=="  # "b"
    svg_root = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 100"><style>@font-face {{ src: url(x); }}</style><g class="{b64_a} focus"><rect x="10" y="10" width="60" height="40"/><text x="40" y="30">A</text></g></svg>'
    svg_s1 = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 100"><style>@font-face {{ src: url(x); }}</style><g class="{b64_a} focus"><rect x="10" y="10" width="60" height="40"/><text x="40" y="30">A</text></g><g class="{b64_b} good"><rect x="150" y="10" width="60" height="40"/><text x="180" y="30">B</text></g></svg>'

    def fake_runner(_src, target, _layout, _sketch):
        return svg_root if target == "" else svg_s1

    svg, mot, parts = diagram.compile_d2(
        "a -> b\nsteps: {\n  add_b: { b }\n}\n", runner=fake_runner
    )
    assert parts == {"a", "b"}
    assert 'id="a"' in svg and 'id="b"' in svg
    assert "var(--focus)" in svg and "var(--good)" in svg
    assert "@font-face" not in svg
    assert mot is not None and mot.states == ("start", "add_b")

    # Graceful error when d2 binary is absent
    monkeypatch.setattr(diagram, "find_d2", lambda: None)
    with pytest.raises(diagram.DiagramError, match="not installed"):
        diagram.compile_d2("a -> b")


def test_text_diff_and_magic_move_blocks(talk):
    source = """---
title: T
---

# Diff and code {#d}

::: {#tx .diff}
[Before]{#a .label} the cat sat on the mat

[After]{#b .label .good} the dog sat on the warm mat
:::

::: {#code .magic-move}
```python
x = loss(y)
```

```{#step2 .python}
x = loss(y, reduction="none")
```
:::

- [Before vs after.]{at="tx.a tx.b"}
- [Morph code.]{at="code" to="step2"}

<!-- ref: test -->
"""
    d = talk(source)
    assert check.problems(d) == []
    page_html = render.page(d)
    assert "diff-del" in page_html and "cat" in page_html
    assert "diff-ins" in page_html and "dog" in page_html and "warm" in page_html
    assert 'class="magic-move"' in page_html and "data-mm=" in page_html
    assert "data-tok=" in page_html
    assert '"magic": ["t-code"]' in page_html
    # Markdown export fences magic-move code cleanly
    md_out = render.markdown(d)
    assert "```text\n" in md_out


def test_tier2_review_regressions(talk, tmp_path):
    from talk_build import diagram, diff, motion

    # 1. Dynamic scene adding an element now succeeds via relaxed motion.reconcile()
    dyn = with_scene(
        tmp_path, SCENE.replace("<circle", "${x > 5 ? '<path/>' : ''}<circle")
    )
    built_dyn = talk(dyn)
    assert built_dyn.beats[0].figures()[0].motion is not None

    # 2. Reconcile preserves sibling elements sharing the same data-part
    a = '<svg xmlns="http://www.w3.org/2000/svg"><g id="r"><g data-part="x"><path d="M0 0H10"/></g><g data-part="x"><circle cx="10" cy="0" r="3"/></g></g></svg>'
    b = '<svg xmlns="http://www.w3.org/2000/svg"><g id="r"><g data-part="x"><path d="M0 0H20"/></g><g data-part="x"><circle cx="20" cy="0" r="3"/></g></g></svg>'
    rec = motion.reconcile([a, b])
    assert rec[1].count('data-part="x"') == 2

    # 3. D2 refuses remote http(s) icons (zero-network enforcement)
    with pytest.raises(diagram.DiagramError, match="zero-network"):
        diagram.compile_d2("a: { icon: https://example.com/icon.svg }")

    # 4. D2 marker normalization preserves distinct markers without duplicate IDs
    svg_mk = '<svg xmlns="http://www.w3.org/2000/svg"><defs><marker id="mk-111"><path d="M0 0L4 2"/></marker><marker id="mk-222"><circle r="2"/></marker></defs><path marker-end="url(#mk-111)"/><path marker-end="url(#mk-222)"/></svg>'
    clean_mk, _ = diagram.postprocess(svg_mk)
    assert 'id="mk-arrow-0"' in clean_mk and 'id="mk-arrow-1"' in clean_mk

    # 5. Text diff tokenizer preserves underscores
    assert "foo_bar" in diff.tokenize_words("foo_bar baz")

    # 6. Lines states: adding a range band in a later state stays DOM-invariant
    band_add = chart.draw(
        """form: lines
alt: Adds band.
unit: "%"
x: Steps
y: {min: 10, max: 30}
series:
  - {id: a, name: A, role: focus, points: {1: 25, 2: 20}}
states:
  with_band:
    a: {1: [24, 22, 26], 2: [18, 16, 20]}
"""
    )
    assert band_add.motion is not None


def test_evidence_rider_optional_validation_and_html_embedding(talk, tmp_path):
    # 1. Canonical <!-- ref: ... --> resolution: run-record, meta-md, no-producer, record-missing, unresolved, no-locator
    (tmp_path / "scores.json").write_text("{}")
    (tmp_path / "scores.json.meta.json").write_text(
        json.dumps(
            {
                "experiment": "demo-exp",
                "agentctl_run_id": "20261225T101500Z",
                "commit": "deadbeef1234",
                "command": "python eval.py",
            }
        )
    )
    run_file = tmp_path / "runs/aim/demo-exp/runs/20261225T101500Z.json"
    run_file.parent.mkdir(parents=True)
    run_file.write_text(json.dumps({"commit": "deadbeef1234"}))
    (tmp_path / "legacy.txt").write_text("ok")
    (tmp_path / "legacy.txt.meta.md").write_text("cmd")
    (tmp_path / "raw.csv").write_text("a,b\n1,2\n")

    src = (
        "---\ntitle: Provenance\n---\n\n"
        "# One {#one}\n\n[42%]{#val .focus}\n\n- [Value is 42%.]{at='val'}\n\n"
        "<!-- ref: scores.json; primary eval -->\n"
        "<!-- ref: legacy.txt -->\n"
        "<!-- ref: raw.csv -->\n"
        "<!-- ref: other-exp/20261225T120000Z -->\n"
        "<!-- ref: missing/file.json -->\n"
        "<!-- ref: invented note only -->\n"
    )
    d = talk(src)
    by_status = {e.status: e for e in d.evidence}
    assert "run-record" in by_status
    assert by_status["run-record"].run == "demo-exp/20261225T101500Z"
    assert by_status["run-record"].commit == "deadbeef1234"
    assert "meta-md" in by_status
    assert "no-producer" in by_status
    assert "record-missing" in by_status
    assert "unresolved" in by_status
    assert "no-locator" in by_status

    # 2. Canonical sibling talk.repro.md and talk.trims.md riders auto-discovered & beat-linked
    d.path.with_name(d.path.stem + ".repro.md").write_text(
        "# Repro\n\n## One {#one}\n\nCommit: `cafebabe`\nRun: `demo-exp/20261225T101500Z`\n"
    )
    d.path.with_name(d.path.stem + ".trims.md").write_text(
        "# Trims\n\n## One {#one}\n\nCut extra ablation rows.\n"
    )
    d2 = deck.load(d.path)
    kinds = {e.kind for e in d2.evidence}
    assert {"citation", "repro", "trim"} <= kinds
    repro_e = next(e for e in d2.evidence if e.kind == "repro")
    trim_e = next(e for e in d2.evidence if e.kind == "trim")
    assert repro_e.beat == "one" and repro_e.commit == "cafebabe"
    assert trim_e.beat == "one" and "Cut extra ablation rows" in trim_e.detail
    html = render.page(d2)
    assert "demo-exp/20261225T101500Z" in html and "Cut extra ablation rows" in html


@pytest.mark.skipif(not BROWSERS, reason="chromium not installed")
def test_review_mode_evidence_view_and_selectable_title_in_browser(tmp_path):
    path = REPO / "talk_build/specimen/talk.md"
    built = render.page(deck.load(path))
    out = tmp_path / "talk.html"
    out.write_text(built)

    script = r"""
import asyncio, json, pathlib, sys
sys.path.insert(0, sys.argv[2])
from playwright.async_api import async_playwright
from talk_build import shots

html_path = pathlib.Path(sys.argv[1])
browser_bin = shots.installed_browser()
assert browser_bin is not None

async def main():
    requests, errors = [], []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=browser_bin)
        page = await browser.new_page(viewport={"width": 1200, "height": 600})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: requests.append(r.url) if not r.url.startswith("file:") else None)
        await page.goto(html_path.resolve().as_uri())
        await page.evaluate("window.talk.ready")

        # 1. Navbar title is selectable (mousedown does not preventDefault)
        sel_style = await page.evaluate("getComputedStyle(document.querySelector('#ui-views .title')).userSelect")
        assert sel_style == "text", sel_style
        box = await page.locator("#ui-views .title").bounding_box()
        await page.mouse.move(box["x"] + 6, box["y"] + box["height"] / 2)
        await page.mouse.down()
        await page.mouse.move(box["x"] + 120, box["y"] + box["height"] / 2)
        await page.mouse.up()
        selected = await page.evaluate("window.getSelection().toString().trim()")
        assert len(selected) > 0, f"title selection empty: {selected!r}"

        # 2. Review mode toggle turns on, hovering backed beat picture shows canonical ref popover
        assert await page.locator("#ui-review").get_attribute("aria-pressed") == "false"
        await page.click("#ui-review")
        assert await page.locator("#ui-review").get_attribute("aria-pressed") == "true"
        backed = page.locator("#headline-numbers .picture[data-ev-backed]").first
        await backed.scroll_into_view_if_needed()
        await backed.hover()
        await page.wait_for_selector("#ui-ev-pop:not([hidden])")
        pop_text = await page.locator("#ui-ev-pop").inner_text()
        assert "talk.repro.md#headline-numbers" in pop_text, pop_text

        # 3. Clicking backed element in Review mode follows to Evidence view & shows repro/trims cards
        await backed.click()
        await page.wait_for_selector("#ui-evidence:not([hidden])")
        ev_text = await page.locator("#ui-evidence").inner_text()
        assert "deadbeef" in ev_text and "10 coastal routes" in ev_text, ev_text[:600]

        # 3b. Returning to Slides via top bar preserves current beat (does not reset to title)
        await page.click('#ui-views button[data-view="slides"]')
        await page.wait_for_selector("#ui-slides:not([hidden])")
        assert await page.evaluate("window.talk.at.beat") == "headline-numbers"

        # 4. Clicking -> Slide from Evidence view jumps to pareto beat
        await page.click('#ui-views button[data-view="evidence"]')
        await page.wait_for_selector("#ui-evidence:not([hidden])")
        await page.locator("#ui-evidence .ev-group", has_text="Pareto frontier").locator("button", has_text="→ Slide").click()
        await page.wait_for_selector("#ui-slides:not([hidden])")
        await page.wait_for_timeout(120)
        assert await page.evaluate("window.talk.at.beat") == "pareto"

        # 5. Review mode in Slide view shadow DOM: chart #frontier backed by `# ref:` has dashed cue & popover
        cue = await page.evaluate('''() => {
            const slide = document.querySelector('#ui-slides .slides section.present .slide');
            const el = slide?.shadowRoot?.querySelector('#t-frontier[data-ev-backed]');
            if (!el) return null;
            const cs = getComputedStyle(el);
            const r = el.getBoundingClientRect();
            return {outlineStyle: cs.outlineStyle, x: r.x + r.width / 2, y: r.y + r.height / 2};
        }''')
        assert cue is not None and cue["outlineStyle"] == "dashed", cue
        await page.mouse.move(cue["x"], cue["y"])
        await page.wait_for_selector("#ui-ev-pop:not([hidden])")
        pop2 = await page.locator("#ui-ev-pop").inner_text()
        assert "route-opt/20261225T114000Z" in pop2, pop2
        await page.mouse.move(1100, 300)  # move to notes panel (pointerleave on slide host)
        await page.wait_for_selector("#ui-ev-pop", state="hidden")

        # 6. Entering bare/presenting mode removes review-mode outline from slide host
        await page.evaluate("document.body.classList.add('bare'); window.talk.setReview(true)")
        has_rev_in_bare = await page.evaluate('''() => {
            const slide = document.querySelector('#ui-slides .slides section.present .slide');
            return slide.classList.contains('review-mode');
        }''')
        assert has_rev_in_bare is False, "review-mode must not show while presenting (bare)"

        await browser.close()
    assert errors == [], errors
    assert requests == [], requests
    print(json.dumps({"ok": True, "selected": selected}))

asyncio.run(main())
"""
    done = subprocess.run(
        [
            "uv",
            "run",
            "-q",
            "--with",
            "playwright",
            "python",
            "-c",
            script,
            str(out.resolve()),
            str(REPO),
        ],
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr[-1500:] + "\n" + done.stdout[-500:]
    assert json.loads(done.stdout)["ok"] is True


def test_d2_steps_keep_one_scale(talk):
    """Steps that add boxes draw every step at the last step's scale, nested svg included."""
    import xml.etree.ElementTree as ET

    from talk_build import diagram

    def board(width: int) -> str:
        size = f'viewBox="0 0 {width} 110" width="{width}" height="110"'
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" {size}>'
            f'<svg class="d2-1 d2-svg" {size}><g class="shape"/></svg></svg>'
        )

    for svg in diagram._harmonize_viewboxes([board(141), board(1359)]):
        sizes = [
            (e.get("viewBox"), e.get("width"), e.get("height"))
            for e in ET.fromstring(svg).iter()
            if e.tag.endswith("svg")
        ]
        assert sizes == [("0 0 1359 110", "1359", "110")] * 2


def test_review_due_blockers_and_edge_cases(talk):
    from talk_build import chart, diagram, diff, motion

    # Blocker 2: diagram.postprocess preserves <text> containing d2-123 / mk-foo,
    # catches invalid XML as DiagramError, and shares seen_mk across boards
    raw_a = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50" class="d2-123">'
        '<defs><marker id="mk-aaa"><path d="M0 0L4 2"/></marker></defs>'
        '<g class="shape"><path marker-end="url(#mk-aaa)"/><text>d2-123 mk-aaa</text></g></svg>'
    )
    raw_b = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 60" class="d2-456">'
        '<defs><marker id="mk-bbb"><circle r="3"/></marker><marker id="mk-aaa"><path d="M0 0L4 2"/></marker></defs>'
        '<g class="shape"><path marker-end="url(#mk-bbb)"/><text>d2-456</text></g></svg>'
    )
    shared: dict[str, str] = {}
    out_a, _ = diagram.postprocess(raw_a, seen_mk=shared)
    out_b, _ = diagram.postprocess(raw_b, seen_mk=shared)
    assert ">d2-123 mk-aaa<" in out_a
    assert 'id="mk-arrow-0"' in out_a and 'id="mk-arrow-0"' in out_b
    assert 'id="mk-arrow-1"' in out_b
    with pytest.raises(diagram.DiagramError, match="invalid SVG"):
        diagram.postprocess("<svg><broken")
    # Numeric step names + comments in extract_steps
    assert diagram.extract_steps(
        "steps: {\n  # comment { ignored\n  1: {\n    a -> b\n  }\n}\n"
    ) == ["1"]
    # Protocol-relative remote icon rejected
    with pytest.raises(diagram.DiagramError, match="remote"):
        diagram.compile_d2("a: { icon: //evil.example/x.png }")

    # Blocker 3: stacked 100% rounds repeating decimals cleanly (no 33.333333333333336%)
    st = chart.draw(
        """
form: stacked
mode: "100%"
title: Three equal thirds
alt: Equal thirds
series:
  - {id: a, name: A, role: good}
  - {id: b, name: B, role: context}
  - {id: c, name: C, role: wrong}
rows:
  - {id: r1, name: Model, values: {a: 1, b: 1, c: 1}}
"""
    )
    assert "33.333333" not in st.svg and "33.3%" in st.svg

    # Blocker 4: invalid connect raises ChartError (not TypeError/IndexError); pareto budget validated
    with pytest.raises(chart.ChartError, match="connect"):
        chart.draw(
            """
form: dots
title: Bad connect
alt: Bad
connect: [only_one]
series: [{id: a, name: A}]
rows: [{id: r1, name: R, values: {a: 1}}]
states: {s2: {r1: {a: 2}}}
"""
        )
    with pytest.raises(chart.ChartError, match="budget"):
        chart.draw(
            """
form: pareto
title: Bad budget
alt: Bad
budget: "not-a-dict"
x: {label: X}
y: {label: Y}
rows: [{id: r1, name: R, x: 1, y: 2}]
"""
        )

    # Blocker 5: motion._reconcile_pair preserves marker-end & 3-state staged_windows
    s1 = '<svg xmlns="http://www.w3.org/2000/svg"><g id="g1"><path d="M0 0L10 10" marker-end="url(#m1)"/></g></svg>'
    s2 = '<svg xmlns="http://www.w3.org/2000/svg"><g id="g1"><path d="M0 0L20 10"/></g></svg>'
    rec = motion.reconcile([s1, s2])
    assert 'marker-end=""' not in rec[1]
    # 3-state blink (0 -> 1 -> 0) stays single-stage rather than mis-timed exit/enter
    assert (
        motion.staged_windows(
            ((0, "opacity", ("0", "1", "0")), (1, "x", ("0", "10", "20")))
        )
        == ()
    )

    # Blocker 6: .bars ref= value is visible to unseen_percentages & markdown() unescaped
    src = (
        "---\ntitle: Check\n---\n\n# Chance {#chance}\n\n"
        "| Model | [Acc]{.bars ref=50%} |\n|---|---|\n| [A]{.row #a} | 72% |\n\n"
        "- [Model A reaches 72%, well above the 50% chance baseline.]{at='a'}\n\n"
        "<!-- ref: x -->\n"
    )
    d = talk(src)
    assert check.unseen_percentages(d.beats[0]) == []

    # Cheap fix: duplicate diff row ids rejected; .magic-move requires id
    with pytest.raises(diff.DiffError, match="duplicate"):
        diff.render_text_diff("d", [("a", "A", "", "x"), ("a", "B", "", "y")])
    with pytest.raises(deck.DeckError, match="magic-move needs an id"):
        talk(
            "---\ntitle: T\n---\n\n# B {#b}\n\n::: {.magic-move}\n```python\nx = 1\n```\n```python\nx = 2\n```\n:::\n\n- hi\n"
        )


@pytest.mark.skipif(not BROWSERS, reason="chromium not installed")
def test_stage4b2_qa_palette_detour_chips_and_presenter_hud(tmp_path):
    # Test explicit label=, auto_chip, >4 detour overflow (+N more (/)),
    # natural-search Q&A palette (setSearchQuery), jumpStack + Alt+<-, and Presenter HUD
    detours = "\n".join(
        f"## Detour about {name} {{#d-{i} .down"
        + (f' label="{lbl}"' if lbl else "")
        + "}\n\n"
        f"[Point {i}]{{#p-{i}}}\n\n- [Explains {name}.]{{at='p-{i}'}}\n\n<!-- ref: x -->\n"
        for i, (name, lbl) in enumerate(
            [
                ("Arctic station drift", "Arctic"),
                ("Kalman gain details", "Kalman"),
                ("seed variance", ""),
                ("learning rate schedule", ""),
                ("memory footprint", ""),
                ("tokenization quirks", ""),
            ],
            1,
        )
    )
    src = (
        "---\ntitle: QA Demo\n---\n\n"
        "# Main spine {#main}\n\n"
        "[Result 95%]{#res .focus}\n\n"
        "- [Headline result is 95%.]{at='res'}\n\n"
        "<!-- ref: x -->\n\n" + detours
    )
    md = tmp_path / "talk.md"
    md.write_text(src)
    d = deck.load(md)
    assert d.beats[1].label == "Arctic" and d.beats[2].label == "Kalman"
    # Unlabeled detours on a >2-detour beat emit missing-detour-label warnings and fall back to #id (no title chopping)
    missing_lbl = [p for p in check.problems(d) if p["code"] == "missing-detour-label"]
    assert len(missing_lbl) == 4, missing_lbl
    out = tmp_path / "talk.html"
    built_html = render.page(d)
    assert "<strong>Arctic</strong> — Detour about Arctic station drift" in built_html
    out.write_text(built_html)

    script = r"""
import asyncio, json, pathlib, sys
sys.path.insert(0, sys.argv[2])
from playwright.async_api import async_playwright
from talk_build import shots

html_path = pathlib.Path(sys.argv[1])
browser_bin = shots.installed_browser()
assert browser_bin is not None

async def main():
    requests, errors = [], []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=browser_bin)
        page = await browser.new_page(viewport={"width": 1200, "height": 700})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: requests.append(r.url) if not r.url.startswith("file:") else None)
        await page.goto(html_path.resolve().as_uri())
        await page.evaluate("window.talk.ready")

        # 1. Slides view on #main shows 4 labeled chips + "+2 more (/)" (never opaque "1 · 2 · 3")
        await page.evaluate("window.talk.show('slides')")
        await page.evaluate("window.talk.go('main', 1)")
        await page.wait_for_timeout(120)
        chips = await page.evaluate('''() => {
            const s = document.querySelector('#ui-slides .slides section.present .slide');
            return {
                chips: [...s.shadowRoot.querySelectorAll('.detour-chip')].map(e => e.textContent),
                more: s.shadowRoot.querySelector('.detour-more')?.textContent || null,
            };
        }''')
        assert len(chips["chips"]) == 4 and chips["chips"][0] == "Arctic" and chips["chips"][1] == "Kalman", chips
        assert chips["chips"][2] == "d-3" and chips["chips"][3] == "d-4", chips
        assert chips["more"] == "+2 more (/)", chips

        # 1b. Hovering a detour chip shows instant styled .tip tooltip with full detour title;
        # side-by-side notes Details list shows "code — full title"
        chip_pt = await page.evaluate('''() => {
            const s = document.querySelector('#ui-slides .slides section.present .slide');
            const r = s.shadowRoot.querySelector('.detour-chip').getBoundingClientRect();
            return {x: r.x + r.width / 2, y: r.y + r.height / 2};
        }''')
        await page.mouse.move(chip_pt["x"], chip_pt["y"])
        await page.wait_for_selector(".tip:not([hidden])")
        assert "Detour about Arctic station drift" in await page.locator(".tip").inner_text()
        panel_text = await page.locator("#ui-panel-body").inner_text()
        assert "Arctic — Detour about Arctic station drift" in panel_text, panel_text

        # 2. Natural-language query via setSearchQuery("what about arctic") hits Arctic detour first
        hits = await page.evaluate("window.talk.setSearchQuery('what about arctic').map(d => d.id)")
        assert hits[0] == "d-1", hits
        hits_csf = await page.evaluate("window.talk.setSearchQuery('kalman').map(d => d.id)")
        assert hits_csf[0] == "d-2", hits_csf

        # 3. Enter jumps to Kalman detour and shows Return pill with full title ("Main spine", not raw "main");
        # Alt+ArrowLeft pops back to #main
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(120)
        assert await page.evaluate("window.talk.at.beat") == "d-2"
        assert await page.locator("#ui-return").is_visible()
        assert "Main spine" in await page.locator("#ui-return").inner_text()
        assert await page.locator(".tip").is_hidden()
        await page.keyboard.press("Alt+ArrowLeft")
        await page.wait_for_timeout(120)
        assert await page.evaluate("window.talk.at.beat") == "main"

        # 4. Pressing P opens in-tab Presenter HUD with scaled stage + All detours toggle
        await page.keyboard.press("p")
        await page.wait_for_selector("#ui-presenter:not([hidden])")
        assert await page.locator("#ui-presenter .hud-chips button").count() == 6
        await page.locator("#ui-presenter .hud-right-bar button", has_text="All detours").click()
        visible_rows = await page.locator("#ui-presenter .hud-script section:not([hidden])").count()
        assert visible_rows == 7, visible_rows

        await browser.close()
    assert errors == [], errors
    assert requests == [], requests
    print(json.dumps({"ok": True}))

asyncio.run(main())
"""
    done = subprocess.run(
        [
            "uv",
            "run",
            "-q",
            "--with",
            "playwright",
            "python",
            "-c",
            script,
            str(out.resolve()),
            str(REPO),
        ],
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr[-1500:] + "\n" + done.stdout[-500:]
    assert json.loads(done.stdout)["ok"] is True


@pytest.mark.skipif(not BROWSERS, reason="chromium not installed")
def test_spotlight_cycle_and_bottommost_note_scroll_sync(tmp_path):
    notes = "\n".join(
        f"- [Step {i} explains a detailed point with plenty of words so the right-side notes panel becomes scrollable in a compact window and tracks the bottommost visible note cleanly.]{{at='p{i}'}}"
        for i in range(1, 7)
    )
    items = "\n\n".join(f"[Item {i}]{{#p{i}}}" for i in range(1, 7))
    src = (
        "---\ntitle: Spotlight & Scroll Demo\n---\n\n"
        f"# Long notes beat {{#long}}\n\n{items}\n\n{notes}\n\n<!-- ref: x -->\n"
    )
    md = tmp_path / "talk.md"
    md.write_text(src)
    out = tmp_path / "talk.html"
    out.write_text(render.page(deck.load(md)))

    script = r"""
import asyncio, json, pathlib, sys
sys.path.insert(0, sys.argv[2])
from playwright.async_api import async_playwright
from talk_build import shots

html_path = pathlib.Path(sys.argv[1])
browser_bin = shots.installed_browser()
assert browser_bin is not None

async def main():
    requests, errors = [], []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=browser_bin)
        page = await browser.new_page(viewport={"width": 1100, "height": 420})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: requests.append(r.url) if not r.url.startswith("file:") else None)
        await page.goto(html_path.resolve().as_uri())
        await page.evaluate("window.talk.ready")

        # 1. Spotlight 3-mode cycle starts at Full, visible in Reading & Slides, hidden in Evidence & Presenter
        assert await page.locator("#ui-spotlight").is_visible()
        assert await page.locator("#ui-spotlight").get_attribute("data-mode") == "full"
        await page.evaluate("window.talk.show('evidence')")
        assert await page.locator("#ui-spotlight").is_hidden()
        await page.evaluate("window.talk.show('presenter')")
        assert await page.locator("#ui-spotlight").is_hidden()

        # 2. In Slides + notes on click 1: Full -> 50% (no blur, 0.59) -> Off (no blur, 1) -> Full
        await page.evaluate("window.talk.show('slides')")
        await page.evaluate("window.talk.go('long', 1)")
        await page.wait_for_timeout(320)
        get_p6 = '''() => {
            const s = document.querySelector('#ui-slides .slides section.present .slide');
            const el = s.shadowRoot.getElementById('t-p6');
            return {filter: el.style.filter, opacity: el.style.opacity};
        }'''
        m_full = await page.evaluate(get_p6)
        assert "18px" in m_full["filter"] and m_full["opacity"] == "0.18", m_full

        await page.click("#ui-spotlight")
        assert await page.locator("#ui-spotlight").get_attribute("data-mode") == "soft"
        m_soft = await page.evaluate(get_p6)
        assert m_soft["filter"] == "none" and m_soft["opacity"] == "0.59", m_soft

        await page.click("#ui-spotlight")
        assert await page.locator("#ui-spotlight").get_attribute("data-mode") == "off"
        m_off = await page.evaluate(get_p6)
        assert m_off["filter"] == "none" and m_off["opacity"] == "1", m_off

        # 3. Bottommost-visible-note scroll trigger in #ui-panel-body advances slide step to last visible note
        await page.wait_for_timeout(320)
        await page.evaluate("const b = document.getElementById('ui-panel-body'); b.scrollTop = b.scrollHeight;")
        await page.wait_for_timeout(320)
        at_bottom = await page.evaluate("window.talk.at.click")
        assert at_bottom == 6, f"expected bottommost note 6, got {at_bottom}"

        # Scrolling back to top steps back toward earlier visible note
        await page.wait_for_timeout(250)
        await page.evaluate("document.getElementById('ui-panel-body').scrollTop = 0;")
        await page.wait_for_timeout(320)
        at_top = await page.evaluate("window.talk.at.click")
        assert at_top < 6, f"expected scroll-up to step back below 6, got {at_top}"

        # 3b. Window resize does not spuriously change step
        await page.set_viewport_size({"width": 1100, "height": 520})
        await page.wait_for_timeout(320)
        after_resize = await page.evaluate("window.talk.at.click")
        assert after_resize == at_top, (after_resize, at_top)

        # 3c. Cycling Spotlight from Reading after visiting Slides does not throw
        await page.evaluate("window.talk.show('read')")
        await page.click("#ui-spotlight")  # back to full
        assert await page.locator("#ui-spotlight").get_attribute("data-mode") == "full"
        await page.click("#ui-spotlight")  # soft
        await page.evaluate("window.talk.show('slides')")
        await page.evaluate("window.talk.go('long', 1)")
        await page.wait_for_timeout(120)

        # 4. Bare/presenting mode restores full blur (never leaks Spotlight softening to audience)
        await page.evaluate("document.body.classList.add('bare'); window.talk.setSpotlight('off')")
        in_bare = await page.evaluate(get_p6)
        assert "18px" in in_bare["filter"], in_bare

        await browser.close()
    assert errors == [], errors
    assert requests == [], requests
    print(json.dumps({"ok": True, "at_bottom": at_bottom, "at_top": at_top}))

asyncio.run(main())
"""
    done = subprocess.run(
        [
            "uv",
            "run",
            "-q",
            "--with",
            "playwright",
            "python",
            "-c",
            script,
            str(out.resolve()),
            str(REPO),
        ],
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr[-1500:] + "\n" + done.stdout[-500:]
    assert json.loads(done.stdout)["ok"] is True


def test_optical_centering_percent_and_multiplier():
    assert chart.optical_center_x(100.0, "59%", 30) == pytest.approx(106.6)
    assert chart.optical_center_x(100.0, "−48%", 30) == pytest.approx(
        100.0 + 0.22 * 0.45 * 30
    )
    assert chart.optical_center_x(100.0, "1.5×", 30) == pytest.approx(103.6)
    assert chart.optical_center_x(100.0, "59", 30) == 100.0
    assert chart.optical_center_x(100.0, "Clean dev", 30) == 100.0
    # Clamps right-edge 100% so it never exceeds max_x
    w100 = chart.width("100%", 30)
    clamped = chart.optical_center_x(1655.0, "100%", 30, max_x=1700.0)
    assert 1655.0 < clamped < 1655.0 + 0.22 * 30
    assert clamped + w100 / 2 <= 1700.0

    # Multi-series percent dot chart shifts dot labels right of their mark cx
    drawn = chart.draw(
        """
form: dots
unit: "%"
scale: {min: 0, max: 100}
series:
  - {id: a, name: Base, role: rival}
  - {id: b, name: Ours, role: focus}
rows:
  - {id: r1, name: Slice, values: {a: 50, b: 95}}
"""
    )
    dot_cx = float(re.search(r'<circle cx="([\d.]+)"', drawn.svg).group(1))
    lbl_x = float(re.search(r'<text x="(\d+)"[^>]*>95%<', drawn.svg).group(1))
    assert lbl_x > dot_cx + 3
    # Chart root uses --font-chart variable with --sans fallback
    assert "var(--font-chart, var(--sans))" in drawn.svg


def test_typography_load_embed_and_validation(tmp_path: Path):
    from talk_build import typography

    # Valid JSON config using a local vendored font file from talk_build/fonts/
    cfg = tmp_path / "custom.json"
    cfg.write_text(
        json.dumps(
            {
                "name": "Editorial Serif Notes",
                "rationale": "Sans slides with serif notes and optical chart sizing",
                "fonts": [
                    {
                        "family": "Custom Inter",
                        "file": "inter-latin-wght-normal.woff2",
                        "weight": "100 900",
                    }
                ],
                "display": {
                    "family": ["Custom Inter", "sans-serif"],
                    "weight": 700,
                    "scale": 1.05,
                },
                "chart": {
                    "family": "Custom Inter, sans-serif",
                    "variation": '"opsz" 14',
                    "numeric": "tabular-nums",
                },
                "notes": {
                    "family": ["Georgia", "serif"],
                    "size": "1.05rem",
                    "line_height": 1.6,
                    "max_measure": "62ch",
                },
                "mono": {"family": ["JetBrains Mono", "monospace"]},
            }
        )
    )
    typo = typography.load(cfg)
    assert typo.name == "Editorial Serif Notes"
    assert len(typo.fonts) == 1
    assert typo.fonts[0].file.is_file()

    page_css = typography.css(typo, target="page")
    slide_css = typography.css(typo, target="slide")
    assert "@font-face{" in page_css
    assert "data:font/woff2;base64," in page_css
    assert "--font-notes:Georgia, serif" in page_css
    assert "max-width:62ch" in page_css
    # Shadow-DOM slide CSS has :host custom props & chart opsz, NOT duplicated base64 @font-face
    assert "@font-face" not in slide_css
    assert ":host{" in slide_css
    assert 'font-variation-settings:"opsz" 14' in slide_css
    assert "font-size:calc(60px * 1.05)" in slide_css

    # Reject remote URLs (zero-network enforcement)
    bad_remote = tmp_path / "remote.json"
    bad_remote.write_text(
        json.dumps(
            {"fonts": [{"family": "Bad", "file": "https://fonts.example.com/a.woff2"}]}
        )
    )
    with pytest.raises(typography.TypographyError, match="zero-network"):
        typography.load(bad_remote)

    # Reject CSS injection (including comment openers and unbalanced quotes)
    with pytest.raises(typography.TypographyError, match="unsafe CSS"):
        typography.load({"notes": {"family": "Georgia; } body { display:none"}})
    with pytest.raises(typography.TypographyError, match="unsafe CSS"):
        typography.load({"display": {"family": "Georgia /*"}})
    with pytest.raises(typography.TypographyError, match="unbalanced quote"):
        typography.load({"display": {"family": '"Georgia'}})

    # Reject unknown role / unknown key / unsupported role key
    with pytest.raises(typography.TypographyError, match="unknown keys"):
        typography.load({"bogus": {}})
    with pytest.raises(typography.TypographyError, match="unsupported keys"):
        typography.load({"chart": {"scale": 1.2}})

    # Static font defaults to weight 400 (not 100 900) so bold still works
    static_font = tmp_path / "StaticSerif-Regular.ttf"
    static_font.write_bytes(b"\x00\x01\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00")
    static_typo = typography.load(
        {"fonts": [{"family": "StaticSerif", "file": str(static_font)}]}
    )
    assert static_typo.fonts[0].weight == "400"
    # Variable font (wght in name) defaults to 100 900
    var_typo = typography.load(
        {"fonts": [{"family": "VarInter", "file": "inter-latin-wght-normal.woff2"}]}
    )
    assert var_typo.fonts[0].weight == "100 900"


def test_typography_frontmatter_and_cli_out(tmp_path: Path):
    src = tmp_path / "talk.md"
    src.write_text(
        """---
title: Frontmatter Typo
typography:
  name: Inline Serif Notes
  notes:
    family: [Georgia, serif]
    line_height: 1.65
---

# One slide {#one}

::: {.card #c}
Hello world.
:::

- [Hello world.]{at="c"}

<!-- ref: test -->
"""
    )
    talk = deck.load(src)
    assert talk.typography is not None
    assert talk.typography.name == "Inline Serif Notes"
    html = render.page(talk)
    assert "--font-notes:Georgia, serif" in html

    # CLI --typography + --out writes to custom dir without creating _build/
    override = tmp_path / "override.yaml"
    override.write_text(
        "name: CLI Override\ndisplay:\n  family: [Impact, sans-serif]\n"
        "fonts:\n  - family: LocalInter\n    file: inter-latin-wght-normal.woff2\n"
    )
    custom_out = tmp_path / "out-a"
    custom_out.mkdir()
    # Non-destructive --out must never delete pre-existing user files like stage.html
    (custom_out / "stage.html").write_text("user file")
    done = subprocess.run(
        [
            str(REPO / "scripts/talk"),
            "build",
            str(src),
            "--typography",
            str(override),
            "--out",
            str(custom_out),
            "--no-commentary",
        ],
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr
    assert (custom_out / "talk.html").is_file()
    assert (custom_out / "stage.html").read_text() == "user file"
    assert not (tmp_path / "_build").exists()
    built_html = (custom_out / "talk.html").read_text()
    assert "--font-display:Impact, sans-serif" in built_html
    assert 'font-family:"LocalInter"' in built_html
    receipt = json.loads((custom_out / "talk.receipt.json").read_text())
    paths = [item["path"] for item in receipt["inputs"]]
    assert any("override.yaml" in p for p in paths)


def test_typography_benchmark_fixture_clean():
    bench = REPO / "talk_build/typography_bench/talk.md"
    talk = deck.load(bench)
    assert check.problems(talk) == []


def test_style_presets_default_frontmatter_and_bloat_trim(tmp_path: Path):
    from talk_build import typography

    styles = typography.available_styles()
    assert len(styles) >= 22
    assert "folio-lf" in styles
    assert "inter" in styles
    assert "folio-lf-fira" in styles
    assert "opus-engineering-drawing" in styles

    # Every saved preset loads cleanly and embeds zero remote refs
    bench = deck.load(REPO / "talk_build/typography_bench/talk.md")
    for name in styles:
        t = typography.load(name)
        assert t.source_path and t.source_path.is_file()
        assert all(f.file.is_file() for f in t.fonts)
        page_css = typography.css(t, target="page", html="<p>plain</p>")
        assert "http://" not in page_css and "https://" not in page_css

    # Default render uses folio-lf, skips Inter, skips unused Fraunces italic
    default_html = render.page(bench)
    assert 'font-family:"Fraunces"' in default_html
    assert 'font-family:"Libre Franklin"' in default_html
    assert 'font-family:"Source Serif 4"' in default_html
    assert 'font-family: "Inter"' not in default_html
    assert 'font-family:"Fraunces";font-style:italic' not in default_html

    # Frontmatter `style: inter` restores stock Inter cleanly
    inter_src = tmp_path / "inter.md"
    inter_src.write_text(
        """---
title: Stock Inter
style: inter
---

# One slide {#one}

::: {.card #c}
Plain slide.
:::

- [Plain slide.]{at="c"}

<!-- ref: test -->
"""
    )
    inter_html = render.page(deck.load(inter_src))
    assert 'font-family: "Inter"' in inter_html
    assert 'font-family:"Fraunces"' not in inter_html

    # Frontmatter `style: ./custom.json` resolves relative to talk.md
    (tmp_path / "custom.json").write_text(
        json.dumps(
            {
                "name": "Local Custom",
                "notes": {"family": ["Georgia", "serif"], "size": "18px"},
            }
        )
    )
    rel_src = tmp_path / "rel.md"
    rel_src.write_text(
        """---
title: Relative Style
style: ./custom.json
---

# One slide {#one}

::: {.card #c}
Plain slide.
:::

- [Plain slide.]{at="c"}

<!-- ref: test -->
"""
    )
    rel_talk = deck.load(rel_src)
    assert rel_talk.typography is not None
    assert rel_talk.typography.name == "Local Custom"
    rel_html = render.page(rel_talk)
    assert "--font-notes:Georgia, serif" in rel_html
    # Partial style falls back to Inter for unspecified sans roles
    assert 'font-family: "Inter"' in rel_html

    # Setting both style: and typography: in frontmatter is rejected
    both_src = tmp_path / "both.md"
    both_src.write_text(
        """---
title: Conflict
style: inter
typography: folio-lf
---

# One {#one}

- [Hi.]{}
"""
    )
    with pytest.raises(deck.DeckError, match="not both"):
        deck.load(both_src)

    # CLI --style alias works with bare preset name
    out_dir = tmp_path / "cli-style"
    done = subprocess.run(
        [
            str(REPO / "scripts/talk"),
            "build",
            str(inter_src),
            "--style",
            "folio-lf",
            "--out",
            str(out_dir),
            "--no-commentary",
        ],
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr
    cli_html = (out_dir / "talk.html").read_text()
    assert 'font-family:"Fraunces"' in cli_html
    assert 'font-family: "Inter"' not in cli_html

    # Display italic is embedded when detour <summary> or .big contains <em>
    folio = typography.load("folio-lf")
    css_detour_em = typography.css(
        folio, target="page", html="<summary>A <em>slanted</em> detour</summary>"
    )
    assert 'font-family:"Fraunces";font-style:italic' in css_detour_em
    css_big_em = typography.css(
        folio, target="page", html='<span class="big">Big <em>word</em></span>'
    )
    assert 'font-family:"Fraunces";font-style:italic' in css_big_em
    # Table bars (<i class="bar">) do NOT trigger body/notes italic embedding
    css_bars_only = typography.css(
        folio, target="page", html='<i class="bar" style="width:50%"></i>'
    )
    assert 'font-family:"Source Serif 4";font-style:italic' not in css_bars_only
    # Podium speaker window (.speaker .script .notes) is not shrunk by notes.size
    assert ".speaker .script .notes{font-size:17.5px}" not in css_bars_only

    # Unstyled build records default folio-lf style and fonts in receipt
    unstyled_src = tmp_path / "unstyled.md"
    unstyled_src.write_text(
        "---\ntitle: Unstyled\n---\n\n# One {#one}\n\n- [Hi.]{}\n\n<!-- ref: test -->\n"
    )
    unstyled_out = tmp_path / "unstyled-out"
    done2 = subprocess.run(
        [
            str(REPO / "scripts/talk"),
            "build",
            str(unstyled_src),
            "--out",
            str(unstyled_out),
            "--no-commentary",
        ],
        capture_output=True,
        text=True,
    )
    assert done2.returncode == 0, done2.stderr
    rec2 = json.loads((unstyled_out / "talk.receipt.json").read_text())
    assert "Folio + Libre Franklin" in rec2["style"]
    assert [i["path"] for i in rec2["inputs"]] == ["unstyled.md"]


def test_inline_style_frontmatter_and_pinned_font_url(tmp_path: Path, monkeypatch):
    import hashlib
    from talk_build import pinned, typography

    font_bytes = (
        REPO / "talk_build/fonts/libre-franklin-static-400-normal.woff2"
    ).read_bytes()
    good_sha = hashlib.sha256(font_bytes).hexdigest()
    bad_sha = "0" * 64
    calls: list[tuple[str, str]] = []

    def fake_download(url: str, sha256: str) -> bytes:
        calls.append((url, sha256))
        if sha256 != good_sha:
            raise pinned.PinnedFileError(f"mismatch: expected {sha256}")
        return font_bytes

    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    monkeypatch.setattr(pinned, "download", fake_download)

    # 1. Inline YAML `style:` mapping in talk.md frontmatter with pinned `url:` + `sha256:`
    url = "https://fonts.example.test/custom-sans-400.woff2"
    src = tmp_path / "inline.md"
    src.write_text(
        f"""---
title: Inline Style With Pinned Font
style:
  name: Pinned Inline
  fonts:
    - family: PinnedSans
      url: {url}
      sha256: {good_sha}
      weight: "400"
  roles:
    display: {{family: [PinnedSans, sans-serif]}}
    body: {{family: [PinnedSans, sans-serif]}}
    chart: {{family: [PinnedSans, sans-serif]}}
    notes: {{family: [Georgia, serif]}}
    ui: {{family: [PinnedSans, sans-serif]}}
---

# Inline style works {{#one}}

::: {{.card #c}}
Offline embedded font.
:::

- [Offline embedded font.]{{at="c"}}

<!-- ref: test -->
"""
    )
    talk = deck.load(src)
    assert talk.typography is not None
    assert talk.typography.name == "Pinned Inline"
    assert len(calls) == 1
    cached = tmp_path / "xdg/talk-build/fonts" / f"{good_sha}.woff2"
    assert cached.is_file()
    html = render.page(talk)
    assert 'font-family:"PinnedSans"' in html
    assert "data:font/woff2;base64," in html
    assert url not in html
    assert 'font-family: "Inter"' not in html

    # Second load reuses cached verified file without calling download again
    talk2 = deck.load(src)
    assert talk2.typography is not None
    assert len(calls) == 1

    # 2. Fail closed when `url:` lacks `sha256:`, has bad sha256, or mixes `file:` + `url:`
    with pytest.raises(typography.TypographyError, match="64-character hex sha256"):
        typography.load({"fonts": [{"family": "NoSha", "url": url}]})
    with pytest.raises(typography.TypographyError, match="mismatch"):
        typography.load(
            {"fonts": [{"family": "BadSha", "url": url, "sha256": bad_sha}]}
        )
    with pytest.raises(typography.TypographyError, match="not both"):
        typography.load(
            {
                "fonts": [
                    {
                        "family": "Both",
                        "file": "inter-latin-wght-normal.woff2",
                        "url": url,
                        "sha256": good_sha,
                    }
                ]
            }
        )


def test_pareto_rotated_y_axis_arrow_direction():
    base = """
form: pareto
alt: Frontier
x: {{label: Latency, better: lower}}
y: {{label: Score, better: {y_better}}}
rows:
  - {{id: a, name: A, x: 10, y: 80, role: focus}}
  - {{id: b, name: B, x: 20, y: 90, role: rival}}
"""
    higher = chart.draw(base.format(y_better="higher")).svg
    lower = chart.draw(base.format(y_better="lower")).svg
    # Inside rotate(-90), "Score →" points up (higher is better) and "← Score" points down (lower is better).
    assert "Score →</text>" in higher
    assert "↑</text>" not in higher
    assert ">← Score</text>" in lower
    assert "↓</text>" not in lower


def test_reading_view_wide_table_in_details_stacks_without_overlap(tmp_path: Path):
    src = tmp_path / "talk.md"
    src.write_text(
        """---
title: Wide Table in Details
---

# Main beat {#main}

::: {.card #c}
Summary card.
:::

- [Summary card.]{at="c"}

<!-- ref: test -->

## Wide detour {#wide .down label="Wide"}

| Formality pilot | Paired flip | FLORES id=0 MX24 | Informal MX24 | Params | Extra_metric_col | Overflow_extra_col |
|:--|--:|--:|--:|--:|--:|--:|
| [`style_cond_baseline_unfrozen_ple`]{#r1 .row} | 0.00% | 84.12 | 71.40 | 2,760M | 1.00× | `baseline_unfrozen_long_tag` |
| [`style_cond_repaired_draft_head`]{#r2 .row .focus} | +41.80% | 84.05 | 82.91 | 2,762M | 1.12× | `repaired_draft_head_long_tag` |

- [First note on the wide table.]{at="r1"}
- [Second note that must never be overlapped.]{at="r2"}

<!-- ref: test -->
"""
    )
    out = tmp_path / "talk.html"
    out.write_text(render.page(deck.load(src)))
    script = """
import asyncio, json, sys
from pathlib import Path
from playwright.async_api import async_playwright
sys.path.insert(0, sys.argv[2])
from talk_build.shots import installed_browser

async def main():
    url = Path(sys.argv[1]).as_uri() + "?view=read"
    errors = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=installed_browser())
        ctx = await browser.new_context(offline=True, viewport={"width": 1390, "height": 900}, reduced_motion="reduce")
        page = await ctx.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        await page.goto(url)
        await page.evaluate("document.fonts.ready")
        await page.locator("#wide > summary").click()
        await page.wait_for_timeout(150)
        info = await page.evaluate('''() => {
            const pair = document.querySelector('#wide .pair');
            const pic = pair.querySelector('.picture');
            const tbl = pic.querySelector('table');
            const notes = pair.querySelector('.notes');
            const pr = pic.getBoundingClientRect();
            const tr = tbl.getBoundingClientRect();
            const nr = notes.getBoundingClientRect();
            return {
                stacked: pair.classList.contains('stack'),
                overflowX: getComputedStyle(pic).overflowX,
                notesBelowPic: nr.top >= pr.bottom - 1,
                tblWithinPic: tr.right <= pr.right + 1,
            };
        }''')
        assert info["stacked"], info
        assert info["overflowX"] == "auto", info
        assert info["notesBelowPic"], info
        assert info["tblWithinPic"], info
        # Closing and reopening still settles cleanly with zero ResizeObserver errors
        await page.locator("#wide > summary").click()
        await page.locator("#wide > summary").click()
        await page.wait_for_timeout(150)
        assert await page.evaluate("document.querySelector('#wide .pair').classList.contains('stack')")
        await browser.close()
    assert errors == [], errors
    print(json.dumps({"ok": True}))

asyncio.run(main())
"""
    done = subprocess.run(
        [
            "uv",
            "run",
            "-q",
            "--with",
            "playwright",
            "python",
            "-c",
            script,
            str(out.resolve()),
            str(REPO),
        ],
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr[-1500:] + "\n" + done.stdout[-500:]
    assert json.loads(done.stdout)["ok"] is True


def test_intrinsic_dimensions_on_svg_and_raster_img(tmp_path: Path):
    import struct
    import zlib

    # Minimal valid 32x18 PNG
    def png_chunk(kind: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", 32, 18, 8, 2, 0, 0, 0)
    raw_png = (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", ihdr)
        + png_chunk(b"IDAT", zlib.compress(b"\x00" * (18 * (1 + 32 * 3))))
        + png_chunk(b"IEND", b"")
    )
    (tmp_path / "shot.png").write_bytes(raw_png)
    src = tmp_path / "talk.md"
    src.write_text(
        """---
title: Intrinsic Dimensions
---

# Chart and raster {#one}

``` {.chart #c}
form: bars
alt: Two bars
unit: "%"
rows:
  - {id: a, name: A, value: 40, role: context}
  - {id: b, name: B, value: 80, role: focus}
```

![A 32 by 18 raster image](shot.png){#pic}

- [Chart.]{at="c"}
- [Image.]{at="pic"}

<!-- ref: test -->
"""
    )
    html = render.page(deck.load(src))
    assert re.search(r'<svg id="t-c"[^>]*\bwidth="1700"[^>]*\bheight="\d+"', html)
    assert re.search(r'<img id="t-pic"[^>]*\bwidth="32" height="18"', html)


def test_reload_preserves_view_open_details_and_scroll(tmp_path: Path):
    src = tmp_path / "talk.md"
    src.write_text(
        """---
title: Reload Stability
---

# First beat {#first}

``` {.chart #c1}
form: bars
alt: First chart
unit: "%"
rows:
  - {id: a, name: Alpha, value: 42, role: context}
  - {id: b, name: Beta, value: 78, role: focus}
```

- [First note on first beat.]{at="c1"}

<!-- ref: test -->

## Wide detour {#wide .down label="Wide"}

| Formality pilot | Paired flip | FLORES id=0 MX24 | Informal MX24 | Params | Extra_metric_col | Overflow_extra_col |
|:--|--:|--:|--:|--:|--:|--:|
| [`style_cond_baseline_unfrozen_ple`]{#r1 .row} | 0.00% | 84.12 | 71.40 | 2,760M | 1.00× | `baseline_unfrozen_long_tag` |
| [`style_cond_repaired_draft_head`]{#r2 .row .focus} | +41.80% | 84.05 | 82.91 | 2,762M | 1.12× | `repaired_draft_head_long_tag` |

- [First note on wide detour.]{at="r1"}
- [Second note on wide detour.]{at="r2"}

<!-- ref: test -->

# Second beat {#second}

``` {.chart #c2}
form: bars
alt: Second chart
unit: "%"
rows:
  - {id: a, name: Gamma, value: 55, role: rival}
  - {id: b, name: Delta, value: 91, role: focus}
```

- [Note on second beat.]{at="c2"}

<!-- ref: test -->

# Third beat {#third}

``` {.chart #c3}
form: bars
alt: Third chart
unit: "%"
rows:
  - {id: a, name: Epsilon, value: 33, role: context}
  - {id: b, name: Zeta, value: 88, role: focus}
  - {id: c, name: Eta, value: 64, role: rival}
  - {id: d, name: Theta, value: 71, role: good}
```

- [Note on third beat.]{at="c3"}

<!-- ref: test -->
"""
    )
    out = tmp_path / "talk.html"
    out.write_text(render.page(deck.load(src)))
    script = """
import asyncio, json, sys
from pathlib import Path
from playwright.async_api import async_playwright
sys.path.insert(0, sys.argv[2])
from talk_build.shots import installed_browser

async def main():
    base_url = Path(sys.argv[1]).as_uri()
    errors = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=installed_browser())
        ctx = await browser.new_context(offline=True, viewport={"width": 1280, "height": 720}, reduced_motion="reduce")
        page = await ctx.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)

        # 1. Reading view: expand wide <details>, scroll past it, reload, verify state + scrollY
        await page.goto(base_url)
        await page.evaluate("document.fonts.ready")
        await page.locator("#wide > summary").click()
        await page.wait_for_timeout(120)
        await page.evaluate("document.getElementById('second').scrollIntoView()")
        await page.wait_for_timeout(250)
        before_y = await page.evaluate("Math.round(window.scrollY)")
        assert before_y > 300, before_y

        await page.reload()
        await page.evaluate("talk.ready")
        await page.evaluate("document.fonts.ready")
        await page.wait_for_timeout(150)
        after = await page.evaluate('''() => ({
            readHidden: document.getElementById('ui-read').hidden,
            wideOpen: document.getElementById('wide').open,
            wideStacked: document.querySelector('#wide .pair').classList.contains('stack'),
            scrollY: Math.round(window.scrollY),
            secondTop: Math.round(document.getElementById('second').getBoundingClientRect().top),
        })''')
        assert not after["readHidden"], after
        assert after["wideOpen"], after
        assert after["wideStacked"], after
        assert abs(after["scrollY"] - before_y) <= 4, (before_y, after)

        # 2. After Reading reload at #second, switching to Slides goes to #second (not title slide)
        await page.evaluate('''document.querySelector('#ui-views [data-view="slides"]').click()''')
        await page.wait_for_timeout(300)
        switched = await page.evaluate("talk.at.beat")
        assert switched == "second", (switched, after)

        # 3. Reloading in Slides + notes on beat #second click 1 preserves view + beat + click
        await page.evaluate("talk.go('second', 1)")
        await page.wait_for_timeout(200)
        await page.reload()
        await page.evaluate("talk.ready")
        await page.wait_for_timeout(120)
        slides_after = await page.evaluate('''() => ({
            slidesHidden: document.getElementById('ui-slides').hidden,
            beat: talk.at.beat,
            click: talk.at.click,
        })''')
        assert not slides_after["slidesHidden"], slides_after
        assert slides_after["beat"] == "second", slides_after
        assert slides_after["click"] == 1, slides_after

        # 4. Deep-linking to ?view=read#second from saved Slides view reveals #second (not scrollY=0)
        await page.goto(base_url + "?view=read#second")
        await page.evaluate("talk.ready")
        await page.wait_for_timeout(120)
        deep_y = await page.evaluate("Math.round(window.scrollY)")
        assert deep_y > 200, deep_y

        # 5. Presenter HUD steps update hash and survive reload
        await page.goto(base_url + "?view=presenter#first")
        await page.evaluate("talk.ready")
        await page.keyboard.press("ArrowRight")
        await page.keyboard.press("ArrowRight")
        await page.wait_for_timeout(200)
        pres_before = await page.evaluate("({beat: talk.at.beat, click: talk.at.click})")
        await page.reload()
        await page.evaluate("talk.ready")
        await page.wait_for_timeout(120)
        pres_after = await page.evaluate("({beat: talk.at.beat, click: talk.at.click})")
        assert pres_after == pres_before, (pres_before, pres_after)

        # 6. Explicit #third hash navigation overrides saved beat
        await page.goto(base_url + "?view=read#third")
        await page.evaluate("talk.ready")
        await page.wait_for_timeout(120)
        hash_beat = await page.evaluate("talk.at.beat")
        assert hash_beat == "third", hash_beat

        await browser.close()
    assert errors == [], errors
    print(json.dumps({"ok": True, "before_y": before_y, "after_y": after["scrollY"]}))

asyncio.run(main())
"""
    done = subprocess.run(
        [
            "uv",
            "run",
            "-q",
            "--with",
            "playwright",
            "python",
            "-c",
            script,
            str(out.resolve()),
            str(REPO),
        ],
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr[-1500:] + "\n" + done.stdout[-500:]
    assert json.loads(done.stdout)["ok"] is True


def test_check_mixed_byte_units_lint(tmp_path: Path):
    # Mixing GB and GiB (even without spaces) warns
    bad = tmp_path / "bad.md"
    bad.write_text(
        """---
title: Mixed Bytes
---

# Memory footprint {#mem}

::: {.card #c}
Model fits in 3.0GB RAM and 2.8GiB VRAM.
:::

- [Fits in 3.0GB RAM and 2.8GiB VRAM.]{at="c"}

<!-- ref: test -->
"""
    )
    codes = [p["code"] for p in check.problems(deck.load(bad))]
    assert "mixed-byte-units" in codes

    # Single explicit parenthetical convention glossing binary GB does NOT warn
    glossed = tmp_path / "glossed.md"
    glossed.write_text(
        """---
title: Glossed Bytes
---

# Memory footprint {#mem}

::: {.card #c}
Model fits in 3.0 GB (binary GiB, 1024^3 bytes) RAM and 2.8 GB VRAM.
:::

- [Fits in 3.0 GB RAM and 2.8 GB VRAM.]{at="c"}

<!-- ref: test -->
"""
    )
    codes_glossed = [p["code"] for p in check.problems(deck.load(glossed))]
    assert "mixed-byte-units" not in codes_glossed


def test_check_bare_sub_count_lint(tmp_path: Path):
    src = tmp_path / "bare.md"
    src.write_text(
        """---
title: Bare Sub Count
---

# Counts in sub-captions {#counts}

| Run | Score |
|:--|--:|
| [Pilot A]{#a .row} [1.5k]{.sub} | 80.1 |
| [Pilot B]{#b .row} [5k–20k pairs, $1.5k, US$ 2k, 1.5k-step warmup, N = 1.5k, `ckpt-20k`]{.sub} | 82.4 |
| [Pilot C]{#c .row} [1.5k steps]{.sub} | 83.0 |

- [Pilot A]{at="a"}
- [Pilot B]{at="b"}
- [Pilot C]{at="c"}

<!-- ref: test -->
"""
    )
    hits = [p for p in check.problems(deck.load(src)) if p["code"] == "bare-sub-count"]
    assert len(hits) == 1
    assert "'1.5k'" in hits[0]["message"]


def test_check_inconsistent_table_decimals_lint(tmp_path: Path):
    src = tmp_path / "dec.md"
    src.write_text(
        """---
title: Table Decimals
---

# Precision check {#prec}

| Model | MX24 | WER | Notes |
|:--|--:|--:|--:|
| [Base]{#a .row} | 1.9938 | 16.4% | — |
| [Small]{#b .row} | 2.08 (p = 0.37) | 6.82% | 100 |
| [Other regime]{#c .row .apart} | 14.2 | 12.0% | 1.5e-4 |
| [Other regime 2]{#d .row} | 15.8 | 13.5% | 2.0e-4 |

- [Base]{at="a"}
- [Small]{at="b"}
- [Regime 2]{at="c d"}

<!-- ref: test -->
"""
    )
    hits = [
        p
        for p in check.problems(deck.load(src))
        if p["code"] == "inconsistent-decimals"
    ]
    assert len(hits) == 1
    assert "MX24" in hits[0]["message"]
    assert "2.08" in hits[0]["message"] and "1.9938" in hits[0]["message"]


def test_worse_role_face_and_bar_column_default(talk):
    source = """---
title: T
---

# Loss deltas {#loss}

| Method | [Δ loss]{.bars .worse better=lower} |
|:--|:--|
| [Baseline]{#b .row .focus} | 0.00 |
| [Pruned]{#p .row} | 0.13 |
| [Collapsed]{#c .row .wrong} | 1.40 |

- [Baseline stays at 0.00 while pruned loses 0.13 and collapsed loses 1.40.]{at="b p c"}

<!-- ref: test -->
"""
    d = talk(source)
    assert check.problems(d) == []
    html = render.page(d)
    assert 'class="col-worse"' in html
    assert "--worse:" in html and "--worse-bar:" in html
    built = chart.draw(
        """form: bars
alt: Loss deltas.
rows:
  - {id: a, name: A, role: focus, value: 0.0}
  - {id: b, name: B, role: worse, value: 0.21}
"""
    )
    assert "var(--worse)" in built.svg


def test_typography_tones_extends_and_deltas():
    from talk_build import typography

    # Every built-in preset loads cleanly with a subtle `worse` tone default.
    for style_name in typography.available_styles():
        t = typography.load(style_name)
        assert "worse" in t.tones, style_name
        assert t.tones["worse"].color is not None
        assert t.tones["worse"].weight == "500"  # 600 - 100

    # `extends` merges roles & tones with both full replacements and relative/abs deltas.
    derived = typography.load(
        {
            "extends": "folio-lf",
            "roles": {
                "body": {"weight": "+100", "letter_spacing": "+0.006em"},
            },
            "tones": {
                "worse": {
                    "style": "italic",
                    "weight": "-50",
                    "size": "-4%",
                    "letter_spacing": "+0.01em",
                },
                "sub": {"size": "+1px", "opacity": 0.9},
            },
        }
    )
    assert derived.roles["body"].weight == "500"  # 400 + 100
    assert derived.roles["body"].letter_spacing == "0.002em"  # -0.004em + 0.006em
    assert derived.tones["worse"].weight == "450"  # 500 - 50
    assert derived.tones["worse"].style == "italic"
    assert derived.tones["worse"].size == "calc(1em * 0.96)"
    assert derived.tones["sub"].size == "calc(1em + 1px)"
    slide_css = typography.css(derived, target="slide")
    assert "--worse-style:italic" in slide_css
    assert "--worse-weight:450" in slide_css
    assert "font-size:calc(1em * 0.96)" in slide_css
    assert ".sub{font-size:calc(1em + 1px);opacity:0.9}" in slide_css
