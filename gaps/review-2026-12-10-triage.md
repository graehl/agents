---
slug: review-2026-12-10-triage
noticed: 2026-12-10
where: agentctl_plugins/spot.py, scripts/corpus-watch, surveys/llm-bulk-inference, topics/technical-writing.md, AGENTS/session.md
---

The harsh periodic + creation review over `ab83af78..4ba921df` found open
issues in earlier commits (in-scope findings on `4ba921df` were fixed in the
companion commit):

- `agentctl_plugins/spot.py`:
  - `lease --exclusive` and `--priority deadline` (`:199-244`, `:367-386`)
    never pass `exclusive`/`priority` to `_select_gpu`, allowing both to
    co-locate onto GPUs already holding active peer leases.
  - `list --all --min-free-vram` (`:328-341`) matches `terminated` workers
    because `terminate` clears `leases = []` (`:509`).
  - `register` (`:279-314`) allows shrinking `--vram-gib` below already-leased
    VRAM and unconditionally resets `state="active"` on `terminated` workers.
  - Invalid `--gpu` (`:208-215`, `:374-375`) returns `ExitCode.CONFLICT` (5)
    instead of `ExitCode.USAGE` (2); idle-GPU fit failures (`:219-236`) add
    co-location headroom to the reported `need=`.
  - Expand `tests/test_agentctl_spot.py` to cover `--exclusive`, lease-level
    `--priority deadline`, `list --all --min-free-vram`, `register` shrink/
    resurrection guards, `release --all-sessions`, `priority`, and `prune`;
    document `AGENTCTL_SPOT_STATE` in `topics/AGENT_ENV_VARS.md` and `spot` in
    `topics/agentctl.md`.
- `scripts/corpus-watch`:
  - Non-finite floats (`NaN`/`Infinity`) or `bool` in sidecar/cursor JSON
    (`:170`, `:282`, `:289`) raise uncaught `ValueError`/`OverflowError`
    instead of skipping malformed lines.
  - Duplicate `--db` paths (`:312-355`) are not deduplicated by resolved
    sidecar path, double-counting `total_new_rows`.
  - Cursor key (`:124-139`, `:483-487`, `:510-514`) omits `--include-self`,
    hiding a session's own prior events after a default run; `watch --from-end`
    (`:522-528`) uses raw `st_size` rather than the last newline boundary.
- `surveys/llm-bulk-inference/`:
  - `GLOSSARY.md:5` has a 2x arithmetic error on the FP8 compute ridge
    (\(2B/1 = 1000/1.7 \approx 588 \implies B \approx 294\), not \(B \approx
    588\)).
  - Qualify `~/draft/research/mt/...` paths in `survey.md`, `frontier.md`, and
    `related-work/readings/{chen2026-dflash,meng2025-transmla}.md`; fix
    `survey.md:22` heading ("Four Core Technical Axes" over 5 subsections).
- `topics/technical-writing.md:255-256` & `AGENTS/session.md:60-61`:
  reconcile stale `progress-report.md` refresher/audience descriptions with
  `39b940ef`.

Contributing-model: 4-neon-high
