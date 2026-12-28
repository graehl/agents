#!/usr/bin/env python3
"""End-to-end test suite for agentctl + aim plugin.

Stdlib only (no pytest dependency). Each test runs in its own tmp workspace
with a fresh copy of agentctl; no shared state. Run directly:

    python3 tests/test_agentctl.py            # run all
    python3 tests/test_agentctl.py -k chain   # run tests matching 'chain'
    python3 tests/test_agentctl.py -v         # verbose

Exits non-zero on any failure.
"""

from __future__ import annotations

import hashlib
import http.server
import importlib.util
import json
import os
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from pathlib import Path
from typing import ClassVar

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import session_logs

AGENTCTL_FILES = (
    "agentctl",
    "agentctl.py",
    "agentctl_coordination.py",
    "agentctl_gpu.py",
    "agentctl_messages.py",
    "agentctl_source_deps.py",
    "agentctl_ya_waits.py",
    "artifact_meta.py",
    "session_logs.py",
    "scripts/session-turn",
)
AGENTCTL_DIRS = ("agentctl_plugins", "acli")

# What lets a launched job reach the runner's own YA session. Removed from this
# process too, so a test that builds its environment by hand cannot wake that
# session or register waits on it. BASH_ENV re-exports the wake pair.
LIVE_SESSION_ENV = (
    "BASH_ENV",
    "AGENT_SESSION_WAKE_TOKEN",
    "AGENT_SESSION_WAKE_URL",
    "YEP_SESSION_WAKE_TOKEN",
    "YEP_SESSION_WAKE_URL",
    "AGENT_YA_V0_AUTHORIZATION",
    "AGENT_YA_V0_SOCKET",
    "AGENT_YA_V0_URL",
)
for _name in LIVE_SESSION_ENV:
    os.environ.pop(_name, None)


# ---- Workspace fixture ----------------------------------------------------


