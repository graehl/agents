"""Integration and edge-case tests for session_index and scripts/sessions."""

from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from session_index.indexer import compact_index, sync_index
from session_index.query import (
    describe_schema,
    list_sessions,
    read_session,
    run_sql,
    search_events,
    session_tree,
)
from session_index.storage_paths import resolve_index_paths


def _write_jsonl(
    path: Path, records: list[dict], *, trailing_partial: str = ""
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec) + "\n")
        if trailing_partial:
            fh.write(trailing_partial)


def _create_fake_ya_db(
    db_path: Path, *, codex_path: Path, broken_schema: bool = False
) -> None:
    conn = sqlite3.connect(db_path)
    if broken_schema:
        conn.execute("CREATE TABLE unrelated (id INTEGER PRIMARY KEY)")
        conn.commit()
        conn.close()
        return
    conn.executescript(
        """
        CREATE TABLE session_identities (
            session_id TEXT PRIMARY KEY,
            provider TEXT NOT NULL,
            project_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            native_family TEXT,
            native_scope TEXT,
            native_id TEXT
        );
        CREATE TABLE session_metadata (
            session_id TEXT PRIMARY KEY,
            provider TEXT,
            is_archived INTEGER,
            is_starred INTEGER,
            custom_title TEXT,
            parent_session_id TEXT,
            parent_session_kind TEXT,
            forked_from_session_id TEXT
        );
        CREATE TABLE session_catalog (
            family TEXT NOT NULL,
            native_id TEXT NOT NULL,
            project_path TEXT NOT NULL,
            project_name TEXT,
            provider TEXT,
            title TEXT,
            created_at TEXT,
            updated_at TEXT NOT NULL,
            location_kind TEXT NOT NULL,
            location_path TEXT,
            deleted INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE session_relationship_edges (
            type TEXT NOT NULL,
            source TEXT NOT NULL,
            target TEXT NOT NULL,
            active INTEGER NOT NULL DEFAULT 1
        );
        """
    )
    conn.execute(
        "INSERT INTO session_identities VALUES (?,?,?,?,?,?,?)",
        (
            "ya-uuid-codex-1",
            "codex",
            "p1",
            "2026-12-01T10:00:00Z",
            "codex",
            "s",
            "codex-s1",
        ),
    )
    conn.execute(
        "INSERT INTO session_metadata VALUES (?,?,?,?,?,?,?,?)",
        (
            "ya-uuid-codex-1",
            "codex",
            0,
            1,
            "Custom Codex Title",
            None,
            None,
            "ya-uuid-parent",
        ),
    )
    conn.execute(
        "INSERT INTO session_catalog VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (
            "codex",
            "codex-s1",
            "/work/alpha",
            "alpha",
            "codex",
            "Codex raw title",
            "2026-12-01T10:00:00Z",
            "2026-12-01T10:05:00Z",
            "file",
            str(codex_path),
            0,
        ),
    )
    # Catalog-only session for a provider without a native parser (grok)
    conn.execute(
        "INSERT INTO session_catalog VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (
            "grok",
            "grok-42",
            "/work/beta",
            "beta",
            "grok",
            "Grok exploratory session",
            "2026-12-02T09:00:00Z",
            "2026-12-02T09:30:00Z",
            "file",
            "/tmp/grok-42.json",
            0,
        ),
    )
    conn.execute(
        "INSERT INTO session_relationship_edges VALUES (?,?,?,?)",
        ("fork", "ya-uuid-parent", "ya-uuid-codex-1", 1),
    )
    conn.commit()
    conn.close()


