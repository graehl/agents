"""Read-only DuckDB query interface over the Parquet session index."""

from __future__ import annotations

import json
import re
import sqlite3
import subprocess
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from session_index.indexer import sync_index
from session_index.parsers import read_raw_record_at_offset
from session_index.schema import (
    EDGE_SCHEMA,
    EVENT_SCHEMA,
    SESSION_SCHEMA,
    empty_select_sql,
    schema_column_names,
    sql_quote,
)
from session_index.storage_paths import IndexPaths

_DURATION_RE = re.compile(r"^(\d+(?:\.\d+)?)([smhdw])$", re.IGNORECASE)
_ISO_DATE_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?)?$"
)
_READONLY_WRAP_PREFIXES = ("SELECT", "WITH", "VALUES", "FROM")
_READONLY_DIRECT_PREFIXES = ("DESCRIBE", "SHOW", "SUMMARIZE", "EXPLAIN")
_SQL_COMMENT_OR_STR_RE = re.compile(
    r"'([^']|'')*'|\"([^\"]|\"\")*\"|--[^\n]*|/\*.*?\*/", re.DOTALL
)


def parse_since_iso(value: str) -> str:
    """Convert a relative duration (e.g. '7d', '12h') or ISO date into an ISO-8601 UTC string."""
    raw = value.strip()
    match = _DURATION_RE.match(raw)
    if match:
        amount = float(match.group(1))
        unit = match.group(2).lower()
        mult = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}[unit]
        dt = datetime.now(timezone.utc) - timedelta(seconds=amount * mult)
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    if _ISO_DATE_RE.match(raw):
        return raw
    raise ValueError(
        f"Invalid --since value {value!r}: expected a duration like 7d/12h or ISO date YYYY-MM-DD"
    )


def _contains_ci(col_sql: str, needle: str) -> str:
    return f"contains(lower(COALESCE({col_sql}, '')), lower({sql_quote(needle)}))"


def _contains_cs(col_sql: str, needle: str) -> str:
    return f"contains(COALESCE({col_sql}, ''), {sql_quote(needle)})"


def _active_snapshot(paths: IndexPaths) -> tuple[list[str], float, dict[str, int]]:
    """Read exact active Parquet file list and freshness metadata from manifest.sqlite."""
    if not paths.manifest_db.is_file():
        return [], 0.0, {}
    conn = sqlite3.connect(f"file:{paths.manifest_db}?mode=ro", uri=True, timeout=2.0)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            "SELECT path FROM parquet_files WHERE retired_at IS NULL ORDER BY generation, path"
        ).fetchall()
        files = [str(r["path"]) for r in rows if Path(r["path"]).is_file()]
        meta = conn.execute(
            "SELECT value FROM meta WHERE key = 'last_sync_ts'"
        ).fetchone()
        last_sync = float(meta["value"]) if meta else 0.0
        gen_map = {
            str(r["source_path"]): int(r["file_gen"])
            for r in conn.execute("SELECT source_path, file_gen FROM files")
        }
        return files, last_sync, gen_map
    finally:
        conn.close()


