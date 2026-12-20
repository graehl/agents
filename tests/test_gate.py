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
    env.pop("ACLI_QUIET", None)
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
    for argv in (("--help",), ("push", "--help"), ("run", "--help")):
        proc = _run_gate(*argv)
        assert proc.returncode == 0
        last = [line for line in proc.stdout.splitlines() if line.strip()][-1]
        assert last == "acli: 1 +commentary"


def test_push_dry_run_and_execute_with_commentary(tmp_path: Path) -> None:
    work, bare = _init_repo_with_remote(tmp_path)
    (work / "README.md").write_text("hello world\n")
    _git(work, "add", "README.md")
    _git(work, "commit", "-m", "Update README\n\nContributing-model: 4-neon-high")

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
    assert "`[auth]` PENDING" in md

    # Missing --auth blocks execution.
    no_auth = _run_gate("push", "--repo", str(work))
    assert no_auth.returncode == 3
    assert json.loads(no_auth.stdout)["status"] == "blocked"

    # Rationale mentioning Co-Authored-By does NOT false-block the push.
    pushed = _run_gate(
        "push",
        "--repo",
        str(work),
        "--why",
        "push after stripping Co-Authored-By",
        "--auth",
        "user asked to strip Co-Authored-By and push",
    )
    assert pushed.returncode == 0
    rec_pushed = json.loads(pushed.stdout)
    assert rec_pushed["status"] == "pushed"
    assert rec_pushed["execution"]["returncode"] == 0
    assert _git(bare, "rev-parse", "master") == _git(work, "rev-parse", "HEAD")


def test_push_blocks_co_authored_by_and_banners(tmp_path: Path) -> None:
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
    assert not any("flow:" in r for r in rec["attrib_hits"][0]["reasons"])


def test_force_push_never_overwrites_an_unseen_peer_commit(tmp_path: Path) -> None:
    work, bare = _init_repo_with_remote(tmp_path)
    peer = tmp_path / "peer"
    subprocess.run(
        ["git", "clone", str(bare), str(peer)], check=True, capture_output=True
    )
    _git(peer, "config", "user.name", "Peer")
    _git(peer, "config", "user.email", "peer@example.com")
    _git(peer, "commit", "--allow-empty", "-m", "Peer commit")
    _git(peer, "push", "origin", "master")
    peer_sha = _git(peer, "rev-parse", "HEAD")
    _git(work, "commit", "--amend", "-m", "Rewritten")

    force = ("push", "--repo", str(work), "--auth", "go", "--force")
    force += ("--policy-quote", "user approved rewrite")
    first = _run_gate(*force)
    assert first.returncode == 3
    assert not next(
        c for c in json.loads(first.stdout)["checks"] if c["tag"] == "lease"
    )["ok"]
    # The fetch above advanced the tracking ref; the retry must still refuse.
    assert _run_gate(*force).returncode != 0
    assert _git(bare, "rev-parse", "master") == peer_sha

    wrong = _run_gate(*force, "--expected-remote-sha", "0" * 12)
    assert wrong.returncode == 3
    named = _run_gate(*force, "--expected-remote-sha", peer_sha[:12])
    assert named.returncode == 0, named.stderr
    assert _git(bare, "rev-parse", "master") == _git(work, "rev-parse", "HEAD")


def test_expected_sha_without_force_is_a_usage_error(tmp_path: Path) -> None:
    work, _ = _init_repo_with_remote(tmp_path)
    proc = _run_gate(
        "push", "--repo", str(work), "--auth", "go", "--expected-remote-sha", "abcd"
    )
    assert proc.returncode == 2


def test_record_names_the_push_url(tmp_path: Path) -> None:
    work, _ = _init_repo_with_remote(tmp_path)
    _git(work, "remote", "set-url", "--push", "origin", "/elsewhere/push.git")
    proc = _run_gate("push", "--repo", str(work), "--dry-run")
    assert json.loads(proc.stdout)["remote_url"] == "/elsewhere/push.git"