def test_end_to_end_multi_harness_incremental_and_compaction(tmp_path: Path) -> None:
    claude_dir = tmp_path / "claude"
    codex_dir = tmp_path / "codex"
    agy_dir = tmp_path / "agy"
    index_dir = tmp_path / "index"
    ya_db = tmp_path / "discovery.sqlite"

    claude_file = claude_dir / "-work-alpha" / "claude-s1.jsonl"
    _write_jsonl(
        claude_file,
        [
            {
                "type": "user",
                "uuid": "u1",
                "parentUuid": None,
                "cwd": "/work/alpha",
                "timestamp": "2026-12-01T12:00:00Z",
                "message": {
                    "role": "user",
                    "content": "Investigate duckdb parquet latency",
                },
            },
            {
                "type": "assistant",
                "uuid": "a1",
                "parentUuid": "u1",
                "timestamp": "2026-12-01T12:00:05Z",
                "message": {
                    "model": "claude-opus-5-5",
                    "role": "assistant",
                    "content": [
                        {"type": "thinking", "thinking": "Check manifest first"},
                        {
                            "type": "tool_use",
                            "id": "t1",
                            "name": "Bash",
                            "input": {"cmd": "ls"},
                        },
                    ],
                },
            },
            {
                "type": "user",
                "uuid": "u2",
                "parentUuid": "a1",
                "timestamp": "2026-12-01T12:00:06Z",
                "message": {
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": "t1",
                            "content": "manifest.sqlite\nparquet",
                            "is_error": False,
                        }
                    ],
                },
            },
        ],
        trailing_partial='{"type": "assistant", "partial',
    )

    codex_file = codex_dir / "2026" / "12" / "01" / "rollout-codex-s1.jsonl"
    _write_jsonl(
        codex_file,
        [
            {
                "type": "session_meta",
                "timestamp": "2026-12-01T10:00:00Z",
                "payload": {"id": "codex-s1", "cwd": "/work/alpha"},
            },
            {
                "type": "turn_context",
                "timestamp": "2026-12-01T10:00:01Z",
                "payload": {"model": "gpt-6.2-astra", "cwd": "/work/alpha"},
            },
            {
                "type": "response_item",
                "timestamp": "2026-12-01T10:00:02Z",
                "payload": {
                    "type": "message",
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": "Fix the sparse tensor kernel"}
                    ],
                },
            },
            {
                "type": "response_item",
                "timestamp": "2026-12-01T10:00:04Z",
                "payload": {
                    "type": "custom_tool_call",
                    "call_id": "c1",
                    "name": "exec",
                    "input": "pytest -q",
                },
            },
            {
                "type": "response_item",
                "timestamp": "2026-12-01T10:00:05Z",
                "payload": {
                    "type": "custom_tool_call_output",
                    "call_id": "c1",
                    "output": "Command exited with code 1\nAssertionError",
                },
            },
        ],
    )

    agy_file = (
        agy_dir / "agy-conv-1" / ".system_generated" / "logs" / "transcript.jsonl"
    )
    _write_jsonl(
        agy_file,
        [
            {
                "type": "USER_INPUT",
                "created_at": "2026-12-02T08:00:00Z",
                "content": "<USER_REQUEST>\nBenchmark parquet compression\n</USER_REQUEST>",
            },
            {
                "type": "PLANNER_RESPONSE",
                "created_at": "2026-12-02T08:00:03Z",
                "model": "gemini-4-neon-medium",
                "thinking": "Use ZSTD",
                "content": "ZSTD compresses JSONL by roughly 8x.",
            },
        ],
    )

    _create_fake_ya_db(ya_db, codex_path=codex_file)
    paths = resolve_index_paths(index_dir, ya_discovery_db=ya_db)

    rep1 = sync_index(
        paths,
        force=True,
        claude_dir=claude_dir,
        codex_dir=codex_dir,
        antigravity_dir=agy_dir,
        max_workers=1,
    )
    assert rep1.files_updated == 3
    assert rep1.events_added == 10
    assert not rep1.warnings

    # List includes all 3 parsed sessions + 1 YA catalog-only grok session (no duplicate Codex row).
    sessions, _ = list_sessions(paths, no_sync=True)
    assert len(sessions) == 4
    harnesses = {s["harness"] for s in sessions}
    assert harnesses == {"claude", "codex", "antigravity", "grok"}
    codex_row = next(s for s in sessions if s["harness"] == "codex")
    assert codex_row["session_id"] == "codex-s1"
    assert codex_row["title"] == "Custom Codex Title"
    assert codex_row["ya_session_id"] == "ya-uuid-codex-1"

    # Search finds events across harnesses & flags Codex non-zero exit as error.
    hits, _ = search_events(paths, "AssertionError", no_sync=True)
    assert len(hits) == 1
    assert hits[0]["is_error"] is True
    assert hits[0]["harness"] == "codex"
    # Two-phase smart-case: all-lowercase is case-insensitive; uppercase prioritizes exact case
    # and backfills folded matches (exact_case=False); sensitive rejects folded matches.
    assert len(search_events(paths, "assertionerror", no_sync=True)[0]) == 1
    folded_hits, _ = search_events(paths, "ASSERTIONERROR", no_sync=True)
    assert len(folded_hits) == 1
    assert folded_hits[0]["exact_case"] is False
    exact_hits, _ = search_events(paths, "AssertionError", no_sync=True)
    assert len(exact_hits) == 1
    assert exact_hits[0]["exact_case"] is True
    assert (
        len(
            search_events(paths, "ASSERTIONERROR", case_mode="sensitive", no_sync=True)[
                0
            ]
        )
        == 0
    )
    assert (
        len(
            search_events(paths, "assertionerror", case_mode="sensitive", no_sync=True)[
                0
            ]
        )
        == 0
    )

    # Literal underscore/percent search does not act as SQL LIKE wildcards.
    no_hits, _ = search_events(paths, "sparse_tensor", no_sync=True)
    assert len(no_hits) == 0

    # Excluding self filters both native session_id and YA UUID, while explicit session_id overrides.
    excl_list, _ = list_sessions(
        paths, exclude_session_ids={"ya-uuid-codex-1"}, no_sync=True
    )
    assert all(s["session_id"] != "codex-s1" for s in excl_list)
    excl_hits, _ = search_events(
        paths, "AssertionError", exclude_session_ids={"codex-s1"}, no_sync=True
    )
    assert len(excl_hits) == 0
    explicit_hits, _ = search_events(
        paths,
        "AssertionError",
        session_id="codex-s1",
        exclude_session_ids={"codex-s1"},
        no_sync=True,
    )
    assert len(explicit_hits) == 1

    # Read excludes thinking by default and includes it on request.
    ev_no_think, _ = read_session(paths, "agy-conv-1", no_sync=True)
    assert len(ev_no_think) == 2
    ev_with_think, _ = read_session(
        paths, "agy-conv-1", include_thinking=True, full_raw=True, no_sync=True
    )
    assert len(ev_with_think) == 3
    assert "PLANNER_RESPONSE" in ev_with_think[1]["raw_record"]

    # Tree walks YA fork edge whether given YA UUID or native session_id.
    tree_ya, _ = session_tree(paths, "ya-uuid-codex-1", no_sync=True)
    assert any(n["sid"] == "ya-uuid-parent" and n["dir"] == "ancestor" for n in tree_ya)
    tree_native, _ = session_tree(paths, "codex-s1", no_sync=True)
    assert any(
        n["sid"] == "ya-uuid-parent" and n["dir"] == "ancestor" for n in tree_native
    )

    # Append a new complete line to claude_file (completing the trailing partial line too).
    with claude_file.open("rb+") as fh:
        raw = fh.read()
        trimmed = raw[: raw.rfind(b"\n") + 1]
        fh.seek(0)
        fh.truncate()
        fh.write(trimmed)
        fh.write(
            (
                json.dumps(
                    {
                        "type": "assistant",
                        "uuid": "a2",
                        "parentUuid": "u2",
                        "timestamp": "2026-12-01T12:00:10Z",
                        "message": {
                            "model": "claude-opus-5-5",
                            "role": "assistant",
                            "content": "Latency is under 20ms.",
                        },
                    }
                )
                + "\n"
            ).encode("utf-8")
        )

    rep2 = sync_index(
        paths,
        force=True,
        claude_dir=claude_dir,
        codex_dir=codex_dir,
        antigravity_dir=agy_dir,
        max_workers=1,
    )
    assert rep2.files_updated == 1
    assert rep2.events_added == 1

    hits2, _ = search_events(paths, "under 20ms", no_sync=True)
    assert len(hits2) == 1
    assert hits2[0]["seq"] == 5

    # Compact merges deltas into monthly files without losing rows.
    comp = compact_index(paths)
    assert comp.compacted is True
    sql_rows, _ = run_sql(paths, "SELECT count(*) AS n FROM events", no_sync=True)
    assert sql_rows[0]["n"] == 11

    schema_info, _ = describe_schema(paths, no_sync=True)
    assert schema_info["counts"]["event_count"] == 11


