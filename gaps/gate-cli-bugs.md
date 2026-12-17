---
slug: gate-cli-bugs
noticed: 2026-12-17
where: scripts/gate, tests/test_gate.py
---

**Gap:** Four correctness/safety bugs plus test gaps in `scripts/gate` surfaced
by the `review-due` creation review:

1. **`_scan_no_attrib` stderr parser (`scripts/gate`):** When
   `scripts/pre-push-no-attrib` rejects a push, it emits a `no-attrib: push
   refused — ...` summary line followed by an indented `  flow: ...` line. The
   parser `continue`s on `no-attrib:` without resetting `current = None`, so
   the indented `flow:` line is appended into `attrib_hits[-1]["reasons"]`.
2. **`_split_run_argv` fails with pre-verb global flags (`scripts/gate`):**
   Checks `argv[0] != "run"`, breaking valid `acli` invocations with root flags
   before the subcommand (e.g., `gate --acli-quiet run ... -- cmd`), which fail
   to split at `--` and exit 2. Skip leading standard flags (e.g., via
   `acli.args.skip_standard_flags`) before checking for `"run"`.
3. **`--force` lease guard and `--expected-remote-sha` (`scripts/gate`):**
   - If no local tracking ref existed before `git fetch` (`pre_fetch_sha is
     None`) and fetch discovers an existing remote branch (`remote_sha`
     non-None), the `[lease]` block does not fire and `gate push --force` pins
     the freshly fetched `remote_sha`, overwriting unseen remote history.
   - Help advertises SHA or prefix for `--expected-remote-sha`, but the raw
     prefix is passed straight to `--force-with-lease=refs/heads/<br>:<pin>`
     instead of the resolved full `remote_sha` (short `<4`-char prefixes fail
     in git; when `remote_sha is None`, unvalidated text is forwarded).
   - Passing `--expected-remote-sha` without `--force` is silently ignored
     instead of enforced or rejected (exit 2).
4. **Non-branch refspecs and fallback `ARG_MAX` (`scripts/gate`):**
   - `--force-with-lease` hardcodes `refs/heads/{remote_branch}:{lease_pin}`,
     wrong for `refs/tags/...` or Gerrit `refs/for/...` refspecs.
   - The `_scan_no_attrib` fallback passes `*rev_proc.stdout.splitlines()` on
     argv to `git log`, hitting `ARG_MAX` on large initial pushes; pass
     `*rev_args` directly to `git log`.

**Advisories to fold in when fixing:**
- Deduplicate `_scan_no_attrib`'s 36-line regex/identity fallback against
  `scripts/pre-push-no-attrib`, and resolve upstream with
  `git rev-parse --symbolic-full-name @{u}` checking `refs/remotes/{remote}/`
  (avoids colliding with local upstream branches containing `/`).
- Strip whitespace on `args.scope`, use `_md_code_span` for
  `refspec`/`remote_branch` commentary spans, remove stale "Prototype" wording
  in the docstring/help, and factor the duplicated block/dry-run/execute/emit
  tail shared by `_handle_push` and `_handle_run`.
- Expand `tests/test_gate.py` to cover `attrib_hits[*]["reasons"]`, `--force`
  lease mismatch / moved-during-fetch / newly-discovered-branch, non-fast-forward
  (`behind > 0`), new remote branch (`remote_sha is None`), pre-verb global
  flags (`gate --acli-quiet run ...`), and nonzero `--check-cmd` exit.

**Noticed while:** `review-due` creation/periodic harsh review triggered after
`b7fa67d5`.

**Fix sketch:** Fix items 1–4 in `scripts/gate`, add regression tests in
`tests/test_gate.py`, and record the `review-due` review once verified.

Contributing-model: 4-neon-high
