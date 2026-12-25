---
slug: post-recompact-durability
noticed: 2026-11-29
where: AGENTS.global.md / scripts/build-boot
---

**Gap:** Post-compaction instruction durability varies widely across harnesses
and models, and compliance with mandatory "read file next in full" calls
(whether after compaction/resume or for segmented boot continuations) is
unverified. In practice, some harnesses silently truncate oversized global
boots (`agy` caps each rule file at 24,000 bytes), some do not guarantee
verbatim reinjection of user-global instruction files after compaction
(Claude Code `~/.claude/CLAUDE.md`), and routed policy bodies or overflow boot
parts survive compaction only in lossy summary unless the model reliably obeys
a reread trigger.

These are real defects in the instruction-delivery contract, though some drift
and summarization is acceptable in the short term while the corpus itself is
still only partially validated in value per token.

**Noticed while:** Diagnosing `agy` 24 KB boot truncation alongside
`gaps/boot-triage-and-truncation.md`.

**Fix sketch:**

1. **Short-term:** Segment compiled boots at `<=24 KB` per part in
   `scripts/build-boot` (respecting `agy`'s 24 KB per-file cap and safely
   under Codex's 32 KiB project-doc default, which `66c42945` found does not
   bound its global boot, now one file again): deliver `agy` overflow parts as
   additional rule files in a global plugin (`~/.gemini/config/plugins/`) so
   every chunk loads without truncation, and emit explicit continuation
   pointers for harnesses that only auto-load a single file.
2. **Long-term:** Measure and improve both conditional read triggers (`Governs:`
   / `Activity routes`, `RESEARCH.md`, `RUNS.md`) and unconditional "read the
   rest in another call" compliance across frontier models before and after
   compaction, paired with significance/value-per-token triage so the
   compaction-protected core shrinks enough to need minimal or no overflow.

Related: `gaps/boot-triage-and-truncation.md`,
`gaps/agent-specific-durable-boot-compilation.md`,
`~/ya/topics/agent-context-injection.md`.

Contributing-model: 4-neon.
