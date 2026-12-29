#!/usr/bin/env python3
"""Behavioral CLI tests for scripts/people (auto-synced SQLite index)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "people"


def _run_people(
    *args: str,
    global_dir: Path,
    project_dir: Path | None = None,
    db_path: Path,
    rolodex: Path | None = None,
) -> subprocess.CompletedProcess[str]:
    cmd = [
        sys.executable,
        str(SCRIPT),
        "--global-dir",
        str(global_dir),
        "--db",
        str(db_path),
    ]
    cmd.extend(["--project-dir", str(project_dir or global_dir)])
    cmd.extend(args)
    env = os.environ.copy()
    env["ACLI_QUIET"] = "1"
    env["AGENTS_ROLODEX"] = str(rolodex or global_dir / "no-rolodex")
    return subprocess.run(cmd, capture_output=True, text=True, env=env, check=False)


def _seed_tree(root: Path) -> None:
    (root / "people").mkdir(parents=True, exist_ok=True)
    (root / "fields").mkdir(parents=True, exist_ok=True)
    (root / "people" / "README.md").write_text("# ignored readme\n", encoding="utf-8")
    (root / "people" / "carl-shulman.local.md").write_text(
        "private rider ignored\n", encoding="utf-8"
    )
    (root / "fields" / "ai-futures.md").write_text(
        """---
name: AI Futures
gloss: "Long-horizon analysis of advanced AI trajectories and takeoff."
aliases: [AI macrostrategy, transformative AI]
---

# AI Futures
""",
        encoding="utf-8",
    )
    (root / "people" / "dwarkesh-patel.md").write_text(
        """---
name: Dwarkesh Patel
anchor: "Long-form AI/history interviewer surfacing high-signal thinkers"
aliases: [Dwarkesh, "@dwarkesh_sp"]
origin: user-seeded
status: seed
attribution: direct
links:
  - target: carl-shulman
    rel: interviewed
    note: "Dwarkesh Podcast AI takeoff series"
traits:
  communicator: "Deep preparation draws concrete reasoning from guests."
---

# Dwarkesh Patel
""",
        encoding="utf-8",
    )
    (root / "people" / "carl-shulman.md").write_text(
        """---
name: Carl Shulman
anchor: "Futurist thinker analyzing AI takeoff and economics from first principles"
aliases: [Shulman]
origin: user-seeded
status: seed
attribution: direct
fields:
  - field: ai-futures
    role: works_in
traits:
  sharp: "Tight quantitative back-of-the-envelope reasoning."
  intuition: "Cross-domain strategic framing of compute and labor."
---

# Carl Shulman

Notes on intelligence explosion economics.
""",
        encoding="utf-8",
    )
    (root / "people" / "jose-garcia.md").write_text(
        """---
name: José García
anchor: "Optimizer geometry researcher focused on modular norms"
aliases: [J. Garcia, "Pepe"]
origin: agent-surfaced
status: provisional
attribution: inferred (first author)
fields:
  - field: ai-futures
    role: skeptic_of
traits:
  honest: "Reports negative ablations upfront."
---

# José García
""",
        encoding="utf-8",
    )


def test_find_typo_diacritic_clue_and_bidirectional_links(tmp_path: Path) -> None:
    g = tmp_path / "global"
    db = tmp_path / "cache.sqlite"
    _seed_tree(g)

    # Typo / misremembered name matches Carl Shulman AND surfaces incoming one-sided link from Dwarkesh.
    proc = _run_people("find", "carl scluman", "--json", global_dir=g, db_path=db)
    assert proc.returncode == 0, proc.stderr
    data: dict[str, Any] = json.loads(proc.stdout)
    assert data["matches"][0]["slug"] == "carl-shulman"
    assert data["matches"][0]["match_kind"] == "near"
    assert data["matches"][0]["score"] >= 0.75
    linked_slugs = {lp["slug"] for lp in data["matches"][0]["linked_people"]}
    assert "dwarkesh-patel" in linked_slugs
    assert "jose-garcia" in linked_slugs  # shared ai-futures field neighbor

    # Diacritic-folded name lookup.
    proc_dia = _run_people("find", "jose garcia", "--json", global_dir=g, db_path=db)
    assert proc_dia.returncode == 0
    dia_data = json.loads(proc_dia.stdout)
    assert dia_data["matches"][0]["slug"] == "jose-garcia"
    assert dia_data["matches"][0]["match_kind"] == "exact"

    # FTS clue search over body text.
    proc_clue = _run_people(
        "find", "intelligence explosion", "--json", global_dir=g, db_path=db
    )
    assert proc_clue.returncode == 0
    clue_data = json.loads(proc_clue.stdout)
    assert any(m["slug"] == "carl-shulman" for m in clue_data["matches"])


def test_project_override_and_incremental_sync(tmp_path: Path) -> None:
    g = tmp_path / "global"
    p = tmp_path / "project"
    db = tmp_path / "cache.sqlite"
    _seed_tree(g)
    (p / "people").mkdir(parents=True)

    # Project overrides global on slug collision and adds a project-only person.
    override_file = p / "people" / "carl-shulman.md"
    override_file.write_text(
        """---
