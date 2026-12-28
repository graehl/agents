"""agentctl's Yep Anywhere session waits, against a fake v0 server only."""

from __future__ import annotations

import datetime as dt
import http.server
import json
import os
import re
import shutil
import signal
import socket
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import suppress
from pathlib import Path
from urllib.parse import unquote

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(REPO), str(REPO / "tests")]
from test_agentctl import WakeServer, Workspace

import agentctl_ya_waits as ya_waits

AUTHORIZATION = "Bearer v0-secret"
SESSION = "ya-session-1"
WAITS = f"/v0/servers/self/sessions/{SESSION}/waits"
CREATE_KEYS = {
    "waitId",
    "source",
    "label",
    "summary",
    "expectedAt",
    "expiresAt",
    "resources",
    "liveness",
    "inspect",
}
# Drops the CLI banner, so stderr holds only what a command had to say.
QUIET = {"ACLI_QUIET": "1"}
UPGRADE = "agentctl: note: " + ya_waits.UPGRADE_NOTE


class _Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.ya.handle(self, None)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        self.server.ya.handle(self, json.loads(self.rfile.read(length)))

    def log_message(self, format, *args):
        pass


class _UnixServer(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True


class FakeYa:
    """A v0 server that enforces the session-waits contract it was sent."""

    def __init__(
        self,
        *,
        unix: bool = True,
        capable: bool = True,
        session: dict | None = None,
        create_error: tuple[int, str] | None = None,
        redirect: bool = False,
        missing_route: str = "",
        hold_create: bool = False,
    ):
        self.unix = unix
        self.capable = capable
        self.session = {"id": SESSION} if session is None else session
        self.create_error = create_error
        self.redirect = redirect
        # A path suffix this server has never heard of.
        self.missing_route = missing_route
        # Admit a create, but answer it only once `release` is set.
        self.release = threading.Event()
        if not hold_create:
            self.release.set()
        self.requests: list[dict] = []
        self.waits: dict[str, dict] = {}
        self.violations: list[str] = []
        self.lock = threading.Lock()

    def __enter__(self) -> FakeYa:
        self.dir = Path(tempfile.mkdtemp(prefix="ya-fake-"))
        if self.unix:
            path = str(self.dir / "api.sock")
            self.server = _UnixServer(path, _Handler)
            # As YA does: the URL is only a syntactic origin beside a socket.
            self.env = {
                ya_waits.SOCKET_ENV: path,
                ya_waits.URL_ENV: "http://localhost",
            }
        else:
            self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
            port = self.server.server_address[1]
            self.env = {ya_waits.URL_ENV: f"http://127.0.0.1:{port}"}
        self.env[ya_waits.AUTHORIZATION_ENV] = AUTHORIZATION
        self.server.ya = self
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *_exc) -> None:
        self.release.set()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        shutil.rmtree(self.dir, ignore_errors=True)

    def handle(self, request, body) -> None:
        with self.lock:
            self.requests.append({"path": request.path, "body": body})
            if request.headers.get("Authorization") != AUTHORIZATION:
                self.violations.append("bad authorization")
            if self.redirect:
                request.send_response(307)
                request.send_header("Location", "/v0/elsewhere")
                request.send_header("Content-Length", "0")
                request.end_headers()
                return
            status, answer = self.route(request, body)
        if request.path == WAITS:
            self.release.wait(timeout=10)
        payload = json.dumps(answer).encode()
        with suppress(BrokenPipeError, ConnectionResetError):
            request.send_response(status)
            request.send_header("Content-Length", str(len(payload)))
            request.end_headers()
            request.wfile.write(payload)

    def route(self, request, body) -> tuple[int, dict]:
        def error(status: int, code: str) -> tuple[int, dict]:
            return status, {"error": {"code": code, "message": code}}

        if self.missing_route and request.path.endswith(self.missing_route):
            return error(404, "not_found")
        if request.path == "/v0/me":
            return 200, {"principal": {"kind": "superuser"}, "session": self.session}
        if request.path == "/v0/servers/self/capabilities":
            extra = {"sessionWaits": True} if self.capable else {}
            return 200, {"revision": "test", **extra}
        if body is None or not request.path.startswith(WAITS):
            return error(404, "not_found")
        if not 8 <= len(request.headers.get("Idempotency-Key", "")) <= 128:
            self.violations.append(f"bad Idempotency-Key for {request.path}")
        rest = request.path[len(WAITS) :]
        if not rest:
            if self.create_error:
                return error(*self.create_error)
            self.check_create(body)
            self.waits[body["waitId"]] = {**body, "status": "pending"}
            return 200, self.waits[body["waitId"]]
        _, encoded, verb = rest.split("/")
        wait = self.waits.get(unquote(encoded))
        if wait is None:
            return error(404, "wait_not_found")
        if wait["status"] != "pending":
            return error(409, "wait_already_resolved")
        if verb == "resolve" and (
            set(body) - {"status", "outcome"} or len(body["outcome"]) > 500
        ):
            self.violations.append(f"bad resolve: {body}")
        wait.update(body)
        return 200, wait

    def check_create(self, body: dict) -> None:
        now = dt.datetime.now(dt.timezone.utc)
        checks = {
            "keys": not set(body) - CREATE_KEYS,
            "waitId": re.fullmatch(
                r"[A-Za-z0-9][A-Za-z0-9._:@/-]{0,127}", body["waitId"]
            ),
            "source": 1 <= len(body["source"]) <= 64,
            "label": 1 <= len(body["label"]) <= 120,
            "summary": len(body["summary"]) <= 500,
            "expiresAt": now
            < parse_time(body["expiresAt"])
            <= now + dt.timedelta(days=30, seconds=1),
        }
        self.violations += [f"bad {k}: {body}" for k, ok in checks.items() if not ok]

    def paths(self) -> list[str]:
        return [request["path"] for request in self.requests]

    def only_wait(self) -> dict:
        assert self.violations == []
        assert len(self.waits) == 1, self.waits
        return next(iter(self.waits.values()))

    def settled(self, timeout: float = 5.0) -> dict:
        """The one registered wait, once it is no longer pending."""
        until(lambda: self.waits and self.only_wait()["status"] != "pending", timeout)
        return self.only_wait()


