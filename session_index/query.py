"""Read-only DuckDB query interface over the Parquet session index."""

from __future__ import annotations

import json
import re
import sqlite3
import subprocess
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from session_index.indexer import INDEX_FORMAT, sync_index
from session_index.parsers import read_indexed_raw_record
from session_index.schema import (
    EDGE_SCHEMA,
    EVENT_SCHEMA,
    SESSION_SCHEMA,
    canonical_utc_ts,
    empty_select_sql,
    schema_column_names,
    sql_quote,
)
from session_index.storage_paths import IndexPaths

_DURATION_RE = re.compile(r"^(\d+(?:\.\d+)?)([smhdw])$", re.IGNORECASE)
_ISO_DATE_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?$"
)
_EXPLAIN_PREFIX_RE = re.compile(r"\s*EXPLAIN\s+(?:ANALYZE\s+)?", re.IGNORECASE)


def parse_since_iso(value: str) -> str:
    """Convert a duration ('7d', '12h') or ISO date into a canonical UTC timestamp.

    The result compares as a string against stored timestamps, which share its
    form. An ISO value without a zone is read as UTC.
    """
    raw = value.strip()
    match = _DURATION_RE.match(raw)
    if match:
        amount = float(match.group(1))
        unit = match.group(2).lower()
        mult = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}[unit]
        dt = datetime.now(timezone.utc) - timedelta(seconds=amount * mult)
        return canonical_utc_ts(dt.isoformat())
    iso = canonical_utc_ts(raw) if _ISO_DATE_RE.match(raw) else ""
    if iso:
        return iso
    raise ValueError(
        f"Invalid --since value {value!r}: expected a duration like 7d/12h or ISO date YYYY-MM-DD"
    )


def _contains_ci(col_sql: str, needle: str) -> str:
    return f"contains(lower(COALESCE({col_sql}, '')), lower({sql_quote(needle)}))"


def _contains_cs(col_sql: str, needle: str) -> str:
    return f"contains(COALESCE({col_sql}, ''), {sql_quote(needle)})"


@dataclass(frozen=True)
class _ActiveSnapshot:
    """The manifest's current view of the index: what a query may read."""

    event_files: list[str]
    last_sync: float
    file_gens: list[int]
    format_current: bool = True


def _active_snapshot(paths: IndexPaths) -> _ActiveSnapshot:
    """Read active Parquet files, live transcript incarnations, and freshness.

    An index stored in another format reads as empty until a sync rebuilds it.
    """
    if not paths.manifest_db.is_file():
        return _ActiveSnapshot([], 0.0, [])
    conn = sqlite3.connect(f"file:{paths.manifest_db}?mode=ro", uri=True, timeout=2.0)
    conn.row_factory = sqlite3.Row
    try:
        meta = dict(conn.execute("SELECT key, value FROM meta").fetchall())
        last_sync = float(meta.get("last_sync_ts", "0"))
        if meta.get("index_format") != INDEX_FORMAT:
            return _ActiveSnapshot([], last_sync, [], format_current=False)
        rows = conn.execute(
            "SELECT path FROM parquet_files WHERE retired_at IS NULL ORDER BY generation, path"
        ).fetchall()
        files = [str(r["path"]) for r in rows if Path(r["path"]).is_file()]
        file_gens = [
            int(r["file_gen"]) for r in conn.execute("SELECT file_gen FROM files")
        ]
        return _ActiveSnapshot(files, last_sync, file_gens)
    finally:
        conn.close()


