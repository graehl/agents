---
slug: program-view-history-simplification
noticed: 2026-12-04
where: project-templates/bases/program-view/files/program_view.py
---

**Gap:** the batch history walk credits a path to the newest commit that
changes it relative to every parent (`git log -m`). `git log -1 -- <path>`,
the contract it stands in for, also applies history simplification: at a
merge that took one side's version of the path unchanged, it follows only
that side. When a merge discarded or duplicated one side's change to a
path, the walk can therefore credit a commit on the side a path-limited
log would not follow, and the dashboard shows that commit's author and
date for the file or directory.

**Noticed while:** fixing the merge and empty-commit attribution found by
the 2026-12-04 review (`b97d0140`).

**Fix sketch:** compare the walk against `git log -1 -- <path>` on a
fixture with a merge that discards one side's change; if they differ,
either prune parents the merge result matches (the TREESAME rule) inside
the walk or fall back to the path-scoped lookup for paths a merge touched.
