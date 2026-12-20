---
slug: build-boot-config-and-install-output
noticed: 2026-12-20
where: scripts/build-boot
---

**Gap:** Review findings left open in `scripts/build-boot`:

1. A `~/.config/agents/build-boot.json` that holds only `harnesses` (the
   per-harness reread override) breaks `link` and `install`: `_targets()`
   requires a `targets` list in the same file and exits with a usage error.
   The override test runs only `build`. A `harnesses` value that is not an
   object, or a top-level list, raises an uncaught `AttributeError` (from
   reading).
2. `install --json` prints three JSON documents, one each from `build`,
   `link` and the hook step, so the output does not parse as one document
   (reproduced with `install --check --json`). A failing `build` also does
   not stop `link` or the hook install.
3. `apply_harness_reread_mode` returns its input unchanged when the marker
   count is not one, so a harness configured `suggested` would silently get
   the mandatory text. `build` already fails on that condition, so the branch
   is dead or hides a failure.

**Fix sketch:** Let `_targets()` fall back to its defaults when the file has
no `targets` key and validate the file's shape once; have `install` emit one
combined record and stop after a failed `build`; raise in
`apply_harness_reread_mode` instead of returning the text.

**Noticed while:** harsh review of `12714c41..4b9948a7`.

Contributing-model: fable-5.2