def parse_time(text: str) -> dt.datetime:
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00"))


def until(condition, timeout: float = 5.0) -> None:
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, "condition not reached"
        time.sleep(0.02)


def set_pid_visibility(ws: Workspace, visible: bool) -> None:
    """Fix what agentctl concludes about host pids, wherever the tests run."""
    (ws.tmp / "agentctl_plugins" / "aa_test_pid_visibility.py").write_text(
        "import agentctl\n\n"
        f"agentctl.process_visibility_limited = lambda: {not visible}\n"
    )


@pytest.fixture
def ws():
    workspace = Workspace()
    set_pid_visibility(workspace, True)
    yield workspace
    workspace.cleanup()


def create_fields() -> dict:
    return {
        "waitId": "w",
        "source": "test",
        "label": "test",
        "summary": "",
        **ya_waits.timing_fields(0),
    }


def register(ya_env: dict, fields: dict | None = None, **options) -> str:
    """Register a wait in this process; the session it is left claimed on."""
    claims = [""]
    ya_waits.register(ya_env, fields or {"waitId": "w"}, claims.append, **options)
    return claims[-1]


@pytest.fixture(autouse=True)
def fresh_process_state():
    ya_waits._notes_printed.clear()
    ya_waits._unreachable.clear()


def session_env(ya: FakeYa | None, wake: WakeServer | None = None) -> dict[str, str]:
    """A YA session's environment: v0 credentials, wake pair, session id."""
    env = {"AGENTCTL_SESSION_ID": "test-session", **QUIET, **(ya.env if ya else {})}
    env["AGENT_SESSION_WAKE_URL"] = wake.url if wake else "http://127.0.0.1:1/wake"
    env["AGENT_SESSION_WAKE_TOKEN"] = "wake-secret"
    return env


def start(ws: Workspace, env: dict, *args: str):
    result = ws.run("start", "--no-aim", "--launch-wait", "0", *args, env_extra=env)
    assert result.returncode == 0, result.stderr
    return result


# ---- Detached runs ---------------------------------------------------------


