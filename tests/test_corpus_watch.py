"""End-to-end tests for scripts/corpus-watch."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "corpus-watch"


def _run(*args: str, env_extra: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env.pop("AGENTCTL_SESSION_ID", None)
    env.pop("CLAUDE_CODE_SESSION_ID", None)
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def test_self_test_and_help() -> None:
    r = _run("self-test", "--json")
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout)["ok"] is True

    h = _run("--help")
    assert h.returncode == 0
    assert h.stdout.strip().splitlines()[-1] == "acli: 1 complete"


def test_record_whats_new_post_verb_flags_and_dirs_filter(tmp_path: Path) -> None:
    db = tmp_path / "demo.duckdb"
    env_a = {"AGENTCTL_SESSION_ID": "sess-A", "XDG_STATE_HOME": str(tmp_path / "state")}
    env_b = {"AGENTCTL_SESSION_ID": "sess-B", "XDG_STATE_HOME": str(tmp_path / "state")}

    # Self event and peer event
    r1 = _run("record", "--db", str(db), "--batch-id", "b1", "--rows", "1000", "--annotators", "m1", "--json", env_extra=env_a)
    assert r1.returncode == 0, r1.stderr
    r2 = _run(
        "record",
        "--db",
        str(db),
        "--batch-id",
        "b2",
        "--rows",
        "3000",
        "--annotators",
        "m2",
        "--dir-counts",
        '{"x-y": 2000, "z-w": 1000}',
        "--usd-cost",
        "1.25",
        "--json",
        env_extra=env_b,
    )
    assert r2.returncode == 0, r2.stderr

    # Filtered whats-new should scope top_dirs AND use a filter-specific cursor (not hiding z-w from unfiltered query)
    wf = _run("whats-new", "--db", str(db), "--dirs", "x-y", "--json", env_extra=env_a)
    assert wf.returncode == 0, wf.stderr
    df = json.loads(wf.stdout)
    assert df["total_new_rows"] == 2000
    assert df["top_dirs"] == {"x-y": 2000}

    # Unfiltered query still sees the full 3000-row peer batch (not clobbered by filtered cursor)
    wu = _run("whats-new", "--db", str(db), "--json", env_extra=env_a)
    assert wu.returncode == 0, wu.stderr
    du = json.loads(wu.stdout)
    assert du["total_new_rows"] == 3000
    assert du["top_dirs"] == {"x-y": 2000, "z-w": 1000}

    # Second unfiltered query sees 0
    wu2 = _run("whats-new", "--db", str(db), "--json", env_extra=env_a)
    assert wu2.returncode == 0
    assert json.loads(wu2.stdout)["total_new_rows"] == 0


def test_unattributed_sessions_do_not_false_exclude(tmp_path: Path) -> None:
    db = tmp_path / "anon.duckdb"
    env = {"XDG_STATE_HOME": str(tmp_path / "state")}
    r = _run("record", "--db", str(db), "--batch-id", "b0", "--rows", "500", env_extra=env)
    assert r.returncode == 0, r.stderr
    w = _run("whats-new", "--db", str(db), "--json", env_extra=env)
    assert w.returncode == 0, w.stderr
    assert json.loads(w.stdout)["total_new_rows"] == 500


def test_watch_timeout_clamps_poll_and_fires_on_min_rows(tmp_path: Path) -> None:
    db = tmp_path / "w.duckdb"
    env_a = {"AGENTCTL_SESSION_ID": "sess-A", "XDG_STATE_HOME": str(tmp_path / "state")}
    env_b = {"AGENTCTL_SESSION_ID": "sess-B", "XDG_STATE_HOME": str(tmp_path / "state")}

    # Poll=5m with timeout=0.2s must NOT sleep 5 minutes
    t0 = time.monotonic()
    r = _run(
        "watch",
        "--db",
        str(db),
        "--min-rows",
        "100",
        "--min-interval",
        "0s",
        "--poll",
        "5m",
        "--timeout",
        "0.2s",
        "--json",
        env_extra=env_a,
    )
    dt = time.monotonic() - t0
    assert r.returncode == 0 and dt < 3.0, (r.returncode, dt, r.stderr)
    assert json.loads(r.stdout)["trigger"] == "timeout"

    # Now add 150 rows from sess-B and watch should fire immediately with trigger=min_rows
    assert _run("record", "--db", str(db), "--batch-id", "b1", "--rows", "150", env_extra=env_b).returncode == 0
    r2 = _run(
        "watch",
        "--db",
        str(db),
        "--min-rows",
        "100",
        "--min-interval",
        "0s",
        "--poll",
        "0.1s",
        "--timeout",
        "2s",
        "--json",
        env_extra=env_a,
    )
    assert r2.returncode == 0, r2.stderr
    d2 = json.loads(r2.stdout)
    assert d2["trigger"] == "min_rows" and d2["total_new_rows"] == 150


def test_invalid_inputs_exit_usage(tmp_path: Path) -> None:
    db = tmp_path / "bad.duckdb"
    assert _run("record", "--db", str(db), "--batch-id", "x", "--rows", "0").returncode == 2
    assert _run("record", "--db", str(db), "--batch-id", "x", "--rows", "10", "--usd-cost", "nan").returncode == 2
    assert _run("record", "--db", str(db), "--batch-id", "x", "--rows", "10", "--dir-counts", "[1,2]").returncode == 2
    assert _run("watch", "--db", str(db), "--min-rows", "0").returncode == 2
    assert _run("watch", "--db", str(db), "--poll", "0s").returncode == 2
