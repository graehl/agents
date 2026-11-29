---
slug: boot-triage-and-truncation
noticed: 2026-11-29
where: AGENTS.global.md / scripts/build-boot
---

**Gap:** Compiled harness boots (`AGENTS.boot.*.md`) are currently 69–79 KB
(`AGENTS.boot.agy.md` is 68,935 bytes). In `agy`, per-file rules are hard-capped
at 24,000 bytes (truncated on line boundaries, with a 20,000-token aggregate
rules budget), so ~45 KB of `AGENTS.boot.agy.md` — including `## Project
glossary`, `## Activity routes`, `AGENTS.user.md`, and `AGENTS.agy.md` — is
silently dropped before the model sees it. More broadly, even after recent boot
trimming, we carry unresolved boot-triage debt: we compile a large monolithic
boot to survive compaction, without having measured whether a much smaller
compaction-preserved injection plus conditional read triggers succeeds on each
frontier model.

**Noticed while:** Diagnosing why `agy` Neon sessions missed user preferences,
project-relative path conventions, and program-glossary creation rules
(`AGENTS.boot.agy.md` truncated 44,987 bytes in `<RULE[user_global]>`).

**Landed 2026-11-29 (short-term segmenter):** `scripts/build-boot` now segments
`agy` and `codex` compiled boots into `<=24,000`-byte parts
(`AGENTS.boot.<harness>.md` plus `.part-2.md`…`.part-N.md`) with continuation
pointers in part 1, and `build-boot link` maintains
`~/.gemini/config/plugins/agents-boot/rules/*.md` symlinks so `agy` loads all
segments without hitting its 24 KB per-file cap.

**Landed 2026-11-29 (Slices 1–3 single-file boot triage):** Based on 413-session
subsequent-use telemetry (`research/harness-evolution/telemetry-2026-11-29.md`),
collapsed `## Activity routes` to a compact grouped slug index, pruned foreign
supplements from `codex`, relocated conditional procedures (e.g. first-run
maintainer discovery → `AGENTS/instruction-system.md`), and compressed
`AGENTS.global.md` (57,916 B → 14,034 B) and `AGENTS.frontier.md` (2,179 B →
897 B) while keeping `AGENTS.user.md` (7,605 B) verbatim. Both
`AGENTS.boot.agy.md` (**23,870 B**, <24 KB) and `AGENTS.boot.codex.md`
(**28,147 B**, <32 KiB) now compile as **single files with zero segmentation**
(`part-2..4` and extra `agy` plugin rule symlinks removed).

**Remaining work (Slice 4):**

1. **Per-model C1 trigger-compliance verification:** For each active frontier
   model (Neon, Opus, Sol/Astra), run a small paired check verifying that
   relocated Tier-1 triggers (`Activity routes` slugs → `topics/<name>.md`,
   `RESEARCH.md`, `RUNS.md`, `AGENTS/instruction-system.md`) fire reliably both
   fresh and post-compaction, closing this gap empirically.

Related: `research/harness-evolution/PROGRAM.md`,
`research/harness-evolution/methodology.md`,
`gaps/post-recompact-durability.md`,
`gaps/agent-specific-durable-boot-compilation.md`,
`topics/instruction-ablation.sketches.md`,
`~/ya/topics/agent-context-injection.md`.

Contributing-model: 4-neon.