@pytest.mark.parametrize("unix", [True, False], ids=["unix", "loopback"])
def test_armed_run_registers_and_completes_beside_its_wake(ws, unix):
    with FakeYa(unix=unix) as ya, WakeServer() as wake:
        before = dt.datetime.now(dt.timezone.utc)
        result = start(
            ws,
            session_env(ya, wake),
            "--runtime-estimate",
            "20h",
            "--context-note",
            "evaluate   g11",
            "train",
            "--",
            "sleep",
            "0.5",
        )
        assert "note:" not in result.stderr
        state = ws.state("train")
        wait = ya.only_wait()
        until(lambda: wake.requests)
        body = wake.requests[0]["body"]
        assert "[agentctl-wake] job train finished" in body["text"]
        ws.wait_finished("train")

    # The wake settles the wait; the v0 credential may be revoked by then.
    assert body["resolvesWaitIds"] == [state["ya_wait_id"]]
    assert body["waitStatus"] == "completed"
    assert body["waitOutcome"] == body["text"][:500]
    assert not any(path.endswith("/resolve") for path in ya.paths())
    assert wait["status"] == "pending"
    assert re.fullmatch(
        rf"agentctl:train:{re.escape(state['run_id'])}:[0-9a-f]{{8}}", wait["waitId"]
    )
    assert state["ya_wait_id"] == wait["waitId"]
    assert state["ya_wait_session_id"] == SESSION
    assert (wait["source"], wait["label"]) == ("agentctl", "train-0001")
    assert wait["summary"] == "evaluate g11"
    expected = (parse_time(wait["expectedAt"]) - before).total_seconds() / 3600
    expires = (parse_time(wait["expiresAt"]) - before).total_seconds() / 3600
    assert expected == pytest.approx(20, abs=0.05)
    assert expires == pytest.approx(40, abs=0.05)
    assert wait["liveness"] == {
        "kind": "pid",
        "pid": state["pid"],
        "host": socket.gethostname(),
    }
    assert wait["inspect"] == [
        {"label": "Log", "kind": "log", "path": state["log_path"]},
        {"label": "State", "kind": "json", "path": state["state_path"]},
    ]
    recorded = Path(state["state_path"]).read_text() + result.stdout + result.stderr
    assert "v0-secret" not in recorded


def test_hidden_host_pids_are_not_reported_as_liveness(ws):
    set_pid_visibility(ws, False)
    with FakeYa() as ya:
        env = session_env(ya)
        start(ws, env, "job", "--", "sleep", "0.8")
        process = blocked_wait(ws, ya, "job", waits=2)
        process.communicate(timeout=10)
        ws.wait_finished("job")
    assert process.returncode == 0
    assert ya.violations == []
    assert not any("liveness" in wait for wait in ya.waits.values())
    assert not any(path.endswith("/update") for path in ya.paths())
    assert {wait["status"] for wait in ya.waits.values()} == {"completed"}


def test_failed_run_reports_its_last_log_line(ws):
    with FakeYa() as ya, WakeServer() as wake:
        start(ws, session_env(ya, wake), "bad", "--", "bash", "-c", "echo oops; exit 7")
        until(lambda: wake.requests)
    body = wake.requests[0]["body"]
    assert body["waitStatus"] == "failed"
    assert "returncode=7" in body["waitOutcome"] and "last=oops" in body["waitOutcome"]


def test_failed_wake_falls_back_to_resolving_the_wait(ws):
    with FakeYa() as ya, WakeServer(status=503) as wake:
        start(ws, session_env(ya, wake), "bad", "--", "bash", "-c", "exit 7")
        wait = ya.settled()
        assert len(wake.requests) == 2
    assert wait["status"] == "failed" and "returncode=7" in wait["outcome"]


def test_same_job_and_run_id_in_two_projects_get_two_waits(ws):
    other = Workspace()
    try:
        with FakeYa() as ya:
            for project in (ws, other):
                start(project, session_env(ya), "--run-id", "r1", "job", "--", "true")
            assert len(ya.waits) == 2
    finally:
        other.cleanup()


# ---- Launches that never happen --------------------------------------------


