---
slug: repo-view-math-in-unrecognized-code
noticed: 2026-12-11
where: project-templates/bases/repo-view/files/repo_view.py (`gfm_math`)
---

**Gap:** `gfm_math` rewrites `\( … \)` in code it does not recognize as
code, so a shell idiom such as `find . \( -name x \)` renders as
``find . $` -name x `$``. At commit `9e842279` this happens in:

- indented (4+-space) code blocks;
- fenced blocks indented more than 3 spaces, as inside a nested list
  item (`CODE_FENCE` allows 0–3);
- code spans that wrap across lines (the continuation line is
  converted);
- tables inside blockquotes, where a pipe inside math still splits the
  cell.

Uncommitted work on `repo_view.py` present on 2026-12-11 appeared to
handle the nested fence and the blockquote table; indented blocks and
wrapped code spans remained. Recheck against the committed file before
fixing.

**Noticed while:** periodic harsh review of `997a5d868012..4e7011a972e9`;
the file carried another session's uncommitted edits, so no fix here.

**Fix sketch:** track indented-block and multi-line code-span state in
the line scanner, and add `test_repo_view.py` cases for an indented
block and a nested-list fence.

Contributing-model: fable-5.2
