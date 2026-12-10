"""Cross-session Spot GPU worker registry and refcounted per-GPU VRAM leases.

Provides `agentctl spot {register,list,lease,release,priority,terminate,prune}`
backed by an flock-guarded JSON registry (default `$AGENTCTL_HOME/spot/workers.json`,
overridable via `AGENTCTL_SPOT_STATE`).
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import json
import math
import os
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import acli
import agentctl

DEFAULT_HEADROOM_GIB = 8.0
DEFAULT_GRACE_SECONDS = 90


def _positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"expected integer, got {value!r}") from exc
    if parsed < 1:
        raise argparse.ArgumentTypeError(f"expected >= 1, got {parsed}")
    return parsed


def _positive_float(value: str) -> float:
    try:
        parsed = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"expected finite number, got {value!r}") from exc
    if not math.isfinite(parsed) or parsed <= 0.0:
        raise argparse.ArgumentTypeError(f"expected finite > 0, got {value!r}")
    return parsed


def _nonnegative_finite_float(value: str) -> float:
    try:
        parsed = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"expected finite number, got {value!r}") from exc
    if not math.isfinite(parsed) or parsed < 0.0:
        raise argparse.ArgumentTypeError(f"expected finite >= 0, got {value!r}")
    return parsed


def _nonnegative_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"expected integer, got {value!r}") from exc
    if parsed < 0:
        raise argparse.ArgumentTypeError(f"expected >= 0, got {parsed}")
    return parsed


def _preference(value: str) -> float:
    score = _nonnegative_finite_float(value)
    if score > 1:
        raise argparse.ArgumentTypeError("expected preference between 0 and 1")
    return score


def _gpu_selector(value: str) -> str:
    if value == "any":
        return value
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"expected GPU index >= 0 or 'any', got {value!r}") from exc
    if parsed < 0:
        raise argparse.ArgumentTypeError(f"expected GPU index >= 0 or 'any', got {value!r}")
    return str(parsed)


def _state_path() -> Path:
    override = agentctl.agentctl_setting("AGENTCTL_SPOT_STATE")
    if override:
        return Path(override).expanduser()
    return agentctl.AGENTCTL_HOME / "spot" / "workers.json"


def _now_ts() -> float:
    return time.time()


def _iso_utc(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_iso_utc(ts_str: str | None) -> float | None:
    if not ts_str:
        return None
    try:
        return datetime.strptime(ts_str, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
    except ValueError:
        return None


def _session_id(explicit: str | None = None) -> str:
    if explicit:
        return explicit
    return agentctl.agent_session_id() or os.environ.get("AGENTCTL_SESSION_ID") or "unknown"


def _load_json_strict(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"schema_version": 1, "workers": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        acli.die(f"corrupt Spot registry at {path}: {exc}", acli.ExitCode.DATA)
    if not isinstance(data, dict) or not isinstance(data.get("workers"), dict):
        acli.die(f"malformed Spot registry at {path}: expected top-level 'workers' object", acli.ExitCode.DATA)
    return data


def _atomic_write_json(path: Path, data: dict[str, Any]) -> None:
    payload = json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n"
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        tmp_path.replace(path)
    except Exception:
        with contextlib.suppress(OSError):
            tmp_path.unlink()
        raise


def _read_state() -> dict[str, Any]:
    path = _state_path()
    if not path.exists():
        return {"schema_version": 1, "workers": {}}
    lock_path = path.with_suffix(".lock")
    if lock_path.exists():
        with open(lock_path, "r", encoding="utf-8") as lock_f:
            fcntl.flock(lock_f.fileno(), fcntl.LOCK_SH)
            try:
                return _load_json_strict(path)
            finally:
                fcntl.flock(lock_f.fileno(), fcntl.LOCK_UN)
    return _load_json_strict(path)


@contextlib.contextmanager
def _locked_state():
    path = _state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_suffix(".lock")
    with open(lock_path, "a+", encoding="utf-8") as lock_f:
        fcntl.flock(lock_f.fileno(), fcntl.LOCK_EX)
        try:
            data = _load_json_strict(path)
            yield data
            _atomic_write_json(path, data)
        finally:
            fcntl.flock(lock_f.fileno(), fcntl.LOCK_UN)


def _resolve_fmt(args: argparse.Namespace) -> str:
    try:
        return acli.resolve_format(args)
    except ValueError as exc:
        acli.die(str(exc), acli.ExitCode.USAGE)


def _gpu_summary(worker: dict[str, Any]) -> list[dict[str, Any]]:
    n_gpus = int(worker.get("gpus", 1))
    vram_total = float(worker.get("vram_gib", 96.0))
    leases = worker.get("leases", [])
    worker_prio = worker.get("priority", "normal")
    worker_excl = bool(worker.get("exclusive", False))
    out = []
    for idx in range(n_gpus):
        g_leases = [ls for ls in leases if int(ls.get("gpu", 0)) == idx]
        leased_gib = sum(float(ls.get("vram_gib", 0.0)) for ls in g_leases)
        free_gib = max(0.0, round(vram_total - leased_gib, 2))
        any_excl = worker_excl or any(bool(ls.get("exclusive", False)) for ls in g_leases)
        eff_prio = (
            "deadline"
            if (worker_prio == "deadline" or any(ls.get("priority") == "deadline" for ls in g_leases))
            else "normal"
        )
        urgency = max(
            [
                float(eff_prio == "deadline"),
                *(ls.get("urgency", 0.0) for ls in g_leases),
            ]
        )
        aloneness = max([float(any_excl), *(ls.get("aloneness", 0.0) for ls in g_leases)])
        out.append(
            {
                "gpu": idx,
                "vram_gib": vram_total,
                "leased_gib": round(leased_gib, 2),
                "free_gib": free_gib,
                "active_leases": len(g_leases),
                "jobs": [ls.get("job") for ls in g_leases],
                "sessions": sorted({str(ls.get("session", "")) for ls in g_leases}),
                "priority": eff_prio,
                "exclusive": any_excl,
                "urgency": urgency,
                "aloneness": aloneness,
                "colocate_ok": free_gib > 0,
            }
        )
    return out


def _select_gpu(
    worker: dict[str, Any],
    *,
    requested_gpu: str,
    vram_gib: float,
    headroom_gib: float,
    urgency: float = 0.0,
    aloneness: float = 0.0,
) -> tuple[int | None, str | None, acli.ExitCode]:
    summaries = _gpu_summary(worker)
    if requested_gpu != "any":
        try:
            idx = int(requested_gpu)
        except ValueError:
            return None, f"invalid --gpu value {requested_gpu!r} (expected int or 'any')", acli.ExitCode.USAGE
        if idx < 0 or idx >= len(summaries):
            return None, f"gpu {idx} out of range (worker has {len(summaries)} GPUs)", acli.ExitCode.USAGE
        candidates = [summaries[idx]]
    else:
        candidates = summaries

    fits = []
    reasons = []
    for g in candidates:
        peers = g["active_leases"]
        needed = vram_gib + (headroom_gib if peers else 0)
        if g["free_gib"] < needed:
            reasons.append(f"gpu{g['gpu']}:free={g['free_gib']:.1f}G<need={needed:.1f}G")
            continue
        # An idle GPU introduces no interference. Among comparable fits
        # pack the smallest free slice, preserving whole GPUs for later.
        fits.append(
            (
                (g["aloneness"] if peers else 0) + aloneness * peers,
                (g["urgency"] if peers else 0) + urgency * peers,
                not peers,
                g["free_gib"],
                g["gpu"],
            )
        )

    if fits:
        return min(fits)[-1], None, acli.ExitCode.OK

    return None, "; ".join(reasons) or "no GPU fits requested VRAM", acli.ExitCode.CONFLICT


def _format_list_text(payload: dict[str, Any]) -> str:
    workers = payload.get("workers", [])
    if not workers:
        return "No Spot workers registered."
    lines = []
    for w in workers:
        price = f"${w['price_hr']:.2f}/h" if w.get("price_hr") is not None else "n/a"
        prio = w["priority"]
        if w.get("deadline_note"):
            prio = f"{prio} ({w['deadline_note']})"
        lines.append(
            f"{w['worker_id']} [{w['state']}] {w['provider']}/{w['region']} {w['instance_type']} "
            f"{w['gpus']}x{w['vram_gib']:.0f}G {price} prio={prio} leases={w['active_leases']}"
        )
        if w.get("access"):
            lines.append(f"  access: {w['access']}")
        if w.get("caches"):
            lines.append(f"  caches: {', '.join(w['caches'])}")
        for g in w["per_gpu"]:
            jobs_str = ", ".join(g["jobs"]) if g["jobs"] else "idle"
            labels = []
            if g["exclusive"]:
                labels.append("exclusive")
            if g["priority"] == "deadline":
                labels.append("deadline")
            advisory = f" ({', '.join(labels)})" if labels else ""
            lines.append(
                f"  gpu{g['gpu']}: {g['leased_gib']:g}/{g['vram_gib']:g} GiB leased, "
                f"{g['free_gib']:g} GiB free; urgency={g['urgency']:g} "
                f"aloneness={g['aloneness']:g}{advisory} jobs={jobs_str}"
            )
    return "\n".join(lines)


def _cmd_register(args: argparse.Namespace) -> None:
    fmt = _resolve_fmt(args)
    now = _now_ts()
    sess = _session_id(args.session)
    caches = [c.strip() for c in (args.caches or "").split(",") if c.strip()]
    with _locked_state() as state:
        prev = state["workers"].get(args.worker_id, {})
        if prev and prev.get("state") == "terminated":
            acli.die(
                f"Spot worker {args.worker_id} is terminated; register a new worker_id or prune it first",
                acli.ExitCode.CONFLICT,
            )
        prev_leases = prev.get("leases", [])
        if prev_leases:
            max_leased_gpu = max(int(ls.get("gpu", 0)) for ls in prev_leases)
            if args.gpus <= max_leased_gpu:
                acli.die(
                    f"cannot shrink {args.worker_id} to {args.gpus} GPU(s): active lease exists on gpu{max_leased_gpu}",
                    acli.ExitCode.CONFLICT,
                )
            leased_by_gpu: dict[int, float] = {}
            for ls in prev_leases:
                gidx = int(ls.get("gpu", 0))
                leased_by_gpu[gidx] = leased_by_gpu.get(gidx, 0.0) + float(ls.get("vram_gib", 0.0))
            for gidx, leased in sorted(leased_by_gpu.items()):
                if args.vram_gib < leased:
                    acli.die(
                        f"cannot shrink {args.worker_id} to {args.vram_gib}G/GPU: gpu{gidx} already has {leased:.1f}G leased",
                        acli.ExitCode.CONFLICT,
                    )
        priority = args.priority if args.priority is not None else prev.get("priority", "normal")
        exclusive = args.exclusive if args.exclusive is not None else bool(prev.get("exclusive", False))
        deadline_note = args.deadline_note if args.deadline_note is not None else prev.get("deadline_note")
        worker = {
            "worker_id": args.worker_id,
            "provider": args.provider,
            "region": args.region,
            "instance_type": args.instance_type,
            "gpus": args.gpus,
            "vram_gib": args.vram_gib,
            "price_hr": args.price_hr if args.price_hr is not None else prev.get("price_hr"),
            "host": args.host if args.host is not None else prev.get("host"),
            "access": args.access if args.access is not None else prev.get("access"),
            "priority": priority,
            "deadline_note": deadline_note,
            "exclusive": exclusive,
            "caches": caches if args.caches is not None else prev.get("caches", []),
            "notes": args.notes if args.notes is not None else prev.get("notes"),
            "owner_session": prev.get("owner_session", sess),
            "state": "active",
            "created_at": prev.get("created_at", _iso_utc(now)),
            "updated_at": _iso_utc(now),
            "terminate_after": None,
            "leases": prev_leases,
        }
        state["workers"][args.worker_id] = worker
    payload = {
        "kind": "spot_register",
        "ok": True,
        "worker": {**worker, "active_leases": len(worker["leases"]), "per_gpu": _gpu_summary(worker)},
    }
    acli.emit(payload, fmt=fmt)


def _cmd_list(args: argparse.Namespace) -> None:
    fmt = _resolve_fmt(args)
    state = _read_state()
    raw_workers = list(state["workers"].values())
    items = []
    for w in sorted(raw_workers, key=lambda x: (x.get("state") == "terminated", x.get("worker_id", ""))):
        if not args.all and w.get("state") == "terminated":
            continue
        per_gpu = _gpu_summary(w)
        if args.min_free_vram is not None:
            if w.get("state") == "terminated":
                continue
            ok_gpu, _, _ = _select_gpu(
                w,
                requested_gpu="any",
                vram_gib=args.min_free_vram,
                headroom_gib=args.headroom_gib,
            )
            if ok_gpu is None:
                continue
        items.append(
            {
                **w,
                "active_leases": len(w.get("leases", [])),
                "per_gpu": per_gpu,
            }
        )
    payload = {"kind": "spot_list", "count": len(items), "workers": items}
    acli.emit(payload, fmt=fmt, text=_format_list_text(payload))


def _cmd_lease(args: argparse.Namespace) -> None:
    fmt = _resolve_fmt(args)
    now = _now_ts()
    sess = _session_id(args.session)
    with _locked_state() as state:
        worker = state["workers"].get(args.worker_id)
        if worker is None:
            acli.die(f"unknown Spot worker: {args.worker_id}", acli.ExitCode.NOT_FOUND)
        if worker.get("state") == "terminated":
            acli.die(f"Spot worker {args.worker_id} is terminated", acli.ExitCode.CONFLICT)
        existing = [
            ls for ls in worker.get("leases", []) if not (ls.get("job") == args.job and ls.get("session") == sess)
        ]
        probe_worker = {**worker, "leases": existing}
        urgency = max(args.urgency, float(args.priority == "deadline"))
        aloneness = max(args.aloneness, float(args.exclusive))
        gpu_idx, err, err_code = _select_gpu(
            probe_worker,
            requested_gpu=args.gpu,
            vram_gib=args.vram_gib,
            headroom_gib=args.headroom_gib,
            urgency=urgency,
            aloneness=aloneness,
        )
        if gpu_idx is None:
            acli.die(f"cannot lease {args.vram_gib}G on {args.worker_id}: {err}", err_code)
        lease = {
            "job": args.job,
            "session": sess,
            "gpu": gpu_idx,
            "vram_gib": args.vram_gib,
            "eta": args.eta,
            "priority": args.priority,
            "urgency": urgency,
            "aloneness": aloneness,
            "deadline_note": args.deadline_note,
            "exclusive": bool(args.exclusive),
            "leased_at": _iso_utc(now),
        }
        worker["leases"] = [*existing, lease]
        worker["state"] = "active"
        worker["terminate_after"] = None
        worker["updated_at"] = _iso_utc(now)
        per_gpu = _gpu_summary(worker)
    payload = {
        "kind": "spot_lease",
        "ok": True,
        "worker_id": args.worker_id,
        "gpu": gpu_idx,
        "lease": lease,
        "per_gpu": per_gpu,
    }
    acli.emit(payload, fmt=fmt)


def _cmd_release(args: argparse.Namespace) -> None:
    fmt = _resolve_fmt(args)
    now = _now_ts()
    caller_sess = _session_id(args.session)
    with _locked_state() as state:
        worker = state["workers"].get(args.worker_id)
        if worker is None:
            acli.die(f"unknown Spot worker: {args.worker_id}", acli.ExitCode.NOT_FOUND)
        if worker.get("state") == "terminated":
            acli.die(f"Spot worker {args.worker_id} is already terminated", acli.ExitCode.CONFLICT)
        before = worker.get("leases", [])
        kept = []
        removed = []
        for ls in before:
            match_job = ls.get("job") == args.job
            match_sess = args.all_sessions or (ls.get("session") == caller_sess)
            if match_job and match_sess:
                removed.append(ls)
            else:
                kept.append(ls)
        if not removed:
            scope = "any session" if args.all_sessions else f"session {caller_sess!r}"
            acli.die(
                f"no active lease for job {args.job!r} ({scope}) on {args.worker_id}",
                acli.ExitCode.NOT_FOUND,
            )
        worker["leases"] = kept
        worker["updated_at"] = _iso_utc(now)
        remaining = len(kept)
        other_sess = sum(1 for ls in kept if ls.get("session") != caller_sess)
        if remaining == 0:
            if args.immediate or args.grace_seconds <= 0:
                worker["state"] = "draining"
                worker["terminate_after"] = _iso_utc(now)
                can_terminate = True
            else:
                worker["state"] = "draining"
                worker["terminate_after"] = _iso_utc(now + args.grace_seconds)
                can_terminate = False
        else:
            worker["state"] = "active"
            worker["terminate_after"] = None
            can_terminate = False
    payload = {
        "kind": "spot_release",
        "ok": True,
        "worker_id": args.worker_id,
        "released_count": len(removed),
        "remaining_leases": remaining,
        "other_session_leases": other_sess,
        "state": worker["state"],
        "terminate_after": worker["terminate_after"],
        "can_terminate": can_terminate,
    }
    acli.emit(payload, fmt=fmt)


def _cmd_priority(args: argparse.Namespace) -> None:
    fmt = _resolve_fmt(args)
    now = _now_ts()
    with _locked_state() as state:
        worker = state["workers"].get(args.worker_id)
        if worker is None:
            acli.die(f"unknown Spot worker: {args.worker_id}", acli.ExitCode.NOT_FOUND)
        if worker.get("state") == "terminated":
            acli.die(f"Spot worker {args.worker_id} is terminated", acli.ExitCode.CONFLICT)
        worker["priority"] = args.priority
        if args.deadline_note is not None:
            worker["deadline_note"] = args.deadline_note
        if args.exclusive is not None:
            worker["exclusive"] = args.exclusive
        worker["updated_at"] = _iso_utc(now)
    payload = {
        "kind": "spot_priority",
        "ok": True,
        "worker_id": args.worker_id,
        "priority": worker["priority"],
        "deadline_note": worker.get("deadline_note"),
        "exclusive": worker["exclusive"],
    }
    acli.emit(payload, fmt=fmt)


def _cmd_terminate(args: argparse.Namespace) -> None:
    fmt = _resolve_fmt(args)
    now = _now_ts()
    with _locked_state() as state:
        worker = state["workers"].get(args.worker_id)
        if worker is None:
            acli.die(f"unknown Spot worker: {args.worker_id}", acli.ExitCode.NOT_FOUND)
        leases = worker.get("leases", [])
        if leases and not args.force:
            holders = ", ".join(f"{ls['job']}({ls['session']})" for ls in leases)
            acli.die(
                f"refusing to mark {args.worker_id} terminated with {len(leases)} active lease(s): {holders} "
                f"(pass --force to override)",
                acli.ExitCode.CONFLICT,
            )
        term_after = _parse_iso_utc(worker.get("terminate_after"))
        if term_after is not None and term_after > now and not args.force:
            wait_s = math.ceil(term_after - now)
            acli.die(
                f"Spot worker {args.worker_id} is in draining handoff window until {worker['terminate_after']} "
                f"({wait_s}s remaining; pass --force to override)",
                acli.ExitCode.CONFLICT,
            )
        worker["leases"] = []
        worker["state"] = "terminated"
        worker["terminate_after"] = None
        worker["terminated_at"] = _iso_utc(now)
        worker["updated_at"] = _iso_utc(now)
    payload = {
        "kind": "spot_terminate",
        "ok": True,
        "worker_id": args.worker_id,
        "state": "terminated",
    }
    acli.emit(payload, fmt=fmt)


def _cmd_prune(args: argparse.Namespace) -> None:
    fmt = _resolve_fmt(args)
    cutoff = _now_ts() - args.older_than_hours * 3600.0
    removed = []
    with _locked_state() as state:
        for wid, w in list(state["workers"].items()):
            if w.get("state") != "terminated":
                continue
            ts = _parse_iso_utc(w.get("terminated_at") or w.get("updated_at")) or 0.0
            if ts <= cutoff:
                del state["workers"][wid]
                removed.append(wid)
    payload = {"kind": "spot_prune", "ok": True, "removed": removed, "count": len(removed)}
    acli.emit(payload, fmt=fmt)


def register_verbs(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser(
        "spot",
        help="Cross-session Spot GPU worker registry and refcounted per-GPU VRAM leases.",
    )
    sub = parser.add_subparsers(dest="spot_cmd", required=True)

    p_reg = sub.add_parser("register", help="Register or update a live Spot GPU worker.")
    p_reg.add_argument("worker_id", help="Instance ID or cluster name (e.g. i-0795fe31e44db91b1).")
    p_reg.add_argument("--provider", choices=("aws", "gcp", "other"), default="aws")
    p_reg.add_argument("--region", required=True, help="Cloud region/zone (e.g. us-east-2).")
    p_reg.add_argument("--type", dest="instance_type", required=True, help="Instance type (e.g. g7e.12xlarge).")
    p_reg.add_argument("--gpus", type=_positive_int, default=1, help="Number of GPUs on the worker (>= 1).")
    p_reg.add_argument("--vram-gib", type=_positive_float, default=96.0, help="VRAM per GPU in GiB (> 0).")
    p_reg.add_argument("--price-hr", type=_nonnegative_finite_float, default=None, help="Hourly Spot price in USD.")
    p_reg.add_argument("--host", default=None, help="Public IP, DNS name, or SSH alias.")
    p_reg.add_argument("--access", default=None, help="How peers connect (e.g. 'ssh ...' or 'ssm:i-...').")
    p_reg.add_argument("--priority", choices=("normal", "deadline"), default=None)
    p_reg.add_argument("--deadline-note", default=None, help="Explicit deadline reason if priority=deadline.")
    p_reg.add_argument("--exclusive", action=argparse.BooleanOptionalAction, default=None)
    p_reg.add_argument("--caches", default=None, help="Comma-separated warm caches (e.g. draft,hf,gr6-el).")
    p_reg.add_argument("--notes", default=None)
    p_reg.add_argument("--session", default=None)
    acli.add_standard_args(p_reg)
    p_reg.set_defaults(func=_cmd_register)

    p_list = sub.add_parser("list", help="List registered Spot GPU workers and per-GPU VRAM leases.")
    p_list.add_argument("--all", action="store_true", help="Include terminated workers.")
    p_list.add_argument("--min-free-vram", type=_positive_float, default=None, help="Only show workers fitting N GiB.")
    p_list.add_argument("--headroom-gib", type=_nonnegative_finite_float, default=DEFAULT_HEADROOM_GIB)
    p_list.add_argument("--allow-deadline", action="store_true", help=argparse.SUPPRESS)
    acli.add_standard_args(p_list)
    p_list.set_defaults(func=_cmd_list)

    p_lease = sub.add_parser("lease", help="Atomically lease GPU VRAM on a registered Spot worker.")
    p_lease.add_argument("worker_id")
    p_lease.add_argument("--job", required=True, help="Logical job name holding this lease.")
    p_lease.add_argument("--vram-gib", type=_positive_float, required=True, help="Required VRAM in GiB (> 0).")
    p_lease.add_argument("--gpu", type=_gpu_selector, default="any", help="GPU index or 'any' (default: any).")
    p_lease.add_argument("--headroom-gib", type=_nonnegative_finite_float, default=DEFAULT_HEADROOM_GIB)
    p_lease.add_argument("--eta", default=None, help="Estimated runtime (e.g. 45m, 2h).")
    p_lease.add_argument("--priority", choices=("normal", "deadline"), default="normal")
    p_lease.add_argument("--deadline-note", default=None)
    p_lease.add_argument("--exclusive", action="store_true")
    p_lease.add_argument(
        "--urgency", type=_preference, default=0.0, help="Sensitivity to delay (0–1)."
    )
    p_lease.add_argument(
        "--aloneness",
        type=_preference,
        default=0.0,
        help="Preference to run alone (0–1).",
    )
    p_lease.add_argument("--allow-deadline", action="store_true", help=argparse.SUPPRESS)
    p_lease.add_argument("--session", default=None)
    acli.add_standard_args(p_lease)
    p_lease.set_defaults(func=_cmd_lease)

    p_rel = sub.add_parser("release", help="Release a job's lease; checks refcount before teardown.")
    p_rel.add_argument("worker_id")
    p_rel.add_argument("--job", required=True)
    p_rel.add_argument("--session", default=None)
    p_rel.add_argument("--all-sessions", action="store_true", help="Release matching job across all sessions.")
    p_rel.add_argument("--grace-seconds", type=_nonnegative_int, default=DEFAULT_GRACE_SECONDS)
    p_rel.add_argument("--immediate", action="store_true", help="Mark ready to terminate immediately if refcount=0.")
    acli.add_standard_args(p_rel)
    p_rel.set_defaults(func=_cmd_release)

    p_prio = sub.add_parser("priority", help="Update a worker's priority (normal vs deadline) or exclusivity.")
    p_prio.add_argument("worker_id")
    p_prio.add_argument("--priority", choices=("normal", "deadline"), required=True)
    p_prio.add_argument("--deadline-note", default=None)
    p_prio.add_argument("--exclusive", action=argparse.BooleanOptionalAction, default=None)
    acli.add_standard_args(p_prio)
    p_prio.set_defaults(func=_cmd_priority)

    p_term = sub.add_parser("terminate", help="Mark a worker terminated (refuses if active leases or draining).")
    p_term.add_argument("worker_id")
    p_term.add_argument("--force", action="store_true")
    acli.add_standard_args(p_term)
    p_term.set_defaults(func=_cmd_terminate)

    p_prune = sub.add_parser("prune", help="Remove old terminated workers from the registry.")
    p_prune.add_argument("--older-than-hours", type=_nonnegative_finite_float, default=24.0)
    acli.add_standard_args(p_prune)
    p_prune.set_defaults(func=_cmd_prune)
