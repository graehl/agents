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

- `.` `19f7d6e696c0df51b1500749a8a908640b9a6e2b..11a824608957c49474d70d171675649c196f6364` 5528 lines, 18 commits; skipped 2026-12-24: graehl approved the cut on 2026-12-24; what follows (4c1d990c..ab585df2) gets an independent review
- `.` `c4882c529e5ed17e40526fb3f60fd6877b212e86..4798801acce1876d2e72dccd292e95ba7c797a96` 9551 lines, 47 commits; skipped 2026-12-27: user-approved oversized backlog cut (9551 lines since da70b3def1f2)
