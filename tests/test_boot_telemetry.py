"""Unit tests for scripts/boot-telemetry."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "boot-telemetry"


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, ACLI_QUIET="1")
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )


def test_tool_call_only_ignores_system_prompt_and_counts_reads() -> None:
    with tempfile.TemporaryDirectory() as root:
        base = Path(root)
        repo = base / "repo"
        repo.mkdir()
        (repo / "GLOSSARY.agents.md").write_text(
            "| term | sense or governs | read |\n|---|---|---|\n"
            "| `commits` | Governs: writing commits | [commits](topics/commits.md) |\n"
            "| `unused-topic` | Governs: never used | [unused-topic](topics/unused-topic.md) |\n",
            encoding="utf-8",
        )

        # Claude fixture: system message mentions unused-topic (must be ignored),
        # tool_use reads topics/commits.md and RESEARCH.md (must be counted).
        claude_proj = base / "claude" / "proj-a"
        claude_proj.mkdir(parents=True)
        (claude_proj / "sess1.jsonl").write_text(
            json.dumps(
                {
                    "type": "system",
                    "message": {
                        "content": "boot text mentioning topics/unused-topic.md and agentctl"
                    },
                }
            )
            + "\n"
            + json.dumps(
                {
                    "type": "assistant",
                    "message": {
                        "content": [
                            {
                                "type": "tool_use",
                                "name": "Read",
                                "input": {
                                    "file_path": "/home/u/agents/topics/commits.md"
                                },
                            },
                            {
                                "type": "tool_use",
                                "name": "Bash",
                                "input": {
                                    "command": "agentctl others && cat RESEARCH.md"
                                },
                            },
                        ]
                    },
                }
            )
            + "\n",
            encoding="utf-8",
        )

        # Codex fixture: function_call reads topics/commits.md.
        codex_dir = base / "codex" / "2026" / "11" / "29"
        codex_dir.mkdir(parents=True)
        (codex_dir / "rollout-1.jsonl").write_text(
            json.dumps(
                {
                    "type": "response_item",
                    "payload": {
                        "type": "function_call",
                        "name": "exec_command",
                        "arguments": json.dumps({"cmd": "cat topics/commits.md"}),
                    },
                }
            )
            + "\n",
            encoding="utf-8",
        )

        # Agy fixture: real PLANNER_RESPONSE/tool_calls schema; thinking,
        # GENERIC tool output, and SYSTEM_MESSAGE lines must be ignored.
        agy_log = base / "agy" / "conv-1" / ".system_generated" / "logs"
        agy_log.mkdir(parents=True)
        (agy_log / "transcript.jsonl").write_text(
            json.dumps(
                {
                    "type": "SYSTEM_MESSAGE",
                    "content": "topics/unused-topic.md agentctl",
                }
            )
            + "\n"
            + json.dumps(
                {
                    "type": "GENERIC",
                    "output": "file content mentioning topics/unused-topic.md",
                }
            )
            + "\n"
            + json.dumps(
                {
                    "type": "PLANNER_RESPONSE",
                    "thinking": "thinking about topics/unused-topic.md " * 200,
                    "tool_calls": [
                        {
                            "name": "read_file",
                            "args": {
                                "Path": "/home/u/agents/AGENTS/instruction-system.md"
                            },
                        }
                    ],
                }
            )
            + "\n",
            encoding="utf-8",
        )

        res = _run(
            "--repo",
            str(repo),
            "--claude-dir",
            str(base / "claude"),
            "--codex-dir",
            str(base / "codex"),
            "--agy-dir",
            str(base / "agy"),
            "--since",
            "2020-01-01T00:00:00Z",
            "--json",
        )
        assert res.returncode == 0, res.stderr
        data = json.loads(res.stdout)
        assert data["sessions_total"] == 3
        assert data["sessions_by_harness"] == {"claude": 1, "codex": 1, "agy": 1}
        assert data["topics_used"] == 1
        assert data["topics_zero_use"] == ["unused-topic"]
        assert data["topics"] == [
            {"topic": "commits", "total": 2, "by_harness": {"claude": 1, "codex": 1}}
        ]
        assert data["supplements"]["RESEARCH.md"]["total"] == 1
        assert data["tools"]["agentctl"]["total"] == 1
        assert data["agents_slow_packets"]["instruction-system"] == 1
