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

**Landed 2026-12-10 (Slice 4 verification & first-party unhobbling pass):**
`scripts/boot-telemetry --since 2026-11-29T20:16:00Z --text` over 135 organic
sessions (`claude`: 14, `codex`: 46, `agy`: 75) confirmed the Nov 29 triage:
Codex trigger rates rose from ~1% to **54.3%** (`commits`), **30.4%**
(`testing`), **23.9%** (`agentctl` topic; 80.4% tool), **82.6%**
(`PROGRAM.md`), and **28.3%** (`RESEARCH.md`), with no regression on Claude or
`agy` (`AGENTS/instruction-system.md` 3 reads). First-party profile pruning,
`AGENTS.ya.md` compression, and 2026-12-10 frontier trial cuts reduced
`AGENTS.boot.claude.md` to **28,663 B** (−5.1 KB) and `AGENTS.boot.codex.md` to
**28,181 B** (single-file). `AGENTS.boot.agy.md` currently sits ~620 B over the
24 KB single-file cap (`23,822 B` + `1,203 B` `part-2`) due to the 2026-12-09
`GPU Spot workers` addition in `AGENTS.user.md`; `scripts/build-boot link`
restored the `02-boot.md` plugin symlink. Full record in
`topics/agent-instructions.evidence.md` (`2026-12-10`).

**Corrected 2026-12-19 (opus-5.5):** the plugin symlinks above never delivered
part 2: `agy` ignores a plugin rule without a frontmatter `trigger`.
`scripts/build-boot` now emits `trigger: always_on`, confirmed by a live
tool-free probe. Check delivery with `agy plugin validate
~/.gemini/config/plugins/agents-boot`, not by the symlink's presence. Codex
has also compiled to two parts since `d3a91809`, so the single-file statements
above are historical.

**Corrected 2026-12-25 (opus-5.6):** Codex's boot is one file again since
`66c42945`: the 32 KiB limit bounds project files, not the global one.

**Remaining (optional follow-up):** If `AGENTS.user.md` § GPU Spot workers is
compressed to a pointer into `topics/cloud-gpu.md`, `AGENTS.boot.agy.md` drops
back below 24 KB single-file with zero segmentation.

Related: `research/harness-evolution/PROGRAM.md`,
`research/harness-evolution/methodology.md`,
`gaps/post-recompact-durability.md`,
`gaps/agent-specific-durable-boot-compilation.md`,
`topics/instruction-ablation.sketches.md`,
`~/ya/topics/agent-context-injection.md`.

Contributing-model: 4-neon.
