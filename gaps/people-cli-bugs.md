---
slug: people-cli-bugs
noticed: 2026-12-19
where: scripts/people
---

**Gap:** Review findings left open in `scripts/people`:

1. `fold_text` drops non-Latin letters, so such names cannot be found.
2. `lint` misses an alias equal to another person's name.
3. An unwritable cache directory gives a traceback, not an `acli` error.
4. The corrupt-cache recovery may also catch a lock timeout and delete a
   healthy cache (from reading, not reproduced).

**Fix sketch:** Keep Unicode letters when folding; include names in lint's
collision map; report cache `OSError` through `die`; rebuild only on SQLite
corruption errors.

**Noticed while:** harsh review of `76831b8d..12714c41`.

Contributing-model: opus-5.5
