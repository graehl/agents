# Talk build: what two reviews left open (2026-12-24)

Contributing-model: opus-5.6

The other findings of both reviews are fixed or gone with the code they were
about (`bb83d12d`, `6c2b8491`).

- **`tests/talk_browser.py`:** it does not collect console errors or network
  requests as `talk_build/shots.py` does, so a page that fails quietly passes.
  It also waits fixed times (up to 4 s) instead of for a condition.
- **`talk_build/deck.py` `mark_tbd`:** an unquoted `subtitle: TBD[venue]` in the
  front matter fails with Pandoc's own YAML message. Say that it needs quotes.
- **`topics/paper-outline.md:148-161`, `topics/paper-writing.md:32-42`,
  `topics/paper-talk.md:14-26`:** the advice to write a talk first appears
  three times, once as a requirement. Keep it in `paper-talk.md` and link.

## Additional findings from `review-due` harsh review (`1da1c9e2..dace125c`, 2026-12-24)

Contributing-model: 4-neon-high

- **`talk_build/chart.py:565-591` (`dots` reference label outside target `<g>`):**
  Unlike `bars()` and `lines()`, `dots()` appends the reference text outside
  `group(reference, ...)`, so `at="chart.ref"` leaves the label unblurred/unlit.
- **`talk_build/chart.py:715-728, 179, 374` (validation gaps):** `max`/`scale`/`y`
  do not reject `bool` or non-finite floats (`NaN`/`Inf` crash `ticks()`);
  `bars()` treats `max: 0` as falsy; non-scalar `labels` elements crash with
  `TypeError` instead of `ChartError`.
- **`talk_build/chart.py:552-563, 189, 521, 497` (layout & duplicate ids):**
  `bars()`/`dots()` do not
  guard `room <= 0`; duplicate series/row/reference `id`s are not rejected.
- **`talk_build/check.py:170-189`:** Multi-series `dots` charts with row `id`s
  and series targets emit false-positive `unmentioned` warnings on row containers.
- **`talk_build/render.py:140-143`:** Sequential `str.replace` in `Html.named()`
  chains when a beat defines both `#foo` and `#t-foo` (`id="t-t-foo"`).
- **`talk_build/table.py:84, 114` & `deck.py:349-362`:** Bar injection assumes
  last block is `Plain`/`Para`; anonymous `[Head]{.col}` silently strips the column from named rows.
- **`talk_build/talk.js:114-118, 542-546`:** Negative/fractional hash click
  (`#beat.-1`) indexes `undefined` and crashes `slides`/`clicks`; `Shift+Tab` on
  an open `<details>` with links exits detail-stepping (`!event.shiftKey` missing).
- **`talk_build/speaker.js:218, 233, 239`:** `event.key === "r"` misses
  `Ctrl+Shift+R` (`"R"`); reopening the speaker window leaks `pagehide` listeners;
  opening mid-talk starts the clock at the prior note's span.
- **`scripts/talk:161` & `project-templates/.../program_view.py:599, 1250-1263`:**
  `talk.receipt.json` is written non-atomically and read without catching
  `JSONDecodeError`/`OSError`; multiple `talk*.md` in one dir collide on
  `_build/talk.html` when receipts are absent.
- **Advisories:** `talk_build/fonts.py:35-38` `EXTENDED` regex misses several
  extended codepoints and dynamic `<em>`/SVG italic; `talk_build/reveal.py`
  lets `FileNotFoundError` escape and omits `encoding="utf-8"`; `shots.py:114-119`
  lacks console/pageerror listeners and font-ready await in `read()`.

## Left from the review of side-by-side charts and motion (`4c1d990c..ab585df2`, 2026-12-24)

Contributing-model: opus-5.6

Its six blockers and the other advisories are fixed.

- **`talk_build/chart.py`:** reading and checking the YAML (`read`, `shapes`, `posed`,
  `reals`, `spanned`) belongs in a module of its own, apart from drawing.
- **Untried:** Firefox and Safari; a picture moving in the speaker window; three
  charts side by side, or a chart beside an image; a scene with thousands of elements.