class Workspace:
    """Isolated agentctl workspace under a tmp dir; auto-cleans on context exit."""

    def __init__(self, *, git: bool = True):
        self.tmp = Path(tempfile.mkdtemp(prefix="agentctl-test-"))
        for f in AGENTCTL_FILES:
            (self.tmp / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO_ROOT / f, self.tmp / f)
        for d in AGENTCTL_DIRS:
            shutil.copytree(
                REPO_ROOT / d,
                self.tmp / d,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
            )
        (self.tmp / "agentctl").chmod(0o755)
        # Sandbox for test artifacts (separate from the agentctl source)
        self.scratch = self.tmp / "_scratch"
        self.scratch.mkdir()
        self.home = self.scratch / "agentctl-home"
        if git:
            subprocess.run(["git", "init", "-q"], cwd=self.tmp, check=True)
            subprocess.run(
                ["git", "config", "user.email", "agentctl-test@example.invalid"],
                cwd=self.tmp,
                check=True,
            )
            subprocess.run(
                ["git", "config", "user.name", "agentctl test"],
                cwd=self.tmp,
                check=True,
            )
            subprocess.run(
                ["git", "add", "--", *AGENTCTL_FILES, *AGENTCTL_DIRS],
                cwd=self.tmp,
                check=True,
            )
            subprocess.run(
                ["git", "commit", "-qm", "fixture"], cwd=self.tmp, check=True
            )

    def commit(self, *paths: Path | str) -> None:
        relative = [str(Path(path).resolve().relative_to(self.tmp)) for path in paths]
        subprocess.run(["git", "add", "--", *relative], cwd=self.tmp, check=True)
        subprocess.run(
            ["git", "commit", "-qm", f"test fixture {time.time_ns()}"],
            cwd=self.tmp,
            check=True,
        )

    def cleanup(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def hermetic_env(self, env_extra=None) -> dict[str, str]:
        env = os.environ.copy()
        # Hermetic: drop ambient agent/harness session vars (the test runner may
        # itself be under an agent, e.g. CLAUDE_CODE_SESSION_ID) so each test
        # controls active-sessions behavior explicitly. Launcher-recorded
        # AGENT_LAUNCH_* facts go too: they outrank harness detection, so a
        # Claude-launched runner would otherwise relabel a Codex test session.
        # BASH_ENV is dropped too: the agentctl wrapper is a bash script, and a
        # launcher such as yepanywhere re-exports AGENTCTL_SESSION_ID via a
        # BASH_ENV bridge that would otherwise defeat the pops below.
        for var in (
            "AGENTCTL_SESSION_ID",
            "AGENT_LAUNCHER",
            "CLAUDE_CODE_SESSION_ID",
            "CODEX_THREAD_ID",
            "AGENTCTL_LAUNCH_DEPTH",
            *LIVE_SESSION_ENV,
            "YEP_DEV_INSTANCE_VERSION",
            "YEP_DEV_INSTANCE_ID",
            "YEP_DEV_BIND_KEY",
            "YEP_DEV_SOURCE_ROOT",
            *(name for name in env if name.startswith("AGENT_LAUNCH_")),
        ):
            env.pop(var, None)
        # Also disable parent-process-tree recovery by default: the test runner
        # is frequently under a `claude --resume <uuid>` / `codex resume <uuid>`
        # ancestor, which agentctl would otherwise recover as the session id.
        # The dedicated recovery tests bypass run() and opt back in.
        env["AGENTCTL_NO_PROC_SESSION_ID"] = "1"
        # Host-wide state (global config, project pointers, GPU leases) stays
        # inside the workspace, never in the real ~/.agentctl.
        env["AGENTCTL_HOME"] = str(self.home)
        if env_extra:
            env.update(env_extra)
        return env

    def run(self, *args, env_extra=None, timeout=20) -> subprocess.CompletedProcess:
        env = self.hermetic_env(env_extra)
        return subprocess.run(
            [str(self.tmp / "agentctl"), *map(str, args)],
            cwd=self.tmp,
            capture_output=True,
            text=True,
            env=env,
            timeout=timeout,
        )

    def popen(self, *args, env_extra=None) -> subprocess.Popen:
        """run()'s env hygiene, for blocking verbs (watch, wait, wait-work)."""
        env = self.hermetic_env(env_extra)
        return subprocess.Popen(
            [str(self.tmp / "agentctl"), *map(str, args)],
            cwd=self.tmp,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
        )

    def state(self, job: str, run_id: str | None = None) -> dict:
        if run_id is None:
            return json.loads(
                (self.tmp / ".agentctl/jobs" / job / "current.json").read_text()
            )
        return json.loads(
            (self.tmp / ".agentctl/runs" / job / run_id / "state.json").read_text()
        )

    def wait_finished(
        self, job: str, *, since_run_id: str | None = None, timeout: float = 10.0
    ) -> dict:
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                s = self.state(job)
                if s.get("status") == "finished" and s.get("run_id") != since_run_id:
                    return s
            except (FileNotFoundError, json.JSONDecodeError):
                pass
            time.sleep(0.05)
        raise TimeoutError(f"job {job!r} did not finish within {timeout}s")

    def dump_path(self, experiment: str, run_id: str) -> Path:
        return self.tmp / "runs/aim" / experiment / "runs" / f"{run_id}.json"


# ---- Test helpers ----------------------------------------------------------


def _assert(cond, msg="assertion failed"):
    if not cond:
        raise AssertionError(msg)


def _start(ws: Workspace, *args) -> subprocess.CompletedProcess:
    """Start without the default launch observation; tests wait explicitly."""
    res = ws.run("start", "--launch-wait", "0", *args)
    _assert(
        res.returncode == 0,
        f"agentctl start failed: rc={res.returncode}\nstdout: {res.stdout}\nstderr: {res.stderr}",
    )
    return res


def _wait_status(ws: Workspace, job: str, status: str, timeout: float = 5.0) -> dict:
    """Poll until `job`'s current state reports `status`; assert on timeout."""
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        try:
            last = ws.state(job)
        except (FileNotFoundError, json.JSONDecodeError):
            time.sleep(0.02)
            continue
        if last.get("status") == status:
            return last
        time.sleep(0.02)
    raise AssertionError(f"job {job!r} never reached {status!r}; last state: {last!r}")


def _status_lines(output: str) -> list[str]:
    return [
        line for line in output.splitlines() if " serial=" in line and " log=" in line
    ]


def _json_record(output: str) -> dict:
    lines = [line for line in output.splitlines() if line.strip()]
    _assert(len(lines) == 1, f"expected one JSONL record, got {lines!r}")
    return json.loads(lines[0])


def _json_records(output: str) -> list[dict]:
    return [json.loads(line) for line in output.splitlines() if line.strip()]


class Skip(Exception):
    """Raised by a test whose precondition this host lacks; reported as SKIP."""


def _require_user_systemd() -> None:
    if not _user_systemd_available():
        raise Skip("no working `systemctl --user`")


def _user_systemd_available() -> bool:
    try:
        result = subprocess.run(
            ["systemctl", "--user", "is-system-running"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=2,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


class _WakeHandler(http.server.BaseHTTPRequestHandler):
    requests: ClassVar[list[dict]] = []
    status = 202

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length))
        self.requests.append(
            {
                "authorization": self.headers.get("Authorization"),
                "body": body,
                "path": self.path,
            }
        )
        self.send_response(self.status)
        self.end_headers()

    def log_message(self, format, *args):
        pass


class WakeServer:
    def __init__(self, status: int = 202):
        self.status = status

    def __enter__(self):
        _WakeHandler.requests = []
        _WakeHandler.status = self.status
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _WakeHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        host, port = self.server.server_address
        self.url = f"http://{host}:{port}/session-wake/test-session"
        return self

    def __exit__(self, exc_type, exc, tb):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    @property
    def requests(self) -> list[dict]:
        return list(_WakeHandler.requests)


def _fake_nvidia_smi(ws: Workspace, row: str) -> dict[str, str]:
    fake_bin = ws.scratch / "bin"
    fake_bin.mkdir(exist_ok=True)
    nvidia_smi = fake_bin / "nvidia-smi"
    nvidia_smi.write_text(
        "#!/bin/sh\n"
        'case "$*" in\n'
        "  *--query-compute-apps*) exit 1 ;;\n"
        "esac\n"
        f"printf '%s\\n' {row!r}\n",
        encoding="utf-8",
    )
    nvidia_smi.chmod(0o755)
    return {"PATH": f"{fake_bin}:{os.environ['PATH']}"}


def _fake_ssh(ws: Workspace, delay: float = 0.0) -> Path:
    fake_bin = ws.scratch / "bin"
    fake_bin.mkdir(exist_ok=True)
    ssh = fake_bin / "ssh"
    ssh.write_text(
        f'#!/bin/sh\nsleep {delay:g}\nshift\nexec "$@"\n',
        encoding="utf-8",
    )
    ssh.chmod(0o755)
    return ssh


def _sequence_nvidia_smi(ws: Workspace, rows: list[str]) -> dict[str, str]:
    fake_bin = ws.scratch / "bin"
    fake_bin.mkdir(exist_ok=True)
    counter = ws.scratch / "nvidia-smi-count"
    cases = "\n".join(
        f"  {index}) row={row!r} ;;" for index, row in enumerate(rows, start=1)
    )
    nvidia_smi = fake_bin / "nvidia-smi"
    nvidia_smi.write_text(
        "#!/bin/sh\n"
        'case "$*" in\n'
        "  *--query-compute-apps*) exit 1 ;;\n"
        "esac\n"
        f"counter={str(counter)!r}\n"
        "count=0\n"
        '[ ! -f "$counter" ] || count=$(cat "$counter")\n'
        "count=$((count + 1))\n"
        'printf \'%s\\n\' "$count" > "$counter"\n'
        'case "$count" in\n'
        f"{cases}\n"
        f"  *) row={rows[-1]!r} ;;\n"
        "esac\n"
        "printf '%s\\n' \"$row\"\n",
        encoding="utf-8",
    )
    nvidia_smi.chmod(0o755)
    return {"PATH": f"{fake_bin}:{os.environ['PATH']}"}


# ---- Tests -----------------------------------------------------------------


def test_yepanywhere_launch_uses_user_service_and_preserves_payload_argv():
    _require_user_systemd()
    ws = Workspace()
    try:
        output = ws.scratch / "user-service-output.txt"
        code = (
            "import json,os,pathlib,time; "
            f"pathlib.Path({str(output)!r}).write_text(json.dumps({{"
            "'literal':'$literal',"
            "'cgroup':pathlib.Path('/proc/self/cgroup').read_text(),"
            "'dev_markers':{name:os.environ.get(name) for name in "
            "('YEP_DEV_INSTANCE_VERSION','YEP_DEV_INSTANCE_ID',"
            "'YEP_DEV_BIND_KEY','YEP_DEV_SOURCE_ROOT')},"
            "'retained':os.environ.get('YEP_SERVICE_TEST_RETAINED')})); "
            "time.sleep(0.2)"
        )
        result = ws.run(
            "start",
            "--no-aim",
            "--launch-wait",
            "0",
            "service-owned",
            "--",
            sys.executable,
            "-c",
            code,
            env_extra={
                "AGENT_LAUNCHER": "yepanywhere",
                "YEP_DEV_INSTANCE_VERSION": "1",
                "YEP_DEV_INSTANCE_ID": "old-wrapper",
                "YEP_DEV_BIND_KEY": "loopback:3400",
                "YEP_DEV_SOURCE_ROOT": "/checkout/ya",
                "YEP_SERVICE_TEST_RETAINED": "yes",
            },
        )
        _assert(result.returncode == 0, result.stderr)
        state = ws.state("service-owned")
        _assert(state["launch_backend"] == "systemd-user-service", state)
        _assert(state["service_unit"].startswith("agentctl-run-"), state)
        finished = ws.wait_finished("service-owned", timeout=5)
        _assert(finished["returncode"] == 0, finished)
        payload = json.loads(output.read_text())
        _assert(payload["literal"] == "$literal", payload)
        _assert(f"/{state['service_unit']}" in payload["cgroup"], payload)
        _assert(
            all(value is None for value in payload["dev_markers"].values()), payload
        )
        _assert(payload["retained"] == "yes", payload)
        _assert(
            not (Path(state["run_dir"]) / "service-environment.pipe").exists(),
            "service environment pipe was not removed",
        )
    finally:
        try:
            state = ws.state("service-owned")
            if state.get("status") in {"launching", "running", "waiting"}:
                ws.run("stop", "service-owned", "--grace", "0.2")
        except (FileNotFoundError, json.JSONDecodeError):
            pass
        ws.cleanup()


def test_user_service_survives_launch_observer_termination():
    _require_user_systemd()
    ws = Workspace()
    observer = None
    try:
        output = ws.scratch / "observer-termination-output.txt"
        code = (
            "import pathlib,time; "
            f"path=pathlib.Path({str(output)!r}); "
            "path.write_text('started\\n'); time.sleep(1); "
            "path.write_text('finished\\n')"
        )
        observer = ws.popen(
            "start",
            "--no-aim",
            "--user-service",
            "--launch-wait",
            "100",
            "observer-killed",
            "--",
            sys.executable,
            "-c",
            code,
        )
        deadline = time.monotonic() + 5
        state = None
        while time.monotonic() < deadline:
            try:
                state = ws.state("observer-killed")
            except (FileNotFoundError, json.JSONDecodeError):
                time.sleep(0.02)
                continue
            if state.get("payload_started_at"):
                break
            time.sleep(0.02)
        _assert(state and state.get("payload_started_at"), state)
        observer.terminate()
        observer.communicate(timeout=2)
        _assert(
            Path(f"/proc/{state['pid']}").exists(),
            "service wrapper died with observer",
        )
        finished = ws.wait_finished("observer-killed", timeout=5)
        _assert(finished["returncode"] == 0, finished)
        _assert(output.read_text() == "finished\n", output.read_text())
    finally:
        if observer is not None and observer.poll() is None:
            observer.kill()
            observer.communicate(timeout=2)
        try:
            state = ws.state("observer-killed")
            if state.get("status") in {"launching", "running", "waiting"}:
                ws.run("stop", "observer-killed", "--grace", "0.2")
        except (FileNotFoundError, json.JSONDecodeError):
            pass
        ws.cleanup()


def test_user_service_opt_out_keeps_process_session_backend():
    ws = Workspace()
    try:
        output = ws.scratch / "process-session-environment.txt"
        result = ws.run(
            "start",
            "--no-aim",
            "--no-user-service",
            "--launch-wait",
            "0",
            "process-owned",
            "--",
            sys.executable,
            "-c",
            (
                "import os,pathlib; "
                f"pathlib.Path({str(output)!r}).write_text("
                "os.environ['YEP_DEV_INSTANCE_ID'])"
            ),
            env_extra={
                "AGENT_LAUNCHER": "yepanywhere",
                "YEP_DEV_INSTANCE_ID": "process-session-owner",
            },
        )
        _assert(result.returncode == 0, result.stderr)
        state = ws.wait_finished("process-owned")
        _assert(state["launch_backend"] == "process-session", state)
        _assert("service_unit" not in state, state)
        _assert(output.read_text() == "process-session-owner", output.read_text())
    finally:
        ws.cleanup()


def test_user_service_unavailable_fails_without_launching_payload():
    ws = Workspace()
    try:
        fake_bin = ws.scratch / "fake-bin"
        fake_bin.mkdir()
        fake_systemd_run = fake_bin / "systemd-run"
        fake_systemd_run.write_text(
            "#!/bin/sh\nprintf 'no user manager\\n' >&2\nexit 1\n"
        )
        fake_systemd_run.chmod(0o755)
        output = ws.scratch / "must-not-exist.txt"
        result = ws.run(
            "start",
            "--no-aim",
            "--user-service",
            "service-unavailable",
            "--",
            sys.executable,
            "-c",
            f"import pathlib; pathlib.Path({str(output)!r}).touch()",
            env_extra={"PATH": f"{fake_bin}:{os.environ['PATH']}"},
        )
        _assert(result.returncode == 1, result)
        _assert("user-service launch failed: no user manager" in result.stderr, result)
        state = ws.state("service-unavailable")
        _assert(state["status"] == "finished", state)
        _assert(state["returncode"] == 1, state)
        _assert(state["launch_backend"] == "systemd-user-service", state)
        _assert(not output.exists(), output)
    finally:
        ws.cleanup()


def test_restart_preserves_user_service_and_stop_controls_unit():
    _require_user_systemd()
    ws = Workspace()
    try:
        first = ws.run(
            "start",
            "--no-aim",
            "--user-service",
            "--launch-wait",
            "0",
            "service-restart",
            "--",
            "sleep",
            "30",
        )
        _assert(first.returncode == 0, first.stderr)
        prior = ws.state("service-restart")
        restarted = ws.run("restart", "service-restart", "--grace", "0.2")
        _assert(restarted.returncode == 0, restarted.stderr)
        current = ws.state("service-restart")
        _assert(current["run_id"] != prior["run_id"], current)
        _assert(current["launch_backend"] == "systemd-user-service", current)
        _assert(current["service_unit"] != prior["service_unit"], current)
        stopped = ws.run("stop", "service-restart", "--grace", "0.2")
        _assert(stopped.returncode == 0, stopped.stderr)
        state = ws.state("service-restart")
        _assert(state["status"] == "stopped", state)
        _assert(not Path(f"/proc/{state['pid']}").exists(), state)
    finally:
        try:
            state = ws.state("service-restart")
            if state.get("status") in {"launching", "running", "waiting"}:
                ws.run("stop", "service-restart", "--grace", "0.2")
        except (FileNotFoundError, json.JSONDecodeError):
            pass
        ws.cleanup()


def test_fleet_watch_wakes_for_idle_local_gpu():
    ws = Workspace()
    try:
        res = ws.run(
            "fleet-watch",
            "--min-free-memory",
            "3000",
            "--poll",
            "0.01",
            env_extra=_fake_nvidia_smi(ws, "0, 46000, 1024, 20, 0"),
        )
        _assert(
            res.returncode == 0,
            f"fleet-watch failed: rc={res.returncode}\n"
            f"stdout: {res.stdout}\nstderr: {res.stderr}",
        )
        payload = _json_record(res.stdout)
        _assert(
            payload["reason"] == "capacity_available",
            f"capacity wake missing: {payload!r}",
        )
        _assert(
            payload["fleet"][0]["target"] == "local",
            f"target missing from output: {payload!r}",
        )
    finally:
        ws.cleanup()


def test_fleet_watch_is_silent_until_a_wake_condition():
    ws = Workspace()
    proc = None
    try:
        env = _sequence_nvidia_smi(ws, ["0, 46000, 40000, 200, 90"])
        proc = ws.popen(
            "fleet-watch",
            "--min-free-memory",
            "30000",
            "--poll",
            "0.01",
            env_extra=env,
        )
        counter = ws.scratch / "nvidia-smi-count"
        deadline = time.monotonic() + 2
        while not counter.exists() and time.monotonic() < deadline:
            time.sleep(0.01)
        _assert(counter.exists(), "fleet-watch did not complete its first GPU probe")
        time.sleep(0.05)
        readable, _, _ = select.select([proc.stdout], [], [], 0)
        _assert(not readable, "fleet-watch emitted output before any wake condition")
    finally:
        if proc is not None and proc.poll() is None:
            proc.terminate()
            proc.communicate(timeout=2)
        ws.cleanup()


def test_fleet_watch_ctrl_c_exits_cleanly_without_output():
    ws = Workspace()
    proc = None
    try:
        env = _sequence_nvidia_smi(ws, ["0, 46000, 40000, 200, 90"])
        proc = ws.popen(
            "fleet-watch",
            "--min-free-memory",
            "30000",
            "--poll",
            "0.01",
            env_extra=env,
        )
        counter = ws.scratch / "nvidia-smi-count"
        deadline = time.monotonic() + 2
        while not counter.exists() and time.monotonic() < deadline:
            time.sleep(0.01)
        _assert(counter.exists(), "fleet-watch did not complete its first GPU probe")
        proc.send_signal(signal.SIGINT)
        stdout, stderr = proc.communicate(timeout=2)
        _assert(proc.returncode == 130, f"unexpected Ctrl-C rc: {proc.returncode}")
        _assert(stdout == "", f"Ctrl-C emitted stdout: {stdout!r}")
        _assert("Traceback" not in stderr, f"Ctrl-C traceback: {stderr!r}")
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            proc.communicate(timeout=2)
        ws.cleanup()


def test_fleet_watch_requires_consecutive_capacity_samples():
    ws = Workspace()
    try:
        env = _sequence_nvidia_smi(
            ws,
            [
                "0, 46000, 1000, 20, 0",
                "0, 46000, 40000, 200, 90",
                "0, 46000, 1000, 20, 0",
            ],
        )
        res = ws.run(
            "fleet-watch",
            "--min-free-memory",
            "30000",
            "--poll",
            "0.01",
            "--timeout",
            "0.3",
            env_extra=env,
        )
        _assert(
            res.returncode == 0,
            f"fleet-watch failed: rc={res.returncode}\n"
            f"stdout: {res.stdout}\nstderr: {res.stderr}",
        )
        _assert(
            (ws.scratch / "nvidia-smi-count").read_text().strip() == "5",
            "transient capacity did not reset the consecutive-sample count",
        )
        payload = _json_record(res.stdout)
        capacity = next(
            event for event in payload["events"] if event["kind"] == "capacity"
        )
        _assert(
            capacity["samples"] == capacity["required_samples"] == 3,
            f"unsupported process-query fallback did not require 3 samples: {payload!r}",
        )
    finally:
        ws.cleanup()


def test_fleet_watch_extends_stability_for_live_unloaded_gpu_process():
    ws = Workspace()
    try:
        fake_bin = ws.scratch / "bin"
        fake_bin.mkdir()
        counter = ws.scratch / "gpu-process-query-count"
        nvidia_smi = fake_bin / "nvidia-smi"
        nvidia_smi.write_text(
            "#!/bin/sh\n"
            'case "$*" in\n'
            "  *--query-compute-apps*)\n"
            f"    counter={str(counter)!r}\n"
            "    count=0\n"
            '    [ ! -f "$counter" ] || count=$(cat "$counter")\n'
            "    count=$((count + 1))\n"
            '    printf \'%s\\n\' "$count" > "$counter"\n'
            f"    [ \"$count\" -ne 1 ] || printf '%s\\n' {os.getpid()}\n"
            "    exit 0\n"
            "    ;;\n"
            "esac\n"
            "printf '%s\\n' '0, 46000, 1000, 20, 0'\n",
            encoding="utf-8",
        )
        nvidia_smi.chmod(0o755)
        res = ws.run(
            "fleet-watch",
            "--min-free-memory",
            "30000",
            "--poll",
            "0.01",
            "--timeout",
            "0.3",
            "--full",
            env_extra={"PATH": f"{fake_bin}:{os.environ['PATH']}"},
        )
        _assert(
            res.returncode == 0,
            f"fleet-watch failed: rc={res.returncode}\n"
            f"stdout: {res.stdout}\nstderr: {res.stderr}",
        )
        payload = _json_record(res.stdout)
        capacity = next(
            event for event in payload["events"] if event["kind"] == "capacity"
        )
        _assert(
            capacity["samples"] == capacity["required_samples"] == 6,
            f"live unloaded process did not extend stability: {payload!r}",
        )
        _assert(
            os.getpid() in capacity["reload_risk_pids"],
            f"reload-risk PID missing: {payload!r}",
        )
    finally:
        ws.cleanup()


def test_fleet_watch_wakes_for_finished_local_job_while_gpu_busy():
    ws = Workspace()
    try:
        _start(ws, "--no-aim", "done", "--", "true")
        ws.wait_finished("done")
        res = ws.run(
            "fleet-watch",
            "--job",
            "local=done",
            "--poll",
            "0.01",
            "--timeout",
            "0.2",
            env_extra=_fake_nvidia_smi(ws, "0, 46000, 12000, 180, 90"),
        )
        _assert(
            res.returncode == 0,
            f"fleet-watch failed: rc={res.returncode}\n"
            f"stdout: {res.stdout}\nstderr: {res.stderr}",
        )
        payload = _json_record(res.stdout)
        _assert(payload["reason"] == "work_ended", payload)
        event = next(event for event in payload["events"] if event["kind"] == "job_end")
        _assert(
            event["name"] == "done"
            and event["status"] == "finished"
            and event["returncode"] == 0,
            f"job wake missing from output: {payload!r}",
        )
    finally:
        ws.cleanup()


def test_fleet_watch_waits_for_either_of_two_local_jobs():
    ws = Workspace()
    proc = None
    first_gate = ws.scratch / "first.done"
    second_gate = ws.scratch / "second.done"
    wait_code = (
        "import pathlib,time,sys;"
        "p=pathlib.Path(sys.argv[1]);"
        "\nwhile not p.exists(): time.sleep(0.01)"
    )
    try:
        _start(
            ws,
            "--no-aim",
            "first",
            "--",
            sys.executable,
            "-c",
            wait_code,
            first_gate,
        )
        _start(
            ws,
            "--no-aim",
            "second",
            "--",
            sys.executable,
            "-c",
            wait_code,
            second_gate,
        )
        _wait_status(ws, "first", "running")
        _wait_status(ws, "second", "running")
        env = _sequence_nvidia_smi(ws, ["0, 46000, 40000, 200, 90"])
        proc = ws.popen(
            "fleet-watch",
            "--job",
            "local=first",
            "--job",
            "local=second",
            "--poll",
            "0.01",
            "--timeout",
            "2",
            env_extra=env,
        )
        counter = ws.scratch / "nvidia-smi-count"
        deadline = time.monotonic() + 2
        while not counter.exists() and time.monotonic() < deadline:
            time.sleep(0.01)
        _assert(counter.exists(), "fleet-watch did not complete its first probe")
        readable, _, _ = select.select([proc.stdout], [], [], 0)
        _assert(not readable, "fleet-watch returned before either watched job ended")

        first_gate.write_text("done\n", encoding="utf-8")
        stdout, stderr = proc.communicate(timeout=2)
        _assert(proc.returncode == 0, f"fleet-watch failed: {stderr}")
        payload = _json_record(stdout)
        ended = {
            event["name"] for event in payload["events"] if event["kind"] == "job_end"
        }
        _assert(ended == {"first"}, f"unexpected completion events: {payload!r}")
        _assert(
            any(
                job["name"] == "second" and job["status"] == "running"
                for job in payload["fleet"][0]["jobs"]
            ),
            f"still-running peer job missing: {payload!r}",
        )
    finally:
        if proc is not None and proc.poll() is None:
            proc.terminate()
            proc.communicate(timeout=2)
        # Releasing the gate does not wait for the job, and cleanup removes
        # the gate's directory; stop the job so nothing is left polling.
        ws.run("stop", "second")
        ws.cleanup()


def test_fleet_watch_pretty_timeout_is_structured_and_definitive():
    ws = Workspace()
    try:
        res = ws.run(
            "fleet-watch",
            "--min-free-memory",
            "30000",
            "--poll",
            "0.01",
            "--timeout",
            "0.03",
            "--pretty",
            env_extra=_fake_nvidia_smi(ws, "0, 46000, 40000, 200, 90"),
        )
        _assert(res.returncode == 1, f"timeout should exit 1: {res.stderr}")
        payload = json.loads(res.stdout)
        _assert(
            payload["kind"] == "fleet_watch"
            and payload["reason"] == "timeout"
            and payload["events"] == [],
            f"timeout event is incomplete: {payload!r}",
        )
        _assert("\n  " in res.stdout, f"--pretty was not indented: {res.stdout!r}")
    finally:
        ws.cleanup()


def test_fleet_watch_rejects_unknown_native_job():
    ws = Workspace()
    try:
        res = ws.run(
            "fleet-watch",
            "--job",
            "local=not-a-job",
            env_extra=_fake_nvidia_smi(ws, "0, 46000, 12000, 180, 90"),
        )
        _assert(res.returncode != 0, "unknown native job should fail")
        _assert(
            "unknown agentctl job" in res.stderr,
            f"actionable unknown-job error missing: {res.stderr!r}",
        )
        error = json.loads(res.stderr.splitlines()[-1])
        _assert(
            res.returncode == 4 and error["error"]["code"] == "not_found",
            f"unknown job did not use the acli not-found error: {res.stderr!r}",
        )
    finally:
        ws.cleanup()


def test_fleet_watch_rejects_disabled_event_only_wake():
    ws = Workspace()
    try:
        res = ws.run(
            "fleet-watch",
            "--job",
            "local=anything",
            "--no-wake-on-job-end",
            "--timeout",
            "0",
        )
        _assert(res.returncode != 0, "watch with no enabled wake must fail")
        _assert(
            "--min-free-memory" in res.stderr,
            f"missing actionable wake-condition error: {res.stderr!r}",
        )
        error = json.loads(res.stderr.splitlines()[-1])
        _assert(
            res.returncode == 2 and error["error"]["code"] == "usage",
            f"invalid wake condition did not use the acli usage error: {res.stderr!r}",
        )
    finally:
        ws.cleanup()


def test_fleet_watch_rejects_alternate_local_project_root():
    ws = Workspace()
    try:
        other = ws.scratch / "other-project"
        other.mkdir()
        res = ws.run(
            "fleet-watch",
            "--no-local",
            "--target",
            "other=local",
            "--root",
            f"other={other}",
            "--min-free-memory",
            "3000",
            env_extra=_fake_nvidia_smi(ws, "0, 46000, 1024, 20, 0"),
        )
        _assert(res.returncode != 0, "alternate local project root must fail loud")
        _assert(
            "local target" in res.stderr and "project root" in res.stderr,
            f"missing actionable local-root error: {res.stderr!r}",
        )
        error = json.loads(res.stderr.splitlines()[-1])
        _assert(
            res.returncode == 2 and error["error"]["code"] == "usage",
            f"invalid local root did not use the acli usage error: {res.stderr!r}",
        )
    finally:
        ws.cleanup()


def test_fleet_watch_bare_ssh_target_needs_no_remote_agentctl():
    ws = Workspace()
    try:
        env = _fake_nvidia_smi(ws, "0, 96000, 32000, 120, 70")
        ssh = _fake_ssh(ws)
        res = ws.run(
            "fleet-watch",
            "--no-local",
            "--target",
            "remote=fake-host",
            "--ssh-bin",
            ssh,
            "--min-free-memory",
            "30000",
            "--poll",
            "0.01",
            env_extra=env,
        )
        _assert(
            res.returncode == 0,
            f"bare SSH fleet-watch failed: rc={res.returncode}\n"
            f"stdout: {res.stdout}\nstderr: {res.stderr}",
        )
        payload = _json_record(res.stdout)
        _assert(
            payload["fleet"][0]["target"] == "remote"
            and payload["fleet"][0]["free_memory_mib"] == 64000,
            f"remote capacity missing: {payload!r}",
        )
        _assert(
            "agentctl" not in res.stderr.lower(),
            f"bare remote incorrectly required agentctl: {res.stderr!r}",
        )
    finally:
        ws.cleanup()


def test_fleet_watch_reads_native_agentctl_job_over_ssh():
    ws = Workspace()
    try:
        _start(ws, "--no-aim", "remote-done", "--", "true")
        ws.wait_finished("remote-done")
        env = _fake_nvidia_smi(ws, "0, 96000, 80000, 200, 90")
        ssh = _fake_ssh(ws)
        res = ws.run(
            "fleet-watch",
            "--no-local",
            "--target",
            "remote=fake-host",
            "--root",
            f"remote={ws.tmp}",
            "--job",
            "remote=remote-done",
            "--ssh-bin",
            ssh,
            "--poll",
            "0.01",
            "--timeout",
            "0.3",
            env_extra=env,
        )
        _assert(
            res.returncode == 0,
            f"native SSH fleet-watch failed: rc={res.returncode}\n"
            f"stdout: {res.stdout}\nstderr: {res.stderr}",
        )
        payload = _json_record(res.stdout)
        event = next(event for event in payload["events"] if event["kind"] == "job_end")
        _assert(
            event["target"] == "remote"
            and event["name"] == "remote-done"
            and event["returncode"] == 0,
            f"native remote completion missing: {payload!r}",
        )
    finally:
        ws.cleanup()


def test_fleet_watch_probes_ssh_targets_concurrently():
    ws = Workspace()
    try:
        env = _fake_nvidia_smi(ws, "0, 96000, 80000, 200, 90")
        ssh = _fake_ssh(ws, delay=0.4)
        started = time.monotonic()
        res = ws.run(
            "fleet-watch",
            "--no-local",
            "--target",
            "one=fake-one",
            "--target",
            "two=fake-two",
            "--pid",
            "one=999991",
            "--pid",
            "two=999992",
            "--ssh-bin",
            ssh,
            "--timeout",
            "1",
            env_extra=env,
        )
        elapsed = time.monotonic() - started
        _assert(
            res.returncode == 0,
            f"multi-SSH fleet-watch failed: rc={res.returncode}\n"
            f"stdout: {res.stdout}\nstderr: {res.stderr}",
        )
        _assert(
            elapsed < 0.95,
            f"SSH probes appear serial: elapsed={elapsed:.3f}s\n{res.stdout}",
        )
        payload = _json_record(res.stdout)
        ended = {
            (event["target"], event["pid"])
            for event in payload["events"]
            if event["kind"] == "pid_end"
        }
        _assert(
            ended == {("one", 999991), ("two", 999992)},
            f"both remote PID results missing: {payload!r}",
        )
    finally:
        ws.cleanup()


def test_no_aim_writes_nothing():
    ws = Workspace()
    try:
        _start(ws, "--no-aim", "trivial", "--", "true")
        ws.wait_finished("trivial")
        _assert(not (ws.tmp / "runs").exists(), "runs/ should not exist for --no-aim")
    finally:
        ws.cleanup()


def test_agent_level_launch_prefers_canonical_session_wake_on_finish():
    ws = Workspace()
    try:
        with WakeServer() as wake:
            res = ws.run(
                "start",
                "--no-aim",
                "wakejob",
                "--",
                "true",
                env_extra={
                    "AGENTCTL_SESSION_ID": "test-session",
                    "AGENT_SESSION_WAKE_TOKEN": "wake-secret",
                    "AGENT_SESSION_WAKE_URL": wake.url,
                    "YEP_SESSION_WAKE_TOKEN": "legacy-secret",
                    "YEP_SESSION_WAKE_URL": "http://127.0.0.1:1/legacy-wake",
                },
            )
            _assert(res.returncode == 0, res.stderr)
            state = ws.wait_finished("wakejob")
            deadline = time.time() + 3
            while not wake.requests and time.time() < deadline:
                time.sleep(0.02)

        _assert(len(wake.requests) == 1, wake.requests)
        request = wake.requests[0]
        _assert(request["authorization"] == "Bearer wake-secret", request)
        _assert(request["path"] == "/session-wake/test-session", request)
        body = request["body"]
        _assert(body["source"] == "agentctl", body)
        _assert(body["jobId"] == state["run_id"], body)
        _assert(
            body["text"].startswith(
                "[agentctl-wake] job wakejob finished returncode=0 elapsed="
            ),
            body,
        )
        _assert(f"log={state['log_path']}" in body["text"], body)
    finally:
        ws.cleanup()


def test_session_wake_uses_complete_legacy_pair_when_canonical_incomplete():
    ws = Workspace()
    try:
        with WakeServer() as wake:
            res = ws.run(
                "start",
                "--no-aim",
                "wakelegacy",
                "--",
                "true",
                env_extra={
                    "AGENTCTL_SESSION_ID": "test-session",
                    "AGENT_SESSION_WAKE_URL": "http://127.0.0.1:1/incomplete",
                    "YEP_SESSION_WAKE_TOKEN": "legacy-secret",
                    "YEP_SESSION_WAKE_URL": wake.url,
                },
            )
            _assert(res.returncode == 0, res.stderr)
            ws.wait_finished("wakelegacy")
            deadline = time.time() + 3
            while not wake.requests and time.time() < deadline:
                time.sleep(0.02)

        _assert(len(wake.requests) == 1, wake.requests)
        request = wake.requests[0]
        _assert(request["authorization"] == "Bearer legacy-secret", request)
        _assert(request["path"] == "/session-wake/test-session", request)
    finally:
        ws.cleanup()


def test_wake_opt_out_and_nested_launch_do_not_post():
    ws = Workspace()
    try:
        with WakeServer() as wake:
            wake_env = {
                "AGENTCTL_SESSION_ID": "test-session",
                "YEP_SESSION_WAKE_TOKEN": "wake-secret",
                "YEP_SESSION_WAKE_URL": wake.url,
            }
            opt_out = ws.run(
                "start",
                "--no-aim",
                "--no-wake",
                "optout",
                "--",
                "true",
                env_extra=wake_env,
            )
            _assert(opt_out.returncode == 0, opt_out.stderr)
            ws.wait_finished("optout")
            nested = ws.run(
                "start",
                "--no-aim",
                "nested",
                "--",
                "true",
                env_extra={**wake_env, "AGENTCTL_LAUNCH_DEPTH": "1"},
            )
            _assert(nested.returncode == 0, nested.stderr)
            ws.wait_finished("nested")
            time.sleep(0.1)

        _assert(wake.requests == [], wake.requests)
    finally:
        ws.cleanup()


def test_wake_failure_retries_once_and_logs_once():
    ws = Workspace()
    try:
        with WakeServer(status=500) as wake:
            res = ws.run(
                "start",
                "--no-aim",
                "--launch-wait",
                "0",
                "wakefail",
                "--",
                "bash",
                "-c",
                "echo final-error; exit 7",
                env_extra={
                    "AGENTCTL_SESSION_ID": "test-session",
                    "YEP_SESSION_WAKE_TOKEN": "wake-secret",
                    "YEP_SESSION_WAKE_URL": wake.url,
                },
            )
            _assert(res.returncode == 0, res.stderr)
            state = ws.wait_finished("wakefail")

        _assert(len(wake.requests) == 2, wake.requests)
        text = wake.requests[0]["body"]["text"]
        _assert("returncode=7" in text and "last=final-error" in text, text)
        log = Path(state["log_path"]).read_text()
        _assert(
            log.count("agentctl: session wake failed after retry: HTTP 500") == 1,
            log,
        )
        _assert("wake-secret" not in log, log)
    finally:
        ws.cleanup()


def test_default_launch_wait_returns_payload_fail_fast():
    ws = Workspace()
    try:
        res = ws.run(
            "start",
            "--no-aim",
            "failfast",
            "--",
            "bash",
            "-c",
            "sleep 0.1; echo startup-failed; exit 7",
        )
        _assert(res.returncode == 7, res)
        _assert("[launch-wait]" in res.stdout, res.stdout)
        _assert("returncode=7" in res.stdout, res.stdout)
        _assert("startup-failed" in res.stdout, res.stdout)
        notes = [
            line
            for line in res.stderr.splitlines()
            if line.startswith("# _acli.commentary: ")
        ]
        _assert(
            res.stderr.startswith("# acli: 1 complete +commentary-lines\n"), res.stderr
        )
        _assert(len(notes) == 1, res.stderr)
        _assert("`failfast-0001` failed (exit 7)" in notes[0], notes)
        _assert("[log](" in notes[0] and "[run record](" in notes[0], notes)
    finally:
        ws.cleanup()


def test_launch_commentary_suppressed_without_declaration():
    ws = Workspace()
    try:
        quiet = ws.run(
            "start", "--no-aim", "quietjob", "--", "true", env_extra={"ACLI_QUIET": "1"}
        )
        omitted = ws.run(
            "start", "--no-aim", "omitjob", "--no-commentary", "--", "true"
        )
        for res in (quiet, omitted):
            _assert(res.returncode == 0, res)
            _assert("_acli.commentary" not in res.stderr, res.stderr)
    finally:
        ws.cleanup()


def test_launch_wait_returns_payload_process_creation_failure():
    ws = Workspace()
    try:
        missing = ws.scratch / "does-not-exist"
        res = ws.run("start", "--no-aim", "missing-exec", "--", str(missing))
        _assert(res.returncode == 127, res)
        _assert("returncode=127" in res.stdout, res.stdout)
        _assert("payload process creation failed" in res.stdout, res.stdout)
        state = ws.state("missing-exec")
        _assert(state["status"] == "finished", state)
        _assert(state["returncode"] == 127, state)
        _assert("payload_started_at" not in state, state)
    finally:
        ws.cleanup()


def test_launch_wait_timer_starts_after_prelaunch_checks():
    ws = Workspace()
    try:
        _start(ws, "--no-aim", "slowdep", "--", "bash", "-c", "sleep 0.4")
        started = time.monotonic()
        res = ws.run(
            "start",
            "--no-aim",
            "--after",
            "slowdep",
            "--after-poll",
            "0.02",
            "--after-heartbeat",
            "0",
            "--launch-wait",
            "0.2",
            "delayed",
            "--",
            "bash",
            "-c",
            "sleep 2",
        )
        elapsed = time.monotonic() - started
        _assert(res.returncode == 0, res)
        _assert(
            elapsed >= 0.45, f"launch wait started before dependency cleared: {elapsed}"
        )
        _assert(
            elapsed < 1.5,
            f"launch wait did not stop after its post-launch window: {elapsed}",
        )
        _assert("running after 0.2s" in res.stdout, res.stdout)
        _assert("start an explicit agentctl wait/watch observer" in res.stderr, res)
    finally:
        ws.run("stop", "delayed")
        ws.cleanup()


def test_wrapper_uses_invocation_cwd_as_project_root():
    ws = Workspace()
    try:
        project = ws.tmp / "_project"
        project.mkdir()
        res = subprocess.run(
            [str(ws.tmp / "agentctl"), "start", "--no-aim", "outside", "--", "true"],
            cwd=project,
            capture_output=True,
            text=True,
            timeout=20,
            env={**os.environ, "AGENTCTL_HOME": str(ws.home)},
        )
        _assert(
            res.returncode == 0,
            f"agentctl start failed: rc={res.returncode}\nstdout: {res.stdout}\nstderr: {res.stderr}",
        )
        deadline = time.time() + 10.0
        current = project / ".agentctl/jobs/outside/current.json"
        while time.time() < deadline:
            if current.exists():
                state = json.loads(current.read_text())
                if state.get("status") == "finished":
                    break
            time.sleep(0.05)
        else:
            raise TimeoutError("outside job did not finish under invocation cwd")
        _assert(
            state["cwd"] == str(project.resolve()), f"cwd mismatch: {state['cwd']!r}"
        )
        _assert(
            str(project / ".agentctl") in state["state_path"],
            f"state path used wrong root: {state['state_path']}",
        )
        _assert(
            not (ws.tmp / ".agentctl/jobs/outside").exists(),
            "wrapper wrote state under code root",
        )
    finally:
        ws.cleanup()


def test_project_env_defaults_are_portable_and_overridable():
    ws = Workspace()
    try:
        (ws.tmp / "agentctl.env").write_text(
            "# Portable project defaults.\n"
            "PII_EVAL_HOME=${AGENTCTL_ROOT}/untracked/pii-eval\n"
            "CALLER_WINS=project\n"
            "EXPLICIT_WINS=project\n"
        )
        out = ws.scratch / "environment.json"
        code = (
            "import json, os, pathlib; "
            f"pathlib.Path({str(out)!r}).write_text(json.dumps({{"
            "'PII_EVAL_HOME': os.environ.get('PII_EVAL_HOME'), "
            "'CALLER_WINS': os.environ.get('CALLER_WINS'), "
            "'EXPLICIT_WINS': os.environ.get('EXPLICIT_WINS')}))"
        )
        res = ws.run(
            "start",
            "--no-aim",
            "--env",
            "EXPLICIT_WINS=explicit",
            "projectenv",
            "--",
            sys.executable,
            "-c",
            code,
            env_extra={"CALLER_WINS": "ambient"},
        )
        _assert(res.returncode == 0, res.stderr)
        state = ws.wait_finished("projectenv")
        values = json.loads(out.read_text())
        _assert(values["PII_EVAL_HOME"] == str(ws.tmp / "untracked/pii-eval"), values)
        _assert(values["CALLER_WINS"] == "ambient", values)
        _assert(values["EXPLICIT_WINS"] == "explicit", values)
        _assert(state["project_env"]["path"] == str(ws.tmp / "agentctl.env"), state)
        _assert(
            state["project_env"]["keys"]
            == ["PII_EVAL_HOME", "CALLER_WINS", "EXPLICIT_WINS"],
            state,
        )
        expected_hash = hashlib.sha256(
            (ws.tmp / "agentctl.env").read_bytes()
        ).hexdigest()
        _assert(state["project_env"]["sha256"] == expected_hash, state)
    finally:
        ws.cleanup()


def test_project_env_can_be_disabled_and_rejects_shell_syntax():
    ws = Workspace()
    try:
        config = ws.tmp / "agentctl.env"
        config.write_text("PROJECT_DEFAULT=enabled\n")
        out = ws.scratch / "disabled.txt"
        res = ws.run(
            "start",
            "--no-aim",
            "--no-project-env",
            "disabled",
            "--",
            sys.executable,
            "-c",
            f"import os, pathlib; pathlib.Path({str(out)!r}).write_text(os.environ.get('PROJECT_DEFAULT', 'unset'))",
        )
        _assert(res.returncode == 0, res.stderr)
        state = ws.wait_finished("disabled")
        _assert(out.read_text() == "unset", out.read_text())
        _assert(state["project_env"] is None, state)

        config.write_text("export PROJECT_DEFAULT=enabled\n")
        rejected = ws.run("start", "--no-aim", "badenv", "--", "true")
        _assert(rejected.returncode != 0, rejected)
        _assert("expected KEY=VALUE" in rejected.stderr, rejected.stderr)
    finally:
        ws.cleanup()


def test_source_env_precedence_stays_below_explicit_env():
    ws = Workspace()
    try:
        (ws.tmp / "agentctl.env").write_text(
            "PROJECT_ONLY=project\nSOURCE_WINS=project\nEXPLICIT_WINS=project\n"
        )
        source_env = ws.scratch / "source-env.sh"
        source_env.write_text(
            "export SOURCE_WINS=source\nexport EXPLICIT_WINS=source\n"
        )
        output = ws.scratch / "precedence.json"
        code = (
            "import json, os, pathlib; "
            f"pathlib.Path({str(output)!r}).write_text(json.dumps({{k: os.environ[k] for k in "
            "['PROJECT_ONLY', 'SOURCE_WINS', 'EXPLICIT_WINS']}))"
        )
        started = ws.run(
            "start",
            "--no-aim",
            "--source-env",
            str(source_env),
            "--env",
            "EXPLICIT_WINS=explicit",
            "envprecedence",
            "--",
            sys.executable,
            "-c",
            code,
            env_extra={"SOURCE_WINS": "ambient"},
        )
        _assert(started.returncode == 0, started.stderr)
        ws.wait_finished("envprecedence")
        values = json.loads(output.read_text())
        _assert(values["PROJECT_ONLY"] == "project", values)
        _assert(values["SOURCE_WINS"] == "source", values)
        _assert(values["EXPLICIT_WINS"] == "explicit", values)
    finally:
        ws.cleanup()


def test_tracked_writes_dump_and_sidecar():
    ws = Workspace()
    try:
        out = ws.scratch / "out.bin"
        _start(
            ws,
            "--experiment",
            "e1",
            "--output",
            f"result={out}",
            "tracked",
            "--",
            "bash",
            "-c",
            f"echo hello > {out}",
        )
        s = ws.wait_finished("tracked")
        exp_dir = ws.tmp / "runs/aim/e1"
        _assert((exp_dir / "manifest.jsonl").exists(), "manifest.jsonl missing")
        dumps = list((exp_dir / "runs").glob("*.json"))
        _assert(len(dumps) == 1, f"expected 1 dump, got {len(dumps)}")
        texts = list((exp_dir / "texts").rglob("meta.markdown.md"))
        _assert(len(texts) == 1, f"expected 1 text snapshot, got {len(texts)}")
        sidecar_path = Path(f"{out}.meta.json")
        _assert(sidecar_path.exists(), "output sidecar not written")
        sidecar = json.loads(sidecar_path.read_text())
        _assert(sidecar["agentctl_run_id"] == s["run_id"])
        _assert(sidecar["output_key"] == "result")
        _assert(sidecar["experiment"] == "e1")
    finally:
        ws.cleanup()


def test_chain_resolves_source():
    ws = Workspace()
    try:
        out1 = ws.scratch / "step1.txt"
        out2 = ws.scratch / "step2.txt"
        _start(
            ws,
            "--experiment",
            "ch",
            "--output",
            f"r={out1}",
            "step1",
            "--",
            "bash",
            "-c",
            f"echo hello > {out1}",
        )
        s1 = ws.wait_finished("step1")
        _start(
            ws,
            "--experiment",
            "ch",
            "--input",
            f"prev={out1}",
            "--output",
            f"f={out2}",
            "step2",
            "--",
            "bash",
            "-c",
            f"cat {out1} > {out2}",
        )
        s2 = ws.wait_finished("step2")
        inp = s2["inputs"]["prev"]
        _assert(inp["source_run_id"] == s1["run_id"], "source_run_id mismatch")
        _assert(inp["source_experiment"] == "ch", "source_experiment mismatch")
        _assert(inp["path"] == str(out1), "path mismatch")
        _assert(inp["source_origin"] == str(out1), "source_origin mismatch")
        _assert("source_command_text" in inp, "source_command_text missing")
    finally:
        ws.cleanup()


def test_input_raw_no_translation():
    ws = Workspace()
    try:
        f = ws.scratch / "f.txt"
        f.write_text("x")
        _start(
            ws, "--experiment", "e", "--input-raw", f"data={f}", "rawjob", "--", "true"
        )
        s = ws.wait_finished("rawjob")
        _assert(s["inputs"]["data"]["raw"] is True, "raw flag missing")
        _assert(
            not any("--data=" in a for a in s["argv"]),
            f"--data= should NOT be in argv, got {s['argv']!r}",
        )
    finally:
        ws.cleanup()


def test_input_translation_appends_to_argv():
    ws = Workspace()
    try:
        f = ws.scratch / "f.txt"
        f.write_text("x")
        _start(ws, "--experiment", "e", "--input", f"data={f}", "trjob", "--", "true")
        s = ws.wait_finished("trjob")
        _assert(
            any(a == f"--data={f}" for a in s["argv"]),
            f"--data={f} expected in argv, got {s['argv']!r}",
        )
        _assert(
            s["inputs"]["data"].get("raw") is not True,
            "non-raw input should not be marked raw",
        )
    finally:
        ws.cleanup()


def test_output_arg_translates_and_declares_output():
    ws = Workspace()
    try:
        out = ws.scratch / "translated.txt"
        _start(
            ws,
            "--experiment",
            "e",
            "--output-arg",
            f"output={out}",
            "--output-hash",
            f"output={out}",
            "outputarg",
            "--",
            sys.executable,
            "-c",
            "import pathlib, sys; pathlib.Path(sys.argv[1].split('=', 1)[1]).write_text('ok')",
        )
        s = ws.wait_finished("outputarg")
        translated = f"--output={out}"
        _assert(
            s["argv"].count(translated) == 1,
            f"expected one {translated!r}: {s['argv']!r}",
        )
        _assert(
            s["outputs"]["output"].get("arg") is True,
            "output arg marker missing",
        )
        _assert(
            s["outputs"]["output"].get("sha256") == hashlib.sha256(b"ok").hexdigest(),
            "translated output hash missing",
        )
        _assert(
            out.read_text() == "ok", "translated output argument did not reach payload"
        )
        _assert(Path(f"{out}.meta.json").exists(), "translated output sidecar missing")
    finally:
        ws.cleanup()


def test_output_arg_requires_keypath():
    ws = Workspace()
    try:
        out = ws.scratch / "unkeyed.txt"
        result = ws.run(
            "start",
            "--output-arg",
            str(out),
            "unkeyed-output",
            "--",
            "true",
        )
        _assert(result.returncode != 0, "bare --output-arg path should fail")
        _assert(
            "--output-arg requires KEY=PATH" in result.stderr,
            f"missing actionable error: {result.stderr!r}",
        )
    finally:
        ws.cleanup()


def test_input_hash_at_launch():
    ws = Workspace()
    try:
        f = ws.scratch / "in.bin"
        content = b"known content"
        f.write_bytes(content)
        _start(
            ws, "--experiment", "e", "--input-hash", f"data={f}", "ihash", "--", "true"
        )
        s = ws.wait_finished("ihash")
        expected = hashlib.sha256(content).hexdigest()
        _assert(
            s["inputs"]["data"]["sha256"] == expected,
            f"sha256 mismatch: got {s['inputs']['data'].get('sha256')!r}",
        )
    finally:
        ws.cleanup()


def test_output_hash_at_completion():
    ws = Workspace()
    try:
        out = ws.scratch / "out.bin"
        _start(
            ws,
            "--experiment",
            "e",
            "--output-hash",
            f"r={out}",
            "ohash",
            "--",
            "bash",
            "-c",
            f"printf 'content' > {out}",
        )
        s = ws.wait_finished("ohash")
        expected = hashlib.sha256(b"content").hexdigest()
        _assert(
            s["outputs"]["r"]["sha256"] == expected,
            f"output sha256 mismatch: got {s['outputs']['r'].get('sha256')!r}",
        )
    finally:
        ws.cleanup()


def test_multiple_inputs_outputs():
    ws = Workspace()
    try:
        a = ws.scratch / "a.txt"
        a.write_text("a")
        b = ws.scratch / "b.txt"
        b.write_text("b")
        o1 = ws.scratch / "o1.txt"
        o2 = ws.scratch / "o2.txt"
        _start(
            ws,
            "--experiment",
            "e",
            "--input",
            f"first={a}",
            "--input",
            f"second={b}",
            "--output",
            f"x={o1}",
            "--output",
            f"y={o2}",
            "multi",
            "--",
            "bash",
            "-c",
            f"echo X > {o1}; echo Y > {o2}",
        )
        s = ws.wait_finished("multi")
        _assert(
            set(s["inputs"].keys()) == {"first", "second"},
            f"inputs keys: {list(s['inputs'].keys())}",
        )
        _assert(
            set(s["outputs"].keys()) == {"x", "y"},
            f"outputs keys: {list(s['outputs'].keys())}",
        )
        _assert(Path(f"{o1}.meta.json").exists(), "o1 sidecar missing")
        _assert(Path(f"{o2}.meta.json").exists(), "o2 sidecar missing")
    finally:
        ws.cleanup()


def test_symlink_records_realpath():
    ws = Workspace()
    try:
        target = ws.scratch / "target.txt"
        target.write_text("data")
        link = ws.scratch / "link.txt"
        link.symlink_to(target)
        # Use absolute symlink path so stat_artifact records realpath when it
        # differs from path (relative paths get pre-resolved).
        _start(
            ws, "--experiment", "e", "--input", f"data={link}", "symjob", "--", "true"
        )
        s = ws.wait_finished("symjob")
        inp = s["inputs"]["data"]
        # When the user passed an absolute symlink, path is the link itself
        # and realpath is the target.
        _assert(
            inp["path"] == str(link), f"path expected to be link, got {inp['path']!r}"
        )
        _assert(
            inp.get("realpath") == str(target.resolve()),
            f"realpath expected {target.resolve()!r}, got {inp.get('realpath')!r}",
        )
    finally:
        ws.cleanup()


def test_directory_input():
    ws = Workspace()
    try:
        d = ws.scratch / "dir"
        d.mkdir()
        (d / "a.txt").write_bytes(b"aaa")
        (d / "b.txt").write_bytes(b"bbbb")
        _start(ws, "--experiment", "e", "--input", f"data={d}", "dirjob", "--", "true")
        s = ws.wait_finished("dirjob")
        inp = s["inputs"]["data"]
        _assert(inp.get("is_dir") is True, "is_dir not True")
        _assert(inp["size"] == 7, f"recursive size expected 7, got {inp['size']!r}")
    finally:
        ws.cleanup()


def test_input_no_sidecar_omits_source():
    ws = Workspace()
    try:
        f = ws.scratch / "untracked.txt"
        f.write_text("preexisting")
        _start(ws, "--experiment", "e", "--input", f"data={f}", "leaf", "--", "true")
        s = ws.wait_finished("leaf")
        inp = s["inputs"]["data"]
        _assert(
            "source_run_id" not in inp,
            "source_run_id should be absent for untracked input",
        )
        _assert("source_dump" not in inp, "source_dump should be absent")
        _assert(inp["path"] == str(f))
    finally:
        ws.cleanup()


def test_missing_output_recorded():
    ws = Workspace()
    try:
        out = ws.scratch / "never_created.bin"
        # Command exits 0 without creating out.
        _start(ws, "--experiment", "e", "--output", f"r={out}", "missjob", "--", "true")
        s = ws.wait_finished("missjob")
        _assert(
            s["outputs"]["r"].get("status") == "missing",
            f"expected status=missing, got {s['outputs']['r']!r}",
        )
        _assert(
            not Path(f"{out}.meta.json").exists(),
            "sidecar should NOT be written for missing output",
        )
    finally:
        ws.cleanup()


def test_sandbox_liveness_visible_pid_mismatch_finishes_unknown():
    ws = Workspace()
    try:
        module_name = "agentctl_under_test_liveness"
        spec = importlib.util.spec_from_file_location(
            module_name, ws.tmp / "agentctl.py"
        )
        assert spec is not None and spec.loader is not None, (
            "could not load agentctl spec"
        )
        mod = importlib.util.module_from_spec(spec)
        old_root = os.environ.get("AGENTCTL_ROOT")
        os.environ["AGENTCTL_ROOT"] = str(ws.tmp)
        try:
            spec.loader.exec_module(mod)
        finally:
            if old_root is None:
                os.environ.pop("AGENTCTL_ROOT", None)
            else:
                os.environ["AGENTCTL_ROOT"] = old_root

        mod.process_visibility_limited = lambda: True  # pyright: ignore[reportAttributeAccessIssue]
        state_path = ws.tmp / ".agentctl/runs/stale/r1/state.json"
        state_path.parent.mkdir(parents=True)
        state = {
            "job": "stale",
            "run_id": "r1",
            "status": "running",
            "pid": os.getpid(),
            "pid_cmdline": "definitely-not-this-process\0",
            "started_at": mod.utc_now(),
            "state_path": str(state_path),
        }
        refreshed = mod.refresh_state(state)
        _assert(refreshed["status"] == "finished", f"status: {refreshed!r}")
        _assert(refreshed["returncode"] == "unknown", f"returncode: {refreshed!r}")
        _assert(
            "_liveness_note" not in refreshed,
            f"liveness note should be absent: {refreshed!r}",
        )
        current = json.loads((ws.tmp / ".agentctl/jobs/stale/current.json").read_text())
        _assert(current["status"] == "finished", f"current status: {current!r}")
    finally:
        ws.cleanup()


def test_static_propagation():
    ws = Workspace()
    try:
        out = ws.scratch / "out.txt"
        _start(
            ws,
            "--experiment",
            "e",
            "--output",
            f"r={out}",
            "--propagate-json",
            '{"loss": 0.5}',
            "prop",
            "--",
            "bash",
            "-c",
            f"echo x > {out}",
        )
        s = ws.wait_finished("prop")
        _assert(s["propagate"] == {"loss": 0.5}, f"state.propagate: {s['propagate']!r}")
        sidecar = json.loads(Path(f"{out}.meta.json").read_text())
        _assert(
            sidecar.get("propagate") == {"loss": 0.5},
            f"sidecar.propagate: {sidecar.get('propagate')!r}",
        )
    finally:
        ws.cleanup()


def test_cooperative_propagation():
    ws = Workspace()
    try:
        out = ws.scratch / "out.txt"
        _start(
            ws,
            "--experiment",
            "e",
            "--output",
            f"r={out}",
            "coop",
            "--",
            "bash",
            "-c",
            f'echo x > {out}; echo \'{{"acc": 0.9}}\' > "$AGENTCTL_RUN_DIR/propagate.json"',
        )
        s = ws.wait_finished("coop")
        _assert(s["propagate"] == {"acc": 0.9}, f"state.propagate: {s['propagate']!r}")
    finally:
        ws.cleanup()


def test_cooperative_declared_json_inputs_outputs():
    ws = Workspace()
    try:
        inp = ws.scratch / "input.txt"
        inp.write_text("declared")
        out = ws.scratch / "output.txt"
        code = (
            "import json, os, pathlib; "
            f"inp = pathlib.Path({str(inp)!r}); "
            f"out = pathlib.Path({str(out)!r}); "
            "out.write_text(inp.read_text()); "
            "decl = pathlib.Path(os.environ['AGENTCTL_RUN_DIR']) / 'declared.json'; "
            "decl.write_text(json.dumps({'inputs': {'data': str(inp)}, "
            "'outputs': {'result': str(out)}}))"
        )
        _start(ws, "--experiment", "e", "declared", "--", sys.executable, "-c", code)
        s = ws.wait_finished("declared")
        _assert(s["inputs"]["data"]["path"] == str(inp), f"input path: {s['inputs']!r}")
        _assert(
            s["inputs"]["data"]["size"] == len("declared"),
            f"input size: {s['inputs']!r}",
        )
        _assert(
            s["outputs"]["result"]["path"] == str(out), f"output path: {s['outputs']!r}"
        )
        _assert(
            s["outputs"]["result"]["size"] == len("declared"),
            f"output size: {s['outputs']!r}",
        )
        _assert(Path(f"{out}.meta.json").exists(), "declared output sidecar missing")
    finally:
        ws.cleanup()


def test_watch_cooperative_declared_json_outputs():
    ws = Workspace()
    try:
        out = ws.scratch / "watch-output.txt"
        code = (
            "import json, os, pathlib; "
            f"out = pathlib.Path({str(out)!r}); "
            "out.write_text('watch'); "
            "decl = pathlib.Path(os.environ['AGENTCTL_RUN_DIR']) / 'declared.json'; "
            "decl.write_text(json.dumps({'outputs': {'result': str(out)}}))"
        )
        _start(
            ws,
            "--watch",
            "--watch-heartbeat",
            "0",
            "--watch-poll",
            "0.05",
            "--experiment",
            "e",
            "watchdecl",
            "--",
            sys.executable,
            "-c",
            code,
        )
        s = ws.state("watchdecl")
        _assert(
            s["outputs"]["result"]["path"] == str(out), f"outputs: {s['outputs']!r}"
        )
        _assert(
            s["outputs"]["result"]["size"] == len("watch"), f"outputs: {s['outputs']!r}"
        )
        _assert(
            Path(f"{out}.meta.json").exists(), "watch-declared output sidecar missing"
        )
    finally:
        ws.cleanup()


def test_start_watch_frontend_loss_preserves_terminal_status():
    ws = Workspace()
    try:
        completed = ws.scratch / "completed"
        proc = ws.popen(
            "start",
            "--no-aim",
            "--watch",
            "--watch-heartbeat",
            "0",
            "--watch-poll",
            "0.05",
            "durablewatch",
            "--",
            sys.executable,
            "-c",
            f"import pathlib, time; time.sleep(0.5); pathlib.Path({str(completed)!r}).touch()",
        )
        _wait_status(ws, "durablewatch", "running")
        proc.terminate()
        proc.wait(timeout=5)

        waited = ws.run(
            "wait",
            "durablewatch",
            "--target",
            "not-running",
            "--poll",
            "0.05",
            "--heartbeat",
            "0",
            "--timeout",
            "5",
        )
        state = ws.state("durablewatch")
        _assert(completed.exists(), "payload should survive loss of the watch frontend")
        _assert(waited.returncode == 0, waited)
        _assert(state.get("returncode") == 0, state)
        _assert(Path(state["exit_status_path"]).exists(), state)
    finally:
        ws.cleanup()


def test_declare_helpers_import_from_external_project():
    ws = Workspace()
    try:
        project = ws.tmp / "_project"
        project.mkdir()
        inp = project / "input.txt"
        inp.write_text("helper")
        out = project / "output.txt"
        code = (
            "from pathlib import Path; "
            "from agentctl import declare_input, declare_output; "
            "declare_input('data', 'input.txt'); "
            "declare_output('result', 'output.txt'); "
            "Path('output.txt').write_text(Path('input.txt').read_text())"
        )
        env = os.environ.copy()
        for var in (
            "AGENTCTL_SESSION_ID",
            "CLAUDE_CODE_SESSION_ID",
            "AGENTCTL_LAUNCH_DEPTH",
            "BASH_ENV",
            "PYTHONPATH",
        ):
            env.pop(var, None)
        env["AGENTCTL_HOME"] = str(ws.home)
        res = subprocess.run(
            [
                str(ws.tmp / "agentctl"),
                "start",
                "--experiment",
                "e",
                "helper",
                "--",
                sys.executable,
                "-c",
                code,
            ],
            cwd=project,
            capture_output=True,
            text=True,
            env=env,
            timeout=20,
        )
        _assert(
            res.returncode == 0,
            f"agentctl start failed: rc={res.returncode}\nstdout: {res.stdout}\nstderr: {res.stderr}",
        )
        deadline = time.time() + 10.0
        current = project / ".agentctl/jobs/helper/current.json"
        while time.time() < deadline:
            if current.exists():
                state = json.loads(current.read_text())
                if state.get("status") == "finished":
                    break
            time.sleep(0.05)
        else:
            raise TimeoutError("helper job did not finish under external project")
        _assert(
            state["returncode"] == 0, f"helper returncode: {state.get('returncode')}"
        )
        _assert(
            state["inputs"]["data"]["path"] == str(inp), f"inputs: {state['inputs']!r}"
        )
        _assert(
            state["outputs"]["result"]["path"] == str(out),
            f"outputs: {state['outputs']!r}",
        )
        _assert(Path(f"{out}.meta.json").exists(), "helper-declared sidecar missing")
    finally:
        ws.cleanup()


def test_propagation_chain():
    ws = Workspace()
    try:
        out1 = ws.scratch / "o1.txt"
        out2 = ws.scratch / "o2.txt"
        _start(
            ws,
            "--experiment",
            "ch",
            "--output",
            f"r={out1}",
            "--propagate-json",
            '{"k": "v"}',
            "p1",
            "--",
            "bash",
            "-c",
            f"echo x > {out1}",
        )
        ws.wait_finished("p1")
        _start(
            ws,
            "--experiment",
            "ch",
            "--input",
            f"prev={out1}",
            "--output",
            f"f={out2}",
            "p2",
            "--",
            "bash",
            "-c",
            f"cat {out1} > {out2}",
        )
        s = ws.wait_finished("p2")
        _assert(
            s["inputs"]["prev"].get("source_facts") == {"k": "v"},
            f"source_facts: {s['inputs']['prev'].get('source_facts')!r}",
        )
    finally:
        ws.cleanup()


def test_nested_agentctl_parent_run():
    ws = Workspace()
    try:
        inner_out = ws.scratch / "inner.txt"
        inner_script = ws.scratch / "inner.sh"
        inner_script.write_text(
            "#!/usr/bin/env bash\n"
            f"{ws.tmp / 'agentctl'} start --experiment nest --output r={inner_out} "
            f"inner -- bash -c 'echo hi > {inner_out}'\n"
            "sleep 1\n"
        )
        inner_script.chmod(0o755)
        ws.commit(inner_script)
        _start(ws, "--experiment", "nest", "outer", "--", str(inner_script))
        outer = ws.wait_finished("outer")
        inner = ws.wait_finished("inner")
        _assert(
            inner.get("parent_run") == outer["run_id"],
            f"inner.parent_run: {inner.get('parent_run')!r} expected {outer['run_id']!r}",
        )
        _assert(
            outer.get("parent_run", "") == "",
            f"outer.parent_run should be empty, got {outer.get('parent_run')!r}",
        )
    finally:
        ws.cleanup()


def test_start_after_agentctl_job_waits_before_payload():
    ws = Workspace()
    try:
        dep_out = ws.scratch / "dep.txt"
        follow_out = ws.scratch / "follow.txt"
        _start(
            ws,
            "--no-aim",
            "slowdep",
            "--",
            "bash",
            "-c",
            f"sleep 0.4; echo dep > {dep_out}",
        )
        _start(
            ws,
            "--no-aim",
            "--after",
            "slowdep",
            "--after-poll",
            "0.05",
            "--after-heartbeat",
            "0",
            "follower",
            "--",
            "bash",
            "-c",
            f"test -s {dep_out}; echo follower > {follow_out}",
        )
        deadline = time.time() + 2.0
        saw_waiting = False
        while time.time() < deadline:
            try:
                s = ws.state("follower")
            except FileNotFoundError:
                time.sleep(0.02)
                continue
            if s.get("status") == "waiting":
                saw_waiting = True
                _assert(
                    s.get("wait_on") == "slowdep",
                    f"wait_on mismatch: {s.get('wait_on')!r}",
                )
                break
            time.sleep(0.02)
        _assert(saw_waiting, "follower never reported waiting")
        s = ws.wait_finished("follower")
        _assert(s["returncode"] == 0, f"follower failed: {s!r}")
        _assert(
            follow_out.read_text().strip() == "follower", "follower payload did not run"
        )
        _assert(s.get("started_at"), "started_at should be set when payload launches")
    finally:
        ws.cleanup()


def test_start_after_running_marker_waits_before_payload():
    ws = Workspace()
    proc = None
    try:
        external_out = ws.scratch / "external.out"
        marker = Path(f"{external_out}.running.md")
        proc = subprocess.Popen(
            [
                "bash",
                "-c",
                f"sleep 0.4; echo '# done' > {external_out}.meta.md; rm -f {marker}",
            ],
            cwd=ws.tmp,
        )
        marker.write_text(
            f"- status: running\n- pid: {proc.pid}\n- out: {external_out}\n"
        )
        follow_out = ws.scratch / "marker-follow.txt"
        _start(
            ws,
            "--no-aim",
            "--after",
            str(external_out),
            "--after-poll",
            "0.05",
            "--after-heartbeat",
            "0",
            "markerfollower",
            "--",
            "bash",
            "-c",
            f"test -s {external_out}.meta.md; echo follower > {follow_out}",
        )
        deadline = time.time() + 2.0
        saw_waiting = False
        while time.time() < deadline:
            try:
                s = ws.state("markerfollower")
            except FileNotFoundError:
                time.sleep(0.02)
                continue
            if s.get("status") == "waiting":
                saw_waiting = True
                _assert(
                    s.get("wait_on") == str(external_out),
                    f"wait_on mismatch: {s.get('wait_on')!r}",
                )
                break
            time.sleep(0.02)
        _assert(saw_waiting, "marker follower never reported waiting")
        s = ws.wait_finished("markerfollower")
        _assert(s["returncode"] == 0, f"marker follower failed: {s!r}")
        _assert(
            follow_out.read_text().strip() == "follower",
            "marker follower payload did not run",
        )
    finally:
        if proc is not None and proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=5)
        ws.cleanup()


