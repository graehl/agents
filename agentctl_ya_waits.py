"""Yep Anywhere HTTP API v0 session waits: show a YA session what it awaits.

Contract: `~/ya/topics/http-api-v0.md` § Session waits, revision 2026-12-28.1.
Everything here is best effort. No connection in the environment means no
network call and no output; any failure becomes at most one stderr note per
process and never changes the calling command's result.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import http.client
import ipaddress
import json
import math
import re
import socket
import sys
import time
import uuid
from collections.abc import Callable, Mapping
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote, urlsplit

AUTHORIZATION_ENV = "AGENT_YA_V0_AUTHORIZATION"
SOCKET_ENV = "AGENT_YA_V0_SOCKET"
URL_ENV = "AGENT_YA_V0_URL"

TIMEOUT_SECONDS = 2.5
MAX_RESPONSE_BYTES = 1024 * 1024
# A server without a route answers one of these. A current server also answers
# 404 for a missing entity, which its error code tells apart.
UNSUPPORTED_STATUSES = frozenset({404, 405, 501})
ENTITY_CODES = frozenset(
    {"session_not_found", "wait_already_resolved", "wait_not_found"}
)
# The only server-supplied text a note may repeat: any other code could echo the
# credential back.
KNOWN_CODES = ENTITY_CODES | {
    "catalog_not_ready",
    "command_capacity",
    "controller_unavailable",
    "forbidden",
    "identity_pending",
    "invalid_request",
    "request_id_conflict",
    "unauthorized",
    "wait_limit_reached",
}
# Expected when a wait was never bound or something else settled it first.
QUIET_CODES = frozenset({"identity_pending", "wait_already_resolved", "wait_not_found"})
UPGRADE_NOTE = (
    "Yep Anywhere server lacks HTTP API v0 session waits (revision "
    "2026-12-28.1); upgrade Yep Anywhere to show pending waits in the UI."
)

MAX_WAIT_ID_CHARS = 128
MAX_LABEL_CHARS = 120
MAX_TEXT_CHARS = 500
MAX_RESOURCES = 16
MAX_RESOURCE_CHARS = 64
MAX_INSPECT = 8
MAX_INSPECT_LABEL_CHARS = 64
MAX_INSPECT_PATH_CHARS = 512
DAY_SECONDS = 24 * 60 * 60
MAX_EXPIRY_SECONDS = 30 * DAY_SECONDS

_notes_printed: set[str] = set()
# Endpoints that failed to answer; one timeout is enough for one command.
_unreachable: set[str] = set()


# ---- Field builders --------------------------------------------------------


def one_line(value: object, max_chars: int) -> str:
    """Collapse to one line within `max_chars`, counted as the server counts:
    in UTF-16 units."""
    text = " ".join(str(value).replace("\0", "").split())
    units = text.encode("utf-16-le", "replace")[: 2 * max_chars]
    return units.decode("utf-16-le", "ignore").rstrip()


def wait_id(*parts: object) -> str:
    """Join parts into a valid id; an over-long one keeps a digest of the whole."""
    raw = ":".join(str(part) for part in parts)
    clean = re.sub(r"[^A-Za-z0-9._:@/-]+", "_", raw)
    if len(clean) <= MAX_WAIT_ID_CHARS:
        return clean
    digest = hashlib.sha256(raw.encode("utf-8", "replace")).hexdigest()[:12]
    return f"{clean[: MAX_WAIT_ID_CHARS - len(digest) - 1]}-{digest}"


def timing_fields(expected_seconds: float) -> dict[str, str]:
    """`expectedAt` when there is an estimate, and an `expiresAt` well past it."""
    now = dt.datetime.now(dt.timezone.utc)

    def after(seconds: float) -> str:
        return (now + dt.timedelta(seconds=seconds)).strftime("%Y-%m-%dT%H:%M:%SZ")

    expiry = min(MAX_EXPIRY_SECONDS, max(DAY_SECONDS, 2 * expected_seconds))
    fields = {"expiresAt": after(expiry)}
    if 0 < expected_seconds <= MAX_EXPIRY_SECONDS:
        fields["expectedAt"] = after(expected_seconds)
    return fields


def pid_liveness(pid: int) -> dict:
    return {
        "kind": "pid",
        "pid": pid,
        "host": one_line(socket.gethostname(), 128),
    }


def inspect_entries(states: list[dict]) -> list[dict]:
    """Log and State links for each run, naming the job when there are several."""
    entries = []
    for state in states:
        suffix = f" {state.get('job', '')}" if len(states) > 1 else ""
        for label, kind, key in (
            ("Log", "log", "log_path"),
            ("State", "json", "state_path"),
        ):
            path = str(state.get(key) or "")
            if (
                Path(path).is_absolute()
                and path.isprintable()
                and len(path.encode("utf-16-le")) <= 2 * MAX_INSPECT_PATH_CHARS
            ):
                entries.append(
                    {
                        "label": one_line(label + suffix, MAX_INSPECT_LABEL_CHARS),
                        "kind": kind,
                        "path": path,
                    }
                )
    return entries[:MAX_INSPECT]


# ---- Transport -------------------------------------------------------------


class YaApiError(Exception):
    """The server answered with something other than success."""

    def __init__(self, status: int, detail: str):
        super().__init__(f"HTTP {status} {detail}".rstrip())
        self.code = detail


class SessionWaitsUnsupported(Exception):
    """The server predates session waits."""


class _DeadlineSocket(socket.socket):
    """A socket whose operations share one deadline, so a peer that trickles
    headers or chunks cannot renew its timeout with every byte."""

    def __init__(self, family: int, deadline: float):
        super().__init__(family, socket.SOCK_STREAM)
        self._deadline = deadline

    def _arm(self) -> None:
        remaining = self._deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("request deadline passed")
        self.settimeout(remaining)

    def connect(self, address) -> None:
        self._arm()
        super().connect(address)

    def sendall(self, *args) -> None:
        self._arm()
        super().sendall(*args)

    def recv_into(self, *args) -> int:
        self._arm()
        return super().recv_into(*args)


class _DeadlineConnection(http.client.HTTPConnection):
    def __init__(self, host: str, socket_path: str, deadline: float):
        super().__init__(host)
        self._socket_path = socket_path
        self._deadline = deadline

    def connect(self) -> None:
        if self._socket_path:
            candidates = [(socket.AF_UNIX, self._socket_path)]
        else:
            candidates = [
                (family, address)
                for family, _, _, _, address in socket.getaddrinfo(
                    self.host, self.port, type=socket.SOCK_STREAM
                )
            ]
        failure = OSError("no address")
        for family, address in candidates:
            sock = _DeadlineSocket(family, self._deadline)
            try:
                sock.connect(address)
            except OSError as error:
                sock.close()
                failure = error
            else:
                self.sock = sock
                return
        raise failure


def _is_loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


@dataclass(frozen=True)
class YaConnection:
    """The launch-scoped connection YA published; never guessed or completed."""

    authorization: str
    socket_path: str
    host: str
    base_path: str

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> YaConnection | None:
        authorization = env.get(AUTHORIZATION_ENV, "").strip()
        socket_path = env.get(SOCKET_ENV, "").strip()
        url = env.get(URL_ENV, "").strip()
        if not authorization or not (socket_path or url):
            return None
        try:
            parts = urlsplit(url)
            hostname = parts.hostname or ""
        except ValueError:
            return None
        # The credential goes over the socket or loopback, never a network.
        if not socket_path and not (parts.scheme == "http" and _is_loopback(hostname)):
            return None
        return cls(
            authorization=authorization,
            socket_path=socket_path,
            host=parts.netloc or "localhost",
            base_path=parts.path.rstrip("/"),
        )

    @property
    def endpoint(self) -> str:
        return self.socket_path or self.host

    def request(
        self,
        method: str,
        path: str,
        body: dict | None = None,
        *,
        give_up_at: float = math.inf,
    ) -> dict:
        """One request, answered in full within `TIMEOUT_SECONDS` and before the
        monotonic time `give_up_at`.

        A redirect is an error, so the credential stays here.
        """
        headers = {"Authorization": self.authorization, "Connection": "close"}
        payload = None
        if body is not None:
            payload = json.dumps(body, separators=(",", ":")).encode()
            headers["Content-Type"] = "application/json"
            headers["Idempotency-Key"] = str(uuid.uuid4())
        deadline = min(give_up_at, time.monotonic() + TIMEOUT_SECONDS)
        with closing(
            _DeadlineConnection(self.host, self.socket_path, deadline)
        ) as connection:
            connection.request(method, self.base_path + path, payload, headers)
            with connection.getresponse() as response:
                status = response.status
                raw = response.read(MAX_RESPONSE_BYTES + 1)
        if len(raw) > MAX_RESPONSE_BYTES:
            raise YaApiError(status, "oversized response")
        try:
            answer = json.loads(raw)
        except ValueError:
            answer = None
        if not 200 <= status < 300:
            code = _error_code(answer)
            if status in UNSUPPORTED_STATUSES and code not in ENTITY_CODES:
                raise SessionWaitsUnsupported
            raise YaApiError(status, code)
        if not isinstance(answer, dict):
            raise YaApiError(status, "unreadable response")
        return answer


def _error_code(answer: object) -> str:
    """The answer's error code when it is one we know, else ""."""
    error = answer.get("error") if isinstance(answer, dict) else None
    code = error.get("code") if isinstance(error, dict) else error
    return code if isinstance(code, str) and code in KNOWN_CODES else ""