def test_record_keeps_a_push_url_containing_a_space(tmp_path: Path) -> None:
    work, _ = _init_repo_with_remote(tmp_path)
    _git(work, "remote", "set-url", "--push", "origin", "/else where/push.git")
    proc = _run_gate("push", "--repo", str(work), "--dry-run")
    assert json.loads(proc.stdout)["remote_url"] == "/else where/push.git"


def test_run_splits_after_leading_global_flags() -> None:
    proc = _run_gate(
        "--acli-quiet", "run", "--action", "a", "--why", "w", "--dry-run", "--", "true"
    )
    assert proc.returncode == 0, proc.stderr


def test_push_rejects_deletion_plus_and_option_injection(tmp_path: Path) -> None:
    work, _ = _init_repo_with_remote(tmp_path)
    for bad_refspec in (":master", "+HEAD:master", "--no-verify"):
        proc = _run_gate(
            "push", "--repo", str(work), "--refspec", bad_refspec, "--auth", "test"
        )
        assert proc.returncode == 2

    # Force push without --policy-quote blocks.
    proc = _run_gate(
        "push", "--repo", str(work), "--force", "--auth", "user approved force"
    )
    assert proc.returncode == 3
    rec = json.loads(proc.stdout)
    assert any(c["tag"] == "force-policy" and not c["ok"] for c in rec["checks"])


def test_push_redacts_credentialed_remote_url(tmp_path: Path) -> None:
    work, _ = _init_repo_with_remote(tmp_path)
    _git(
        work,
        "remote",
        "set-url",
        "origin",
        "https://alice:s3cr3t@example.com/org/repo.git",
    )
    proc = _run_gate("push", "--repo", str(work), "--no-fetch", "--dry-run")
    assert proc.returncode == 0
    assert "s3cr3t" not in proc.stdout
    assert "alice" not in proc.stdout
    rec = json.loads(proc.stdout)
    assert rec["remote_url"] == "https://example.com/org/repo.git"


def test_run_requires_separator_handles_missing_bin_and_text(tmp_path: Path) -> None:
    marker = tmp_path / "done.txt"

    # Missing `--` fails usage instead of swallowing trailing --dry-run.
    no_sep = _run_gate(
        "run",
        "--action",
        "Write marker",
        "--why",
        "test",
        "--auth",
        "test",
        "true",
        "--dry-run",
    )
    assert no_sep.returncode == 2

    # Missing binary in --check-cmd produces clean BLOCK (not traceback).
    missing_chk = _run_gate(
        "run",
        "--action",
        "Write marker",
        "--why",
        "test",
        "--auth",
        "test",
        "--check-cmd",
        "bin=nonexistent_binary_xyz_12345",
        "--",
        "true",
    )
    assert missing_chk.returncode == 3
    assert "Traceback" not in missing_chk.stderr
    assert json.loads(missing_chk.stdout)["status"] == "blocked"

    # Failing gated command exits 1 with stderr JSON error envelope.
    fail_cmd = _run_gate(
        "run",
        "--action",
        "Run failing command",
        "--why",
        "test",
        "--auth",
        "test",
        "--",
        "false",
    )
    assert fail_cmd.returncode == 1
    assert json.loads(fail_cmd.stdout)["status"] == "failed"
    err_lines = [ln for ln in fail_cmd.stderr.splitlines() if ln.startswith("{")]
    assert len(err_lines) == 1
    assert json.loads(err_lines[0])["error"]

    # Clean --text run writes marker and renders Markdown directly.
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


def test_conflicting_format_flags_rejected(tmp_path: Path) -> None:
    work, _ = _init_repo_with_remote(tmp_path)
    proc = _run_gate(
        "push", "--repo", str(work), "--no-fetch", "--dry-run", "--pretty", "--json"
    )
    assert proc.returncode == 2