def test_ya_schema_drift_warns_without_failing(tmp_path: Path) -> None:
    claude_dir = tmp_path / "claude"
    index_dir = tmp_path / "index"
    ya_db = tmp_path / "broken.sqlite"
    _create_fake_ya_db(ya_db, codex_path=tmp_path / "unused", broken_schema=True)
    _write_jsonl(
        claude_dir / "-proj" / "s1.jsonl",
        [
            {
                "type": "user",
                "timestamp": "2026-12-02T01:00:00Z",
                "cwd": "/proj",
                "message": {"role": "user", "content": "Hello without YA"},
            }
        ],
    )
    paths = resolve_index_paths(index_dir, ya_discovery_db=ya_db)
    rep = sync_index(
        paths,
        force=True,
        claude_dir=claude_dir,
        codex_dir=tmp_path / "empty_codex",
        antigravity_dir=tmp_path / "empty_agy",
        max_workers=1,
    )
    assert rep.events_added == 1
    assert rep.warnings  # schema drift warned, not hard-failed
    rows, _ = search_events(paths, "Hello without YA", no_sync=True)
    assert len(rows) == 1


def test_cli_smoke_help_and_schema(tmp_path: Path) -> None:
    script = Path(__file__).resolve().parent.parent / "scripts" / "sessions"
    proc = subprocess.run(
        [
            sys.executable,
            str(script),
            "--index-dir",
            str(tmp_path / "idx"),
            "--ya-db",
            str(tmp_path / "no-ya.sqlite"),
            "schema",
            "--no-sync",
            "--json",
        ],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout.strip())
    assert "tables" in payload
    assert "events" in payload["tables"]


