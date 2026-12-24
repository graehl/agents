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

## Second review (`cfb5662edfce..1da1c9e28b77`, 2026-12-24)

Contributing-model: opus-5.6

Blockers:

- **`talk_build/render.py:46-53`:** `own_style` rewrites `#root` to
  `#<ident>--root`, then the root gets id `<ident>`, so CSS scoped by the
  root id (Mermaid's `#mermaid-1 .node rect{...}`) matches nothing. Map the
  root id to `ident` everywhere; extend
  `test_inline_svg_replaces_existing_root_id`.
- **`talk_build/deck.py` `plain()`:** neighbouring table cells run together
  (`41.238.7`), giving false `unseen-number` warnings. Emit a space at cell
  and block boundaries.
- **`talk_build/check.py:47`:** `(?=\s?%)` misses LaTeX `\%`; use
  `(?=\s?\\?%)`.
- **`talk_build/render.py:242-246,264-269`:** `steps.html` lights parts from a
  stylesheet, the stage inline, so an inline opacity in the SVG wins only on
  the steps page. Give both the same precedence.
- **`talk_build/render.py:228-237,264-275,295-301`:** `steps_page` copies the
  stage's slide markup, and the title slides already differ. Share one
  function and one id rewriter.
- **Docs:** `topics/helper-scripts.md:1013,1018` and
  `topics/paper-talk.md:106,133,153` say "both pages" and "pure vector"; there
  are three pages and raster figures are embedded.

Advisories:

- **`talk_build/render.py:259-263`:** each raster figure is embedded again per
  click (a 3 MB PNG on six notes made a 27 MB page). Embed once.
- **`talk_build/steps.js:10,17,26-32`:** redundant scaling beside the
  `ResizeObserver`; no browser test opens `steps.html`.
- **`topics/paper-outline.md:148-161`, `topics/paper-writing.md:32-42`,
  `topics/paper-talk.md:14-26`:** talk-first advice written three times, once
  as a requirement. Keep it in `paper-talk.md`.
