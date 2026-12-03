"""Incremental byte-offset indexer, Parquet writer, manifest DB, and compactor."""

from __future__ import annotations

import concurrent.futures
import fcntl
import json
import os
import sqlite3
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from session_index.parsers import ParseState, parse_transcript_tail
from session_index.storage_paths import IndexPaths, discover_transcript_files
from session_index.ya_enrichment import YaEnrichment, load_ya_enrichment

EVENT_COLUMNS_SQL = (
    "{"
    "'session_id':'VARCHAR',"
    "'seq':'INTEGER',"
    "'turn_id':'INTEGER',"
    "'parent_event_id':'VARCHAR',"
    "'is_active_branch':'BOOLEAN',"
    "'ts':'VARCHAR',"
    "'harness':'VARCHAR',"
    "'provider':'VARCHAR',"
    "'model':'VARCHAR',"
    "'role':'VARCHAR',"
    "'kind':'VARCHAR',"
    "'tool_name':'VARCHAR',"
    "'tool_call_id':'VARCHAR',"
    "'is_error':'BOOLEAN',"
    "'text':'VARCHAR',"
    "'text_truncated':'BOOLEAN',"
    "'source_byte_offset':'BIGINT',"
    "'source_byte_len':'INTEGER',"
    "'source_path':'VARCHAR',"
    "'file_gen':'INTEGER'"
    "}"
)

SESSION_COLUMNS_SQL = (
    "{"
    "'session_id':'VARCHAR',"
    "'native_id':'VARCHAR',"
    "'ya_session_id':'VARCHAR',"
    "'harness':'VARCHAR',"
    "'provider':'VARCHAR',"
    "'model':'VARCHAR',"
    "'project_path':'VARCHAR',"
    "'project_name':'VARCHAR',"
    "'title':'VARCHAR',"
    "'custom_title':'VARCHAR',"
    "'parent_session_id':'VARCHAR',"
    "'forked_from_session_id':'VARCHAR',"
    "'is_archived':'BOOLEAN',"
    "'is_starred':'BOOLEAN',"
    "'started_at':'VARCHAR',"
    "'ended_at':'VARCHAR',"
    "'turn_count':'INTEGER',"
    "'event_count':'INTEGER',"
    "'indexed_bytes':'BIGINT',"
    "'source_path':'VARCHAR',"
    "'has_events':'BOOLEAN'"
    "}"
)

EDGE_COLUMNS_SQL = (
    "{"
    "'parent_session_id':'VARCHAR',"
    "'child_session_id':'VARCHAR',"
    "'kind':'VARCHAR',"
    "'active':'BOOLEAN'"
    "}"
)

RETIRE_GRACE_SECONDS = 60.0
COMPACT_DELTA_THRESHOLD = 32

