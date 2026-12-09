"""Cross-session Spot GPU worker registry and refcounted per-GPU VRAM leases.

Provides `agentctl spot {register,list,lease,release,priority,terminate,prune}`
backed by an flock-guarded JSON registry (default `~/.agentctl/spot/workers.json`,
overridable via `AGENTCTL_SPOT_STATE`).
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import acli

DEFAULT_HEADROOM_GIB = 8.0
DEFAULT_GRACE_SECONDS = 90


def _state_path() -> Path:
    override = os.environ.get("AGENTCTL_SPOT_STATE")
    if override:
        return Path(override).expanduser()
    return Path.home() / ".agentctl" / "spot" / "workers.json"


def _now_ts() -> float:
    return time.time()


def _iso_utc(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _session_id(explicit: str | None = None) -> str:
    if explicit:
        return explicit
    return (
        os.environ.get("AGENTCTL_SESSION_ID")
        or os.environ.get("CLAUDE_SESSION_ID")
        or os.environ.get("CODEX_THREAD_ID")
        or f"pid-{os.getpid()}"
    )


@contextlib.contextmanager
def _locked_state():
    path = _state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_suffix(".lock")
    with open(lock_path, "a+", encoding="utf-8") as lock_f:
        fcntl.flock(lock_f.fileno(), fcntl.LOCK_EX)
        try:
            if path.exists():
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                except json.JSONDecodeError:
                    data = {"schema_version": 1, "workers": {}}
            else:
                data = {"schema_version": 1, "workers": {}}
            if "workers" not in data or not isinstance(data["workers"], dict):
                data["workers"] = {}
            yield data
            tmp = path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            tmp.replace(path)
        finally:
            fcntl.flock(lock_f.fileno(), fcntl.LOCK_UN)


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
        colocate_ok = (len(g_leases) == 0) or (not any_excl and eff_prio == "normal")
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
                "colocate_ok": colocate_ok,
            }
        )
    return out


def _select_gpu(
    worker: dict[str, Any],
    *,
    requested_gpu: str,
    vram_gib: float,
    headroom_gib: float,
    allow_deadline_colocate: bool = False,
) -> tuple[int | None, str | None]:
    summaries = _gpu_summary(worker)
    if requested_gpu != "any":
        try:
            idx = int(requested_gpu)
        except ValueError:
            return None, f"invalid --gpu value {requested_gpu!r} (expected int or 'any')"
        if idx < 0 or idx >= len(summaries):
            return None, f"gpu {idx} out of range (worker has {len(summaries)} GPUs)"
        candidates = [summaries[idx]]
    else:
        candidates = summaries

    idle_fit = [g for g in candidates if g["active_leases"] == 0 and g["free_gib"] >= vram_gib]
    if idle_fit:
        idle_fit.sort(key=lambda g: g["gpu"])
        return int(idle_fit[0]["gpu"]), None

    needed = vram_gib + headroom_gib
    shared_fit = []
    reasons = []
    for g in candidates:
        if g["exclusive"]:
            reasons.append(f"gpu{g['gpu']}:exclusive")
            continue
        if g["priority"] == "deadline" and not allow_deadline_colocate:
            reasons.append(f"gpu{g['gpu']}:deadline")
            continue
        if g["free_gib"] < needed:
            reasons.append(f"gpu{g['gpu']}:free={g['free_gib']:.1f}G<need={needed:.1f}G")
            continue
        shared_fit.append(g)

    if shared_fit:
        shared_fit.sort(key=lambda g: (-g["free_gib"], g["active_leases"], g["gpu"]))
        return int(shared_fit[0]["gpu"]), None

    return None, "; ".join(reasons) or "no GPU fits requested VRAM"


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
            tag = "colocate-ok" if g["colocate_ok"] else ("exclusive" if g["exclusive"] else g["priority"])
            lines.append(
                f"  gpu{g['gpu']}: {g['leased_gib']:.1f}/{g['vram_gib']:.0f}G used "
                f"({g['free_gib']:.1f}G free) [{tag}] jobs={jobs_str}"
            )
    return "\n".join(lines)


def _cmd_register(args: argparse.Namespace) -> None:
    now = _now_ts()
    sess = _session_id(args.session)
    caches = [c.strip() for c in (args.caches or "").split(",") if c.strip()]
    with _locked_state() as state:
        prev = state["workers"].get(args.worker_id, {})
        worker = {
            "worker_id": args.worker_id,
            "provider": args.provider,
            "region": args.region,
            "instance_type": args.instance_type,
            "gpus": args.gpus,
            "vram_gib": args.vram_gib,
            "price_hr": args.price_hr,
            "host": args.host,
            "access": args.access,
            "priority": args.priority,
            "deadline_note": args.deadline_note,
            "exclusive": bool(args.exclusive),
            "caches": caches,
            "notes": args.notes,
            "owner_session": prev.get("owner_session", sess),
            "state": "active",
            "created_at": prev.get("created_at", _iso_utc(now)),
            "updated_at": _iso_utc(now),
            "terminate_after": None,
            "leases": prev.get("leases", []),
        }
        state["workers"][args.worker_id] = worker
    payload = {
        "kind": "spot_register",
        "ok": True,
        "worker": {**worker, "active_leases": len(worker["leases"]), "per_gpu": _gpu_summary(worker)},
    }
    acli.emit(payload, fmt=acli.resolve_format(args))


def _cmd_list(args: argparse.Namespace) -> None:
    with _locked_state() as state:
        raw_workers = list(state["workers"].values())
    items = []
    for w in sorted(raw_workers, key=lambda x: (x.get("state") == "terminated", x.get("worker_id", ""))):
        if not args.all and w.get("state") == "terminated":
            continue
        per_gpu = _gpu_summary(w)
        if args.min_free_vram is not None:
            ok_gpu, _ = _select_gpu(
                w,
                requested_gpu="any",
                vram_gib=args.min_free_vram,
                headroom_gib=args.headroom_gib,
                allow_deadline_colocate=args.allow_deadline,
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
    fmt = acli.resolve_format(args)
    if fmt == "text":
        print(_format_list_text(payload))
    else:
        acli.emit(payload, fmt=fmt)


def _cmd_lease(args: argparse.Namespace) -> None:
    now = _now_ts()
    sess = _session_id(args.session)
    with _locked_state() as state:
        worker = state["workers"].get(args.worker_id)
        if worker is None:
            acli.die(f"unknown Spot worker: {args.worker_id}", acli.ExitCode.NOINPUT)
        if worker.get("state") == "terminated":
            acli.die(f"Spot worker {args.worker_id} is terminated", acli.ExitCode.SOFTWARE)
        # Replace any existing lease for the same (session, job) idempotently
        existing = [
            ls for ls in worker.get("leases", []) if not (ls.get("job") == args.job and ls.get("session") == sess)
        ]
        worker["leases"] = existing
        gpu_idx, err = _select_gpu(
            worker,
            requested_gpu=args.gpu,
            vram_gib=args.vram_gib,
            headroom_gib=args.headroom_gib,
            allow_deadline_colocate=args.allow_deadline,
        )
        if gpu_idx is None:
            acli.die(f"cannot lease {args.vram_gib}G on {args.worker_id}: {err}", acli.ExitCode.TEMPFAIL)
        lease = {
            "job": args.job,
            "session": sess,
            "gpu": gpu_idx,
            "vram_gib": args.vram_gib,
            "eta": args.eta,
            "priority": args.priority,
            "deadline_note": args.deadline_note,
            "exclusive": bool(args.exclusive),
            "leased_at": _iso_utc(now),
        }
        worker["leases"].append(lease)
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
    acli.emit(payload, fmt=acli.resolve_format(args))


def _cmd_release(args: argparse.Namespace) -> None:
    now = _now_ts()
    sess = _session_id(args.session) if args.session else None
    with _locked_state() as state:
        worker = state["workers"].get(args.worker_id)
        if worker is None:
            acli.die(f"unknown Spot worker: {args.worker_id}", acli.ExitCode.NOINPUT)
        before = worker.get("leases", [])
        kept = []
        removed = []
        for ls in before:
            match_job = ls.get("job") == args.job
            match_sess = (sess is None) or (ls.get("session") == sess)
            if match_job and match_sess:
                removed.append(ls)
            else:
                kept.append(ls)
        worker["leases"] = kept
        worker["updated_at"] = _iso_utc(now)
        remaining = len(kept)
        caller_sess = _session_id(args.session)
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
    acli.emit(payload, fmt=acli.resolve_format(args))


def _cmd_priority(args: argparse.Namespace) -> None:
    now = _now_ts()
    with _locked_state() as state:
        worker = state["workers"].get(args.worker_id)
        if worker is None:
            acli.die(f"unknown Spot worker: {args.worker_id}", acli.ExitCode.NOINPUT)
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
    acli.emit(payload, fmt=acli.resolve_format(args))


def _cmd_terminate(args: argparse.Namespace) -> None:
    now = _now_ts()
    with _locked_state() as state:
        worker = state["workers"].get(args.worker_id)
        if worker is None:
            acli.die(f"unknown Spot worker: {args.worker_id}", acli.ExitCode.NOINPUT)
        leases = worker.get("leases", [])
        if leases and not args.force:
            holders = ", ".join(f"{ls['job']}({ls['session']})" for ls in leases)
            acli.die(
                f"refusing to mark {args.worker_id} terminated with {len(leases)} active lease(s): {holders} "
                f"(pass --force to override)",
                acli.ExitCode.TEMPFAIL,
            )
        worker["leases"] = []
        worker["state"] = "terminated"
        worker["terminated_at"] = _iso_utc(now)
        worker["updated_at"] = _iso_utc(now)
    payload = {
        "kind": "spot_terminate",
        "ok": True,
        "worker_id": args.worker_id,
        "state": "terminated",
    }
    acli.emit(payload, fmt=acli.resolve_format(args))


def _cmd_prune(args: argparse.Namespace) -> None:
    cutoff = _now_ts() - args.older_than_hours * 3600.0
    removed = []
    with _locked_state() as state:
        for wid, w in list(state["workers"].items()):
            if w.get("state") != "terminated":
                continue
            ts_str = w.get("terminated_at") or w.get("updated_at")
            try:
                ts = datetime.strptime(ts_str, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
            except Exception:
                ts = 0.0
            if ts <= cutoff:
                del state["workers"][wid]
                removed.append(wid)
    payload = {"kind": "spot_prune", "ok": True, "removed": removed, "count": len(removed)}
    acli.emit(payload, fmt=acli.resolve_format(args))


def register_verbs(subparsers: argparse._SubParsersAction) -> None:
    parser = subparsers.add_parser(
        "spot",
        help="Cross-session Spot GPU worker registry and refcounted per-GPU VRAM leases.",
    )
    acli.add_standard_args(parser)
    sub = parser.add_subparsers(dest="spot_cmd", required=True)

    p_reg = sub.add_parser("register", help="Register or update a live Spot GPU worker.")
    p_reg.add_argument("worker_id", help="Instance ID or cluster name (e.g. i-0795fe31e44db91b1).")
    p_reg.add_argument("--provider", choices=("aws", "gcp", "other"), default="aws")
    p_reg.add_argument("--region", required=True, help="Cloud region/zone (e.g. us-east-2).")
    p_reg.add_argument("--type", dest="instance_type", required=True, help="Instance type (e.g. g7e.12xlarge).")
    p_reg.add_argument("--gpus", type=int, default=1, help="Number of GPUs on the worker.")
    p_reg.add_argument("--vram-gib", type=float, default=96.0, help="VRAM per GPU in GiB.")
    p_reg.add_argument("--price-hr", type=float, default=None, help="Hourly Spot price in USD.")
    p_reg.add_argument("--host", default=None, help="Public IP, DNS name, or SSH alias.")
    p_reg.add_argument("--access", default=None, help="How peers connect (e.g. 'ssh ...' or 'ssm:i-...').")
    p_reg.add_argument("--priority", choices=("normal", "deadline"), default="normal")
    p_reg.add_argument("--deadline-note", default=None, help="Explicit deadline reason if priority=deadline.")
    p_reg.add_argument("--exclusive", action="store_true", help="Disallow co-locating jobs on active GPUs.")
    p_reg.add_argument("--caches", default=None, help="Comma-separated warm caches (e.g. draft,hf,gr6-el).")
    p_reg.add_argument("--notes", default=None)
    p_reg.add_argument("--session", default=None)
    acli.add_standard_args(p_reg)
    p_reg.set_defaults(func=_cmd_register)

    p_list = sub.add_parser("list", help="List registered Spot GPU workers and per-GPU VRAM leases.")
    p_list.add_argument("--all", action="store_true", help="Include terminated workers.")
    p_list.add_argument("--min-free-vram", type=float, default=None, help="Only show workers that can fit N GiB.")
    p_list.add_argument("--headroom-gib", type=float, default=DEFAULT_HEADROOM_GIB)
    p_list.add_argument("--allow-deadline", action="store_true", help="Include deadline GPUs when checking fit.")
    acli.add_standard_args(p_list)
    p_list.set_defaults(func=_cmd_list)

    p_lease = sub.add_parser("lease", help="Atomically lease GPU VRAM on a registered Spot worker.")
    p_lease.add_argument("worker_id")
    p_lease.add_argument("--job", required=True, help="Logical job name holding this lease.")
    p_lease.add_argument("--vram-gib", type=float, required=True, help="Required VRAM in GiB.")
    p_lease.add_argument("--gpu", default="any", help="GPU index or 'any' (default: any).")
    p_lease.add_argument("--headroom-gib", type=float, default=DEFAULT_HEADROOM_GIB)
    p_lease.add_argument("--eta", default=None, help="Estimated runtime (e.g. 45m, 2h).")
    p_lease.add_argument("--priority", choices=("normal", "deadline"), default="normal")
    p_lease.add_argument("--deadline-note", default=None)
    p_lease.add_argument("--exclusive", action="store_true")
    p_lease.add_argument("--allow-deadline", action="store_true")
    p_lease.add_argument("--session", default=None)
    acli.add_standard_args(p_lease)
    p_lease.set_defaults(func=_cmd_lease)

    p_rel = sub.add_parser("release", help="Release a job's lease; checks refcount before teardown.")
    p_rel.add_argument("worker_id")
    p_rel.add_argument("--job", required=True)
    p_rel.add_argument("--session", default=None)
    p_rel.add_argument("--grace-seconds", type=int, default=DEFAULT_GRACE_SECONDS)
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

    p_term = sub.add_parser("terminate", help="Mark a worker terminated (refuses if active leases remain).")
    p_term.add_argument("worker_id")
    p_term.add_argument("--force", action="store_true")
    acli.add_standard_args(p_term)
    p_term.set_defaults(func=_cmd_terminate)

    p_prune = sub.add_parser("prune", help="Remove old terminated workers from the registry.")
    p_prune.add_argument("--older-than-hours", type=float, default=24.0)
    acli.add_standard_args(p_prune)
    p_prune.set_defaults(func=_cmd_prune)
