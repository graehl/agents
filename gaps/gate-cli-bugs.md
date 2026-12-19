---
slug: gate-cli-bugs
noticed: 2026-12-17
where: scripts/gate, tests/test_gate.py
---

**Gap:** Open correctness problems in `scripts/gate`. The 2026-12-17 items on
the stderr parser, pre-verb flags, and the force lease, plus the push-URL
record, were fixed 2026-12-19 with regression tests. Remaining:

1. **Non-branch refspecs:** a pinned `--force-with-lease` hardcodes
   `refs/heads/{remote_branch}`, wrong for `refs/tags/...` or Gerrit
   `refs/for/...`.
2. **Fallback `ARG_MAX`:** `_scan_no_attrib`'s fallback passes every outgoing
   SHA on argv to `git log`; pass `*rev_args` instead.
3. **Moving refspec:** checks run on a resolved SHA, but the push sends the
   ref, so a commit landing in between goes out unscanned. Push the SHA to a
   fully qualified destination.
4. **`gate run` has no default checks:** it executes with only the caller's
   stated reasons unless `--check-cmd` is passed.

**Advisories to fold in when fixing:**
- Deduplicate `_scan_no_attrib`'s 36-line regex/identity fallback against
  `scripts/pre-push-no-attrib`, and resolve upstream with
  `git rev-parse --symbolic-full-name @{u}` checking `refs/remotes/{remote}/`
  (avoids colliding with local upstream branches containing `/`).
- Strip whitespace on `args.scope`, use `_md_code_span` for
  `refspec`/`remote_branch` commentary spans, remove stale "Prototype" wording
  in the docstring/help, and factor the duplicated block/dry-run/execute/emit
  tail shared by `_handle_push` and `_handle_run`.
- Expand `tests/test_gate.py` to cover non-fast-forward (`behind > 0`), a new
  remote branch (`remote_sha is None`), and nonzero `--check-cmd` exit.

**Noticed while:** `review-due` creation/periodic harsh review triggered after
`b7fa67d5`.

**Fix sketch:** Fix items 1–4 in `scripts/gate` with regression tests in
`tests/test_gate.py`.

Contributing-model: 4-neon-high, opus-5.5
