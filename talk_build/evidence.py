"""Optional sibling evidence/provenance rider (`talk.evidence.yaml`).

Auto-discovered beside `talk.md` when present; 100% optional so existing talks
without a rider build unchanged. Holds rich provenance and trimmed detail
behind claims and numbers (runs, commit SHA, metric, split, caveats, links)
for Review mode popovers and the dedicated Evidence view.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

RIDER_NAME = "talk.evidence.yaml"
STATUSES = ("verified", "caveat", "tbd", "hypothesis")
ENTRY_KEYS = {
    "id",
    "beat",
    "target",
    "claim",
    "runs",
    "commit",
    "metric",
    "split",
    "caveat",
    "detail",
    "url",
    "status",
}
TOP_KEYS = {"entries"}


def _safe_url(url: str) -> bool:
    """Allow http(s):// (any case) or relative paths, rejecting // and other schemes."""
    if url.startswith("//"):
        return False
    low = url.lower()
    if low.startswith(("http://", "https://")):
        return True
    first = url.split("/", 1)[0]
    return ":" not in first


def _opt_str(item: dict, key: str, ident: str, *, strict: bool = False) -> str:
    val = item.get(key)
    if val is None:
        return ""
    if strict and not isinstance(val, str):
        raise EvidenceError(
            f"{RIDER_NAME}: {ident}: {key} must be a string (quote numeric-looking SHAs like '01234567')"
        )
    return str(val).strip()


class EvidenceError(ValueError):
    """The sibling talk.evidence.yaml rider is malformed."""


@dataclass(frozen=True)
class Entry:
    id: str
    beat: str = ""
    target: str = ""  # optional target id (defaults to id when not given)
    claim: str = ""
    runs: tuple[str, ...] = ()
    commit: str = ""
    metric: str = ""
    split: str = ""
    caveat: str = ""
    detail: str = ""
    url: str = ""
    status: str = "verified"

    def data(self) -> dict:
        return {
            "id": self.id,
            "beat": self.beat,
            "target": self.target or self.id,
            "claim": self.claim,
            "runs": list(self.runs),
            "commit": self.commit,
            "metric": self.metric,
            "split": self.split,
            "caveat": self.caveat,
            "detail": self.detail,
            "url": self.url,
            "status": self.status,
        }


def rider_path(talk_path: Path) -> Path:
    return talk_path.with_name(RIDER_NAME)


def load(talk_path: Path) -> tuple[Entry, ...]:
    """Load `talk.evidence.yaml` beside `talk.md`, or return () when absent."""
    path = rider_path(talk_path)
    if not path.is_file():
        return ()
    try:
        import yaml
    except ImportError as error:
        raise EvidenceError("reading talk.evidence.yaml needs PyYAML") from error
    try:
        raw = yaml.safe_load(path.read_text())
    except yaml.YAMLError as error:
        raise EvidenceError(
            f"{RIDER_NAME}: not YAML: {' '.join(str(error).split())[:200]}"
        ) from error
    if raw is None:
        return ()
    if not isinstance(raw, dict):
        raise EvidenceError(f"{RIDER_NAME}: top level must be a mapping with entries:")
    stray_top = set(raw) - TOP_KEYS
    if stray_top:
        raise EvidenceError(
            f"{RIDER_NAME}: unknown top-level key(s) {', '.join(sorted(map(str, stray_top)))}"
        )
    items = raw.get("entries")
    if items is None:
        return ()
    if not isinstance(items, list):
        raise EvidenceError(f"{RIDER_NAME}: entries: must be a list")

    out: list[Entry] = []
    seen: set[str] = set()
    for idx, item in enumerate(items, 1):
        if not isinstance(item, dict):
            raise EvidenceError(f"{RIDER_NAME}: entry {idx} must be a mapping")
        stray = set(item) - ENTRY_KEYS
        if stray:
            raise EvidenceError(
                f"{RIDER_NAME}: entry {idx}: unknown key(s) {', '.join(sorted(map(str, stray)))}"
            )
        ident = _opt_str(item, "id", f"entry {idx}")
        if not ident:
            raise EvidenceError(f"{RIDER_NAME}: entry {idx} needs an id:")
        if ident in seen:
            raise EvidenceError(f"{RIDER_NAME}: duplicate entry id {ident!r}")
        seen.add(ident)
        status = (_opt_str(item, "status", ident) or "verified").lower()
        if status not in STATUSES:
            raise EvidenceError(
                f"{RIDER_NAME}: {ident}: status {status!r} must be one of {', '.join(STATUSES)}"
            )
        raw_runs = item.get("runs")
        if raw_runs is None:
            runs: tuple[str, ...] = ()
        elif isinstance(raw_runs, str):
            runs = (raw_runs,) if raw_runs.strip() else ()
        elif isinstance(raw_runs, list):
            runs = tuple(str(r) for r in raw_runs if r is not None and str(r).strip())
        else:
            raise EvidenceError(f"{RIDER_NAME}: {ident}: runs must be a string or list")
        url = _opt_str(item, "url", ident)
        if url and not _safe_url(url):
            raise EvidenceError(
                f"{RIDER_NAME}: {ident}: url {url!r} must be http(s):// or a relative path"
            )
        out.append(
            Entry(
                id=ident,
                beat=_opt_str(item, "beat", ident),
                target=_opt_str(item, "target", ident),
                claim=_opt_str(item, "claim", ident),
                runs=runs,
                commit=_opt_str(item, "commit", ident, strict=True),
                metric=_opt_str(item, "metric", ident),
                split=_opt_str(item, "split", ident),
                caveat=_opt_str(item, "caveat", ident),
                detail=_opt_str(item, "detail", ident),
                url=url,
                status=status,
            )
        )
    return tuple(out)