name: Carl Shulman
anchor: "Project-specific override anchor for Carl"
origin: user-seeded
status: vetted
---

# Carl Shulman
""",
        encoding="utf-8",
    )
    (p / "people" / "alice-local.md").write_text(
        """---
name: Alice Local
anchor: "Internal project lead for speech alignment"
origin: user-seeded
status: vetted
---

# Alice Local
""",
        encoding="utf-8",
    )

    proc = _run_people(
        "show", "carl-shulman", "--json", global_dir=g, project_dir=p, db_path=db
    )
    assert proc.returncode == 0
    rec = json.loads(proc.stdout)
    assert rec["scope"] == "project"
    assert rec["anchor"] == "Project-specific override anchor for Carl"

    proc_local = _run_people(
        "find", "alice local", "--json", global_dir=g, project_dir=p, db_path=db
    )
    assert proc_local.returncode == 0
    assert json.loads(proc_local.stdout)["matches"][0]["scope"] == "project"

    # Updating file mtime/content syncs automatically; deleting override restores global.
    time.sleep(0.01)
    override_file.unlink()
    proc_restored = _run_people(
        "show", "carl-shulman", "--json", global_dir=g, project_dir=p, db_path=db
    )
    assert proc_restored.returncode == 0
    restored = json.loads(proc_restored.stdout)
    assert restored["scope"] == "global"
    assert "first principles" in restored["anchor"]


def test_show_text_missing_hint_graph_list_and_floorplan(tmp_path: Path) -> None:
    g = tmp_path / "global"
    db = tmp_path / "cache.sqlite"
    _seed_tree(g)

    # show --text must not crash on missing match_kind/score.
    proc_text = _run_people(
        "show", "dwarkesh-patel", "--text", global_dir=g, db_path=db
    )
    assert proc_text.returncode == 0, proc_text.stderr
    assert "Dwarkesh Patel" in proc_text.stdout

    # Missing slug exits 4 with near-match hint.
    proc_miss = _run_people("show", "carl-scluman", "--json", global_dir=g, db_path=db)
    assert proc_miss.returncode == 4
    assert "carl-shulman" in proc_miss.stderr

    # Recursive graph traversal reaches hop 0 -> 1 -> 2 safely.
    proc_graph = _run_people(
        "graph", "dwarkesh-patel", "--hops", "2", "--json", global_dir=g, db_path=db
    )
    assert proc_graph.returncode == 0
    graph = json.loads(proc_graph.stdout)
    by_slug = {n["slug"]: n["hop"] for n in graph["nodes"]}
    assert by_slug["dwarkesh-patel"] == 0
    assert by_slug["carl-shulman"] == 1
    assert by_slug["ai-futures"] == 2

    # list --trait restricts to people matching that trait (never leaking fields);
    # --json emits JSONL (one record per line per acli contract).
    proc_list = _run_people(
        "list", "--trait", "honest", "--json", global_dir=g, db_path=db
    )
    assert proc_list.returncode == 0
    rows = [json.loads(line) for line in proc_list.stdout.splitlines() if line.strip()]
    assert [r["slug"] for r in rows] == ["jose-garcia"]

    proc_all = _run_people(
        "list", "--kind", "person", "--json", global_dir=g, db_path=db
    )
    assert proc_all.returncode == 0
    all_rows = [
        json.loads(line) for line in proc_all.stdout.splitlines() if line.strip()
    ]
    assert [r["slug"] for r in all_rows] == [
        "carl-shulman",
        "dwarkesh-patel",
        "jose-garcia",
    ]

    # floorplan groups fielded people and unfielded hubs cleanly.
    proc_fp = _run_people("floorplan", "--json", global_dir=g, db_path=db)
    assert proc_fp.returncode == 0
    fp = json.loads(proc_fp.stdout)
    assert [f["slug"] for f in fp["fields"]] == ["ai-futures"]
    assert [u["slug"] for u in fp["unfielded_people"]] == ["dwarkesh-patel"]


def test_lint_and_survey_match(tmp_path: Path) -> None:
    g = tmp_path / "global"
    db = tmp_path / "cache.sqlite"
    _seed_tree(g)

    assert _run_people("lint", "--json", global_dir=g, db_path=db).returncode == 0

    # Add broken dossier with missing anchor, dangling link, and colliding alias.
    (g / "people" / "broken-person.md").write_text(
        """---