def _views_prelude_sql(paths: IndexPaths, snapshot: _ActiveSnapshot) -> str:
    """Build DuckDB TEMP VIEWs over the exact active Parquet files + lineage macro.

    `events` admits only rows of a live transcript incarnation, so a deleted or
    replaced transcript's rows stay out even while a Parquet file still holds them.
    """
    if snapshot.event_files and snapshot.file_gens:
        flist = "[" + ", ".join(sql_quote(p) for p in snapshot.event_files) + "]"
        gens = ", ".join(str(g) for g in sorted(snapshot.file_gens))
        events_view = (
            f"CREATE TEMP VIEW events AS SELECT * FROM read_parquet({flist}) "
            f"WHERE file_gen IN ({gens});"
        )
    else:
        events_view = f"CREATE TEMP VIEW events AS {empty_select_sql(EVENT_SCHEMA)};"

    if paths.sessions_parquet.is_file():
        sessions_view = f"CREATE TEMP VIEW sessions AS SELECT * FROM read_parquet({sql_quote(str(paths.sessions_parquet))});"
    else:
        sessions_view = (
            f"CREATE TEMP VIEW sessions AS {empty_select_sql(SESSION_SCHEMA)};"
        )

    if paths.edges_parquet.is_file():
        edges_view = f"CREATE TEMP VIEW session_edges AS SELECT * FROM read_parquet({sql_quote(str(paths.edges_parquet))});"
    else:
        edges_view = (
            f"CREATE TEMP VIEW session_edges AS {empty_select_sql(EDGE_SCHEMA)};"
        )

    lineage_macro = (
        "CREATE TEMP MACRO session_lineage(target_sid) AS TABLE ("
        "WITH RECURSIVE anc(sid, depth, dir, path) AS ("
        "  SELECT target_sid, 0, 'self', [target_sid] "
        "  UNION ALL "
        "  SELECT e.parent_session_id, a.depth - 1, 'ancestor', list_append(a.path, e.parent_session_id) "
        "  FROM session_edges e JOIN anc a ON e.child_session_id = a.sid "
        "  WHERE e.active = TRUE AND a.depth > -16 AND NOT list_contains(a.path, e.parent_session_id)"
        "), desc_n(sid, depth, dir, path) AS ("
        "  SELECT target_sid, 0, 'self', [target_sid] "
        "  UNION ALL "
        "  SELECT e.child_session_id, d.depth + 1, 'descendant', list_append(d.path, e.child_session_id) "
        "  FROM session_edges e JOIN desc_n d ON e.parent_session_id = d.sid "
        "  WHERE e.active = TRUE AND d.depth < 16 AND NOT list_contains(d.path, e.child_session_id)"
        ") "
        "SELECT DISTINCT sid, depth, dir FROM anc "
        "UNION "
        "SELECT DISTINCT sid, depth, dir FROM desc_n"
        ");"
    )
    return f"{events_view}\n{sessions_view}\n{edges_view}\n{lineage_macro}"


def _exec_duckdb_stdout(paths: IndexPaths, prelude: str, query_sql: str) -> str:
    full_sql = f"{prelude}\n{query_sql}\n"
    proc = subprocess.run(
        [paths.duckdb_bin, "-light-mode", "-json"],
        input=full_sql,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"DuckDB query failed ({proc.returncode}): {proc.stderr.strip()}"
        )
    return proc.stdout.strip()


def _exec_duckdb_json(
    paths: IndexPaths, prelude: str, query_sql: str
) -> list[dict[str, Any]]:
    out = _exec_duckdb_stdout(paths, prelude, query_sql)
    return json.loads(out) if out else []


def _synced_views_prelude(
    paths: IndexPaths, *, no_sync: bool, fresh: bool
) -> tuple[str, list[str], _ActiveSnapshot]:
    """Sync unless told not to, then build the view prelude over the result."""
    warnings = [] if no_sync else sync_index(paths, force=fresh).warnings
    snapshot = _active_snapshot(paths)
    if not snapshot.format_current:
        warnings.append(
            "index_format_mismatch: the index is not built in this version's "
            "format yet and reads as empty; run `sessions sync`"
        )
    return _views_prelude_sql(paths, snapshot), warnings, snapshot


