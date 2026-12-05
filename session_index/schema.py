"""Canonical DuckDB/Parquet table schemas and SQL literal helpers."""

from __future__ import annotations

import re
from datetime import datetime, timezone

_CANONICAL_TS_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z")


def canonical_utc_ts(raw: str) -> str:
    """Normalize an ISO-8601 timestamp to `YYYY-MM-DDTHH:MM:SS.mmmZ` (UTC).

    Every stored or compared timestamp takes this fixed-width form so that
    string order is instant order. A value without a zone is read as UTC; a
    value that is not an ISO-8601 instant yields "". A value already in the
    canonical shape is returned as given, its fields unchecked.
    """
    if _CANONICAL_TS_RE.fullmatch(raw):
        return raw
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        return ""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    utc = dt.astimezone(timezone.utc)
    return utc.strftime("%Y-%m-%dT%H:%M:%S.") + f"{utc.microsecond // 1000:03d}Z"


EVENT_SCHEMA: tuple[tuple[str, str], ...] = (
    ("session_id", "VARCHAR"),
    ("seq", "INTEGER"),
    ("turn_id", "INTEGER"),
    ("parent_event_id", "VARCHAR"),
    ("is_active_branch", "BOOLEAN"),
    ("ts", "VARCHAR"),
    ("harness", "VARCHAR"),
    ("provider", "VARCHAR"),
    ("model", "VARCHAR"),
    ("role", "VARCHAR"),
    ("kind", "VARCHAR"),
    ("tool_name", "VARCHAR"),
    ("tool_call_id", "VARCHAR"),
    ("is_error", "BOOLEAN"),
    ("text", "VARCHAR"),
    ("text_truncated", "BOOLEAN"),
    ("source_byte_offset", "BIGINT"),
    ("source_byte_len", "INTEGER"),
    ("source_crc32", "BIGINT"),
    ("source_path", "VARCHAR"),
    ("file_gen", "INTEGER"),
)

SESSION_SCHEMA: tuple[tuple[str, str], ...] = (
    ("session_id", "VARCHAR"),
    ("native_id", "VARCHAR"),
    ("ya_session_id", "VARCHAR"),
    ("harness", "VARCHAR"),
    ("provider", "VARCHAR"),
    ("model", "VARCHAR"),
    ("project_path", "VARCHAR"),
    ("project_name", "VARCHAR"),
    ("title", "VARCHAR"),
    ("custom_title", "VARCHAR"),
    ("parent_session_id", "VARCHAR"),
    ("forked_from_session_id", "VARCHAR"),
    ("is_archived", "BOOLEAN"),
    ("is_starred", "BOOLEAN"),
    ("started_at", "VARCHAR"),
    ("ended_at", "VARCHAR"),
    ("turn_count", "INTEGER"),
    ("event_count", "INTEGER"),
    ("indexed_bytes", "BIGINT"),
    ("source_path", "VARCHAR"),
    ("has_events", "BOOLEAN"),
)

EDGE_SCHEMA: tuple[tuple[str, str], ...] = (
    ("parent_session_id", "VARCHAR"),
    ("child_session_id", "VARCHAR"),
    ("kind", "VARCHAR"),
    ("active", "BOOLEAN"),
)


def sql_quote(value: str) -> str:
    """Return a single-quoted DuckDB string literal."""
    return "'" + value.replace("'", "''") + "'"


def columns_map_sql(schema: tuple[tuple[str, str], ...]) -> str:
    """Build a DuckDB `columns={...}` struct literal from a canonical schema tuple."""
    entries = ", ".join(f"'{col}':'{dtype}'" for col, dtype in schema)
    return "{" + entries + "}"


def empty_select_sql(schema: tuple[tuple[str, str], ...]) -> str:
    """Build a zero-row typed SELECT statement matching `schema`."""
    cols = ", ".join(f"CAST(NULL AS {dtype}) AS {col}" for col, dtype in schema)
    return f"SELECT {cols} WHERE FALSE"


def schema_column_names(schema: tuple[tuple[str, str], ...]) -> list[str]:
    """Return ordered column names for `describe_schema`."""
    return [col for col, _ in schema]