def _views_prelude_sql(
    paths: IndexPaths,
    event_files: list[str],
    gen_map: dict[str, int] | None = None,
) -> str:
    """Build DuckDB TEMP VIEWs over the exact active Parquet files + lineage macro."""
    if event_files:
        flist = "[" + ", ".join(sql_quote(p) for p in event_files) + "]"
        superseded = {sp: g for sp, g in (gen_map or {}).items() if g > 1}
        if superseded:
            predicates = " AND ".join(
                f"(source_path != {sql_quote(sp)} OR file_gen = {int(g)})"
                for sp, g in superseded.items()
            )
            events_view = (
                f"CREATE TEMP VIEW events AS SELECT * FROM read_parquet({flist}) "
                f"WHERE {predicates};"
            )
        else:
            events_view = (
                f"CREATE TEMP VIEW events AS SELECT * FROM read_parquet({flist});"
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


def _exec_duckdb_json(
    paths: IndexPaths, prelude: str, query_sql: str
) -> list[dict[str, Any]]:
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
    out = proc.stdout.strip()
    if not out:
        return []
    return json.loads(out)


def _maybe_sync(
    paths: IndexPaths, *, no_sync: bool = False, fresh: bool = False
) -> list[str]:
    if no_sync:
        return []
    rep = sync_index(paths, force=fresh)
    return rep.warnings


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


def _validate_readonly_sql(query: str) -> tuple[str, bool]:
    """Validate that `query` is a single read-only SQL statement.

    Returns `(cleaned_sql, should_wrap_limit)`.
    """
    stripped = query.strip()
    if not stripped:
        raise ValueError("SQL query must not be empty")
    no_trailing_semi = stripped.rstrip(";").strip()
    # Check for embedded semicolons outside string literals and comments.
    scrubbed = _SQL_COMMENT_OR_STR_RE.sub(" ", no_trailing_semi)
    if ";" in scrubbed:
        raise ValueError(
            "Multiple SQL statements are not allowed in read-only sessions sql"
        )
    first_token = (
        scrubbed.lstrip().split(None, 1)[0].upper() if scrubbed.strip() else ""
    )
    if first_token in _READONLY_WRAP_PREFIXES:
        return no_trailing_semi, True
    if first_token in _READONLY_DIRECT_PREFIXES:
        return no_trailing_semi, False
    raise ValueError(
        f"Only read-only queries ({', '.join(_READONLY_WRAP_PREFIXES + _READONLY_DIRECT_PREFIXES)}) "
        f"are allowed; got {first_token!r}"
    )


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
    warnings = _maybe_sync(paths, no_sync=no_sync, fresh=fresh)
    event_files, _, gen_map = _active_snapshot(paths)
    prelude = _views_prelude_sql(paths, event_files, gen_map)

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

    warnings = _maybe_sync(paths, no_sync=no_sync, fresh=fresh)
    event_files, _, gen_map = _active_snapshot(paths)
    prelude = _views_prelude_sql(paths, event_files, gen_map)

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
        if full_raw and row.get("source_path") and row.get("source_byte_len"):
            sp = Path(str(row["source_path"]))
            if sp.is_file():
                try:
                    row["raw_record"] = read_raw_record_at_offset(
                        sp, int(row["source_byte_offset"]), int(row["source_byte_len"])
                    )
                except OSError as exc:
                    warnings.append(f"raw_read_failed: {exc}")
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
    warnings = _maybe_sync(paths, no_sync=no_sync, fresh=fresh)
    event_files, _, gen_map = _active_snapshot(paths)
    prelude = _views_prelude_sql(paths, event_files, gen_map)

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
        "source_path, source_byte_offset, source_byte_len "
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
    warnings = _maybe_sync(paths, no_sync=no_sync, fresh=fresh)
    event_files, _, gen_map = _active_snapshot(paths)
    prelude = _views_prelude_sql(paths, event_files, gen_map)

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
    cleaned, should_wrap = _validate_readonly_sql(query)
    warnings = _maybe_sync(paths, no_sync=no_sync, fresh=fresh)
    event_files, _, gen_map = _active_snapshot(paths)
    prelude = _views_prelude_sql(paths, event_files, gen_map)
    if should_wrap:
        exec_sql = f"SELECT * FROM (\n{cleaned}\n) _q LIMIT {int(limit)};"
    else:
        exec_sql = f"{cleaned};"
    return _exec_duckdb_json(paths, prelude, exec_sql), warnings


def describe_schema(
    paths: IndexPaths, *, no_sync: bool = False, fresh: bool = False
) -> tuple[dict[str, Any], list[str]]:
    """Return table schemas, counts, freshness lag, and example SQL queries."""
    warnings = _maybe_sync(paths, no_sync=no_sync, fresh=fresh)
    event_files, last_sync, gen_map = _active_snapshot(paths)
    prelude = _views_prelude_sql(paths, event_files, gen_map)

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
