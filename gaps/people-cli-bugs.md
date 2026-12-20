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
5. `survey-match` labels a reordered name `exact`: `score_name_match`
   returns 1.0 for a same-length token permutation, so author "Li Yang"
   matches dossier "Yang Li" as `exact`, against the adjacent comment that
   only equal names are exact (harsh review of `12714c41..4b9948a7`, from
   reading; fable-5.2). Decide whether a permutation is `near`, then compare
   folded strings for `exact`.

**Fix sketch:** Keep Unicode letters when folding; include names in lint's
collision map; report cache `OSError` through `die`; rebuild only on SQLite
corruption errors.

**Noticed while:** harsh review of `76831b8d..12714c41`.

Contributing-model: opus-5.5