# ---- Session waits ---------------------------------------------------------


def _note(message: str) -> None:
    if message not in _notes_printed:
        _notes_printed.add(message)
        print(f"agentctl: note: {message}", file=sys.stderr, flush=True)


def _attempt(
    env: Mapping[str, str], action: str, call: Callable[[YaConnection], None]
) -> None:
    """Run one wait operation, turning every failure into at most one note."""
    connection = YaConnection.from_env(env)
    if connection is None or connection.endpoint in _unreachable:
        return
    try:
        call(connection)
    except SessionWaitsUnsupported:
        _note(UPGRADE_NOTE)
    except YaApiError as error:
        if error.code not in QUIET_CODES:
            _note(f"Yep Anywhere session wait not {action}: {error}")
    except (OSError, http.client.HTTPException, ValueError) as error:
        _unreachable.add(connection.endpoint)
        errno = getattr(error, "errno", None)
        detail = f"errno={errno}" if errno is not None else type(error).__name__
        _note(f"Yep Anywhere session wait not {action}: network {detail}")


def _waits_path(session_id: str) -> str:
    return f"/v0/servers/self/sessions/{quote(session_id, safe='')}/waits"


def register(
    env: Mapping[str, str],
    fields: dict,
    claim: Callable[[str], None],
    *,
    budget: float = math.inf,
) -> None:
    """Create a pending wait on the caller's own session, within `budget` seconds.

    `claim(session_id)` runs just before the create request, since the server may
    hold the wait even if the reply is lost or an interrupt arrives first.
    `claim("")` withdraws it when the server refuses.
    """
    give_up_at = time.monotonic() + budget

    def create(connection: YaConnection) -> None:
        me = connection.request("GET", "/v0/me", give_up_at=give_up_at)
        session = me.get("session")
        session_id = session.get("id") if isinstance(session, dict) else None
        if not isinstance(session_id, str) or not session_id:
            return
        capabilities = connection.request(
            "GET", "/v0/servers/self/capabilities", give_up_at=give_up_at
        )
        if capabilities.get("sessionWaits") is not True:
            raise SessionWaitsUnsupported
        claim(session_id)
        try:
            connection.request(
                "POST", _waits_path(session_id), fields, give_up_at=give_up_at
            )
        except (SessionWaitsUnsupported, YaApiError):
            claim("")
            raise

    _attempt(env, "registered", create)


