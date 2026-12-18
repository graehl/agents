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
) -> subprocess.CompletedProcess[str]:
    cmd = [
        sys.executable,
        str(SCRIPT),
        "--global-dir",
        str(global_dir),
        "--db",
        str(db_path),
    ]
    if project_dir is not None:
        cmd.extend(["--project-dir", str(project_dir)])
    cmd.extend(args)
    env = os.environ.copy()
    env["ACLI_QUIET"] = "1"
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
    assert sm["matched_papers"][0]["matched_authors"][0]["slug"] == "carl-shulman"


def test_live_repo_lint_clean(tmp_path: Path) -> None:
    db = tmp_path / "live.sqlite"
    proc = _run_people("lint", "--text", global_dir=REPO_ROOT, db_path=db)
    assert proc.returncode == 0, proc.stdout + proc.stderr
