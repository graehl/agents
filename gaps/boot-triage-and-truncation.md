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

**Remaining work:**

1. **Per-model conditional-trigger & continuation evaluation:** For each active
   frontier model (Neon, Opus, Sol/Astra), measure whether (a) conditional read
   triggers (`Governs:` / `Activity routes`, `RESEARCH.md`, `RUNS.md`),
   (b) unconditional "read the rest in another call" continuations (e.g. Codex
   `.part-2..N.md`), and (c) post-compaction rereads actually succeed.
2. **Significance / value-per-token triage:** Demote or delete boot rules that
   frontier models already follow by default or reliably recover via conditional
   reads, driving the compaction-protected core well below 24 KB across
   harnesses so segmentation is no longer needed.

Related: `research/harness-evolution/PROGRAM.md`,
`research/harness-evolution/methodology.md`,
`gaps/post-recompact-durability.md`,
`gaps/agent-specific-durable-boot-compilation.md`,
`topics/instruction-ablation.sketches.md`,
`~/ya/topics/agent-context-injection.md`.

Contributing-model: 4-neon.
