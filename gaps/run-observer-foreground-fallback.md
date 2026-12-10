# RUNS router omits the blocking observer fallback

Observed 2026-12-10 in review of `0b161183`. `RUNS.md` describes an explicit
observer only through a harness background facility. `_RUNS/monitoring.md`
and `topics/codex-session.md` also allow blocking inside a live turn when
that facility is unavailable. Align the router wording with the detailed rule.

Contributing-model: 6.2-Astra
