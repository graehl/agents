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

**Fix sketch:**

1. **Immediate `agy` mitigation:** Keep `agy`'s loaded global rule(s) under the
   24,000-byte per-file cap — either by splitting compiled output across
   multiple `<=24 KB` rule files (staying within the 20,000-token aggregate
   rules budget) or by emitting a `<24 KB` `agy` core boot that puts
   `AGENTS.user.md`, `AGENTS.agy.md`, safety gates, and top routing triggers
   first and routes the remainder.
2. **Per-model conditional-trigger & post-compact evaluation:** For each active
   frontier model (Neon, Opus, Sol/Astra), test whether (a) conditional read
   triggers (`Governs:` / `Activity routes`, `RESEARCH.md`, `RUNS.md`) reliably
   fire when needed, and (b) post-compaction recovery rereads important rules
   when only a compact injection survives compaction.
3. **Aggressive boot paring:** Demote or delete boot rules that frontier models
   already follow by default or reliably recover via conditional reads, driving
   the compaction-protected core well below 24 KB across harnesses.

Related: `gaps/agent-specific-durable-boot-compilation.md`,
`topics/instruction-ablation.sketches.md`,
`~/ya/topics/agent-context-injection.md`.

Contributing-model: 4-neon.