def test_start_after_marker_without_sidecar_does_not_launch_payload():
    ws = Workspace()
    proc = None
    try:
        external_out = ws.scratch / "external-no-meta.out"
        marker = Path(f"{external_out}.running.md")
        proc = subprocess.Popen(
            ["bash", "-c", f"sleep 0.2; rm -f {marker}"], cwd=ws.tmp
        )
        marker.write_text(
            f"- status: running\n- pid: {proc.pid}\n- out: {external_out}\n"
        )
        follow_out = ws.scratch / "should-not-exist.txt"
        _start(
            ws,
            "--no-aim",
            "--after",
            str(external_out),
            "--after-poll",
            "0.05",
            "--after-heartbeat",
            "0",
            "markerfail",
            "--",
            "bash",
            "-c",
            f"echo bad > {follow_out}",
        )
        s = ws.wait_finished("markerfail")
        _assert(s["returncode"] != 0, f"markerfail should fail, got {s!r}")
        _assert(
            not follow_out.exists(),
            "payload should not launch for unresolved marker dependency",
        )
    finally:
        if proc is not None and proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=5)
        ws.cleanup()


def test_timeout_duration_options():
    sys.path.insert(0, str(REPO_ROOT))
    import agentctl

    parser = agentctl.build_parser()
    for command in (
        ["wait", "duration"],
        ["watch", "duration"],
        ["wait-gpu"],
        ["wait-work"],
        ["clear", "src/example.py"],
        ["alone"],
    ):
        args = parser.parse_args([*command, "--timeout", "5m"])
        _assert(args.timeout == 300, (command, args.timeout))
    args = agentctl.parse_start_command(
        "start",
        "start",
        ["duration", "--after-timeout", "2h", "--wait-timeout", "1d", "--", "true"],
    )
    _assert(args.after_timeout == 7200, args.after_timeout)
    _assert(args.wait_timeout == 86400, args.wait_timeout)
    _assert(agentctl.parse_duration_seconds("1h30m") == 5400)
    _assert(agentctl.parse_duration_seconds("0.6s") == 1)


def test_wait_and_watch_default_heartbeat_is_nine_minutes():
    sys.path.insert(0, str(REPO_ROOT))
    import agentctl

    parser = agentctl.build_parser()
    wait_args = parser.parse_args(["wait", "heartbeat-default"])
    watch_args = parser.parse_args(["watch", "heartbeat-default"])
    start_args = agentctl.parse_start_command(
        "start", "start", ["heartbeat-default", "--watch", "--", "true"]
    )
    expected = 9 * 60
    _assert(wait_args.heartbeat == expected, wait_args.heartbeat)
    _assert(watch_args.heartbeat == expected, watch_args.heartbeat)
    _assert(start_args.watch_heartbeat == expected, start_args.watch_heartbeat)

    wait_override = parser.parse_args(
        ["wait", "heartbeat-override", "--heartbeat", "60"]
    )
    watch_override = parser.parse_args(
        ["watch", "heartbeat-override", "--heartbeat", "60"]
    )
    start_override = agentctl.parse_start_command(
        "start",
        "start",
        ["heartbeat-override", "--watch-heartbeat", "60", "--", "true"],
    )
    _assert(wait_override.heartbeat == 60, wait_override.heartbeat)
    _assert(watch_override.heartbeat == 60, watch_override.heartbeat)
    _assert(start_override.watch_heartbeat == 60, start_override.watch_heartbeat)


def test_wait_not_running_blocks_on_queued_job():
    # A queued (waiting) --after run is pending, not terminal: `wait --target
    # not-running` must keep blocking through the queued phase.
    ws = Workspace()
    try:
        _start(ws, "--no-aim", "slowdep", "--", "bash", "-c", "sleep 1.2")
        _start(
            ws,
            "--no-aim",
            "--after",
            "slowdep",
            "--after-poll",
            "0.05",
            "--after-heartbeat",
            "0",
            "follower",
            "--",
            "bash",
            "-c",
            "true",
        )
        _wait_status(ws, "follower", "waiting")
        res = ws.run(
            "wait",
            "follower",
            "--target",
            "not-running",
            "--poll",
            "0.1",
            "--heartbeat",
            "0",
            "--timeout",
            "0.4",
        )
        _assert(res.returncode != 0, f"wait released on a queued run: {res.stdout!r}")
        res = ws.run(
            "wait",
            "follower",
            "--target",
            "not-running",
            "--poll",
            "0.1",
            "--heartbeat",
            "0",
            "--timeout",
            "10",
        )
        _assert(
            res.returncode == 0,
            f"wait should succeed once the chain completes: {res.stdout!r} {res.stderr!r}",
        )
        _assert(
            "finished" in res.stdout,
            f"wait should report the terminal status: {res.stdout!r}",
        )
    finally:
        ws.cleanup()


def test_wait_tail_prints_only_after_completion():
    ws = Workspace()
    try:
        _start(
            ws,
            "--no-aim",
            "waittail",
            "--",
            "bash",
            "-c",
            "for i in $(seq 1 15); do echo line-$i; done",
        )
        ws.wait_finished("waittail")
        res = ws.run(
            "wait",
            "waittail",
            "--target",
            "finished",
            "--heartbeat",
            "0",
            "--tail",
            "3",
            "--timeout",
            "5m",
        )
        _assert(res.returncode == 0, f"wait --tail failed: {res.stderr!r}")
        _assert("line-13\nline-14\nline-15\n" in res.stdout, res.stdout)
        _assert("line-12" not in res.stdout, res.stdout)
        _assert(
            res.stdout.index("finished") < res.stdout.index("line-13"),
            f"tail should follow the terminal status: {res.stdout!r}",
        )
    finally:
        ws.cleanup()


def test_wait_all_of_several_jobs_accepts_already_finished_ones():
    ws = Workspace()
    try:
        _start(ws, "--no-aim", "done-early", "--", "bash", "-c", "exit 3")
        ws.wait_finished("done-early")
        _start(ws, "--no-aim", "slow", "--", "bash", "-c", "sleep 0.8")
        res = ws.run(
            "wait",
            "done-early,slow",
            "--poll",
            "0.05",
            "--heartbeat",
            "0",
            "--timeout",
            "10",
        )
        _assert(res.returncode == 3, f"expected first failure rc: {res!r}")
        lines = res.stdout.splitlines()
        _assert(
            lines[0].startswith("done-early ") and "returncode=3" in lines[0],
            res.stdout,
        )
        _assert(lines[1].startswith("slow ") and "returncode=0" in lines[1], res.stdout)
        _assert(ws.state("slow")["status"] == "finished", "wait returned early")
    finally:
        ws.cleanup()


def test_wait_any_returns_on_first_job_and_rejects_unknown_names():
    ws = Workspace()
    try:
        _start(ws, "--no-aim", "quick", "--", "bash", "-c", "true")
        ws.wait_finished("quick")
        _start(ws, "--no-aim", "long", "--", "bash", "-c", "sleep 30")
        res = ws.run(
            "wait", "long", "quick", "--any", "--heartbeat", "0", "--timeout", "5"
        )
        _assert(res.returncode == 0, f"--any should release on quick: {res!r}")
        _assert(res.stdout.startswith("quick "), res.stdout)
        _assert(ws.state("long")["status"] == "running", "long should still run")
        res = ws.run("wait", "long", "no-such-job", "--timeout", "5")
        _assert(
            res.returncode != 0 and "unknown job: no-such-job" in res.stderr,
            f"unknown name should fail before waiting: {res!r}",
        )
        ws.run("stop", "long")
    finally:
        ws.cleanup()


def test_gpu_samples_record_device_load_and_keep_vram_peaks():
    import agentctl_gpu

    busy = agentctl_gpu.GpuDevice(0, "GPU-x", 97887, 60000, 300.0, 600.0, 85.0)
    hidden = agentctl_gpu.GpuDevice(1, "GPU-y", 97887, 700, None, None, None)
    _assert(busy.load() == {"power_pct": 50.0, "util_pct": 85.0, "mem_used_mib": 60000})
    _assert(hidden.load()["power_pct"] is None, hidden.load())
    with tempfile.TemporaryDirectory() as tmp:
        run_dir = Path(tmp)
        agentctl_gpu.append_vram_sample(run_dir, {}, 100.0, (busy, hidden))
        agentctl_gpu.append_vram_sample(run_dir, {0: 4000}, 115.0, (busy,))
        rows = [
            json.loads(line)
            for line in (run_dir / agentctl_gpu.VRAM_SAMPLES_FILENAME)
            .read_text()
            .splitlines()
        ]
        _assert(
            rows[0]["vram_mib"] == {} and set(rows[0]["device"]) == {"0", "1"}, rows[0]
        )
        _assert(rows[1]["device"]["0"]["power_pct"] == 50.0, rows[1])
        _assert(agentctl_gpu.recent_vram_peak(run_dir, 120.0) == {0: 4000})
    shares = {(0, 11): 40.0, (0, 12): 25.0, (0, 13): 10.0, (1, 14): 5.0}
    _assert(
        agentctl_gpu.sm_split(shares, 0, {11, 12})
        == {"sm_ours_pct": 65.0, "sm_others_pct": 10.0}
    )
    _assert(agentctl_gpu.sm_split(None, 0, {11})["sm_ours_pct"] is None)
    with tempfile.TemporaryDirectory() as tmp:
        run_dir = Path(tmp)
        sm = {0: agentctl_gpu.sm_split(shares, 0, {11})}
        agentctl_gpu.append_vram_sample(run_dir, {0: 4000}, 1.0, (busy,), sm)
        row = json.loads((run_dir / agentctl_gpu.VRAM_SAMPLES_FILENAME).read_text())
        _assert(row["device"]["0"]["sm_others_pct"] == 35.0, row)


def test_gpu_lease_amounts_are_exact_and_ignore_driver_overhead():
    sys.path.insert(0, str(REPO_ROOT))
    import agentctl_gpu

    half = agentctl_gpu.parse_lease_request("50%")
    third = agentctl_gpu.parse_lease_request("33.3333333%")
    _assert(half.gpu is None and half.share == agentctl_gpu.Fraction(1, 2), half)
    _assert(agentctl_gpu.parse_lease_request("1:24G").mib == 24 * 1024)
    _assert(agentctl_gpu.parse_lease_request("24000MiB").mib == 24000)
    for bad in ("0.5", "0%", "101%", "24T", "x:5G"):
        try:
            agentctl_gpu.parse_lease_request(bad)
        except ValueError:
            continue
        raise AssertionError(f"accepted {bad!r}")

    # An odd total makes 50% a non-integer MiB amount; overhead outside any
    # compute process (memory.used without processes) must not count.
    device = agentctl_gpu.GpuDevice(0, "GPU-x", 97887, 700)
    one_half = {
        "lease_id": "a",
        "gpu_uuid": "GPU-x",
        "mib": str(half.mib_on(97887)),
        "holder_pid": 11,
    }
    commit = agentctl_gpu.gpu_commitment(device, [one_half], [], lambda pid, _: None)
    _assert(commit.fits(half.mib_on(97887)), commit.describe())
    _assert(not commit.fits(half.mib_on(97887) + 1), commit.describe())
    three = [{**one_half, "lease_id": str(i)} for i in range(2)]
    three_thirds = agentctl_gpu.gpu_commitment(
        device,
        [{**lease, "mib": str(third.mib_on(97887))} for lease in three],
        [],
        lambda pid, _: None,
    )
    _assert(three_thirds.fits(third.mib_on(97887)), three_thirds.describe())

    # A leaseholder using more than it leased commits its actual use; a
    # process no lease owns commits its own use.
    procs = [
        agentctl_gpu.GpuProcess(pid=100, gpu=0, used_mib=60000),
        agentctl_gpu.GpuProcess(pid=200, gpu=0, used_mib=10000),
    ]
    over = agentctl_gpu.gpu_commitment(
        device,
        [one_half],
        procs,
        lambda pid, leases: leases[0] if pid == 100 else None,
    )
    _assert(over.leased == 60000 and over.unleased_use_mib == 10000, over.describe())


def _fake_lease_nvidia_smi(ws: Workspace, total_mib: int = 97887) -> dict[str, str]:
    fake_bin = ws.scratch / "bin"
    fake_bin.mkdir(exist_ok=True)
    nvidia_smi = fake_bin / "nvidia-smi"
    nvidia_smi.write_text(
        "#!/bin/sh\n"
        'case "$*" in\n'
        "  *--query-compute-apps*) exit 0 ;;\n"
        f"  *uuid*) printf '%s\\n' '0, GPU-fake, {total_mib}, 600, 50.0, 600.0, 0' ;;\n"
        f"  *) printf '%s\\n' '0, {total_mib}, 600, 50.0, 0' ;;\n"
        "esac\n",
        encoding="utf-8",
    )
    nvidia_smi.chmod(0o755)
    return {
        "PATH": f"{fake_bin}:{os.environ['PATH']}",
        "AGENTCTL_GPU_LEASE_DIR": str(ws.scratch / "gpu-leases"),
    }


def test_gpu_lease_queues_a_run_until_vram_is_released():
    ws = Workspace()
    try:
        env = _fake_lease_nvidia_smi(ws)
        lease_opts = ("--wait-poll", "0.05", "--wait-heartbeat", "0")
        for job in ("half-a", "half-b"):
            res = ws.run(
                "start",
                "--launch-wait",
                "0",
                "--no-aim",
                *lease_opts,
                "--gpu-lease",
                "50%",
                job,
                "--",
                "bash",
                "-c",
                "sleep 1.5",
                env_extra=env,
            )
            _assert(res.returncode == 0, res.stderr)
        _wait_status(ws, "half-a", "running")
        _wait_status(ws, "half-b", "running")
        res = ws.run(
            "start",
            "--launch-wait",
            "0",
            "--no-aim",
            *lease_opts,
            "--gpu-lease",
            "1G",
            "third",
            "--",
            "bash",
            "-c",
            "true",
            env_extra=env,
        )
        _assert(res.returncode == 0, res.stderr)
        _wait_status(ws, "third", "waiting")
        listing = ws.run("list", "--live", env_extra=env)
        _assert("lease=0:1G(waiting)" in listing.stdout, listing.stdout)
        _assert("lease=gpu0:47.8G" in listing.stdout, listing.stdout)
        _assert("leased=95.6G(2)" in listing.stdout, listing.stdout)
        _assert(" ram=" in listing.stdout, listing.stdout)
        third = ws.wait_finished("third", timeout=15)
        _assert(third["returncode"] == 0, third)
        halves = [ws.state(job) for job in ("half-a", "half-b")]
        _assert(
            any(
                half.get("finished_at") and half["finished_at"] <= third["started_at"]
                for half in halves
            ),
            f"third started while both halves held their leases: {third!r} {halves!r}",
        )
        for job in ("half-a", "half-b"):
            ws.wait_finished(job)
        deadline = time.time() + 5
        while list((ws.scratch / "gpu-leases").glob("*.json")):
            _assert(time.time() < deadline, "finished runs must release their leases")
            time.sleep(0.05)
    finally:
        ws.cleanup()


def test_stop_releases_a_running_jobs_gpu_lease():
    ws = Workspace()
    try:
        env = _fake_lease_nvidia_smi(ws)
        res = ws.run(
            "start",
            "--launch-wait",
            "0",
            "--no-aim",
            "--wait-poll",
            "0.05",
            "--gpu-lease",
            "24G",
            "leased",
            "--",
            "bash",
            "-c",
            "sleep 30",
            env_extra=env,
        )
        _assert(res.returncode == 0, res.stderr)
        _wait_status(ws, "leased", "running")
        deadline = time.time() + 5
        while not ws.state("leased").get("gpu_leases"):
            _assert(time.time() < deadline, "lease was never recorded")
            time.sleep(0.05)
        ws.run("stop", "leased", env_extra=env)
        _assert(
            not list((ws.scratch / "gpu-leases").glob("*.json")),
            "stop must release the stopped run's lease",
        )
        res = ws.run("restart", "leased", env_extra=env)
        _assert(res.returncode == 0, res.stderr)
        _wait_status(ws, "leased", "running")
        _assert(ws.state("leased")["gpu_lease_specs"] == ["0:24G"], ws.state("leased"))
        ws.run("stop", "leased", env_extra=env)
    finally:
        ws.cleanup()


def test_global_env_defaults_yield_to_project_env_and_can_be_skipped():
    ws = Workspace()
    try:
        ws.home.mkdir()
        (ws.home / "agentctl.env").write_text(
            "# machine-wide\nFOO=global\nBAR=global\n", encoding="utf-8"
        )
        (ws.tmp / "agentctl.env").write_text("FOO=project\n", encoding="utf-8")
        out = ws.scratch / "env.txt"
        script = f'printf "%s %s\\n" "$FOO" "$BAR" > {out}'
        _start(ws, "--no-aim", "envs", "--", "bash", "-c", script)
        state = ws.wait_finished("envs")
        _assert(out.read_text() == "project global\n", out.read_text())
        _assert(state["global_env"]["keys"] == ["FOO", "BAR"], state["global_env"])
        _start(
            ws, "--no-aim", "--no-global-env", "noglobal", "--", "bash", "-c", script
        )
        state = ws.wait_finished("noglobal")
        _assert(out.read_text() == "project \n", out.read_text())
        _assert(state["global_env"] is None, state)
    finally:
        ws.cleanup()


def test_global_config_sets_agentctl_settings():
    # A setting read by agentctl itself (not just the payload environment):
    # the lease directory comes from the machine-wide agentctl.env.
    ws = Workspace()
    try:
        env = _fake_lease_nvidia_smi(ws)
        lease_dir = ws.scratch / "configured-leases"
        env.pop("AGENTCTL_GPU_LEASE_DIR")
        ws.home.mkdir()
        (ws.home / "agentctl.env").write_text(
            f"AGENTCTL_GPU_LEASE_DIR={lease_dir}\n", encoding="utf-8"
        )
        res = ws.run(
            "start",
            "--launch-wait",
            "0",
            "--no-aim",
            "--wait-poll",
            "0.05",
            "--gpu-lease",
            "1G",
            "configured",
            "--",
            "bash",
            "-c",
            "sleep 30",
            env_extra=env,
        )
        _assert(res.returncode == 0, res.stderr)
        deadline = time.time() + 5
        while not list(lease_dir.glob("*.json")):
            _assert(time.time() < deadline, "lease not written to configured dir")
            time.sleep(0.05)
        _assert(not (ws.home / "gpu-leases").exists(), "default lease dir was used")
        ws.run("stop", "configured", env_extra=env)
    finally:
        ws.cleanup()


def test_host_list_and_cross_project_wait_reach_other_projects():
    here, there = Workspace(), Workspace()
    try:
        shared = {"AGENTCTL_HOME": str(here.home)}
        res = there.run(
            "start",
            "--launch-wait",
            "0",
            "--no-aim",
            "remote-job",
            "--",
            "bash",
            "-c",
            "sleep 0.8",
            env_extra=shared,
        )
        _assert(res.returncode == 0, res.stderr)
        _start(here, "--no-aim", "local-job", "--", "bash", "-c", "true")
        listing = here.run("list", "--host", "--all")
        _assert(f"== {here.tmp.resolve()} ==" in listing.stdout, listing.stdout)
        _assert(f"== {there.tmp.resolve()} ==" in listing.stdout, listing.stdout)
        _assert("remote-job serial=" in listing.stdout, listing.stdout)
        _assert("local-job serial=" in listing.stdout, listing.stdout)
        structured = _json_record(here.run("list", "--host", "--json").stdout)
        _assert(structured["kind"] == "host_job_list", structured)
        _assert(len(structured["projects"]) == 2, structured)
        res = here.run(
            "wait",
            f"{there.tmp.name}:remote-job,local-job",
            "--poll",
            "0.1",
            "--heartbeat",
            "0",
            "--timeout",
            "10",
        )
        _assert(res.returncode == 0, res)
        _assert(f"{there.tmp.name}:remote-job " in res.stdout, res.stdout)
        _assert(there.state("remote-job")["status"] == "finished", "returned early")
        res = here.run("wait", "no-such-project:x", "--timeout", "1")
        _assert(
            res.returncode != 0 and "unknown project 'no-such-project'" in res.stderr,
            res,
        )
        res = here.run("wait", f"{there.tmp}:no-such-job", "--timeout", "1")
        _assert(res.returncode != 0 and "unknown job" in res.stderr, res)
    finally:
        here.cleanup()
        there.cleanup()


