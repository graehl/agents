"""DuckDB + Parquet index over multi-harness agent session transcripts."""

from session_index.indexer import SyncReport, compact_index, sync_index
from session_index.query import (
    describe_schema,
    list_sessions,
    read_session,
    run_sql,
    search_events,
    session_tree,
)
from session_index.storage_paths import IndexPaths, resolve_index_paths

__all__ = [
    "IndexPaths",
    "SyncReport",
    "compact_index",
    "describe_schema",
    "list_sessions",
    "read_session",
    "resolve_index_paths",
    "run_sql",
    "search_events",
    "session_tree",
    "sync_index",
]