def test_unusable_log_fails_before_registering(ws):
    with FakeYa() as ya:
        env = session_env(ya)
        result = ws.run(
            "start", "--no-aim", "--log", ws.scratch, "job", "--", "true", env_extra=env
        )
        assert result.returncode != 0
        assert ya.requests == []


def test_launch_failure_settles_the_wait(ws):
    # Longer than Linux allows one exec string, so spawning the wrapper fails.
    (ws.tmp / "agentctl.env").write_text("HUGE=" + "x" * 200_000 + "\n")
    with FakeYa() as ya:
        result = ws.run(
            "start", "--no-aim", "job", "--", "true", env_extra=session_env(ya)
        )
        assert result.returncode != 0
        wait = ya.only_wait()
    assert wait["status"] == "failed"
    assert wait["outcome"] == "job job not launched: OSError"


def test_interrupt_while_registering_cancels_the_launch_and_its_wait(ws):
    with FakeYa(hold_create=True) as ya:
        process = ws.popen(
            "start", "--no-aim", "job", "--", "true", env_extra=session_env(ya)
        )
        until(lambda: ya.waits)
        process.send_signal(signal.SIGINT)
        process.communicate(timeout=10)
        wait = ya.only_wait()
    assert process.returncode == 130
    assert (wait["status"], wait["outcome"]) == (
        "cancelled",
        "job job not launched: interrupted",
    )
    assert not (ws.tmp / ".agentctl/jobs/job/current.json").exists()


def test_stop_cancels_the_wait(ws):
    with FakeYa() as ya:
        env = session_env(ya)
        start(ws, env, "long", "--", "sleep", "60")
        assert ya.only_wait()["status"] == "pending"
        assert ws.run("stop", "long", env_extra=env).returncode == 0
        wait = ya.only_wait()
    assert wait["status"] == "cancelled"
    assert "agentctl stop" in wait["outcome"]


def test_dead_wrapper_is_settled_when_next_observed(ws):
    with FakeYa() as ya:
        env = session_env(ya)
        start(ws, env, "crash", "--", "sleep", "60")
        os.killpg(ws.state("crash")["pgid"], signal.SIGKILL)
        time.sleep(0.2)
        ws.run("status", "crash", env_extra=env)
        assert ya.only_wait()["status"] == "failed"


def test_gpu_leases_become_resources(ws):
    with FakeYa() as ya:
        env = {**session_env(ya), "PATH": f"{ws.scratch}:{os.environ['PATH']}"}
        fake_smi = ws.scratch / "nvidia-smi"
        fake_smi.write_text("#!/bin/sh\nexit 1\n")
        fake_smi.chmod(0o755)
        start(ws, env, "--gpu-lease", "0:24G", "leased", "--", "true")
        assert ya.only_wait()["resources"] == ["gpu0:24G"]
        ya.settled()


def test_user_service_keeps_credentials_and_reports_its_unit(ws):
    # A `degraded` manager still runs services, so try one rather than ask.
    # Without `--wait`, as agentctl does: a PID sandbox refuses only that form.
    probe = shutil.which("systemd-run") and subprocess.run(
        ["systemd-run", "--user", "--collect", "--quiet", "true"],
        capture_output=True,
        timeout=10,
        check=False,
    )
    if not probe or probe.returncode != 0:
        pytest.skip("no working `systemd-run --user`")
    with FakeYa() as ya:
        start(ws, session_env(ya), "--user-service", "svc", "--", "sleep", "0.5")
        state = ws.state("svc")
        wait = ya.settled(timeout=10)
    assert wait["liveness"] == {
        "kind": "systemd-user-service",
        "unit": state["service_unit"],
        "pid": state["pid"],
    }
    # Resolved from inside the unit, so the credentials crossed into it.
    assert wait["status"] == "completed"


def test_unarmed_run_registers_nothing(ws):
    with FakeYa() as ya:
        env = session_env(ya)
        start(ws, env, "--no-wake", "optout", "--", "true")
        start(ws, {**env, "AGENTCTL_LAUNCH_DEPTH": "1"}, "nested", "--", "true")
        ws.wait_finished("optout")
        ws.wait_finished("nested")
        assert ya.requests == []


