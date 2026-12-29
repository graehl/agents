#!/usr/bin/env python3
"""End-to-end tests for scripts/commit-msg-lint."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "commit-msg-lint"


class Workspace:
    def __init__(self):
        self.root = Path(tempfile.mkdtemp(prefix="commit-msg-lint-test-"))

    def cleanup(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def run(self, input_text: str | None = None) -> subprocess.CompletedProcess:
        """None offers no draft (stdin is /dev/null); a string is piped."""
        stdin = {"stdin": subprocess.DEVNULL} if input_text is None else {}
        return subprocess.run(
            [sys.executable, str(SCRIPT)],
            cwd=self.root,
            input=input_text,
            capture_output=True,
            text=True,
            timeout=10,
            **stdin,
        )

    def run_range(self, revisions: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(SCRIPT), revisions],
            cwd=self.root,
            capture_output=True,
            text=True,
            timeout=10,
        )

    def git(self, *args: str) -> subprocess.CompletedProcess:
        env = {
            **os.environ,
            "GIT_AUTHOR_NAME": "Tester",
            "GIT_AUTHOR_EMAIL": "tester@example.com",
            "GIT_COMMITTER_NAME": "Tester",
            "GIT_COMMITTER_EMAIL": "tester@example.com",
        }
        return subprocess.run(
            ["git", *args],
            cwd=self.root,
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
        )


def _assert(cond, msg="assertion failed"):
    if not cond:
        raise AssertionError(msg)


def test_stdin_message_is_linted():
    ws = Workspace()
    try:
        res = ws.run("short subject\n")
        _assert(res.returncode == 0, res.stderr)
        _assert(res.stdout == "short subject\n", "stdin message was not echoed")
    finally:
        ws.cleanup()


def test_long_subject_warns_without_relaxing_attribution_ban():
    ws = Workspace()
    try:
        message = "A" * 70 + "\n"
        res = ws.run(message)
        _assert(res.returncode == 0, res.stderr)
        _assert(res.stdout == message, "advisory changed the message")
        _assert("aim for <=65" in res.stderr, res.stderr)
        res = ws.run(message + "\nCo-Authored-By: Example\n")
        _assert(res.returncode == 1, "attribution must still fail")
        _assert("AI attribution disallowed" in res.stderr, res.stderr)
    finally:
        ws.cleanup()


def test_ai_attribution_is_rejected_in_drafts_and_ranges():
    ws = Workspace()
    try:
        _assert(ws.git("init").returncode == 0)
        credit = "plain subject\n\nContributing-model: opus-5.6\n"
        extract = "extract\n\nGenerated with marker-pdf 1.2\n"
        for clean in (credit, extract):
            _assert(ws.run(clean).returncode == 0, clean)
            ws.git("commit", "--allow-empty", "-m", clean)
        res = ws.run_range("HEAD~1..HEAD")
        _assert(res.returncode == 0, res.stderr)
        for marked in (
            "tidy the parser ✨\n",
            "🤖 tidy\n",
            "tidy\n\nGenerated with [X](https://x.invalid)\n",
            "tidy\n\nCo-Authored-By: X <x@example.invalid>\n",
        ):
            _assert(ws.run(marked).returncode == 1, marked)
            _assert(ws.git("commit", "--allow-empty", "-m", marked).returncode == 0)
            res = ws.run_range("HEAD~1..HEAD")
            _assert(res.returncode == 1, marked)
            sha = ws.git("rev-parse", "HEAD").stdout.strip()
            _assert(sha in res.stderr, res.stderr)
        for author, code in (
            ("Helper <noreply@vendor.invalid>", 1),
            ("helper[bot] <1+helper@users.noreply.github.com>", 1),
            ("Ann <1+ann@users.noreply.github.com>", 0),
        ):
            made = ws.git("commit", "--allow-empty", "-m", "tidy", "--author", author)
            _assert(made.returncode == 0, made.stderr)
            _assert(ws.run_range("HEAD~1..HEAD").returncode == code, author)
        _assert(ws.run_range("no-such-ref..HEAD").returncode == 2)
    finally:
        ws.cleanup()


def test_literal_newline_in_body_is_rejected():
    ws = Workspace()
    try:
        res = ws.run("short subject\n\nbody\\ntrailer\n")
        _assert(res.returncode == 1, "literal body escape should fail")
        _assert("line 3: literal '\\n'" in res.stderr, res.stderr)
    finally:
        ws.cleanup()


def test_wrappable_long_body_is_rejected():
    ws = Workspace()
    try:
        body = "word " * 20
        res = ws.run(f"short subject\n\n{body}\n")
        _assert(res.returncode == 1, "overlong prose should fail")
        _assert("line 3:" in res.stderr and "> 71 cols" in res.stderr, res.stderr)
    finally:
        ws.cleanup()


def test_no_stdin_lints_head_message():
    ws = Workspace()
    try:
        _assert(ws.git("init").returncode == 0)
        (ws.root / "tracked.txt").write_text("content\n")
        _assert(ws.git("add", "tracked.txt").returncode == 0)
        _assert(ws.git("commit", "-m", "short subject").returncode == 0)
        res = ws.run()
        _assert(res.returncode == 0, res.stderr)
        _assert(res.stdout == "short subject\n\n", "HEAD message was not echoed")
    finally:
        ws.cleanup()


def test_empty_piped_draft_never_substitutes_head():
    # `git commit -F <(commit-msg-fmt ... | commit-msg-lint)`: when the
    # formatter fails, lint sees an empty pipe. Echoing HEAD's message then
    # committed the new change under the previous commit's message.
    ws = Workspace()
    try:
        _assert(ws.git("init").returncode == 0)
        (ws.root / "tracked.txt").write_text("content\n")
        _assert(ws.git("add", "tracked.txt").returncode == 0)
        _assert(ws.git("commit", "-m", "previous subject").returncode == 0)
        res = ws.run("")
        _assert(res.returncode == 2, res.stderr)
        _assert(res.stdout == "", "HEAD message must not be echoed")
        _assert("empty draft on stdin" in res.stderr, res.stderr)
    finally:
        ws.cleanup()


def test_no_stdin_without_head_exits_2():
    ws = Workspace()
    try:
        res = ws.run()
        _assert(res.returncode == 2, "missing HEAD should exit 2")
        _assert("empty input and no HEAD" in res.stderr, res.stderr)
    finally:
        ws.cleanup()


def _collect_tests():
    return [
        (name, fn)
        for name, fn in sorted(globals().items())
        if name.startswith("test_") and callable(fn)
    ]


def main() -> int:
    failed = 0
    for name, fn in _collect_tests():
        try:
            fn()
            print(f"PASS  {name}")
        except Exception as exc:
            failed += 1
            print(f"FAIL  {name}: {exc}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