def test_cross_project_wait_retries_transient_status_failures():
    # A status call that times out is retried with a warning; one that keeps
    # failing ends the wait after a bounded number of polls.
    here, there = Workspace(), Workspace()
    flaky = (
        "import subprocess, sys\n"
        "import agentctl\n"
        "real, calls = agentctl.run_agentctl_in_project, [0]\n"
        "def flaky(root, argv):\n"
        "    calls[0] += 1\n"
        "    if calls[0] in FAILING:\n"
        "        raise subprocess.TimeoutExpired(argv, 120)\n"
        "    return real(root, argv)\n"
        "agentctl.run_agentctl_in_project = flaky\n"
        "sys.argv = ['agentctl.py', 'wait', sys.argv[1], '--poll', '0.1',\n"
        "            '--heartbeat', '0', '--timeout', '20']\n"
        "sys.exit(agentctl.main())\n"
    )

    def wait(failing: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, "-c", f"FAILING = {failing}\n" + flaky, spec],
            cwd=here.tmp,
            env=here.hermetic_env({"AGENTCTL_HOME": str(here.home)}),
            capture_output=True,
            text=True,
            timeout=60,
        )

    try:
        shared = {"AGENTCTL_HOME": str(here.home)}
        _start(there, "--no-aim", "remote-job", "--", "bash", "-c", "true")
        there.wait_finished("remote-job")
        here.run("list", "--host", env_extra=shared)  # registers both projects
        there.run("list", env_extra=shared)
        spec = f"{there.tmp}:remote-job"
        res = wait("{1, 2}")
        _assert(res.returncode == 0, res)
        _assert(res.stderr.count("status timed out") == 2, res.stderr)
        _assert("remote-job " in res.stdout, res.stdout)
        res = wait("set(range(1, 100))")
        _assert(res.returncode != 0, res)
        _assert("6 polls in a row" in res.stderr, res.stderr)
    finally:
        here.cleanup()
        there.cleanup()


def test_run_vram_history_feeds_recent_max_and_finished_peak():
    # The fake reports its parent as a 2 GiB compute app: during wrapper
    # sampling that parent is the run's wrapper, so only the background
    # history (not list's own instantaneous query) can attribute it.
    ws = Workspace()
    try:
        fake_bin = ws.scratch / "bin"
        fake_bin.mkdir()
        nvidia_smi = fake_bin / "nvidia-smi"
        nvidia_smi.write_text(
            "#!/bin/sh\n"
            'case "$*" in\n'
            '  *--query-compute-apps*) echo "$PPID, GPU-fake, 2048" ;;\n'
            "  *pmon*) exit 0 ;;\n"
            "  *) echo '0, GPU-fake, 97887, 2600, 120.0, 600.0, 40' ;;\n"
            "esac\n",
            encoding="utf-8",
        )
        nvidia_smi.chmod(0o755)
        env = {
            "PATH": f"{fake_bin}:{os.environ['PATH']}",
            "AGENTCTL_GPU_SAMPLE_SECONDS": "0.1",
        }
        res = ws.run(
            "start",
            "--launch-wait",
            "0",
            "--no-aim",
            "sampled",
            "--",
            "bash",
            "-c",
            "sleep 1",
            env_extra=env,
        )
        _assert(res.returncode == 0, res.stderr)
        samples = ws.tmp / ".agentctl/runs/sampled" / ws.state("sampled")["run_id"]
        deadline = time.time() + 5
        while not (samples / "gpu-samples.jsonl").exists():
            _assert(time.time() < deadline, "wrapper never recorded a VRAM sample")
            time.sleep(0.05)
        listing = ws.run("list", "--live", env_extra=env)
        _assert("vram_max10m=gpu0:2.0G" in listing.stdout, listing.stdout)
        finished = ws.wait_finished("sampled")
        _assert(finished.get("vram_peak_mib") == {"0": 2048}, finished)
        listing = ws.run("list", env_extra=env)
        _assert("vram_peak=gpu0:2.0G" in listing.stdout, listing.stdout)
    finally:
        ws.cleanup()


def test_after_output_of_queued_producer_blocks_then_releases():
    # --after <output> where the producer job is still queued: the target
    # resolves through the producer's declared --output, and a stale completion
    # sidecar from an earlier run must not release the dependent early.
    ws = Workspace()
    try:
        out = ws.scratch / "artifact.txt"
        Path(f"{out}.meta.md").write_text("# stale\n")
        _start(ws, "--no-aim", "slowdep", "--", "bash", "-c", "sleep 0.8")
        _start(
            ws,
            "--no-aim",
            "--after",
            "slowdep",
            "--after-poll",
            "0.05",
            "--after-heartbeat",
            "0",
            "--output",
            str(out),
            "producer",
            "--",
            "bash",
            "-c",
            f"echo fresh > {out}; echo '# fresh' > {out}.meta.md",
        )
        _start(
            ws,
            "--no-aim",
            "--after",
            str(out),
            "--after-poll",
            "0.05",
            "--after-heartbeat",
            "0",
            "follower",
            "--",
            "bash",
            "-c",
            f"grep -q fresh {out}.meta.md",
        )
        _wait_status(ws, "follower", "waiting")
        s = ws.wait_finished("follower")
        # The payload greps for the fresh sidecar: an early release off the
        # stale one would have failed it.
        _assert(
            s["returncode"] == 0,
            f"follower should succeed after the producer completes: {s!r}",
        )
    finally:
        ws.cleanup()


def test_after_output_producer_failure_fails_dependent():
    # A producer that ends without a clean finish fails the artifact wait;
    # the dependent's payload must not run.
    ws = Workspace()
    try:
        out = ws.scratch / "never-made.txt"
        flag = ws.scratch / "should-not-exist.txt"
        _start(ws, "--no-aim", "slowdep", "--", "bash", "-c", "sleep 0.5")
        _start(
            ws,
            "--no-aim",
            "--after",
            "slowdep",
            "--after-poll",
            "0.05",
            "--after-heartbeat",
            "0",
            "--output",
            str(out),
            "producer",
            "--",
            "bash",
            "-c",
            "exit 3",
        )
        _start(
            ws,
            "--no-aim",
            "--after",
            str(out),
            "--after-poll",
            "0.05",
            "--after-heartbeat",
            "0",
            "follower",
            "--",
            "bash",
            "-c",
            f"echo bad > {flag}",
        )
        _wait_status(ws, "follower", "waiting")
        s = ws.wait_finished("follower")
        _assert(
            s["returncode"] != 0, f"failed producer should fail the dependent: {s!r}"
        )
        _assert(not flag.exists(), "payload must not launch when the producer failed")
    finally:
        ws.cleanup()


def test_stop_cancels_queued_run_and_fails_dependent():
    # stop on a waiting run kills the wrapper before the payload ever launches,
    # and the stopped dependency fails --after dependents instead of releasing them.
    ws = Workspace()
    try:
        flag = ws.scratch / "follower-ran.txt"
        flag2 = ws.scratch / "grandchild-ran.txt"
        _start(ws, "--no-aim", "slowdep", "--", "bash", "-c", "sleep 5")
        _start(
            ws,
            "--no-aim",
            "--after",
            "slowdep",
            "--after-poll",
            "0.05",
            "--after-heartbeat",
            "0",
            "follower",
            "--",
            "bash",
            "-c",
            f"echo ran > {flag}",
        )
        _start(
            ws,
            "--no-aim",
            "--after",
            "follower",
            "--after-poll",
            "0.05",
            "--after-heartbeat",
            "0",
            "grandchild",
            "--",
            "bash",
            "-c",
            f"echo ran > {flag2}",
        )
        _wait_status(ws, "follower", "waiting")
        res = ws.run("stop", "follower")
        _assert(
            res.returncode == 0 and "stopped" in res.stdout,
            f"stop should cancel a queued run: rc={res.returncode} {res.stdout!r}",
        )
        _assert(
            ws.state("follower").get("status") == "stopped",
            f"canceled run should be marked stopped: {ws.state('follower')!r}",
        )
        s = ws.wait_finished("grandchild")
        _assert(
            s["returncode"] != 0, f"stopped dependency should fail the dependent: {s!r}"
        )
        _assert(
            not flag.exists() and not flag2.exists(),
            "neither canceled nor dependent payload may run",
        )
    finally:
        ws.run("stop", "slowdep")
        ws.cleanup()


def test_watch_attaches_through_queued_phase():
    # watch on a queued run stays attached through the waiting phase and ends
    # at the terminal state instead of reporting done at status=waiting.
    ws = Workspace()
    try:
        _start(ws, "--no-aim", "slowdep", "--", "bash", "-c", "sleep 0.8")
        _start(
            ws,
            "--no-aim",
            "--after",
            "slowdep",
            "--after-poll",
            "0.05",
            "--after-heartbeat",
            "0",
            "follower",
            "--",
            "bash",
            "-c",
            "true",
        )
        _wait_status(ws, "follower", "waiting")
        proc = ws.popen("watch", "follower", "--poll", "0.1", "--heartbeat", "0")
        out, err = proc.communicate(timeout=15)
        _assert(proc.returncode == 0, f"watch failed: rc={proc.returncode} {err!r}")
        _assert(
            "done: follower" in out and "status=finished" in out,
            f"watch should end at the terminal state, not status=waiting: {out!r}",
        )
    finally:
        ws.cleanup()


def test_watch_tail_does_not_replay_the_full_existing_log():
    ws = Workspace()
    try:
        _start(
            ws,
            "--no-aim",
            "watchtail",
            "--",
            "bash",
            "-c",
            "echo old-1; echo old-2; echo old-3; sleep 0.8; echo new-4",
        )
        state = ws.state("watchtail")
        log_path = Path(state["log_path"])
        deadline = time.time() + 5
        while time.time() < deadline:
            if log_path.exists() and "old-3" in log_path.read_text():
                break
            time.sleep(0.02)
        else:
            raise AssertionError("watchtail did not write its initial log lines")

        proc = ws.popen(
            "watch",
            "watchtail",
            "--poll",
            "0.05",
            "--heartbeat",
            "0",
            "--gpu-patience",
            "0",
            "--tail",
            "2",
        )
        out, err = proc.communicate(timeout=10)
        _assert(proc.returncode == 0, f"watch failed: rc={proc.returncode} {err!r}")
        _assert("old-1" not in out, f"watch replayed pre-tail history: {out!r}")
        _assert(out.count("old-2") == 1 and out.count("old-3") == 1, out)
        _assert(out.count("new-4") == 1, out)
    finally:
        ws.cleanup()


def test_watch_timeout_preserves_initial_tail_and_leaves_job_running():
    ws = Workspace()
    try:
        _start(
            ws,
            "--no-aim",
            "watchtimeout",
            "--",
            "bash",
            "-c",
            "echo old-1; echo old-2; sleep 5",
        )
        state = ws.state("watchtimeout")
        log_path = Path(state["log_path"])
        deadline = time.time() + 5
        while time.time() < deadline:
            if log_path.exists() and "old-2" in log_path.read_text():
                break
            time.sleep(0.02)
        else:
            raise AssertionError("watchtimeout did not write its initial log lines")

        res = ws.run(
            "watch",
            "watchtimeout",
            "--poll",
            "5",
            "--heartbeat",
            "0",
            "--gpu-patience",
            "0",
            "--tail",
            "2",
            "--timeout",
            "0.2",
            timeout=2,
        )
        _assert(
            res.returncode == 124, f"watch timeout rc={res.returncode}: {res.stderr!r}"
        )
        _assert("old-1\nold-2\n" in res.stdout, res.stdout)
        _assert("[agentctl-watch-timeout-v1]" in res.stderr, res.stderr)
        _assert("job=watchtimeout" in res.stderr, res.stderr)
        _assert("timeout=0.2s" in res.stderr, res.stderr)
        _assert(
            ws.state("watchtimeout")["status"] == "running",
            "timing out the monitor must not stop the watched job",
        )
        ws.run("stop", "watchtimeout")
    finally:
        ws.cleanup()


def test_watch_timeout_marker_distinguishes_payload_exit_124():
    ws = Workspace()
    try:
        _start(
            ws,
            "--no-aim",
            "watchfailure",
            "--",
            "bash",
            "-c",
            "sleep 0.2; echo payload-failed; exit 124",
        )
        res = ws.run(
            "watch",
            "watchfailure",
            "--poll",
            "0.05",
            "--heartbeat",
            "0",
            "--gpu-patience",
            "0",
            "--tail",
            "0",
            "--timeout",
            "2",
            timeout=5,
        )
        _assert(res.returncode == 124, f"watch masked payload rc: {res!r}")
        _assert("payload-failed" in res.stdout, res.stdout)
        _assert("returncode=124" in res.stdout, res.stdout)
        _assert("agentctl-watch-timeout-v1" not in res.stderr, res.stderr)
    finally:
        ws.cleanup()


def test_watch_rejects_negative_timeout():
    ws = Workspace()
    try:
        rejected = ws.run("watch", "missing", "--timeout", "-1")
        _assert(rejected.returncode == 2, rejected)
        _assert("non-negative" in rejected.stderr, rejected.stderr)
    finally:
        ws.cleanup()


def test_watch_budgets_gpu_probes_against_timeout():
    for mode_args in (
        ("--notify-max-memory-used", "0", "--heartbeat", "0"),
        ("--heartbeat-gpu", "--heartbeat", "0.01"),
    ):
        ws = Workspace()
        try:
            _start(
                ws,
                "--no-aim",
                "slowgpuwatch",
                "--",
                "bash",
                "-c",
                "sleep 5",
            )
            fake_bin = ws.scratch / "slow-nvidia"
            fake_bin.mkdir()
            fake_smi = fake_bin / "nvidia-smi"
            fake_smi.write_text("#!/bin/sh\nsleep 1\necho '0, 48000, 12000, 180, 50'\n")
            fake_smi.chmod(0o755)
            started = time.monotonic()
            watched = ws.run(
                "watch",
                "slowgpuwatch",
                "--poll",
                "1",
                "--gpu-poll",
                "0.01",
                "--gpu-patience",
                "0",
                "--tail",
                "0",
                "--timeout",
                "0.15",
                *mode_args,
                env_extra={"PATH": f"{fake_bin}:{os.environ['PATH']}"},
                timeout=2,
            )
            elapsed = time.monotonic() - started
            _assert(watched.returncode == 124, watched)
            _assert(elapsed < 0.7, f"GPU probe overran watch timeout: {elapsed:.3f}s")
            ws.run("stop", "slowgpuwatch")
        finally:
            ws.cleanup()


def test_refresh_marks_dead_queued_wrapper_failed():
    # A waiting run whose wrapper process died will never launch its payload:
    # liveness refresh must mark it finished returncode=unknown so dependents
    # and waits fail fast instead of blocking forever.
    ws = Workspace()
    try:
        _start(ws, "--no-aim", "slowdep", "--", "bash", "-c", "sleep 5")
        _start(
            ws,
            "--no-aim",
            "--after",
            "slowdep",
            "--after-poll",
            "0.05",
            "--after-heartbeat",
            "0",
            "follower",
            "--",
            "bash",
            "-c",
            "true",
        )
        s = _wait_status(ws, "follower", "waiting")
        os.kill(int(s["pid"]), 9)
        time.sleep(0.2)
        res = ws.run(
            "wait",
            "follower",
            "--target",
            "not-running",
            "--poll",
            "0.1",
            "--heartbeat",
            "0",
            "--timeout",
            "5",
        )
        _assert(
            res.returncode != 0,
            f"dead queued wrapper should surface as failed: {res.stdout!r}",
        )
        s = ws.state("follower")
        _assert(
            s.get("status") == "finished" and s.get("returncode") == "unknown",
            f"dead queued wrapper should be finished/unknown: {s!r}",
        )
    finally:
        ws.run("stop", "slowdep")
        ws.cleanup()


def test_restart_requeues_behind_same_after_chain():
    # restart preserves the --after chain instead of relaunching unguarded.
    ws = Workspace()
    try:
        _start(ws, "--no-aim", "slowdep", "--", "bash", "-c", "true")
        ws.wait_finished("slowdep")
        _start(
            ws,
            "--no-aim",
            "--after",
            "slowdep",
            "--after-poll",
            "0.05",
            "--after-heartbeat",
            "0",
            "follower",
            "--",
            "bash",
            "-c",
            "true",
        )
        first = ws.wait_finished("follower")
        res = ws.run("restart", "follower")
        _assert(res.returncode == 0, f"restart failed: {res.stderr}")
        s = ws.wait_finished("follower", since_run_id=first["run_id"])
        _assert(
            s.get("wait_after_specs") == ["slowdep"],
            f"restart should requeue behind the same --after chain: {s!r}",
        )
        _assert(s["returncode"] == 0, f"restarted follower failed: {s!r}")
    finally:
        ws.cleanup()


def test_restart_preserves_source_scope_and_launch_wait():
    ws = Workspace()
    try:
        started = ws.run(
            "start",
            "--source-scope",
            "all",
            "--launch-wait",
            "0.05",
            "restart-options",
            "--",
            "true",
        )
        _assert(started.returncode == 0, started)
        first = ws.wait_finished("restart-options")

        restarted = ws.run("restart", "restart-options")
        _assert(restarted.returncode == 0, restarted)
        state = ws.wait_finished("restart-options", since_run_id=first["run_id"])
        _assert(state["source_snapshot"]["source_scope"] == "all", state)
        _assert(state["launch_wait_seconds"] == 0.05, state)
    finally:
        ws.cleanup()


def test_wait_work_times_out_when_nothing_new():
    ws = Workspace()
    try:
        res = ws.run(
            "wait-work", "--timeout", "0.01m", "--poll", "0.1", "--heartbeat", "0"
        )
        _assert(
            res.returncode == 1,
            f"wait-work should exit 1 on timeout: rc={res.returncode}",
        )
        _assert("timeout" in res.stderr, f"timeout should be reported: {res.stderr!r}")
    finally:
        ws.cleanup()


def test_wait_work_wakes_on_new_run():
    # Baselines snapshot at entry: a preexisting run never fires; a fresh
    # launch (new run id) does.
    ws = Workspace()
    proc = None
    try:
        _start(ws, "--no-aim", "preexisting", "--", "bash", "-c", "true")
        ws.wait_finished("preexisting")
        proc = ws.popen("wait-work", "--runs", "--poll", "0.1", "--heartbeat", "0")
        time.sleep(0.4)
        _assert(proc.poll() is None, "wait-work must not fire on preexisting runs")
        _start(ws, "--no-aim", "newjob", "--", "bash", "-c", "true")
        out, err = proc.communicate(timeout=10)
        _assert(
            proc.returncode == 0,
            f"wait-work should wake on a new run: rc={proc.returncode} {err!r}",
        )
        _assert("new run: job=newjob" in out, f"the new run should be named: {out!r}")
        _assert(
            "preexisting" not in out, f"baseline runs must not be reported: {out!r}"
        )
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)
        ws.cleanup()


def test_wait_work_wakes_on_new_on_deck_entry():
    # Works from an empty queue (no on-deck/ dir yet); derived INDEX.md never
    # counts as work.
    ws = Workspace()
    proc = None
    try:
        proc = ws.popen("wait-work", "--on-deck", "--poll", "0.1", "--heartbeat", "0")
        time.sleep(0.3)
        _assert(proc.poll() is None, "wait-work must keep waiting on an empty queue")
        deck = ws.tmp / "on-deck"
        deck.mkdir()
        (deck / "INDEX.md").write_text("| derived |\n")
        (deck / "pilot-a.md").write_text("---\nslug: pilot-a\nstatus: pending\n---\n")
        out, err = proc.communicate(timeout=10)
        _assert(
            proc.returncode == 0,
            f"wait-work should wake on a new entry: rc={proc.returncode} {err!r}",
        )
        _assert(
            "new on-deck entry: on-deck/pilot-a.md" in out,
            f"the new entry should be named: {out!r}",
        )
        _assert(
            "INDEX.md" not in out, f"derived INDEX.md must not be reported: {out!r}"
        )
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)
        ws.cleanup()


def test_wait_work_wakes_on_updated_on_deck_entry():
    # An existing entry is baseline; rewriting it (e.g. blocked -> pending)
    # counts as newly queued work.
    ws = Workspace()
    proc = None
    try:
        deck = ws.tmp / "on-deck"
        deck.mkdir()
        entry = deck / "pilot-a.md"
        entry.write_text("---\nslug: pilot-a\nstatus: blocked\n---\n")
        proc = ws.popen("wait-work", "--on-deck", "--poll", "0.1", "--heartbeat", "0")
        time.sleep(0.3)
        _assert(proc.poll() is None, "wait-work must not fire on a preexisting entry")
        entry.write_text("---\nslug: pilot-a\nstatus: pending\n---\n")
        out, err = proc.communicate(timeout=10)
        _assert(
            proc.returncode == 0,
            f"wait-work should wake on an updated entry: rc={proc.returncode} {err!r}",
        )
        _assert(
            "updated on-deck entry: on-deck/pilot-a.md" in out,
            f"the updated entry should be named: {out!r}",
        )
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)
        ws.cleanup()


def test_list_default_shows_six_recent_finished_jobs():
    ws = Workspace()
    try:
        for idx in range(7):
            job = f"done{idx}"
            _start(ws, "--no-aim", job, "--", "true")
            ws.wait_finished(job)
        res = ws.run("list")
        _assert(res.returncode == 0, f"list failed: {res.stderr}")
        _assert(
            "Live Jobs:\n  none" in res.stdout,
            f"live section should be empty: {res.stdout!r}",
        )
        finished = [line for line in _status_lines(res.stdout) if " finished " in line]
        _assert(
            len(finished) == 6,
            f"default list should show six recent finished jobs: {res.stdout!r}",
        )
    finally:
        ws.cleanup()


def test_status_json_is_explicit_structured_output():
    ws = Workspace()
    try:
        _start(ws, "--no-aim", "json-status", "--", "true")
        state = ws.wait_finished("json-status")

        res = ws.run("status", "--json", "--tail", "1", "json-status")
        _assert(res.returncode == 0, f"status --json failed: {res.stderr}")
        payload = _json_record(res.stdout)
        _assert(payload["kind"] == "job_status", payload)
        _assert(payload["count"] == 1, payload)
        _assert(
            payload["jobs"][0]["run_id"] == state["run_id"]
            and payload["jobs"][0]["status"] == "finished",
            payload,
        )
        _assert(isinstance(payload["jobs"][0]["tail"], list), payload)

        full = ws.run("status", "json-status", "--json", "--full")
        _assert(full.returncode == 0, f"status --json --full failed: {full.stderr}")
        full_job = _json_record(full.stdout)["jobs"][0]
        _assert(full_job["argv"] == ["true"], full_job)
        _assert(full_job["elapsed"], full_job)

        listed = _json_record(ws.run("list", "--json").stdout)
        _assert(listed["kind"] == "job_list", listed)
        _assert(listed["jobs"][0]["job"] == "json-status", listed)
        _assert(
            listed["groups"]
            == [
                {"count": 0, "name": "live_jobs"},
                {"count": 1, "name": "recent_finished_jobs"},
            ],
            listed,
        )
    finally:
        ws.cleanup()


def test_list_show_last_fills_after_running_and_waiting_jobs():
    ws = Workspace()
    try:
        for idx in range(5):
            job = f"past{idx}"
            _start(ws, "--no-aim", job, "--", "true")
            ws.wait_finished(job)
        _start(ws, "--no-aim", "slowdep", "--", "bash", "-c", "sleep 5")
        _start(
            ws,
            "--no-aim",
            "--after",
            "slowdep",
            "--after-poll",
            "0.05",
            "--after-heartbeat",
            "0",
            "blocked",
            "--",
            "true",
        )
        _wait_status(ws, "blocked", "waiting")

        res = ws.run("list", "--show-last", "4")
        _assert(res.returncode == 0, f"list failed: {res.stderr}")
        lines = _status_lines(res.stdout)
        _assert(
            any(line.startswith("slowdep ") and " running " in line for line in lines),
            f"running job should be listed as live: {res.stdout!r}",
        )
        _assert(
            any(line.startswith("blocked ") and " waiting " in line for line in lines),
            f"waiting --after job should be listed as live: {res.stdout!r}",
        )
        finished = [line for line in lines if " finished " in line]
        _assert(
            len(finished) == 2,
            f"--show-last 4 should fill two recent rows after two live rows: {res.stdout!r}",
        )

        live_only = ws.run("list", "--running-only")
        _assert(live_only.returncode == 0, f"live-only list failed: {live_only.stderr}")
        live_lines = _status_lines(live_only.stdout)
        _assert(
            len(live_lines) == 2
            and all(" finished " not in line for line in live_lines),
            f"--running-only should include running/waiting but no finished rows: {live_only.stdout!r}",
        )
    finally:
        ws.run("stop", "blocked")
        ws.run("stop", "slowdep")
        ws.cleanup()


def test_script_override():
    ws = Workspace()
    try:
        sc = ws.scratch / "code.py"
        sc.write_bytes(b"# hello")
        ws.commit(sc)
        _start(
            ws,
            "--experiment",
            "e",
            "--script",
            str(sc),
            "scov",
            "--",
            "bash",
            "-c",
            "true",
        )
        s = ws.wait_finished("scov")
        _assert(
            s["script"]["path"] == str(sc.resolve()),
            f"script.path: {s['script']['path']!r}",
        )
        expected = hashlib.sha256(b"# hello").hexdigest()
        _assert(s["script"]["sha256"] == expected, "script sha256 mismatch")
        _assert(s["script"]["selection"] == "explicit", s["script"])
        _assert(s["script"]["git_path"] == "_scratch/code.py", s["script"])
        _assert(len(s["script"]["git_blob"]) in {40, 64}, s["script"])
    finally:
        ws.cleanup()


def test_tracked_run_requires_git_but_no_aim_does_not():
    ws = Workspace(git=False)
    try:
        rejected = ws.run("start", "tracked", "--", "true")
        _assert(rejected.returncode != 0, rejected)
        _assert("require a Git checkout" in rejected.stderr, rejected.stderr)

        _start(ws, "--no-aim", "trivial", "--", "true")
        state = ws.wait_finished("trivial")
        _assert(state["returncode"] == 0, state)
        _assert(state["source_snapshot"] is None, state)
    finally:
        ws.cleanup()


def test_tracked_run_rejects_dirty_tracked_source():
    ws = Workspace()
    try:
        with (ws.tmp / "agentctl.py").open("a", encoding="utf-8") as handle:
            handle.write("\n# dirty test\n")
        rejected = ws.run("start", "dirty", "--", "true")
        _assert(rejected.returncode != 0, rejected)
        _assert(
            "tracked/index changes must be committed" in rejected.stderr,
            rejected.stderr,
        )
    finally:
        ws.cleanup()


def test_tracked_run_allows_dirty_docs_by_default():
    ws = Workspace()
    try:
        root_doc = ws.tmp / "STATUS.md"
        nested_doc = ws.tmp / "tasks/progress.md"
        nested_doc.parent.mkdir()
        root_doc.write_text("initial\n", encoding="utf-8")
        nested_doc.write_text("initial\n", encoding="utf-8")
        ws.commit(root_doc, nested_doc)
        root_doc.write_text("updated\n", encoding="utf-8")
        nested_doc.write_text("updated\n", encoding="utf-8")

        started = ws.run("start", "--launch-wait", "0", "docs", "--", "true")
        _assert(started.returncode == 0, started)
        state = ws.wait_finished("docs")
        _assert(state["returncode"] == 0, state)
        _assert(state["source_snapshot"]["source_scope"] == "non-doc", state)
    finally:
        ws.cleanup()


def test_selected_markdown_script_remains_commit_bound():
    ws = Workspace()
    try:
        script = ws.tmp / "workflow.md"
        script.write_text("committed instructions\n", encoding="utf-8")
        ws.commit(script)
        script.write_text("dirty instructions\n", encoding="utf-8")

        rejected = ws.run(
            "start", "--script", str(script), "markdown-script", "--", "true"
        )
        _assert(rejected.returncode != 0, rejected)
        _assert("file differs from the recorded commit" in rejected.stderr, rejected)
        _assert("workflow.md" in rejected.stderr, rejected.stderr)
    finally:
        ws.cleanup()


def test_tracked_run_source_scope_all_rejects_dirty_docs():
    ws = Workspace()
    try:
        doc = ws.tmp / "STATUS.md"
        doc.write_text("initial\n", encoding="utf-8")
        ws.commit(doc)
        doc.write_text("updated\n", encoding="utf-8")

        rejected = ws.run("start", "--source-scope", "all", "docs", "--", "true")
        _assert(rejected.returncode != 0, rejected)
        _assert("tracked/index changes must be committed" in rejected.stderr, rejected)
        _assert("STATUS.md" in rejected.stderr, rejected.stderr)
    finally:
        ws.cleanup()


def test_tracked_git_admission_probes_fail_closed():
    for failed_probe in ("status", "ls-files", "show"):
        ws = Workspace()
        try:
            script = ws.scratch / "probe-script.sh"
            script.write_text("#!/bin/sh\nexit 0\n")
            script.chmod(0o755)
            ws.commit(script)
            fake_bin = ws.scratch / f"git-failure-{failed_probe}"
            fake_bin.mkdir()
            fake_git = fake_bin / "git"
            real_git = shutil.which("git")
            _assert(real_git is not None)
            fake_git.write_text(
                "#!/bin/sh\n"
                f'if [ "$1" = {failed_probe!r} ]; then\n'
                "  echo injected-git-probe-failure >&2\n"
                "  exit 70\n"
                "fi\n"
                f'exec {real_git!r} "$@"\n'
            )
            fake_git.chmod(0o755)

            rejected = ws.run(
                "start",
                "--script",
                str(script),
                f"gitprobe-{failed_probe}",
                "--",
                "sh",
                str(script),
                env_extra={"PATH": f"{fake_bin}:{os.environ['PATH']}"},
            )
            _assert(rejected.returncode != 0, rejected)
            _assert("Git probe failed" in rejected.stderr, rejected.stderr)
            _assert(failed_probe in rejected.stderr, rejected.stderr)
        finally:
            ws.cleanup()


def test_non_pixi_manifest_flag_does_not_select_a_pixi_environment():
    ws = Workspace()
    try:
        manifest = ws.scratch / "configs/job.json"
        started = ws.run(
            "start",
            "notpixi",
            "--",
            "true",
            "--manifest-path",
            str(manifest),
        )
        _assert(started.returncode == 0, started.stderr)
        state = ws.wait_finished("notpixi")
        _assert(state["returncode"] == 0, state)
    finally:
        ws.cleanup()


def test_tracked_run_allows_dirty_aim_bookkeeping():
    ws = Workspace()
    try:
        manifest = ws.tmp / "runs/aim/prior/manifest.jsonl"
        manifest.parent.mkdir(parents=True)
        manifest.write_text('{"ref": "prior"}\n', encoding="utf-8")
        ws.commit(manifest)
        with manifest.open("a", encoding="utf-8") as handle:
            handle.write('{"ref": "failed-audit"}\n')

        _start(ws, "--experiment", "prior", "after-audit", "--", "true")
        state = ws.wait_finished("after-audit")
        _assert(state["returncode"] == 0, state)
        visible = subprocess.check_output(
            ["git", "status", "--short", "--", "runs/aim"],
            cwd=ws.tmp,
            text=True,
        )
        _assert("runs/aim/prior/manifest.jsonl" in visible, visible)
    finally:
        ws.cleanup()