def test_truncation_dedup_and_sql_guardrails(tmp_path: Path) -> None:
    claude_dir = tmp_path / "claude"
    index_dir = tmp_path / "index"
    f = claude_dir / "-proj" / "s1.jsonl"
    _write_jsonl(
        f,
        [
            {
                "type": "user",
                "timestamp": "2026-12-02T01:00:00Z",
                "cwd": "/proj",
                "message": {"role": "user", "content": "first_version_alpha"},
            },
            {
                "type": "user",
                "timestamp": "2026-12-02T01:01:00Z",
                "cwd": "/proj",
                "message": {"role": "user", "content": "second_message_beta"},
            },
        ],
    )
    paths = resolve_index_paths(index_dir, ya_discovery_db=tmp_path / "none.sqlite")
    sync_index(
        paths,
        force=True,
        claude_dir=claude_dir,
        codex_dir=tmp_path / "c",
        antigravity_dir=tmp_path / "a",
        max_workers=1,
    )
    # Truncate and rewrite with 1 event -> file_gen bumps to 2.
    _write_jsonl(
        f,
        [
            {
                "type": "user",
                "timestamp": "2026-12-02T02:00:00Z",
                "cwd": "/proj",
                "message": {"role": "user", "content": "rewritten_only_one"},
            }
        ],
    )
    sync_index(
        paths,
        force=True,
        claude_dir=claude_dir,
        codex_dir=tmp_path / "c",
        antigravity_dir=tmp_path / "a",
        max_workers=1,
    )
    schema_info, _ = describe_schema(paths, no_sync=True)
    assert schema_info["counts"]["event_count"] == 1
    assert len(search_events(paths, "first_version_alpha", no_sync=True)[0]) == 0
    assert len(search_events(paths, "rewritten_only_one", no_sync=True)[0]) == 1

    # SQL trailing comment and DESCRIBE work; write / multi-statement SQL rejected.
    rows, _ = run_sql(
        paths, "SELECT count(*) AS n FROM events -- trailing comment", no_sync=True
    )
    assert rows[0]["n"] == 1
    desc, _ = run_sql(paths, "DESCRIBE events", no_sync=True)
    assert any(r["column_name"] == "session_id" for r in desc)
    with pytest.raises(ValueError):
        run_sql(paths, "SELECT 1; DROP TABLE events", no_sync=True)
    with pytest.raises(ValueError):
        run_sql(paths, "COPY (SELECT 1) TO '/tmp/evil.csv'", no_sync=True)
    with pytest.raises(ValueError):
        run_sql(
            paths, "EXPLAIN ANALYZE COPY (SELECT 1) TO '/tmp/evil.csv'", no_sync=True
        )
    with pytest.raises(ValueError):
        # Dollar quoting hides the statement break from a regex-level check.
        run_sql(
            paths,
            "SELECT $$ ' $$ ) _q ; COPY (SELECT 1) TO '/tmp/evil.csv' ; SELECT ('",
            no_sync=True,
        )
    assert run_sql(paths, "EXPLAIN SELECT count(*) FROM events", no_sync=True)[0]

    # A cutoff is an instant: 03:30+02:00 is 01:30Z, before the 02:00Z event.
    def found_since(cutoff: str) -> bool:
        return bool(
            search_events(paths, "rewritten_only_one", since=cutoff, no_sync=True)[0]
        )

    assert found_since("2026-12-02T03:30:00+02:00")
    assert not found_since("2026-12-02T02:30:00Z")
    with pytest.raises(ValueError):
        found_since("2026-13-45")


