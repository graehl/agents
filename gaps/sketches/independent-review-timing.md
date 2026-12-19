---
slug: independent-review-timing
noticed: 2026-12-19
where: AGENTS.global.md § Delegation, skills/harsh-review/SKILL.md, _RUNS/resources.md
---

## When should a decision wait for independent review?

The user wants to decide when to require review while the working session
can still act cheaply on the result (2026-12-19). Periodic harsh review
aims for eventual commit coverage. A batch can arrive after the decision
has consumed the budget, even if it catches the right defect.

The user requested an optional fresh review call on the commits supporting
a smoked run (2026-12-19). See `_RUNS/resources.md` § ML execution readiness.
Its net benefit remains an open question.

## Candidate boundary

After a real-path smoke passes and before a large training run, the exact
launch config, sample outputs, data identities and budget are available.
A fresh reviewer could spot that the full job resumes the wrong checkpoint,
scores on training data, or scales a different path. The supervisor can
still fix it and repeat the smoke. Compare with a cheap exploratory run,
an unchanged repeat and a narrow launch window where delay itself costs.

Independence here means fresh context. A same-model subagent can inspect the
goal, constraints and primary artifacts without inheriting the parent's
conversation or preferred conclusion. Compare model diversity separately
if available. The supervisor checks findings and makes the decision.

## Open decisions

- What observable combination of stakes, uncertainty, changed inputs and
  ability to act justifies waiting? When is parallel review enough?
- Which changes invalidate a prior review? How should unavailable reviewers,
  latency and explicit deadlines affect the choice?
- What evidence should go to the reviewer, and what can later harsh review
  reuse without leaving other commits uncovered?

Compare timely actionable findings, changed decisions and avoided waste
against review cost, false alarms and launch delay on real decisions.
Include cases where review changed nothing. No new gate is in force.

Contributing-model: 6.3-astra
