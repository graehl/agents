# Retrospective Adaptation — empirical study of `/retro` on coding-agent harnesses

Read method: full read of the committed Markdown extract (all 191 lines), 2026-11-29 (4-neon).
Full text: [HTML](https://arxiv.org/html/2610.34938v1) ·
[PDF](https://arxiv.org/pdf/2610.34938) ·
[local extract](../related-work/extract/treude2026retro/html/2610.34938.md).
arXiv 2610.34938v1 (2026-10-26). Christoph Treude, Sebastian Baltes.

**What it is.** An empirical study of human-curated retrospective harness evolution using `/retro` (a skill that reviews a completed Claude Code session and proposes harness edits to `CLAUDE.md`, hooks, lint/CI config, or helper scripts) (`2610.34938.md:24, 36`). Unlike benchmark-wide aggregate scores, it evaluates **individual adaptations one at a time** on later issues in the same repository (5 original vs 5 adapted fresh sessions per transfer event, plus unrelated control tasks) (`:46-48`).

**Evidence and regime** (`single-source`, Claude Code 2.1.295 + Opus 5.5 on 30 SWE-bench Verified issues across Django, SymPy, Matplotlib, Astropy, Sphinx, pytest):
- *Proposal coding (RQ1, 125 proposals across 30 sessions, `:52-69`):* 101 experience-driven, 19 prior-driven, 5 weak. Executable checks were the most common mechanism (38/125), but **18 of 43 lint-related proposals were prior-driven** (recommended regardless of session events because the skill treated missing pre-commit/CI as a finding), and **29 of 38 executable checks could not even report failure** in the task environment (missing tools or commit hooks that never fired).
- *Transfer results (RQ2, 12 implemented adaptations across 13 transfer events, 7 informative where $\ge 3/5$ original sessions encountered the problem, Table II, `:71-160`):*
  - **Covered encountered instances (2/7):** SymPy `CLAUDE.md` naming `bin/test` (5/5 → 0/5 wasted `pytest` attempts); Astropy 3-test known-failures file (3/5 → 0/5 redundant baseline comparisons).
  - **Did not cover encountered instances (5/7):** 4 showed **zero reduction** (5/5 → 5/5 or 4/5 → 4/4) because later sessions hit *other* failing tests outside the narrow list; 1 reduced 5/5 → 2/5.
  - **Harm on unrelated control tasks (`:77, 158`):** One Sphinx known-failures file told Claude Code to treat unlisted failures as caused by its own edits; on an unrelated control issue, **4/5 adapted sessions ran baseline comparisons vs 0/5 original** (median elapsed time jumped **82s → 245s**). Bundling a CI lint check into SymPy's `CLAUDE.md` raised median elapsed time **88s → 156s** with no task-success gain.

**Limitations / what it does not show.** Small N (5 sessions per arm, 7 informative events), single model/harness (Opus 5.5 / Claude Code), targeted issue selection for transfer events (`:164`).

**Relevance to `~/agents` boot triage & harness evolution.** Concrete empirical proof of why incident-driven rule accretion fails: (1) retrospective skills generate prior-driven bloat unless grounded in observed session failures; (2) single-incident narrow patches ("known-failures lists") fail to generalize and actively **add work on unrelated tasks** when phrased with closed-world assumptions; (3) evaluation must track three separate steps — *problem encountered*, *adaptation consulted*, and *behavior changed* — plus control-task overhead, and must include a retirement/pruning loop.
