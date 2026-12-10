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


def test_nonfinite_and_bool_json_values_are_skipped_safely(tmp_path: Path) -> None:
    db = tmp_path / "dirty.duckdb"
    evp = tmp_path / "dirty.events.jsonl"
    cpath = tmp_path / "cursor.json"
    env_a = {"AGENTCTL_SESSION_ID": "sess-A", "XDG_STATE_HOME": str(tmp_path / "state")}

    # Corrupt cursor with NaN/Infinity/bool offsets should not crash
    cpath.write_text(
        '{"offsets": {"k1": Infinity, "k2": NaN, "k3": true}, "watch_last_fire_ts": true}\n',
        encoding="utf-8",
    )
    # Sidecar with NaN/Infinity/bool rows_added, dir_counts, batch_id, and ts alongside a valid event
    evp.write_text(
        '{"rows_added": NaN, "producer_session": "sess-B"}\n'
        '{"rows_added": Infinity, "producer_session": "sess-B"}\n'
        '{"rows_added": true, "producer_session": "sess-B", "dir_counts": {"a-b": true, "c-d": NaN}}\n'
        '{"rows_added": 250, "producer_session": "sess-B", "batch_id": NaN, "ts": Infinity, "usd_cost": true, "dir_counts": {"a-b": 250, "c-d": Infinity}}\n',
        encoding="utf-8",
    )
    r = _run("whats-new", "--db", str(db), "--cursor", str(cpath), "--json", env_extra=env_a)
    assert r.returncode == 0, r.stderr
    doc = json.loads(r.stdout)
    assert doc["total_new_rows"] == 250
    assert doc["n_batches"] == 1
    assert doc["usd_cost"] == 0.0
    assert doc["top_dirs"] == {"a-b": 250}
    assert doc["batches"][0]["batch_id"] == "nan"

    # Non-UTF-8 corrupt cursor resets cleanly with a warning instead of crashing
    cpath.write_bytes(b"\xff\xfe\x00\x80")
    r_bin = _run("whats-new", "--db", str(db), "--cursor", str(cpath), "--json", env_extra=env_a)
    assert r_bin.returncode == 0, r_bin.stderr
    assert json.loads(r_bin.stdout)["total_new_rows"] == 250


def test_duplicate_db_args_do_not_double_count(tmp_path: Path) -> None:
    db = tmp_path / "dup.duckdb"
    evp = tmp_path / "dup.events.jsonl"
    env_a = {"AGENTCTL_SESSION_ID": "sess-A", "XDG_STATE_HOME": str(tmp_path / "state")}
    env_b = {"AGENTCTL_SESSION_ID": "sess-B", "XDG_STATE_HOME": str(tmp_path / "state")}

    assert _run("record", "--db", str(db), "--batch-id", "b1", "--rows", "100", env_extra=env_b).returncode == 0
    r = _run(
        "whats-new",
        "--db",
        str(db),
        "--db",
        str(evp),
        "--db",
        str(db),
        "--json",
        env_extra=env_a,
    )
    assert r.returncode == 0, r.stderr
    doc = json.loads(r.stdout)
    assert doc["total_new_rows"] == 100
    assert doc["n_batches"] == 1


def test_include_self_uses_distinct_cursor(tmp_path: Path) -> None:
    db = tmp_path / "selfcur.duckdb"
    env_a = {"AGENTCTL_SESSION_ID": "sess-A", "XDG_STATE_HOME": str(tmp_path / "state")}

    assert _run("record", "--db", str(db), "--batch-id", "s1", "--rows", "400", env_extra=env_a).returncode == 0
    # Default query (exclude self) sees 0 and advances the default cursor
    r1 = _run("whats-new", "--db", str(db), "--json", env_extra=env_a)
    assert r1.returncode == 0, r1.stderr
    assert json.loads(r1.stdout)["total_new_rows"] == 0

    # --include-self uses a separate cursor so sess-A's own event is still visible
    r2 = _run("whats-new", "--db", str(db), "--include-self", "--json", env_extra=env_a)
    assert r2.returncode == 0, r2.stderr
    assert json.loads(r2.stdout)["total_new_rows"] == 400


def test_watch_from_end_stops_at_last_newline(tmp_path: Path) -> None:
    db = tmp_path / "partial.duckdb"
    evp = tmp_path / "partial.events.jsonl"
    env_a = {"AGENTCTL_SESSION_ID": "sess-A", "XDG_STATE_HOME": str(tmp_path / "state")}
    env_b = {"AGENTCTL_SESSION_ID": "sess-B", "XDG_STATE_HOME": str(tmp_path / "state")}

    assert _run("record", "--db", str(db), "--batch-id", "old", "--rows", "100", env_extra=env_b).returncode == 0
    # Append an incomplete line without trailing newline
    with evp.open("ab") as fh:
        fh.write(b'{"batch_id":"inflight","rows_added":300')

    # watch --from-end should anchor at the end of 'old', not past the partial line
    r1 = _run(
        "watch",
        "--db",
        str(db),
        "--from-end",
        "--min-rows",
        "100",
        "--min-interval",
        "0s",
        "--poll",
        "0.05s",
        "--timeout",
        "0.15s",
        "--json",
        env_extra=env_a,
    )
    assert r1.returncode == 0, r1.stderr
    assert json.loads(r1.stdout)["total_new_rows"] == 0

    # Complete the partial line; next whats-new must recover the full 300-row event
    with evp.open("ab") as fh:
        fh.write(b',"producer_session":"sess-B","annotators":["m"],"db":"x"}\n')
    r2 = _run("whats-new", "--db", str(db), "--json", env_extra=env_a)
    assert r2.returncode == 0, r2.stderr
    assert json.loads(r2.stdout)["total_new_rows"] == 300
