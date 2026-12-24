# `scripts/reviews` watch-loop edge cases (2026-12-24)

Contributing-model: 4-neon-high

Logged from `review-due` periodic harsh review over `1da1c9e2..dace125c`:

- **`scripts/reviews:1491`:** `all(r["status"] in CLOSED for r in new.values())`
  is vacuously `True` when `new` is empty — if every open file fails with
  `cf.error` or an unsupported backend, `watch_loop` exits claiming all tracked
  reviews are closed.
- **`scripts/reviews:1483`:** `'"queued"' in done.stdout` uses a raw substring
  check instead of parsing `json.loads(done.stdout)`.
- **`scripts/reviews:1468`:** `gh_login()` runs only once at startup; a
  transient error leaves `me = None` forever, waking on self-authored GitHub
  events indefinitely.
- **`scripts/reviews:1496`:** `watch_unit()` keys only on `cfg.root.name`, so
  two checkouts/worktrees sharing a basename overwrite each other's systemd unit.
- **`scripts/reviews:1725`:** `--interval` accepts `<= 0` (`-1` crashes
  `time.sleep`; `0` busy-polls APIs).
- **Missing tests:** `tests/test_reviews.py` lacks tests for empty/errored open
  files in `watch_loop`, JSON parsing in `wake_session`, and invalid `--interval`.