name: Broken Person
aliases: [Shulman]
fields:
  - field: nonexistent-field
    role: works_in
links:
  - target: ghost-person
    rel: referred_by
---
""",
        encoding="utf-8",
    )
    proc_lint = _run_people("lint", "--json", global_dir=g, db_path=db)
    assert proc_lint.returncode == 3
    issues = json.loads(proc_lint.stdout)["issues"]
    msgs = " | ".join(i["message"] for i in issues)
    assert "missing `anchor`" in msgs
    assert "nonexistent-field" in msgs
    assert "ghost-person" in msgs
    assert "colliding folded alias" in msgs

    # survey-match finds fuzzy/exact author hits from papers.yaml.
    survey_dir = tmp_path / "survey"
    (survey_dir / "related-work").mkdir(parents=True)
    (survey_dir / "related-work" / "papers.yaml").write_text(
        """papers:
  - key: shulman2026takeoff
    title: "Takeoff Economics Revisited"
    authors:
      - Carl Scluman
      - Unknown Coauthor
  - key: other2026
    title: "Unrelated Paper"
    authors: ["Nobody Tracked"]
""",
        encoding="utf-8",
    )
    proc_sm = _run_people(
        "survey-match", str(survey_dir), "--json", global_dir=g, db_path=db
    )
    assert proc_sm.returncode == 0, proc_sm.stderr
    sm = json.loads(proc_sm.stdout)
    assert sm["papers_scanned"] == 2
    assert len(sm["matched_papers"]) == 1
    assert sm["matched_papers"][0]["key"] == "shulman2026takeoff"
    author = sm["matched_papers"][0]["matched_authors"][0]
    assert author["slug"] == "carl-shulman" and author["match"] == "near"


def test_live_repo_lint_clean(tmp_path: Path) -> None:
    db = tmp_path / "live.sqlite"
    proc = _run_people("lint", "--text", global_dir=REPO_ROOT, db_path=db)
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_graph_prefix_slugs_and_kind_disambiguation(tmp_path: Path) -> None:
    g = tmp_path / "global"
    db = tmp_path / "cache.sqlite"
    _seed_tree(g)
    (g / "fields" / "ai-futures-research.md").write_text(
        """---
name: AI Futures Research
gloss: "Sub-field of AI futures with prefix-colliding slug."
parents: [ai-futures]
---
""",
        encoding="utf-8",
    )
    # Same slug as field:ai-futures on a person to test --kind disambiguation.
    (g / "people" / "ai-futures.md").write_text(
        """---
