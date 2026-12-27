"""Leave a Codex request holding little beyond the caller's instructions and prompt.

Codex adds tool definitions and its own agent instructions to every request, about
8,500 tokens for gpt-6-luna with Codex 0.180. The feature switches alone do not
remove them, because Codex's model list can require a tool mode for a model. So this
also gives Codex its own model list back with the tools and agent text taken out.
"""

from __future__ import annotations

import functools
import json
import os
import subprocess
import tempfile
from hashlib import sha256
from pathlib import Path
from typing import Any

INSTRUCTIONS = "Follow the instructions in the message exactly and answer only in the form it asks for."

# `view_image` stays on, at about 130 tokens: given no tool at all, Codex 0.180 sends the
# base instructions twice, which would double a long annotation prompt.
DISABLED_FEATURES = (
    "apps",
    "browser_use",
    "code_mode",
    "code_mode_host",
    "code_mode_only",
    "code_mode_prewarm",
    "computer_use",
    "defer_async_user_messaging",
    "goals",
    "image_generation",
    "memories",
    "multi_agent",
    "plugins",
    "remote_plugin",
    "shell_tool",
    "skill_search",
    "sleep_tool",
    "tool_suggest",
    "unified_exec",
)

SETTINGS: dict[str, Any] = {
    "web_search": "disabled",
    "project_doc_max_bytes": 0,
    "include_permissions_instructions": False,
    "include_environment_context": False,
    "memories.use_memories": False,
    "memories.generate_memories": False,
    "skills.include_instructions": False,
    "skills.bundled.enabled": False,
    "agents.enabled": False,
    "tools.experimental_request_user_input.enabled": False,
}

# Applied to every entry of Codex's model list.
PLAIN_MODEL: dict[str, Any] = {
    "tool_mode": "direct",
    "shell_type": "disabled",
    "apply_patch_tool_type": None,
    "supports_search_tool": False,
    "experimental_supported_tools": [],
    "input_modalities": ["text"],
    "default_service_tier": None,
    "model_messages": None,
    "base_instructions": INSTRUCTIONS,
}


def settings_files(command: str) -> dict[str, str]:
    """File name -> text of what the installed Codex reads through `bare_args`."""
    with tempfile.TemporaryDirectory() as empty:
        listed = subprocess.run(
            [command, "debug", "models", "--bundled"],
            env={**os.environ, "CODEX_HOME": empty},
            check=True,
            capture_output=True,
            text=True,
            timeout=60,
        ).stdout
    models = [model | PLAIN_MODEL for model in json.loads(listed)["models"]]
    return {
        "models.json": json.dumps({"models": models}, indent=1),
        "instructions.txt": INSTRUCTIONS,
    }


@functools.cache
def settings_folder(command: str) -> Path:
    """The files saved for `codex exec`, in a folder named after their content."""
    files = settings_files(command)
    name = sha256(json.dumps(files).encode()).hexdigest()[:16]
    folder = Path.home() / ".cache/document-annotation" / f"codex-{name}"
    folder.mkdir(parents=True, exist_ok=True)
    for file, text in files.items():
        if (
            not (folder / file).exists()
            or (folder / file).read_text(encoding="utf-8") != text
        ):
            with tempfile.NamedTemporaryFile(
                "w", dir=folder, delete=False, encoding="utf-8"
            ) as stream:
                stream.write(text)
            os.replace(stream.name, folder / file)
    return folder


def _options(folder: Path) -> dict[str, Any]:
    return {
        "model_catalog_json": str(folder / "models.json"),
        "model_instructions_file": str(folder / "instructions.txt"),
        **SETTINGS,
    }


def _toml(value: Any) -> str:
    """A JSON value is also TOML, except that TOML has no surrogate pairs."""
    return json.dumps(value, ensure_ascii=False)


def bare_args(folder: Path) -> list[str]:
    """`codex exec` or `codex app-server` options; `folder` holds `settings_files`."""
    result = []
    for key, value in _options(folder).items():
        result += ["--config", f"{key}={_toml(value)}"]
    for feature in DISABLED_FEATURES:
        result += ["--disable", feature]
    return result


def config_toml(folder: Path) -> str:
    """The same options as a Codex configuration file."""
    lines = [
        'approval_policy = "never"',
        'sandbox_mode = "read-only"',
        'model_provider = "openai"',
        *(f"{key} = {_toml(value)}" for key, value in _options(folder).items()),
        *(f"features.{name} = false" for name in DISABLED_FEATURES),
    ]
    return "\n".join(lines) + "\n"
