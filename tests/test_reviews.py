#!/usr/bin/env python3
"""Event-text truncation contract for scripts/reviews.

A CI bot's message is the only carrier of the build URLs that lead to a
failing step's output, so truncation must never cut one in half.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import re
import sys
import tempfile
import traceback
from importlib.machinery import SourceFileLoader
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "reviews"

JOB = "https://jenkins.example.com:8080/job/xmt-verification/job/aiprod-xmt-regtests"
CI_MESSAGE = (
    "Patch Set 1: Verified-1 Code-Review-2\n\n"
    f"Build Failed \n\n{JOB}/1964/ : FAILURE Disk drive out of space "
    f"( {JOB}/1964/console )\n\n"
    f"{JOB}-gpu/812/ : FAILURE regtest diff ( {JOB}-gpu/812/console )\n"
)


def _load():
    loader = SourceFileLoader("reviews_under_test", str(SCRIPT))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    sys.modules[loader.name] = module  # @dataclass resolves annotations through it
    loader.exec_module(module)
    return module


reviews = _load()


def test_short_text_only_collapses_whitespace():
    assert reviews._short("a  b\n\nc", 80) == "a b c"


def test_urls_survive_a_cut_that_lands_before_them():
    out = reviews._short(CI_MESSAGE, 60)
    assert "…" in out
    for url in (f"{JOB}/1964/", f"{JOB}-gpu/812/", f"{JOB}/1964/console"):
        assert url in out, f"dropped {url} from {out}"


def test_no_partial_url_is_left_behind():
    whole = set(re.findall(r"https?://\S+", CI_MESSAGE))
    for n in range(20, len(CI_MESSAGE) + 20):
        out = reviews._short(CI_MESSAGE, n)
        for token in re.findall(r"https?://\S+", out):
            assert token.rstrip("…") in whole or token in whole, (
                f"n={n} left partial {token!r}"
            )


def test_message_budget_holds_a_multi_job_ci_report():
    assert reviews.MESSAGE_CHARS == 1200
    assert reviews._short(" ".join(CI_MESSAGE.split()), reviews.MESSAGE_CHARS) == (
        " ".join(CI_MESSAGE.split())
    )


def _config(kind: str, root: Path) -> reviews.Config:
    return reviews.Config(
        root=root,
        kind=kind,
        backend={"default_branch": "master"},
        ticket_pattern=None,
        ticket_url=None,
    )


def _review(number: str, branch: str, status: str) -> reviews.Review:
    return reviews.Review(
        number=number,
        branch=branch,
        status=status,
        url=f"https://r.invalid/{number}",
        subject="s",
        created=None,
        updated=None,
        revision={"number": 1, "sha": "abc"},
        ci=[],
        human=[],
        submittable={},
        reviewers=[],
        events=[],
    )


def test_parse_change_file_reads_header_and_seen_and_refuses_bad_input():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "c.md"
        path.write_text(
            "# Subject\n\nChange: gerrit I0123abcd 7\nSeen: 2026-09-01T00:00:00Z\n"
        )
        cf = reviews.parse_change_file(path)
        assert (cf.backend, cf.ids, cf.seen) == (
            "gerrit",
            ["I0123abcd", "7"],
            "2026-09-01T00:00:00Z",
        )
        path.write_text("# Subject\n\nno header\n")
        try:
            reviews.parse_change_file(path)
        except reviews.Refused as exc:
            assert "Change:" in str(exc)
        else:
            raise AssertionError("missing header must be refused")
        path.write_text("Change: github pr#1\nSeen: yesterday\n")
        try:
            reviews.parse_change_file(path)
        except reviews.Refused as exc:
            assert "ISO-8601" in str(exc)
        else:
            raise AssertionError("a non-ISO Seen must be refused")


def test_write_state_inserts_replaces_and_marks():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "c.md"
        path.write_text("# Subject\n\nChange: github pr#1\n\n## Notes\n\nbody\n")
        cf = reviews.parse_change_file(path)
        table = [f"{reviews.STATE_OPEN} t1 -->", "| a |", reviews.STATE_CLOSE]
        # No Seen line: the table lands after the Change header.
        reviews.write_state(cf, table, None)
        lines = path.read_text().splitlines()
        assert lines[2] == "Change: github pr#1" and lines[4] == table[0], lines
        # A marked sync adds Seen after the header and appends the log.
        reviews.write_state(cf, table, "2026-09-02T00:00:00Z", ["### Observed", "- x"])
        text = path.read_text()
        assert "\nSeen: 2026-09-02T00:00:00Z\n" in text and text.endswith("- x\n")
        # A second sync replaces the block in place and updates Seen.
        table2 = [f"{reviews.STATE_OPEN} t2 -->", "| b |", reviews.STATE_CLOSE]
        reviews.write_state(cf, table2, "2026-09-03T00:00:00Z")
        text = path.read_text()
        assert (
            text.count(reviews.STATE_OPEN) == 1
            and "| b |" in text
            and "| a |" not in text
        )
        assert (
            "Seen: 2026-09-03T00:00:00Z" in text
            and "2026-09-02" not in text.split("###")[0]
        )
        # An existing Seen line at parse time is replaced, not duplicated.
        cf = reviews.parse_change_file(path)
        reviews.write_state(cf, table2, "2026-09-04T00:00:00Z")
        assert path.read_text().count("Seen:") == 1


def test_locate_by_path_name_id_and_table_number():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        cfg = _config("gerrit", root)
        cfg.reviews_dir.mkdir()
        (cfg.reviews_dir / "merged").mkdir()
        (cfg.reviews_dir / "README.md").write_text("# not a change\n")
        open_file = cfg.reviews_dir / "TCK-1-fix-thing-I0123abcd.md"
        open_file.write_text(
            "Change: gerrit I0123abcdef\n\n| [4242](https://r/4242) |\n"
        )
        merged = cfg.reviews_dir / "merged" / "old-I9999.md"
        merged.write_text("Change: gerrit I9999999999\n")
        (cfg.reviews_dir / "broken.md").write_text("no header\n")
        assert reviews.locate(cfg, str(open_file), ("open",)).path == open_file
        assert reviews.locate(cfg, open_file.name, ("open",)).path == open_file
        assert (
            reviews.locate(cfg, "TCK-1-fix-thing-I0123abcd", ("open",)).path
            == open_file
        )
        assert reviews.locate(cfg, "I0123abcd", ("open",)).path == open_file
        assert reviews.locate(cfg, "#4242", ("open",)).path == open_file
        assert reviews.locate(cfg, "I9999999999", ("open", "merged")).path == merged
        for token, buckets in (("I9999999999", ("open",)), ("nothing", ("open",))):
            try:
                reviews.locate(cfg, token, buckets)
            except reviews.Refused as exc:
                assert exc.code == reviews.acli.ExitCode.NOT_FOUND
            else:
                raise AssertionError(f"{token} must not be located")


def test_terminal_bucket_judges_the_default_branch_first():
    cfg = _config("gerrit", Path("."))
    assert reviews.terminal_bucket(cfg, []) is None
    assert reviews.terminal_bucket(cfg, [_review("1", "master", "NEW")]) is None
    assert (
        reviews.terminal_bucket(
            cfg, [_review("1", "master", "MERGED"), _review("2", "rel", "ABANDONED")]
        )
        == "merged"
    )
    assert (
        reviews.terminal_bucket(
            cfg, [_review("1", "master", "ABANDONED"), _review("2", "rel", "MERGED")]
        )
        == "abandoned"
    )
    assert reviews.terminal_bucket(cfg, [_review("2", "rel", "MERGED")]) == "merged"


def test_change_key_is_short_for_gerrit_and_pr_joined_for_github():
    assert (
        reviews.change_key(_config("gerrit", Path(".")), ["I0123456789abcdef"])
        == "I01234567"
    )
    assert (
        reviews.change_key(_config("github", Path(".")), ["org/repo#12", "#7"])
        == "pr12-7"
    )


def test_review_summary_is_the_one_spelling_every_view_uses():
    review = {
        "ci": [{"label": "Verified", "value": "+1", "by": "jenkins"}],
        "human": [
            {"label": "Code-Review", "value": "+2", "by": "alice"},
            {"label": "review", "value": "APPROVED", "by": "bob"},
        ],
        "submittable": {
            "status": "READY",
            "needs": ["carol"],
            "mergeable": "MERGEABLE",
        },
    }
    summary = reviews.review_summary(
        review, {"mergeable": False, "conflicts": ["a", "b", "c", "d"]}
    )
    assert summary["ci"] == "Verified+1 jenkins"
    assert summary["human"] == "Code-Review+2 alice, bob APPROVED"
    assert (
        summary["submittable"] == "READY, needs carol, MERGEABLE, CONFLICTS 4: a, b, c"
    )
    empty = reviews.review_summary({"ci": [], "human": [], "submittable": {}}, None)
    assert empty == {"ci": None, "human": None, "submittable": None}


def test_change_header_link_is_not_an_id():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "i.md"
        path.write_text("Change: issue o/r#7 <https://github.com/o/r/issues/7>\n")
        cf = reviews.parse_change_file(path)
        assert (cf.backend, cf.ids) == ("issue", ["o/r#7"])
    github, gerrit = _config("github", Path(".")), _config("gerrit", Path("."))
    assert reviews.supported(github, "issue") and reviews.supported(github, "github")
    assert not reviews.supported(gerrit, "issue")
    assert reviews.change_key(github, ["o/r#7"], "issue") == "issue7"


BOT_BODY = (
    '<!-- coderabbit-ai-generated:v1 --> <picture><img src="https://x/y.svg"></picture>'
    " Summary ![badge](https://x/b.svg) of the change"
)


def test_comment_events_mark_bots_and_late_edits_and_strip_markup():
    items = [
        {
            "user": {"login": "maint"},
            "body": "please see",
            "created_at": "2026-12-07T01:46:08Z",
            "updated_at": "2026-12-07T02:46:13Z",
        },
        {
            "user": {"login": "me"},
            "body": "ok",
            "created_at": "2026-12-07T03:00:00Z",
            "updated_at": "2026-12-07T03:00:30Z",  # within slack: no edit event
        },
        {
            "user": {"login": "coderabbitai"},
            "body": BOT_BODY,
            "created_at": "2026-12-07T04:00:00Z",
            "updated_at": "2026-12-07T04:00:00Z",
        },
    ]
    evs = reviews.comment_events(items, "7", {"coderabbitai"})
    assert [(e["kind"], e["by"]) for e in evs] == [
        ("message", "maint"),
        ("edit", "maint"),
        ("message", "me"),
        ("bot", "coderabbitai"),
    ]
    assert evs[1]["at"] == "2026-12-07T02:46:13Z"
    assert evs[3]["text"] == "Summary of the change", evs[3]["text"]
    assert reviews.is_bot("dependabot[bot]", set())
    assert reviews.human_logins(evs, me="me") == ["maint"]


def test_markup_is_stripped_from_bots_only():
    code = "Use std::vector<b> and x <a ; y> ok"
    item = {"body": code, "created_at": "2026-12-07T01:00:00Z"}
    human = reviews.comment_events([{**item, "user": {"login": "maint"}}], "7", set())
    assert human[0]["text"] == code
    bot = reviews.comment_events([{**item, "user": {"login": "x[bot]"}}], "7", set())
    assert bot[0]["text"] != code


def test_render_sync_counts_notes_but_reports_broken_change_files():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        cfg = _config("github", root)
        cfg.reviews_dir.mkdir()
        (cfg.reviews_dir / "body.md").write_text("# a PR body draft\n")
        (cfg.reviews_dir / "bad-issue7.md").write_text(
            "Change: issue o/r#7\nSeen: yesterday\n"
        )
        files = {cf.path.name: cf for cf in reviews.tracked_files(cfg)}
        assert files["body.md"].note and not files["bad-issue7.md"].note
        results = [
            {"file": n, "seen": None, "skipped": cf.error, "note": cf.note}
            for n, cf in files.items()
        ]
        text = reviews.render_sync(results)
        assert "ISO-8601" in text and "1 files without" in text, text


def test_split_quiet_keeps_people_and_failures_and_counts_the_rest():
    evs = [
        {"kind": "message", "by": "maint", "text": "hi"},
        {"kind": "bot", "by": "coderabbitai", "text": "x"},
        {"kind": "bot", "by": "coderabbitai", "text": "y"},
        {"kind": "ci", "by": "lint", "text": "FAILURE"},
        {"kind": "ci", "by": "build", "text": "SUCCESS"},
    ]
    shown, quiet = reviews.split_quiet(evs)
    assert [e["by"] for e in shown] == ["maint", "lint"]
    assert quiet == "quiet: 2 by coderabbitai, 1 passing checks"
    assert reviews.split_quiet([]) == ([], "")


def test_closed_issue_files_with_merged():
    cfg = _config("github", Path("."))
    assert reviews.terminal_bucket(cfg, [_review("7", "issue", "CLOSED")]) == "merged"
    assert (
        reviews.terminal_bucket(cfg, [_review("7", "issue", "ABANDONED")])
        == "abandoned"
    )


def test_watch_reports_only_what_changed():
    ev = {"at": "2026-12-24T03:40:32Z", "kind": "inline", "by": "bob", "text": "rm"}
    ev |= {"file": "a.cc", "line": 12}
    was = {"number": "1", "status": "NEW", "subject": "S", "events": []}
    was["seen"] = "2026-12-24T03:50:00Z"
    old = {"u/1": was, "u/2": was}
    new = {
        "u/1": was | {"events": [ev]},
        "u/2": was | {"status": "MERGED"},
        "u/3": was | {"events": [ev]},  # newly tracked: what it has seen is not news
        "u/4": was | {"events": [ev], "seen": "2026-12-24T03:00:00Z"},
    }
    assert reviews.watch_news(old, new) == [
        "u/1 bob inline a.cc:12: rm",
        "u/2 NEW -> MERGED: S",
        "u/4 bob inline a.cc:12: rm",
    ]
    assert reviews.watch_news(new, new) == []


def test_watch_reports_an_untracked_review_once():
    ev = {"at": "2026-12-24T03:40:32Z", "kind": "message", "by": "bob", "text": "hi"}
    found = {"number": "7", "status": "UNTRACKED", "subject": "S", "events": []}
    found["seen"] = None
    line = "u/7 has no tracking file (reviews new --write 7): S"
    assert reviews.watch_news({}, {"u/7": found}) == [line]
    assert reviews.watch_news({"u/7": found}, {"u/7": found}) == []
    now = found | {"status": "NEW", "seen": "2026-12-24T03:50:00Z", "events": [ev]}
    assert reviews.watch_news({"u/7": found}, {"u/7": now}) == []
    now["seen"] = "2026-12-24T03:00:00Z"
    assert reviews.watch_news({"u/7": found}, {"u/7": now}) == ["u/7 bob message: hi"]


def test_untracked_gerrit_skips_changes_with_a_file():
    rows = [
        {"number": n, "id": i, "subject": "S", "url": f"u/{n}", "owner": {}}
        for n, i in ((2, "Ib"), (1, "Ia"), (3, "Ic"))
    ]
    with tempfile.TemporaryDirectory() as tmp:
        cfg = _config("gerrit", Path(tmp))
        cfg.backend["discover"] = ["status:open", "owner:x"]
        cfg.reviews_dir.mkdir(parents=True, exist_ok=True)
        (cfg.reviews_dir / "a.md").write_text("# a\n\nChange: gerrit Ib\n")
        was, asked = reviews.gerrit_query, []
        reviews.gerrit_query = lambda _, terms, **kw: asked.append(terms) or rows
        try:
            found = reviews.untracked(cfg)
        finally:
            reviews.gerrit_query = was
    assert [h["number"] for h in found] == [1, 3]
    assert asked == [["((status:open) OR (owner:x))"]]


def _watch_with_untracked(status, search, old):
    """One `watch_loop` run over a tracked review and a search for others."""

    class File:
        error, backend, seen = None, "gerrit", None

    class Slept(Exception):
        pass

    def sleep(_):
        raise Slept

    review = _review("1", "master", status)
    event = {
        "at": "2026-12-24T03:00:00Z",
        "kind": "message",
        "by": "bob",
        "text": "why?",
    }
    review.events = [event]
    sent = []
    fakes = {
        "tracked_files": lambda *_: [File()],
        "supported": lambda *_: True,
        "fetch": lambda *_: [review],
        "discovers": lambda _: True,
        "untracked": search,
        "wake_session": lambda _, text: sent.append(text) or True,
    }
    saved = {n: getattr(reviews, n) for n in fakes}
    was_sleep = reviews.time.sleep
    with tempfile.TemporaryDirectory() as tmp:
        cfg = _config("gerrit", Path(tmp))
        cfg.backend["user"] = "alice"
        cfg.reviews_dir.mkdir(parents=True, exist_ok=True)
        path = cfg.reviews_dir / reviews.WATCH_STATE
        path.write_text(json.dumps(old))
        try:
            for name, fake in fakes.items():
                setattr(reviews, name, fake)
            reviews.time.sleep = sleep
            try:
                stopped = reviews.watch_loop(cfg, "s", 0)
            except Slept:
                stopped = None
        finally:
            reviews.time.sleep = was_sleep
            for name, function in saved.items():
                setattr(reviews, name, function)
        return stopped, sent, json.loads(path.read_text())


UNTRACKED_ROW = {
    "number": "7",
    "status": "UNTRACKED",
    "subject": "S",
    "seen": None,
    "events": [],
}


def test_watch_stops_though_an_untracked_review_is_open():
    hit = {"number": 7, "title": "S", "url": "u/7"}
    for status, stops in (("MERGED", True), ("NEW", False)):
        stopped, _, _ = _watch_with_untracked(status, lambda _: [hit], {})
        assert bool(stopped) is stops


def test_a_failed_or_shorter_search_keeps_known_untracked_reviews():
    def refuse(_):
        raise reviews.Refused("rate limit")

    for search in (refuse, lambda _: []):
        _, sent, state = _watch_with_untracked("NEW", search, {"u/7": UNTRACKED_ROW})
        assert len(sent) == 1 and "bob message: why?" in sent[0]
        assert "u/7" not in sent[0]
        assert state["u/7"] == UNTRACKED_ROW


def test_watch_puts_people_before_grouped_ci():
    checks = [{"kind": "ci", "by": f"job {i}", "text": "CANCELLED"} for i in range(46)]
    comment = {"kind": "message", "by": "maintainer", "text": "what is it for?"}
    new = {
        "u": {
            "status": "NEW",
            "subject": "s",
            "seen": None,
            "events": [
                *checks,
                {"kind": "ci", "by": "lint", "text": "FAILURE"},
                comment,
            ],
        }
    }
    old = {"u": {**new["u"], "events": []}}
    assert reviews.watch_news(old, new) == [
        "u maintainer message: what is it for?",
        "u 46 checks (job 0, job 1, job 2, ...) ci: CANCELLED",
        "u lint ci: FAILURE",
    ]
    assert reviews.wake_lines(["x"] * 22).endswith("x\n... and 2 more")


def test_watch_skips_own_events_and_retries_undelivered_news():
    class Stop(Exception):
        pass

    mine = {"at": "2026-12-24T03:00:00Z", "kind": "message", "by": "alice"}
    theirs = mine | {"by": "bob", "text": "why?"}
    sent, polls = [], []
    with tempfile.TemporaryDirectory() as tmp:
        cfg = _config("gerrit", Path(tmp))
        cfg.backend["user"] = "alice"
        cfg.reviews_dir.mkdir(parents=True, exist_ok=True)
        review = _review("1", "master", "NEW")
        saved = {
            n: getattr(reviews, n)
            for n in ("tracked_files", "supported", "fetch", "wake_session")
        }

        class File:
            error, backend, seen = None, "gerrit", None

        def fetch(_cfg, _cf):
            polls.append(1)
            review.events = [mine] if len(polls) == 1 else [mine, theirs]
            if len(polls) > 4:
                raise Stop
            return [review]

        def wake(_session, text):
            sent.append(text)
            return len(sent) > 1  # the first delivery fails

        try:
            reviews.tracked_files = lambda *_: [File()]
            reviews.supported = lambda *_: True
            reviews.fetch, reviews.wake_session = fetch, wake
            try:
                reviews.watch_loop(cfg, "s", 0)
            except Stop:
                pass
        finally:
            for name, function in saved.items():
                setattr(reviews, name, function)
    # Poll 1 is the baseline, 2 fails to deliver, 3 delivers, 4 has no news.
    assert len(sent) == 2
    assert "bob message: why?" in sent[1] and "alice" not in sent[1]


def _inbox_events():
    def event(at, by, kind, text="hi"):
        return {"at": at, "by": by, "kind": kind, "text": text}

    return [
        event("2026-12-01T00:00:00Z", "ann", "message", "too old"),
        event("2026-12-11T00:00:00Z", "ann", "message", "handled"),
        event("2026-12-13T00:00:00Z", "me", "message", "own"),
        event("2026-12-13T00:00:00Z", "ann", "vote", "COMMENTED"),
        event("2026-12-13T00:00:00Z", "ann", "vote", "CHANGES_REQUESTED: fix"),
        event("2026-12-13T00:00:00Z", "ann", "revision", "commit abc"),
        event("2026-12-13T00:00:00Z", "ann", "state", "referenced from issue #1"),
        event("2026-12-14T00:00:00Z", "ann", "state", "closed"),
        event("2026-12-14T00:00:00Z", "robot[bot]", "bot", "noise"),
    ]


def _inbox(tracked, watching=()):
    note = {
        "id": "5",
        "reason": "mention",
        "updated_at": "2026-12-14T00:00:00Z",
        "repository": {"full_name": "O/r", "html_url": "https://github.com/O/r"},
        "subject": {
            "type": "Issue",
            "title": "T",
            "url": "https://api.github.com/repos/O/r/issues/9",
        },
    }
    thread = reviews.Review(
        number="9",
        branch="issue",
        status="NEW",
        url="https://github.com/O/r/issues/9",
        subject="T",
        created=None,
        updated=None,
        revision={},
        ci=[],
        human=[],
        submittable={},
        reviewers=[],
        events=_inbox_events(),
    )
    saved = reviews.github_issues, reviews.request_events
    reviews.github_issues = lambda cfg, ids, full: [thread]
    reviews.request_events = lambda *_: []
    try:
        rows = reviews.inbox_rows(
            note, "2026-12-10T00:00:00Z", "me", tracked, list(watching)
        )
    finally:
        reviews.github_issues, reviews.request_events = saved
    return [(r["state"], r["text"]) for r in rows]


def test_inbox_keeps_only_what_others_said_since():
    assert _inbox({}) == [
        ("new", "handled"),
        ("new", "CHANGES_REQUESTED: fix"),
        ("new", "closed"),
    ]


def test_inbox_defers_to_the_tracking_file_and_its_watcher():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "reviews").mkdir()
        (root / "reviews" / "config.toml").write_text(
            '[backend]\nkind = "github"\nrepo = "o/r"\n'
        )
        (root / "reviews" / "t-issue9.md").write_text(
            "# T\n\nChange: issue 9\nSeen: 2026-12-12T00:00:00Z\n"
        )
        tracked = reviews.tracked_threads([root, root / "no-config"])
        later = ["CHANGES_REQUESTED: fix", "closed"]
        # What the file has seen stays seen when no watch is running.
        for watching, state in (([root.resolve()], "watched"), ([], "new")):
            assert _inbox(tracked, watching) == [
                ("seen", "handled"),
                *((state, text) for text in later),
            ]


def test_gerrit_inbox_lists_what_others_said_on_the_users_changes():
    def stamp(day):
        return int(reviews.epoch(f"2026-12-{day:02}T00:00:00Z"))

    def person(name):
        return {"username": name}

    def message(name, day, text):
        return {"reviewer": person(name), "timestamp": stamp(day), "message": text}

    def change(num, owner, created, comments=(), inline=()):
        notes = [
            {"reviewer": person("ann"), "file": "a.cc", "line": 3, "message": text}
            for text in inline
        ]
        patch_set = {
            "number": 1,
            "revision": "abc",
            "uploader": person(owner),
            "createdOn": stamp(created),
            "comments": notes,
        }
        return {
            "id": f"I{num}",
            "number": num,
            "project": "p",
            "branch": "b",
            "status": "NEW",
            "url": f"https://g/{num}",
            "subject": f"s{num}",
            "owner": person(owner),
            "createdOn": stamp(created),
            "lastUpdated": stamp(14),
            "patchSets": [patch_set],
            "currentPatchSet": patch_set,
            "comments": list(comments),
        }

    long = "please " * 60 + "fix"
    rows = [
        change(
            1,
            "me",
            1,
            [
                message("ann", 2, "Patch Set 1:\n\ntoo old"),
                message("ann", 13, "Patch Set 1: Code-Review-1\n\n(2 comments)"),
                message("me", 13, "Patch Set 1:\n\nown"),
                message("jenkins", 13, "Build Failed"),
                message("cat", 13, "Patch Set 1:\n\n(1 comment)"),
            ],
            [long, "and this"],
        ),
        change(2, "bob", 13),
    ]
    asked = []
    was = reviews.gerrit_query
    reviews.gerrit_query = lambda _, terms, **kw: asked.append(terms) or rows
    try:
        cf = reviews.ChangeFile(Path("/p/reviews/x.md"), "gerrit", ["I1"], None)
        found = reviews.gerrit_inbox_rows(
            _config("gerrit", Path(".")),
            "2026-12-10T00:00:00Z",
            "me",
            {"I1": cf},
            [Path("/p")],
        )
    finally:
        reviews.gerrit_query = was
    assert "after:2026-12-09" in asked[0][0]
    assert [(r["kind"], r["state"], r["reason"]) for r in found] == [
        ("inline", "watched", "owner"),
        ("inline", "watched", "owner"),
        ("message", "watched", "owner"),
        ("opened", "new", "reviewer"),
    ], found
    assert found[0]["text"] == long
    assert len({r["key"] for r in found}) == len(found)


def test_gerrit_query_reads_every_page_only_when_asked():
    was, commands = reviews.run, []

    def run(cmd):
        commands.append(cmd)
        num = 2 if "--start" in cmd else 1
        stats = {"type": "stats", "moreChanges": num == 1}
        return "\n".join(json.dumps(d) for d in ({"number": num}, stats))

    reviews.run = run
    try:
        cfg = _config("gerrit", Path("."))
        cfg.backend["host"] = "h"
        every = reviews.gerrit_query(cfg, ["q"], every=True)
        first = reviews.gerrit_query(cfg, ["q"])
    finally:
        reviews.run = was
    assert [[d["number"] for d in rows] for rows in (every, first)] == [[1, 2], [1]]
    assert len(commands) == 3


def test_gerrit_messages_in_one_second_have_their_own_keys():
    said = {"kind": "message", "at": "t", "by": "ann"}
    keys = {
        reviews.gerrit_inbox_key("u", {**said, "text": text})
        for text in ("Retest Windows", "Retest Linux")
    }
    assert len(keys) == 2


def test_a_reworded_commit_message_does_not_open_a_change_again():
    opened = {"kind": "opened", "at": "t", "by": "ann"}
    keys = {
        reviews.gerrit_inbox_key("u", {**opened, "text": text})
        for text in ("Fix it", "Fix the crash")
    }
    assert len(keys) == 1


def test_a_malformed_config_is_skipped_with_a_warning():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "reviews").mkdir()
        (root / "reviews/config.toml").write_text('backend = "gerrit"\n')
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            assert reviews.configs_of("gerrit", [root]) == []
    assert str(root) in err.getvalue()


def test_a_comment_on_an_old_patch_set_takes_the_later_publishing_time():
    said = {"reviewer": {"username": "ann"}, "timestamp": 200}
    row = {"comments": [{**said, "message": "Patch Set 2:\n\n(1 comment)"}]}
    assert reviews.last_published(row, "ann", reviews.iso(100)) == reviews.iso(200)
    assert reviews.last_published(row, "ann", reviews.iso(300)) is None
    assert reviews.last_published(row, "bob", reviews.iso(100)) is None


def test_inbox_keeps_requests_new_though_a_watch_runs():
    cf = reviews.ChangeFile(Path("/p/reviews/t-pr9.md"), "github", ["o/r#9"], None)
    for kind, state in (("message", "watched"), ("requested", "new")):
        at = "2026-12-13T00:00:00Z"
        assert reviews.inbox_state(cf, at, [Path("/p")], kind) == state


def test_inbox_reports_requests_that_no_comment_makes():
    def asked(who, at):
        actor = {"login": "ann"}
        return {
            "event": "review_requested",
            "created_at": at,
            "actor": actor,
            "requested_reviewer": {"login": who},
        }

    post = {
        "created_at": "2026-12-11T00:00:00Z",
        "user": {"login": "ann"},
        "body": "@me can you review?",
    }
    timeline = [
        asked("me", "2026-12-12T00:00:00Z"),
        asked("bob", "2026-12-12T00:00:01Z"),
    ]
    saved = reviews.gh_json, reviews.gh_pages
    reviews.gh_json, reviews.gh_pages = lambda _: post, lambda _: timeline
    try:
        events = reviews.request_events("o/r", "9", "me", "review_requested")
    finally:
        reviews.gh_json, reviews.gh_pages = saved
    assert [(e["kind"], e["text"]) for e in events] == [
        ("opened", "@me can you review?"),
        ("requested", "review requested"),
    ]
    assert all(reviews.is_directed(e) for e in events)


def test_full_comments_keep_their_text_and_differ_within_one_second():
    at = "2026-12-28T09:00:00Z"
    long = "context " * 40 + "@me please confirm"
    items = [
        {"user": {"login": "ann"}, "body": long, "created_at": at, "html_url": f"u#{n}"}
        for n in (11, 12)
    ]
    events = reviews.comment_events(items, "9", set(), inline=True, full=True)
    assert events[0]["text"] == long
    assert [reviews.inbox_key("u", e) for e in events] == ["u#11", "u#12"]
    # Tracked reviews keep their event shape, which running watches compare.
    short = reviews.comment_events(items, "9", set(), inline=True)[0]
    assert "link" not in short and len(short["text"]) <= 160


def main() -> int:
    tests = [
        (name, function)
        for name, function in sorted(globals().items())
        if name.startswith("test_") and callable(function)
    ]
    failed = 0
    for name, function in tests:
        try:
            function()
            print(f"PASS  {name}")
        except Exception:
            failed += 1
            print(f"FAIL  {name}")
            traceback.print_exc()
    print(f"\n{len(tests) - failed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
