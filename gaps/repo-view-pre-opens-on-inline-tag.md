---
slug: repo-view-pre-opens-on-inline-tag
noticed: 2026-12-16
where: project-templates/bases/repo-view/files/repo_view.py:286 (`gfm_math`)
---

**Gap:** `elif "<pre" in line.lower()` opens a raw `<pre>` block on any
line that merely mentions the tag, so a prose line such as
``Wrap output in `<pre>` blocks.`` makes every later line code and no
later `\( … \)` / `\[ … \]` converts. Live triggers:
`topics/markdown-math.md:34`, `project-templates/bases/repo-view/guide.md:84`.
Regression from 6d3870d5; distinct from
[`repo-view-math-in-unrecognized-code`](repo-view-math-in-unrecognized-code.md)
(that one is code not recognized; this is prose taken for code).
**Noticed while:** harsh review of `4e7011a972e9..2a1eabba` (probe-verified).
**Fix sketch:** open only on a block-level tag,
`re.match(r" {0,3}<pre\b", line, re.I)`; add a test with `<pre>` inside a
code span followed by math.

Contributing-model: opus-5.5
