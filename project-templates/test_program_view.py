"""The program-view base's dashboards, generated from a scratch Git repository."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parent / "bases/program-view/files/program_view.py"
spec = importlib.util.spec_from_file_location("program_view", SOURCE)
program_view = importlib.util.module_from_spec(spec)
spec.loader.exec_module(program_view)


class ProgramViewTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="program-view-test-")
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name) / "demo"
        files = {
            "README.md": "# Demo\n",
            "AGENTS.local.md": "private\n",
            "notes.md": "# Notes\n",
            "topics/alpha.md": "# Alpha\n",
            "topics/alpha.evidence.md": "ledger\n",
            "gaps/README.md": "# Gaps\n",
            "gaps/broken-thing.md": "gap\n",
            "gaps/sketches/future.md": "sketch\n",
            "research/PROGRAM.md": "# Program Research\n\nPublication-directed evidence.\n",
            "research/ROOT.md": "# Research ROOT\n\n## Current main focus (2026-10-15): speech\n",
            "research/thread.md": "# A thread\n",
            "research/mt/PROGRAM.md": "# Machine translation\n\nTranslation [quality](x.md) per `parameter`.\n",
            "research/mt/GLOSSARY.md": "| term | definition |\n",
            "research/mt/design.md": "# Design\n",
            "research/mt/design.log.md": "log\n",
            "research/mt/progress-2026-07-20.md": "# July\n",
            "research/mt/progress-2026-06-01.md": "# June\n",
            "research/mt/demo-handout.md": "# Demo handout\n",
            "research/mt/advisor/demo-handout-review.md": "# Review\n",
            "research/mt/paper-proposals.md": "# Proposals\n",
            "research/mt/papers/early.md": "# Outline\n\nResult: `TBD`\n",
            "research/mt/papers/README.md": "# About these papers\n",
            "research/mt/papers/big/index.qmd": '---\ntitle: "Big paper"\n---\n',
            "research/mt/papers/big/CHANGELOG.md": "# Log\n\n## 2026-10-15: draft 1\n",
            "research/mt/papers/big/sections/_10-intro.qmd": "`TBD` and `TBD`\n",
            "research/mt/surveys/field/survey.md": "# Survey\n",
            "research/mt/surveys/field/related-work/papers.yaml": "papers:\n- key: a\n- key: b\n",
        }
        for rel, text in files.items():
            path = self.repo / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        # Handoffs are private: present on disk, ignored by Git.
        (self.repo / "research/mt/handoffs").mkdir()
        (self.repo / "research/mt/handoffs/current.md").write_text(
            "# Handoff\n", encoding="utf-8"
        )
        (self.repo / ".gitignore").write_text("handoffs/\n", encoding="utf-8")
        self.git("init", "-q")
        self.git("add", ".")
        self.git(
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@t",
            "commit",
            "-q",
            "-m",
            "seed\n\nContributing-model: test-1",
        )

    def git(self, *args: str) -> None:
        subprocess.run(
            ["git", "-C", str(self.repo), *args], check=True, capture_output=True
        )

    def records(self) -> dict[str, dict]:
        dashboard = program_view.Dashboard(program_view.Project(self.repo))
        return {p.rel: dashboard.program_record(p) for p in dashboard.programs}

    def test_root_is_an_implicit_program_and_children_nest(self) -> None:
        records = self.records()
        self.assertEqual(sorted(records), ["", "research", "research/mt"])
        self.assertFalse(records[""]["program"].declared)
        self.assertEqual(records["research/mt"]["program"].name, "Machine translation")
        self.assertEqual(
            records["research/mt"]["program"].description,
            "Translation quality per parameter.",
        )

    def test_each_program_owns_what_the_conventions_place_in_it(self) -> None:
        records = self.records()
        mt = records["research/mt"]
        self.assertEqual(
            set(mt["handouts"]),
            {
                "research/mt/progress-2026-07-20.md",
                "research/mt/progress-2026-06-01.md",
                "research/mt/demo-handout.md",
            },
        )
        # A dated name sorts by its own date, not its last commit.
        handouts = mt["handouts"]
        self.assertLess(
            handouts.index("research/mt/progress-2026-07-20.md"),
            handouts.index("research/mt/progress-2026-06-01.md"),
        )
        self.assertEqual(
            mt["dates"]["research/mt/progress-2026-06-01.md"], "2026-06-01"
        )
        self.assertEqual(mt["documents"], ["research/mt/design.md"])
        self.assertEqual(
            [(p["title"], p["outline"], p["tbd"]) for p in mt["papers"]],
            [("Outline", True, 1), ("Big paper", False, 2)],
        )
        (self.repo / "research/mt/papers/big.md").write_text("# Left behind\n")
        left = self.records()["research/mt"]["papers"]
        self.assertEqual(
            [p["subtitle"] for p in left if p["outline"]],
            ["outline; also built as a project below", "outline"],
        )
        self.assertEqual([s["entries"] for s in mt["surveys"]], [2])
        self.assertEqual([h.name for h in mt["handoffs"]], ["current.md"])
        self.assertIsNotNone(mt["glossary"])
        self.assertIsNotNone(mt["proposals"])
        root = records[""]
        self.assertEqual(root["documents"], ["notes.md"])
        self.assertEqual(root["counts"], (1, 1, 1))
        self.assertEqual(records["research"]["documents"], ["research/thread.md"])
        self.assertEqual(records["research"]["focus"], "(2026-10-15): speech")

    def test_undeclared_research_dir_belongs_to_the_root(self) -> None:
        self.git("rm", "-q", "research/PROGRAM.md")
        records = self.records()
        self.assertEqual(sorted(records), ["", "research/mt"])
        root = records[""]
        self.assertEqual(set(root["documents"]), {"notes.md", "research/thread.md"})
        self.assertEqual(root["focus"], "(2026-10-15): speech")

    def test_special_character_paths_keep_their_identity(self) -> None:
        odd = 'research/mt/dé "quoted".md'
        (self.repo / odd).write_text("# Odd\n", encoding="utf-8")
        self.git("add", ".")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "odd")
        self.git("mv", "research/thread.md", "research/re named.md")
        (self.repo / odd).write_text("# Odd, edited\n", encoding="utf-8")
        project = program_view.Project(self.repo)
        self.assertIn(odd, project.files)
        self.assertEqual(
            sorted(project.changed),
            ['research/mt/dé "quoted".md', "research/re named.md"],
        )
        self.assertEqual(project.dirty("research/mt"), 1)
        self.assertRegex(project.commit_dates()[odd], r"^\d{4}-\d\d-\d\dT")

    def test_root_pointer_names_a_handoff(self) -> None:
        (self.repo / "research/mt/ROOT.handoff").write_text(
            "handoffs/current.md\n", encoding="utf-8"
        )
        mt = self.records()["research/mt"]
        self.assertEqual(
            mt["pointer"], (self.repo / "research/mt/handoffs/current.md").resolve()
        )
        (self.repo / "research/mt/ROOT.handoff").write_text(
            "../../../outside.md\n", encoding="utf-8"
        )
        self.assertIsNone(self.records()["research/mt"]["pointer"])

    def test_activity_is_separate_from_document_date_and_previews_are_escaped(
        self,
    ) -> None:
        rel = "research/mt/progress-2026-06-01.md"
        (self.repo / rel).write_text(
            '# June\n\n<script>alert("preview")</script>\n', encoding="utf-8"
        )
        dashboard = program_view.Dashboard(program_view.Project(self.repo))
        record = dashboard.program_record(
            next(p for p in dashboard.programs if p.rel == "research/mt")
        )
        self.assertEqual(record["dates"][rel], "2026-06-01")
        self.assertEqual(dashboard.activity(rel), (self.repo / rel).stat().st_mtime)
        dashboard.index_page()
        index = dashboard.pages[self.repo / "index.html"]
        self.assertIn("&lt;script&gt;alert(&quot;preview&quot;)&lt;/script&gt;", index)
        self.assertNotIn('<script>alert("preview")</script>', index)

    def test_all_documents_remain_in_expandable_searchable_output(self) -> None:
        for i in range(24):
            (self.repo / f"research/mt/extra-{i}.md").write_text(
                f"# Extra {i}\n", encoding="utf-8"
            )
        index = program_view.pages(self.repo)["index.html"]
        for i in range(24):
            self.assertIn(f'data-path="research/mt/extra-{i}.md"', index)
        self.assertIn('data-kind="Handoffs"', index)

    def test_page_script_folds_long_lists_and_old_sessions(self) -> None:
        # The folds exist only in the browser, so this needs one.
        # The one definition of where Playwright is installed on this host.
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        try:
            from qmd_build.browser_print import DEFAULT_PLAYWRIGHT as playwright
        finally:
            sys.path.pop(0)
        if not (playwright / "node_modules/@playwright/test").exists():
            self.skipTest(f"no Playwright under {playwright}")
        for i in range(24):
            (self.repo / f"research/mt/extra-{i}.md").write_text(
                f"# Extra {i}\n", encoding="utf-8"
            )
        now = time.time()
        for identifier, days in (
            ("current", 0),
            ("yesterday", 1),
            ("third", 2),
            ("old", 8),
        ):
            path = self.repo / ".agentctl/active" / identifier
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("Working\nscope: research/mt\n")
            os.utime(path, (now - days * 86400, now - days * 86400))
        index = self.repo.parent / "index.html"
        index.write_text(program_view.pages(self.repo)["index.html"], encoding="utf-8")
        browser = subprocess.run(
            [
                "node",
                str(Path(__file__).with_name("program_view_browser.mjs")),
                str(index),
                str(playwright),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(browser.returncode, 0, browser.stdout + browser.stderr)

    def test_pages_and_links(self) -> None:
        pages = program_view.pages(self.repo)
        self.assertEqual(sorted(pages), ["index.html", "research/mt/papers-index.html"])
        index = pages["index.html"]
        for href in (
            "research/mt/PROGRAM.md",
            "research/mt/papers-index.html",
            "research/mt/progress-2026-07-20.md",
            "research/ROOT.md",
            "gaps/sketches",
        ):
            self.assertIn(f'href="{href}"', index)
        self.assertIn("Current focus (2026-10-15): speech", index)
        self.assertIn("test-1", index)
        # Repo-view breadcrumbs for a program directory open its section here.
        self.assertIn('id="program-research-mt" data-repo-dir="research/mt"', index)
        self.assertIn(
            'href="papers/big/index.qmd"', pages["research/mt/papers-index.html"]
        )

    def test_sessions_include_done_archives_and_keep_latest_status(self) -> None:
        now = time.time()
        for directory, identifier, banner, days in (
            ("active", "current", "Working", 0),
            ("active", "finished", "DONE: Finished today", 0),
            ("done", "archived", "DONE: Finished six days ago", 6),
            ("stale", "quiet", "Quiet work", 3),
            ("done", "old", "DONE: Earlier work", 8),
            ("done", "current", "DONE: Previous task", 2),
        ):
            path = self.repo / ".agentctl" / directory / identifier
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(banner + "\ntending: on-deck\nscope: research/mt\n")
            os.utime(path, (now - days * 86400, now - days * 86400))
        index = program_view.pages(self.repo)["index.html"]
        self.assertIn('id="sessions">Recent sessions', index)
        self.assertNotIn("Previous task", index)
        # Every session is listed with its update time, newest first; the page
        # script folds those older than the age cutoff.
        listed = index[index.index('id="sessions"') :]
        banners = re.findall(
            r'data-session-activity="[\d.]+">.*? · (.*?) <span', listed
        )
        self.assertEqual(
            banners,
            [
                "Working",
                "DONE: Finished today",
                "Quiet work",
                "DONE: Finished six days ago",
                "DONE: Earlier work",
            ],
        )
        records = self.records()["research/mt"]["sessions"]
        self.assertEqual(len(records), 5)
        self.assertEqual(records[0]["status"], "Unfinished")

    def test_tracked_project_links_head_the_page(self) -> None:
        built = self.repo / "untracked/work/index.html"
        built.parent.mkdir(parents=True)
        built.write_text("<h1>Work</h1>", encoding="utf-8")
        (self.repo / ".gitignore").write_text("handoffs/\nuntracked/\n")
        outside = self.repo.parent / "outside.html"
        outside.write_text("outside", encoding="utf-8")
        (self.repo / "untracked/escape.html").symlink_to(outside)
        (self.repo / "PROJECT-LINKS.md").write_text(
            "# Links\n\n"
            "- [Systems & <Work>](untracked/work/index.html)\n"
            "* [Notes](notes.md)\n"
            "- [Missing](untracked/gone.html)\n"
            "- [Parent](../outside.html)\n"
            "- [Symlink](untracked/escape.html)\n"
            f"- [Absolute]({self.repo}/notes.md)\n"
            "- [Web](https://example.com/)\n"
            "- [Script](javascript:alert(1))\n"
            "- [Git](.git/config)\n"
            "- [Trailing](notes.md) text\n"
            "- [Broken](notes.md\n",
            encoding="utf-8",
        )
        self.assertNotIn(
            '<nav class="project-links"', program_view.pages(self.repo)["index.html"]
        )
        self.git("add", "PROJECT-LINKS.md")
        index = program_view.pages(self.repo)["index.html"]
        header = index[index.index("<header") : index.index("</header>")]
        self.assertIn(
            '<nav class="project-links" aria-label="Project links">'
            '<a href="untracked/work/index.html">Systems &amp; &lt;Work&gt;</a>'
            '<a href="notes.md">Notes</a></nav>',
            header,
        )
        self.assertNotIn("PROJECT-LINKS.md", self.records()[""]["documents"])

    def test_project_links_skip_existing_files_a_browser_would_misread(self) -> None:
        # As an href, `tag:local.md` is a URI scheme, `a\b.md` is `a/b.md`, and
        # browsers drop or encode control characters.
        names = ("tag:local.md", "sub/tag:local.md", "a\\b.md", "\x01c.md", "d\x7f.md")
        for name in names:
            path = self.repo / name
            path.parent.mkdir(exist_ok=True)
            path.write_text("# Here\n", encoding="utf-8")
        (self.repo / "PROJECT-LINKS.md").write_text(
            "".join(f"- [Skipped]({name})\n" for name in names)
            + "- [Kept](notes.md)\n",
            encoding="utf-8",
        )
        self.git("add", "PROJECT-LINKS.md")
        self.assertEqual(
            program_view.project_links(self.repo),
            [("Kept", self.repo / "notes.md")],
        )

    def test_config_turns_sections_off_and_rejects_unknown_ones(self) -> None:
        config = self.repo / ".project-template" / "program-view.json"
        config.parent.mkdir()
        config.write_text(
            json.dumps({"title": "Shelf", "sections": {"handouts": False}}),
            encoding="utf-8",
        )
        pages = program_view.pages(self.repo)
        self.assertIn("<title>Shelf</title>", pages["index.html"])
        self.assertNotIn("progress-2026-07-20.md", pages["index.html"])
        config.write_text(
            json.dumps({"sections": {"handout": False}}), encoding="utf-8"
        )
        with self.assertRaisesRegex(ValueError, "unknown sections"):
            program_view.pages(self.repo)

    def test_talks_link_to_their_reading_page_once_built(self) -> None:
        talk = self.repo / "research/mt/papers/big/talk"
        talk.mkdir()
        (talk / "talk.md").write_text('---\ntitle: "Two curves"\n---\n\n# Loss\n')
        (talk / "talk-short.md").write_text('---\ntitle: "Short"\n---\n\n# Loss\n')
        for other in ("talk-review.md", "talking-points.md"):
            (talk / other).write_text("# Not a talk\n")
        (self.repo / "research/mt/topics").mkdir()
        (self.repo / "research/mt/topics/talking.md").write_text("# Not a talk\n")
        records = self.records()
        self.assertEqual(records["research"]["talks"], [])
        self.assertEqual(
            [(t["title"], t["page"]) for t in records["research/mt"]["talks"]],
            [("Short", None), ("Two curves", None)],
        )
        index = program_view.pages(self.repo)["index.html"]
        self.assertIn("Two curves (not built)", index)
        build = talk / "_build"
        build.mkdir()
        (build / "talk.html").write_text("<p>talk")
        (build / "talk.receipt.json").write_text(
            json.dumps({"source": str(talk / "talk.md")})
        )
        index = program_view.pages(self.repo)["index.html"]
        self.assertIn('data-kind="Talks"', index)
        self.assertRegex(
            index,
            r'href="research/mt/papers/big/talk/_build/talk\.html"[^>]*>Two curves</a>',
        )
        self.assertIn("Short (not built)", index)

    def test_profile_builds_link_from_dashboard_and_papers_page(self) -> None:
        paper = self.repo / "research/mt/papers/big"
        (paper / "_quarto.yml").write_text(
            "project:\n  output-dir: _build\nprofile:\n  default: draft\n"
            'format:\n  html:\n    output-file: "Base copy.html"\n'
        )
        (paper / "_build").mkdir()
        (paper / "_build/Base copy.html").touch()
        for profile in ("archive", "draft", "unbuilt"):
            directory = f"_build/{profile}"
            (paper / f"_quarto-{profile}.yml").write_text(
                f"project:\n  output-dir: {directory}\n"
                f"format:\n  html:\n    output-file: big-{profile}.html\n"
            )
            if profile != "unbuilt":
                (paper / directory).mkdir(parents=True)
                (paper / directory / f"big-{profile}.html").touch()
        pages = program_view.pages(self.repo)
        self.assertIn(
            'href="research/mt/papers/big/_build/draft/big-draft.html"',
            pages["index.html"],
        )
        catalog = pages["research/mt/papers-index.html"]
        self.assertIn("Base copy.html</a>", catalog)
        for profile in ("archive", "draft"):
            self.assertIn(
                f'href="papers/big/_build/{profile}/big-{profile}.html"', catalog
            )
        self.assertNotIn("big-unbuilt.html", catalog)

    def test_papers_and_surveys_belong_only_to_the_nearest_program(self) -> None:
        records = self.records()
        for kind in ("papers", "surveys"):
            self.assertTrue(records["research/mt"][kind])
            for parent in ("", "research"):
                self.assertEqual(records[parent][kind], [])

    def test_top_level_links_surveys_and_built_papers(self) -> None:
        paper = self.repo / "research/mt/papers/big"
        (paper / "index.qmd").write_text(
            '---\ntitle: "Big paper"\nformat:\n  html:\n    output-file: index.html\n---\n',
            encoding="utf-8",
        )
        (paper / "_build").mkdir()
        (paper / "_build/index.html").write_text("<h1>Big paper</h1>", encoding="utf-8")
        survey = self.repo / "surveys/root-field/survey.md"
        survey.parent.mkdir(parents=True)
        survey.write_text("# Root field\n", encoding="utf-8")
        index = program_view.pages(self.repo)["index.html"]
        for href in (
            "surveys/root-field/survey.md",
            "research/mt/surveys/field/survey.md",
            "research/mt/papers/big/_build/index.html",
        ):
            self.assertIn(f'href="{href}"', index)
        self.assertIn(
            'href="research/mt/papers/big/_build/index.html" title="Big paper">Big paper</a>',
            index,
        )

    def test_history_cache_tracks_new_commits_and_session_notes(self) -> None:
        first = program_view.Project(self.repo).last_commit("research/mt")
        self.assertTrue(first["sha"])

        note_id = "12345678-1234-5678-1234-567812345678"
        doc = self.repo / "research/mt/new-note.md"
        doc.write_text("# New note\n", encoding="utf-8")
        subprocess.run(
            ["git", "-C", str(self.repo), "add", "research/mt/new-note.md"],
            check=True,
            capture_output=True,
        )
        subprocess.run(
            [
                "git",
                "-C",
                str(self.repo),
                "commit",
                "-m",
                "add new note\n\nContributing-model: 4-neon",
            ],
            check=True,
            capture_output=True,
        )
        subprocess.run(
            [
                "git",
                "-C",
                str(self.repo),
                "notes",
                "--ref=agent-session",
                "add",
                "-m",
                note_id,
                "HEAD",
            ],
            check=True,
            capture_output=True,
        )

        updated = program_view.Project(self.repo).last_commit("research/mt")
        self.assertNotEqual(updated["sha"], first["sha"])
        self.assertEqual(updated["subject"], "add new note")
        self.assertEqual(updated["models"], "4-neon")
        self.assertEqual(updated["session"], note_id)

    def test_last_commit_is_the_one_a_path_limited_git_log_names(self) -> None:
        def commit(*args: str) -> None:
            self.git("-c", "user.name=t", "-c", "user.email=t@t", *args)

        def edit(rel: str, text: str, subject: str) -> None:
            (self.repo / rel).write_text(text, encoding="utf-8")
            commit("commit", "-qam", subject)

        # Both sides edit one file, and the merge keeps neither side's text.
        self.git("checkout", "-qb", "side")
        edit("research/thread.md", "# Side\n", "side")
        self.git("checkout", "-q", "-")
        edit("research/thread.md", "# Main\n", "main")
        subprocess.run(
            ["git", "-C", str(self.repo), "merge", "-q", "side"],
            check=False,
            capture_output=True,
        )
        edit("research/thread.md", "# Resolved\n", "resolve")
        edit("notes.md", "# Notes, edited\n", "notes")
        commit("commit", "-q", "--allow-empty", "-m", "empty")

        project = program_view.Project(self.repo)
        self.assertEqual(project.last_commit("research")["subject"], "resolve")
        self.assertEqual(project.last_commit("research/mt")["subject"], "seed")
        self.assertEqual(project.last_commit("")["subject"], "notes")

    def test_last_commit_follows_the_side_a_merge_kept(self) -> None:
        def commit(*args: str) -> None:
            self.git("-c", "user.name=t", "-c", "user.email=t@t", *args)

        def edit(rel: str, text: str, subject: str) -> None:
            (self.repo / rel).write_text(text, encoding="utf-8")
            self.git("add", rel)
            commit("commit", "-qm", subject)

        # Both sides make one change to dup.md; the side also changes
        # research/thread.md, which the merge then discards.
        self.git("checkout", "-qb", "side")
        self.git("checkout", "-q", "-")
        edit("dup.md", "same\n", "main dup")
        self.git("checkout", "-q", "side")
        edit("dup.md", "same\n", "side dup")
        edit("research/thread.md", "# Discarded\n", "side thread")
        self.git("checkout", "-q", "-")
        commit("merge", "-q", "-s", "ours", "-m", "merge keeping main", "side")

        project = program_view.Project(self.repo)
        for rel in ("dup.md", "research/thread.md", "research", ""):
            named = program_view.git(
                self.repo, "log", "-1", "--format=%s", "--", rel or "."
            )
            self.assertEqual(project.last_commit(rel)["subject"], named, rel)
        self.assertEqual(project.last_commit("dup.md")["subject"], "main dup")

    def test_ignored_root_md_gives_no_focus(self) -> None:
        self.git("rm", "-q", "--cached", "research/PROGRAM.md", "research/ROOT.md")
        (self.repo / "research/PROGRAM.md").unlink()
        (self.repo / ".gitignore").write_text(
            "handoffs/\nresearch/ROOT.md\n", encoding="utf-8"
        )
        root = self.records()[""]
        self.assertEqual(root["focus"], "")
        self.assertIsNone(root["root_md"])


class CreatedProjectTest(unittest.TestCase):
    def test_created_project_carries_its_conventions(self) -> None:
        from composition import TemplateLibrary, materialize

        library_dir = SOURCE.parents[3]
        library = TemplateLibrary(library_dir.parent, library_dir.name)
        page = json.loads(
            (library_dir / "templates/web-page/template.json").read_text()
        )
        page.update(id="web-page-programs", extends=[*page["extends"], "program-view"])
        library.nodes["web-page-programs"] = page
        library.directories["web-page-programs"] = library_dir / "templates/web-page"
        composition = library.compose("web-page-programs")
        with tempfile.TemporaryDirectory(prefix="program-view-created-") as temporary:
            project = materialize(
                composition, Path(temporary) / "made", "Made", "Programs view"
            )
            # This base's own instructions route only to files the project has.
            ours = [
                (library_dir / "bases/program-view/instructions.md").read_text(),
                (project / "instructions/program-view.md").read_text(),
                (project / "instructions/project-directory.md").read_text(),
            ]
            self.assertIn(ours[0].strip(), (project / "AGENTS.md").read_text())
            self.assertFalse(any("~/agents" in text for text in ours))
            for route in set(re.findall(r"instructions/[\w.-]+\.md", "\n".join(ours))):
                self.assertTrue((project / route).is_file(), route)
            self.assertIn(
                "| Handouts |",
                (project / "instructions/project-directory.md").read_text(),
            )
            subprocess.run(["git", "init", "-q", str(project)], check=True)
            subprocess.run(["git", "-C", str(project), "add", "."], check=True)
            listing = subprocess.run(
                ["python3", str(project / "scripts/program_view.py")],
                cwd=project,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(listing.returncode, 0, listing.stderr)
            for suffix in (".js", ".css"):
                self.assertTrue((project / f"scripts/program_view{suffix}").is_file())
            created_spec = importlib.util.spec_from_file_location(
                "created_view", project / "scripts/program_view.py"
            )
            created_view = importlib.util.module_from_spec(created_spec)
            created_spec.loader.exec_module(created_view)
            self.assertIn(
                'id="browser-search"', created_view.pages(project)["index.html"]
            )


if __name__ == "__main__":
    unittest.main()
