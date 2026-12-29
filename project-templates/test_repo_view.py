"""The repo-view base's script through its real command line, on a scratch Git repository."""

from __future__ import annotations

import html
import importlib.util
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from composition import TemplateLibrary, materialize

LIBRARY = Path(__file__).resolve().parent
SOURCE = LIBRARY / "bases/repo-view/files/repo_view.py"
HAS_PANDOC = shutil.which("pandoc") is not None


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def source_module():
    spec = importlib.util.spec_from_file_location("repo_view_source", SOURCE)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class GfmMathTest(unittest.TestCase):
    """Bracket math becomes dollar math, and math in a table row holds no pipe."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.gfm_math = staticmethod(source_module().gfm_math)

    def test_bracket_forms_become_dollar_forms_outside_code(self) -> None:
        text = (
            "Inline \\(a_b * c_d\\), `code \\(x\\)`, \\\\(escaped\\\\), cost $5 and $6.\n"
            "\n\\[\n\\sum_i |x_i|\n\\]\n\n  \\[ a = b \\]\n\n```\n\\(fenced\\)\n```\n"
        )
        self.assertEqual(
            self.gfm_math(text),
            "Inline $`a_b * c_d`$, `code \\(x\\)`, \\\\(escaped\\\\), cost $5 and $6.\n"
            "\n$$\n\\sum_i |x_i|\n$$\n\n  $$ a = b $$\n\n```\n\\(fenced\\)\n```\n",
        )

    def test_bracket_math_in_a_table_row_keeps_its_cell(self) -> None:
        row = "| \\(|x| + \\|y\\|\\) and `[a\\|b]` | \\(a \\mid b\\) |"
        text = "| a | b |\n|---|---|\n" + row + "\n\nAfter \\(|z|\\).\n"
        rendered = self.gfm_math(text)
        self.assertIn(
            "| $`\\vert x\\vert  + \\Vert y\\Vert `$ and `[a\\|b]` | $`a \\mid b`$ |",
            rendered,
        )
        self.assertIn(
            "After $`|z|`$.", rendered
        )  # outside a table a pipe is left alone
        quoted = "> | a |\n> |---|\n> | \\(|x|\\) |\n"
        self.assertIn("> | $`\\vert x\\vert `$ |", self.gfm_math(quoted))

    def test_only_block_pre_suppresses_later_math(self) -> None:
        for line in ("Wrap output in `<pre>` blocks.", "<pre-view>"):
            self.assertEqual(self.gfm_math(line + "\n\\(x\\)\n"), line + "\n$`x`$\n")
        block = '   <PRE class="sample">\n\\(x\\)\n</PRE>\n'
        self.assertEqual(self.gfm_math(block + "\\(y\\)\n"), block + "$`y`$\n")

    def test_text_that_only_looks_like_math_is_unchanged(self) -> None:
        for text in (
            "| Hours | Fast ($) | Middle ($) | Slow ($) |\n|---|---|---|---|\n| 1 | 2 | 3 | 4 |\n",
            "See \\[1\\] and [\\[20\\]](#page-16) and \\[text\\](url).\n",
            "\\[12\\]\n",
            "tasks [\\(Devlin et al.,](#p9) [2019\\)](#p9) and \\(see [x](y)\\).\n",
            "Use \\[ as an escape.\n\n```\ncode\n```\n\nlater \\] end\n",
            "\\[\nnever closed\n\nnext paragraph \\]\n",
            "Para.\n\n    x = \\(a\\)\n",
            "> ```\n> \\(quoted fence\\)\n> ```\n",
            "<pre>\n\\(a\\)\n\\[\nb\n\\]\n</pre>\n",
            "---\ntitle: \\(x\\)\n---\n",
        ):
            self.assertEqual(self.gfm_math(text), text)
        self.assertEqual(  # indented text inside a list item is prose
            self.gfm_math("- item\n\n    more \\(x\\)\n"), "- item\n\n    more $`x`$\n"
        )

    @unittest.skipUnless(HAS_PANDOC, "pandoc renders documents")
    def test_pandoc_reads_the_result_as_math_in_two_cells(self) -> None:
        text = "| a | b |\n|---|---|\n| \\(|x| + \\|y\\|\\) | \\(a \\mid b\\) |\n"
        html = subprocess.run(
            ["pandoc", "-f", "gfm", "-t", "html5", "--mathml"],
            input=self.gfm_math(text),
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        self.assertEqual(html.count("<td"), 2)
        self.assertEqual(html.count("<math"), 2)


class RepoViewTest(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="repo-view-test-")
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name) / "demo"
        self.write(
            "README.md",
            "# Demo\n\nSee [the guide](docs/guide.md) and ![logo](img/logo.svg).\n",
        )
        self.write(
            "docs/guide.md",
            "---\ntitle: The Guide\n---\n[sibling](other.md#part), [listing](sub/), [up](../README.md).\n",
        )
        self.write("docs/other.md", "# Other\n")
        self.write("docs/sub/a.txt", "a\n")
        self.write("img/logo.svg", '<svg xmlns="http://www.w3.org/2000/svg"/>\n')
        self.write("img/unlinked.txt", "not linked\n")
        # Vendored as a created project would hold it.
        self.script = self.repo / "scripts/repo_view.py"
        self.script.parent.mkdir()
        shutil.copy2(SOURCE, self.script)
        shutil.copy2(
            SOURCE.with_name("table_notes.lua"),
            self.script.with_name("table_notes.lua"),
        )
        for name in (
            "repo_view_builds.py",
            "repo_view_actions.js",
            "repo_view_actions.css",
            "repo_view_fresh.js",
        ):
            shutil.copy2(SOURCE.with_name(name), self.script.with_name(name))
        self.git("init", "-q")
        self.git("add", ".")
        self.git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init")

    def write(self, rel: str, text: str) -> None:
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", "-C", str(self.repo), *args],
            check=True,
            capture_output=True,
            text=True,
        ).stdout

    def run_script(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(self.script), *args],
            cwd=self.repo,
            capture_output=True,
            text=True,
            check=False,
        )

    def serve(self, *args: str, env: dict | None = None) -> str:
        port = free_port()
        log = (self.repo.parent / f"serve-{port}.err").open("w")
        self.addCleanup(log.close)
        process = subprocess.Popen(
            [sys.executable, str(self.script), "serve", "--port", str(port), *args],
            cwd=self.repo,
            stdout=log,
            stderr=log,
            env=env,
        )
        self.addCleanup(process.wait)
        self.addCleanup(process.terminate)
        base = f"http://127.0.0.1:{port}"
        for _ in range(100):
            try:
                urllib.request.urlopen(base + "/healthz", timeout=1).read()
                return base
            except OSError:
                if process.poll() is not None:
                    self.fail(
                        f"serve exited: {(self.repo.parent / f'serve-{port}.err').read_text()}"
                    )
                time.sleep(0.05)
        self.fail("serve did not become ready")

    def get(self, url: str, cookie: str | None = None) -> tuple[int, dict, str]:
        request = urllib.request.Request(
            url, headers={"Cookie": cookie} if cookie else {}
        )
        try:
            with OPENER.open(request, timeout=10) as reply:
                return (
                    reply.status,
                    dict(reply.headers),
                    reply.read().decode("utf-8", "replace"),
                )
        except urllib.error.HTTPError as error:
            with error:
                return (
                    error.code,
                    dict(error.headers),
                    error.read().decode("utf-8", "replace"),
                )

    def post_rebuild(self, url: str) -> tuple[int, str]:
        request = urllib.request.Request(
            url + "?repo-view=rebuild",
            method="POST",
            headers={"X-Repo-View": "rebuild"},
        )
        try:
            # The POST only starts the build, so it answers promptly.
            with OPENER.open(request, timeout=5) as reply:
                return reply.status, reply.read().decode()
        except urllib.error.HTTPError as error:
            with error:
                return error.code, error.read().decode()

    def rebuild_status(self, url: str) -> dict:
        return json.loads(self.get(url + "?repo-view=rebuild")[2])

    def finished_rebuild(self, url: str) -> dict:
        """Poll a page's rebuild status, as the page does, until it ends."""
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            status = self.rebuild_status(url)
            if status["state"] != "running":
                return status
            time.sleep(0.05)
        self.fail("rebuild did not finish")

    @unittest.skipUnless(HAS_PANDOC, "pandoc renders documents")
    def test_live_view_serves_documents_at_their_own_paths(self) -> None:
        base = self.serve()
        status, _, page = self.get(base + "/docs/guide.md")
        self.assertEqual(status, 200)
        self.assertIn("<h1>The Guide</h1>", page)
        self.assertIn('href="other.md#part"', page)  # authored links need no rewriting
        self.assertIn('<a href="../" data-repo-path=".">demo</a>', page)
        self.assertIn('const key = "ya_access"', page)
        status, headers, _ = self.get(base + "/docs?ya_access=T")
        self.assertEqual((status, headers["Location"]), (302, "docs/?ya_access=T"))
        self.assertEqual(self.get(base + "/docs/sub/a.txt")[0], 200)
        self.assertEqual(self.get(base + "/.git/config")[0], 404)

    @unittest.skipUnless(HAS_PANDOC, "pandoc renders documents")
    def test_contents_entries_render_heading_math_without_tex_source(self) -> None:
        self.write(
            "docs/math.md",
            "# Math\n\n## Maps, $\\widehat{\\mathrm{WER}}$ (a < b)\n\n## Two\n\n## Three\n",
        )
        self.write("docs/other.md", "# Other\n\n[math](math.md)\n")
        status, _, page = self.get(self.serve() + "/docs/math.md")
        self.assertEqual(status, 200)
        contents = page[page.index('aria-label="Contents"') :]
        contents = contents[: contents.index("</nav>")]
        self.assertIn("<mover>", contents)
        self.assertIn("(a &lt; b)", contents)
        self.assertNotIn("\\widehat", contents)

    @unittest.skipUnless(HAS_PANDOC, "pandoc renders documents")
    def test_reachable_set_grows_on_demand_and_never_shrinks(self) -> None:
        base = self.serve("--rewalk-after", "0")
        self.assertEqual(self.get(base + "/img/unlinked.txt")[0], 404)
        self.write("docs/other.md", "# Other\n\n[now linked](../img/unlinked.txt)\n")
        self.assertEqual(self.get(base + "/img/unlinked.txt")[0], 200)
        self.write("docs/other.md", "# Other\n")
        self.assertEqual(self.get(base + "/img/unlinked.txt")[0], 200)

    def test_a_burst_of_misses_shares_one_link_walk(self) -> None:
        base = self.serve("--rewalk-after", "60")
        # An existing but unlinked file; a nonexistent path 404s without a walk.
        for _ in range(3):
            self.assertEqual(self.get(base + "/img/unlinked.txt")[0], 404)
        log = next(self.repo.parent.glob("serve-*.err")).read_text()
        self.assertEqual(log.count("reachable paths in"), 1, log)

    @unittest.skipUnless(HAS_PANDOC, "pandoc renders documents")
    def test_static_build_is_a_self_contained_publishable_closure(self) -> None:
        built = self.run_script("build")
        self.assertEqual(built.returncode, 0, built.stderr)
        site = self.repo / "_site"
        guide = (site / "docs/guide.md.html").read_text()
        self.assertIn('href="other.md.html#part"', guide)
        self.assertIn('href="sub/index.html"', guide)
        self.assertIn('href="../index.html"', guide)
        self.assertTrue((site / "img/logo.svg").is_file())
        self.assertTrue((site / "docs/sub/a.txt").is_file())
        self.assertFalse((site / "img/unlinked.txt").exists())
        published = "".join(p.read_text() for p in site.rglob("*.html"))
        self.assertNotIn("ya_access", published)
        self.assertEqual(self.git("status", "--porcelain"), "")

        base = self.serve("--static")
        status, _, page = self.get(base + "/docs/guide.md")
        self.assertEqual(status, 200)
        self.assertIn('const key = "ya_access"', page)
        self.assertEqual(self.get(base + "/img/unlinked.txt")[0], 404)

    @unittest.skipUnless(HAS_PANDOC, "pandoc renders documents")
    def test_quarto_table_notes_link_to_their_notes(self) -> None:
        self.write(
            "docs/table.qmd",
            "| Set | WER |\n|---|---|\n| dev^a^ | 5.9 |\n\n^a^ The note.\n",
        )
        self.write("README.md", "# Demo\n\n[table](docs/table.qmd)\n")
        built = self.run_script("build")
        self.assertEqual(built.returncode, 0, built.stderr)
        page = (self.repo / "_site/docs/table.qmd.html").read_text()
        self.assertIn('href="#tblnote-1-a"', page)
        self.assertIn('id="tblnote-1-a"', page)

    @unittest.skipUnless(HAS_PANDOC, "pandoc renders documents")
    def test_failed_build_keeps_the_live_site(self) -> None:
        self.assertEqual(self.run_script("build").returncode, 0)
        site = self.repo / "_site"
        before = (site / "docs/guide.md.html").read_text()
        self.write("docs/guide.md", "# Changed\n")

        too_big = self.run_script("build", "--max-bytes", "1")
        self.assertIn("nothing replaced", too_big.stderr)
        self.assertEqual((site / "docs/guide.md.html").read_text(), before)

        # The swap fails after the live site was retired: it must come back.
        failing_swap = (
            "import pathlib, runpy, sys\n"
            "rename = pathlib.Path.rename\n"
            "def fail(self, target):\n"
            "    if self.name.endswith('.new'):\n"
            "        raise OSError('injected swap failure')\n"
            "    return rename(self, target)\n"
            "pathlib.Path.rename = fail\n"
            "sys.argv = [sys.argv[1], 'build']\n"
            "runpy.run_path(sys.argv[0], run_name='__main__')\n"
        )
        swap = subprocess.run(
            [sys.executable, "-c", failing_swap, str(self.script)],
            cwd=self.repo,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertIn("injected swap failure", swap.stderr)
        self.assertEqual((site / "docs/guide.md.html").read_text(), before)
        self.assertFalse((self.repo / "_site.new").exists())
        self.assertFalse((self.repo / "_site.old").exists())

        # A site stranded as .old by an interrupted earlier swap is recovered.
        site.rename(self.repo / "_site.old")
        self.assertIn(
            "nothing replaced", self.run_script("build", "--max-bytes", "1").stderr
        )
        self.assertEqual((site / "docs/guide.md.html").read_text(), before)

    def test_app_json_token_is_shown_and_optionally_required(self) -> None:
        self.write(
            ".project-template/app.json", json.dumps({"yaAccess": "secret-token"})
        )
        base = self.serve("--require-access")
        self.assertEqual(self.get(base + "/img/logo.svg")[0], 401)
        self.assertEqual(self.get(base + "/img/logo.svg?ya_access=wrong")[0], 401)
        status, headers, page = self.get(base + "/?ya_access=secret-token")
        self.assertEqual(status, 200)
        self.assertIn("ya_app_access=secret-token", headers["Set-Cookie"])
        self.assertIn('<meta name="ya-access" content="secret-token">', page)
        self.assertEqual(
            self.get(base + "/img/logo.svg", cookie="ya_app_access=secret-token")[0],
            200,
        )
        self.write(".project-template/app.json", json.dumps({"yaAccess": "rotated"}))
        self.assertEqual(
            self.get(base + "/img/logo.svg", cookie="ya_app_access=secret-token")[0],
            401,
        )

    def test_listing_skips_untracked_trees_but_follows_explicit_links(self) -> None:
        self.write("README.md", "# Demo\n[listing](docs/) [built](output/index.html)\n")
        self.write("docs/new.txt", "new file in a tracked directory")
        self.write("docs/scratch/hidden.txt", "untracked tree")
        self.write("output/index.html", '<img src="image.svg">')
        self.write("output/image.svg", "<svg/>")
        self.write("output/secret.txt", "not linked")
        base = self.serve("--rewalk-after", "0")
        status, _, page = self.get(base + "/docs/")
        self.assertEqual(status, 200)
        self.assertIn("new.txt", page)
        self.assertNotIn("scratch", page)
        self.assertEqual(self.get(base + "/docs/scratch/hidden.txt")[0], 404)
        status, _, built = self.get(base + "/output/index.html")
        self.assertEqual(status, 200)
        # A repository HTML file keeps its content and tells a framing viewer where it is.
        self.assertIn('<img src="image.svg">', built)
        self.assertIn("yep-anywhere:app-location", built)
        self.assertNotIn(
            "yep-anywhere:app-location", self.get(base + "/output/image.svg")[2]
        )
        self.assertEqual(self.get(base + "/output/secret.txt")[0], 404)
        self.git("add", "docs/scratch/hidden.txt")
        self.assertIn("scratch/", self.get(base + "/docs/")[2])
        self.assertEqual(self.get(base + "/docs/scratch/hidden.txt")[0], 200)

    def test_discovered_file_does_not_wait_for_unrelated_directory_scan(self) -> None:
        self.write("README.md", "# Demo\n[slow](slow/) [logo](img/logo.svg)\n")
        self.write("slow/tracked.txt", "tracked")
        self.git("add", "slow/tracked.txt")
        real_git = shutil.which("git")
        self.write(
            ".tools/git",
            f"#!{sys.executable}\n"
            "import os, sys, time\nfrom pathlib import Path\n"
            "if sys.argv[-1] == 'slow/':\n"
            "    Path('.scan-started').touch()\n"
            "    deadline = time.monotonic() + 10\n"
            "    while not Path('.scan-release').exists() and time.monotonic() < deadline:\n"
            "        time.sleep(.01)\n"
            f"os.execv({real_git!r}, [{real_git!r}, *sys.argv[1:]])\n",
        )
        (self.repo / ".tools/git").chmod(0o755)
        base = self.serve(
            env={**os.environ, "PATH": f"{self.repo / '.tools'}:{os.environ['PATH']}"}
        )
        with ThreadPoolExecutor(max_workers=1) as clients:
            slow = clients.submit(self.get, base + "/slow/")
            try:
                deadline = time.monotonic() + 5
                while not (self.repo / ".scan-started").exists():
                    self.assertLess(
                        time.monotonic(), deadline, "scan did not reach slow directory"
                    )
                    time.sleep(0.01)
                with urllib.request.urlopen(
                    base + "/img/logo.svg", timeout=1
                ) as response:
                    self.assertEqual(response.status, 200)
            finally:
                (self.repo / ".scan-release").touch()
            self.assertEqual(slow.result()[0], 200)

    def test_project_pages_seed_and_replace_the_root(self) -> None:
        self.write(
            "scripts/dash.py",
            "def pages(root):\n    return {'index.html': '<html><head></head><body>"
            '<a href="img/unlinked.txt">x</a></body></html>\'}\n',
        )
        base = self.serve("--pages", "scripts/dash.py:pages")
        status, _, page = self.get(base + "/")
        self.assertEqual(status, 200)
        self.assertIn("img/unlinked.txt", page)
        self.assertEqual(self.get(base + "/img/unlinked.txt")[0], 200)
        # An edited generator applies on the next request, well within --pages-max-age.
        self.write(
            "scripts/dash.py",
            "def pages(root):\n    return {'index.html': '<p>edited</p>'}\n",
        )
        self.assertIn("edited", self.get(base + "/")[2])
        self.write("scripts/dash.py", "def pages(root):\n    return {\n")
        status, _, page = self.get(base + "/")
        self.assertEqual(status, 200)
        self.assertIn("edited", page)

    def test_stale_project_pages_serve_at_once_while_regenerating(self) -> None:
        # The generator turns slow once `slow` exists, as a large dashboard is.
        self.write(
            "scripts/dash.py",
            "import time\n"
            "def pages(root):\n"
            "    slow = (root / 'slow').exists()\n"
            "    if slow:\n"
            "        time.sleep(2)\n"
            "    return {'index.html': 'regenerated' if slow else 'first'}\n",
        )
        base = self.serve("--pages", "scripts/dash.py:pages", "--pages-max-age", "0")
        self.assertTrue(self.get(base + "/")[2].endswith("first"))
        self.write("slow", "")
        started = time.monotonic()
        self.assertTrue(self.get(base + "/")[2].endswith("first"))
        self.assertLess(time.monotonic() - started, 1.5)
        deadline = time.monotonic() + 10
        while not self.get(base + "/")[2].endswith("regenerated"):
            self.assertLess(time.monotonic(), deadline, "pages never regenerated")
            time.sleep(0.1)

    def test_a_new_generation_time_alone_is_not_an_update(self) -> None:
        def stamp(body: str) -> str:
            return source_module()._page_stamps({"p": body})["p"]

        page = "<span>Updated 2026-12-29 10:0{} UTC</span> generated 2026-12-29 10:0{} UTC {}"
        self.assertEqual(stamp(page.format(1, 1, "a")), stamp(page.format(2, 2, "a")))
        self.assertNotEqual(
            stamp(page.format(1, 1, "a")), stamp(page.format(1, 1, "b"))
        )

    def test_project_pages_report_freshness_and_refresh_completion(self) -> None:
        self.write(
            "scripts/dash.py",
            "import time\n"
            "def pages(root):\n"
            "    v = (root / 'ver').read_text().strip() if (root / 'ver').exists() else 'v1'\n"
            "    if v == 'v2':\n"
            "        time.sleep(1.5)\n"
            "    return {\n"
            "        'index.html': f'<html><head></head><body>root {v}</body></html>',\n"
            "        'sub.html': f'<html><head></head><body>sub {v}</body></html>',\n"
            "    }\n",
        )
        base = self.serve("--pages", "scripts/dash.py:pages", "--pages-max-age", "0")
        status, _, body = self.get(base + "/")
        self.assertEqual(status, 200)
        self.assertIn("root v1", body)
        self.assertIn('<meta name="repo-fresh"', body)
        meta_match = re.search(r'<meta name="repo-fresh" content="([^"]+)"', body)
        self.assertIsNotNone(meta_match)
        loaded = json.loads(html.unescape(meta_match.group(1)))
        self.assertTrue(loaded["stamp"].startswith("page:"))
        self.assertIsNone(loaded["stale"])

        # Let any initial max-age=0 refresh settle before writing v2.
        deadline = time.monotonic() + 10
        while json.loads(self.get(base + "/?repo-view=fresh-poll")[2])["refreshing"]:
            self.assertLess(time.monotonic(), deadline, "initial refresh never settled")
            time.sleep(0.05)

        # Advance content; the next request serves v1 immediately with
        # refreshing=True so the client can poll until v2 lands.
        self.write("ver", "v2")
        status, _, stale_body = self.get(base + "/")
        self.assertEqual(status, 200)
        self.assertIn("root v1", stale_body)
        stale_meta = json.loads(
            html.unescape(
                re.search(
                    r'<meta name="repo-fresh" content="([^"]+)"', stale_body
                ).group(1)
            )
        )
        self.assertEqual(stale_meta["stamp"], loaded["stamp"])
        self.assertTrue(stale_meta["refreshing"])

        # ?repo-view=fresh-poll observes the in-flight refresh without starting
        # another, reporting refreshing=True until v2 lands and then a new stamp.
        mid = json.loads(self.get(base + "/?repo-view=fresh-poll")[2])
        self.assertEqual(mid["stamp"], loaded["stamp"])
        self.assertTrue(mid["refreshing"])

        deadline = time.monotonic() + 10
        while True:
            now = json.loads(self.get(base + "/?repo-view=fresh-poll")[2])
            if not now["refreshing"] and now["stamp"] != loaded["stamp"]:
                break
            self.assertLess(time.monotonic(), deadline, "freshness never updated")
            time.sleep(0.1)

        _, _, sub_body = self.get(base + "/sub.html")
        self.assertIn('<meta name="repo-fresh"', sub_body)
        sub_fresh = json.loads(self.get(base + "/sub.html?repo-view=fresh-poll")[2])
        self.assertTrue(sub_fresh["stamp"].startswith("page:"))
        self.assertNotEqual(sub_fresh["stamp"], now["stamp"])

        # Wait for any refresh triggered by GET /sub.html to settle, then edit
        # the generator while a background refresh is in flight and confirm
        # _refresh runs one more pass before clearing refreshing=False.
        deadline = time.monotonic() + 10
        while json.loads(self.get(base + "/?repo-view=fresh-poll")[2])["refreshing"]:
            self.assertLess(time.monotonic(), deadline)
            time.sleep(0.05)

        self.write("ver", "v2")
        in_flight = json.loads(self.get(base + "/?repo-view=fresh")[2])
        self.assertTrue(in_flight["refreshing"])
        time.sleep(0.2)
        self.write(
            "scripts/dash.py",
            "def pages(root):\n"
            "    return {'index.html': '<html><head></head><body>edited gen</body></html>'}\n",
        )
        # ?repo-view=fresh reloads the edited generator while v2 is still running.
        during_edit = json.loads(self.get(base + "/?repo-view=fresh")[2])
        self.assertTrue(during_edit["refreshing"])
        deadline = time.monotonic() + 10
        while True:
            after_edit = json.loads(self.get(base + "/?repo-view=fresh-poll")[2])
            if not after_edit["refreshing"]:
                break
            self.assertLess(time.monotonic(), deadline, "edited refresh never settled")
            time.sleep(0.05)
        self.assertNotEqual(after_edit["stamp"], now["stamp"])
        self.assertIn("edited gen", self.get(base + "/")[2])
        same = json.loads(self.get(base + "/?repo-view=fresh-poll")[2])
        self.assertEqual(same["stamp"], after_edit["stamp"])

    def test_restart_serves_cached_pages_and_live_files_while_refreshing(self) -> None:
        self.write(
            "scripts/dash.py",
            "import time\n"
            "def pages(root):\n"
            "    slow = (root / 'slow').exists()\n"
            "    if slow:\n"
            "        time.sleep(2)\n"
            "    label = 'refreshed' if slow else 'initial'\n"
            "    return {'index.html': f'<a href=\"img/unlinked.txt\">{label}</a>'}\n",
        )
        first = self.serve("--pages", "scripts/dash.py:pages")
        self.assertIn("initial", self.get(first + "/")[2])
        self.assertEqual(self.get(first + "/img/unlinked.txt")[0], 200)

        # Simulate a slow restart after updating the linked file on disk.
        self.write("slow", "")
        self.write("img/unlinked.txt", "updated-live-content\n")
        second = self.serve("--pages", "scripts/dash.py:pages")

        started = time.monotonic()
        status, _, body = self.get(second + "/img/unlinked.txt")
        self.assertEqual(status, 200)
        self.assertEqual(body, "updated-live-content\n")
        self.assertLess(time.monotonic() - started, 1.5)

        started = time.monotonic()
        self.assertIn("initial", self.get(second + "/")[2])
        self.assertLess(time.monotonic() - started, 1.5)

        deadline = time.monotonic() + 10
        while "refreshed" not in self.get(second + "/")[2]:
            self.assertLess(time.monotonic(), deadline, "cached pages never refreshed")
            time.sleep(0.1)

    def test_restart_drops_links_only_the_cached_pages_had(self) -> None:
        self.write(
            "scripts/dash.py",
            "import time\n"
            "def pages(root):\n"
            "    if (root / 'unlink').exists():\n"
            "        time.sleep(1)\n"
            "        return {'index.html': 'no link'}\n"
            "    return {'index.html': '<a href=\"img/unlinked.txt\">file</a>'}\n",
        )
        first = self.serve("--pages", "scripts/dash.py:pages")
        self.get(first + "/")
        self.assertEqual(self.get(first + "/img/unlinked.txt")[0], 200)

        # While the slow first generation runs, the cached page and its link serve.
        self.write("unlink", "")
        second = self.serve("--pages", "scripts/dash.py:pages")
        self.assertIn("img/unlinked.txt", self.get(second + "/")[2])
        self.assertEqual(self.get(second + "/img/unlinked.txt")[0], 200)
        deadline = time.monotonic() + 10
        while "img/unlinked.txt" in self.get(second + "/")[2]:
            self.assertLess(time.monotonic(), deadline, "cached pages never refreshed")
            time.sleep(0.1)
        time.sleep(0.2)  # the pages are visible just before their admissions land
        self.assertEqual(self.get(second + "/img/unlinked.txt")[0], 404)

    def test_restart_drops_cached_links_still_being_read_at_the_refresh(self) -> None:
        # A cached page with many links takes longer to read than the fast
        # generator takes to replace it: its links must not land afterwards.
        count = 3000
        for i in range(count):
            self.write(f"many/f{i}.txt", "x\n")
        self.write("README.md", "# Demo\n[kept](img/unlinked.txt)\n")
        self.write(
            "scripts/dash.py",
            "import time\n"
            "def pages(root):\n"
            "    if (root / 'unlink').exists():\n"
            "        time.sleep(0.03)\n"
            "        return {'dash.html': 'no link'}\n"
            "    return {'dash.html': ''.join(\n"
            f"        '<a href=\"many/f%d.txt\">f</a>' % i for i in range({count}))}}\n",
        )
        first = self.serve("--pages", "scripts/dash.py:pages")
        self.get(first + "/dash.html")
        self.assertEqual(self.get(first + f"/many/f{count - 1}.txt")[0], 200)

        self.write("unlink", "")
        second = self.serve("--pages", "scripts/dash.py:pages")
        time.sleep(2)  # warm-up alone: no request during the refresh
        codes = {self.get(second + f"/many/f{i}.txt")[0] for i in (0, count - 1)}
        self.assertEqual(codes, {404})
        # What the root document links is servable again without a walk.
        self.assertEqual(self.get(second + "/img/unlinked.txt")[0], 200)

    def test_restart_with_fewer_roots_serves_only_what_they_reach(self) -> None:
        self.write(
            "scripts/dash.py", "def pages(root):\n    return {'index.html': 'x'}\n"
        )
        pages = ("--pages", "scripts/dash.py:pages")
        first = self.serve(*pages, "--root", "img/unlinked.txt")
        self.get(first + "/")  # the pages exist, so the warm-start cache does
        self.assertEqual(self.get(first + "/img/unlinked.txt")[0], 200)
        second = self.serve(*pages)
        self.assertEqual(self.get(second + "/img/unlinked.txt")[0], 404)

    def test_first_request_gets_a_project_page_over_a_file_at_its_path(self) -> None:
        self.write(
            "scripts/dash.py",
            "import time\n"
            "def pages(root):\n"
            "    time.sleep(1)\n"
            "    return {'img/unlinked.txt': 'generated'}\n",
        )
        base = self.serve(
            "--pages", "scripts/dash.py:pages", "--root", "img/unlinked.txt"
        )
        self.assertTrue(self.get(base + "/img/unlinked.txt")[2].endswith("generated"))

    def test_repository_html_gets_crumbs_that_a_location_showing_frame_hides(
        self,
    ) -> None:
        self.write("README.md", "# Demo\n[paper](papers/p/paper.html)\n")
        self.write(
            "papers/p/paper.html",
            '<html><head><title>P</title></head><body class="quarto">\n<p>paper</p></body></html>',
        )
        base = self.serve()
        status, _, page = self.get(base + "/papers/p/paper.html")
        self.assertEqual(status, 200)
        self.assertIn(
            '<body class="quarto">\n<nav id="repo-view-crumbs" aria-label="Location">'
            '<a href="../../" data-repo-path=".">demo</a> / '
            '<span data-repo-path="papers">papers</span> / '
            '<span data-repo-path="papers/p">p</span> / '
            '<span tabindex="0" data-repo-path="papers/p/paper.html">paper.html</span>',
            page,
        )
        # A framed page hides them until its framer says it does not show the path.
        self.assertIn(
            ".repo-view-location-shown #repo-view-crumbs { display: none; }", page
        )
        self.assertIn("yep-anywhere:app-location-shown", page)
        # The crumb row's copy and actions buttons need the path-action script.
        self.assertIn('<meta name="repo-path" content="papers/p/paper.html">', page)
        self.assertIn("data-repo-actions", page)
        self.assertIn("repo-path-menu", page)

    def test_quarto_build_older_than_an_input_is_reported_stale(self) -> None:
        self.write("README.md", "# Demo\n[paper](paper/_build/index.html)\n")
        self.write("paper/_quarto.yml", "project:\n  output-dir: _build\n")
        self.write("paper/index.qmd", "# P\n")
        self.write("paper/NOTES.md", "not a render input\n")
        self.write(
            "paper/_build/index.html", "<html><head></head><body>P</body></html>"
        )
        build = self.repo / "paper/_build/index.html"
        os.utime(build, ns=(2_000_000_000_000_000_000,) * 2)
        os.utime(self.repo / "paper/index.qmd", ns=(1_000_000_000_000_000_000,) * 2)
        os.utime(self.repo / "paper/NOTES.md", ns=(3_000_000_000_000_000_000,) * 2)
        base = self.serve()
        url = base + "/paper/_build/index.html"

        def fresh() -> dict:
            status, _, body = self.get(url + "?repo-view=fresh")
            self.assertEqual(status, 200)
            return json.loads(body)

        first = fresh()
        self.assertIsNone(first["stale"])  # NOTES.md is not a render input
        _, _, page = self.get(url)
        self.assertIn('<meta name="repo-fresh"', page)
        os.utime(self.repo / "paper/index.qmd", ns=(3_000_000_000_000_000_000,) * 2)
        later = fresh()
        self.assertNotEqual(later["stamp"], first["stamp"])
        self.assertEqual(later["stale"]["input"], "paper/index.qmd")
        self.assertEqual(later["stale"]["project"], "paper")

    def quarto_paper(self) -> None:
        """A Quarto project whose built page is newer than its one source."""
        self.write("README.md", "# Demo\n[paper](paper/_build/index.html)\n")
        self.write("paper/_quarto.yml", "project:\n  output-dir: _build\n")
        self.write("paper/index.qmd", "# P\n")
        self.write(
            "paper/_build/index.html", "<html><head></head><body>P</body></html>"
        )
        os.utime(self.repo / "paper/index.qmd", ns=(1_000_000_000_000_000_000,) * 2)

    def test_editor_lock_file_and_dangling_input_do_not_count_as_inputs(self) -> None:
        self.quarto_paper()
        # Emacs marks unsaved edits with a dangling link named like the source.
        os.symlink("user@host.1234:1700000000", self.repo / "paper/.#index.qmd")
        os.symlink("gone.qmd", self.repo / "paper/moved.qmd")
        url = self.serve() + "/paper/_build/index.html"
        status, _, page = self.get(url)
        self.assertEqual(status, 200)
        self.assertIn('<meta name="repo-fresh"', page)
        fresh = json.loads(self.get(url + "?repo-view=fresh")[2])
        self.assertIsNone(fresh["stale"])
        self.assertIn("/paper/_quarto.yml:", fresh["stamp"])  # the newest real input

    def test_receipt_of_another_shape_leaves_the_output_unreceipted(self) -> None:
        self.quarto_paper()
        page = self.repo / "paper/_build/index.html"
        registration = {"outputs": [str(page)]}
        self.write(
            "paper/_build/other.receipt.json",
            json.dumps(
                {
                    "artifact_metadata": {
                        "regenerate": {"proposedRegistration": registration}
                    }
                }
            ),
        )
        self.write("paper/_build/list.receipt.json", "[]")
        url = self.serve() + "/paper/_build/index.html"
        status, _, served = self.get(url)
        self.assertEqual(status, 200)
        self.assertIn('<meta name="repo-fresh"', served)
        # Judged as the Quarto project's page instead.
        os.utime(self.repo / "paper/index.qmd")
        stale = json.loads(self.get(url + "?repo-view=fresh")[2])["stale"]
        self.assertEqual(stale["input"], "paper/index.qmd")
        # Each odd file is reported once, not once per request.
        logged = "".join(
            f.read_text() for f in self.repo.parent.glob("serve-*.err")
        ).count("not read as a receipt")
        self.assertEqual(logged, 2)

    def test_page_is_served_when_its_freshness_cannot_be_judged(self) -> None:
        self.quarto_paper()
        (self.repo / "paper/_quarto.yml").write_bytes(b"project: \xff\xfe\n")
        url = self.serve() + "/paper/_build/index.html"
        status, _, page = self.get(url)
        self.assertEqual(status, 200)
        self.assertIn("<body>", page)
        self.assertNotIn('<meta name="repo-fresh"', page)
        self.assertEqual(self.get(url + "?repo-view=fresh")[2], "null")
        log = next(self.repo.parent.glob("serve-*.err")).read_text()
        self.assertIn("[fresh] paper/_build/index.html: freshness not judged", log)

    def test_stale_pdf_render_runs_in_the_background_and_not_for_a_figure(
        self,
    ) -> None:
        # A stand-in `quarto` that records each run and renders the PDF.
        bin_dir = self.repo.parent / "bin"
        bin_dir.mkdir()
        runs = self.repo.parent / "quarto-runs"
        fake = bin_dir / "quarto"
        fake.write_text(
            f"#!{sys.executable}\n"
            "import pathlib, sys, time\n"
            f"with open({str(runs)!r}, 'a') as runs:\n"
            "    runs.write(' '.join(sys.argv[1:]) + '\\n')\n"
            "time.sleep(0.5)\n"
            "pathlib.Path('_build/index.pdf').write_text('pdf new')\n"
        )
        fake.chmod(0o755)
        self.write(
            "README.md",
            "[pdf](paper/_build/index.pdf) [figure](paper/_build/figs/plot.pdf)"
            " [image](paper/_build/figs/plot.png)\n",
        )
        self.write("paper/_quarto.yml", "project:\n  output-dir: _build\n")
        self.write("paper/_build/index.pdf", "pdf old")
        self.write("paper/_build/figs/plot.pdf", "figure")
        self.write("paper/_build/figs/plot.png", "image")
        for built in ("index.pdf", "figs/plot.pdf", "figs/plot.png"):
            os.utime(
                self.repo / "paper/_build" / built, ns=(1_000_000_000_000_000_000,) * 2
            )
        self.write("paper/index.qmd", "new")
        env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}
        base = self.serve("--rebuild", env=env) + "/paper/_build/"
        # Not render products: no document is rendered to these paths.
        self.assertEqual(self.get(base + "figs/plot.pdf")[2], "figure")
        self.assertEqual(self.get(base + "figs/plot.png")[2], "image")
        # The stale product is answered at once with the old file.
        began = time.monotonic()
        self.assertEqual(self.get(base + "index.pdf")[2], "pdf old")
        self.assertLess(time.monotonic() - began, 0.5)
        self.assertEqual(self.finished_rebuild(base + "index.pdf")["state"], "done")
        self.assertEqual(self.get(base + "index.pdf")[2], "pdf new")
        self.assertEqual(runs.read_text(), "render --to pdf\n")

    def test_failing_pdf_render_is_started_once_per_stale_pdf(self) -> None:
        # Two PDFs of one project share the render command; a build that fails
        # must not be restarted each time a viewer asks for the other one.
        bin_dir = self.repo.parent / "bin"
        bin_dir.mkdir()
        runs = self.repo.parent / "quarto-runs"
        fake = bin_dir / "quarto"
        fake.write_text(
            f"#!{sys.executable}\n"
            "import sys\n"
            f"with open({str(runs)!r}, 'a') as runs:\n"
            "    runs.write(' '.join(sys.argv[1:]) + '\\n')\n"
            "sys.exit(1)\n"
        )
        fake.chmod(0o755)
        self.write(
            "README.md", "[a](paper/_build/index.pdf) [b](paper/_build/supp.pdf)\n"
        )
        self.write("paper/_quarto.yml", "project:\n  output-dir: _build\n")
        for name in ("index", "supp"):
            self.write(f"paper/_build/{name}.pdf", "pdf old")
            os.utime(
                self.repo / f"paper/_build/{name}.pdf",
                ns=(1_000_000_000_000_000_000,) * 2,
            )
            self.write(f"paper/{name}.qmd", "new")
        env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}
        base = self.serve("--rebuild", env=env) + "/paper/_build/"
        for _ in range(3):
            for name in ("index.pdf", "supp.pdf"):
                self.assertEqual(self.get(base + name)[2], "pdf old")
                self.assertEqual(self.finished_rebuild(base + name)["state"], "failed")
        # One run: the command failed on these inputs, so the second PDF's
        # request reports that failure instead of running it again.
        self.assertEqual(runs.read_text().count("render --to pdf"), 1)

    def test_unreceipted_quarto_output_rebuilds_with_quarto_render(self) -> None:
        # A stand-in `quarto` that renders the project's HTML from index.qmd.
        bin_dir = self.repo.parent / "bin"
        bin_dir.mkdir()
        fake = bin_dir / "quarto"
        fake.write_text(
            f"#!{sys.executable}\n"
            "import pathlib, sys\n"
            "assert sys.argv[1:] == ['render', '--to', 'html'], sys.argv\n"
            "text = pathlib.Path('index.qmd').read_text()\n"
            "pathlib.Path('_build/index.html').write_text(\n"
            "    f'<html><head></head><body>{text}</body></html>')\n"
        )
        fake.chmod(0o755)
        self.write("README.md", "[paper](paper/_build/index.html)\n")
        self.write("paper/_quarto.yml", "project:\n  output-dir: _build\n")
        self.write(
            "paper/_build/index.html", "<html><head></head><body>old</body></html>"
        )
        self.write("paper/index.qmd", "new")
        os.utime(
            self.repo / "paper/_build/index.html", ns=(1_000_000_000_000_000_000,) * 2
        )
        env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}
        base = self.serve("--rebuild", env=env)
        url = base + "/paper/_build/index.html"
        stale = json.loads(self.get(url + "?repo-view=fresh")[2])["stale"]
        self.assertTrue(stale["rebuild"])
        self.assertEqual(stale["hint"], "quarto render --to html")
        status, body = self.post_rebuild(url)
        self.assertEqual(status, 200, body)
        self.assertIn(json.loads(body)["state"], ("running", "done"))
        self.assertEqual(self.finished_rebuild(url)["state"], "done")
        self.assertIsNone(json.loads(self.get(url + "?repo-view=fresh")[2])["stale"])
        self.assertIn("new", self.get(url)[2])

    def test_slow_rebuild_answers_at_once_and_reports_progress_and_failure(
        self,
    ) -> None:
        # A stand-in `quarto` that takes a while and then fails.
        bin_dir = self.repo.parent / "bin"
        bin_dir.mkdir()
        fake = bin_dir / "quarto"
        fake.write_text(
            f"#!{sys.executable}\n"
            "import sys, time\n"
            "time.sleep(1.5)\n"
            "print('render broke')\n"
            "sys.exit(1)\n"
        )
        fake.chmod(0o755)
        self.write("README.md", "[paper](paper/_build/index.html)\n")
        self.write("paper/_quarto.yml", "project:\n  output-dir: _build\n")
        self.write(
            "paper/_build/index.html", "<html><head></head><body>old</body></html>"
        )
        self.write("paper/index.qmd", "new")
        os.utime(
            self.repo / "paper/_build/index.html", ns=(1_000_000_000_000_000_000,) * 2
        )
        env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}
        url = self.serve("--rebuild", env=env) + "/paper/_build/index.html"
        began = time.monotonic()
        status, body = self.post_rebuild(url)
        self.assertLess(time.monotonic() - began, 1.0)
        self.assertEqual(json.loads(body)["state"], "running", body)
        running = self.rebuild_status(url)
        self.assertEqual(running["state"], "running")
        self.assertGreaterEqual(running["elapsed"], 0)
        # A second request joins the run rather than starting another.
        self.assertEqual(json.loads(self.post_rebuild(url)[1])["state"], "running")
        finished = self.finished_rebuild(url)
        self.assertEqual(finished["state"], "failed", finished)
        self.assertIn("render broke", finished["log"])
        self.assertGreaterEqual(finished["seconds"], 1.0)
        self.assertIn("old", self.get(url)[2])

    def test_receipted_output_rebuilds_on_request_and_a_stale_pdf_when_opened(
        self,
    ) -> None:
        # A builder in the qmd-html shape: outputs plus a receipt carrying input
        # hashes and the `ya-artifact:v1` regenerate descriptor.
        self.write(
            "doc/build.py",
            "import hashlib, json, pathlib, sys\n"
            "home = pathlib.Path(__file__).parent\n"
            "text = (home / 'in.qmd').read_text()\n"
            "out = home / '_build'\n"
            "out.mkdir(exist_ok=True)\n"
            "(out / 'in.html').write_text(f'<html><head></head><body>{text}</body></html>')\n"
            "(out / 'in.pdf').write_text('pdf ' + text)\n"
            "ident = lambda p: {'path': str(p.relative_to(home)),\n"
            "    'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}\n"
            "command = {'cwd': str(home), 'argv': [sys.executable, str(home / 'build.py')],\n"
            "    'outputs': [str(out / n) for n in ('in.html', 'in.pdf', 'in.receipt.json')],\n"
            "    'timeoutSeconds': 30}\n"
            "receipt = {'root': str(home / 'in.qmd'), 'inputs': [ident(home / 'in.qmd')],\n"
            "    'output': ident(out / 'in.html'), 'pdf': ident(out / 'in.pdf'),\n"
            "    'artifact_metadata': {'regenerate': {'proposedRegistration': command}}}\n"
            "(out / 'in.receipt.json').write_text(json.dumps(receipt))\n",
        )
        self.write("doc/in.qmd", "first")
        self.write("README.md", "[html](doc/_build/in.html) [pdf](doc/_build/in.pdf)\n")
        build = [sys.executable, str(self.repo / "doc/build.py")]
        subprocess.run(build, check=True)
        base = self.serve("--rebuild")
        url = base + "/doc/_build/in.html"

        def fresh() -> dict:
            return json.loads(self.get(url + "?repo-view=fresh")[2])

        post = self.post_rebuild
        self.assertIsNone(fresh()["stale"])
        self.assertEqual(self.rebuild_status(url)["state"], "none")
        self.write("doc/in.qmd", "second")
        stale = fresh()["stale"]
        self.assertEqual(stale["input"], "doc/in.qmd")
        self.assertTrue(stale["rebuild"])
        status, body = post(url)
        self.assertEqual(status, 200, body)
        self.assertIn(json.loads(body)["state"], ("running", "done"))
        finished = self.finished_rebuild(url)
        self.assertEqual(finished["state"], "done", finished)
        self.assertGreaterEqual(finished["seconds"], 0)
        # Asking again once current starts nothing.
        self.assertEqual(json.loads(post(url)[1])["state"], "current")
        self.assertIsNone(fresh()["stale"])
        self.assertIn("second", self.get(url)[2])
        # A stale PDF opened on its own gets the old file and starts the build.
        self.write("doc/in.qmd", "third")
        pdf = base + "/doc/_build/in.pdf"
        self.assertEqual(self.get(pdf)[2], "pdf second")
        self.assertEqual(self.finished_rebuild(pdf)["state"], "done")
        self.assertEqual(self.get(pdf)[2], "pdf third")
        # Without --rebuild nothing runs.
        self.write("doc/in.qmd", "fourth")
        other = self.serve()
        self.assertFalse(
            json.loads(self.get(other + "/doc/_build/in.html?repo-view=fresh")[2])[
                "stale"
            ]["rebuild"]
        )
        self.assertEqual(post(other + "/doc/_build/in.html")[0], 409)
        self.assertEqual(self.get(other + "/doc/_build/in.pdf")[2], "pdf third")

    @unittest.skipUnless(HAS_PANDOC, "pandoc renders documents")
    def test_breadcrumbs_open_the_project_page_section_showing_a_directory(
        self,
    ) -> None:
        self.write("docs/sub/deep/note.md", "# Note\n")
        self.write(
            "scripts/dash.py",
            "def pages(root):\n    return {'index.html': '<html><head></head><body>"
            '<details data-repo-dir="docs" id="sec-docs"></details>'
            '<a href="docs/sub/deep/note.md">n</a></body></html>\'}\n',
        )
        self.git("add", ".")
        # docs is marked; deep is neither marked nor linked, so it opens the
        # section of its nearest marked ancestor; the root crumb opens the root.
        # (Whether sub is a servable listing yet depends on discovery order.)
        docs = ' / <a href="../../../index.html#sec-docs" data-repo-path="docs">docs</a> / '
        deep = ' / <a href="../../../index.html#sec-docs" data-repo-path="docs/sub/deep">deep</a> / <span tabindex="0" data-repo-path="docs/sub/deep/note.md">note.md</span>'
        base = self.serve("--pages", "scripts/dash.py:pages")
        status, _, page = self.get(base + "/docs/sub/deep/note.md")
        self.assertEqual(status, 200)
        for crumb in ('<a href="../../../" data-repo-path=".">demo</a>' + docs, deep):
            self.assertIn(crumb, page)
        done = self.run_script("build", "--pages", "scripts/dash.py:pages")
        self.assertEqual(done.returncode, 0, done.stderr)
        built = (self.repo / "_site/docs/sub/deep/note.md.html").read_text()
        # The build reaches the note straight from the page, never listing sub.
        static_crumbs = (
            '<a href="../../../index.html" data-repo-source="." data-repo-path=".">demo</a>' + docs
            + '<a href="../../../index.html#sec-docs" data-repo-path="docs/sub">sub</a>' + deep
        )  # fmt: skip
        self.assertIn(static_crumbs, built)

    @unittest.skipUnless(HAS_PANDOC, "pandoc renders documents")
    def test_symlinks_escaping_the_repository_are_never_served(self) -> None:
        secret = self.repo.parent / "secret.md"
        secret.write_text("# Secret outside the repository\n", encoding="utf-8")
        (self.repo / "docs/escape.md").symlink_to(secret)
        (self.repo / "docs/away").symlink_to(self.repo.parent, target_is_directory=True)
        (self.repo / "docs/inside.md").symlink_to(self.repo / "docs/other.md")
        self.write(
            "docs/other.md",
            "# Other\n\n[escape](escape.md) [away](away/secret.md) [inside](inside.md)\n",
        )
        base = self.serve()
        self.assertEqual(self.get(base + "/docs/escape.md")[0], 404)
        self.assertEqual(self.get(base + "/docs/away/secret.md")[0], 404)
        self.assertEqual(self.get(base + "/docs/inside.md")[0], 200)
        built = self.run_script("build")
        self.assertEqual(built.returncode, 0, built.stderr)
        published = "".join(
            path.read_text(errors="replace")
            for path in (self.repo / "_site").rglob("*")
            if path.is_file()
        )
        self.assertNotIn("Secret outside", published)
        self.assertTrue((self.repo / "_site/docs/inside.md.html").is_file())

    def test_enable_declares_the_app_without_clobbering_one(self) -> None:
        self.write(
            ".project-template/app.json",
            json.dumps({"kind": "static", "dir": "dist", "setup": ["x"]}),
        )
        refused = self.run_script("enable")
        self.assertNotEqual(refused.returncode, 0)
        self.assertIn("--replace", refused.stderr)
        enabled = self.run_script("enable", "--replace", "--", "--root", "docs")
        self.assertEqual(enabled.returncode, 0, enabled.stderr)
        app = json.loads((self.repo / ".project-template/app.json").read_text())
        self.assertEqual(app["setup"], ["x"])
        self.assertEqual(app["viewAudience"], "public")
        self.assertEqual(app["fileLinks"], {})
        service = app["service"]
        self.assertEqual(
            service["where"], {"kind": "process", "cwd": ".", "entry": "/"}
        )
        self.assertNotIn(
            "basePathEnv", service["serving"]
        )  # readable paths, not /p/<token>/
        self.assertEqual(service["start"]["argv"][2:], ["serve", "--root", "docs"])