def _claude_user_record(text: str, ts: str = "2026-12-03T01:00:00Z") -> dict:
    return {
        "type": "user",
        "timestamp": ts,
        "cwd": "/proj",
        "message": {"role": "user", "content": text},
    }


def _sync_claude_only(paths, tmp_path: Path, *, force: bool = True) -> None:
    sync_index(
        paths,
        force=force,
        claude_dir=tmp_path / "claude",
        codex_dir=tmp_path / "codex" / "sessions",
        antigravity_dir=tmp_path / "agy",
        max_workers=1,
    )


def test_deleted_transcript_stays_out_after_path_is_reused(tmp_path: Path) -> None:
    transcript = tmp_path / "claude" / "-proj" / "s1.jsonl"
    paths = resolve_index_paths(
        tmp_path / "index", ya_discovery_db=tmp_path / "none.sqlite"
    )
    _write_jsonl(transcript, [_claude_user_record("deleted_incarnation_text")])
    _sync_claude_only(paths, tmp_path)
    assert search_events(paths, "deleted_incarnation_text", no_sync=True)[0]

    transcript.unlink()
    _sync_claude_only(paths, tmp_path)
    assert not search_events(paths, "deleted_incarnation_text", no_sync=True)[0]

    _write_jsonl(transcript, [_claude_user_record("second_incarnation_text")])
    _sync_claude_only(paths, tmp_path)
    assert compact_index(paths).compacted
    assert not search_events(paths, "deleted_incarnation_text", no_sync=True)[0]
    assert search_events(paths, "second_incarnation_text", no_sync=True)[0]
    assert (
        run_sql(paths, "SELECT count(*) AS n FROM events", no_sync=True)[0][0]["n"] == 1
    )


def _raise_export_failed(*_args: object) -> None:
    raise RuntimeError("export failed")


