"""Opportunistic, read-only metadata enrichment from Yep Anywhere discovery.sqlite.

Never blocks or hard-fails if discovery.sqlite is absent, locked, or its schema
diverges from expected columns; returns warnings instead.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class YaEnrichment:
    """Best-effort session metadata and lineage edges read from YA discovery.sqlite."""

    by_path: dict[str, dict[str, Any]] = field(default_factory=dict)
    by_native_id: dict[tuple[str, str], dict[str, Any]] = field(default_factory=dict)
    catalog_sessions: list[dict[str, Any]] = field(default_factory=list)
    edges: list[dict[str, Any]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    source_mtime_ns: int = 0


def load_ya_enrichment(
    discovery_db: Path, *, timeout_seconds: float = 0.5
) -> YaEnrichment:
    """Read session identities, catalog rows, metadata, and edges from YA read-only."""
    result = YaEnrichment()
    if not discovery_db.is_file():
        return result
    try:
        result.source_mtime_ns = discovery_db.stat().st_mtime_ns
    except OSError as exc:
        result.warnings.append(f"ya_discovery_stat_failed: {exc}")
        return result

    conn: sqlite3.Connection | None = None
    try:
        uri = f"file:{discovery_db}?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=timeout_seconds)
        conn.row_factory = sqlite3.Row
        conn.execute(f"PRAGMA busy_timeout = {int(timeout_seconds * 1000)}")
    except sqlite3.Error as exc:
        result.warnings.append(f"ya_discovery_open_failed: {exc}")
        return result

    try:
        identities_by_native: dict[tuple[str, str], dict[str, Any]] = {}
        try:
            for row in conn.execute(
                "SELECT session_id, provider, project_id, created_at, native_family, native_id "
                "FROM session_identities"
            ):
                nf = row["native_family"]
                nid = row["native_id"]
                if nf and nid:
                    identities_by_native[(str(nf), str(nid))] = dict(row)
        except sqlite3.Error as exc:
            result.warnings.append(f"ya_session_identities_skipped: {exc}")

        metadata_by_sid: dict[str, dict[str, Any]] = {}
        try:
            for row in conn.execute(
                "SELECT session_id, provider, is_archived, is_starred, custom_title, "
                "parent_session_id, parent_session_kind, forked_from_session_id "
                "FROM session_metadata"
            ):
                metadata_by_sid[str(row["session_id"])] = dict(row)
        except sqlite3.Error as exc:
            result.warnings.append(f"ya_session_metadata_skipped: {exc}")

        try:
            for row in conn.execute(
                "SELECT family, native_id, project_path, project_name, provider, title, "
                "created_at, updated_at, location_kind, location_path, deleted "
                "FROM session_catalog WHERE deleted = 0"
            ):
                family = str(row["family"] or "")
                native_id = str(row["native_id"] or "")
                ident = identities_by_native.get((family, native_id), {})
                ya_sid = str(ident.get("session_id") or "")
                meta = metadata_by_sid.get(ya_sid, {}) if ya_sid else {}
                provider = str(
                    row["provider"]
                    or ident.get("provider")
                    or meta.get("provider")
                    or family
                )
                entry = {
                    "ya_session_id": ya_sid or None,
                    "native_id": native_id,
                    "harness": family,
                    "provider": provider,
                    "project_path": str(row["project_path"] or ""),
                    "project_name": str(row["project_name"] or ""),
                    "title": str(row["title"] or ""),
                    "custom_title": str(meta.get("custom_title") or ""),
                    "created_at": str(
                        row["created_at"] or ident.get("created_at") or ""
                    ),
                    "updated_at": str(row["updated_at"] or ""),
                    "location_kind": str(row["location_kind"] or ""),
                    "location_path": str(row["location_path"] or ""),
                    "parent_session_id": meta.get("parent_session_id"),
                    "parent_session_kind": meta.get("parent_session_kind"),
                    "forked_from_session_id": meta.get("forked_from_session_id"),
                    "is_archived": bool(meta.get("is_archived") or 0),
                    "is_starred": bool(meta.get("is_starred") or 0),
                }
                result.catalog_sessions.append(entry)
                loc = entry["location_path"]
                if loc:
                    result.by_path[loc] = entry
                    try:
                        resolved = str(Path(loc).resolve())
                        if resolved != loc:
                            result.by_path[resolved] = entry
                    except OSError:
                        pass
                if family and native_id:
                    result.by_native_id[(family, native_id)] = entry
        except sqlite3.Error as exc:
            result.warnings.append(f"ya_session_catalog_skipped: {exc}")

        try:
            for row in conn.execute(
                "SELECT type, source, target, active FROM session_relationship_edges"
            ):
                result.edges.append(
                    {
                        "parent_session_id": str(row["source"]),
                        "child_session_id": str(row["target"]),
                        "kind": str(row["type"]),
                        "active": bool(row["active"]),
                    }
                )
        except sqlite3.Error as exc:
            result.warnings.append(f"ya_relationship_edges_skipped: {exc}")

        # Add fork and parent/subagent edges from session_metadata if not already in edges
        seen_edges = {
            (e["parent_session_id"], e["child_session_id"], e["kind"])
            for e in result.edges
        }
        for sid, meta in metadata_by_sid.items():
            fork_from = meta.get("forked_from_session_id")
            if fork_from and (str(fork_from), sid, "fork") not in seen_edges:
                seen_edges.add((str(fork_from), sid, "fork"))
                result.edges.append(
                    {
                        "parent_session_id": str(fork_from),
                        "child_session_id": sid,
                        "kind": "fork",
                        "active": True,
                    }
                )
            parent_sid = meta.get("parent_session_id")
            parent_kind = str(meta.get("parent_session_kind") or "subagent")
            if parent_sid and (str(parent_sid), sid, parent_kind) not in seen_edges:
                seen_edges.add((str(parent_sid), sid, parent_kind))
                result.edges.append(
                    {
                        "parent_session_id": str(parent_sid),
                        "child_session_id": sid,
                        "kind": parent_kind,
                        "active": True,
                    }
                )
    finally:
        if conn is not None:
            conn.close()

    return result
