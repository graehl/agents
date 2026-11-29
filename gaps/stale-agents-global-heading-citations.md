---
slug: stale-agents-global-heading-citations
noticed: 2026-11-29
where: skills/ and topics/ citing removed AGENTS.global.md § headings
---

**Gap:** Several normative docs cite `AGENTS.global.md § ...` headings that were
removed or relocated during earlier and recent boot compressions (`d66c8d33`,
`fd220379`):

- `skills/tool-surprises/SKILL.md:68` & `topics/tool-surprises.md:33` →
  `§ Tolerant parsing in throwaway orchestration` (deleted in `d66c8d33`;
  restore into `topics/tool-surprises.md` or `AGENTS/change-delivery.md`).
- `skills/harsh-review/SKILL.md:156` → `§ Load-bearing instructions`
  (now in `AGENTS/instruction-system.md`).
- `topics/handling-bug-reports.md:93` → `§ "Add X" when X already exists`
  (now in `AGENTS/interaction-tools.md`).
- `topics/helper-scripts.md:560,732` → `§ Automatic review of kept code`,
  `§ Queued-send time separators`.
- `AGENTS/presumed-defaults.md:69` → `§ Matching processes by pattern`.
- `topics/software-aesthetic.md:30,79` → `§ Backward compatibility`,
  `§ Ideal coding`.
- `RUNS.md:49` → `§ Command output`; `topics/perf.md:117` → `§ Feature validation`;
  `topics/shell.md:28` & `topics/python.md:14` → `§ Auto-format authored code`.

**Noticed while:** Harsh review `fe6aaf2f1285..3ac73c8eab25`
(`harsh-review/fe6aaf2f1285..3ac73c8eab25.verdict.md`).

**Fix:** Sweep those citations to their current owning headings/files and
verify zero dangling `AGENTS.global.md §` pointers remain.

Contributing-model: 4-neon.