# ---- agentctl wait ---------------------------------------------------------


def blocked_wait(ws: Workspace, ya: FakeYa, *args: str, waits: int = 1):
    """`agentctl wait`, once the server holds `waits` waits."""
    process = ws.popen(
        "wait",
        *args,
        "--poll",
        "0.1",
        env_extra=session_env(ya),
    )
    until(lambda: len(ya.waits) >= waits)
    return process


@pytest.mark.parametrize("code,status", [(0, "completed"), (3, "failed")])
def test_wait_registers_while_blocked_then_settles(ws, code, status):
    gate = ws.scratch / "gate"
    script = f"until [ -e {gate} ]; do sleep 0.05; done; exit {code}"
    start(ws, {}, "job", "--", "bash", "-c", script)
    state = ws.state("job")
    with FakeYa() as ya:
        process = blocked_wait(ws, ya, "job")
        pending = dict(ya.only_wait())
        gate.touch()
        _, stderr = process.communicate(timeout=10)
        wait = ya.only_wait()
    assert (process.returncode, stderr) == (code, "")
    assert pending["status"] == "pending"
    assert (pending["source"], pending["label"]) == ("agentctl-wait", "wait job")
    # The bash wrapper execs Python, so the process we started is the waiter.
    assert pending["waitId"] == f"agentctl-wait:job:{process.pid}"
    assert pending["liveness"] == {
        "kind": "pid",
        "pid": process.pid,
        "host": socket.gethostname(),
    }
    assert [entry["path"] for entry in pending["inspect"]] == [
        state["log_path"],
        state["state_path"],
    ]
    assert wait["status"] == status
    assert f"returncode={code}" in wait["outcome"]


def test_wait_interrupt_and_timeout_cancel(ws):
    start(ws, {}, "slow", "--", "sleep", "60")
    try:
        with FakeYa() as ya:
            process = blocked_wait(ws, ya, "slow")
            process.send_signal(signal.SIGINT)
            process.communicate(timeout=10)
            wait = ya.only_wait()
        assert process.returncode == 130
        assert (wait["status"], wait["outcome"]) == ("cancelled", "interrupted")

        with FakeYa() as ya:
            process = blocked_wait(ws, ya, "slow", "--timeout", "0.5")
            process.communicate(timeout=10)
            wait = ya.only_wait()
        assert process.returncode == 1
        assert wait["status"] == "cancelled" and "timed out" in wait["outcome"]
    finally:
        ws.run("stop", "slow")


def test_wait_interrupted_after_admission_still_settles(ws):
    start(ws, {}, "slow", "--", "sleep", "60")
    try:
        with FakeYa(hold_create=True) as ya:
            # The server holds the wait, but its answer never arrives.
            process = blocked_wait(ws, ya, "slow")
            process.send_signal(signal.SIGINT)
            process.communicate(timeout=10)
            wait = ya.only_wait()
        assert process.returncode == 130
        assert (wait["status"], wait["outcome"]) == ("cancelled", "interrupted")
    finally:
        ws.run("stop", "slow")


def test_wait_that_never_blocks_or_runs_inside_a_job_registers_nothing(ws):
    start(ws, {}, "done", "--", "true")
    ws.wait_finished("done")
    start(ws, {}, "brief", "--", "sleep", "0.5")
    with FakeYa() as ya:
        env = session_env(ya)
        assert ws.run("wait", "done", env_extra=env).returncode == 0
        nested = {**env, "AGENTCTL_LAUNCH_DEPTH": "1"}
        res = ws.run("wait", "brief", "--poll", "0.1", env_extra=nested)
        assert res.returncode == 0
        assert ya.requests == []


# ---- Older servers, no server, broken servers ------------------------------


@pytest.mark.parametrize(
    "options",
    [{"capable": False}, {"create_error": (404, "not_found")}],
    ids=["capability-missing", "waits-404"],
)
def test_old_server_suggests_an_upgrade_and_changes_nothing(ws, options):
    with FakeYa(**options) as ya, WakeServer() as wake:
        env = session_env(ya, wake)
        started = start(ws, env, "job", "--", "sleep", "0.6")
        assert started.stderr.count(UPGRADE) == 1
        waited = ws.run("wait", "job", "--poll", "0.1", env_extra=env)
        assert waited.returncode == 0
        assert waited.stderr.strip() == UPGRADE
        until(lambda: wake.requests)
        state = ws.wait_finished("job")
    assert "ya_wait_id" not in state
    assert not any(path.endswith(("/update", "/resolve")) for path in ya.paths())
    assert "note:" not in Path(state["log_path"]).read_text()