name: AI Futures Collective
anchor: "Org-like entry colliding with field slug"
origin: user-seeded
status: seed
---
""",
        encoding="utf-8",
    )

    proc = _run_people(
        "graph",
        "ai-futures-research",
        "--hops",
        "2",
        "--json",
        global_dir=g,
        db_path=db,
    )
    assert proc.returncode == 0, proc.stderr
    graph = json.loads(proc.stdout)
    nodes = {(n["kind"], n["slug"]): n["hop"] for n in graph["nodes"]}
    assert nodes[("field", "ai-futures-research")] == 0
    assert nodes[("field", "ai-futures")] == 1
    assert nodes[("person", "carl-shulman")] == 2

    # --kind field reaches field:ai-futures despite person:ai-futures collision.
    proc_field = _run_people(
        "graph",
        "ai-futures",
        "--kind",
        "field",
        "--hops",
        "1",
        "--json",
        global_dir=g,
        db_path=db,
    )
    assert proc_field.returncode == 0
    assert json.loads(proc_field.stdout)["root"] == "field:ai-futures"


def test_single_token_exact_vs_partial_and_incoming_link_direction(
    tmp_path: Path,
) -> None:
    g = tmp_path / "global"
    db = tmp_path / "cache.sqlite"
    _seed_tree(g)
    (g / "people" / "alice-john.md").write_text(
        """---
name: Alice John
anchor: "Researcher whose surname is John"
origin: user-seeded
status: seed
---
""",
        encoding="utf-8",
    )
    (g / "people" / "john.md").write_text(
        """---
name: John
anchor: "Mononymous person named John"
origin: user-seeded
status: seed
---
""",
        encoding="utf-8",
    )

    proc = _run_people("find", "john", "--json", global_dir=g, db_path=db)
    assert proc.returncode == 0
    matches = json.loads(proc.stdout)["matches"]
    assert matches[0]["slug"] == "john"
    assert matches[0]["match_kind"] == "exact"
    alice = next(m for m in matches if m["slug"] == "alice-john")
    assert alice["match_kind"] == "near"
    assert alice["score"] < 1.0

    # One-sided outgoing link dwarkesh -> interviewed -> carl renders as `<- interviewed` on carl.
    proc_txt = _run_people("find", "carl shulman", "--text", global_dir=g, db_path=db)
    assert proc_txt.returncode == 0
    assert "Dwarkesh Patel (<- interviewed:" in proc_txt.stdout


def test_frontmatter_edge_cases_lint_paths_and_in_place_edit(tmp_path: Path) -> None:
    g = tmp_path / "global"
    db = tmp_path / "cache.sqlite"
    _seed_tree(g)
    # 0-indented block list, URL alias, 3-space continuation, empty {}.
    edge_file = g / "people" / "yaml-edge.md"
    edge_file.write_text(
        """---
name: Yaml Edge
anchor: "Tests non-standard but valid YAML frontmatter"
aliases:
  - https://example.com/edge
links:
- target: carl-shulman
  rel: collaborates_with
  note: "Zero-indented block item"
fields:
 - field: ai-futures
   role: works_in
traits: {}
origin: user-seeded
status: seed
---
""",
        encoding="utf-8",
    )
    proc_show = _run_people("show", "yaml-edge", "--json", global_dir=g, db_path=db)
    assert proc_show.returncode == 0, proc_show.stderr
    rec = json.loads(proc_show.stdout)
    assert "https://example.com/edge" in rec["aliases"]
    assert rec["fields"][0]["slug"] == "ai-futures"
    assert any(lp["slug"] == "carl-shulman" for lp in rec["linked_people"])
    assert _run_people("lint", "--json", global_dir=g, db_path=db).returncode == 0

    # In-place edit updates synced index automatically on next query.
    time.sleep(0.02)
    edge_file.write_text(
        """---
name: Yaml Edge
anchor: "Updated anchor after in-place modification"
origin: bogus-origin
status: seed
links:
  - slug: wrong-key
traits:
  nonexistent_axis: "bad"
