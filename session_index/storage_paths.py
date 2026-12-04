"""Filesystem path resolution and native transcript discovery for session_index."""

from __future__ import annotations

import getpass
import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from session_logs import claude_projects_dir, codex_sessions_dir

CODEX_ARCHIVED_DIR_NAME = "archived_sessions"


@dataclass(frozen=True)
class IndexPaths:
    """Resolved on-disk locations for the session index store and external inputs."""

    root: Path
    manifest_db: Path
    sync_lock: Path
    parquet_dir: Path
    months_dir: Path
    delta_dir: Path
    sessions_parquet: Path
    edges_parquet: Path
    ya_discovery_db: Path
    duckdb_bin: str


def default_index_root() -> Path:
    """Choose the default local storage directory for the session index."""
    override = os.environ.get("AGENT_SESSIONS_INDEX_DIR", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    local_user = Path("/local") / getpass.getuser()
    if local_user.is_dir() and os.access(local_user, os.W_OK):
        return local_user / "agent-sessions"
    xdg_data = os.environ.get("XDG_DATA_HOME", "").strip()
    base = Path(xdg_data).expanduser() if xdg_data else Path.home() / ".local" / "share"
    return base / "agent-sessions"


def antigravity_brain_dir() -> Path:
    """Return the Antigravity CLI brain directory containing session transcripts."""
    override = os.environ.get("ANTIGRAVITY_BRAIN_DIR", "").strip()
    if override:
        return Path(override).expanduser()
    return Path.home() / ".gemini" / "antigravity-cli" / "brain"


def default_ya_discovery_db() -> Path:
    """Return the Yep Anywhere discovery.sqlite path if configured or present."""
    override = os.environ.get("YA_DISCOVERY_DB", "").strip()
    if override:
        return Path(override).expanduser()
    return Path.home() / ".yep-anywhere" / "discovery.sqlite"


def resolve_duckdb_bin() -> str:
    """Locate the duckdb CLI executable."""
    override = os.environ.get("DUCKDB_BIN", "").strip()
    if override:
        return override
    found = shutil.which("duckdb")
    if found:
        return found
    local_bin = Path.home() / ".local" / "bin" / "duckdb"
    if local_bin.is_file():
        return str(local_bin)
    raise FileNotFoundError(
        "duckdb executable not found on PATH or ~/.local/bin/duckdb; install duckdb or set DUCKDB_BIN"
    )


def resolve_index_paths(
    root: Path | None = None,
    *,
    ya_discovery_db: Path | None = None,
    duckdb_bin: str | None = None,
) -> IndexPaths:
    """Build all resolved storage paths for the session index."""
    base = (root or default_index_root()).expanduser().resolve()
    parquet_dir = base / "parquet"
    return IndexPaths(
        root=base,
        manifest_db=base / "manifest.sqlite",
        sync_lock=base / "sync.lock",
        parquet_dir=parquet_dir,
        months_dir=parquet_dir / "months",
        delta_dir=parquet_dir / "delta",
        sessions_parquet=parquet_dir / "sessions.parquet",
        edges_parquet=parquet_dir / "edges.parquet",
        ya_discovery_db=(ya_discovery_db or default_ya_discovery_db()).expanduser(),
        duckdb_bin=duckdb_bin or resolve_duckdb_bin(),
    )


def discover_transcript_files(
    *,
    claude_dir: Path | None = None,
    codex_dir: Path | None = None,
    antigravity_dir: Path | None = None,
    since_mtime: float = 0.0,
) -> list[tuple[str, Path]]:
    """Discover native transcript JSONL files across Claude, Codex, and Antigravity.

    When `since_mtime > 0`, prunes date-partitioned Codex directories older than
    the cutoff while still scanning recently modified directories. Archived
    Codex rollouts are read from `archived_sessions/` beside `codex_dir`.
    """
    discovered: list[tuple[str, Path]] = []

    c_dir = claude_dir if claude_dir is not None else claude_projects_dir()
    if c_dir.is_dir():
        for proj_entry in _scandir_safe(c_dir):
            if not proj_entry.is_dir(follow_symlinks=False):
                continue
            for entry in _scandir_safe(Path(proj_entry.path)):
                if entry.name.endswith(".jsonl") and entry.is_file(
                    follow_symlinks=False
                ):
                    discovered.append(("claude", Path(entry.path)))

    x_dir = codex_dir if codex_dir is not None else codex_sessions_dir()
    if x_dir.is_dir():
        for year_entry in _scandir_safe(x_dir):
            if not year_entry.is_dir(follow_symlinks=False):
                continue
            for month_entry in _scandir_safe(Path(year_entry.path)):
                if not month_entry.is_dir(follow_symlinks=False):
                    continue
                for day_entry in _scandir_safe(Path(month_entry.path)):
                    if not day_entry.is_dir(follow_symlinks=False):
                        continue
                    if since_mtime > 0:
                        try:
                            if day_entry.stat().st_mtime < since_mtime - 86400:
                                continue
                        except OSError:
                            continue
                    for entry in _scandir_safe(Path(day_entry.path)):
                        if entry.name.endswith(".jsonl") and entry.is_file(
                            follow_symlinks=False
                        ):
                            discovered.append(("codex", Path(entry.path)))
    # Archiving moves a rollout out of its dated directory into this flat one.
    for entry in _scandir_safe(x_dir.parent / CODEX_ARCHIVED_DIR_NAME):
        if entry.name.endswith(".jsonl") and entry.is_file(follow_symlinks=False):
            discovered.append(("codex", Path(entry.path)))

    a_dir = antigravity_dir if antigravity_dir is not None else antigravity_brain_dir()
    if a_dir.is_dir():
        for conv_entry in _scandir_safe(a_dir):
            if not conv_entry.is_dir(follow_symlinks=False):
                continue
            transcript = (
                Path(conv_entry.path)
                / ".system_generated"
                / "logs"
                / "transcript.jsonl"
            )
            if transcript.is_file():
                discovered.append(("antigravity", transcript))

    discovered.sort(key=lambda item: str(item[1]))
    return discovered


def _scandir_safe(path: Path) -> list[os.DirEntry[str]]:
    try:
        with os.scandir(path) as it:
            return list(it)
    except OSError:
        return []