class RepoViewCompositionTest(unittest.TestCase):
    @unittest.skipUnless(HAS_PANDOC, "pandoc renders documents")
    def test_created_project_builds_its_view_without_this_checkout(self) -> None:
        library = TemplateLibrary(LIBRARY.parent, LIBRARY.name)
        page = json.loads((LIBRARY / "templates/web-page/template.json").read_text())
        page.update(id="web-page-view", extends=[*page["extends"], "repo-view"])
        library.nodes["web-page-view"] = page
        library.directories["web-page-view"] = LIBRARY / "templates/web-page"
        composition = library.compose("web-page-view")
        self.assertIn(
            "instructions/repo-view.md", composition.files["AGENTS.md"].content.decode()
        )
        with tempfile.TemporaryDirectory(prefix="repo-view-created-") as temporary:
            project = materialize(
                composition, Path(temporary) / "made", "Made", "A page with a view"
            )
            subprocess.run(["git", "init", "-q", str(project)], check=True)
            built = subprocess.run(
                [str(project / "scripts/repo_view.py"), "build"],
                check=False,
                cwd=project,
                capture_output=True,
                text=True,
            )
            self.assertEqual(built.returncode, 0, built.stderr)
            self.assertTrue((project / "_site/index.html").is_file())


if __name__ == "__main__":
    unittest.main()