def test_tracked_run_rejects_source_moved_into_aim_bookkeeping():
    ws = Workspace()
    try:
        source = ws.tmp / "tracked-source.txt"
        source.write_text("source\n", encoding="utf-8")
        ws.commit(source)
        destination = ws.tmp / "runs/aim/prior/tracked-source.txt"
        destination.parent.mkdir(parents=True)
        source.rename(destination)

        rejected = ws.run("start", "moved-source", "--", "true")
        _assert(rejected.returncode != 0, rejected)
        _assert(
            "tracked/index changes must be committed" in rejected.stderr,
            rejected.stderr,
        )
    finally:
        ws.cleanup()


def test_tracked_run_rejects_untracked_python_source():
    ws = Workspace()
    try:
        (ws.scratch / "helper.py").write_text("VALUE = 1\n", encoding="utf-8")
        rejected = ws.run("start", "untracked", "--", "true")
        _assert(rejected.returncode != 0, rejected)
        _assert("all non-ignored Python source must be committed" in rejected.stderr)
        _assert("_scratch/helper.py" in rejected.stderr, rejected.stderr)
    finally:
        ws.cleanup()


def test_tracked_run_allows_ignored_environment_and_declared_data():
    ws = Workspace()
    try:
        ignore = ws.tmp / ".gitignore"
        manifest = ws.tmp / "pixi.toml"
        lock = ws.tmp / "pixi.lock"
        ignore.write_text(".pixi/\n", encoding="utf-8")
        manifest.write_text("[project]\nname = 'test'\n", encoding="utf-8")
        lock.write_text("version: 6\nenvironments: {}\n", encoding="utf-8")
        ws.commit(ignore, manifest, lock)

        derived_python = ws.tmp / ".pixi/envs/default/lib/site.py"
        derived_python.parent.mkdir(parents=True)
        derived_python.write_text("DERIVED = True\n", encoding="utf-8")
        intermediate = ws.scratch / "intermediate.jsonl"
        intermediate.write_text('{"row": 1}\n', encoding="utf-8")

        _start(
            ws,
            "--input-raw",
            f"intermediate={intermediate}",
            "derivedstate",
            "--",
            "true",
        )
        state = ws.wait_finished("derivedstate")
        _assert(state["returncode"] == 0, state)
        _assert(
            state["inputs"]["intermediate"]["path"] == str(intermediate),
            state["inputs"],
        )
        _assert(state["source_snapshot"]["untracked_python_count"] == 0, state)
    finally:
        ws.cleanup()


def test_uncommitted_explicit_script_hash_is_diagnostic_only():
    ws = Workspace()
    try:
        script = ws.scratch / "experiment.sh"
        script.write_text("#!/usr/bin/env bash\ntrue\n", encoding="utf-8")
        expected = hashlib.sha256(script.read_bytes()).hexdigest()
        rejected = ws.run(
            "start", "--script", str(script), "offgit", "--", "bash", str(script)
        )
        _assert(rejected.returncode != 0, rejected)
        _assert("not recoverable from the recorded commit" in rejected.stderr)
        _assert(f"sha256={expected}" in rejected.stderr, rejected.stderr)
    finally:
        ws.cleanup()


def test_pixi_lock_and_machine_identity_are_recorded():
    ws = Workspace()
    try:
        manifest = ws.tmp / "pixi.toml"
        manifest.write_text("[project]\nname = 'test'\n", encoding="utf-8")
        ws.commit(manifest)
        rejected = ws.run("start", "missinglock", "--", "true")
        _assert(rejected.returncode != 0, rejected)
        _assert("requires both" in rejected.stderr, rejected.stderr)

        lock = ws.tmp / "pixi.lock"
        lock.write_text("version: 6\nenvironments: {}\n", encoding="utf-8")
        ws.commit(lock)
        _start(ws, "--experiment", "repro", "captured", "--", "true")
        state = ws.wait_finished("captured")
        source = state["source_snapshot"]
        _assert(source["status"] == "committed", source)
        _assert(source["execution_guarantee"] == "admission-time-only", source)
        _assert(source["execution_tree"] == "mutable-shared-worktree", source)
        _assert(source["launch_check_at"], source)
        _assert(source["git_commit"], source)
        _assert("environment:pixi.toml" in source["files"], source)
        _assert("environment:pixi.lock" in source["files"], source)
        _assert(state["machine_snapshot"]["hostname"], state["machine_snapshot"])
        _assert(state["machine_snapshot"]["python_version"], state["machine_snapshot"])

        dump = json.loads(ws.dump_path("repro", state["run_id"]).read_text())
        _assert(dump["params"]["source"] == source, dump["params"]["source"])
        _assert(
            dump["params"]["machine"]["hostname"]
            == state["machine_snapshot"]["hostname"],
            dump["params"]["machine"],
        )
    finally:
        ws.cleanup()


def _foreign_pixi_env(root: Path, *, git: bool = True) -> Path:
    """Build an out-of-project Pixi env root; return its fake `python`."""
    env_root = root / "envs" / "encoder"
    interpreter = env_root / ".pixi/envs/default/bin/python"
    interpreter.parent.mkdir(parents=True)
    interpreter.write_text("#!/usr/bin/env bash\nexit 0\n", encoding="utf-8")
    interpreter.chmod(0o755)
    (env_root / "pixi.toml").write_text("[project]\nname = 'enc'\n", encoding="utf-8")
    (env_root / "pixi.lock").write_text(
        "version: 6\nenvironments: {}\n", encoding="utf-8"
    )
    if git:
        for args in (
            ["git", "init", "-q"],
            ["git", "config", "user.email", "agentctl-test@example.invalid"],
            ["git", "config", "user.name", "agentctl test"],
            ["git", "commit", "-qm", "empty", "--allow-empty"],
        ):
            subprocess.run(args, cwd=root, check=True)
    return interpreter


def _foreign_commit(root: Path, *paths: Path) -> None:
    relative = [str(path.resolve().relative_to(root.resolve())) for path in paths]
    subprocess.run(["git", "add", "--", *relative], cwd=root, check=True)
    subprocess.run(
        ["git", "commit", "-qm", f"foreign fixture {time.time_ns()}"],
        cwd=root,
        check=True,
    )


def test_cross_repo_environment_is_pinned_to_its_own_checkout():
    ws = Workspace()
    foreign = Path(tempfile.mkdtemp(prefix="agentctl-test-foreign-"))
    try:
        interpreter = _foreign_pixi_env(foreign)
        env_root = interpreter.parents[4]
        manifest = env_root / "pixi.toml"
        lock = env_root / "pixi.lock"

        uncommitted = ws.run("start", "crossrepo", "--", str(interpreter), "-c", "0")
        _assert(uncommitted.returncode != 0, uncommitted)
        _assert("cross-repo environment" in uncommitted.stderr, uncommitted.stderr)
        _assert(
            "not recoverable from the recorded commit" in uncommitted.stderr,
            uncommitted.stderr,
        )

        _foreign_commit(foreign, manifest, lock)
        committed_lock = lock.read_text(encoding="utf-8")
        lock.write_text(committed_lock + "# edited\n", encoding="utf-8")
        dirty = ws.run("start", "crossrepo", "--", str(interpreter), "-c", "0")
        _assert(dirty.returncode != 0, dirty)
        _assert("cross-repo environment" in dirty.stderr, dirty.stderr)
        _assert("differs from the recorded commit" in dirty.stderr, dirty.stderr)
        lock.write_text(committed_lock, encoding="utf-8")

        _start(
            ws, "--experiment", "repro", "crossrepo", "--", str(interpreter), "-c", "0"
        )
        state = ws.wait_finished("crossrepo")
        _assert(state["returncode"] == 0, state)
        pins = state["source_snapshot"]["foreign_environments"]
        _assert(len(pins) == 1, pins)
        pin = pins[0]
        _assert(pin["env_root"] == str(env_root.resolve()), pin)
        _assert(pin["git_root"] == str(foreign.resolve()), pin)
        _assert(
            pin["git_commit"]
            == subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=foreign, text=True
            ).strip(),
            pin,
        )
        _assert(pin["tracked_dirty_elsewhere"] is False, pin)
        for name in ("pixi.toml", "pixi.lock"):
            expected = hashlib.sha256((env_root / name).read_bytes()).hexdigest()
            _assert(pin["files"][name]["sha256"] == expected, pin["files"][name])
        dump = json.loads(ws.dump_path("repro", state["run_id"]).read_text())
        _assert(
            dump["params"]["source"]["foreign_environments"] == pins,
            dump["params"]["source"],
        )

        # Unrelated dirt in the environment's repository is reported, not refused.
        unrelated = foreign / "notes.txt"
        unrelated.write_text("first\n", encoding="utf-8")
        _foreign_commit(foreign, unrelated)
        unrelated.write_text("second\n", encoding="utf-8")
        _start(ws, "crossrepo2", "--", str(interpreter), "-c", "0")
        noisy = ws.wait_finished("crossrepo2")
        _assert(
            noisy["source_snapshot"]["foreign_environments"][0][
                "tracked_dirty_elsewhere"
            ]
            is True,
            noisy["source_snapshot"]["foreign_environments"],
        )
    finally:
        shutil.rmtree(foreign, ignore_errors=True)
        ws.cleanup()


def test_queued_run_allows_unrelated_foreign_checkout_commit():
    ws = Workspace()
    foreign = Path(tempfile.mkdtemp(prefix="agentctl-test-foreign-"))
    try:
        interpreter = _foreign_pixi_env(foreign)
        env_root = interpreter.parents[4]
        _foreign_commit(foreign, env_root / "pixi.toml", env_root / "pixi.lock")
        _start(ws, "--no-aim", "slowdep", "--", "bash", "-c", "sleep 0.5")
        _start(
            ws,
            "--after",
            "slowdep",
            "--after-poll",
            "0.05",
            "--after-heartbeat",
            "0",
            "foreign-queued",
            "--",
            str(interpreter),
            "-c",
            "0",
        )

        unrelated = foreign / "notes.txt"
        unrelated.write_text("committed after submission\n", encoding="utf-8")
        _foreign_commit(foreign, unrelated)

        state = ws.wait_finished("foreign-queued")
        _assert(state["returncode"] == 0, state)
    finally:
        shutil.rmtree(foreign, ignore_errors=True)
        ws.cleanup()


def test_cross_repo_environment_outside_git_is_refused():
    ws = Workspace()
    foreign = Path(tempfile.mkdtemp(prefix="agentctl-test-nogit-"))
    try:
        interpreter = _foreign_pixi_env(foreign, git=False)
        rejected = ws.run("start", "ungit", "--", str(interpreter), "-c", "0")
        _assert(rejected.returncode != 0, rejected)
        _assert(
            "not pinned by a Git checkout of its own" in rejected.stderr,
            rejected.stderr,
        )
    finally:
        shutil.rmtree(foreign, ignore_errors=True)
        ws.cleanup()


def test_queued_run_rejects_committed_source_change_before_payload():
    ws = Workspace()
    try:
        output = ws.scratch / "must-not-exist.txt"
        _start(ws, "--no-aim", "slowdep", "--", "bash", "-c", "sleep 0.5")
        _start(
            ws,
            "--after",
            "slowdep",
            "--after-poll",
            "0.05",
            "--after-heartbeat",
            "0",
            "guarded",
            "--",
            "bash",
            "-c",
            f"echo ran > {output}",
        )
        agentctl_source = ws.tmp / "agentctl.py"
        with agentctl_source.open("a", encoding="utf-8") as handle:
            handle.write("\n# changed after submission\n")
        ws.commit(agentctl_source)

        state = ws.wait_finished("guarded")
        _assert(state["returncode"] == 2, state)
        _assert(not output.exists(), f"payload ran despite source drift: {output}")
        log = Path(state["log_path"]).read_text(encoding="utf-8")
        _assert("reproducibility guard failed before payload launch" in log, log)
        _assert("agentctl.py" in log, log)
    finally:
        ws.cleanup()


def test_record_source_guard_runs_dirty_checkout_and_records_violations():
    ws = Workspace()
    try:
        with (ws.tmp / "agentctl.py").open("a", encoding="utf-8") as handle:
            handle.write("\n# dirty test\n")
        (ws.tmp / "stray.py").write_text("x = 1\n", encoding="utf-8")
        started = ws.run(
            "start",
            "--launch-wait",
            "0",
            "--source-guard",
            "record",
            "dirty",
            "--",
            "true",
        )
        _assert(started.returncode == 0, started)
        _assert(
            "recorded source-guard violation, continuing" in started.stderr
            and "would refuse the tracked run" in started.stderr,
            started.stderr,
        )
        _assert("refusing" not in started.stderr, started.stderr)
        state = ws.wait_finished("dirty")
        _assert(state["returncode"] == 0, state)
        snapshot = state["source_snapshot"]
        _assert(
            snapshot["status"] == "unverified" and snapshot["guard"] == "record",
            snapshot,
        )
        _assert(
            not snapshot["tracked_clean"] and snapshot["untracked_python_count"] == 1,
            snapshot,
        )
        text = "\n".join(snapshot["violations"])
        _assert("tracked/index changes" in text and "stray.py" in text, text)
    finally:
        ws.cleanup()


def test_project_env_record_guard_lets_queued_run_survive_source_change():
    ws = Workspace()
    try:
        project_env = ws.tmp / "agentctl.env"
        project_env.write_text("AGENTCTL_SOURCE_GUARD=record\n", encoding="utf-8")
        ws.commit(project_env)
        output = ws.scratch / "ran.txt"
        _start(ws, "--no-aim", "slowdep", "--", "bash", "-c", "sleep 0.5")
        _start(
            ws,
            "--after",
            "slowdep",
            "--after-poll",
            "0.05",
            "--after-heartbeat",
            "0",
            "queued",
            "--",
            "bash",
            "-c",
            f"echo ran > {output}",
        )
        agentctl_source = ws.tmp / "agentctl.py"
        with agentctl_source.open("a", encoding="utf-8") as handle:
            handle.write("\n# changed after submission\n")
        ws.commit(agentctl_source)

        state = ws.wait_finished("queued")
        _assert(state["returncode"] == 0, state)
        _assert(output.exists(), "payload did not run under the record guard")
        snapshot = state["source_snapshot"]
        _assert(
            snapshot["guard"] == "record" and snapshot["status"] == "unverified",
            snapshot,
        )
        _assert(
            any("agentctl.py" in v for v in snapshot["launch_violations"]),
            snapshot,
        )
        log = Path(state["log_path"]).read_text(encoding="utf-8")
        _assert("would refuse the payload launch" in log, log)
        _assert("refusing" not in log, log)
    finally:
        ws.cleanup()


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _queue_behind_slowdep(ws: Workspace, job: str, *args) -> None:
    _start(ws, "--no-aim", f"{job}-dep", "--", "bash", "-c", "sleep 0.5")
    _start(
        ws,
        "--after",
        f"{job}-dep",
        "--after-poll",
        "0.05",
        "--after-heartbeat",
        "0",
        *args,
    )


def test_record_guard_reports_only_untracked_python_added_after_submission():
    ws = Workspace()
    try:
        _write(ws.scratch / "old_stray.py", "x = 1\n")
        _queue_behind_slowdep(
            ws, "additions", "--source-guard", "record", "additions", "--", "true"
        )
        _write(ws.scratch / "new_stray.py", "y = 2\n")
        state = ws.wait_finished("additions")
        _assert(state["returncode"] == 0, state)
        snapshot = state["source_snapshot"]
        _assert(snapshot["untracked_python"] == ["_scratch/old_stray.py"], snapshot)
        text = "\n".join(snapshot["launch_violations"])
        _assert("new_stray.py" in text and "old_stray.py" not in text, text)
    finally:
        ws.cleanup()


def test_declared_source_deps_ignore_unrelated_untracked_and_dirty_files():
    ws = Workspace()
    try:
        payload = _write(ws.tmp / "tools/payload.py", "print('ok')\n")
        unrelated = _write(ws.tmp / "tools/unrelated.py", "A = 1\n")
        ws.commit(payload, unrelated)
        unrelated.write_text("A = 2\n", encoding="utf-8")
        _write(ws.scratch / "stray.py", "x = 1\n")

        # Without a declaration the whole-checkout guard still refuses.
        whole = ws.run("start", "whole", "--", sys.executable, str(payload))
        _assert(whole.returncode != 0, whole)

        dry = ws.run(
            "start",
            "--source-dep",
            "tools/payload.py",
            "--source-deps-dry-run",
            "declared",
            "--",
            sys.executable,
            str(payload),
        )
        _assert(dry.returncode == 0, dry)
        report = json.loads(dry.stdout)
        record = report["files"]["tools/payload.py"]
        _assert(record["status"] == "committed" and record["blob"], report)
        _assert(record["provenance"] == ["declared"], record)
        _assert(not report["enforce_would_refuse"], report)
        _assert(not (ws.tmp / ".agentctl/jobs/declared").exists(), "dry run launched")

        _start(
            ws,
            "--source-dep",
            "tools/payload.py",
            "declared",
            "--",
            sys.executable,
            str(payload),
        )
        state = ws.wait_finished("declared")
        _assert(state["returncode"] == 0, state)
        snapshot = state["source_snapshot"]
        _assert(snapshot["status"] == "committed", snapshot)
        deps = snapshot["source_deps"]
        _assert(list(deps["files"]) == ["tools/payload.py"], deps)
        _assert(deps["files"]["tools/payload.py"]["blob"] == record["blob"], deps)
        _assert("untracked_python" not in snapshot, snapshot)

        # A declared file that differs from the commit is refused under enforce
        # and recorded with its dirty blob under record.
        payload.write_text("print('edited')\n", encoding="utf-8")
        refused = ws.run(
            "start", "--source-dep", "tools/*.py", "dirtydep", "--", "true"
        )
        _assert(refused.returncode != 0, refused)
        _assert("source dependency differs" in refused.stderr, refused.stderr)
        _start(
            ws,
            "--source-guard",
            "record",
            "--source-dep",
            "tools/payload.py",
            "dirtyrec",
            "--",
            "true",
        )
        state = ws.wait_finished("dirtyrec")
        _assert(state["returncode"] == 0, state)
        rec = state["source_snapshot"]["source_deps"]["files"]["tools/payload.py"]
        _assert(rec["status"] == "dirty" and rec["blob"] != rec["committed_blob"], rec)
        _assert(state["source_snapshot"]["status"] == "unverified", state)
    finally:
        ws.cleanup()


def test_source_deps_file_and_missing_declarations():
    ws = Workspace()
    try:
        a = _write(ws.tmp / "lib/a.py", "A = 1\n")
        b = _write(ws.tmp / "lib/sub/b.py", "B = 1\n")
        listing = _write(ws.tmp / "deps.txt", "# deps\nlib/**/*.py\n\n")
        ws.commit(a, b, listing)
        dry = ws.run(
            "start",
            "--source-deps-file",
            "deps.txt",
            "--source-deps-dry-run",
            "listed",
            "--",
            "true",
        )
        _assert(dry.returncode == 0, dry)
        files = json.loads(dry.stdout)["files"]
        _assert(sorted(files) == ["lib/a.py", "lib/sub/b.py"], files)
        _assert(files["lib/a.py"]["provenance"] == ["declared-file:deps.txt"], files)

        missing = ws.run("start", "--source-dep", "lib/nope.py", "x", "--", "true")
        _assert(missing.returncode != 0 and "no such file" in missing.stderr, missing)
        empty = ws.run("start", "--source-dep", "lib/*.sh", "x", "--", "true")
        _assert(empty.returncode != 0 and "matched no files" in empty.stderr, empty)
    finally:
        ws.cleanup()


def test_source_deps_scan_follows_python_imports_and_shell_references():
    ws = Workspace()
    try:
        paths = [
            _write(ws.tmp / "proj/pkg/__init__.py", ""),
            _write(ws.tmp / "proj/pkg/util.py", "from . import helper\nimport json\n"),
            _write(ws.tmp / "proj/pkg/helper.py", "X = 1\n"),
            _write(ws.tmp / "proj/pkg/other.py", "Y = 1\n"),
            # An import cycle must terminate.
            _write(ws.tmp / "proj/cyc_a.py", "import cyc_b\n"),
            _write(ws.tmp / "proj/cyc_b.py", "import cyc_a\n"),
            _write(
                ws.tmp / "proj/main.py",
                "import pkg.util\nfrom pkg import other\nimport cyc_a\n"
                "def lazy():\n    import lazy_mod\n",
            ),
            _write(ws.tmp / "proj/lazy_mod.py", "Z = 1\n"),
            _write(ws.tmp / "proj/env.sh", "export A=1\n"),
            _write(
                ws.tmp / "proj/run.sh",
                '#!/usr/bin/env bash\nsource "$(dirname "$0")/env.sh"\n'
                "# python commented_out.py\n"
                'python3 "$ROOT/proj/main.py" --x\nbash proj/missing.sh\n',
            ),
            _write(ws.tmp / "proj/unused.py", "U = 1\n"),
        ]
        ws.commit(*paths)
        _write(ws.scratch / "stray.py", "x = 1\n")
        dry = ws.run(
            "start",
            "--source-deps-scan",
            "proj/run.sh",
            "--source-deps-dry-run",
            "scan",
            "--",
            "bash",
            "proj/run.sh",
        )
        _assert(dry.returncode == 0, dry)
        report = json.loads(dry.stdout)
        files = report["files"]
        expected = {
            "proj/run.sh",
            "proj/env.sh",
            "proj/main.py",
            "proj/pkg/__init__.py",
            "proj/pkg/util.py",
            "proj/pkg/helper.py",
            "proj/pkg/other.py",
            "proj/cyc_a.py",
            "proj/cyc_b.py",
            "proj/lazy_mod.py",
        }
        _assert(set(files) == expected, sorted(files))
        _assert(
            files["proj/main.py"]["methods"] == ["shell-regex"], files["proj/main.py"]
        )
        _assert(files["proj/main.py"]["heuristic"] is True, files["proj/main.py"])
        _assert(files["proj/pkg/helper.py"]["heuristic"] is False, files)
        _assert(files["proj/pkg/helper.py"]["via"] == "proj/pkg/util.py", files)
        unresolved = report["scan"]["unresolved"]
        _assert(any("proj/missing.sh" in item for item in unresolved), unresolved)
        _assert(not any("commented_out" in item for item in unresolved), unresolved)

        _start(ws, "--source-deps-scan", "proj/main.py", "scanrun", "--", "true")
        state = ws.wait_finished("scanrun")
        _assert(state["returncode"] == 0, state)
        deps = state["source_snapshot"]["source_deps"]
        _assert(deps["files"]["proj/main.py"]["provenance"] == ["scanned"], deps)
        _assert(deps["scan"]["limits"], deps["scan"])

        missing = ws.run(
            "start", "--source-deps-scan", "proj/gone.py", "x", "--", "true"
        )
        _assert(missing.returncode != 0 and "no such file" in missing.stderr, missing)
    finally:
        ws.cleanup()


def test_source_deps_scan_reads_suffixless_scripts_and_package_inits():
    ws = Workspace()
    try:
        paths = [
            _write(ws.tmp / "proj/tool", "#!/usr/bin/env python3\nimport localmod\n"),
            _write(ws.tmp / "proj/localmod.py", "L = 1\n"),
            _write(ws.tmp / "proj/opaque", "\x7fELF not a script\n"),
            _write(ws.tmp / "proj/pkg/__init__.py", "from . import setup\n"),
            _write(ws.tmp / "proj/pkg/setup.py", "S = 1\n"),
            _write(ws.tmp / "proj/pkg/sub/__init__.py", ""),
            _write(ws.tmp / "proj/pkg/sub/main.py", "print('no imports')\n"),
        ]
        ws.commit(*paths)

        def scan(entry: str) -> dict:
            dry = ws.run(
                "start",
                "--source-deps-scan",
                entry,
                "--source-deps-dry-run",
                "scan",
                "--",
                "true",
            )
            _assert(dry.returncode == 0, dry)
            return json.loads(dry.stdout)

        # A `python` shebang makes a suffix-less script's imports visible.
        report = scan("proj/tool")
        _assert(set(report["files"]) == {"proj/tool", "proj/localmod.py"}, report)
        _assert(report["files"]["proj/localmod.py"]["methods"] == ["python-ast"])
        _assert(not report["scan"]["unresolved"], report["scan"])

        # A suffix-less file of no known type is reported, not silently skipped.
        report = scan("proj/opaque")
        _assert(set(report["files"]) == {"proj/opaque"}, report)
        unresolved = report["scan"]["unresolved"]
        _assert(
            len(unresolved) == 1
            and unresolved[0].startswith("proj/opaque: unrecognized script type"),
            unresolved,
        )

        # `python -m pkg.sub.main` runs both enclosing `__init__.py` files, and
        # what they import, though main.py names neither.
        report = scan("proj/pkg/sub/main.py")
        files = report["files"]
        _assert(
            set(files)
            == {
                "proj/pkg/sub/main.py",
                "proj/pkg/sub/__init__.py",
                "proj/pkg/__init__.py",
                "proj/pkg/setup.py",
            },
            sorted(files),
        )
        _assert(files["proj/pkg/__init__.py"]["methods"] == ["python-package"], files)
        _assert(files["proj/pkg/__init__.py"]["heuristic"] is False, files)
    finally:
        ws.cleanup()


def test_queued_declared_deps_ignore_unrelated_changes_but_not_dep_edits():
    ws = Workspace()
    try:
        dep = _write(ws.tmp / "dep.py", "D = 1\n")
        other = _write(ws.tmp / "other.py", "O = 1\n")
        ws.commit(dep, other)
        _queue_behind_slowdep(
            ws, "qdeps", "--source-dep", "dep.py", "qdeps", "--", "true"
        )
        other.write_text("O = 2\n", encoding="utf-8")
        ws.commit(other)
        _write(ws.scratch / "late.py", "x = 1\n")
        state = ws.wait_finished("qdeps")
        _assert(state["returncode"] == 0, state)
        _assert(not state["source_snapshot"].get("launch_violations"), state)

        _queue_behind_slowdep(
            ws, "qdeps2", "--source-dep", "dep.py", "qdeps2", "--", "true"
        )
        dep.write_text("D = 2\n", encoding="utf-8")
        state = ws.wait_finished("qdeps2")
        _assert(state["returncode"] == 2, state)
        log = Path(state["log_path"]).read_text(encoding="utf-8")
        _assert("source dependency changed after submission: dep.py" in log, log)
    finally:
        ws.cleanup()


def test_source_deps_loading_phase_ends_by_marker_timeout_or_guard():
    ws = Workspace()
    try:
        dep = _write(ws.tmp / "dep.py", "D = 1\n")
        ws.commit(dep)

        def edit_while_running(job: str, *, after_marker: bool) -> dict:
            deadline = time.time() + 10
            while time.time() < deadline:
                state = ws.state(job)
                marker = Path(state["run_dir"]) / "source-deps-loaded"
                ready = state.get("payload_pid") and (
                    marker.exists() or not after_marker
                )
                if ready:
                    break
                time.sleep(0.05)
            if after_marker:
                time.sleep(0.6)  # past the watch's next poll
            dep.write_text(f"D = {time.time_ns()}\n", encoding="utf-8")
            return ws.wait_finished(job, timeout=15)

        # Marker: an edit after the payload signals loaded is not a violation.
        _start(
            ws,
            "--source-dep",
            "dep.py",
            "marker",
            "--",
            "bash",
            "-c",
            'touch "$AGENTCTL_SOURCE_DEPS_LOADED"; sleep 1.5',
        )
        state = edit_while_running("marker", after_marker=True)
        loading = state["source_snapshot"]["source_deps"]["loading"]
        _assert(state["returncode"] == 0 and loading["ended_by"] == "marker", state)
        _assert(not loading["violations"], loading)
        dep.write_text("D = 1\n", encoding="utf-8")

        # Timeout ends loading without a marker.
        _start(
            ws,
            "--source-dep",
            "dep.py",
            "--source-deps-loading-timeout",
            "0.2",
            "timeout",
            "--",
            "bash",
            "-c",
            "sleep 0.8",
        )
        state = ws.wait_finished("timeout")
        loading = state["source_snapshot"]["source_deps"]["loading"]
        _assert(loading["ended_by"] == "timeout", loading)

        # Enforce: an edit during loading terminates the payload with rc 2.
        _start(
            ws,
            "--source-dep",
            "dep.py",
            "enforced",
            "--",
            "bash",
            "-c",
            "sleep 5",
        )
        state = edit_while_running("enforced", after_marker=False)
        _assert(state["returncode"] == 2, state)
        snapshot = state["source_snapshot"]
        _assert(snapshot["status"] == "unverified", snapshot)
        _assert(
            "changed during payload loading: dep.py"
            in snapshot["loading_violations"][0],
            snapshot,
        )
        _assert(
            snapshot["source_deps"]["loading"]["ended_by"] == "guard-terminated",
            snapshot,
        )
        dep.write_text("D = 1\n", encoding="utf-8")

        # Record: the same edit is recorded and the payload finishes.
        _start(
            ws,
            "--source-guard",
            "record",
            "--source-dep",
            "dep.py",
            "recorded",
            "--",
            "bash",
            "-c",
            "sleep 1",
        )
        state = edit_while_running("recorded", after_marker=False)
        _assert(state["returncode"] == 0, state)
        _assert(state["source_snapshot"]["loading_violations"], state)
    finally:
        ws.cleanup()


def test_stop_reaches_a_child_that_left_the_process_group():
    ws = Workspace()
    worker = 0
    try:
        pid_file = ws.scratch / "own-group.pid"
        # As a job under `timeout` does, the worker leaves the run's group.
        script = _write(
            ws.tmp / "run.sh", f"setsid sleep 30 &\necho $! > {pid_file}\nwait\n"
        )
        _start(ws, "--no-aim", "own-group", "--", "bash", str(script))
        deadline = time.time() + 10
        while time.time() < deadline and not worker:
            time.sleep(0.05)
            if pid_file.exists():
                worker = int(pid_file.read_text(encoding="utf-8").strip() or 0)
        _assert(worker, "payload never started its worker")
        res = ws.run("stop", "own-group")
        _assert(res.returncode == 0, res.stderr)
        try:
            stat = Path(f"/proc/{worker}/stat").read_text(encoding="utf-8")
        except OSError:
            stat = ") Z"
        _assert(stat.rsplit(")", 1)[1].split()[0] == "Z", f"worker survived: {stat}")
        worker = 0
    finally:
        if worker:
            try:
                os.kill(worker, signal.SIGKILL)
            except ProcessLookupError:
                pass
        ws.cleanup()