def update(
    env: Mapping[str, str], session_id: str, registered_id: str, fields: dict
) -> None:
    path = f"{_waits_path(session_id)}/{quote(registered_id, safe='')}/update"
    _attempt(env, "updated", lambda ya: ya.request("POST", path, fields))


def resolve(
    env: Mapping[str, str],
    session_id: str,
    registered_id: str,
    status: str,
    outcome: str,
) -> None:
    path = f"{_waits_path(session_id)}/{quote(registered_id, safe='')}/resolve"
    body = {"status": status, "outcome": one_line(outcome, MAX_TEXT_CHARS)}
    _attempt(env, "resolved", lambda ya: ya.request("POST", path, body))


class BlockingWait:
    """A wait held by this process: registered once it blocks, settled on exit."""

    def __init__(self, env: Mapping[str, str]):
        self._env = env
        self._begun = False
        self._session_id = ""
        self._wait_id = ""
        self._status = "cancelled"
        self._outcome = ""

    def __enter__(self) -> BlockingWait:
        return self

    def _claim(self, session_id: str) -> None:
        self._session_id = session_id

    def begin(self, fields: Callable[[], dict], *, budget: float = math.inf) -> None:
        """Register before the first sleep, within `budget` seconds; later calls
        do nothing."""
        if self._begun:
            return
        self._begun = True
        if YaConnection.from_env(self._env) is None:
            return
        body = fields()
        self._wait_id = body["waitId"]
        register(self._env, body, self._claim, budget=budget)

    def settle(self, status: str, outcome: str) -> None:
        self._status = status
        self._outcome = outcome

    def __exit__(self, exc_type, exc, traceback) -> None:
        if not self._session_id:
            return
        if exc_type is not None:
            self._status = "cancelled"
            self._outcome = (
                "interrupted"
                if exc_type is KeyboardInterrupt
                else f"{exc_type.__name__}: {exc}"
            )
        resolve(self._env, self._session_id, self._wait_id, self._status, self._outcome)
