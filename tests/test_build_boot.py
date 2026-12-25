#!/usr/bin/env python3
"""End-to-end tests for scripts/build-boot."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "build-boot"
BEGIN = "<!-- BEGIN generated: activity routes (scripts/build-boot) -->"
END = "<!-- END generated: activity routes -->"
REREAD_BEGIN = "<!-- BEGIN generated: mandatory rereads (scripts/build-boot) -->"
REREAD_END = "<!-- END generated: mandatory rereads -->"
GLOSSARY = (
    "| term | sense or governs | read |\n|---|---|---|\n"
    "| `writing` | Governs: drafting a document for readers | [writing](topics/writing.md) |\n"
    "| `brand-new` | Governs: doing a new thing | [brand-new](topics/brand-new.md) |\n"
    "| ambition framing | a sense row | |\n"
)


def _run(
    repo: Path, *args: str, home: Path | None = None
) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, ACLI_QUIET="1")
    if home is not None:
        env["HOME"] = str(home)
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--repo", str(repo), *args, "--json"],
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args],
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def _repo(root: Path) -> Path:
    repo = root / "agents"
    repo.mkdir()
    (repo / "AGENTS.global.md").write_text(
        f"# Global\n\n<!-- BEGIN on-compact -->\nRefresh protocol.\n"
        f"{REREAD_BEGIN}\n{REREAD_END}\n<!-- END on-compact -->\n"
        f"{BEGIN}\n{END}\n\n# Tail\n"
    )
    (repo / "AGENTS.user.md").write_text("## Personal\n\nprefers terse replies\n")
    (repo / "GLOSSARY.agents.md").write_text(GLOSSARY)
    _git(repo, "init", "-q")
    _git(repo, "add", ".")
    _git(repo, "commit", "-qm", "base")
    return repo


def test_recursive_rereads_and_on_compact_are_compiled_and_checked() -> None:
    with tempfile.TemporaryDirectory() as root:
        repo = _repo(Path(root))
        topics = repo / "topics"
        topics.mkdir()
        (topics / "leaf.md").write_text(
            "# Leaf\n<!-- reread:begin -->\nEssential leaf.\n<!-- reread:end -->\n"
            "Conditional leaf detail.\n"
        )
        (topics / "middle.md").write_text(
            "Conditionally follow [leaf](leaf.md#rules).\n[cycle](example.md)\n"
        )
        source = topics / "example.md"
        source.write_text(
            "# Example\nMandatory-reread: before revising an example\n"
            "<!-- reread:include middle.md -->\n<!-- reread:include leaf.md -->\n"
            "<!-- reread:begin -->\nEssential example.\n<!-- reread:end -->\n"
            "Conditional example detail.\n"
        )
        result = _run(repo, "build")
        assert result.returncode == 0, result.stderr
        companion = topics / "example.mandatory-reread.recursive.md"
        body = companion.read_text()
        assert "before revising an example" in body
        assert body.count("Essential leaf.") == 1
        assert "Essential example." in body and "Conditional" not in body
        assert "reread:include" not in body
        on_compact = (repo / "AGENTS.on-compact.md").read_text()
        assert "Refresh protocol." in on_compact
        assert "example.mandatory-reread.recursive.md" in on_compact
        direct = (topics / "example.mandatory-reread.md").read_text()
        assert "Essential example." in direct and "Essential leaf." not in direct
        assert "before revising an example" in on_compact
        assert "prefers terse replies" not in on_compact
        assert "Essential leaf." not in (repo / "AGENTS.boot.md").read_text()
        assert _run(repo, "build", "--check").returncode == 0
        (topics / "leaf.md").write_text(
            "<!-- reread:begin -->\nChanged leaf.\n<!-- reread:end -->\n"
        )
        assert _run(repo, "build", "--check").returncode == 3
        assert companion.read_text() == body
        assert _run(repo, "build").returncode == 0
        assert "Changed leaf." in companion.read_text()
        (repo / "AGENTS.on-compact.md").write_text("stale\n")
        assert _run(repo, "build", "--check").returncode == 3


def test_malformed_reread_fails_before_any_output_write() -> None:
    with tempfile.TemporaryDirectory() as root:
        repo = _repo(Path(root))
        topics = repo / "topics"
        topics.mkdir()
        source = topics / "example.md"
        source.write_text("<!-- reread:begin -->\nForgot to close.\n")
        original = (repo / "AGENTS.global.md").read_text()
        result = _run(repo, "build")
        # 4, not the stale code 3: rebuilding cannot fix a malformed source.
        assert result.returncode == 4, result.stderr
        assert "unclosed reread block" in result.stderr
        assert _run(repo, "build", "--check").returncode == 4
        assert not (repo / "AGENTS.boot.md").exists()
        assert (repo / "AGENTS.global.md").read_text() == original
        source.write_text("<!-- reread:include missing.md -->\n")
        assert _run(repo, "build").returncode == 4


def test_orphaned_reread_companion_is_flagged_then_removed() -> None:
    with tempfile.TemporaryDirectory() as root:
        repo = _repo(Path(root))
        topics = repo / "topics"
        topics.mkdir()
        source = topics / "example.md"
        source.write_text(
            "Mandatory-reread: before an example\n"
            "<!-- reread:begin -->\nEssential.\n<!-- reread:end -->\n"
        )
        assert _run(repo, "build").returncode == 0
        companions = sorted(topics.glob("example.mandatory-reread*.md"))
        assert len(companions) == 2
        source.write_text("No longer mandatory.\n")
        check = _run(repo, "build", "--check")
        assert check.returncode == 3
        assert sorted(json.loads(check.stdout)["orphaned_rereads"]) == [
            str(path) for path in companions
        ]
        assert all(path.exists() for path in companions)
        assert _run(repo, "build").returncode == 0
        assert not any(path.exists() for path in companions)
        assert _run(repo, "build", "--check").returncode == 0


def test_build_generates_grouped_routes_and_boot() -> None:
    with tempfile.TemporaryDirectory() as root:
        repo = _repo(Path(root))
        check = _run(repo, "build", "--check")
        assert check.returncode == 3, check.stderr
        result = _run(repo, "build")
        assert result.returncode == 0, result.stderr
        record = json.loads(result.stdout)
        assert record["unclassified_topics"] == ["brand-new"]
        text = (repo / "AGENTS.global.md").read_text()
        section = text[text.index(BEGIN) : text.index(END)]
        assert "**Documents for readers**" in section
        assert "`writing`" in section
        assert "GLOSSARY.agents.md" in section
        assert "**Other activities.**" in section
        assert "`brand-new`" in section
        assert "a sense row" not in section
        assert text.endswith("# Tail\n")
        boot = (repo / "AGENTS.boot.md").read_text()
        assert "# User policy (compiled from AGENTS.user.md)" in boot
        assert "prefers terse replies" in boot
        assert "prefers terse replies" not in text
        again = _run(repo, "build", "--check")
        assert again.returncode == 0, again.stdout


def test_harness_boots_include_only_matching_supplement_and_refresh() -> None:
    with tempfile.TemporaryDirectory() as root:
        root = Path(root)
        repo = _repo(root)
        (repo / "AGENTS.codex.md").write_text("Codex writing rules.\n")
        (repo / "AGENTS.claude.md").write_text("Claude mechanics.\n")
        assert _run(repo, "build").returncode == 0
        codex = repo / "AGENTS.boot.codex.md"
        assert "Codex writing rules." in codex.read_text()
        assert "Claude mechanics." not in codex.read_text()
        assert "Codex writing rules." not in (repo / "AGENTS.boot.md").read_text()
        home = root / "home"
        (home / ".codex").mkdir(parents=True)
        target = home / ".codex/AGENTS.md"
        target.symlink_to(repo / "AGENTS.boot.md")
        assert _run(repo, "link", home=home).returncode == 0
        assert target.resolve() == codex
        assert _run(repo, "link", "--check", home=home).returncode == 0
        (repo / "AGENTS.codex.md").write_text("Changed Codex rules.\n")
        assert _run(repo, "build", "--check").returncode == 3
        assert _run(repo, "build").returncode == 0
        assert "Changed Codex rules." in target.read_text()
        assert _run(repo, "link", "--to-global", home=home).returncode == 0
        assert target.resolve() == repo / "AGENTS.global.md"


def test_omit_block_leaves_only_the_named_harness_boot() -> None:
    with tempfile.TemporaryDirectory() as root:
        repo = _repo(Path(root))
        for name in ("claude", "codex"):
            (repo / f"AGENTS.{name}.md").write_text(f"{name} body.\n")
        user = repo / "AGENTS.user.md"
        user.write_text(
            "Peer rule.\n<!-- omit:begin claude -->\nReread rule.\n"
            "<!-- omit:end -->\nAfter.\n"
        )
        assert _run(repo, "build").returncode == 0
        claude = (repo / "AGENTS.boot.claude.md").read_text()
        assert "Peer rule.\nAfter.\n" in claude and "Reread rule." not in claude
        for name in ("AGENTS.boot.codex.md", "AGENTS.boot.md"):
            text = (repo / name).read_text()
            assert "Peer rule.\nReread rule.\nAfter.\n" in text, name
        user.write_text(
            "x\n<!-- omit:begin claud -->\nReread rule.\n<!-- omit:end -->\n"
        )
        failed = _run(repo, "build")
        assert failed.returncode == 4 and "unknown harness" in failed.stderr
        assert "AGENTS.user.md:2:" in failed.stderr, failed.stderr
        assert "Peer rule." in (repo / "AGENTS.boot.claude.md").read_text()


def test_omit_markers_in_a_read_when_supplement_are_refused() -> None:
    with tempfile.TemporaryDirectory() as root:
        repo = _repo(Path(root))
        (repo / "AGENTS.opus.md").write_text(
            "<!-- omit:begin claude -->\nx\n<!-- omit:end -->\n"
        )
        failed = _run(repo, "build")
        assert failed.returncode == 4 and "AGENTS.opus.md" in failed.stderr
        (repo / "AGENTS.opus.md").write_text(
            "Mention `<!-- omit:begin claude -->` inline; not a marker.\n"
        )
        assert _run(repo, "build").returncode == 0


def test_boots_carry_their_profile_supplements_with_conditions() -> None:
    with tempfile.TemporaryDirectory() as root:
        repo = _repo(Path(root))
        for name in (
            "claude",
            "codex",
            "grok",
            "copilot",
            "agy",
            "frontier",
            "anthropic",
            "sol",
            "astra",
            "neon",
            "ya",
            "opus",
        ):
            (repo / f"AGENTS.{name}.md").write_text(f"{name} body.\n")
        assert _run(repo, "build").returncode == 0
        claude = (repo / "AGENTS.boot.claude.md").read_text()
        assert (
            "# Harness policy (compiled from AGENTS.claude.md)\n\nclaude body."
            in claude
        )
        assert (
            "# Model policy (compiled from AGENTS.frontier.md)\n\n"
            "Applies only when the recorded model is not haiku-class.\n\nfrontier body."
        ) in claude
        assert "Applies only when `AGENT_LAUNCHER=yepanywhere`.\n\nya body." in claude
        assert "opus body." in claude
        # First-party Claude boot omits foreign-harness/foreign-model supplements.
        for excluded in (
            "AGENTS.copilot.md",
            "AGENTS.sol.md",
            "AGENTS.astra.md",
            "AGENTS.neon.md",
        ):
            assert excluded not in claude, excluded
        codex = (repo / "AGENTS.boot.codex.md").read_text()
        assert "astra body." in codex
        assert "AGENTS.sol.md" not in codex
        # Codex sessions rarely followed a read-when line for the launcher rules.
        for harness in ("codex", "grok", "copilot", "agy"):
            boot = (repo / f"AGENTS.boot.{harness}.md").read_text()
            assert (
                "Applies only when `AGENT_LAUNCHER=yepanywhere`.\n\nya body." in boot
            ), harness
        grok = (repo / "AGENTS.boot.grok.md").read_text()
        assert "frontier body." not in grok and "AGENTS.opus.md" not in grok
        shared = (repo / "AGENTS.boot.md").read_text()
        assert "anthropic body." in shared and "claude body." not in shared
        # Shared boot keeps opus as read-when.
        assert "opus body." not in shared
        assert "contains `opus` → `~/agents/AGENTS.opus.md`" in shared
        (repo / "AGENTS.frontier.md").write_text("changed frontier.\n")
        assert _run(repo, "build", "--check").returncode == 3


def test_missing_markers_fail_without_writing() -> None:
    with tempfile.TemporaryDirectory() as root:
        repo = _repo(Path(root))
        (repo / "AGENTS.global.md").write_text("# Global without markers\n")
        result = _run(repo, "build")
        assert result.returncode == 4
        assert (
            json.loads(result.stderr.splitlines()[-1])["error"]["code"] == "not_found"
        )
        assert not (repo / "AGENTS.boot.md").exists()


def test_index_mode_stages_only_the_generated_section() -> None:
    with tempfile.TemporaryDirectory() as root:
        repo = _repo(Path(root))
        assert _run(repo, "build").returncode == 0
        _git(repo, "add", "AGENTS.global.md")
        glossary = repo / "GLOSSARY.agents.md"
        glossary.write_text(GLOSSARY.replace("brand-new", "brand-newer"))
        _git(repo, "add", "GLOSSARY.agents.md")
        with (repo / "AGENTS.global.md").open("a") as stream:
            stream.write("unstaged edit\n")
        result = _run(repo, "build", "--index")
        assert result.returncode == 0, result.stderr
        staged = _git(repo, "show", ":AGENTS.global.md")
        assert "`brand-newer`" in staged
        assert "unstaged edit" not in staged
        worktree = (repo / "AGENTS.global.md").read_text()
        assert "`brand-newer`" in worktree and "unstaged edit" in worktree


def test_link_retargets_only_links_to_this_policy() -> None:
    with tempfile.TemporaryDirectory() as root:
        root = Path(root)
        repo = _repo(root)
        home = root / "home"
        (home / ".config/agents").mkdir(parents=True)
        ours = home / "ours.md"
        foreign = home / "foreign.md"
        regular = home / "regular.md"
        os.symlink(repo / "AGENTS.global.md", ours)
        os.symlink(root / "elsewhere.md", foreign)
        regular.write_text("hand-written\n")
        (home / ".config/agents/build-boot.json").write_text(
            json.dumps({"targets": [str(ours), str(foreign), str(regular)]})
        )
        early = _run(repo, "link", home=home)
        assert early.returncode == 4
        assert _run(repo, "build").returncode == 0
        assert _run(repo, "link", "--check", home=home).returncode == 3
        result = _run(repo, "link", home=home)
        assert result.returncode == 0, result.stderr
        actions = {
            Path(r["path"]).name: r["action"]
            for r in map(json.loads, result.stdout.splitlines())
        }
        assert actions == {
            "ours.md": "retarget",
            "foreign.md": "skip",
            "regular.md": "skip",
        }
        assert Path(os.readlink(ours)) == repo / "AGENTS.boot.md"
        assert Path(os.readlink(foreign)) == root / "elsewhere.md"
        assert regular.read_text() == "hand-written\n"
        undo = _run(repo, "link", "--to-global", home=home)
        assert undo.returncode == 0, undo.stderr
        assert Path(os.readlink(ours)) == repo / "AGENTS.global.md"


def test_link_refusal_changes_no_link() -> None:
    with tempfile.TemporaryDirectory() as root:
        root = Path(root)
        repo = _repo(root)
        home = root / "home"
        (home / ".config/agents").mkdir(parents=True)
        (home / ".codex").mkdir()
        ours = home / "ours.md"
        codex = home / ".codex/AGENTS.md"  # wants AGENTS.boot.codex.md, never built
        for path in (ours, codex):
            os.symlink(repo / "AGENTS.global.md", path)
        (home / ".config/agents/build-boot.json").write_text(
            json.dumps({"targets": [str(ours), str(codex)]})
        )
        assert _run(repo, "build").returncode == 0
        refused = _run(repo, "link", home=home)
        assert refused.returncode == 4, refused.stderr
        assert "AGENTS.boot.codex.md" in refused.stderr
        assert Path(os.readlink(ours)) == repo / "AGENTS.global.md"
        assert Path(os.readlink(codex)) == repo / "AGENTS.global.md"


def test_link_disables_opencode_discovery_links_covering_the_checkout() -> None:
    with tempfile.TemporaryDirectory() as root:
        root = Path(root)
        repo = _repo(root)
        (repo / "skills").mkdir()
        home = root / "home"
        (home / ".config/agents").mkdir(parents=True)
        (home / ".config/agents/build-boot.json").write_text('{"targets": []}')
        (home / ".opencode").mkdir()
        (home / ".config/opencode").mkdir()
        whole_repo = home / ".opencode/agents"
        ancestor = home / ".config/opencode/plugins"
        skills = home / ".opencode/skills"
        os.symlink(repo, whole_repo)
        os.symlink(root, ancestor)
        os.symlink(repo / "skills", skills)
        assert _run(repo, "build").returncode == 0
        check = _run(repo, "link", "--check", home=home)
        assert check.returncode == 3, check.stdout
        assert whole_repo.is_symlink() and ancestor.is_symlink()
        result = _run(repo, "link", home=home)
        assert result.returncode == 0, result.stderr
        rows = [json.loads(line) for line in result.stdout.splitlines()]
        assert {Path(r["path"]) for r in rows if r["action"] == "disable"} == {
            whole_repo,
            ancestor,
        }
        assert not whole_repo.exists() and not ancestor.exists()
        assert Path(os.readlink(home / ".opencode/agents.build-boot-disabled")) == repo
        assert Path(os.readlink(skills)) == repo / "skills"
        assert _run(repo, "link", "--check", home=home).returncode == 0


def test_agy_boot_and_empty_supplements() -> None:
    with tempfile.TemporaryDirectory() as root:
        root = Path(root)
        repo = _repo(root)
        (repo / "AGENTS.agy.md").write_text("")
        (repo / "AGENTS.neon.md").write_text("")
        (repo / "AGENTS.anthropic.md").write_text("Anthropic-only rule.\n")
        assert _run(repo, "build").returncode == 0
        agy = repo / "AGENTS.boot.agy.md"
        assert agy.is_file()
        agy_text = agy.read_text()
        assert "AGENTS.agy.md" not in agy_text
        assert "AGENTS.neon.md" not in agy_text
        assert "Anthropic-only rule." not in agy_text
        home = root / "home"
        (home / ".gemini/config").mkdir(parents=True)
        target = home / ".gemini/config/AGENTS.md"
        target.symlink_to(repo / "AGENTS.boot.md")
        assert _run(repo, "link", home=home).returncode == 0
        assert target.resolve() == agy
        (repo / "AGENTS.neon.md").write_text("Neon-specific rule.\n")
        assert _run(repo, "build", "--check").returncode == 3
        assert _run(repo, "build").returncode == 0
        assert "Neon-specific rule." in agy.read_text()
        assert "Neon-specific rule." in (repo / "AGENTS.boot.md").read_text()


def test_install_builds_links_and_adds_hook() -> None:
    with tempfile.TemporaryDirectory() as root:
        root = Path(root)
        repo = _repo(root)
        (repo / "AGENTS.claude.md").write_text("Claude supplement.\n")
        home = root / "home"
        (home / ".claude").mkdir(parents=True)
        hook = repo / ".git/hooks/pre-commit"
        assert _run(repo, "install", "--check", home=home).returncode == 3
        assert not (repo / "AGENTS.boot.md").exists() and not hook.exists()
        unlinked = _run(repo, "install", home=home)
        assert unlinked.returncode == 0, unlinked.stderr
        assert "install-agents install" in unlinked.stderr
        assert os.access(hook, os.X_OK)
        target = home / ".claude/CLAUDE.md"
        target.symlink_to(repo / "AGENTS.global.md")
        assert _run(repo, "install", "--check", home=home).returncode == 3
        result = _run(repo, "install", home=home)
        assert result.returncode == 0, result.stderr
        assert "install-agents" not in result.stderr
        assert target.resolve() == (repo / "AGENTS.boot.claude.md").resolve()
        assert _run(repo, "install", "--check", home=home).returncode == 0
        # A hook that does something else is reported, never replaced.
        hook.write_text("#!/bin/sh\nexit 0\n")
        foreign = _run(repo, "install", home=home)
        assert foreign.returncode == 0 and "foreign hook" in foreign.stderr
        assert hook.read_text() == "#!/bin/sh\nexit 0\n"


def test_segmented_boots_and_agy_plugin_links() -> None:
    with tempfile.TemporaryDirectory() as root:
        root = Path(root)
        repo = _repo(root)
        big_sections = "\n".join(
            f"## Section {i}\n\n" + ("policy detail line " * 40) + f" end-{i}.\n"
            for i in range(40)
        )
        (repo / "AGENTS.global.md").write_text(
            f"# Global\n\n<!-- BEGIN on-compact -->\nRefresh protocol.\n"
            f"{REREAD_BEGIN}\n{REREAD_END}\n<!-- END on-compact -->\n"
            f"{BEGIN}\n{END}\n\n{big_sections}\n# Tail\n"
        )
        (repo / "AGENTS.agy.md").write_text("Agy supplement.\n")
        (repo / "AGENTS.codex.md").write_text("Codex supplement.\n")
        assert _run(repo, "build").returncode == 0
        assert _run(repo, "build", "--check").returncode == 0
        primary = repo / "AGENTS.boot.agy.md"
        part2 = repo / "AGENTS.boot.agy.part-2.md"
        assert primary.is_file() and part2.is_file()
        parts = [primary] + sorted(repo.glob("AGENTS.boot.agy.part-*.md"))
        for part in parts:
            assert len(part.read_bytes()) <= 24_000, f"{part.name} exceeded the cap"
        assert str(part2) in primary.read_text()
        combined = "\n".join(p.read_text() for p in parts)
        assert "end-0." in combined and "end-39." in combined
        # Codex loads its whole global file, so its boot stays in one piece.
        codex = (repo / "AGENTS.boot.codex.md").read_text()
        assert len(codex.encode()) > 32_768 and "end-39." in codex
        assert not (repo / "AGENTS.boot.codex.part-2.md").exists()
        home = root / "home"
        (home / ".gemini/config").mkdir(parents=True)
        agy_link = home / ".gemini/config/AGENTS.md"
        agy_link.symlink_to(repo / "AGENTS.boot.agy.md")
        assert _run(repo, "link", "--check", home=home).returncode == 3
        assert _run(repo, "link", home=home).returncode == 0
        assert _run(repo, "link", "--check", home=home).returncode == 0
        plugin_dir = home / ".gemini/config/plugins/agents-boot"
        assert json.loads((plugin_dir / "plugin.json").read_text()) == {
            "name": "agents-boot"
        }
        rule2 = plugin_dir / "rules/02-boot.md"
        assert (
            rule2.is_symlink()
            and rule2.resolve() == (repo / "AGENTS.boot.agy.part-2.md").resolve()
        )
        assert rule2.read_text().startswith("---\ntrigger: always_on\n---\n")
        # Shrinking the boot removes orphan parts and prunes plugin rule symlinks.
        (repo / "AGENTS.global.md").write_text(
            f"# Global\n\n<!-- BEGIN on-compact -->\nRefresh protocol.\n"
            f"{REREAD_BEGIN}\n{REREAD_END}\n<!-- END on-compact -->\n"
            f"{BEGIN}\n{END}\n\n# Tail\n"
        )
        assert _run(repo, "build", "--check").returncode == 3
        assert _run(repo, "build").returncode == 0
        assert not (repo / "AGENTS.boot.agy.part-2.md").exists()
        assert _run(repo, "link", "--check", home=home).returncode == 3
        assert _run(repo, "link", home=home).returncode == 0
        assert not rule2.exists() and not rule2.is_symlink()


def test_harness_reread_config() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        repo = _repo(root)
        (repo / "AGENTS.agy.md").write_text("agy rules\n")
        (repo / "AGENTS.claude.md").write_text("claude rules\n")
        (repo / "AGENTS.codex.md").write_text("codex rules\n")
        assert _run(repo, "build", home=root).returncode == 0
        codex = repo / "AGENTS.boot.codex.md"
        codex_boot = codex.read_text()
        assert "**Suggested reread registry**" in codex_boot
        summary = "difficult to reconstruct from ordinary judgment"
        credit = "explicit summary record of a completed read"
        assert summary in codex_boot and credit in codex_boot
        assert "Refresh protocol." not in codex_boot
        agy_boot = (repo / "AGENTS.boot.agy.md").read_text()
        assert summary in agy_boot and credit not in agy_boot
        claude_boot = (repo / "AGENTS.boot.claude.md").read_text()
        assert "suggested, not mandatory" in agy_boot
        assert "**Suggested reread registry**" in agy_boot
        assert "suggested, not mandatory" not in claude_boot
        assert "**Suggested reread registry**" not in claude_boot
        config = root / ".config/agents/build-boot.json"
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(
            '{"harnesses":{"codex":{"mandatory_reread":"mandatory"},'
            '"claude":{"mandatory_reread":"suggested"}}}'
        )
        assert _run(repo, "build", home=root).returncode == 0
        assert "Refresh protocol." in codex.read_text()
        assert summary not in codex.read_text()
        overridden = (repo / "AGENTS.boot.claude.md").read_text()
        assert summary in overridden and credit not in overridden


if __name__ == "__main__":
    tests = [
        value for name, value in sorted(globals().items()) if name.startswith("test_")
    ]
    for test in tests:
        test()
    print(f"ok: {len(tests)} tests")