def test_stop_issued_from_a_process_the_run_started_completes():
    ws = Workspace()
    try:
        out = ws.scratch / "stop.out"
        # The stopping process descends from the run but left its group, so a
        # stop that signalled every such process would kill itself midway.
        script = _write(
            ws.tmp / "run.sh",
            f"setsid {ws.tmp / 'agentctl'} stop self-stop > {out} 2>&1 &\nsleep 30\n",
        )
        _start(ws, "--no-aim", "self-stop", "--", "bash", str(script))
        _wait_status(ws, "self-stop", "stopped", timeout=20)
        _assert("stopped" in out.read_text(encoding="utf-8"), out.read_text())
    finally:
        ws.cleanup()


def test_remembered_process_that_may_not_be_signalled_is_dropped():
    if os.geteuid() == 0:
        return  # root may signal process 1, and this test must never do so
    ws = Workspace()
    try:
        spec = importlib.util.spec_from_file_location(
            "agentctl_under_test_remembered", ws.tmp / "agentctl.py"
        )
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        try:
            spec.loader.exec_module(mod)
            # Process 1 belongs to root: signalling it is refused, never delivered.
            remembered = mod.RememberedProcesses(lambda: [1])
            _assert(remembered.alive() == [1], remembered.alive())
            remembered.signal([1], signal.SIGTERM)
            _assert(remembered.alive() == [], remembered.alive())
        finally:
            sys.modules.pop(spec.name, None)
    finally:
        ws.cleanup()


def test_source_deps_loading_guard_stops_processes_the_payload_started():
    ws = Workspace()
    workers: list[int] = []
    try:
        dep = _write(ws.tmp / "dep.py", "D = 1\n")
        pid_files = [ws.scratch / "worker.pid", ws.scratch / "own-group.pid"]
        # The shell keeps running beside its workers instead of exec'ing one.
        # The second worker leaves the shell's process group, as a job under
        # `timeout` does, so only its parentage ties it to the run.
        script = _write(
            ws.tmp / "run.sh",
            f"sleep 30 &\necho $! > {pid_files[0]}\n"
            f"setsid sleep 30 &\necho $! > {pid_files[1]}\nwait\n",
        )
        ws.commit(dep, script)
        _start(ws, "--source-dep", "dep.py", "tree", "--", "bash", "run.sh")
        deadline = time.time() + 10
        while time.time() < deadline and len(workers) < len(pid_files):
            time.sleep(0.05)
            workers = [
                int(text)
                for text in (
                    f.read_text(encoding="utf-8").strip()
                    for f in pid_files
                    if f.exists()
                )
                if text
            ]
        _assert(len(workers) == len(pid_files), "payload never started its workers")
        dep.write_text("D = 2\n", encoding="utf-8")
        state = ws.wait_finished("tree", timeout=15)
        _assert(state["returncode"] == 2, state)
        loading = state["source_snapshot"]["source_deps"]["loading"]
        _assert(loading["ended_by"] == "guard-terminated", loading)
        # The wrapper records the result only after the workers are gone; an
        # unreaped zombie no longer runs.
        for worker in workers:
            try:
                stat = Path(f"/proc/{worker}/stat").read_text(encoding="utf-8")
            except OSError:
                stat = ") Z"
            _assert(
                stat.rsplit(")", 1)[1].split()[0] == "Z", f"worker survived: {stat}"
            )
        workers = []
    finally:
        for worker in workers:
            try:
                os.kill(worker, signal.SIGKILL)
            except ProcessLookupError:
                pass
        ws.cleanup()


def test_queued_prelaunch_failure_posts_session_wake():
    ws = Workspace()
    try:
        with WakeServer() as wake:
            _start(ws, "--no-aim", "slowdep", "--", "bash", "-c", "sleep 0.5")
            started = ws.run(
                "start",
                "--launch-wait",
                "0",
                "--after",
                "slowdep",
                "--after-poll",
                "0.05",
                "--after-heartbeat",
                "0",
                "guarded-wake",
                "--",
                "true",
                env_extra={
                    "AGENTCTL_SESSION_ID": "test-session",
                    "YEP_SESSION_WAKE_TOKEN": "wake-secret",
                    "YEP_SESSION_WAKE_URL": wake.url,
                },
            )
            _assert(started.returncode == 0, started)
            agentctl_source = ws.tmp / "agentctl.py"
            with agentctl_source.open("a", encoding="utf-8") as handle:
                handle.write("\n# changed after submission\n")
            ws.commit(agentctl_source)
            state = ws.wait_finished("guarded-wake")
            deadline = time.time() + 3
            while not wake.requests and time.time() < deadline:
                time.sleep(0.02)

        _assert(state["returncode"] == 2, state)
        _assert(len(wake.requests) == 1, wake.requests)
        text = wake.requests[0]["body"]["text"]
        _assert("returncode=2" in text, text)
        _assert("reproducibility guard" in text, text)
    finally:
        ws.cleanup()


def test_queued_run_allows_committed_doc_change_before_payload():
    ws = Workspace()
    try:
        doc = ws.tmp / "tasks/progress.md"
        doc.parent.mkdir()
        doc.write_text("queued\n", encoding="utf-8")
        ws.commit(doc)
        output = ws.scratch / "ran.txt"
        _start(ws, "--no-aim", "slowdep", "--", "bash", "-c", "sleep 0.5")
        _start(
            ws,
            "--after",
            "slowdep",
            "--after-poll",
            "0.05",
            "--after-heartbeat",
            "0",
            "guarded-docs",
            "--",
            "bash",
            "-c",
            f"echo ran > {output}",
        )
        doc.write_text("completed\n", encoding="utf-8")
        ws.commit(doc)

        state = ws.wait_finished("guarded-docs")
        _assert(state["returncode"] == 0, state)
        _assert(output.read_text(encoding="utf-8").strip() == "ran", output)
    finally:
        ws.cleanup()


def test_queued_run_allows_aim_bookkeeping_changes_before_payload():
    ws = Workspace()
    try:
        manifest = ws.tmp / "runs/aim/prior/manifest.jsonl"
        manifest.parent.mkdir(parents=True)
        manifest.write_text('{"ref": "prior"}\n', encoding="utf-8")
        ws.commit(manifest)
        output = ws.scratch / "ran.txt"
        _start(ws, "--no-aim", "slowdep", "--", "bash", "-c", "sleep 0.5")
        _start(
            ws,
            "--after",
            "slowdep",
            "--after-poll",
            "0.05",
            "--after-heartbeat",
            "0",
            "guarded-aim",
            "--",
            "bash",
            "-c",
            f"echo ran > {output}",
        )
        _wait_status(ws, "guarded-aim", "waiting")
        with manifest.open("a", encoding="utf-8") as handle:
            handle.write('{"ref": "failed-audit"}\n')

        state = ws.wait_finished("guarded-aim")
        _assert(state["returncode"] == 0, state)
        _assert(output.read_text(encoding="utf-8").strip() == "ran", output)
    finally:
        ws.cleanup()


def test_queued_run_allows_sibling_aim_bookkeeping_changes_before_payload():
    ws = Workspace()
    try:
        sibling_manifest = ws.tmp / "project-a/runs/aim/prior/manifest.jsonl"
        sibling_manifest.parent.mkdir(parents=True)
        sibling_manifest.write_text('{"ref": "prior"}\n', encoding="utf-8")
        ws.commit(sibling_manifest)
        project_root = ws.tmp / "project-b"
        project_root.mkdir()
        env = {"AGENTCTL_ROOT": str(project_root)}
        output = project_root / "ran.txt"

        dependency = ws.run(
            "start",
            "--launch-wait",
            "0",
            "--no-aim",
            "slowdep",
            "--",
            "bash",
            "-c",
            "sleep 0.5",
            env_extra=env,
        )
        _assert(dependency.returncode == 0, dependency.stderr)
        guarded = ws.run(
            "start",
            "--launch-wait",
            "0",
            "--after",
            "slowdep",
            "--after-poll",
            "0.05",
            "--after-heartbeat",
            "0",
            "guarded-sibling-aim",
            "--",
            "bash",
            "-c",
            f"echo ran > {output}",
            env_extra=env,
        )
        _assert(guarded.returncode == 0, guarded.stderr)
        state_path = project_root / ".agentctl/jobs/guarded-sibling-aim/current.json"
        deadline = time.time() + 5
        while time.time() < deadline:
            state = json.loads(state_path.read_text(encoding="utf-8"))
            if state.get("status") == "waiting":
                break
            time.sleep(0.02)
        else:
            raise AssertionError(f"guarded run never waited: {state!r}")

        with sibling_manifest.open("a", encoding="utf-8") as handle:
            handle.write('{"ref": "concurrent-run"}\n')

        deadline = time.time() + 10
        while time.time() < deadline:
            state = json.loads(state_path.read_text(encoding="utf-8"))
            if state.get("status") == "finished":
                break
            time.sleep(0.05)
        else:
            raise AssertionError(f"guarded run did not finish: {state!r}")
        _assert(state["returncode"] == 0, state)
        _assert(output.read_text(encoding="utf-8").strip() == "ran", output)
    finally:
        ws.cleanup()


def test_script_autodetect_ignores_long_inline_program():
    ws = Workspace()
    try:
        program = "print('ok')\n#" + ("x" * 5000)
        _start(ws, "--no-aim", "longinline", "--", sys.executable, "-c", program)
        state = ws.wait_finished("longinline")

        _assert(state["status"] == "finished", f"unexpected state: {state}")
        _assert(
            state["script"]["path"] == str(Path(sys.executable).resolve()),
            f"fallback script path: {state['script']!r}",
        )
        _assert(state["script"]["selection"] == "detected", state["script"])
    finally:
        ws.cleanup()


def test_restart_preserves_declarations():
    ws = Workspace()
    try:
        f = ws.scratch / "in.txt"
        f.write_text("data")
        out = ws.scratch / "out.txt"
        sc = ws.scratch / "s.sh"
        sc.write_text("#!/bin/sh\nexit 0\n")
        sc.chmod(0o755)
        ws.commit(sc)
        _start(
            ws,
            "--experiment",
            "rs",
            "--input-hash",
            f"data={f}",
            "--output-hash",
            f"r={out}",
            "--script",
            str(sc),
            "--propagate-json",
            '{"k": "v"}',
            "rsjob",
            "--",
            "bash",
            "-c",
            f"echo hi > {out}",
        )
        s1 = ws.wait_finished("rsjob")
        # Restart: must preserve declarations.
        rc = ws.run("restart", "rsjob")
        _assert(rc.returncode == 0, f"restart failed: {rc.stderr}")
        s2 = ws.wait_finished("rsjob", since_run_id=s1["run_id"])
        translated_input = f"--data={f}"
        _assert(
            s2["argv"].count(translated_input) == 1,
            f"restart duplicated translated input: {s2['argv']!r}",
        )
        _assert(s2["inputs"]["data"].get("sha256"), "restart lost --input-hash sha256")
        _assert(s2["outputs"]["r"].get("sha256"), "restart lost --output-hash sha256")
        _assert(
            s2["script"]["path"] == s1["script"]["path"], "script path drift on restart"
        )
        _assert(s2["script"]["selection"] == "explicit", s2["script"])
        _assert(s2["propagate"] == {"k": "v"}, f"propagate lost: {s2['propagate']!r}")
    finally:
        ws.cleanup()


def test_restart_migrates_legacy_final_argv_without_duplicate_inputs():
    ws = Workspace()
    try:
        source = ws.scratch / "legacy-input.txt"
        source.write_text("data")
        _start(
            ws,
            "--input-hash",
            f"data={source}",
            "legacyrestart",
            "--",
            sys.executable,
            "-c",
            "import sys; assert len([x for x in sys.argv if x.startswith('--data=')]) == 1",
        )
        first = ws.wait_finished("legacyrestart")
        current = ws.tmp / ".agentctl/jobs/legacyrestart/current.json"
        legacy = json.loads(current.read_text())
        legacy.pop("user_argv")
        current.write_text(json.dumps(legacy, indent=2, sort_keys=True) + "\n")

        restarted = ws.run("restart", "legacyrestart")
        _assert(restarted.returncode == 0, restarted.stderr)
        second = ws.wait_finished("legacyrestart", since_run_id=first["run_id"])
        translated = f"--data={source}"
        _assert(second["argv"].count(translated) == 1, second["argv"])
        _assert(second["user_argv"].count(translated) == 0, second["user_argv"])
    finally:
        ws.cleanup()


def test_restart_preserves_translated_output_once():
    ws = Workspace()
    try:
        out = ws.scratch / "restart-output.txt"
        command = (
            "import pathlib, sys; "
            "pathlib.Path(sys.argv[1].split('=', 1)[1]).write_text('ok')"
        )
        _start(
            ws,
            "--experiment",
            "rs",
            "--output-arg",
            f"output={out}",
            "rsoutput",
            "--",
            sys.executable,
            "-c",
            command,
        )
        s1 = ws.wait_finished("rsoutput")
        _assert(s1["script"]["selection"] == "detected", s1["script"])
        rc = ws.run("restart", "rsoutput")
        _assert(rc.returncode == 0, f"restart failed: {rc.stderr}")
        s2 = ws.wait_finished("rsoutput", since_run_id=s1["run_id"])
        translated = f"--output={out}"
        _assert(
            s2["argv"].count(translated) == 1,
            f"restart duplicated translated output: {s2['argv']!r}",
        )
        _assert(
            s2["outputs"]["output"].get("arg") is True,
            "restart lost output arg marker",
        )
        _assert(s2["script"]["selection"] == "detected", s2["script"])
    finally:
        ws.cleanup()


def test_plugin_loader_skips_broken():
    ws = Workspace()
    try:
        broken = ws.tmp / "agentctl_plugins" / "broken_zzz.py"
        broken.write_text("import this_module_definitely_does_not_exist_xyz123\n")
        # --help must still work (the aim plugin is loaded; broken one warns).
        rc = ws.run("--help")
        _assert(
            rc.returncode == 0, f"--help failed with broken plugin: rc={rc.returncode}"
        )
        _assert(
            "warning" in rc.stderr.lower() and "broken_zzz" in rc.stderr,
            f"expected warning about broken_zzz, stderr={rc.stderr!r}",
        )
        # aim's own --no-aim should still appear in start --help
        rc2 = ws.run("start", "--help")
        _assert(
            "--no-aim" in rc2.stdout,
            "aim plugin failed to register despite broken sibling",
        )
    finally:
        ws.cleanup()


def test_aim_run_record_default_runs_root():
    """find_aim_run_record reads from runs/aim/ when output has a matching meta path."""
    ws = Workspace()
    try:
        # Place a dump in the canonical runs/aim/ root.
        dump = ws.tmp / "runs/aim/primary/runs/r1.json"
        dump.parent.mkdir(parents=True, exist_ok=True)
        meta_target = ws.scratch / "fake.meta.md"
        meta_target.write_text("# fake\n")
        record = {
            "params": {"output": {"meta_path": str(meta_target.resolve())}},
            "source": {"aim_run_hash": "abc123def456"},
        }
        dump.write_text(json.dumps(record))

        # Find Python and call find_aim_run_record.
        py = sys.executable
        code = (
            f"import sys; sys.path.insert(0, {str(ws.tmp)!r}); "
            f"import artifact_meta; "
            f"r = artifact_meta.find_aim_run_record("
            f"meta_path={str(meta_target.resolve())!r}, "
            f'setup=[("aim_run_hash","abc123def456")], '
            f"repo_root={str(ws.tmp)!r}); "
            f'print("FOUND" if r else "NOT_FOUND")'
        )
        result = subprocess.run(
            [py, "-c", code], capture_output=True, text=True, cwd=ws.tmp
        )
        _assert(
            "FOUND" in result.stdout,
            f"run-record lookup failed: stdout={result.stdout!r} stderr={result.stderr!r}",
        )
    finally:
        ws.cleanup()


def test_aim_read_roots_env_override():
    """AGENTCTL_AIM_READ_ROOTS can add read-only migration roots."""
    ws = Workspace()
    try:
        alt_dump = ws.tmp / "alt-runs/aim/archive/runs/r1.json"
        alt_dump.parent.mkdir(parents=True, exist_ok=True)
        meta_target = ws.scratch / "fake.meta.md"
        meta_target.write_text("# fake\n")
        alt_dump.write_text(
            json.dumps(
                {
                    "params": {"output": {"meta_path": str(meta_target.resolve())}},
                    "source": {"aim_run_hash": "abc123def456"},
                }
            )
        )

        py = sys.executable
        code = (
            f"import sys; sys.path.insert(0, {str(ws.tmp)!r}); "
            f"import artifact_meta; "
            f"r = artifact_meta.find_aim_run_record("
            f"meta_path={str(meta_target.resolve())!r}, "
            f'setup=[("aim_run_hash","abc123def456")], '
            f"repo_root={str(ws.tmp)!r}); "
            f"print(r)"
        )
        env = {**os.environ, "AGENTCTL_AIM_READ_ROOTS": "alt-runs/aim"}
        result = subprocess.run(
            [py, "-c", code], capture_output=True, text=True, cwd=ws.tmp, env=env
        )
        _assert(
            "alt-runs/aim/archive/runs/r1.json" in result.stdout,
            f"env read-root search failed: stdout={result.stdout!r} stderr={result.stderr!r}",
        )
    finally:
        ws.cleanup()


def test_cleanup_running_accepts_output_or_marker_path():
    ws = Workspace()
    try:
        out = ws.scratch / "manual.out"
        marker = Path(f"{out}.running.md")
        marker.write_text("- status: running\n")
        rc = ws.run("cleanup-running", str(out))
        _assert(rc.returncode == 0, f"cleanup-running failed: {rc.stderr}")
        _assert(
            not marker.exists(), "cleanup-running did not remove marker via output path"
        )
        marker.write_text("- status: running\n")
        rc = ws.run("cleanup-running", str(marker))
        _assert(rc.returncode == 0, f"cleanup-running marker path failed: {rc.stderr}")
        _assert(
            not marker.exists(), "cleanup-running did not remove marker path directly"
        )
    finally:
        ws.cleanup()


def test_cleanup_running_scan_reports_recovery_state():
    ws = Workspace()
    try:
        completed = ws.scratch / "completed.out"
        completed.write_text("done")
        Path(f"{completed}.meta.md").write_text("# done\n")
        completed_marker = Path(f"{completed}.running.md")
        completed_marker.write_text(
            f"- status: running\n- pid: 99999999\n- out: {completed}\n"
        )

        interrupted = ws.scratch / "interrupted.out"
        interrupted_marker = Path(f"{interrupted}.running.md")
        interrupted_marker.write_text(
            f"- status: running\n- pid: 99999999\n- out: {interrupted}\n"
        )

        live = ws.scratch / "live.out"
        live_marker = Path(f"{live}.running.md")
        live_marker.write_text(
            f"- status: running\n- pid: {os.getpid()}\n- out: {live}\n"
        )

        rc = ws.run("cleanup-running")
        _assert(rc.returncode == 0, f"cleanup-running scan failed: {rc.stderr}")
        _assert(not completed_marker.exists(), "completed marker should be removed")
        _assert(interrupted_marker.exists(), "interrupted marker should be kept")
        _assert(live_marker.exists(), "live marker should be kept")
        _assert(
            "completed removed" in rc.stdout, f"completed status missing: {rc.stdout!r}"
        )
        _assert(
            "interrupted kept" in rc.stdout,
            f"interrupted status missing: {rc.stdout!r}",
        )
        _assert("running kept" in rc.stdout, f"running status missing: {rc.stdout!r}")
    finally:
        ws.cleanup()


def test_acli_completion_is_wired_and_side_effect_free():
    ws = Workspace()
    exclude = ws.tmp / ".git/info/exclude"
    exclude_before = exclude.read_bytes()
    completion_env = {"MPLCONFIGDIR": ""}
    try:
        root = ws.run("--acli-complete", "", env_extra=completion_env)
        _assert(root.returncode == 0, f"completion failed: {root.stderr}")
        _assert(root.stderr == "", f"completion must not emit stderr: {root.stderr!r}")
        root_values = [row["completion"] for row in _json_records(root.stdout)]
        _assert("start" in root_values and "fleet-watch" in root_values, root_values)
        _assert("_run-child" not in root_values, root_values)

        choices = ws.run(
            "--acli-complete",
            "start",
            "job",
            "--source-scope",
            "",
            env_extra=completion_env,
        )
        _assert(choices.returncode == 0, f"choice completion failed: {choices.stderr}")
        _assert(
            [row["completion"] for row in _json_records(choices.stdout)]
            == ["non-doc", "all"],
            choices.stdout,
        )

        plugin = ws.run(
            "--acli-complete", "start", "job", "--no-a", env_extra=completion_env
        )
        _assert(plugin.returncode == 0, f"plugin completion failed: {plugin.stderr}")
        _assert(
            [row["completion"] for row in _json_records(plugin.stdout)] == ["--no-aim"],
            plugin.stdout,
        )
        _assert(not (ws.tmp / ".agentctl").exists(), "completion created state")
        _assert(
            exclude.read_bytes() == exclude_before, "completion changed Git excludes"
        )

        help_result = ws.run("--help")
        _assert(help_result.returncode == 0, help_result.stderr)
        _assert(
            help_result.stdout.rstrip().endswith("acli: 1 complete"),
            help_result.stdout,
        )
        _assert("exit codes:" in help_result.stdout, help_result.stdout)
    finally:
        ws.cleanup()


def test_active_register_skipped_without_session_id():
    ws = Workspace()
    try:
        _start(ws, "--no-aim", "trivial", "--", "true")
        ws.wait_finished("trivial")
        _assert(
            not (ws.tmp / ".agentctl/active").exists(),
            "no active/ dir should be created without AGENTCTL_SESSION_ID",
        )
    finally:
        ws.cleanup()


def test_active_register_create_append_and_done():
    ws = Workspace()
    sid = "sess-abc123"
    active = ws.tmp / ".agentctl/active" / sid
    try:
        # No prior entry: agentctl authors a degraded line 1 from the launch.
        res = ws.run(
            "start",
            "--no-aim",
            "job1",
            "--",
            "true",
            env_extra={"AGENTCTL_SESSION_ID": sid},
        )
        _assert(res.returncode == 0, f"start failed: {res.stderr}")
        ws.wait_finished("job1")
        _assert(
            active.exists(), "active entry should be created when session id is set"
        )
        lines = active.read_text().splitlines()
        _assert(
            lines == [lines[0]] and "job1" in lines[0],
            f"fresh entry should be a single summary line mentioning the launch: {lines!r}",
        )

        # Agent overwrites with its own authored summary + scope; agentctl must
        # preserve both and append only free text below them.
        active.write_text("Coordinating edits to pkg/foo\nscope: pkg/foo/**\n")
        res = ws.run(
            "start",
            "--no-aim",
            "job2",
            "--",
            "true",
            env_extra={"AGENTCTL_SESSION_ID": sid},
        )
        _assert(res.returncode == 0, f"start failed: {res.stderr}")
        ws.wait_finished("job2")
        lines = active.read_text().splitlines()
        _assert(
            lines[0] == "Coordinating edits to pkg/foo",
            f"agent line 1 must be preserved: {lines!r}",
        )
        _assert(
            lines[1] == "scope: pkg/foo/**",
            f"scope line 2 must be preserved: {lines!r}",
        )
        _assert(
            any("job2" in ln for ln in lines[2:]),
            f"a free-text note should be appended for job2: {lines!r}",
        )

        # DONE-prefixed entry: the session is complete; leave it untouched.
        active.write_text("DONE: wrapped up\n")
        res = ws.run(
            "start",
            "--no-aim",
            "job3",
            "--",
            "true",
            env_extra={"AGENTCTL_SESSION_ID": sid},
        )
        _assert(res.returncode == 0, f"start failed: {res.stderr}")
        ws.wait_finished("job3")
        _assert(
            active.read_text() == "DONE: wrapped up\n",
            f"DONE entry must be left untouched: {active.read_text()!r}",
        )
    finally:
        ws.cleanup()


def test_active_register_adopts_harness_session_id():
    # With no explicit AGENTCTL_SESSION_ID, agentctl adopts a known harness var
    # (here CLAUDE_CODE_SESSION_ID), so plain `start` maintains the entry.
    ws = Workspace()
    sid = "sess-harness"
    active = ws.tmp / ".agentctl/active" / sid
    try:
        res = ws.run(
            "start",
            "--no-aim",
            "adopted",
            "--",
            "true",
            env_extra={"CLAUDE_CODE_SESSION_ID": sid},
        )
        _assert(res.returncode == 0, f"start failed: {res.stderr}")
        ws.wait_finished("adopted")
        _assert(
            active.exists(),
            "entry should be created from the adopted harness session id",
        )
        _assert("adopted" in active.read_text(), "summary should mention the launch")
    finally:
        ws.cleanup()


def test_launched_job_gets_depth_guard():
    # A launched job is marked one hop deeper, so any agentctl it shells ignores
    # the session id (agent_session_id() returns "" at depth > 0) — a job cannot
    # masquerade as the launching agent.
    ws = Workspace()
    out = ws.scratch / "child_depth.txt"
    try:
        res = ws.run(
            "start",
            "--no-aim",
            "depthjob",
            "--",
            "sh",
            "-c",
            f'printf %s "${{AGENTCTL_LAUNCH_DEPTH-UNSET}}" > {out}',
            env_extra={"CLAUDE_CODE_SESSION_ID": "sess-harness"},
        )
        _assert(res.returncode == 0, f"start failed: {res.stderr}")
        ws.wait_finished("depthjob")
        got = out.read_text()
        _assert(got == "1", f"child should be marked at launch depth 1, got {got!r}")
    finally:
        ws.cleanup()


def test_active_verb_authors_banner_and_scope():
    # `active` authors line 1 + scope line 2 directly, with no run record.
    ws = Workspace()
    sid = "sess-active1"
    active = ws.tmp / ".agentctl/active" / sid
    try:
        res = ws.run(
            "active",
            "refactoring the scope parser",
            "agentctl.py",
            "topics/agentctl.md",
            env_extra={"AGENTCTL_SESSION_ID": sid},
        )
        _assert(res.returncode == 0, f"active failed: {res.stderr}")
        lines = active.read_text().splitlines()
        _assert(
            lines[0] == "refactoring the scope parser",
            f"line 1 should be the banner: {lines!r}",
        )
        _assert(
            lines[1] == "scope: agentctl.py topics/agentctl.md",
            f"line 2 should be the scope: {lines!r}",
        )
        # No run noise: the verb must not create job/run state.
        _assert(
            not (ws.tmp / ".agentctl/jobs").exists(), "active must not create job state"
        )
        _assert(
            not (ws.tmp / ".agentctl/runs").exists(), "active must not create run state"
        )
    finally:
        ws.cleanup()


def test_active_verb_replaces_header_preserves_body():
    # A re-author replaces line 1 and the scope line but keeps free content.
    ws = Workspace()
    sid = "sess-active2"
    active = ws.tmp / ".agentctl/active" / sid
    try:
        active.parent.mkdir(parents=True)
        active.write_text("old banner\nscope: old/**\nfree note line\n")
        res = ws.run(
            "active",
            "new banner",
            "pkg/a",
            "pkg/b",
            env_extra={"AGENTCTL_SESSION_ID": sid},
        )
        _assert(res.returncode == 0, f"active failed: {res.stderr}")
        lines = active.read_text().splitlines()
        _assert(
            lines == ["new banner", "scope: pkg/a pkg/b", "free note line"],
            f"header replaced, body preserved: {lines!r}",
        )
    finally:
        ws.cleanup()


def test_active_verb_keeps_scope_when_no_paths():
    # Banner-only update leaves an existing scope line untouched.
    ws = Workspace()
    sid = "sess-active3"
    active = ws.tmp / ".agentctl/active" / sid
    try:
        active.parent.mkdir(parents=True)
        active.write_text("old banner\nscope: keep/me/**\n")
        res = ws.run("active", "status only", env_extra={"AGENTCTL_SESSION_ID": sid})
        _assert(res.returncode == 0, f"active failed: {res.stderr}")
        lines = active.read_text().splitlines()
        _assert(
            lines == ["status only", "scope: keep/me/**"],
            f"scope should be preserved with no path args: {lines!r}",
        )
    finally:
        ws.cleanup()


def test_active_verb_requires_session_id():
    # With no resolvable session id the verb fails loudly and writes nothing.
    ws = Workspace()
    try:
        res = ws.run("active", "no identity here")
        _assert(res.returncode != 0, "active should fail without a session id")
        _assert(
            not (ws.tmp / ".agentctl/active").exists(),
            "no active/ dir should be created without a session id",
        )
    finally:
        ws.cleanup()


def test_active_verb_depth_guard():
    # A launched job (depth > 0) is not an agent and may not author the entry.
    ws = Workspace()
    sid = "sess-active4"
    try:
        res = ws.run(
            "active",
            "from inside a job",
            env_extra={"AGENTCTL_SESSION_ID": sid, "AGENTCTL_LAUNCH_DEPTH": "1"},
        )
        _assert(res.returncode != 0, "active should refuse at launch depth > 0")
        _assert(
            not (ws.tmp / ".agentctl/active" / sid).exists(),
            "no entry should be authored from a launched job",
        )
    finally:
        ws.cleanup()


# ---- commit-note: commit provenance as git notes ---------------------------


def _hermetic_env(home: Path, **extra: str) -> dict:
    """The env ws.run() builds (ambient session vars dropped), plus HOME and extras."""
    env = os.environ.copy()
    for var in (
        "AGENTCTL_SESSION_ID",
        "AGENT_LAUNCHER",
        "AGENT_LAUNCH_HARNESS",
        "AGENT_LAUNCH_MODEL",
        "AGENT_LAUNCH_EFFORT",
        "CLAUDE_CODE_SESSION_ID",
        "CODEX_THREAD_ID",
        "AGENTCTL_LAUNCH_DEPTH",
        "BASH_ENV",
    ):
        env.pop(var, None)
    env["AGENTCTL_NO_PROC_SESSION_ID"] = "1"
    env["HOME"] = str(home)
    env.update(extra)
    return env


def _commit_as(
    ws: Workspace, env: dict, message: str, *, amend: bool = False
) -> tuple[str, str]:
    """Commit (or amend) a touched file under `env`; return (new sha, commit stderr)."""
    marker = ws.scratch / "commit-note-file.txt"
    marker.write_text(f"{message} {time.time_ns()}\n")
    rel = str(marker.relative_to(ws.tmp))
    subprocess.run(["git", "add", "--", rel], cwd=ws.tmp, check=True, env=env)
    cmd = ["git", "commit", "-q"] + (
        ["--amend", "--no-edit"] if amend else ["-m", message]
    )
    res = subprocess.run(
        cmd, cwd=ws.tmp, check=True, env=env, capture_output=True, text=True
    )
    sha = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ws.tmp, text=True
    ).strip()
    return sha, res.stderr


def _claude_transcript_for(ws: Workspace, home: Path, sid: str) -> Path:
    """Fake Claude transcript where the hook (cwd = worktree realpath) will look."""
    project = session_logs.claude_project_dir_name(str(ws.tmp.resolve()))
    path = home / ".claude" / "projects" / project / f"{sid}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('{"type":"summary"}\n')
    return path