def _extract_snippet(
    text: str, needle: str, *, is_regex: bool, ignore_case: bool, max_chars: int
) -> str:
    if not text:
        return ""
    clean = re.sub(r"\s+", " ", text).strip()
    if len(clean) <= max_chars:
        return clean
    pos = -1
    if is_regex:
        try:
            m = re.search(needle, clean, re.IGNORECASE if ignore_case else 0)
            if m:
                pos = m.start()
        except re.error:
            pos = -1
    else:
        pos = clean.lower().find(needle.lower()) if ignore_case else clean.find(needle)
    if pos < 0:
        return clean[:max_chars] + "…"
    half = max_chars // 2
    start = max(0, pos - half)
    end = min(len(clean), start + max_chars)
    prefix = "…" if start > 0 else ""
    suffix = "…" if end < len(clean) else ""
    return f"{prefix}{clean[start:end]}{suffix}"


def _readonly_select_sql(paths: IndexPaths, query: str) -> tuple[str, str]:
    """Split `query` into `(explain_prefix, select_sql)` or raise ValueError.

    DuckDB's own parser decides: `json_serialize_sql` accepts SELECT statements
    only (including FROM-first, VALUES, DESCRIBE, SHOW, and SUMMARIZE), so no
    quoting or comment trick can pass a statement that writes. A leading
    EXPLAIN [ANALYZE] is split off and its operand held to the same rule.
    """
    explain = _EXPLAIN_PREFIX_RE.match(query)
    explain_prefix = explain.group(0) if explain else ""
    select_sql = query[len(explain_prefix) :].strip().rstrip(";").strip()
    if not select_sql:
        raise ValueError("SQL query must not be empty")
    parsed = _exec_duckdb_json(
        paths, "", f"SELECT json_serialize_sql({sql_quote(select_sql)}) AS parsed;"
    )[0]["parsed"]
    if parsed["error"]:
        raise ValueError(
            "sessions sql runs one read-only SELECT statement (optionally under "
            f"EXPLAIN); DuckDB rejected the query: {parsed['error_message']}"
        )
    if len(parsed["statements"]) != 1:
        raise ValueError(
            "Multiple SQL statements are not allowed in read-only sessions sql"
        )
    return explain_prefix, select_sql


def list_sessions(
    paths: IndexPaths,
    *,
    project: str | None = None,
    harness: str | None = None,
    model: str | None = None,
    since: str | None = None,
    query: str | None = None,
    include_catalog_only: bool = True,
    exclude_session_ids: set[str] | frozenset[str] | None = None,
    limit: int = 30,
    no_sync: bool = False,
    fresh: bool = False,
) -> tuple[list[dict[str, Any]], list[str]]:
    """List indexed sessions filtered by project, harness, model, recency, or title."""
    prelude, warnings, _ = _synced_views_prelude(paths, no_sync=no_sync, fresh=fresh)

    clauses: list[str] = []
    if project:
        clauses.append(
            f"({_contains_ci('project_path', project)} OR {_contains_ci('project_name', project)})"
        )
    if harness:
        clauses.append(f"harness = {sql_quote(harness)}")
    if model:
        clauses.append(_contains_ci("model", model))
    if since:
        iso = parse_since_iso(since)
        clauses.append(f"COALESCE(ended_at, started_at) >= {sql_quote(iso)}")
    if query:
        clauses.append(
            f"({_contains_ci('custom_title', query)} OR {_contains_ci('title', query)})"
        )
    if not include_catalog_only:
        clauses.append("has_events = TRUE")
    if exclude_session_ids:
        ex_list = ", ".join(sql_quote(s) for s in sorted(exclude_session_ids))
        clauses.append(
            f"NOT (session_id IN ({ex_list}) OR COALESCE(ya_session_id, '') IN ({ex_list}))"
        )

    where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    sql = (
        "SELECT session_id, ya_session_id, harness, provider, model, project_name, project_path, "
        "COALESCE(NULLIF(custom_title, ''), title) AS title, "
        "started_at, ended_at, turn_count, event_count, has_events, parent_session_id, forked_from_session_id "
        f"FROM sessions {where_sql} "
        f"ORDER BY COALESCE(ended_at, started_at, '') DESC LIMIT {int(limit)};"
    )
    return _exec_duckdb_json(paths, prelude, sql), warnings


