"""Canonical claim-provenance resolution for talk_build (topics/claim-provenance.md).

Reuses the exact citation syntax and resolution contract of `scripts/claim-refs`:
- Inline HTML comments: `<!-- ref: locator1; locator2; prose note -->`
  (accepting `ref:`, `refs:`, `run:`, `runs:`), plus `# ref: ...` inside YAML
  chart blocks.
- Canonical sibling riders: `<stem>.repro.md` (reproduction records, commands,
  run refs, SHAs) and `<stem>.trims.md` (trimmed/removed detail excluded from
  slides).
- Local-only resolution (100% zero-network): resolves `<experiment>/<run-id>`
  against `runs/aim/` (via `artifact_meta.aim_read_roots` when available) and
  relative paths against the citing file's directory, ancestors up to the Git
  root, and each level's `evidence/` directory, reading `.meta.json` / `.meta.md`
  sidecars to classify provenance levels (`run-record`, `meta-md`, `no-producer`,
  `record-missing`, `unresolved`, `ambiguous`, `no-locator`).
"""

from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

CITATION_COMMENT = re.compile(
    r"<!--\s*(?:ref|refs|run|runs)\s*:(.*?)-->", re.DOTALL | re.IGNORECASE
)
YAML_REF_LINE = re.compile(r"(?m)^\s*#\s*(?:ref|refs|run|runs)\s*:\s*(.+?)\s*$")
RUN_REF = re.compile(r"(?<![\w./-])([a-z0-9][a-z0-9._-]*)/(\d{8}T\d{6}Z)(?![\w])")
RUN_REF_EXACT = re.compile(r"[a-z0-9][a-z0-9._-]*/\d{8}T\d{6}Z")
FILE_EXTENSION = re.compile(r"\.[A-Za-z0-9]{1,6}$")
GLOB_CHARS = re.compile(r"[*?\[]")
BRACE_GROUP = re.compile(r"\{([^{},]*(?:,[^{},]*)+)\}")
HEADING_RE = re.compile(r"^(#{1,3})\s+(.+?)\s*$")
HEADING_ID_RE = re.compile(r"\{[^}]*#([A-Za-z][A-Za-z0-9_-]*)[^}]*\}")
COMMIT_RE = re.compile(r"\bcommit\s*[:=]\s*`?([0-9a-f]{7,40})`?", re.IGNORECASE)

PROVENANCE_LEVELS = (
    "run-record",
    "meta-md",
    "no-producer",
    "record-missing",
    "unresolved",
    "ambiguous",
    "no-locator",
)


class EvidenceError(ValueError):
    """A provenance rider could not be read."""


@dataclass(frozen=True)
class Entry:
    """One evidence, reproduction, or trimmed-detail item for Review mode & Evidence view."""

    id: str
    beat: str  # beat id, or "" if deck-wide
    target: str  # stage element id (or "" to bind to the beat's picture)
    kind: str  # "citation" | "repro" | "trim"
    status: str  # canonical provenance level, or "repro" / "trim"
    locators: tuple[str, ...] = ()
    resolved_path: str = ""
    run: str = ""
    commit: str = ""
    command: str = ""
    note: str = ""
    detail: str = ""
    raw: str = ""

    def data(self) -> dict:
        return {
            "id": self.id,
            "beat": self.beat,
            "target": self.target,
            "kind": self.kind,
            "status": self.status,
            "locators": list(self.locators),
            "resolvedPath": self.resolved_path,
            "run": self.run,
            "commit": self.commit,
            "command": self.command,
            "note": self.note,
            "detail": self.detail,
            "raw": self.raw,
        }


def repro_path(talk_path: Path) -> Path:
    return talk_path.with_name(talk_path.stem + ".repro.md")


def trims_path(talk_path: Path) -> Path:
    return talk_path.with_name(talk_path.stem + ".trims.md")


def _clean_token(token: str) -> str:
    return token.strip("`'\"").lstrip("(").rstrip(".,:;)")


def _looks_like_locator(token: str) -> bool:
    bare = token.split("#", 1)[0]
    return bool(
        RUN_REF_EXACT.fullmatch(bare) or "/" in bare or FILE_EXTENSION.search(bare)
    )


