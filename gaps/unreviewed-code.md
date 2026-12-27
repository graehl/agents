---
slug: unreviewed-code
noticed: 2026-12-24
where: the paths and commit ranges listed below
---

**Gap:** code changed in these ranges never had the strict review. The user
approved skipping each so that automatic reviews could resume from a point
small enough to act on. Each list line below is one skipped range: a path,
the commits in which its code changes went unreviewed, and their size.
`review-due skip` adds a line and `review-due` starts counting that path
after its range.
**Fix sketch:** strict-review one line's path over its range, then remove the
line (`review-due unskip --path <path>`, or by hand). Remove this file with
its last line.

## Skipped ranges

- `.` `1da1c9e28b77b14a01c2e2f8f44a285dbfa53e82..4c1d990c5b20b361e73165cb653b18627fa26b85` 5528 lines, 18 commits; skipped 2026-12-24: graehl approved the cut on 2026-12-24; what follows (4c1d990c..ab585df2) gets an independent review
- `.` `da70b3def1f2bf7648e487bd7d0b6df453b49ba1..dee1fc43374ed0292982c8d884b669e08bf33aea` 9551 lines, 47 commits; skipped 2026-12-27: user-approved oversized backlog cut (9551 lines since da70b3def1f2)
