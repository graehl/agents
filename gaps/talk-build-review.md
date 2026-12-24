# Talk build review follow-ups (2026-12-24)

Contributing-model: 4-neon-high

Remaining items from the read-only harsh review of `~/agents` `talk_build/`
(`cfb5662edfce..23a272c7`) outside the `41d7c9c7` unrolled-steps patch:

- **`talk_build/stage.js` (`pass`, `flip`):** Ignore modifier-only keys and
  `Ctrl`/`Meta`/`Alt` shortcuts (e.g. `Ctrl+C`, `Ctrl+F`) so notes remain
  copyable/searchable; prevent scroll keys from double-handling notes and
  slides; guard `player.contentDocument?.body`; preserve unrelated query
  parameters in `flip()`.
- **`talk_build/deck.py` (`CODE_OR_TBD`, `mark_tbd`):** Reject inline backtick
  runs in fence info strings (CommonMark) so ```` ```x``` ```` at line start
  does not swallow real `TBD[...]` markers; handle unquoted `subtitle: TBD[...]`
  in front matter cleanly instead of crashing YAML parsing.
- **`talk_build/check.py` (`visible`, `unseen_percentages`):** Strip `<style>`,
  `<defs>`, `<desc>`, `<title>`, and `<metadata>` from SVG text extraction so
  CSS numbers do not silence `unseen-number` warnings; include `CodeBlock` text
  in `deck.plain()`.
- **`talk_build/common.css`:** Replace project-specific `.tone-{log,back,shrink,wrong}`
  / `.accent-*` class names with generic semantic/palette tokens (or per-talk
  CSS) once `~/draft/research/loo-unlearn-filter/talk/talk.md` migrates.
- **`talk_build/pinned.py` (`download`):** Catch `http.client.HTTPException`
  alongside `OSError` so truncated HTTP responses raise `PinnedFileError`.
- **`tests/talk_stage_browser.py` & `tests/test_talk.py`:** Record browser
  `console` errors and network `request` events (like `shots.py`) so CSP
  rejections cannot pass silently; assert `#talk-notes-toggle` becomes visible
  on mouse move; click `#talk-notes` via locator instead of fixed coordinates;
  replace fixed `wait_for_timeout` sleeps with locator/condition waits.
