"""scripts/claude-session-start-program-hook lists a repo's governing files."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

HOOK = (
    Path(__file__).resolve().parent.parent / "scripts/claude-session-start-program-hook"
)


def listed(cwd: Path, stdin: str | None = None) -> list[str]:
    text = json.dumps({"cwd": str(cwd)}) if stdin is None else stdin
    done = subprocess.run(
        [str(HOOK)], input=text, cwd=cwd, capture_output=True, text=True, check=True
    )
    return [line[2:] for line in done.stdout.splitlines() if line.startswith("- ")]


def test_lists_tracked_and_root_files_but_not_vendored(tmp_path: Path) -> None:
    assert listed(tmp_path) == []  # no repository
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    assert listed(tmp_path) == []
    for name in ("PROGRAM.md", "a/PROGRAM.md", "vendor/x/PROGRAM.md", "b/PROGRAM.md"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("x")
    tracked = ["a/PROGRAM.md", "vendor/x/PROGRAM.md"]
    subprocess.run(["git", "-C", str(tmp_path), "add", *tracked], check=True)
    assert listed(tmp_path / "a") == ["PROGRAM.md", "a/PROGRAM.md"]
    assert listed(tmp_path, "not json") == ["PROGRAM.md", "a/PROGRAM.md"]
