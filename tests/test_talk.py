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

from talk_build import check, deck, render, slipshow  # noqa: E402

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
    assert "secret-path" not in (tmp_path / "_build/stage.html").read_text()