---
""",
        encoding="utf-8",
    )
    proc_updated = _run_people("show", "yaml-edge", "--json", global_dir=g, db_path=db)
    assert proc_updated.returncode == 0
    assert (
        json.loads(proc_updated.stdout)["anchor"]
        == "Updated anchor after in-place modification"
    )
    proc_lint = _run_people("lint", "--json", global_dir=g, db_path=db)
    assert proc_lint.returncode == 3
    issues = json.loads(proc_lint.stdout)["issues"]
    msgs = " | ".join(i["message"] for i in issues)
    assert "malformed `links` entry" in msgs
    assert "unknown trait axis `nonexistent_axis`" in msgs
    assert "unexpected `origin`" in msgs
    assert all(i["path"] for i in issues if i["node"] == "person:yaml-edge")


def test_apostrophes_inside_plain_values_are_text(tmp_path: Path) -> None:
    g = tmp_path / "global"
    db = tmp_path / "cache.sqlite"
    _seed_tree(g)
    person = g / "people/pat-obrien.md"
    person.write_text(
        "---\nname: Pat O'Brien\naliases: [O'Brien, Patster, 'Quoted, Alias']\n"
        "anchor: Xu's hook # comment\n---\n\nBody.\n",
        encoding="utf-8",
    )
    for query in ("Patster", "O'Brien", "Quoted, Alias"):
        proc = _run_people("find", query, "--json", global_dir=g, db_path=db)
        top = json.loads(proc.stdout)["matches"][0]
        assert (top["slug"], top["score"]) == ("pat-obrien", 1.0), query
    assert "# comment" not in proc.stdout and "Xu's hook" in proc.stdout


def test_survey_match_parenthetical_acli_errors_xdg_and_corrupt_db(
    tmp_path: Path,
) -> None:
    g = tmp_path / "global"
    db = tmp_path / "cache.sqlite"
    _seed_tree(g)

    # Parenthetical suffix in author name + FTS shadowing immunity.
    survey_dir = tmp_path / "survey2"
    survey_dir.mkdir()
    (survey_dir / "papers.yaml").write_text(
        """papers:
  - key: shulman2026paren
    title: "Takeoff with Parenthetical Author"
    authors:
      - Carl Shulman (Epoch)
      - J
""",
        encoding="utf-8",
    )
    proc_sm = _run_people(
        "survey-match", str(survey_dir), "--json", global_dir=g, db_path=db
    )
    assert proc_sm.returncode == 0, proc_sm.stderr
    sm = json.loads(proc_sm.stdout)
    matched = sm["matched_papers"][0]["matched_authors"]
    assert [(m["slug"], m["match"]) for m in matched] == [("carl-shulman", "exact")]

    # Corrupt SQLite cache self-heals on next query.
    db.write_bytes(b"not a valid sqlite database!!!")
    proc_heal = _run_people("find", "carl shulman", "--json", global_dir=g, db_path=db)
    assert proc_heal.returncode == 0, proc_heal.stderr
    assert json.loads(proc_heal.stdout)["matches"][0]["slug"] == "carl-shulman"

    # --toon exits 2 with acli JSON error envelope (no traceback); --limit -1 exits 2.
    proc_toon = _run_people("find", "carl", "--toon", global_dir=g, db_path=db)
    assert proc_toon.returncode == 2
    assert "Traceback" not in proc_toon.stderr
    assert json.loads(proc_toon.stderr.strip().splitlines()[-1])["ok"] is False

    proc_lim = _run_people("find", "carl", "--limit", "-1", global_dir=g, db_path=db)
    assert proc_lim.returncode == 2

    # --md falls back cleanly to text renderer via acli.emit.
    proc_md = _run_people("find", "carl shulman", "--md", global_dir=g, db_path=db)
    assert proc_md.returncode == 0
    assert "Carl Shulman" in proc_md.stdout

    # Empty XDG_CACHE_HOME="" falls back to HOME/.cache, never cwd.
    fake_home = tmp_path / "fakehome"
    fake_home.mkdir()
    cwd_dir = tmp_path / "cwd"
    cwd_dir.mkdir()
    env = os.environ.copy()
    env["ACLI_QUIET"] = "1"
    env["XDG_CACHE_HOME"] = ""
    env["AGENTS_ROLODEX"] = str(tmp_path / "no-rolodex")
    env["HOME"] = str(fake_home)
    proc_xdg = subprocess.run(
        [sys.executable, str(SCRIPT), "--global-dir", str(g), "lint", "--json"],
        cwd=cwd_dir,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert proc_xdg.returncode == 0, proc_xdg.stderr
    assert not (cwd_dir / "agents").exists()
    assert list((fake_home / ".cache" / "agents" / "people").glob("*.sqlite"))


def test_private_rolodex_is_searched_but_kept_out_of_public_use(
    tmp_path: Path,
) -> None:
    g, rolodex = tmp_path / "global", tmp_path / "rolodex"
    db = tmp_path / "cache.sqlite"
    _seed_tree(g)
    (rolodex / "people").mkdir(parents=True)
    (rolodex / "people" / "ann-example.md").write_text(
        """---
