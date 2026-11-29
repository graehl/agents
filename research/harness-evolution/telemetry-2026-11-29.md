# Boot Subsequent-Use Telemetry (Slice 1, 2026-11-29)

Read-only tool-call-only scan over the last 45 days of local harness
transcripts (`~/.claude/projects`, `~/.codex/sessions`,
`~/.gemini/antigravity-cli/brain`), excluding the current session and excluding
system-prompt / boot-injection text (matching only actual tool-call arguments).

- **Window:** 45 days ending 2026-11-29
- **Sessions scanned:** **413** (`claude`: 196, `codex`: 192, `agy`: 25)
- **Method:** `research/harness-evolution/methodology.md` § Loop A (subsequent-use
  rate \(1 - r_{\mathrm{no\text{-}use}}\), motivated by `zhang2026rsitax` and
  `tam2026autoresearchharness`).

## Key findings

1. **Severe long-tail bloat in `## Activity routes` (8,531 B, 85 topics):**
   - **19 / 85 topics (22.4%)** had **zero** tool-call reads across all 413
     sessions: `agent-guard`, `blog-post-writing`, `degradation-injection`,
     `doubt-skill`, `intervention-needles`, `paper-attractiveness`,
     `paper-reviewer`, `pareto-figures`, `plan-grilling`, `provenance-tracking`,
     `research-blog-writing`, `result-visualization-templates`, `runs-ledger`,
     `story-project-layout`, `story-writing`, `ui-verification`, `verify`,
     `web-digest`, `workflow-tags`.
   - **51 / 85 topics (60.0%)** had \(\le 4\) reads (<1.0% of sessions).
   - **Top 14 topics** (\(\ge 3.5\%\) of sessions): `commits` (59, 14.3%),
     `testing` (49, 11.9%), `agent-instructions` (42, 10.2%), `python` (31,
     7.5%), `software-aesthetic` (26, 6.3%), `design-thinking` (24, 5.8%),
     `topic-doc-format` (24, 5.8%), `glossary` (21, 5.1%), `ui-testing` (21,
     5.1%), `helper-scripts` (18, 4.4%), `handoffs` (17, 4.1%),
     `evidence-ledger` (16, 3.9%), `research-survey` (16, 3.9%), `agentctl`
     (15, 3.6%).
2. **2-level domain routers already work reliably:** `RUNS.md` (41 sessions,
   9.9%) and `RESEARCH.md` (40 sessions, 9.7%) are read at ~10% overall (~16–20%
   of Claude/`agy` sessions), validating replacing the flat 85-row `Activity
   routes` block with a compact 2-level router pointing to `GLOSSARY.agents.md`
   and domain indices.
3. **Codex truncation / low-invocation signal:** Across 192 Codex sessions,
   `commits.md` (2), `testing.md` (2), `agentctl` (2), `PROGRAM.md` (2), and
   `RESEARCH.md` (1) fired far less often than in Claude/agy — consistent with
   `AGENTS.boot.codex.md` (79.9 KB) exceeding Codex's 32 KiB
   `project_doc_max_bytes` limit (plus non-interactive Codex batch/annotation
   runs). Driving compiled single-file boots below 24 KB fixes the truncation
   side directly.
4. **High-use vs ultra-low-use boot mechanisms:**
   - *High-use (keep crisp in Tier 0):* `agentctl` (172, 41.6%),
     `AGENTS.local.md` (96, 23.2%), `PROGRAM.md` (90, 21.8%), `duckdb` (77,
     18.6%), `GLOSSARY.md` (76, 18.4%), `GLOSSARY.agents.md` (64, 15.5%),
     `RUNS.md` (41, 9.9%), `RESEARCH.md` (40, 9.7%), `related-work` (32, 7.7%),
     `TOPICS.md` (28, 6.8%), `build-boot` (21, 5.1%), `review-due` (17, 4.1%),
     `REVIEWS.md` (12, 2.9%), `handoff-age` (12, 2.9%).
   - *Ultra-low-use (relocate prose to Tier 1 behind 1-line triggers):*
     `feature-branch.md` (1, 0.2%), `marker-pdf` (1, 0.2%), `vendor-skill` (3,
     0.7%), `skills/code-map` (0), `skills/others` (0), `skills/doubt` (2),
     `skills/tool-surprises` (2), `skills/not-ai` (2), `AGENTS/*.md` slow-path
     packets (1–3 each). Safety gates (`web-identity-consent`, 5, 1.2%;
     `pre-push-no-attrib`, 1, 0.2%) remain in Tier 0 regardless of frequency
     because they guard tail-risk catastrophes.

## Decision for Slice 2 & Slice 3

- **Slice 2:** Replace the flat 8,531 B `## Activity routes` generator in
  `scripts/build-boot` with a compact **2-level domain router** (~1.5–2 KB,
  listing the 7 domain categories with their immediate steers and pointing to
  `GLOSSARY.agents.md` / `RESEARCH.md` / `RUNS.md` for full route lookup),
  deduplicate boot prose that repeats those routes, and prune irrelevant
  foreign-model supplements from `PROFILES["codex"]` (currently inlining
  `anthropic` + `neon` + `opus` read-when alongside OpenAI supplements).
- **Slice 3:** Relocate conditional procedural prose (~20–25 KB) from
  `AGENTS.global.md` into owning `topics/` docs behind crisp 1-line
  execution-context triggers, bringing compiled `AGENTS.boot.agy.md` and
  `AGENTS.boot.codex.md` below **24 KB single-file** (zero segmentation).