def _show_note(ws: Workspace, home: Path, rev: str = "HEAD") -> tuple[int, dict]:
    res = ws.run("commit-note", "--show", rev, env_extra={"HOME": str(home)})
    return res.returncode, _json_record(res.stdout)


def test_commit_note_hook_self_installs_on_active():
    # First registration installs the post-commit hook and the notes config,
    # creating only what is absent; a second registration reports nothing.
    ws = Workspace()
    home = ws.scratch / "home"
    home.mkdir()
    hook = ws.tmp / ".git/hooks/post-commit"
    try:
        _assert(not hook.exists(), "fixture repo must start without a post-commit hook")
        res = ws.run(
            "active",
            "first registration",
            env_extra={"HOME": str(home), "CLAUDE_CODE_SESSION_ID": "sess-cn1"},
        )
        _assert(res.returncode == 0, f"active failed: {res.stderr}")
        payload = _json_record(res.stdout)
        _assert(
            payload.get("commit_note_hook") == "installed",
            f"first registration should report the install: {payload!r}",
        )
        text = hook.read_text()
        _assert("# agentctl commit-note hook" in text, f"hook lacks marker: {text!r}")
        _assert(os.access(hook, os.X_OK), "hook must be executable")
        refs = subprocess.check_output(
            ["git", "config", "--get-all", "notes.rewriteRef"], cwd=ws.tmp, text=True
        ).split()
        _assert("refs/notes/agent-session" in refs, f"rewriteRef not set: {refs!r}")
        mode = subprocess.run(
            ["git", "config", "--get", "notes.rewriteMode"],
            cwd=ws.tmp,
            text=True,
            capture_output=True,
        ).stdout.strip()
        _assert(mode == "", f"rewriteMode governs every notes ref; leave it: {mode!r}")
        again = ws.run(
            "active",
            "second registration",
            env_extra={"HOME": str(home), "CLAUDE_CODE_SESSION_ID": "sess-cn1"},
        )
        _assert(
            "commit_note_hook" not in _json_record(again.stdout),
            "no re-report when present",
        )
        _assert(
            hook.read_text() == text, "an existing agentctl hook is never rewritten"
        )
    finally:
        ws.cleanup()


def test_commit_note_records_claude_session_and_transcript():
    # A commit made inside a Claude session gets a note naming the harness,
    # the ambient session id, and the transcript path when the file exists.
    ws = Workspace()
    home = ws.scratch / "home"
    home.mkdir()
    sid = "11111111-2222-4333-8444-555555555555"
    try:
        res = ws.run(
            "active",
            "working",
            env_extra={"HOME": str(home), "CLAUDE_CODE_SESSION_ID": sid},
        )
        _assert(res.returncode == 0, f"active failed: {res.stderr}")
        transcript = _claude_transcript_for(ws, home, sid)
        env = _hermetic_env(
            home, CLAUDE_CODE_SESSION_ID=sid, AGENTCTL_SESSION_ID="ya-1"
        )
        sha, err = _commit_as(ws, env, "agent commit")
        _assert("# commit-note:" in err, f"hook should report: {err!r}")
        rc, payload = _show_note(ws, home, sha)
        _assert(rc == 0 and payload["found"], f"note missing: {payload!r}")
        sessions = payload["sessions"]
        _assert(len(sessions) == 1, f"one session line expected: {sessions!r}")
        rec = sessions[0]
        _assert(
            rec["harness"] == "claude" and rec["session"] == sid,
            f"identity wrong: {rec!r}",
        )
        _assert(rec["transcript"] == str(transcript), f"transcript wrong: {rec!r}")
        _assert(
            rec["agentctl_session"] == "ya-1", f"launcher id should ride along: {rec!r}"
        )
    finally:
        ws.cleanup()


def test_commit_note_codex_thread_id_resolves_rollout():
    # Codex exports its thread id, which equals the rollout filename id; the
    # explicit verb self-installs and records harness=codex plus the rollout.
    ws = Workspace()
    home = ws.scratch / "home"
    sid = "019f6b85-b391-7241-9ed4-0f89fc428329"
    rollout = (
        home / ".codex/sessions/2026/09/02" / f"rollout-2026-09-02T00-00-00-{sid}.jsonl"
    )
    try:
        rollout.parent.mkdir(parents=True)
        rollout.write_text('{"type":"session_meta"}\n')
        res = ws.run(
            "commit-note", env_extra={"HOME": str(home), "CODEX_THREAD_ID": sid}
        )
        _assert(res.returncode == 0, f"commit-note failed: {res.stderr}")
        payload = _json_record(res.stdout)
        _assert(payload["action"] == "added", f"expected a fresh note: {payload!r}")
        _assert(
            payload["setup"]["hook"] == "installed",
            f"explicit run should self-install: {payload!r}",
        )
        rec = payload["session"]
        _assert(
            rec["harness"] == "codex" and rec["session"] == sid,
            f"identity wrong: {rec!r}",
        )
        _assert(rec["transcript"] == str(rollout), f"rollout wrong: {rec!r}")
        rc, shown = _show_note(ws, home)
        _assert(
            rc == 0 and shown["sessions"][0]["session"] == sid,
            f"show mismatch: {shown!r}",
        )
    finally:
        ws.cleanup()


def test_commit_note_foreign_hook_left_alone():
    # An unrelated post-commit hook is reported once and never edited; the
    # explicit verb still records the note.
    ws = Workspace()
    home = ws.scratch / "home"
    home.mkdir()
    hook = ws.tmp / ".git/hooks/post-commit"
    foreign = "#!/bin/sh\necho foreign-hook-ran\n"
    try:
        hook.write_text(foreign)
        hook.chmod(0o755)
        env_extra = {"HOME": str(home), "CLAUDE_CODE_SESSION_ID": "sess-foreign"}
        res = ws.run("active", "registering", env_extra=env_extra)
        _assert(res.returncode == 0, f"active failed: {res.stderr}")
        _assert(
            _json_record(res.stdout).get("commit_note_hook") == "foreign", res.stdout
        )
        _assert(
            "not installed" in res.stderr, f"first sight should explain: {res.stderr!r}"
        )
        _assert(hook.read_text() == foreign, "foreign hook must be untouched")
        _assert(
            (ws.tmp / ".agentctl/commit-note.foreign-hook").exists(),
            "once-marker missing",
        )
        again = ws.run("active", "registering again", env_extra=env_extra)
        _assert(
            "not installed" not in again.stderr, f"should not nag: {again.stderr!r}"
        )
        explicit = ws.run("commit-note", env_extra=env_extra)
        _assert(explicit.returncode == 0, f"commit-note failed: {explicit.stderr}")
        payload = _json_record(explicit.stdout)
        _assert(
            payload["setup"]["hook"] == "foreign" and payload["action"] == "added",
            payload,
        )
    finally:
        ws.cleanup()


def test_commit_note_hook_destination_safety():
    # An untracked in-tree hooks path is excluded locally before the hook is
    # created; a tracked hook file, a hooks directory outside the repository,
    # or a push configuration that sends notes is refused without failing
    # registration.
    env_extra = {"CLAUDE_CODE_SESSION_ID": "sess-dest"}

    def register(ws: Workspace) -> dict:
        res = ws.run("active", "registering", env_extra=env_extra)
        _assert(res.returncode == 0, f"active must still register: {res.stderr}")
        return _json_record(res.stdout)

    ws = Workspace()
    try:
        subprocess.run(
            ["git", "config", "core.hooksPath", "githooks"], cwd=ws.tmp, check=True
        )
        _assert(register(ws).get("commit_note_hook") == "installed", "in-tree install")
        status = subprocess.check_output(
            ["git", "status", "--porcelain", "--", "githooks"], cwd=ws.tmp, text=True
        )
        _assert(status == "", f"in-tree hook must be excluded: {status!r}")
        exclude = (ws.tmp / ".git/info/exclude").read_text()
        _assert("/githooks/post-commit" in exclude.splitlines(), exclude)
    finally:
        ws.cleanup()

    ws = Workspace()
    try:
        hook = ws.tmp / "githooks/post-commit"
        hook.parent.mkdir()
        hook.write_text("#!/bin/sh\n")
        ws.commit(hook)
        hook.unlink()
        subprocess.run(
            ["git", "config", "core.hooksPath", "githooks"], cwd=ws.tmp, check=True
        )
        _assert(register(ws).get("commit_note_hook") == "unsafe", "tracked hook path")
        _assert(not hook.exists(), "a tracked destination must not be written")
    finally:
        ws.cleanup()

    ws = Workspace()
    shared = Path(tempfile.mkdtemp(prefix="agentctl-shared-hooks-"))
    try:
        subprocess.run(
            ["git", "config", "core.hooksPath", str(shared)], cwd=ws.tmp, check=True
        )
        _assert(register(ws).get("commit_note_hook") == "unsafe", "outside hooks dir")
        _assert(not (shared / "post-commit").exists(), "shared hooks dir untouched")
    finally:
        ws.cleanup()
        shutil.rmtree(shared)

    ws = Workspace()
    try:
        subprocess.run(
            ["git", "config", "remote.origin.mirror", "true"], cwd=ws.tmp, check=True
        )
        payload = register(ws)
        _assert(payload.get("commit_note_hook") == "unsafe", f"mirror: {payload!r}")
        refs = subprocess.run(
            ["git", "config", "--get-all", "notes.rewriteRef"],
            cwd=ws.tmp,
            text=True,
            capture_output=True,
        ).stdout
        _assert(refs == "", f"no notes config when unsafe: {refs!r}")
    finally:
        ws.cleanup()


def test_commit_note_hook_tolerates_malformed_env_and_push_risk():
    # post-commit cannot undo a commit: a malformed agentctl.env or a later
    # notes-pushing refspec leaves the commit and its exit status intact,
    # writes no note, and says why.
    ws = Workspace()
    home = ws.scratch / "home"
    home.mkdir()
    try:
        res = ws.run(
            "active",
            "working",
            env_extra={"HOME": str(home), "CLAUDE_CODE_SESSION_ID": "sess-env"},
        )
        _assert(res.returncode == 0, f"active failed: {res.stderr}")
        env = _hermetic_env(home, CLAUDE_CODE_SESSION_ID="sess-env")
        (ws.tmp / "agentctl.env").write_text("not a setting\n")
        sha, err = _commit_as(ws, env, "with malformed env")
        _assert("not recorded" in err and "agentctl.env" in err, err)
        (ws.tmp / "agentctl.env").unlink()
        rc, _ = _show_note(ws, home, sha)
        _assert(rc == 4, "no note under a malformed env")
        subprocess.run(
            ["git", "config", "remote.origin.push", "refs/notes/*"],
            cwd=ws.tmp,
            check=True,
        )
        sha, err = _commit_as(ws, env, "with notes push")
        _assert("not recorded" in err and "pushes notes" in err, err)
        rc, _ = _show_note(ws, home, sha)
        _assert(rc == 4, "no note when a push would publish it")
    finally:
        ws.cleanup()


def test_commit_note_amend_keeps_author_and_adds_amender():
    # Same-session amend stays one line; an amend from another session adds
    # its line while the original author's survives the rewrite.
    ws = Workspace()
    home = ws.scratch / "home"
    home.mkdir()
    a, b = "sess-author", "sess-amender"
    try:
        res = ws.run(
            "active",
            "working",
            env_extra={"HOME": str(home), "CLAUDE_CODE_SESSION_ID": a},
        )
        _assert(res.returncode == 0, f"active failed: {res.stderr}")
        env_a = _hermetic_env(home, CLAUDE_CODE_SESSION_ID=a)
        env_b = _hermetic_env(home, CLAUDE_CODE_SESSION_ID=b)
        _commit_as(ws, env_a, "authored")
        _commit_as(ws, env_a, "authored", amend=True)
        _, payload = _show_note(ws, home)
        ids = [rec["session"] for rec in payload["sessions"]]
        _assert(ids == [a], f"same-session amend must not duplicate: {ids!r}")
        _commit_as(ws, env_b, "amended by peer", amend=True)
        _, payload = _show_note(ws, home)
        ids = sorted(rec["session"] for rec in payload["sessions"])
        _assert(
            ids == sorted([a, b]), f"both sessions expected after peer amend: {ids!r}"
        )
        _commit_as(ws, env_b, "amended by peer again", amend=True)
        _, payload = _show_note(ws, home)
        _assert(
            len(payload["sessions"]) == 2, f"repeat amend must not grow: {payload!r}"
        )
    finally:
        ws.cleanup()


def test_commit_note_human_commit_leaves_no_note():
    # With no agent session in the environment the hook is silent and writes
    # nothing; --show then exits NOT_FOUND. The opt-out env skips the install.
    ws = Workspace()
    home = ws.scratch / "home"
    home.mkdir()
    try:
        res = ws.run(
            "active",
            "working",
            env_extra={"HOME": str(home), "CLAUDE_CODE_SESSION_ID": "sess-x"},
        )
        _assert(res.returncode == 0, f"active failed: {res.stderr}")
        sha, err = _commit_as(ws, _hermetic_env(home), "hand commit")
        _assert(err.strip() == "", f"hook should be silent: {err!r}")
        rc, payload = _show_note(ws, home, sha)
        _assert(
            rc == 4 and payload["found"] is False,
            f"expected no note: rc={rc} {payload!r}",
        )
        explicit = ws.run("commit-note", env_extra={"HOME": str(home)})
        _assert(
            explicit.returncode == 3,
            f"no identity should be a DATA failure: {explicit.stdout}",
        )
    finally:
        ws.cleanup()
    ws2 = Workspace()
    try:
        res = ws2.run(
            "active",
            "opted out",
            env_extra={
                "HOME": str(ws2.scratch),
                "CLAUDE_CODE_SESSION_ID": "sess-y",
                "AGENTCTL_NO_COMMIT_NOTE": "1",
            },
        )
        _assert(res.returncode == 0, f"active failed: {res.stderr}")
        _assert(
            not (ws2.tmp / ".git/hooks/post-commit").exists(),
            "opt-out must skip the install",
        )
    finally:
        ws2.cleanup()


def _seed_active(ws, name: str, text: str, age_minutes: float = 0.0) -> Path:
    """Write a .agentctl/active/<name> entry with an mtime age_minutes in the past."""
    active = ws.tmp / ".agentctl/active"
    active.mkdir(parents=True, exist_ok=True)
    path = active / name
    path.write_text(text if text.endswith("\n") else text + "\n")
    if age_minutes:
        old = time.time() - age_minutes * 60
        os.utime(path, (old, old))
    return path


def test_active_list_shows_fresh_non_done_with_status_and_scope():
    # `active` with no banner lists fresh, non-DONE entries + their status line.
    ws = Workspace()
    try:
        _seed_active(ws, "sess-fresh", "editing the parser\nscope: agentctl.py")
        _seed_active(ws, "sess-done", "DONE: shipped it")
        _seed_active(ws, "sess-stale", "long gone", age_minutes=120)
        res = ws.run("active")  # no banner -> list mode
        _assert(res.returncode == 0, f"active list failed: {res.stderr}")
        payload = _json_record(res.stdout)
        rows = {row["id"]: row for row in payload["sessions"]}
        _assert(
            rows["sess-fresh"]["status"] == "editing the parser",
            f"fresh non-DONE entry should be listed: {payload!r}",
        )
        _assert(
            rows["sess-fresh"]["scope"] == "agentctl.py",
            f"scope line should be structured: {payload!r}",
        )
        _assert(
            "sess-done" not in rows,
            f"DONE entry should be hidden by default: {payload!r}",
        )
        _assert(
            "sess-stale" not in rows,
            f"stale entry should be hidden by default: {payload!r}",
        )
    finally:
        ws.cleanup()


def test_active_list_minutes_zero_includes_stale():
    # --minutes 0 drops the freshness window so stale (crashed) entries show.
    ws = Workspace()
    try:
        _seed_active(ws, "sess-stale", "quiet since lunch", age_minutes=200)
        res_default = ws.run("active")
        _assert(
            "sess-stale"
            not in {row["id"] for row in _json_record(res_default.stdout)["sessions"]},
            f"stale should be hidden in the default window: {res_default.stdout!r}",
        )
        res_all = ws.run("active", "-m", "0")
        _assert(res_all.returncode == 0, f"active -m 0 failed: {res_all.stderr}")
        _assert(
            "sess-stale"
            in {row["id"] for row in _json_record(res_all.stdout)["sessions"]},
            f"stale should appear with -m 0: {res_all.stdout!r}",
        )
    finally:
        ws.cleanup()


def test_active_list_done_flag_includes_completed():
    # --done also lists DONE-prefixed (completed) entries.
    ws = Workspace()
    try:
        _seed_active(ws, "sess-done", "DONE: shipped it")
        res = ws.run("active", "--done")
        _assert(res.returncode == 0, f"active --done failed: {res.stderr}")
        rows = {row["id"]: row for row in _json_record(res.stdout)["sessions"]}
        _assert(
            rows["sess-done"]["status"] == "DONE: shipped it",
            f"DONE entry should appear with --done: {res.stdout!r}",
        )
    finally:
        ws.cleanup()


def test_active_list_marks_self():
    # The caller's own entry reads `[yours]` instead of echoing its id; --full
    # restores the id for a reader that needs the filename.
    ws = Workspace()
    sid = "sess-me"
    try:
        _seed_active(ws, sid, "my own work")
        _seed_active(ws, "sess-peer", "peer work")
        res = ws.run("active", env_extra={"AGENTCTL_SESSION_ID": sid})
        _assert(res.returncode == 0, f"active list failed: {res.stderr}")
        rows = {row["id"]: row for row in _json_record(res.stdout)["sessions"]}
        _assert(
            rows["[yours]"].get("self") is True,
            f"own entry should be marked self: {rows!r}",
        )
        _assert(sid not in rows, f"own id should not be echoed back: {rows!r}")
        _assert(
            "self" not in rows["sess-peer"],
            f"peer should not be marked self: {rows['sess-peer']!r}",
        )
        res_full = ws.run("active", "--full", env_extra={"AGENTCTL_SESSION_ID": sid})
        _assert(res_full.returncode == 0, f"active --full failed: {res_full.stderr}")
        full_rows = {
            row["id"]: row for row in _json_record(res_full.stdout)["sessions"]
        }
        _assert(
            full_rows[sid].get("self") is True,
            f"--full should name the own id: {full_rows!r}",
        )
    finally:
        ws.cleanup()


def test_whoami_answers_unmasked_from_the_environment():
    # The one verb exempt from `[yours]`: it exists so asking for your own id
    # never means adding --full to a coordination verb. The environment still
    # outranks a stale positional, and asking registers nothing.
    ws = Workspace()
    sid = "sess-me"
    stale = "sess-source"
    try:
        res = ws.run("whoami", env_extra={"AGENTCTL_SESSION_ID": sid})
        _assert(res.returncode == 0, f"whoami should exit 0: {res.stderr}")
        payload = _json_record(res.stdout)
        _assert(
            payload["id"] == sid and payload["self_id_source"] == "AGENTCTL_SESSION_ID",
            f"whoami should name the real id and its source: {payload!r}",
        )
        _assert(
            payload["registered"] is False
            and not (ws.tmp / ".agentctl/active").exists(),
            f"whoami must stay read-only: {payload!r}",
        )
        res_stale = ws.run("whoami", stale, env_extra={"AGENTCTL_SESSION_ID": sid})
        stale_payload = _json_record(res_stale.stdout)
        _assert(
            stale_payload["id"] == sid
            and stale_payload["self_id_overrode_argument"] is True,
            f"a forked session's quoted id must lose to the env: {stale_payload!r}",
        )
        res_none = ws.run("whoami")
        _assert(
            res_none.returncode == 1 and _json_record(res_none.stdout)["ok"] is False,
            f"unresolvable id should fail loudly: {res_none.stdout!r}",
        )
    finally:
        ws.cleanup()


def test_active_list_empty_is_clean_exit():
    # No active/ dir at all -> friendly message, exit 0 (read-only, never errors).
    ws = Workspace()
    try:
        res = ws.run("active")
        _assert(res.returncode == 0, f"empty active list should exit 0: {res.stderr}")
        payload = _json_record(res.stdout)
        _assert(
            payload["count"] == 0 and payload["missing_active_dir"] is True,
            f"should report no active sessions: {payload!r}",
        )
        _assert(
            not (ws.tmp / ".agentctl/active").exists(),
            "listing must not create the active/ dir",
        )
    finally:
        ws.cleanup()


def test_active_list_format_overrides_and_rejects_toon():
    ws = Workspace()
    try:
        _seed_active(ws, "sess-fresh", "editing the parser")
        pretty = ws.run("active", "--pretty")
        _assert(pretty.returncode == 0, f"active --pretty failed: {pretty.stderr}")
        _assert(
            "\n  " in pretty.stdout,
            f"--pretty should emit indented JSON: {pretty.stdout!r}",
        )
        _assert(json.loads(pretty.stdout)["sessions"][0]["id"] == "sess-fresh")

        bad = ws.run("active", "--toon")
        _assert(bad.returncode == 2, "--toon should fail for a non-table verb")
        err = json.loads(bad.stderr.splitlines()[-1])
        _assert(
            err["error"]["code"] == "usage",
            f"expected structured usage error: {bad.stderr!r}",
        )

        bad_author = ws.run(
            "active",
            "new banner",
            "--toon",
            env_extra={"AGENTCTL_SESSION_ID": "sess-new"},
        )
        _assert(bad_author.returncode == 2, "--toon should fail before authoring")
        _assert(
            not (ws.tmp / ".agentctl/active/sess-new").exists(),
            "format validation must happen before active-entry writes",
        )
    finally:
        ws.cleanup()


def test_others_excludes_self_and_counts_peers():
    # `others <id>` drops the caller's own entry and leads with a peer count.
    ws = Workspace()
    sid = "sess-me"
    try:
        _seed_active(ws, sid, "my own work")
        _seed_active(ws, "sess-peer1", "peer one\nscope: pkg/a/**")
        _seed_active(ws, "sess-peer2", "peer two")
        res = ws.run("others", sid)
        _assert(
            res.returncode == 1,
            f"others should exit nonzero with peers present: {res.stdout!r} {res.stderr}",
        )
        out = res.stdout
        payload = _json_record(out)
        rows = {row["id"]: row for row in payload["peers"]}
        _assert(sid not in rows, f"own entry must be excluded: {payload!r}")
        _assert(
            {"sess-peer1", "sess-peer2"} <= set(rows),
            f"both peers should be listed: {payload!r}",
        )
        _assert(
            payload["other_count"] == 2 and payload["has_peers"] is True,
            f"verdict should carry the peer count: {payload!r}",
        )
        _assert(
            rows["sess-peer1"]["scope"] == "pkg/a/**",
            f"peer scope line should be structured: {payload!r}",
        )
    finally:
        ws.cleanup()


def test_others_reports_none_when_only_self():
    # With self the only entry, the verdict is a single no-parse line, exit 0.
    ws = Workspace()
    sid = "sess-solo"
    try:
        _seed_active(ws, sid, "working alone")
        res = ws.run("others", sid)
        _assert(res.returncode == 0, f"others failed: {res.stderr}")
        payload = _json_record(res.stdout)
        _assert(
            payload["other_count"] == 0 and payload["has_peers"] is False,
            f"should report no other sessions: {payload!r}",
        )
    finally:
        ws.cleanup()


def test_others_text_keeps_exit_status_and_claim_filtering():
    ws = Workspace()
    try:
        _seed_active(ws, "self", "own work")
        _seed_active(ws, "done", "DONE finished")
        _seed_active(ws, "old", "old work", age_minutes=100)
        env = {"AGENTCTL_SESSION_ID": "self"}
        clear = ws.run("others", "--text", env_extra=env)
        _assert(clear.returncode == 0, clear.stderr)
        _assert(clear.stdout == "No other active sessions\n", clear.stdout)
        _seed_active(ws, "peer", "Fixing parser\nscope: src/**")
        blocked = ws.run("others", "--text", env_extra=env)
        _assert(blocked.returncode == 1, blocked.stderr)
        _assert(
            blocked.stdout == "1 other active session: Fixing parser\n", blocked.stdout
        )
        expected = ws.run("others", "--text", "--expect", "peer", env_extra=env)
        _assert(expected.returncode == 0, expected.stderr)
        _assert(expected.stdout.startswith("No unexpected peers; "), expected.stdout)
        legacy = ws.run("others", "--json", env_extra=env)
        _assert(_json_record(legacy.stdout)["other_count"] == 1)
        fallback = ws.run("active", "--text", env_extra=env)
        _assert(_json_record(fallback.stdout)["kind"] == "active_sessions")
    finally:
        ws.cleanup()


def test_others_resolves_self_from_env_when_id_omitted():
    # No positional id -> fall back to the resolved session id for exclusion.
    ws = Workspace()
    sid = "sess-env"
    try:
        _seed_active(ws, sid, "my own work")
        _seed_active(ws, "sess-peer", "peer work")
        res = ws.run("others", env_extra={"AGENTCTL_SESSION_ID": sid})
        _assert(
            res.returncode == 1,
            f"others should exit nonzero with a peer present: {res.stdout!r} {res.stderr}",
        )
        rows = {row["id"] for row in _json_record(res.stdout)["peers"]}
        _assert(sid not in rows, f"resolved self must be excluded: {res.stdout!r}")
        _assert("sess-peer" in rows, f"peer should be listed: {res.stdout!r}")
    finally:
        ws.cleanup()


def test_others_provided_uuid_registers_when_alone():
    # A provided id is a claim: on the alone path it registers active/<id>.
    ws = Workspace()
    sid = "sess-claim"
    try:
        res = ws.run("others", sid)
        _assert(res.returncode == 0, f"others alone should exit 0: {res.stderr}")
        entry = ws.tmp / ".agentctl/active" / sid
        _assert(
            entry.exists(),
            f"provided id should be registered when alone: {res.stdout!r}",
        )
        payload = _json_record(res.stdout)
        _assert(
            payload["registered"]["id"] == "[yours]",
            f"verdict should note the claim without echoing the id: {payload!r}",
        )
        _assert(
            "agentctl active" in payload["next_command"],
            f"placeholder claim should hint how to set a real status: {payload!r}",
        )
    finally:
        ws.cleanup()


def test_others_no_uuid_stays_read_only():
    # With no id provided or resolvable, listing creates no active/ dir.
    ws = Workspace()
    try:
        res = ws.run("others")
        _assert(res.returncode == 0, f"empty others should exit 0: {res.stderr}")
        payload = _json_record(res.stdout)
        _assert(
            payload["other_count"] == 0 and payload["missing_active_dir"] is True,
            f"should report no other sessions: {payload!r}",
        )
        _assert(
            not (ws.tmp / ".agentctl/active").exists(),
            "read-only others must not create the active/ dir",
        )
    finally:
        ws.cleanup()


def test_active_verb_tending_flag_and_preservation():
    # --tending authors the header line; a later banner-only update keeps it;
    # --no-tending drops it.
    ws = Workspace()
    sid = "sess-tend1"
    active = ws.tmp / ".agentctl/active" / sid
    try:
        res = ws.run(
            "active",
            "stewarding the queue",
            "on-deck/**",
            "--tending",
            "--until",
            "2026-07-03T02:00Z",
            env_extra={"AGENTCTL_SESSION_ID": sid},
        )
        _assert(res.returncode == 0, f"active --tending failed: {res.stderr}")
        lines = active.read_text().splitlines()
        _assert(
            lines
            == [
                "stewarding the queue",
                "scope: on-deck/**",
                "tending: on-deck until 2026-07-03T02:00Z",
            ],
            f"header should carry scope then tending: {lines!r}",
        )

        res = ws.run(
            "active",
            "new round: launched pilot-a",
            env_extra={"AGENTCTL_SESSION_ID": sid},
        )
        _assert(res.returncode == 0, f"active update failed: {res.stderr}")
        lines = active.read_text().splitlines()
        _assert(
            lines[0] == "new round: launched pilot-a"
            and lines[2] == "tending: on-deck until 2026-07-03T02:00Z",
            f"banner update must not shed the tending line: {lines!r}",
        )

        res = ws.run(
            "active",
            "round done, nothing armed",
            "--no-tending",
            env_extra={"AGENTCTL_SESSION_ID": sid},
        )
        _assert(res.returncode == 0, f"active --no-tending failed: {res.stderr}")
        lines = active.read_text().splitlines()
        _assert(
            lines == ["round done, nothing armed", "scope: on-deck/**"],
            f"--no-tending should drop the tending line only: {lines!r}",
        )
    finally:
        ws.cleanup()


def test_active_verb_no_scope_drops_scope_only():
    # Omitting paths keeps a scope; --no-scope drops it (wildcards included)
    # and keeps tending; --no-scope with paths is refused.
    ws = Workspace()
    sid = "sess-noscope1"
    active = ws.tmp / ".agentctl/active" / sid
    env = {"AGENTCTL_SESSION_ID": sid}
    try:
        res = ws.run(
            "active", "editing", "solver/*", "board/**", "--tending", env_extra=env
        )
        _assert(res.returncode == 0, f"active failed: {res.stderr}")
        res = ws.run("active", "still editing", env_extra=env)
        _assert(
            active.read_text().splitlines()[1] == "scope: solver/* board/**",
            "a banner-only update must keep the scope",
        )

        res = ws.run("active", "DONE finished", "--no-scope", env_extra=env)
        _assert(res.returncode == 0, f"active --no-scope failed: {res.stderr}")
        lines = active.read_text().splitlines()
        _assert(
            lines == ["DONE finished", "tending: on-deck"],
            f"--no-scope should drop the scope line only: {lines!r}",
        )

        res = ws.run("active", "again", "x.py", "--no-scope", env_extra=env)
        _assert(res.returncode == 2, "--no-scope with paths should be refused")
    finally:
        ws.cleanup()


def test_active_verb_until_requires_tending():
    ws = Workspace()
    try:
        res = ws.run(
            "active",
            "banner",
            "--until",
            "forever",
            env_extra={"AGENTCTL_SESSION_ID": "sess-tend2"},
        )
        _assert(res.returncode != 0, "--until without --tending should fail")
    finally:
        ws.cleanup()


def test_tending_counts_only_tending_peers():
    # Only entries with a tending: header count; plain active peers do not.
    ws = Workspace()
    sid = "sess-me"
    try:
        _seed_active(ws, sid, "my own work")
        _seed_active(ws, "sess-editor", "editing the parser\nscope: agentctl.py")
        res = ws.run("tending", sid)
        _assert(
            res.returncode == 0,
            f"a non-tending peer must not count: {res.stdout!r} {res.stderr}",
        )

        _seed_active(
            ws,
            "sess-steward",
            "stewarding on-deck\nscope: on-deck/**\ntending: on-deck until forever",
        )
        res = ws.run("tending", sid)
        _assert(
            res.returncode == 1,
            f"a tending peer should flip the verdict: {res.stdout!r} {res.stderr}",
        )
        payload = _json_record(res.stdout)
        rows = {row["id"]: row for row in payload["tenders"]}
        _assert(
            rows["sess-steward"]["tending"] == "on-deck until forever",
            f"the tending session and its claim should be listed: {payload!r}",
        )
        _assert(
            "sess-editor" not in rows,
            f"non-tending peers stay out of the tending list: {payload!r}",
        )
    finally:
        ws.cleanup()