def _expand_braces(token: str) -> list[str]:
    match = BRACE_GROUP.search(token)
    if not match:
        return [token]
    head, tail = token[: match.start()], token[match.end() :]
    return [head + option + tail for option in match.group(1).split(",")]


def _project_root(path: Path) -> Path:
    directory = path if path.is_dir() else path.parent
    try:
        proc = subprocess.run(
            ["git", "-C", str(directory), "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            check=False,
            timeout=5,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return Path(proc.stdout.strip()).resolve()
    except OSError:
        pass
    return directory.resolve()


def _aim_roots(root: Path) -> list[Path]:
    try:
        from artifact_meta import aim_read_roots

        return list(aim_read_roots(repo_root=root))
    except Exception:
        cand = root / "runs" / "aim"
        return [cand] if cand.is_dir() else []


def _ancestors_to_root(directory: Path, root: Path) -> list[Path]:
    chain = [directory]
    cur = directory
    while cur != root and root in cur.parents:
        cur = cur.parent
        chain.append(cur)
    return chain


def _matches_under(bases: list[Path], bare: str) -> list[Path]:
    """Match a relative path or glob in priority order; stop at the first level that hits."""
    if Path(bare).is_absolute():
        p = Path(bare)
        if GLOB_CHARS.search(bare):
            parent = p.parent
            return sorted(parent.glob(p.name)) if parent.is_dir() else []
        return [p.resolve()] if p.exists() else []
    for base in bases:
        if GLOB_CHARS.search(bare):
            if base.is_dir():
                hits = sorted(h.resolve() for h in base.glob(bare))
                if hits:
                    return hits
        elif (base / bare).exists():
            return [(base / bare).resolve()]
    return []


def _find_run_record(read_roots: list[Path], ref: str) -> Path | None:
    if "/" not in ref:
        return None
    experiment, run_id = ref.split("/", 1)
    for read_root in read_roots:
        candidate = read_root / experiment / "runs" / f"{run_id}.json"
        if candidate.is_file():
            return candidate
    return None


def _read_run_meta(record_path: Path) -> tuple[str, str]:
    """Extract (commit, command) from an Aim run record JSON if readable."""
    try:
        data = json.loads(record_path.read_text(encoding="utf-8"))
    except Exception:
        return "", ""
    if not isinstance(data, dict):
        return "", ""
    params = data.get("params") if isinstance(data.get("params"), dict) else {}
    machine = params.get("machine") if isinstance(params.get("machine"), dict) else {}
    p_cmd = params.get("command") if isinstance(params.get("command"), dict) else {}
    git = data.get("git") if isinstance(data.get("git"), dict) else {}
    commit = str(
        data.get("commit")
        or data.get("git_commit")
        or git.get("commit", "")
        or machine.get("git_commit", "")
        or ""
    ).strip()
    cmd = data.get("command") or data.get("cmd") or p_cmd.get("argv") or ""
    if isinstance(cmd, list):
        cmd = " ".join(str(x) for x in cmd)
    return commit[:12], str(cmd).strip()[:160]


def _read_sidecar(path: Path) -> tuple[str, str, str]:
    """Return (run_ref, commit, command) from `<file>.meta.json` (or inside a dir) when present."""
    candidates = [path.with_name(path.name + ".meta.json")]
    if path.is_dir():
        candidates.insert(0, path / ".meta.json")
        candidates.append(path / "meta.json")
    sidecar = next((c for c in candidates if c.is_file()), None)
    if sidecar is None:
        return "", "", ""
    try:
        data = json.loads(sidecar.read_text(encoding="utf-8"))
    except Exception:
        return "", "", ""
    if not isinstance(data, dict):
        return "", "", ""
    run = ""
    experiment = data.get("experiment")
    run_id = data.get("agentctl_run_id")
    if experiment and run_id:
        run = f"{experiment}/{run_id}"
    elif dump := data.get("run_dump"):
        p = Path(dump)
        if len(p.parts) >= 3:
            run = f"{p.parts[-3]}/{p.stem}"
    commit = str(data.get("commit") or data.get("git_commit") or "").strip()[:12]
    cmd = data.get("command") or data.get("cmd") or ""
    if isinstance(cmd, list):
        cmd = " ".join(str(x) for x in cmd)
    return run, commit, str(cmd).strip()[:160]


def _has_meta_md(target: Path) -> bool:
    cands = [target.with_name(target.name + ".meta.md")]
    if target.suffix:
        cands.append(target.with_suffix(".meta.md"))
    if target.is_dir():
        cands.append(target / ".meta.md")
    return any(c.is_file() for c in cands)


def _resolve_locator(
    locator: str,
    citing_dir: Path,
    root: Path,
    read_roots: list[Path],
    sibling_dir: Path | None,
) -> tuple[str, str, str, str, str, Path | None]:
    """Resolve one locator -> (status, rel_path, run_ref, commit, command, next_sibling)."""
    bare = locator.split("#", 1)[0]
    if RUN_REF_EXACT.fullmatch(bare):
        rec = _find_run_record(read_roots, bare)
        if rec:
            commit, cmd = _read_run_meta(rec)
            rel = _rel(rec, root)
            return "run-record", rel, bare, commit, cmd, rec.parent
        return "record-missing", "", bare, "", "", sibling_dir

    # Path resolution: nearest sibling match wins, then citing_dir..root (plus evidence/).
    bases: list[Path] = []
    if sibling_dir is not None:
        bases.extend(_ancestors_to_root(sibling_dir, root))
    for anc in _ancestors_to_root(citing_dir, root):
        bases.append(anc)
        bases.append(anc / "evidence")
    ordered_bases = list(dict.fromkeys(bases))
    found = _matches_under(ordered_bases, bare)
    if not found:
        return "unresolved", "", "", "", "", sibling_dir
    if len(found) > 1 and not GLOB_CHARS.search(bare):
        first = found[0]
        return "ambiguous", _rel(first, root), "", "", "", first.parent

    target = found[0]
    rel = _rel(target, root)
    run, commit, cmd = _read_sidecar(target)
    if run:
        rec = _find_run_record(read_roots, run)
        if rec:
            r_commit, r_cmd = _read_run_meta(rec)
            return (
                "run-record",
                rel,
                run,
                commit or r_commit,
                cmd or r_cmd,
                target.parent,
            )
        return "record-missing", rel, run, commit, cmd, target.parent
    if _has_meta_md(target):
        return "meta-md", rel, "", commit, cmd, target.parent
    return "no-producer", rel, "", commit, cmd, target.parent


def _rel(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root))
    except ValueError:
        return str(path)


def parse_citation_body(body: str) -> tuple[list[str], str]:
    """Split a `<!-- ref: ... -->` body into (locators, prose_note) per claim-provenance.md."""
    cleaned = " ".join(body.split())
    locators: list[str] = []
    notes: list[str] = []
    seen: set[str] = set()
    for index, item in enumerate(cleaned.split(";")):
        part = item.strip()
        if not part:
            continue
        words = part.split()
        token = _clean_token(words[0]) if words else ""
        if index == 0 and not _looks_like_locator(token):
            notes.append(part)
            continue
        if token and _looks_like_locator(token):
            for loc in _expand_braces(token):
                if loc not in seen:
                    seen.add(loc)
                    locators.append(loc)
            rest = part[len(words[0]) :].strip()
            if rest:
                notes.append(rest)
        else:
            notes.append(part)
    for run in RUN_REF.finditer(cleaned):
        ref = f"{run.group(1)}/{run.group(2)}"
        if ref not in seen:
            seen.add(ref)
            locators.append(ref)
    return locators, "; ".join(notes)


def _parse_rider_sections(
    path: Path,
    kind: str,
    beat_ids: set[str],
    title_to_id: dict[str, str],
    read_roots: list[Path],
) -> list[Entry]:
    """Parse canonical sibling `<stem>.repro.md` or `<stem>.trims.md` into Entries."""
    if not path.is_file():
        return []
    text = path.read_text(encoding="utf-8")
    sections: list[tuple[str, str, list[str]]] = []
    cur_beat = ""
    cur_heading = ""
    cur_lines: list[str] = []
    in_fence = False

    def flush() -> None:
        body = "\n".join(cur_lines).strip()
        if not (cur_heading or body):
            return
        sections.append((cur_beat, cur_heading, [body]))

    for line in text.splitlines():
        if re.match(r"^\s*(?:```|~~~)", line):
            in_fence = not in_fence
            cur_lines.append(line)
            continue
        if in_fence:
            cur_lines.append(line)
            continue
        m = HEADING_RE.match(line)
        if m and len(m.group(1)) == 2:
            flush()
            raw_h = m.group(2).strip()
            hm = HEADING_ID_RE.search(raw_h)
            bid = ""
            if hm and hm.group(1) in beat_ids:
                bid = hm.group(1)
            else:
                m_hash = re.match(r"^#([A-Za-z][A-Za-z0-9_-]*)\b", raw_h)
                if m_hash and m_hash.group(1) in beat_ids:
                    bid = m_hash.group(1)
                else:
                    clean_h = HEADING_ID_RE.sub("", raw_h).strip().lower()
                    bid = title_to_id.get(clean_h, "")
            cur_beat = bid
            cur_heading = HEADING_ID_RE.sub("", raw_h).strip()
            cur_lines = []
        elif m and len(m.group(1)) == 1 and not sections and not cur_lines:
            continue
        else:
            cur_lines.append(line)
    flush()

    out: list[Entry] = []
    for idx, (bid, heading, body_parts) in enumerate(sections, 1):
        body = body_parts[0]
        runs = tuple(
            dict.fromkeys(f"{m.group(1)}/{m.group(2)}" for m in RUN_REF.finditer(body))
        )
        cm = COMMIT_RE.search(body)
        commit = cm.group(1) if cm else ""
        status = kind
        if kind == "repro" and runs:
            missing = [r for r in runs if _find_run_record(read_roots, r) is None]
            status = "record-missing" if missing else "run-record"
        eid = f"{kind}-{bid or 'deck'}-{idx}"
        out.append(
            Entry(
                id=eid,
                beat=bid,
                target="",
                kind=kind,
                status=status,
                locators=runs,
                resolved_path=path.name,
                run=runs[0] if runs else "",
                commit=commit,
                note=heading,
                detail=body,
                raw=body,
            )
        )
    return out


def collect(talk_path: Path, beats: list) -> tuple[Entry, ...]:
    """Collect and resolve all canonical claim-provenance evidence for a deck."""
    root = _project_root(talk_path)
    citing_dir = talk_path.parent.resolve()
    read_roots = _aim_roots(root)
    entries: list[Entry] = []

    for beat in beats:
        raw_refs: list[tuple[str, str]] = [(r, "") for r in beat.refs]
        for fig in beat.figures():
            if fig.chart and getattr(fig, "source", ""):
                for m in YAML_REF_LINE.finditer(fig.source):
                    raw_refs.append((m.group(1).strip(), fig.id or ""))

        for idx, (ref_body, explicit_target) in enumerate(raw_refs, 1):
            locators, note = parse_citation_body(ref_body)
            if not locators:
                entries.append(
                    Entry(
                        id=f"ref-{beat.id}-{idx}",
                        beat=beat.id,
                        target=explicit_target,
                        kind="citation",
                        status="no-locator",
                        note=note or ref_body.strip(),
                        raw=ref_body.strip(),
                    )
                )
                continue
            sibling_dir: Path | None = None
            for l_idx, loc in enumerate(locators, 1):
                status, rel, run, commit, cmd, sibling_dir = _resolve_locator(
                    loc, citing_dir, root, read_roots, sibling_dir
                )
                eid = (
                    f"ref-{beat.id}-{idx}"
                    if len(locators) == 1
                    else f"ref-{beat.id}-{idx}-{l_idx}"
                )
                entries.append(
                    Entry(
                        id=eid,
                        beat=beat.id,
                        target=explicit_target,
                        kind="citation",
                        status=status,
                        locators=(loc,),
                        resolved_path=rel,
                        run=run,
                        commit=commit,
                        command=cmd,
                        note=note if l_idx == 1 else "",
                        raw=ref_body.strip(),
                    )
                )

    beat_ids = {b.id for b in beats}
    title_to_id = {b.title_text.strip().lower(): b.id for b in beats}
    entries.extend(
        _parse_rider_sections(
            repro_path(talk_path), "repro", beat_ids, title_to_id, read_roots
        )
    )
    entries.extend(
        _parse_rider_sections(
            trims_path(talk_path), "trim", beat_ids, title_to_id, read_roots
        )
    )
    return tuple(entries)
