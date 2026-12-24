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