MANIFEST_SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS files (
    source_path TEXT PRIMARY KEY,
    harness TEXT NOT NULL,
    provider TEXT NOT NULL,
    native_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    dev TEXT NOT NULL,
    ino TEXT NOT NULL,
    mtime_ns INTEGER NOT NULL,
    size_bytes INTEGER NOT NULL,
    indexed_bytes INTEGER NOT NULL,
    last_seq INTEGER NOT NULL,
    last_turn_id INTEGER NOT NULL,
    model_last TEXT NOT NULL,
    project_path TEXT NOT NULL,
    title TEXT NOT NULL,
    started_at TEXT NOT NULL,
    ended_at TEXT NOT NULL,
    event_count INTEGER NOT NULL,
    file_gen INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS parquet_files (
    path TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    month TEXT NOT NULL,
    generation INTEGER NOT NULL,
    row_count INTEGER NOT NULL,
    retired_at REAL
);
CREATE TABLE IF NOT EXISTS ya_catalog (
    key TEXT PRIMARY KEY,
    payload_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS session_edges (
    parent_session_id TEXT NOT NULL,
    child_session_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    active INTEGER NOT NULL,
    PRIMARY KEY (parent_session_id, child_session_id, kind)
);
"""


@dataclass
class SyncReport:
    """Summary of one incremental sync or compaction run."""

    files_scanned: int = 0
    files_updated: int = 0
    events_added: int = 0
    delta_written: str | None = None
    compacted: bool = False
    skipped_fresh: bool = False
    skipped_locked: bool = False
    elapsed_ms: int = 0
    warnings: list[str] = field(default_factory=list)


def _sql_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _run_duckdb_sql(duckdb_bin: str, sql: str) -> None:
    proc = subprocess.run(
        [duckdb_bin, "-light-mode", "-c", sql],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"DuckDB command failed ({proc.returncode}): {proc.stderr.strip()}"
        )


def _write_ndjson_to_parquet(
    duckdb_bin: str,
    ndjson_path: Path,
    columns_sql: str,
    target_parquet: Path,
) -> None:
    target_parquet.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = target_parquet.with_name(f".{target_parquet.name}.{os.getpid()}.tmp")
    sql = (
        f"COPY (SELECT * FROM read_json({_sql_quote(str(ndjson_path))}, "
        f"format='newline_delimited', columns={columns_sql})) "
        f"TO {_sql_quote(str(tmp_path))} (FORMAT PARQUET, COMPRESSION ZSTD);"
    )
    try:
        _run_duckdb_sql(duckdb_bin, sql)
        os.replace(tmp_path, target_parquet)
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass


def _write_empty_parquet(
    duckdb_bin: str,
    columns_sql: str,
    target_parquet: Path,
) -> None:
    target_parquet.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = target_parquet.with_name(f".{target_parquet.name}.{os.getpid()}.tmp")
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".ndjson", dir=target_parquet.parent, delete=False
    ) as tf:
        empty_ndjson = Path(tf.name)
    try:
        # DuckDB read_json on empty file needs an explicit empty SELECT with casts.
        pairs = json.loads(columns_sql.replace("'", '"'))
        select_cols = ", ".join(
            f"CAST(NULL AS {dtype}) AS {col}" for col, dtype in pairs.items()
        )
        sql = (
            f"COPY (SELECT {select_cols} WHERE FALSE) "
            f"TO {_sql_quote(str(tmp_path))} (FORMAT PARQUET, COMPRESSION ZSTD);"
        )
        _run_duckdb_sql(duckdb_bin, sql)
        os.replace(tmp_path, target_parquet)
    finally:
        for p in (empty_ndjson, tmp_path):
            if p.exists():
                try:
                    p.unlink()
                except OSError:
                    pass


def _open_manifest(paths: IndexPaths) -> sqlite3.Connection:
    paths.root.mkdir(parents=True, exist_ok=True)
    paths.months_dir.mkdir(parents=True, exist_ok=True)
    paths.delta_dir.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(paths.manifest_db, timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.executescript(MANIFEST_SCHEMA)
    return conn


def _get_meta(conn: sqlite3.Connection, key: str, default: str = "") -> str:
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    return str(row["value"]) if row else default


def _set_meta(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        "INSERT INTO meta (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, value),
    )


def _acquire_lock(lock_path: Path, timeout_seconds: float) -> Any | None:
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fh = lock_path.open("a+")
    deadline = time.monotonic() + timeout_seconds
    while True:
        try:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            return fh
        except BlockingIOError:
            if time.monotonic() >= deadline:
                fh.close()
                return None
            time.sleep(0.1)


def _parse_job(
    job: tuple[str, str, int, int, int, str, str, str, str, str, str, str, int],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    (
        harness,
        path_str,
        start_offset,
        last_seq,
        last_turn_id,
        session_id,
        provider,
        model_last,
        project_path,
        title,
        started_at,
        ended_at,
        file_gen,
    ) = job
    path = Path(path_str)
    st = path.stat()
    initial = ParseState(
        session_id=session_id,
        harness=harness,
        provider=provider,
        model=model_last,
        project_path=project_path,
        title=title,
        started_at=started_at,
        ended_at=ended_at,
        seq=last_seq,
        turn_id=last_turn_id,
        indexed_bytes=start_offset,
    )
    parsed = parse_transcript_tail(
        harness, path, start_offset=start_offset, initial_state=initial
    )
    for ev in parsed.events:
        ev["source_path"] = path_str
        ev["file_gen"] = file_gen
    file_summary = {
        "source_path": path_str,
        "harness": harness,
        "provider": parsed.provider or harness,
        "native_id": parsed.session_id,
        "session_id": parsed.session_id,
        "dev": str(st.st_dev),
        "ino": str(st.st_ino),
        "mtime_ns": st.st_mtime_ns,
        "size_bytes": st.st_size,
        "indexed_bytes": parsed.indexed_bytes,
        "last_seq": parsed.seq,
        "last_turn_id": parsed.turn_id,
        "model_last": parsed.model,
        "project_path": parsed.project_path,
        "title": parsed.title,
        "started_at": parsed.started_at,
        "ended_at": parsed.ended_at,
        "event_count": parsed.seq,
        "file_gen": file_gen,
    }
    return file_summary, parsed.events


def _export_sessions_and_edges(
    conn: sqlite3.Connection,
    paths: IndexPaths,
    ya: YaEnrichment | None,
) -> None:
    """Export unified sessions.parquet and edges.parquet from manifest + YA enrichment."""
    ya_by_path: dict[str, dict[str, Any]] = {}
    ya_by_native: dict[tuple[str, str], dict[str, Any]] = {}
    ya_catalog_rows: list[dict[str, Any]] = []
    if ya is not None:
        ya_by_path = ya.by_path
        ya_by_native = ya.by_native_id
        ya_catalog_rows = ya.catalog_sessions
        conn.execute("DELETE FROM ya_catalog")
        for idx, item in enumerate(ya_catalog_rows):
            key = (
                item.get("location_path")
                or f"{item.get('harness')}:{item.get('native_id')}:{idx}"
            )
            conn.execute(
                "INSERT OR REPLACE INTO ya_catalog (key, payload_json) VALUES (?, ?)",
                (key, json.dumps(item, ensure_ascii=False)),
            )
        conn.execute("DELETE FROM session_edges")
        for edge in ya.edges:
            conn.execute(
                "INSERT OR REPLACE INTO session_edges "
                "(parent_session_id, child_session_id, kind, active) VALUES (?, ?, ?, ?)",
                (
                    edge["parent_session_id"],
                    edge["child_session_id"],
                    edge["kind"],
                    1 if edge["active"] else 0,
                ),
            )
    else:
        for row in conn.execute("SELECT payload_json FROM ya_catalog"):
            item = json.loads(row["payload_json"])
            ya_catalog_rows.append(item)
            loc = item.get("location_path")
            if loc:
                ya_by_path[loc] = item
            fam = item.get("harness")
            nid = item.get("native_id")
            if fam and nid:
                ya_by_native[(fam, nid)] = item

    session_rows: list[dict[str, Any]] = []
    seen_ya_keys: set[tuple[str, str]] = set()

    for row in conn.execute("SELECT * FROM files"):
        sp = str(row["source_path"])
        harness = str(row["harness"])
        native_id = str(row["native_id"])
        seen_ya_keys.add((harness, native_id))
        ya_meta = ya_by_path.get(sp) or ya_by_native.get((harness, native_id)) or {}
        proj = str(ya_meta.get("project_path") or row["project_path"] or "")
        proj_name = str(
            ya_meta.get("project_name") or (Path(proj).name if proj else "")
        )
        session_rows.append(
            {
                "session_id": str(row["session_id"]),
                "native_id": native_id,
                "ya_session_id": ya_meta.get("ya_session_id") or None,
                "harness": harness,
                "provider": str(ya_meta.get("provider") or row["provider"] or harness),
                "model": str(row["model_last"] or "") or None,
                "project_path": proj or None,
                "project_name": proj_name or None,
                "title": str(ya_meta.get("title") or row["title"] or "") or None,
                "custom_title": str(ya_meta.get("custom_title") or "") or None,
                "parent_session_id": ya_meta.get("parent_session_id") or None,
                "forked_from_session_id": ya_meta.get("forked_from_session_id") or None,
                "is_archived": bool(ya_meta.get("is_archived", False)),
                "is_starred": bool(ya_meta.get("is_starred", False)),
                "started_at": str(row["started_at"] or ya_meta.get("created_at") or "")
                or None,
                "ended_at": str(row["ended_at"] or ya_meta.get("updated_at") or "")
                or None,
                "turn_count": int(row["last_turn_id"]),
                "event_count": int(row["event_count"]),
                "indexed_bytes": int(row["indexed_bytes"]),
                "source_path": sp,
                "has_events": True,
            }
        )

    # Append YA catalog-only sessions (e.g. pi, grok, copilot, opencode) without native parsers.
    for item in ya_catalog_rows:
        fam = str(item.get("harness") or "")
        nid = str(item.get("native_id") or "")
        if (fam, nid) in seen_ya_keys:
            continue
        seen_ya_keys.add((fam, nid))
        proj = str(item.get("project_path") or "")
        session_rows.append(
            {
                "session_id": str(item.get("ya_session_id") or nid),
                "native_id": nid,
                "ya_session_id": item.get("ya_session_id") or None,
                "harness": fam,
                "provider": str(item.get("provider") or fam),
                "model": None,
                "project_path": proj or None,
                "project_name": str(
                    item.get("project_name") or (Path(proj).name if proj else "")
                )
                or None,
                "title": str(item.get("title") or "") or None,
                "custom_title": str(item.get("custom_title") or "") or None,
                "parent_session_id": item.get("parent_session_id") or None,
                "forked_from_session_id": item.get("forked_from_session_id") or None,
                "is_archived": bool(item.get("is_archived", False)),
                "is_starred": bool(item.get("is_starred", False)),
                "started_at": str(item.get("created_at") or "") or None,
                "ended_at": str(item.get("updated_at") or "") or None,
                "turn_count": 0,
                "event_count": 0,
                "indexed_bytes": 0,
                "source_path": str(item.get("location_path") or "") or None,
                "has_events": False,
            }
        )

    if session_rows:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            suffix=".ndjson",
            dir=paths.parquet_dir,
            delete=False,
        ) as tf:
            for rec in session_rows:
                tf.write(json.dumps(rec, ensure_ascii=False) + "\n")
            tmp_ndjson = Path(tf.name)
        try:
            _write_ndjson_to_parquet(
                paths.duckdb_bin,
                tmp_ndjson,
                SESSION_COLUMNS_SQL,
                paths.sessions_parquet,
            )
        finally:
            tmp_ndjson.unlink(missing_ok=True)
    else:
        _write_empty_parquet(
            paths.duckdb_bin, SESSION_COLUMNS_SQL, paths.sessions_parquet
        )

    edges = [
        {
            "parent_session_id": str(r["parent_session_id"]),
            "child_session_id": str(r["child_session_id"]),
            "kind": str(r["kind"]),
            "active": bool(r["active"]),
        }
        for r in conn.execute(
            "SELECT parent_session_id, child_session_id, kind, active FROM session_edges"
        )
    ]
    if edges:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            suffix=".ndjson",
            dir=paths.parquet_dir,
            delete=False,
        ) as tf:
            for rec in edges:
                tf.write(json.dumps(rec, ensure_ascii=False) + "\n")
            tmp_ndjson = Path(tf.name)
        try:
            _write_ndjson_to_parquet(
                paths.duckdb_bin, tmp_ndjson, EDGE_COLUMNS_SQL, paths.edges_parquet
            )
        finally:
            tmp_ndjson.unlink(missing_ok=True)
    else:
        _write_empty_parquet(paths.duckdb_bin, EDGE_COLUMNS_SQL, paths.edges_parquet)


def _prune_retired_parquet(conn: sqlite3.Connection, now: float) -> None:
    rows = conn.execute(
        "SELECT path, retired_at FROM parquet_files WHERE retired_at IS NOT NULL"
    ).fetchall()
    for row in rows:
        if now - float(row["retired_at"]) >= RETIRE_GRACE_SECONDS:
            Path(row["path"]).unlink(missing_ok=True)
            conn.execute("DELETE FROM parquet_files WHERE path = ?", (row["path"],))


def compact_index(paths: IndexPaths, *, lock_timeout: float = 10.0) -> SyncReport:
    """Merge delta Parquet files into monthly ZSTD Parquet files atomically."""
    started = time.monotonic()
    report = SyncReport()
    lock_fh = _acquire_lock(paths.sync_lock, lock_timeout)
    if lock_fh is None:
        report.skipped_locked = True
        report.warnings.append("sync_lock_busy: compaction skipped")
        return report
    try:
        conn = _open_manifest(paths)
        try:
            active_rows = conn.execute(
                "SELECT path, kind, month FROM parquet_files WHERE retired_at IS NULL"
            ).fetchall()
            if not active_rows:
                return report
            all_paths = [
                str(r["path"]) for r in active_rows if Path(r["path"]).is_file()
            ]
            if not all_paths:
                return report

            gen = int(_get_meta(conn, "generation", "0")) + 1
            now = time.time()
            # Build active file_gen filter via temp NDJSON of valid (source_path, file_gen)
            valid_files = conn.execute(
                "SELECT source_path, file_gen FROM files"
            ).fetchall()
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                suffix=".ndjson",
                dir=paths.parquet_dir,
                delete=False,
            ) as tf:
                for r in valid_files:
                    tf.write(
                        json.dumps(
                            {"source_path": r["source_path"], "file_gen": r["file_gen"]}
                        )
                        + "\n"
                    )
                valid_ndjson = Path(tf.name)

            try:
                file_list_sql = "[" + ", ".join(_sql_quote(p) for p in all_paths) + "]"
                # Query distinct months present
                month_query = (
                    f"SELECT DISTINCT COALESCE(NULLIF(substr(e.ts, 1, 7), ''), 'unknown') AS m "
                    f"FROM read_parquet({file_list_sql}) e "
                    f"INNER JOIN read_json({_sql_quote(str(valid_ndjson))}, format='newline_delimited', "
                    f"columns={{'source_path':'VARCHAR','file_gen':'INTEGER'}}) v "
                    f"ON e.source_path = v.source_path AND e.file_gen = v.file_gen;"
                )
                proc = subprocess.run(
                    [paths.duckdb_bin, "-light-mode", "-json", "-c", month_query],
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    check=True,
                )
                months = [row["m"] for row in json.loads(proc.stdout or "[]")]
                new_entries: list[tuple[str, str, str, int, int]] = []
                for month in sorted(months):
                    safe_month = "".join(
                        c if c.isalnum() or c == "-" else "_" for c in month
                    )
                    out_path = paths.months_dir / f"{safe_month}.g{gen}.parquet"
                    tmp_path = out_path.with_name(f".{out_path.name}.{os.getpid()}.tmp")
                    copy_sql = (
                        f"COPY ("
                        f"SELECT e.* FROM read_parquet({file_list_sql}) e "
                        f"INNER JOIN read_json({_sql_quote(str(valid_ndjson))}, format='newline_delimited', "
                        f"columns={{'source_path':'VARCHAR','file_gen':'INTEGER'}}) v "
                        f"ON e.source_path = v.source_path AND e.file_gen = v.file_gen "
                        f"WHERE COALESCE(NULLIF(substr(e.ts, 1, 7), ''), 'unknown') = {_sql_quote(month)} "
                        f"ORDER BY e.session_id, e.seq"
                        f") TO {_sql_quote(str(tmp_path))} (FORMAT PARQUET, COMPRESSION ZSTD);"
                    )
                    _run_duckdb_sql(paths.duckdb_bin, copy_sql)
                    os.replace(tmp_path, out_path)
                    new_entries.append((str(out_path), "month", month, gen, 0))

                with conn:
                    for old in all_paths:
                        conn.execute(
                            "UPDATE parquet_files SET retired_at = ? WHERE path = ?",
                            (now, old),
                        )
                    for path_s, kind, month, g, rc in new_entries:
                        conn.execute(
                            "INSERT INTO parquet_files (path, kind, month, generation, row_count, retired_at) "
                            "VALUES (?, ?, ?, ?, ?, NULL)",
                            (path_s, kind, month, g, rc),
                        )
                    _set_meta(conn, "generation", str(gen))
                    _prune_retired_parquet(conn, now)
                report.compacted = True
            finally:
                valid_ndjson.unlink(missing_ok=True)
        finally:
            conn.close()
    finally:
        fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)
        lock_fh.close()
    report.elapsed_ms = int((time.monotonic() - started) * 1000)
    return report


def sync_index(
    paths: IndexPaths,
    *,
    ttl_seconds: float = 30.0,
    force: bool = False,
    lock_timeout: float = 5.0,
    claude_dir: Path | None = None,
    codex_dir: Path | None = None,
    antigravity_dir: Path | None = None,
    max_workers: int | None = None,
) -> SyncReport:
    """Incrementally index any new or appended transcript bytes into Parquet."""
    started = time.monotonic()
    report = SyncReport()

    # Fast freshness check before taking the write lock.
    if not force and paths.manifest_db.is_file() and paths.sessions_parquet.is_file():
        try:
            ro_conn = sqlite3.connect(
                f"file:{paths.manifest_db}?mode=ro", uri=True, timeout=0.5
            )
            ro_conn.row_factory = sqlite3.Row
            try:
                last_sync = float(_get_meta(ro_conn, "last_sync_ts", "0"))
                if time.time() - last_sync < ttl_seconds:
                    report.skipped_fresh = True
                    report.elapsed_ms = int((time.monotonic() - started) * 1000)
                    return report
            finally:
                ro_conn.close()
        except sqlite3.Error:
            pass

    lock_fh = _acquire_lock(paths.sync_lock, lock_timeout)
    if lock_fh is None:
        report.skipped_locked = True
        report.warnings.append("sync_lock_busy: querying existing snapshot")
        report.elapsed_ms = int((time.monotonic() - started) * 1000)
        return report

    need_compact = False
    try:
        conn = _open_manifest(paths)
        try:
            now = time.time()
            last_sync = float(_get_meta(conn, "last_sync_ts", "0"))
            if (
                not force
                and paths.sessions_parquet.is_file()
                and (now - last_sync < ttl_seconds)
            ):
                report.skipped_fresh = True
                report.elapsed_ms = int((time.monotonic() - started) * 1000)
                return report

            existing: dict[str, sqlite3.Row] = {
                str(r["source_path"]): r for r in conn.execute("SELECT * FROM files")
            }

            # Prune date-partitioned Codex scan only when we already have a baseline.
            since_mtime = last_sync if existing else 0.0
            discovered = discover_transcript_files(
                claude_dir=claude_dir,
                codex_dir=codex_dir,
                antigravity_dir=antigravity_dir,
                since_mtime=since_mtime,
            )
            # Always re-stat files updated within the last 48h even if directory mtime didn't bump.
            seen_paths = {str(p) for _, p in discovered}
            cutoff_ns = int((now - 48 * 3600) * 1e9)
            for sp, row in existing.items():
                if sp not in seen_paths and int(row["mtime_ns"]) >= cutoff_ns:
                    p = Path(sp)
                    if p.is_file():
                        discovered.append((str(row["harness"]), p))

            report.files_scanned = len(discovered)

            jobs: list[
                tuple[str, str, int, int, int, str, str, str, str, str, str, str, int]
            ] = []
            for harness, path in discovered:
                sp = str(path)
                try:
                    st = path.stat()
                except OSError:
                    continue
                prev = existing.get(sp)
                if prev is None:
                    jobs.append(
                        (harness, sp, 0, 0, 0, "", harness, "", "", "", "", "", 1)
                    )
                elif (
                    str(prev["ino"]) == str(st.st_ino)
                    and st.st_size == int(prev["size_bytes"])
                    and st.st_mtime_ns == int(prev["mtime_ns"])
                ):
                    continue
                elif str(prev["ino"]) == str(st.st_ino) and st.st_size >= int(
                    prev["indexed_bytes"]
                ):
                    jobs.append(
                        (
                            harness,
                            sp,
                            int(prev["indexed_bytes"]),
                            int(prev["last_seq"]),
                            int(prev["last_turn_id"]),
                            str(prev["session_id"]),
                            str(prev["provider"]),
                            str(prev["model_last"]),
                            str(prev["project_path"]),
                            str(prev["title"]),
                            str(prev["started_at"]),
                            str(prev["ended_at"]),
                            int(prev["file_gen"]),
                        )
                    )
                else:
                    # Truncated or replaced inode: re-index from byte 0 with bumped file_gen.
                    jobs.append(
                        (
                            harness,
                            sp,
                            0,
                            0,
                            0,
                            "",
                            harness,
                            "",
                            "",
                            "",
                            "",
                            "",
                            int(prev["file_gen"]) + 1,
                        )
                    )

            updated_summaries: list[dict[str, Any]] = []
            gen = int(_get_meta(conn, "generation", "0")) + 1
            events_written = 0

            if jobs:
                with tempfile.NamedTemporaryFile(
                    mode="w",
                    encoding="utf-8",
                    suffix=".ndjson",
                    dir=paths.parquet_dir,
                    delete=False,
                ) as tf:
                    ndjson_path = Path(tf.name)
                    workers = max_workers or min(8, os.cpu_count() or 4)
                    if len(jobs) > 32 and workers > 1:
                        with concurrent.futures.ProcessPoolExecutor(
                            max_workers=workers
                        ) as pool:
                            for summary, events in pool.map(
                                _parse_job, jobs, chunksize=8
                            ):
                                updated_summaries.append(summary)
                                for ev in events:
                                    tf.write(json.dumps(ev, ensure_ascii=False) + "\n")
                                    events_written += 1
                    else:
                        for job in jobs:
                            summary, events = _parse_job(job)
                            updated_summaries.append(summary)
                            for ev in events:
                                tf.write(json.dumps(ev, ensure_ascii=False) + "\n")
                                events_written += 1

                try:
                    if events_written > 0:
                        delta_path = (
                            paths.delta_dir / f"delta.g{gen}.{int(now)}.parquet"
                        )
                        _write_ndjson_to_parquet(
                            paths.duckdb_bin, ndjson_path, EVENT_COLUMNS_SQL, delta_path
                        )
                        report.delta_written = str(delta_path)
                        conn.execute(
                            "INSERT INTO parquet_files (path, kind, month, generation, row_count, retired_at) "
                            "VALUES (?, 'delta', 'mixed', ?, ?, NULL)",
                            (str(delta_path), gen, events_written),
                        )
                finally:
                    ndjson_path.unlink(missing_ok=True)

                report.files_updated = len(updated_summaries)
                report.events_added = events_written
                with conn:
                    for s in updated_summaries:
                        conn.execute(
                            "INSERT INTO files ("
                            "source_path, harness, provider, native_id, session_id, dev, ino, "
                            "mtime_ns, size_bytes, indexed_bytes, last_seq, last_turn_id, "
                            "model_last, project_path, title, started_at, ended_at, event_count, file_gen"
                            ") VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) "
                            "ON CONFLICT(source_path) DO UPDATE SET "
                            "harness=excluded.harness, provider=excluded.provider, "
                            "native_id=excluded.native_id, session_id=excluded.session_id, "
                            "dev=excluded.dev, ino=excluded.ino, mtime_ns=excluded.mtime_ns, "
                            "size_bytes=excluded.size_bytes, indexed_bytes=excluded.indexed_bytes, "
                            "last_seq=excluded.last_seq, last_turn_id=excluded.last_turn_id, "
                            "model_last=excluded.model_last, project_path=excluded.project_path, "
                            "title=excluded.title, started_at=excluded.started_at, "
                            "ended_at=excluded.ended_at, event_count=excluded.event_count, "
                            "file_gen=excluded.file_gen",
                            (
                                s["source_path"],
                                s["harness"],
                                s["provider"],
                                s["native_id"],
                                s["session_id"],
                                s["dev"],
                                s["ino"],
                                s["mtime_ns"],
                                s["size_bytes"],
                                s["indexed_bytes"],
                                s["last_seq"],
                                s["last_turn_id"],
                                s["model_last"],
                                s["project_path"],
                                s["title"],
                                s["started_at"],
                                s["ended_at"],
                                s["event_count"],
                                s["file_gen"],
                            ),
                        )
                    _set_meta(conn, "generation", str(gen))

            # Opportunistic YA enrichment: reload only if discovery.sqlite mtime changed.
            ya: YaEnrichment | None = None
            prev_ya_mtime = int(_get_meta(conn, "ya_mtime_ns", "0"))
            curr_ya_mtime = 0
            if paths.ya_discovery_db.is_file():
                try:
                    curr_ya_mtime = paths.ya_discovery_db.stat().st_mtime_ns
                except OSError:
                    curr_ya_mtime = 0
            if curr_ya_mtime and curr_ya_mtime != prev_ya_mtime:
                ya = load_ya_enrichment(paths.ya_discovery_db)
                report.warnings.extend(ya.warnings)
                if not ya.warnings:
                    _set_meta(conn, "ya_mtime_ns", str(curr_ya_mtime))

            if (
                updated_summaries
                or ya is not None
                or not paths.sessions_parquet.is_file()
            ):
                _export_sessions_and_edges(conn, paths, ya)

            with conn:
                _set_meta(conn, "last_sync_ts", f"{now:.3f}")
                _prune_retired_parquet(conn, now)

            delta_count = conn.execute(
                "SELECT count(*) FROM parquet_files WHERE kind = 'delta' AND retired_at IS NULL"
            ).fetchone()[0]
            need_compact = delta_count > COMPACT_DELTA_THRESHOLD
        finally:
            conn.close()
    finally:
        fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)
        lock_fh.close()

    if need_compact:
        comp = compact_index(paths, lock_timeout=1.0)
        report.compacted = comp.compacted
        report.warnings.extend(comp.warnings)

    report.elapsed_ms = int((time.monotonic() - started) * 1000)
    return report