def test_outside_ya_is_silent_and_never_connects(ws, monkeypatch, capsys):
    result = start(ws, {}, "plain", "--", "sleep", "0.4")
    assert "note:" not in result.stderr
    waited = ws.run("wait", "plain", "--poll", "0.1", env_extra=QUIET)
    assert (waited.returncode, waited.stderr) == (0, "")

    def refuse(*_args, **_kwargs):
        raise AssertionError("network call outside YA")

    monkeypatch.setattr(socket, "socket", refuse)
    monkeypatch.setattr(ya_waits, "_DeadlineSocket", refuse)
    for env in (
        {},
        {ya_waits.SOCKET_ENV: "/tmp/x.sock"},  # no credential
        {ya_waits.AUTHORIZATION_ENV: AUTHORIZATION},  # no address: never guess
        {
            ya_waits.AUTHORIZATION_ENV: AUTHORIZATION,
            ya_waits.URL_ENV: "http://example.invalid",  # not loopback
        },
    ):
        assert register(env) == ""
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize(
    "route", ["/v0/me", "/capabilities", "/waits", "/update", "/resolve"]
)
def test_each_missing_route_gives_the_one_upgrade_hint(capsys, route):
    with FakeYa(missing_route=route) as ya:
        for _ in range(2):
            if register(ya.env, create_fields()):
                ya_waits.update(ya.env, SESSION, "w", {"label": "x"})
                ya_waits.resolve(ya.env, SESSION, "w", "completed", "")
    assert capsys.readouterr().err == UPGRADE + "\n"


def test_missing_and_settled_waits_are_silent(capsys):
    with FakeYa() as ya:
        ya_waits.resolve(ya.env, SESSION, "gone", "completed", "")
        assert register(ya.env, create_fields()) == SESSION
        for _ in range(2):
            ya_waits.resolve(ya.env, SESSION, "w", "completed", "")
        assert ya.only_wait()["status"] == "completed"
    assert capsys.readouterr().err == ""


def test_unknown_error_codes_are_never_printed(capsys):
    with FakeYa(create_error=(500, AUTHORIZATION)) as ya:
        assert register(ya.env) == ""
    err = capsys.readouterr().err
    assert "session wait not registered: HTTP 500\n" in err
    assert "v0-secret" not in err


def test_unreachable_server_is_one_note_and_not_fatal(ws):
    env = {
        **session_env(None),
        ya_waits.AUTHORIZATION_ENV: AUTHORIZATION,
        ya_waits.SOCKET_ENV: str(ws.scratch / "gone.sock"),
    }
    started = start(ws, env, "job", "--", "sleep", "0.5")
    assert started.stderr.count("session wait not registered: network errno=2") == 1
    waited = ws.run("wait", "job", "--poll", "0.1", env_extra=env)
    assert waited.returncode == 0
    assert waited.stderr.count("agentctl: note:") == 1


def test_server_lost_before_finish_leaves_the_run_intact(ws):
    with FakeYa() as ya:
        start(ws, session_env(ya), "job", "--", "sleep", "0.8")
        assert ya.only_wait()["status"] == "pending"
    state = ws.wait_finished("job")
    assert state["returncode"] == 0
    assert "session wait not resolved" in Path(state["log_path"]).read_text()


def test_unbound_session_and_api_errors(capsys):
    with FakeYa(session={}) as ya:
        assert register(ya.env) == ""
        assert ya.paths() == ["/v0/me"]
    with FakeYa(create_error=(409, "identity_pending")) as ya:
        assert register(ya.env) == ""
    assert capsys.readouterr().err == ""

    # A session a current server cannot find says nothing about its version.
    with FakeYa(create_error=(404, "session_not_found")) as ya:
        assert register(ya.env) == ""
    err = capsys.readouterr().err
    assert "HTTP 404 session_not_found" in err and "upgrade" not in err