def test_tending_ignores_done_stale_and_self():
    ws = Workspace()
    sid = "sess-me"
    try:
        _seed_active(ws, sid, "stewarding here myself\ntending: on-deck")
        _seed_active(ws, "sess-done", "DONE: stewarded out\ntending: on-deck")
        _seed_active(
            ws, "sess-crashed", "stewarding\ntending: on-deck", age_minutes=120
        )
        res = ws.run("tending", sid)
        _assert(
            res.returncode == 0,
            f"self, DONE, and stale tending entries must not count: {res.stdout!r} {res.stderr}",
        )
        _assert(_json_record(res.stdout)["other_count"] == 0)
    finally:
        ws.cleanup()


def test_tending_claim_registers_and_refresh_keeps_until():
    # A provided id claims tending on the clear path; a bare re-claim must not
    # clobber an `until` qualifier authored earlier.
    ws = Workspace()
    sid = "sess-claim"
    entry = ws.tmp / ".agentctl/active" / sid
    try:
        res = ws.run("tending", sid, "--until", "2026-07-03T02:00Z")
        _assert(res.returncode == 0, f"tending claim failed: {res.stderr}")
        _assert(
            "tending: on-deck until 2026-07-03T02:00Z" in entry.read_text(),
            f"claim should write the tending line: {entry.read_text()!r}",
        )

        res = ws.run("tending", sid)
        _assert(res.returncode == 0, f"tending re-claim failed: {res.stderr}")
        _assert(
            "tending: on-deck until 2026-07-03T02:00Z" in entry.read_text(),
            f"bare re-claim must keep the until qualifier: {entry.read_text()!r}",
        )
    finally:
        ws.cleanup()


def test_wait_touches_active_entry():
    # A wait refreshes the caller's active-entry mtime, so a session whose only
    # activity is a long wait never ages out of the staleness window while it
    # is demonstrably alive.
    ws = Workspace()
    sid = "sess-waiter"
    try:
        res = ws.run(
            "start",
            "--no-aim",
            "quick",
            "--",
            "true",
            env_extra={"AGENTCTL_SESSION_ID": sid},
        )
        _assert(res.returncode == 0, f"start failed: {res.stderr}")
        ws.wait_finished("quick")
        entry = _seed_active(ws, sid, "between wakes", age_minutes=60)
        res = ws.run(
            "wait",
            "quick",
            "--target",
            "not-running",
            env_extra={"AGENTCTL_SESSION_ID": sid},
        )
        _assert(res.returncode == 0, f"wait failed: {res.stdout!r} {res.stderr}")
        age = time.time() - entry.stat().st_mtime
        _assert(age < 60, f"wait should refresh the entry mtime, age={age:.0f}s")
        _assert(
            entry.read_text() == "between wakes\n",
            "touch must not change entry content",
        )
    finally:
        ws.cleanup()


def test_wait_touch_skips_depth_guard_and_done():
    # A launched job's internal wait is not the agent; a DONE entry stays done.
    ws = Workspace()
    sid = "sess-waiter"
    try:
        res = ws.run(
            "start",
            "--no-aim",
            "quick",
            "--",
            "true",
            env_extra={"AGENTCTL_SESSION_ID": sid},
        )
        _assert(res.returncode == 0, f"start failed: {res.stderr}")
        ws.wait_finished("quick")

        entry = _seed_active(ws, sid, "between wakes", age_minutes=60)
        ws.run(
            "wait",
            "quick",
            env_extra={"AGENTCTL_SESSION_ID": sid, "AGENTCTL_LAUNCH_DEPTH": "1"},
        )
        age = time.time() - entry.stat().st_mtime
        _assert(
            age > 3000, f"depth-guarded wait must not touch the entry, age={age:.0f}s"
        )

        entry = _seed_active(ws, sid, "DONE: wrapped up", age_minutes=60)
        ws.run("wait", "quick", env_extra={"AGENTCTL_SESSION_ID": sid})
        age = time.time() - entry.stat().st_mtime
        _assert(age > 3000, f"a DONE entry must not be revived by wait, age={age:.0f}s")
    finally:
        ws.cleanup()


def test_alone_returns_immediately_when_no_peers():
    # No peers -> exit 0 at once, and the provided id is registered as a claim.
    ws = Workspace()
    sid = "sess-first"
    try:
        res = ws.run("alone", sid, "--timeout", "5")
        _assert(res.returncode == 0, f"alone should exit 0 when solo: {res.stderr}")
        _assert(_json_record(res.stdout)["alone"] is True)
        _assert(
            (ws.tmp / ".agentctl/active" / sid).exists(),
            "alone should register the provided id on success",
        )
    finally:
        ws.cleanup()


def test_alone_ignores_only_self():
    # An existing self entry does not count as a peer; alone returns 0.
    ws = Workspace()
    sid = "sess-me"
    try:
        _seed_active(ws, sid, "working alone")
        res = ws.run("alone", sid, "--timeout", "5")
        _assert(res.returncode == 0, f"alone should ignore own entry: {res.stderr}")
    finally:
        ws.cleanup()


def test_alone_times_out_with_peer_present():
    # A live peer blocks; alone exits nonzero on --timeout and makes no claim.
    ws = Workspace()
    sid = "sess-me"
    try:
        _seed_active(ws, "sess-peer", "peer busy")
        res = ws.run(
            "alone", sid, "--timeout", "1", "--poll", "0.5", "--heartbeat", "0"
        )
        _assert(
            res.returncode != 0,
            f"alone should time out with a peer present: {res.stdout!r}",
        )
        records = _json_records(res.stdout)
        _assert(
            records[-1]["kind"] == "alone_timeout",
            f"timeout should be reported: {records!r}",
        )
        _assert(
            not (ws.tmp / ".agentctl/active" / sid).exists(),
            "alone must not register on the timeout path",
        )
    finally:
        ws.cleanup()


def test_alone_registers_banner_and_scope_on_success():
    # alone -b "<status>" <scope> folds the active registration into the wait.
    ws = Workspace()
    sid = "sess-go"
    try:
        res = ws.run("alone", sid, "pkg/a", "-b", "doing the rebase", "--timeout", "5")
        _assert(res.returncode == 0, f"alone should exit 0 when solo: {res.stderr}")
        payload = _json_record(res.stdout)
        _assert(
            payload["registered"]["banner"] == "doing the rebase",
            f"banner missing: {payload!r}",
        )
        _assert(
            payload["registered"]["scope"] == ["pkg/a"], f"scope missing: {payload!r}"
        )
        entry = ws.tmp / ".agentctl/active" / sid
        _assert(entry.exists(), "alone should register the entry on success")
        lines = entry.read_text().splitlines()
        _assert(
            lines[0] == "doing the rebase", f"line 1 should be the banner: {lines!r}"
        )
        _assert(lines[1] == "scope: pkg/a", f"line 2 should be the scope: {lines!r}")
        _assert(
            "next_command" not in payload, f"a real banner needs no hint: {payload!r}"
        )
    finally:
        ws.cleanup()


def test_alone_placeholder_hint_when_no_banner():
    # Bare alone registers a placeholder and returns how to set a real status.
    ws = Workspace()
    sid = "sess-ph"
    try:
        res = ws.run("alone", sid, "--timeout", "5")
        _assert(res.returncode == 0, f"alone should exit 0 when solo: {res.stderr}")
        payload = _json_record(res.stdout)
        _assert(
            payload["registered"]["status"] == "created"
            and "agentctl active" in payload["next_command"],
            f"placeholder claim should hint how to set status: {payload!r}",
        )
    finally:
        ws.cleanup()


def _seed_awaiting(ws, name: str, text: str, age_minutes: float = 0.0) -> Path:
    """Write a .agentctl/awaiting/<name> entry with an mtime age_minutes ago."""
    awaiting = ws.tmp / ".agentctl/awaiting"
    awaiting.mkdir(parents=True, exist_ok=True)
    path = awaiting / name
    path.write_text(text if text.endswith("\n") else text + "\n")
    if age_minutes:
        old = time.time() - age_minutes * 60
        os.utime(path, (old, old))
    return path


def test_awaiting_does_not_block_others():
    # An awaiting/ entry is non-blocking: it must not count as a peer.
    ws = Workspace()
    try:
        _seed_awaiting(ws, "sess-wait", "awaiting alone then: rebase main")
        res = ws.run("others", "sess-x")
        _assert(
            res.returncode == 0,
            f"awaiting entry must not make others see a peer: {res.stdout!r} {res.stderr}",
        )
        _assert(
            _json_record(res.stdout)["other_count"] == 0,
            f"awaiting entry must not be reported as a peer: {res.stdout!r}",
        )
    finally:
        ws.cleanup()


def test_awaiting_shown_in_active_list():
    # `agentctl active` surfaces awaiting entries (tagged, non-blocking).
    ws = Workspace()
    try:
        _seed_awaiting(
            ws, "sess-wait", "awaiting alone then: rebase main\nscope: pkg/a"
        )
        res = ws.run("active")
        _assert(res.returncode == 0, f"active list failed: {res.stderr}")
        awaiting = _json_record(res.stdout)["awaiting"]
        _assert(
            awaiting[0]["status"] == "awaiting alone then: rebase main",
            f"awaiting status should be shown: {res.stdout!r}",
        )
        _assert(
            awaiting[0]["awaiting"] is True,
            f"awaiting entry should be tagged: {res.stdout!r}",
        )
        _assert(
            awaiting[0]["scope"] == "pkg/a",
            f"awaiting scope should be shown: {res.stdout!r}",
        )
    finally:
        ws.cleanup()


def test_alone_cleans_up_awaiting_on_timeout():
    # The awaiting announcement is removed when the wait ends (here: timeout).
    ws = Workspace()
    sid = "sess-me"
    try:
        _seed_active(ws, "sess-peer", "peer busy")
        res = ws.run(
            "alone",
            sid,
            "-b",
            "rebase",
            "--timeout",
            "1",
            "--poll",
            "0.5",
            "--heartbeat",
            "0",
        )
        _assert(
            res.returncode != 0,
            f"alone should time out with a peer present: {res.stdout!r}",
        )
        _assert(
            not (ws.tmp / ".agentctl/awaiting" / sid).exists(),
            "awaiting entry must be cleaned up after the wait ends",
        )
    finally:
        ws.cleanup()


def test_alone_no_awaiting_when_immediately_alone():
    # No wait -> no awaiting announcement; the real claim lands in active/.
    ws = Workspace()
    sid = "sess-go"
    try:
        res = ws.run("alone", sid, "-b", "rebase", "--timeout", "5")
        _assert(res.returncode == 0, f"alone should exit 0 when solo: {res.stderr}")
        _assert(
            (ws.tmp / ".agentctl/active" / sid).exists(),
            "the real claim should be registered in active/",
        )
        _assert(
            not (ws.tmp / ".agentctl/awaiting" / sid).exists(),
            "no awaiting entry should remain when there was no wait",
        )
    finally:
        ws.cleanup()


def test_active_sweep_archives_done_and_stale():
    # --sweep moves stale entries out of active/: DONE -> done/, others -> stale/,
    # leaving fresh entries (live peers, just-finished sessions) in place.
    ws = Workspace()
    try:
        _seed_active(ws, "sess-live", "still editing")  # fresh non-DONE
        _seed_active(ws, "sess-fresh-done", "DONE: just landed")  # fresh DONE
        _seed_active(
            ws, "sess-crashed", "went quiet", age_minutes=200
        )  # stale non-DONE
        _seed_active(
            ws, "sess-old-done", "DONE: last week", age_minutes=200
        )  # stale DONE
        res = ws.run("active", "--sweep")
        _assert(res.returncode == 0, f"sweep failed: {res.stderr}")
        active = ws.tmp / ".agentctl/active"
        stale = ws.tmp / ".agentctl/stale"
        done = ws.tmp / ".agentctl/done"
        _assert((active / "sess-live").exists(), "fresh non-DONE must stay in active/")
        _assert(
            (active / "sess-fresh-done").exists(), "fresh DONE must stay in active/"
        )
        _assert(
            not (active / "sess-crashed").exists(), "stale non-DONE must leave active/"
        )
        _assert(
            not (active / "sess-old-done").exists(), "stale DONE must leave active/"
        )
        _assert((stale / "sess-crashed").exists(), "stale non-DONE must land in stale/")
        _assert((done / "sess-old-done").exists(), "stale DONE must land in done/")
    finally:
        ws.cleanup()


def test_active_sweep_dry_run_moves_nothing():
    # --sweep --dry-run reports what would move but leaves every file in place.
    ws = Workspace()
    try:
        _seed_active(ws, "sess-crashed", "went quiet", age_minutes=200)
        res = ws.run("active", "--sweep", "--dry-run")
        _assert(res.returncode == 0, f"dry-run sweep failed: {res.stderr}")
        payload = _json_record(res.stdout)
        _assert(
            payload["entries"]
            == [{"id": "sess-crashed", "target": "stale", "action": "would_archive"}],
            f"dry-run should name the entry: {payload!r}",
        )
        _assert(
            (ws.tmp / ".agentctl/active/sess-crashed").exists(),
            "dry-run must not move anything",
        )
        _assert(
            not (ws.tmp / ".agentctl/stale").exists(), "dry-run must not create stale/"
        )
    finally:
        ws.cleanup()


def test_active_list_reads_archives_after_sweep():
    # After a sweep the audit views still find archived entries: -m 0 surfaces
    # the crashed entry from stale/, and -m 0 --done also surfaces done/.
    ws = Workspace()
    try:
        _seed_active(ws, "sess-crashed", "went quiet", age_minutes=200)
        _seed_active(ws, "sess-old-done", "DONE: last week", age_minutes=200)
        ws.run("active", "--sweep")
        res_stale = ws.run("active", "-m", "0", "--full")
        rows = {row["id"]: row for row in _json_record(res_stale.stdout)["sessions"]}
        _assert(
            "sess-crashed" in rows,
            f"swept stale entry should list with -m 0: {res_stale.stdout!r}",
        )
        _assert(
            rows["sess-crashed"]["path"] == ".agentctl/stale/sess-crashed",
            f"listing should show the archive path: {res_stale.stdout!r}",
        )
        _assert(
            "sess-old-done" not in rows,
            f"DONE archive must stay hidden without --done: {res_stale.stdout!r}",
        )
        res_done = ws.run("active", "-m", "0", "--done")
        _assert(
            "sess-old-done"
            in {row["id"] for row in _json_record(res_done.stdout)["sessions"]},
            f"swept DONE entry should list with -m 0 --done: {res_done.stdout!r}",
        )
    finally:
        ws.cleanup()


def test_alone_awaiting_from_resolved_id():
    # The awaiting announcement keys off the resolved id (env fallback), not
    # only a positional one; the active/ claim still requires the positional.
    ws = Workspace()
    sid = "sess-envwait"
    try:
        _seed_active(ws, "sess-peer", "peer busy")
        res = ws.run(
            "alone",
            "--timeout",
            "1",
            "--poll",
            "0.5",
            "--heartbeat",
            "0",
            env_extra={"AGENTCTL_SESSION_ID": sid},
        )
        _assert(
            res.returncode != 0,
            f"alone should time out with a peer present: {res.stdout!r}",
        )
        _assert(
            (ws.tmp / ".agentctl/awaiting").exists(),
            "an env-resolved id should still announce the wait in awaiting/",
        )
        _assert(
            not (ws.tmp / ".agentctl/awaiting" / sid).exists(),
            "awaiting entry must be cleaned up after the wait ends",
        )
        _assert(
            not (ws.tmp / ".agentctl/active" / sid).exists(),
            "a merely-resolved id must not register an active/ claim",
        )
    finally:
        ws.cleanup()


def test_start_sweeps_stale_entries():
    # A foreground launch opportunistically archives stale active/ entries,
    # silently, so the peer-check dir stays bounded without a manual sweep.
    ws = Workspace()
    try:
        _seed_active(ws, "sess-live", "still editing")
        _seed_active(ws, "sess-old-done", "DONE: last week", age_minutes=200)
        _seed_active(ws, "sess-crashed", "went quiet", age_minutes=200)
        res = _start(ws, "--no-aim", "sweepjob", "--", "true")
        _assert(
            "moved" not in res.stdout and "archived" not in res.stdout,
            f"launch-path sweep must be silent: {res.stdout!r}",
        )
        active = ws.tmp / ".agentctl/active"
        _assert(
            (active / "sess-live").exists(), "fresh entry must survive the launch sweep"
        )
        _assert(
            (ws.tmp / ".agentctl/done/sess-old-done").exists(),
            "stale DONE entry should be archived to done/ on launch",
        )
        _assert(
            (ws.tmp / ".agentctl/stale/sess-crashed").exists(),
            "stale non-DONE entry should be archived to stale/ on launch",
        )
    finally:
        ws.cleanup()


def test_resume_id_from_argv_parsing():
    # Unit: pull a resume session id out of a launcher argv, Codex and Claude forms.
    sys.path.insert(0, str(REPO_ROOT))
    import agentctl

    uid = "061e2fa8-da37-42d4-93b2-94351ebec717"
    cases = {
        "codex positional": (["codex", "resume", uid], uid),
        "claude --resume": (["claude", "--resume", uid], uid),
        "--resume=uuid": ([f"--resume={uid}"], uid),
        "resume w/o uuid": (["codex", "resume", "--last"], ""),
        "uuid not after resume": (["codex", "exec", uid], ""),
        "non-uuid after resume": (["codex", "resume", "not-a-uuid"], ""),
        # A forking launch resumes a *source* transcript into a new session, so
        # the id on the command line is the parent's, never the running one.
        "claude fork": (["claude", "--resume", uid, "--fork-session"], ""),
        "fork before resume": (["claude", "--fork-session", "--resume", uid], ""),
        "fork=true": (["claude", f"--resume={uid}", "--fork-session=true"], ""),
    }
    for label, (argv, want) in cases.items():
        got = agentctl._resume_id_from_argv(argv)
        _assert(got == want, f"{label}: argv={argv!r} got {got!r} want {want!r}")


def test_others_env_id_overrides_provided_id():
    # A session can reach a verb with a stale belief about its own id — a fork
    # inherits its source's transcript, which quotes the source's id. The
    # launcher-set variable is the running session's actual identity, so it
    # wins over the argument: the stale id stays a peer (it belongs to a live
    # session) and the claim lands on the caller's real entry.
    ws = Workspace()
    real = "sess-real"
    stale = "sess-stale"
    try:
        _seed_active(ws, stale, "the source session, still live")
        res = ws.run("others", stale, env_extra={"AGENTCTL_SESSION_ID": real})
        _assert(
            res.returncode == 1,
            f"the stale id names a peer, not self: {res.stdout!r} {res.stderr}",
        )
        payload = _json_record(res.stdout)
        rows = {row["id"] for row in payload["peers"]}
        _assert(stale in rows, f"source session should still be a peer: {payload!r}")
        _assert(
            payload["self_id_source"] == "AGENTCTL_SESSION_ID"
            and payload.get("self_id_overrode_argument") is True,
            f"payload should name the source that won: {payload!r}",
        )
        _assert(
            stale not in res.stderr and real not in res.stderr,
            f"an override is information, not a warning: {res.stderr!r}",
        )
    finally:
        ws.cleanup()


def test_others_env_id_claims_own_entry_not_provided():
    # The alone-path claim follows the resolved id, so a stale argument can
    # never author (or revive) another session's entry.
    ws = Workspace()
    real = "sess-real"
    stale = "sess-stale"
    try:
        res = ws.run("others", stale, env_extra={"AGENTCTL_SESSION_ID": real})
        _assert(res.returncode == 0, f"others alone should exit 0: {res.stderr}")
        _assert(
            (ws.tmp / ".agentctl/active" / real).exists(),
            f"claim should land on the real id: {res.stdout!r}",
        )
        _assert(
            not (ws.tmp / ".agentctl/active" / stale).exists(),
            f"claim must not author the stale id's entry: {res.stdout!r}",
        )
    finally:
        ws.cleanup()


def test_active_recovers_session_id_from_resume_ancestor():
    # E2e: a terminal `codex resume <id>` injects no AGENTCTL_SESSION_ID, so
    # agentctl must recover the id from the `resume <id>` ancestor argv and key
    # the active entry by it. The parent shell carries `resume <uid>` in its
    # argv. bash may exec-replace itself with its final command, dropping that
    # argv from the tree (bash 5.3 does so even after a leading `true;`), so
    # the agentctl call must not be the final command.
    ws = Workspace()
    uid = "11111111-2222-3333-4444-555555555555"
    active = ws.tmp / ".agentctl/active" / uid
    try:
        env = os.environ.copy()
        for var in (
            "AGENTCTL_SESSION_ID",
            "CLAUDE_CODE_SESSION_ID",
            "AGENTCTL_LAUNCH_DEPTH",
            "AGENTCTL_NO_PROC_SESSION_ID",
            "CODEX_THREAD_ID",
            "BASH_ENV",
        ):
            env.pop(var, None)
        script = './agentctl active "resumed via proc-tree recovery"; exit $?'
        res = subprocess.run(
            ["bash", "-c", script, "codex", "resume", uid],
            cwd=ws.tmp,
            capture_output=True,
            text=True,
            env=env,
            timeout=20,
        )
        _assert(
            res.returncode == 0, f"active failed: rc={res.returncode}\n{res.stderr}"
        )
        seen = (
            sorted(p.name for p in active.parent.glob("*"))
            if active.parent.exists()
            else []
        )
        _assert(
            active.exists(), f"entry should be keyed by recovered resume id; saw {seen}"
        )
        _assert(
            active.read_text().splitlines()[0] == "resumed via proc-tree recovery",
            f"banner should be written under the recovered id: {active.read_text()!r}",
        )
    finally:
        ws.cleanup()


def test_launch_depth_blocks_resume_ancestor_recovery():
    # The count-down launch-depth guard wins over proc-tree recovery too: a
    # depth>0 invocation (a launched job, or a recursive agentctl loop) must not
    # refresh an entry even when a `resume <id>` ancestor is present.
    ws = Workspace()
    uid = "99999999-8888-7777-6666-555555555555"
    try:
        env = os.environ.copy()
        for var in ("AGENTCTL_SESSION_ID", "CLAUDE_CODE_SESSION_ID", "BASH_ENV"):
            env.pop(var, None)
        env["AGENTCTL_LAUNCH_DEPTH"] = "1"
        script = 'true; ./agentctl active "should be refused" || true'
        subprocess.run(
            ["bash", "-c", script, "codex", "resume", uid],
            cwd=ws.tmp,
            capture_output=True,
            text=True,
            env=env,
            timeout=20,
        )
        _assert(
            not (ws.tmp / ".agentctl/active" / uid).exists(),
            "depth>0 must not author an entry even with a resume ancestor",
        )
    finally:
        ws.cleanup()


def test_others_expect_excludes_known_peers():
    # `others --expect` treats named peers as unsurprising: exit 0 means "no
    # surprising peers", so a session that spawned a known peer keeps the
    # `&& <step>` gate. --expect-count tolerates unnamed extras beyond the
    # named ids; an expected peer that is DONE/absent passes with a `# ` info
    # line on stderr, never an error.
    ws = Workspace(git=False)
    me = "11111111-1111-1111-1111-111111111111"
    peer_a = "22222222-2222-2222-2222-222222222222"
    peer_b = "33333333-3333-3333-3333-333333333333"
    try:
        active = ws.tmp / ".agentctl/active"
        active.mkdir(parents=True)
        (active / peer_a).write_text("editing fleet plugin\n")
        (active / peer_b).write_text("reviewing docs\n")

        res = ws.run("others", me)
        _assert(res.returncode == 1, f"two unexpected peers must gate: {res}")
        _assert(not (ws.tmp / ".agentctl/active" / me).exists(), "no claim on gate")

        res = ws.run("others", me, "--expect", f"{peer_a},{peer_b}")
        _assert(res.returncode == 0, f"csv expect must pass: {res.stderr}")
        payload = _json_record(res.stdout)
        _assert(payload["other_count"] == 2, payload)
        _assert(payload["has_surprises"] is False, payload)
        _assert(payload["unexpected_count"] == 0, payload)
        _assert(all(p.get("expected") for p in payload["peers"]), payload)
        _assert((active / me).exists(), "exit-0 with provided id registers caller")

        res = ws.run("others", me, "--expect", peer_a, peer_b)
        _assert(res.returncode == 0, f"multi-arg expect must pass: {res.stderr}")

        res = ws.run("others", me, "--expect", peer_a)
        _assert(res.returncode == 1, "peer_b remains surprising")

        res = ws.run("others", me, "--expect", peer_a, "--expect-count", "1")
        _assert(res.returncode == 0, "count allowance covers the unnamed peer")

        res = ws.run("others", me, "--expect-count", "1")
        _assert(res.returncode == 1, "two unnamed peers exceed count 1")

        # DONE + never-registered expected peers: pass, info lines + payload field.
        (active / peer_b).write_text("DONE reviewed docs\n")
        ghost = "44444444-4444-4444-4444-444444444444"
        res = ws.run("others", me, "--expect", peer_a, peer_b, ghost)
        _assert(res.returncode == 0, f"dropouts must not gate: {res.stderr}")
        payload = _json_record(res.stdout)
        _assert(sorted(payload["expected_absent"]) == sorted([peer_b, ghost]), payload)
        info = [
            line
            for line in res.stderr.splitlines()
            if line.startswith("# expected peer")
        ]
        _assert(len(info) == 2, res.stderr)
        _assert(any("DONE" in line for line in info), res.stderr)
    finally:
        ws.cleanup()


def test_clear_checks_peers_and_claims_paths():
    # `clear <paths>` is the once-per-edit-sequence check+claim: exit 0 claims
    # the literal paths on the caller's entry; a peer's broader claim is
    # carveable only under --carve (literal beats covering); an equal-or-more-
    # specific literal peer claim blocks even --carve. --drop releases literal
    # claims (and their claim/carve lines), leaving wildcard scope.
    ws = Workspace(git=False)
    me = "55555555-5555-5555-5555-555555555555"
    wide = "66666666-6666-6666-6666-666666666666"
    exact = "77777777-7777-7777-7777-777777777777"
    env = {"AGENTCTL_SESSION_ID": me}
    try:
        active = ws.tmp / ".agentctl/active"
        active.mkdir(parents=True)
        (active / wide).write_text("wide refactor\nscope: src/** *.md\n")
        (active / exact).write_text("fixing parser\nscope: src/parse.py\n")

        res = ws.run("clear", "docs/notes.txt", env_extra=env)
        _assert(res.returncode == 0, f"unclaimed path must clear: {res.stderr}")
        payload = _json_record(res.stdout)
        _assert(payload["verdict"] == "claimed", payload)
        _assert(payload["stale_at"] > payload["now"], payload)
        entry = (active / me).read_text()
        _assert("scope: docs/notes.txt" in entry, entry)

        res = ws.run("clear", "--no-wait", "src/util.py", env_extra=env)
        _assert(res.returncode == 1, "covering wildcard must gate without --carve")
        payload = _json_record(res.stdout)
        _assert(payload["verdict"] == "carveable", payload)
        _assert(payload["conflicts"][0]["id"] == wide, payload)
        _assert("src/util.py" not in (active / me).read_text(), "no claim on gate")

        res = ws.run("clear", "src/util.py", "--carve", "-M", "helpers", env_extra=env)
        _assert(res.returncode == 0, f"--carve claims through wildcard: {res.stderr}")
        payload = _json_record(res.stdout)
        _assert(payload["carved"] == ["src/util.py"], payload)
        entry = (active / me).read_text()
        _assert("scope: docs/notes.txt src/util.py" in entry, entry)
        _assert(f"carve: src/util.py from {wide} src/**" in entry, entry)
        _assert("helpers" in entry, entry)

        res = ws.run("clear", "--no-wait", "src/parse.py", "--carve", env_extra=env)
        _assert(res.returncode == 1, "exact peer claim must block --carve")
        _assert(_json_record(res.stdout)["verdict"] == "blocked", res.stdout)

        res = ws.run("clear", "--no-wait", "src", "--carve", env_extra=env)
        _assert(res.returncode == 1, "peer's more-specific literal blocks dir claim")
        _assert(_json_record(res.stdout)["verdict"] == "blocked", res.stdout)

        res = ws.run("clear", "docs/notes.txt", env_extra=env)
        _assert(res.returncode == 0, "re-claiming a held path is a cheap success")
        _assert(
            _json_record(res.stdout)["scope"] == ["docs/notes.txt", "src/util.py"],
            res.stdout,
        )

        res = ws.run("clear", "--drop", "src/util.py", "ghost.txt", env_extra=env)
        _assert(res.returncode == 0, "drop is idempotent")
        payload = _json_record(res.stdout)
        _assert(payload["dropped"] == ["src/util.py"], payload)
        _assert(payload["not_held"] == ["ghost.txt"], payload)
        entry = (active / me).read_text()
        _assert("src/util.py" not in entry, f"claim+carve lines dropped: {entry}")
        _assert("scope: docs/notes.txt" in entry, entry)

        res = ws.run("clear", "src/*.py", env_extra=env)
        _assert(res.returncode == 2, "wildcard request is a usage error")
    finally:
        ws.cleanup()


# ---- Runner ----------------------------------------------------------------


def _collect_tests():
    return [
        (name, fn)
        for name, fn in sorted(globals().items())
        if name.startswith("test_") and callable(fn)
    ]


def main(argv):
    verbose = "-v" in argv
    matches = []
    if "-k" in argv:
        idx = argv.index("-k")
        if idx + 1 < len(argv):
            matches.append(argv[idx + 1])

    tests = _collect_tests()
    if matches:
        tests = [(n, f) for n, f in tests if any(m in n for m in matches)]

    passed = failed = skipped = 0
    failures = []
    start_total = time.time()
    for name, fn in tests:
        t0 = time.time()
        try:
            fn()
            elapsed = time.time() - t0
            passed += 1
            if verbose:
                print(f"PASS  {name}  ({elapsed:.2f}s)")
            else:
                print(".", end="", flush=True)
        except Skip as why:
            skipped += 1
            if verbose:
                print(f"SKIP  {name}  ({why})")
            else:
                print("s", end="", flush=True)
        except Exception:
            elapsed = time.time() - t0
            failed += 1
            tb = traceback.format_exc()
            failures.append((name, tb))
            if verbose:
                print(f"FAIL  {name}  ({elapsed:.2f}s)")
                print(tb)
            else:
                print("F", end="", flush=True)
    if not verbose:
        print()

    total_elapsed = time.time() - start_total
    print()
    if failures:
        print(f"{'=' * 60}")
        print(f"{len(failures)} FAILURE(S):")
        for name, tb in failures:
            print(f"\n--- {name} ---")
            print(tb)

    skipped_note = f", {skipped} skipped" if skipped else ""
    print(f"\n{passed} passed, {failed} failed{skipped_note} in {total_elapsed:.2f}s")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
