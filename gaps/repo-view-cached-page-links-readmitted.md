---
slug: repo-view-cached-page-links-readmitted
noticed: 2026-12-04
where: project-templates/bases/repo-view/files/repo_view.py
---

**Gap:** on a warm start the previous run's cached project pages are
seeds of the reachable set, so a file that only those cached pages link
is admitted again and, because the set only grows, stays servable for the
whole new run even after the first regeneration drops the link. The
guide promises a path is servable only until the server restarts.
Reproduction (2026-12-04 review of `349b3d5f`): a generator links
`img/unlinked.txt` from a data file; serve, empty the data file, restart,
wait until `/` no longer shows the link; the file still returns 200. A
further restart returns 404.

**Noticed while:** reviewing the fix that stopped the warm-start cache
from restoring allowed paths.

**Fix sketch:** needs graehl's choice, since each option touches the
"set only grows" decision (graehl, 2026-10-15) or the warm-start speedup:

- (a) treat admissions made from cached pages as provisional and rebuild
  the set from the first regenerated pages; keeps the instant warm start,
  shrinks the set once per run, and leaves a short window serving the
  previous run's links;
- (b) admit nothing from cached pages, so a request for a file they link
  waits for the first generation;
- (c) keep the behavior and state it in the guide.