def test_redirects_are_not_followed(capsys):
    with FakeYa(redirect=True) as ya:
        assert register(ya.env) == ""
        assert ya.paths() == ["/v0/me"]
    assert "HTTP 307" in capsys.readouterr().err


def test_hung_server_costs_one_timeout_per_process(monkeypatch, capsys):
    monkeypatch.setattr(ya_waits, "TIMEOUT_SECONDS", 0.2)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        env = {
            ya_waits.AUTHORIZATION_ENV: AUTHORIZATION,
            ya_waits.URL_ENV: f"http://127.0.0.1:{listener.getsockname()[1]}",
        }
        began = time.monotonic()
        for _ in range(5):
            assert register(env) == ""
        assert time.monotonic() - began < 0.8
    assert capsys.readouterr().err.count("note:") == 1


def stream_server(chunks, pause: float):
    """A loopback server that answers one request with `chunks`, `pause` apart."""
    listener = socket.create_server(("127.0.0.1", 0))

    def serve() -> None:
        with suppress(OSError):
            connection, _ = listener.accept()
            with connection:
                connection.recv(65536)
                for chunk in chunks:
                    connection.sendall(chunk)
                    time.sleep(pause)

    threading.Thread(target=serve, daemon=True).start()
    return listener, {
        ya_waits.AUTHORIZATION_ENV: AUTHORIZATION,
        ya_waits.URL_ENV: f"http://127.0.0.1:{listener.getsockname()[1]}",
    }


CHUNKED = b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n"


@pytest.mark.parametrize(
    "chunks",
    [
        [b"HTTP/1.1 200 OK\r\n", *[b"X-Slow: 1\r\n"] * 60],
        [CHUNKED, *[b"1\r\n \r\n"] * 60],
    ],
    ids=["headers", "chunks"],
)
@pytest.mark.parametrize("limit", ["timeout", "budget"])
def test_trickled_response_cannot_outlast_the_deadline(
    monkeypatch, capsys, chunks, limit
):
    options = {"budget": 0.3} if limit == "budget" else {}
    if limit == "timeout":
        monkeypatch.setattr(ya_waits, "TIMEOUT_SECONDS", 0.3)
    listener, env = stream_server(chunks, 0.05)
    with listener:
        began = time.monotonic()
        assert register(env, **options) == ""
        assert 0.25 < time.monotonic() - began < 1.5
    assert "network TimeoutError" in capsys.readouterr().err


def test_oversized_response_is_refused(monkeypatch, capsys):
    monkeypatch.setattr(ya_waits, "MAX_RESPONSE_BYTES", 1000)
    listener, env = stream_server([CHUNKED, b"7d0\r\n" + b" " * 2000 + b"\r\n"], 0)
    with listener:
        assert register(env) == ""
    assert "HTTP 200 oversized response" in capsys.readouterr().err


# ---- Field bounds ----------------------------------------------------------


def test_field_bounds():
    long_a, long_b = (
        ya_waits.wait_id("agentctl", "j" * 200, run) for run in ("r1", "r2")
    )
    assert len(long_a) == 128 and long_a != long_b
    assert ya_waits.wait_id("agentctl", "naïve job", "r") == "agentctl:na_ve_job:r"
    # YA counts UTF-16 units, so an astral character costs two.
    assert ya_waits.one_line("😀" * 100, 120) == "😀" * 60
    assert ya_waits.one_line(" a\n\0b ", 10) == "a b"
    assert "expectedAt" not in ya_waits.timing_fields(0)
    span = parse_time(ya_waits.timing_fields(10**12)["expiresAt"]) - dt.datetime.now(
        dt.timezone.utc
    )
    assert span <= dt.timedelta(days=30)
    states = [
        {"job": str(i), "log_path": f"/log/{i}", "state_path": "rel"} for i in range(9)
    ]
    entries = ya_waits.inspect_entries(states)
    assert len(entries) == 8 and entries[0]["label"] == "Log 0"
    assert ya_waits.inspect_entries([{"log_path": "/" + "x" * 512}]) == []