def search_events(
    paths: IndexPaths,
    pattern: str,
    *,
    regex: bool = False,
    case_mode: str = "smart",
    project: str | None = None,
    harness: str | None = None,
    model: str | None = None,
    role: str | None = None,
    kind: str | None = None,
    tool: str | None = None,
    since: str | None = None,
    session_id: str | None = None,
    exclude_session_ids: set[str] | frozenset[str] | None = None,
    limit: int = 20,
    snippet_chars: int = 240,
    no_sync: bool = False,
    fresh: bool = False,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Search normalized event text across indexed sessions and return bounded snippets.

    `case_mode="smart"` (default) uses two-phase smart-case: all-lowercase patterns
    match case-insensitively by recency; mixed/uppercase patterns match
    case-insensitively in one scan while ranking exact-case matches first and
    backfilling remaining slots with case-folded matches. `"ignore"` ranks purely by
    recency; `"sensitive"` rejects case-folded matches.
    """
    if case_mode not in ("smart", "ignore", "sensitive"):
        raise ValueError(
            f"Invalid case_mode {case_mode!r}: expected smart, ignore, or sensitive"
        )
    has_upper = pattern != pattern.lower()
    two_phase = case_mode == "smart" and has_upper
    strict_case = case_mode == "sensitive"

    prelude, warnings, _ = _synced_views_prelude(paths, no_sync=no_sync, fresh=fresh)

    if regex:
        exact_expr = f"regexp_matches(e.text, {sql_quote(pattern)})"
        folded_expr = f"regexp_matches(e.text, {sql_quote(pattern)}, 'i')"
    else:
        exact_expr = _contains_cs("e.text", pattern)
        folded_expr = _contains_ci("e.text", pattern)

    clauses: list[str] = [exact_expr if strict_case else folded_expr]
    if project:
        clauses.append(
            f"({_contains_ci('s.project_path', project)} OR {_contains_ci('s.project_name', project)})"
        )
    if harness:
        clauses.append(f"e.harness = {sql_quote(harness)}")
    if model:
        clauses.append(_contains_ci("e.model", model))
    if role:
        clauses.append(f"e.role = {sql_quote(role)}")
    if kind:
        clauses.append(f"e.kind = {sql_quote(kind)}")
    if tool:
        clauses.append(_contains_ci("e.tool_name", tool))
    if since:
        iso = parse_since_iso(since)
        clauses.append(f"e.ts >= {sql_quote(iso)}")
    if session_id:
        clauses.append(
            f"(e.session_id = {sql_quote(session_id)} OR s.ya_session_id = {sql_quote(session_id)})"
        )
    elif exclude_session_ids:
        ex_list = ", ".join(sql_quote(s) for s in sorted(exclude_session_ids))
        clauses.append(
            f"NOT (e.session_id IN ({ex_list}) OR COALESCE(s.ya_session_id, '') IN ({ex_list}))"
        )

    where_sql = "WHERE " + " AND ".join(clauses)
    exact_col = f", ({exact_expr}) AS exact_case" if two_phase else ""
    order_sql = (
        "ORDER BY exact_case DESC, COALESCE(e.ts, '') DESC, e.seq DESC"
        if two_phase
        else "ORDER BY COALESCE(e.ts, '') DESC, e.seq DESC"
    )
    sql = (
        "SELECT e.session_id, s.ya_session_id, e.seq, e.turn_id, e.ts, e.harness, e.model, "
        f"s.project_name, e.role, e.kind, e.tool_name, e.is_error, e.text{exact_col} "
        "FROM events e LEFT JOIN sessions s ON e.source_path = s.source_path "
        f"{where_sql} "
        f"{order_sql} LIMIT {int(limit)};"
    )
    rows = _exec_duckdb_json(paths, prelude, sql)
    for row in rows:
        raw_text = str(row.pop("text", "") or "")
        snippet_ic = not (strict_case or bool(row.get("exact_case")))
        row["snippet"] = _extract_snippet(
            raw_text,
            pattern,
            is_regex=regex,
            ignore_case=snippet_ic,
            max_chars=snippet_chars,
        )
    return rows, warnings


def _postprocess_read_rows(
    rows: list[dict[str, Any]],
    *,
    max_chars: int,
    full_raw: bool,
    warnings: list[str],
) -> None:
    for row in rows:
        crc32 = row.pop("source_crc32", None)
        if full_raw and row.get("source_path") and row.get("source_byte_len"):
            try:
                raw_record = read_indexed_raw_record(
                    Path(str(row["source_path"])),
                    int(row["source_byte_offset"]),
                    int(row["source_byte_len"]),
                    int(crc32),
                )
            except OSError as exc:
                warnings.append(f"raw_read_failed: {exc}")
            else:
                if raw_record is None:
                    warnings.append(
                        f"raw_record_changed: {row['source_path']} seq {row['seq']} "
                        "no longer holds the indexed record; rerun with --fresh"
                    )
                else:
                    row["raw_record"] = raw_record
        text = str(row.get("text") or "")
        if not full_raw and len(text) > max_chars:
            row["text"] = (
                text[:max_chars]
                + f"\n… [truncated {len(text) - max_chars} chars; use --full]"
            )
            row["display_truncated"] = True


def read_session(
    paths: IndexPaths,
    session_id: str,
    *,
    from_seq: int | None = None,
    to_seq: int | None = None,
    around_seq: int | None = None,
    context: int = 5,
    include_thinking: bool = False,
    max_chars: int = 8000,
    limit: int = 200,
    full_raw: bool = False,
    follow_fork: bool = False,
    no_sync: bool = False,
    fresh: bool = False,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Read a bounded window of events for a session (optionally following fork ancestors)."""
    prelude, warnings, _ = _synced_views_prelude(paths, no_sync=no_sync, fresh=fresh)

    sid_rows = _exec_duckdb_json(
        paths,
        prelude,
        "SELECT session_id, forked_from_session_id, source_path FROM sessions "
        f"WHERE session_id = {sql_quote(session_id)} OR ya_session_id = {sql_quote(session_id)} "
        "ORDER BY has_events DESC LIMIT 1;",
    )
    target_sid = str(sid_rows[0]["session_id"]) if sid_rows else session_id

    if around_seq is not None:
        from_seq = max(1, around_seq - context)
        to_seq = around_seq + context

    clauses = [f"session_id = {sql_quote(target_sid)}"]
    if from_seq is not None:
        clauses.append(f"seq >= {int(from_seq)}")
    if to_seq is not None:
        clauses.append(f"seq <= {int(to_seq)}")
    if not include_thinking:
        clauses.append("kind != 'thinking'")

    sql = (
        "SELECT session_id, seq, turn_id, ts, harness, model, role, kind, "
        "tool_name, tool_call_id, is_error, text, text_truncated, "
        "source_path, source_byte_offset, source_byte_len, source_crc32 "
        f"FROM events WHERE {' AND '.join(clauses)} ORDER BY seq ASC LIMIT {int(limit)};"
    )
    rows = _exec_duckdb_json(paths, prelude, sql)
    _postprocess_read_rows(
        rows, max_chars=max_chars, full_raw=full_raw, warnings=warnings
    )

    if follow_fork and sid_rows and sid_rows[0].get("forked_from_session_id"):
        parent_id = str(sid_rows[0]["forked_from_session_id"])
        parent_rows, p_warn = read_session(
            paths,
            parent_id,
            include_thinking=include_thinking,
            max_chars=max_chars,
            limit=limit,
            full_raw=False,
            follow_fork=False,
            no_sync=True,
        )
        warnings.extend(p_warn)
        rows = parent_rows + rows

    return rows, warnings


def session_tree(
    paths: IndexPaths,
    session_id: str,
    *,
    no_sync: bool = False,
    fresh: bool = False,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Return fork/subagent lineage nodes around a session (accepts native or YA UUID)."""
    prelude, warnings, _ = _synced_views_prelude(paths, no_sync=no_sync, fresh=fresh)

    resolved = _exec_duckdb_json(
        paths,
        prelude,
        "SELECT session_id, ya_session_id FROM sessions "
        f"WHERE session_id = {sql_quote(session_id)} OR ya_session_id = {sql_quote(session_id)} "
        "ORDER BY has_events DESC LIMIT 1;",
    )
    lookup_sid = session_id
    if resolved and resolved[0].get("ya_session_id"):
        lookup_sid = str(resolved[0]["ya_session_id"])

    sql = (
        f"SELECT l.sid, l.depth, l.dir, s.session_id, s.harness, s.project_name, "
        f"COALESCE(NULLIF(s.custom_title, ''), s.title) AS title, s.started_at, s.ended_at "
        f"FROM session_lineage({sql_quote(lookup_sid)}) l "
        f"LEFT JOIN sessions s ON l.sid = s.session_id OR l.sid = s.ya_session_id "
        f"ORDER BY l.depth ASC, COALESCE(s.started_at, '') ASC;"
    )
    return _exec_duckdb_json(paths, prelude, sql), warnings


def run_sql(
    paths: IndexPaths,
    query: str,
    *,
    limit: int = 200,
    no_sync: bool = False,
    fresh: bool = False,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Execute a read-only DuckDB SQL query against the session views."""
    explain_prefix, select_sql = _readonly_select_sql(paths, query)
    prelude, warnings, _ = _synced_views_prelude(paths, no_sync=no_sync, fresh=fresh)
    exec_sql = (
        f"{explain_prefix}SELECT * FROM (\n{select_sql}\n) _q LIMIT {int(limit)};"
    )
    if explain_prefix:
        # DuckDB prints a plan as text even in JSON output mode.
        return [{"explain": _exec_duckdb_stdout(paths, prelude, exec_sql)}], warnings
    return _exec_duckdb_json(paths, prelude, exec_sql), warnings


def describe_schema(
    paths: IndexPaths, *, no_sync: bool = False, fresh: bool = False
) -> tuple[dict[str, Any], list[str]]:
    """Return table schemas, counts, freshness lag, and example SQL queries."""
    prelude, warnings, snapshot = _synced_views_prelude(
        paths, no_sync=no_sync, fresh=fresh
    )
    event_files, last_sync = snapshot.event_files, snapshot.last_sync

    counts = _exec_duckdb_json(
        paths,
        prelude,
        "SELECT "
        "(SELECT count(*) FROM sessions) AS session_count, "
        "(SELECT count(*) FROM events) AS event_count, "
        "(SELECT count(*) FROM session_edges) AS edge_count, "
        "(SELECT min(ts) FROM events WHERE ts IS NOT NULL) AS min_ts, "
        "(SELECT max(ts) FROM events WHERE ts IS NOT NULL) AS max_ts;",
    )
    by_harness = _exec_duckdb_json(
        paths,
        prelude,
        "SELECT harness, count(*) AS sessions, sum(event_count) AS events "
        "FROM sessions GROUP BY harness ORDER BY sessions DESC;",
    )
    lag_s = round(time.time() - last_sync, 1) if last_sync else None
    info = {
        "index_root": str(paths.root),
        "active_event_parquet_files": len(event_files),
        "last_sync_lag_seconds": lag_s,
        "counts": counts[0] if counts else {},
        "by_harness": by_harness,
        "tables": {
            "sessions": schema_column_names(SESSION_SCHEMA),
            "events": schema_column_names(EVENT_SCHEMA),
            "session_edges": schema_column_names(EDGE_SCHEMA),
        },
        "macros": ["session_lineage(session_id)"],
        "examples": [
            "SELECT harness, tool_name, count(*) AS n FROM events WHERE kind='tool_use' GROUP BY 1,2 ORDER BY 3 DESC LIMIT 20",
            "SELECT s.project_name, e.session_id, e.seq, e.ts FROM events e JOIN sessions s ON e.source_path = s.source_path WHERE e.is_error ORDER BY e.ts DESC LIMIT 20",
            "SELECT * FROM session_lineage('<session_id>')",
        ],
    }
    return info, warnings
