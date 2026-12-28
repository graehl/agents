"""Best-effort YA session wake notification for detached agentctl runs.

An armed run is also registered as a pending v0 session wait, so YA shows what
the idle session awaits. The wait is display only; the wake delivers the news and
settles the wait with it, since YA revokes the v0 credential, but not the wake
token, once an idle session's provider process ends.
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import signal
import urllib.error
import urllib.request
from collections.abc import Mapping
from pathlib import Path

import agentctl
import agentctl_ya_waits as ya_waits

WAKE_ENV_PAIRS = (
    ("AGENT_SESSION_WAKE_URL", "AGENT_SESSION_WAKE_TOKEN"),
    ("YEP_SESSION_WAKE_URL", "YEP_SESSION_WAKE_TOKEN"),
)
WAKE_TIMEOUT_SECONDS = 3.0
WAKE_ATTEMPTS = 2
WAKE_TEXT_MAX_CHARS = 2_000
FAILURE_LOG_TAIL_BYTES = 8_192
FAILURE_LOG_LINE_MAX_CHARS = 320
# A payload ended by one of these was asked to stop; SIGKILL stays a failure,
# since the kernel's out-of-memory killer sends it.
CANCEL_RETURNCODES = frozenset({-signal.SIGHUP, -signal.SIGINT, -signal.SIGTERM})


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


WAKE_OPENER = urllib.request.build_opener(_NoRedirect)


def register_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--no-wake",
        action="store_true",
        help="Do not notify the launching YA session when this run finishes.",
    )


def _wake_credentials(env: Mapping[str, str]) -> tuple[str, str]:
    for url_name, token_name in WAKE_ENV_PAIRS:
        url = env.get(url_name, "").strip()
        token = env.get(token_name, "").strip()
        if url and token:
            return url, token
    return "", ""


def on_start(args, state, env) -> None:
    state["wake_opted_out"] = bool(getattr(args, "no_wake", False))
    try:
        launch_depth = int(env.get(agentctl.LAUNCH_DEPTH_ENV, "0") or "0")
    except ValueError:
        launch_depth = 0
    url, token = _wake_credentials(env)
    state["wake_armed"] = bool(
        not state["wake_opted_out"] and launch_depth == 1 and url and token
    )
    if state["wake_armed"]:
        _register_wait(state, env)


def _register_wait(state: dict, env: Mapping[str, str]) -> None:
    """Register before launch, so even an instant run finds its wait to settle."""
    job = state["job"]
    summary = (
        state.get("context_note") or state.get("pre_run_note") or f"agentctl {job}"
    )
    # Run ids count seconds within one project; the suffix keeps two projects apart.
    wait_id = ya_waits.wait_id("agentctl", job, state["run_id"], secrets.token_hex(4))
    fields = {
        "waitId": wait_id,
        "source": "agentctl",
        "label": ya_waits.one_line(
            state.get("launch_name") or job, ya_waits.MAX_LABEL_CHARS
        ),
        "summary": ya_waits.one_line(summary, ya_waits.MAX_TEXT_CHARS),
        **ya_waits.timing_fields(state.get("runtime_estimate_seconds") or 0),
    }
    leases = state.get("gpu_lease_specs") or []
    if leases:
        fields["resources"] = [
            ya_waits.one_line(f"gpu{spec}", ya_waits.MAX_RESOURCE_CHARS)
            for spec in leases[: ya_waits.MAX_RESOURCES]
        ]
    inspect = ya_waits.inspect_entries([state])
    if inspect:
        fields["inspect"] = inspect

    def claim(session_id: str) -> None:
        if session_id:
            state.update(ya_wait_id=wait_id, ya_wait_session_id=session_id)
        else:
            del state["ya_wait_id"], state["ya_wait_session_id"]

    ya_waits.register(env, fields, claim)


def on_launched(state, env) -> None:
    """Add liveness, known only once the wrapper exists."""
    if not state.get("ya_wait_id") or not agentctl.state_live(state):
        return
    unit = state.get("service_unit")
    if unit:
        liveness = {
            "kind": "systemd-user-service",
            "unit": unit,
            "pid": int(state["pid"]),
        }
    elif agentctl.process_visibility_limited():
        # YA would look up a sandbox's pid on the host and call the run dead.
        return
    else:
        liveness = ya_waits.pid_liveness(int(state["pid"]))
    ya_waits.update(
        env, state["ya_wait_session_id"], state["ya_wait_id"], {"liveness": liveness}
    )


def on_launch_aborted(state, env, error) -> None:
    """Settle the wait of a run that never got a wrapper to do it."""
    interrupted = isinstance(error, KeyboardInterrupt)
    _resolve_wait(
        state,
        env,
        "cancelled" if interrupted else "failed",
        f"job {state['job']} not launched: "
        + ("interrupted" if interrupted else type(error).__name__),
    )


def _resolve_wait(
    state: dict, env: Mapping[str, str], status: str, outcome: str
) -> None:
    if state.get("ya_wait_id"):
        ya_waits.resolve(
            env,
            state["ya_wait_session_id"],
            state["ya_wait_id"],
            status,
            outcome,
        )


def _one_line(value: object, max_chars: int) -> str:
    return " ".join(str(value).replace("\0", "").split())[:max_chars]


def _last_log_line(state: dict) -> str:
    path_text = str(state.get("log_path") or "").strip()
    if not path_text:
        return ""
    try:
        with Path(path_text).open("rb") as log:
            log.seek(0, 2)
            size = log.tell()
            log.seek(max(0, size - FAILURE_LOG_TAIL_BYTES))
            lines = log.read().decode("utf-8", errors="replace").splitlines()
    except OSError:
        return ""
    for line in reversed(lines):
        normalized = _one_line(line, FAILURE_LOG_LINE_MAX_CHARS)
        if normalized:
            return normalized
    return ""


def _wake_text(state: dict) -> str:
    fields = [
        "[agentctl-wake]",
        f"job {_one_line(state.get('job', '?'), 160)} finished",
        f"returncode={agentctl.status_returncode_text(state) or 'unknown'}",
        f"elapsed={agentctl.format_duration(agentctl.elapsed_seconds(state))}",
        f"log={_one_line(state.get('log_path', ''), 600)}",
    ]
    output_path = _one_line(state.get("output_path", ""), 600)
    if output_path:
        fields.append(f"out={output_path}")
    if agentctl.status_returncode_exit_code(state) != 0:
        last_line = _last_log_line(state)
        if last_line:
            fields.append(f"last={last_line}")
    return " ".join(fields)[:WAKE_TEXT_MAX_CHARS]


def _failure_summary(error: Exception) -> str:
    if isinstance(error, urllib.error.HTTPError):
        return f"HTTP {error.code}"
    if isinstance(error, urllib.error.URLError):
        reason = error.reason
        if isinstance(reason, OSError) and reason.errno is not None:
            return f"network errno={reason.errno}"
        return f"network {type(reason).__name__}"
    if isinstance(error, OSError) and error.errno is not None:
        return f"network errno={error.errno}"
    return type(error).__name__


def on_finish(state) -> None:
    returncode = agentctl.status_returncode_exit_code(state)
    if returncode == 0:
        status = "completed"
    elif returncode in CANCEL_RETURNCODES:
        status = "cancelled"
    else:
        status = "failed"
    if not _deliver_wake(state, status):
        _resolve_wait(state, os.environ, status, _wake_text(state))


def on_terminated(state) -> None:
    """Settle the wait of a run whose wrapper died before `on_finish`."""
    if state.get("status") == "stopped":
        reason = state.get("stop_reason") or "stopped"
        outcome = f"job {state['job']} stopped: {reason}"
        _resolve_wait(state, os.environ, "cancelled", outcome)
    else:
        _resolve_wait(state, os.environ, "failed", _wake_text(state))


def _deliver_wake(state: dict, wait_status: str) -> bool:
    """Send the wake, which also settles the run's wait; true once accepted.

    A server too old to know the wait fields ignores them.
    """
    if not state.get("wake_armed"):
        return False
    url, token = _wake_credentials(os.environ)
    if not url or not token:
        return False
    text = _wake_text(state)
    message = {
        "text": text,
        "source": "agentctl",
        "jobId": str(state.get("run_id") or ""),
    }
    if state.get("ya_wait_id"):
        message["resolvesWaitIds"] = [state["ya_wait_id"]]
        message["waitStatus"] = wait_status
        message["waitOutcome"] = ya_waits.one_line(text, ya_waits.MAX_TEXT_CHARS)
    body = json.dumps(message, separators=(",", ":")).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    )
    last_error: Exception | None = None
    for _attempt in range(WAKE_ATTEMPTS):
        try:
            with WAKE_OPENER.open(request, timeout=WAKE_TIMEOUT_SECONDS):
                return True
        except Exception as error:  # noqa: BLE001 - best-effort plugin boundary
            last_error = error
    print(
        "agentctl: session wake failed after retry: "
        f"{_failure_summary(last_error or RuntimeError())}",
        flush=True,
    )
    return False


def on_restart(state, args) -> None:
    args.no_wake = bool(state.get("wake_opted_out", False))