name: Ann Example
anchor: "Works on the release tooling"
aliases: [aexample]
---
""",
        encoding="utf-8",
    )

    def find(*flags: str) -> list[dict[str, Any]]:
        proc = _run_people(
            *flags,
            "find",
            "aexample",
            "--json",
            global_dir=g,
            db_path=db,
            rolodex=rolodex,
        )
        assert proc.returncode == 0, proc.stderr
        return json.loads(proc.stdout)["matches"]

    assert (find()[0]["slug"], find()[0]["scope"]) == ("ann-example", "private")
    assert db.stat().st_mode & 0o077 == 0
    assert all(m["slug"] != "ann-example" for m in find("--public"))

    tracked = g / "people" / "carl-shulman.md"
    text = tracked.read_text(encoding="utf-8")
    link = "links:\n  - target: ann-example\n    rel: colleague\ntraits:"
    tracked.write_text(text.replace("traits:", link, 1), encoding="utf-8")
    proc = _run_people("lint", "--text", global_dir=g, db_path=db, rolodex=rolodex)
    assert proc.returncode == 3
    assert "tracked colleague link names private person:ann-example" in proc.stdout


def test_private_text_is_marked_wherever_it_appears(tmp_path: Path) -> None:
    g, rolodex = tmp_path / "global", tmp_path / "rolodex"
    _seed_tree(g)
    (rolodex / "people").mkdir(parents=True)
    entry = """---
name: Ann Example
anchor: "Works on the release tooling"
links:
  - target: carl-shulman
    rel: colleague
    note: "Met at a review"
---
"""
    (rolodex / "people" / "ann-example.md").write_text(entry, encoding="utf-8")
    papers = tmp_path / "papers.yaml"
    papers.write_text(
        "papers:\n  - key: a\n    title: T\n    authors: [Ann Example]\n",
        encoding="utf-8",
    )

    def run(*argv: str, code: int = 0) -> str:
        proc = _run_people(
            *argv, global_dir=g, db_path=tmp_path / "cache.sqlite", rolodex=rolodex
        )
        assert proc.returncode == code, proc.stdout + proc.stderr
        return proc.stdout

    for argv in (
        ("show", "carl-shulman"),
        ("graph", "carl-shulman"),
        ("floorplan",),
        ("survey-match", str(papers)),
    ):
        private = [ln for ln in run(*argv, "--text").splitlines() if "Ann Ex" in ln]
        assert private and all("[private]" in line for line in private), argv
    # The note is private although the person it is about is not.
    outgoing = run("show", "ann-example", "--text").splitlines()
    assert all("[private]" in ln for ln in outgoing if "Met at a review" in ln)
    graph = json.loads(run("graph", "carl-shulman", "--json"))
    scopes = {n["slug"]: n["scope"] for n in graph["nodes"]}
    assert (scopes["ann-example"], scopes["carl-shulman"]) == ("private", "global")
    assert {e["scope"] for e in graph["edges"] if "ann-example" in e["src"]} == {
        "private"
    }

    # A private entry may shadow a tracked one that tracked files link to.
    linked = json.loads(run("--public", "graph", "carl-shulman", "--json"))["edges"]
    kind, slug = next(
        e["dst"] for e in linked if e["src"] == "person:carl-shulman"
    ).split(":")
    folder = rolodex / {"person": "people", "field": "fields"}[kind]
    folder.mkdir(exist_ok=True)
    label = "anchor" if kind == "person" else "gloss"
    (folder / f"{slug}.md").write_text(
        f"---\nname: Shadow\n{label}: private notes\n---\n", encoding="utf-8"
    )
    lint = _run_people(
        "lint", "--text", global_dir=g, db_path=tmp_path / "c.sqlite", rolodex=rolodex
    )
    assert "names private" not in lint.stdout
