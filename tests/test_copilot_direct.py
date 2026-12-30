"""Unit tests for ~/agents/scripts/copilot-direct."""

from __future__ import annotations

import http.server
import importlib.machinery
import importlib.util
import json
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

import pytest

_SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "copilot-direct"


def _load_module():
    loader = importlib.machinery.SourceFileLoader("copilot_direct_mod", str(_SCRIPT))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


M = _load_module()


def test_acli_help_and_complete_and_quiet() -> None:
    # --help ends with single acli capability line and no stderr banner
    proc = subprocess.run(
        [sys.executable, str(_SCRIPT), "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert proc.stderr == ""
    nonempty = [line for line in proc.stdout.splitlines() if line.strip()]
    assert nonempty[-1] == "acli: 1 complete"
    assert nonempty[-2] != "acli: 1 complete"
    assert "exit codes:" in proc.stdout.lower()

    # --acli-complete returns subcommands
    comp = subprocess.run(
        [sys.executable, str(_SCRIPT), "--acli-complete", ""],
        capture_output=True,
        text=True,
        check=False,
    )
    assert comp.returncode == 0
    assert "benchmark" in comp.stdout and "review" in comp.stdout

    # --format toon produces JSON error envelope on stderr (not traceback)
    bad_fmt = subprocess.run(
        [sys.executable, str(_SCRIPT), "usage", "--format", "toon", "--acli-quiet"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert bad_fmt.returncode == 2
    assert "Traceback" not in bad_fmt.stderr
    env = json.loads(bad_fmt.stderr.strip().splitlines()[-1])
    assert env["ok"] is False and env["exit_code"] == 2


def test_infer_endpoint_and_request_builders() -> None:
    assert M.infer_endpoint("gpt-6.3-astra") == "responses"
    assert M.infer_endpoint("claude-opus-5.6") == "messages"
    assert M.infer_endpoint("gemini-helium") == "chat"
    assert (
        M.infer_endpoint("x", models=[{"id": "x", "endpoints": ["/v1/responses"]}])
        == "responses"
    )

    path, payload = M.build_api_request(
        model="gpt-6.3-astra",
        prompt="hello",
        system="be brief",
        effort="medium",
        endpoint="responses",
        json_schema=M.BENCH_ANNOTATE_SCHEMA,
        max_output_tokens=256,
    )
    assert path == "/v1/responses"
    assert payload["reasoning"] == {"effort": "medium"}
    assert payload["text"]["format"]["strict"] is True

    # /v1/messages rejects json_schema loudly instead of silently dropping it
    with pytest.raises(ValueError, match="json-schema"):
        M.build_api_request(
            model="claude-opus-5.6",
            prompt="hi",
            endpoint="messages",
            json_schema={"type": "object"},
        )

    # /v1/messages includes effort
    mpath, mpayload = M.build_api_request(
        model="claude-opus-5.6", prompt="hi", effort="high", endpoint="messages"
    )
    assert mpath == "/v1/messages"
    assert mpayload["output_config"] == {"effort": "high"}

    # /v1/chat/completions omits unsupported reasoning_effort
    cpath, cpayload = M.build_api_request(
        model="gpt-4.1",
        prompt="hi",
        effort="medium",
        endpoint="chat",
        supported_efforts=[],
    )
    assert cpath == "/v1/chat/completions"
    assert "reasoning_effort" not in cpayload


def test_load_schema_long_inline_json() -> None:
    long_schema = json.dumps(
        {
            "type": "object",
            "additionalProperties": False,
            "properties": {f"field_{i:02d}": {"type": "string"} for i in range(25)},
            "required": ["field_00"],
        }
    )
    assert len(long_schema) > 300
    parsed = M._load_schema(long_schema)
    assert parsed is not None and parsed["type"] == "object"


def test_url_scheme_and_quota_error_discrimination() -> None:
    with pytest.raises(ValueError, match="http/https"):
        M._http_json("file:///etc/passwd")
    # 400 echoing prompt text "quota_exceeded" is NOT a quota error
    assert (
        M._is_quota_error_body(
            400, '{"error":{"message":"invalid prompt quota_exceeded"}}'
        )
        is False
    )
    assert M._is_quota_error_body(402, '{"error":{"message":"quota_exceeded"}}') is True
    assert M._is_quota_error_body(429, '{"error":{"code":"quota_exceeded"}}') is True


def test_extract_api_response_all_shapes() -> None:
    # Empty output_text falls back to output blocks
    text, usage = M.extract_api_response(
        "responses",
        {
            "output_text": "",
            "output": [
                {
                    "type": "message",
                    "content": [{"type": "output_text", "text": "done"}],
                }
            ],
            "usage": {
                "input_tokens": 12,
                "output_tokens": 3,
                "total_tokens": 15,
                "input_tokens_details": {"cached_tokens": 4},
            },
        },
    )
    assert text == "done" and usage["cached_input_tokens"] == 4

    # List content in chat completions
    text2, _ = M.extract_api_response(
        "chat",
        {
            "choices": [
                {
                    "message": {
                        "content": [
                            {"type": "text", "text": "part1"},
                            {"type": "text", "text": "part2"},
                        ]
                    }
                }
            ]
        },
    )
    assert text2 == "part1part2"

    # Messages total_tokens computed
    text3, usage3 = M.extract_api_response(
        "messages",
        {
            "content": [{"type": "text", "text": "anth"}],
            "usage": {"input_tokens": 9, "output_tokens": 4},
        },
    )
    assert text3 == "anth" and usage3["total_tokens"] == 13


def test_mock_server_api_usage_annotate_resume_and_midbatch_402(tmp_path: Path) -> None:
    state: dict[str, Any] = {
        "has_quota": True,
        "remaining": 500,
        "fail_after_posts": None,
        "posts": 0,
        "transient_id": None,
    }
    lock = threading.Lock()

    class _MockCopilot(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path == "/usage":
                body = {
                    "login": "tester",
                    "copilot_plan": "business",
                    "token_based_billing": True,
                    "quota_reset_date_utc": "2027-01-01T00:00:00.000Z",
                    "quota_snapshots": {
                        "premium_interactions": {
                            "entitlement": 120000,
                            "credits_used": 120000 - state["remaining"],
                            "remaining": state["remaining"],
                            "percent_remaining": 1 if state["has_quota"] else 0,
                            "has_quota": state["has_quota"],
                            "overage_permitted": False,
                        }
                    },
                }
            elif self.path == "/v1/models":
                body = {
                    "data": [
                        {
                            "id": "gpt-6.3-astra",
                            "supported_endpoints": ["/responses"],
                            "capabilities": {
                                "supports": {
                                    "reasoning_effort": ["medium"],
                                    "structured_outputs": True,
                                }
                            },
                        }
                    ]
                }
            else:
                self.send_response(404)
                self.end_headers()
                return
            data = json.dumps(body).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", 0))
            raw_req = self.rfile.read(length).decode("utf-8")
            with lock:
                state["posts"] += 1
                post_n = state["posts"]
                fail_after = state["fail_after_posts"]
                has_q = state["has_quota"]
                transient = state["transient_id"]
            if not has_q or (fail_after is not None and post_n > fail_after):
                err = json.dumps(
                    {"error": {"code": "quota_exceeded", "message": "exceeded"}}
                ).encode("utf-8")
                self.send_response(402)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(err)))
                self.end_headers()
                self.wfile.write(err)
                return
            if transient and transient in raw_req:
                err = json.dumps({"error": {"message": "temporary 503"}}).encode(
                    "utf-8"
                )
                self.send_response(503)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(err)))
                self.end_headers()
                self.wfile.write(err)
                return
            resp = {
                "id": f"resp_{post_n}",
                "output": [
                    {
                        "type": "message",
                        "content": [
                            {
                                "type": "output_text",
                                "text": '{"verdict":"equivalent","reason":"same"}',
                            }
                        ],
                    }
                ],
                "usage": {"input_tokens": 20, "output_tokens": 8, "total_tokens": 28},
            }
            data = json.dumps(resp).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *_: Any) -> None:
            pass

    srv = M._ThreadingTCPServer(("127.0.0.1", 0), _MockCopilot)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"
    try:
        # 1. Usage OK + --acli-quiet produces empty stderr
        p_u = subprocess.run(
            [
                sys.executable,
                str(_SCRIPT),
                "--base-url",
                base,
                "usage",
                "--pretty",
                "--acli-quiet",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert p_u.returncode == 0 and p_u.stderr == ""
        assert json.loads(p_u.stdout)["has_quota"] is True

        # 2. Annotate with 1 transient 503 failure records ok=False and --resume retries only that item
        in_file = tmp_path / "in.jsonl"
        out_file = tmp_path / "out.jsonl"
        in_file.write_text(
            "\n".join(
                json.dumps({"id": f"i{k}", "prompt": f"item_{k}"}) for k in range(3)
            )
            + "\n",
            encoding="utf-8",
        )
        state["transient_id"] = "item_1"
        p_a1 = subprocess.run(
            [
                sys.executable,
                str(_SCRIPT),
                "--base-url",
                base,
                "annotate",
                "--input",
                str(in_file),
                "--output",
                str(out_file),
                "--json-schema",
                json.dumps(M.BENCH_ANNOTATE_SCHEMA),
                "--workers",
                "2",
                "--acli-quiet",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert p_a1.returncode == 0
        s1 = json.loads(p_a1.stdout)
        assert s1["ok"] == 2 and s1["failed"] == 1

        # Resume with transient cleared -> only 1 item processed
        state["transient_id"] = None
        p_a2 = subprocess.run(
            [
                sys.executable,
                str(_SCRIPT),
                "--base-url",
                base,
                "annotate",
                "--input",
                str(in_file),
                "--output",
                str(out_file),
                "--json-schema",
                json.dumps(M.BENCH_ANNOTATE_SCHEMA),
                "--resume",
                "--acli-quiet",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert p_a2.returncode == 0
        s2 = json.loads(p_a2.stdout)
        assert s2["skipped_resumed"] == 2 and s2["processed"] == 1 and s2["ok"] == 1

        # 3. Mid-batch 402 persists completed items, cancels rest, exits 4 with code="quota_exceeded"
        out_402 = tmp_path / "out402.jsonl"
        in_402 = tmp_path / "in402.jsonl"
        in_402.write_text(
            "\n".join(json.dumps({"id": f"q{k}", "prompt": f"q_{k}"}) for k in range(5))
            + "\n",
            encoding="utf-8",
        )
        state["posts"] = 0
        state["fail_after_posts"] = 1
        p_402 = subprocess.run(
            [
                sys.executable,
                str(_SCRIPT),
                "--base-url",
                base,
                "annotate",
                "--input",
                str(in_402),
                "--output",
                str(out_402),
                "--workers",
                "1",
                "--acli-quiet",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert p_402.returncode == 4
        err_env = json.loads(p_402.stderr.strip().splitlines()[-1])
        assert err_env["error"]["code"] == "quota_exceeded"
        saved = [
            json.loads(line)
            for line in out_402.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        assert len(saved) == 1 and saved[0]["ok"] is True

        # 4. Malformed input JSONL -> exit 3 (DATA)
        bad_in = tmp_path / "bad.jsonl"
        bad_in.write_text("{not valid json\n", encoding="utf-8")
        p_bad = subprocess.run(
            [
                sys.executable,
                str(_SCRIPT),
                "--base-url",
                base,
                "annotate",
                "--input",
                str(bad_in),
                "--acli-quiet",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert p_bad.returncode == 3

        # 5. CLI route rejects --json-schema
        p_cli_s = subprocess.run(
            [
                sys.executable,
                str(_SCRIPT),
                "call",
                "--route",
                "cli",
                "--prompt",
                "hi",
                "--json-schema",
                json.dumps(M.BENCH_ANNOTATE_SCHEMA),
                "--acli-quiet",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert p_cli_s.returncode == 2
    finally:
        srv.shutdown()
        srv.server_close()


def test_call_direct_cli_uses_stdin_positive_allowlist_and_sanitizes_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured: dict[str, Any] = {}
    fake_src_home = tmp_path / "src-copilot"
    fake_src_home.mkdir()
    (fake_src_home / "config.json").write_text('{"token":"fake"}', encoding="utf-8")

    def fake_run(cmd, **kwargs):
        captured["cmd"] = cmd
        captured["input"] = kwargs.get("input")
        captured["env"] = kwargs.get("env")
        iso_cfg = Path(kwargs["env"]["COPILOT_HOME"]) / "config.json"
        captured["iso_cfg_exists"] = iso_cfg.is_file()
        captured["iso_cfg_mode"] = (
            iso_cfg.stat().st_mode & 0o777 if iso_cfg.is_file() else None
        )
        usage_idx = cmd.index("--usage-output-file") + 1
        Path(cmd[usage_idx]).write_text(
            json.dumps(
                {
                    "totalNanoAiu": 1500000000,
                    "lastCallInputTokens": 42,
                    "lastCallOutputTokens": 7,
                }
            ),
            encoding="utf-8",
        )
        stdout = (
            json.dumps({"type": "assistant.message", "data": {"content": "LGTM"}})
            + "\n"
        )
        return subprocess.CompletedProcess(cmd, 0, stdout=stdout, stderr="")

    monkeypatch.setenv("COPILOT_HOME", str(fake_src_home))
    monkeypatch.setenv("COPILOT_PROVIDER_BASE_URL", "http://evil.invalid/v1")
    monkeypatch.setenv("COPILOT_PROVIDER_API_KEY_COMMAND", "echo stolen")
    monkeypatch.setattr(
        M.shutil,
        "which",
        lambda name: "/usr/bin/copilot" if name == "copilot" else None,
    )
    monkeypatch.setattr(M.subprocess, "run", fake_run)

    res = M.call_direct_cli(
        prompt="DIFF_BODY_SECRET",
        model="gpt-6.3-astra",
        effort="medium",
        tools=M.READ_ONLY_REVIEW_TOOLS,
        isolated_home=True,
    )
    assert res["text"] == "LGTM"
    assert res["usage"]["ai_credits"] == 1.5
    assert captured["input"] == "DIFF_BODY_SECRET"
    assert captured["iso_cfg_exists"] is True
    assert captured["iso_cfg_mode"] == 0o600
    # Prompt never appears on argv
    assert "-p" not in captured["cmd"]
    assert all("DIFF_BODY_SECRET" not in arg for arg in captured["cmd"])
    # Positive allowlist only, no --allow-all-tools, no bash
    assert "--allow-all-tools" not in captured["cmd"]
    assert "bash" not in captured["cmd"]
    assert "--allow-tool" in captured["cmd"]
    # Stray BYOK override envs stripped
    assert "COPILOT_PROVIDER_BASE_URL" not in captured["env"]
    assert "COPILOT_PROVIDER_API_KEY_COMMAND" not in captured["env"]
    # Temp isolated COPILOT_HOME cleaned up after return
    assert not Path(captured["env"]["COPILOT_HOME"]).exists()

    # Even with provider_base_url set (mock mode), caller BYOK key-command must be stripped
    M.call_direct_cli(
        prompt="P",
        model="gpt-6.3-astra",
        effort="medium",
        tools=[],
        isolated_home=True,
        provider_base_url="http://127.0.0.1:9999/v1",
    )
    assert "COPILOT_PROVIDER_API_KEY_COMMAND" not in captured["env"]
    assert captured["env"]["COPILOT_PROVIDER_BASE_URL"] == "http://127.0.0.1:9999/v1"


def test_review_range_rejects_option_injection() -> None:
    p = subprocess.run(
        [
            sys.executable,
            str(_SCRIPT),
            "review",
            "--route",
            "api",
            "--range",
            "--no-index",
            "--acli-quiet",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert p.returncode == 2
    assert "Traceback" not in p.stderr


def test_chat_empty_reasoning_effort_not_sent_on_auto_or_explicit_chat() -> None:
    """Blockers #2: empty reasoning_effort: [] in /v1/models must suppress reasoning_effort."""
    seen: list[dict[str, Any]] = []

    class _H(http.server.BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def do_GET(self) -> None:
            if self.path == "/v1/models":
                body = json.dumps(
                    {
                        "data": [
                            {
                                "id": "gpt-4.1",
                                "supported_endpoints": ["/chat/completions"],
                                "capabilities": {"supports": {"reasoning_effort": []}},
                            }
                        ]
                    }
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        def do_POST(self) -> None:
            n = int(self.headers.get("Content-Length", "0"))
            seen.append(json.loads(self.rfile.read(n).decode("utf-8")))
            body = json.dumps(
                {"choices": [{"message": {"content": "ok"}}], "usage": {}}
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _H)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        base = f"http://127.0.0.1:{port}"
        M.call_direct_api(
            prompt="hi",
            model="gpt-4.1",
            effort="medium",
            endpoint="auto",
            base_url=base,
            check_quota=False,
        )
        M.call_direct_api(
            prompt="hi",
            model="gpt-4.1",
            effort="medium",
            endpoint="chat",
            base_url=base,
            check_quota=False,
        )
        assert len(seen) == 2
        assert "reasoning_effort" not in seen[0]
        assert "reasoning_effort" not in seen[1]
    finally:
        srv.shutdown()
        srv.server_close()


def test_annotate_rejects_empty_prompt_and_preserves_resume_without_trailing_newline(
    tmp_path: Path,
) -> None:
    """Blockers #3 and #4."""
    bad_in = tmp_path / "bad.jsonl"
    bad_in.write_text('{"id": "1", "foo": "bar"}\n', encoding="utf-8")
    p_bad = subprocess.run(
        [
            sys.executable,
            str(_SCRIPT),
            "annotate",
            "--input",
            str(bad_in),
            "--no-check-quota",
            "--acli-quiet",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert p_bad.returncode == 3
    assert "prompt" in p_bad.stderr

    # Resume file without trailing newline must not fuse JSON objects
    class _H(http.server.BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def do_GET(self) -> None:
            body = json.dumps(
                {
                    "data": [
                        {
                            "id": "gpt-6.3-astra",
                            "supported_endpoints": ["/responses"],
                            "capabilities": {
                                "supports": {"reasoning_effort": ["medium"]}
                            },
                        }
                    ]
                }
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self) -> None:
            n = int(self.headers.get("Content-Length", "0"))
            _ = self.rfile.read(n)
            body = json.dumps({"output_text": "resumed-ok", "usage": {}}).encode(
                "utf-8"
            )
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _H)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        good_in = tmp_path / "in.jsonl"
        good_in.write_text(
            '{"id": "1", "prompt": "a"}\n{"id": "2", "prompt": "b"}\n',
            encoding="utf-8",
        )
        out = tmp_path / "out.jsonl"
        # Intentionally omit trailing newline
        out.write_text('{"id": "1", "ok": true, "text": "prev"}', encoding="utf-8")
        p_res = subprocess.run(
            [
                sys.executable,
                str(_SCRIPT),
                "--base-url",
                f"http://127.0.0.1:{port}",
                "annotate",
                "--input",
                str(good_in),
                "--output",
                str(out),
                "--resume",
                "--workers",
                "1",
                "--no-check-quota",
                "--acli-quiet",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert p_res.returncode == 0, p_res.stderr
        lines = [
            ln for ln in out.read_text(encoding="utf-8").splitlines() if ln.strip()
        ]
        assert len(lines) == 2
        recs = [json.loads(ln) for ln in lines]
        assert {r["id"] for r in recs} == {"1", "2"}
    finally:
        srv.shutdown()
        srv.server_close()


def test_review_flag_validation_and_dynamic_fence(tmp_path: Path) -> None:
    """Blocker #6 + dynamic backtick fence."""
    diff_f = tmp_path / "a.diff"
    diff_f.write_text("```python\nprint(1)\n```\n", encoding="utf-8")
    assert M._markdown_fence("```x```") == "````"
    assert M._markdown_fence("no fences") == "```"

    # --test-cmd without --allow-bash -> exit 2
    p1 = subprocess.run(
        [
            sys.executable,
            str(_SCRIPT),
            "review",
            "--diff",
            str(diff_f),
            "--test-cmd",
            "pytest",
            "--acli-quiet",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert p1.returncode == 2
    assert "--allow-bash" in p1.stderr

    # --no-tools with --allow-bash -> exit 2
    p2 = subprocess.run(
        [
            sys.executable,
            str(_SCRIPT),
            "review",
            "--diff",
            str(diff_f),
            "--no-tools",
            "--allow-bash",
            "--acli-quiet",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert p2.returncode == 2


def test_usage_exhausted_exit_code_and_allow_exhausted() -> None:
    class _H(http.server.BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def do_GET(self) -> None:
            body = json.dumps(
                {
                    "copilot_plan": "business",
                    "quota_reset_date_utc": "2027-01-01T00:00:00.000Z",
                    "quota_snapshots": {
                        "premium_interactions": {
                            "entitlement": 120000,
                            "remaining": 0,
                            "percent_remaining": 0,
                            "overage_permitted": False,
                        }
                    },
                }
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _H)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        p4 = subprocess.run(
            [
                sys.executable,
                str(_SCRIPT),
                "--base-url",
                f"http://127.0.0.1:{port}",
                "usage",
                "--acli-quiet",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert p4.returncode == 4
        data = json.loads(p4.stdout)
        assert data["has_quota"] is False
        assert data["remaining"] == 0

        p0 = subprocess.run(
            [
                sys.executable,
                str(_SCRIPT),
                "--base-url",
                f"http://127.0.0.1:{port}",
                "usage",
                "--allow-exhausted",
                "--acli-quiet",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert p0.returncode == 0
    finally:
        srv.shutdown()
        srv.server_close()
