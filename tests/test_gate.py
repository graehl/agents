from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

AGENTS_ROOT = Path(__file__).resolve().parent.parent
GATE = AGENTS_ROOT / "scripts" / "gate"


def _run_gate(
    *args: str, env_extra: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env["AGENTCTL_SESSION_ID"] = "test-gate"
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        [sys.executable, str(GATE), *args],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def _init_repo_with_remote(tmp_path: Path) -> tuple[Path, Path]:
    bare = tmp_path / "origin.git"
    work = tmp_path / "work"
    subprocess.run(
        ["git", "init", "--bare", "-b", "master", str(bare)],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "clone", str(bare), str(work)], check=True, capture_output=True
    )
    _git(work, "config", "user.name", "Test User")
    _git(work, "config", "user.email", "test@example.com")
    (work / "README.md").write_text("hello\n")
    _git(work, "add", "README.md")
    _git(work, "commit", "-m", "Initial commit")
    _git(work, "push", "-u", "origin", "master")
    return work, bare


def test_help_advertises_acli_commentary() -> None:
    proc = _run_gate("--help")
    assert proc.returncode == 0
    last = [line for line in proc.stdout.splitlines() if line.strip()][-1]
    assert last == "acli: 1 +commentary"


def test_push_dry_run_and_execute_with_commentary(tmp_path: Path) -> None:
    work, bare = _init_repo_with_remote(tmp_path)
    (work / "README.md").write_text("hello world\n")
    _git(work, "add", "README.md")
    _git(work, "commit", "-m", "Update README")

    dry = _run_gate("push", "--repo", str(work), "--dry-run")
    assert dry.returncode == 0
    assert "# acli: 1 +commentary" in dry.stderr
    rec = json.loads(dry.stdout)
    assert rec["status"] == "dry-run"
    assert rec["ahead"] == 1
    assert rec["behind"] == 0
    assert "_acli" in rec
    md = rec["_acli"]["commentary"][0]["text"]
    assert "`[no-attrib]` OK" in md
    assert "`git -C" in md

    # Missing --auth blocks execution.
    no_auth = _run_gate("push", "--repo", str(work))
    assert no_auth.returncode == 3
    rec_no_auth = json.loads(no_auth.stdout)
    assert rec_no_auth["status"] == "blocked"

    # With --auth, pushes cleanly.
    pushed = _run_gate(
        "push", "--repo", str(work), "--auth", "user asked to push README"
    )
    assert pushed.returncode == 0
    rec_pushed = json.loads(pushed.stdout)
    assert rec_pushed["status"] == "pushed"
    assert rec_pushed["execution"]["returncode"] == 0
    assert _git(bare, "rev-parse", "master") == _git(work, "rev-parse", "HEAD")


def test_push_blocks_co_authored_by(tmp_path: Path) -> None:
    work, _ = _init_repo_with_remote(tmp_path)
    (work / "bad.txt").write_text("oops\n")
    _git(work, "add", "bad.txt")
    _git(work, "commit", "-m", "Bad commit\n\nCo-Authored-By: Bot <bot@example.com>")

    proc = _run_gate(
        "push", "--repo", str(work), "--auth", "user asked to push", "--no-commentary"
    )
    assert proc.returncode == 3
    rec = json.loads(proc.stdout)
    assert rec["status"] == "blocked"
    assert "_acli" not in rec
    assert len(rec["attrib_hits"]) == 1


def test_push_blocks_force_without_policy_quote(tmp_path: Path) -> None:
    work, _ = _init_repo_with_remote(tmp_path)
    proc = _run_gate(
        "push", "--repo", str(work), "--force", "--auth", "user approved force"
    )
    assert proc.returncode == 3
    rec = json.loads(proc.stdout)
    assert any(c["tag"] == "force-policy" and not c["ok"] for c in rec["checks"])


def test_run_checks_and_text_mode(tmp_path: Path) -> None:
    marker = tmp_path / "done.txt"

    blocked = _run_gate(
        "run",
        "--action",
        "Write marker",
        "--why",
        "prototype test",
        "--auth",
        "user test",
        "--check-cmd",
        "must-fail=false",
        "--",
        sys.executable,
        "-c",
        f"from pathlib import Path; Path({str(marker)!r}).write_text('ok')",
    )
    assert blocked.returncode == 3
    assert not marker.exists()

    ok = _run_gate(
        "run",
        "--text",
        "--action",
        "Write marker",
        "--why",
        "prototype test",
        "--auth",
        "user test",
        "--check",
        "scope=one tmp file",
        "--check-cmd",
        "must-pass=true",
        "--",
        sys.executable,
        "-c",
        f"from pathlib import Path; Path({str(marker)!r}).write_text('ok')",
    )
    assert ok.returncode == 0
    assert marker.read_text() == "ok"
    assert "**Gate record (Write marker) — EXECUTED**" in ok.stdout
    assert "`[must-pass]` OK" in ok.stdout