def test_failed_catalog_export_is_published_by_next_sync(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = resolve_index_paths(
        tmp_path / "index", ya_discovery_db=tmp_path / "none.sqlite"
    )
    claude_proj = tmp_path / "claude" / "-proj"
    _write_jsonl(claude_proj / "s1.jsonl", [_claude_user_record("first session")])
    _sync_claude_only(paths, tmp_path)

    _write_jsonl(claude_proj / "s2.jsonl", [_claude_user_record("second session")])
    with monkeypatch.context() as patched:
        patched.setattr(
            "session_index.indexer._export_sessions_and_edges",
            _raise_export_failed,
        )
        with pytest.raises(RuntimeError):
            _sync_claude_only(paths, tmp_path)
    # Owed publication outranks the freshness TTL of the earlier sync.
    _sync_claude_only(paths, tmp_path, force=False)
    listed, _ = list_sessions(paths, no_sync=True)
    assert {s["session_id"] for s in listed} == {"s1", "s2"}

    # A lost export file is owed work too, inside the TTL.
    paths.edges_parquet.unlink()
    _sync_claude_only(paths, tmp_path, force=False)
    assert paths.edges_parquet.is_file()


def test_index_in_another_format_is_rebuilt_despite_fresh_ttl(tmp_path: Path) -> None:
    paths = resolve_index_paths(
        tmp_path / "index", ya_discovery_db=tmp_path / "none.sqlite"
    )
    _write_jsonl(
        tmp_path / "claude" / "-proj" / "s1.jsonl",
        [_claude_user_record("survives_format_change")],
    )
    _sync_claude_only(paths, tmp_path)
    with sqlite3.connect(paths.manifest_db) as manifest:
        manifest.execute("UPDATE meta SET value = '1' WHERE key = 'index_format'")

    rows, warns = search_events(paths, "survives_format_change", no_sync=True)
    assert not rows and any(w.startswith("index_format_mismatch") for w in warns)
    _sync_claude_only(paths, tmp_path, force=False)
    rows, warns = search_events(paths, "survives_format_change", no_sync=True)
    assert len(rows) == 1 and not warns


def test_archived_codex_rollout_is_indexed(tmp_path: Path) -> None:
    paths = resolve_index_paths(
        tmp_path / "index", ya_discovery_db=tmp_path / "none.sqlite"
    )
    _write_jsonl(
        tmp_path / "codex" / "archived_sessions" / "rollout-archived-1.jsonl",
        [
            {
                "type": "session_meta",
                "timestamp": "2026-12-01T10:00:00Z",
                "payload": {"id": "codex-archived-1", "cwd": "/work/alpha"},
            },
            {
                "type": "response_item",
                "timestamp": "2026-12-01T10:00:02Z",
                "payload": {
                    "type": "message",
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": "archived_rollout_text"}
                    ],
                },
            },
        ],
    )
    _sync_claude_only(paths, tmp_path)
    hits, _ = search_events(paths, "archived_rollout_text", no_sync=True)
    assert [h["session_id"] for h in hits] == ["codex-archived-1"]


def test_full_read_withholds_a_record_replaced_since_sync(tmp_path: Path) -> None:
    transcript = tmp_path / "claude" / "-proj" / "s1.jsonl"
    paths = resolve_index_paths(
        tmp_path / "index", ya_discovery_db=tmp_path / "none.sqlite"
    )
    _write_jsonl(transcript, [_claude_user_record("indexed text AAAA")])
    _sync_claude_only(paths, tmp_path)
    rows, warns = read_session(paths, "s1", full_raw=True, no_sync=True)
    assert "indexed text AAAA" in rows[0]["raw_record"] and not warns

    _write_jsonl(transcript, [_claude_user_record("another text BBBB")])
    rows, warns = read_session(paths, "s1", full_raw=True, no_sync=True)
    assert "raw_record" not in rows[0]
    assert any(w.startswith("raw_record_changed") for w in warns)


def test_ya_metadata_committed_to_wal_is_picked_up(tmp_path: Path) -> None:
    codex_file = tmp_path / "codex" / "sessions" / "2026" / "12" / "01" / "r.jsonl"
    _write_jsonl(
        codex_file,
        [
            {
                "type": "session_meta",
                "timestamp": "2026-12-01T10:00:00Z",
                "payload": {"id": "codex-s1", "cwd": "/work/alpha"},
            },
            {
                "type": "response_item",
                "timestamp": "2026-12-01T10:00:02Z",
                "payload": {
                    "type": "message",
                    "role": "user",
                    "content": [{"type": "input_text", "text": "hello"}],
                },
            },
        ],
    )
    ya_db = tmp_path / "discovery.sqlite"
    _create_fake_ya_db(ya_db, codex_path=codex_file)
    paths = resolve_index_paths(tmp_path / "index", ya_discovery_db=ya_db)

    # An open WAL connection keeps commits in the sidecar, off the main file.
    ya = sqlite3.connect(ya_db)
    try:
        ya.execute("PRAGMA journal_mode=WAL")
        _sync_claude_only(paths, tmp_path)
        main_mtime = ya_db.stat().st_mtime_ns
        ya.execute("UPDATE session_metadata SET custom_title = 'Renamed In WAL'")
        ya.commit()
        assert ya_db.stat().st_mtime_ns == main_mtime
        _sync_claude_only(paths, tmp_path)
    finally:
        ya.close()
    listed, _ = list_sessions(paths, no_sync=True)
    codex_row = next(s for s in listed if s["harness"] == "codex")
    assert codex_row["title"] == "Renamed In WAL"
