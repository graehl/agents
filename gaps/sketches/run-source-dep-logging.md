# Efficient transitive run-source dependency logging and `acli` checker

Status: sketch (2026-12-19).
Contributing-model: 4-neon.
Governing topics: `agent-instructions`, `provenance-tracking`, `helper-scripts`, `acli`.

## Problem

`AGENTS.global.md` § `Run source` requires that post-smoke reviews and expensive/evidence-producing runs use committed sources without sweeping in unrelated dirty files or paying for slow, brittle recursive static scans. Today `agentctl start --source-deps-scan` relies on static AST/regex scanning, which misses dynamic imports, config/data loaders, and cross-repo dependencies (`~/draft` calling `~/fusion` or `~/agents`), while re-scanning unchanged trees on every launch.

## Goal

Provide an efficient `acli` CLI (e.g., `~/agents/scripts/run-sources` or `agentctl run-sources`) that answers in tens of milliseconds whether a run's transitive source dependencies are committed across all touched git repos:

- **Passing (exit `0`):** outputs a structured list of `{repo, head_commit}` for every git repo contributing code/config to the run.
- **Failing (exit `1`):** for each failing repo, outputs `{repo, head_commit, dirty_files: [{path, status}]}` (modified, staged, or untracked files actually used by the run—ignoring unrelated dirty files in a shared worktree).

## Design: `make depend`-style timestamp-driven dep cache + runtime capture

1. **Hidden, non-committed per-entry dep files (`.d` cache, `make depend`-style):**
   - Store ad-hoc, git-excluded dependency manifests under `.agentctl/deps/<sha256-of-entry-path>.d.json` (keyed by canonical entry path, e.g. a `.py` or `.sh` script, plus each recorded dependency's `(path, mtime_ns, size)`).
   - **Fast path (cache hit, ~10–20 ms):** When `run-sources check <entry>` runs, stat the entry and every path listed in its `.d.json`. If no `mtime_ns`/`size` changed since the last capture, skip re-tracing completely and proceed directly to per-repo git verification.
   - **Refresh path (stale or missing `.d.json`):** Re-populate the `.d.json` lazily on the next smoke/run (or on-demand via `run-sources trace <cmd>`) using the cheapest accurate collector for the entry type:
     - **Python:** tiny `PYTHONPATH` `sitecustomize.py` (enabled only when `AGENTCTL_LOG_DEPS=<path>` is set) dumping `sys.modules` `__file__` at exit plus a lightweight `sys.addaudithook("open")` filtered to workspace roots (skipping `/proc`, `/tmp`, `__pycache__`, `.pyc`, non-editable `site-packages`, and large data/weight extensions like `.wav`, `.onnx`, `.pt`, `.u16`, `.parquet`).
     - **Shell / compiled / polyglot commands:** `strace -f -e trace=%file` (or `truss` on BSD/macOS / `BASH_XTRACEFD` for pure bash) in `run-sources trace` / `agentctl smoke`, filtering successful read-opens inside workspace roots; plus explicit `--dep <path>` declarations when needed.
     - **Static fallback (pre-first-run):** lightweight import/source parser when no runtime `.d.json` exists yet, marked `source: "static"` until upgraded to `source: "runtime"` by the first smoke.

2. **Fast per-repo git verification (`run-sources check <entry-or-run>`):**
   - Map each recorded path to its owning git root via an in-memory directory-parent cache (`O(unique dirs)` `stat` calls for `.git`).
   - For each unique git repo, run:
     - `git -C <repo> rev-parse HEAD`
     - `git -C <repo> status --porcelain=v1 --untracked-files=all -- <rel_paths...>` (bounded strictly to the run's recorded files, so unrelated peer dirty work never triggers a false failure!).
   - Emit `acli` JSONL / `--text`:
     - Clean repo: `{"repo": "/path/to/repo", "ok": true, "commit": "<sha>", "file_count": N}`
     - Dirty repo: `{"repo": "/path/to/repo", "ok": false, "commit": "<sha>", "dirty": [{"status": "M", "path": "..."}]}`

3. **Natural workflow fit (smoke → commit → expensive run):**
   - **Implement & smoke (uncommitted OK):** `agentctl smoke ...` runs with `AGENTCTL_LOG_DEPS` automatically on and writes the exact runtime `deps.txt` (including cross-repo helpers and configs) at near-zero cost.
   - **Review & commit:** `run-sources check <smoke-run>` lists the exact dirty files per repo to stage and commit (`git add -- <dirty>`).
   - **Expensive / evidence run:** `agentctl start --deps-from <smoke-run>` re-verifies those exact recorded paths in ~20 ms, stamps `{repo: commit}` into Aim / `.meta.json`, and keeps logging live opens to catch any new branch-only import that wasn't exercised in the smoke.

## Open questions before implementing

- **Extension / path filter defaults:** Should non-code configs (`.yaml`, `.json`, `.toml`, `.sh`, `.sql`) always be included while binaries/weights/corpora (`.onnx`, `.pt`, `.bin`, `.wav`, `.jsonl` > 1 MB) are excluded by default?
- **Remote / Spot workers:** Serialize `{repo: commit, dirty: []}` into the Spot staging manifest so the worker verifies `git rev-parse HEAD` matches the local checked-out SHA before starting training.
- **Uncommitted files outside any git repo (e.g., `/local/graehl/...` scratch scripts):** Report as `{"repo": null, "ok": false, "untracked_external": [...]}` unless `--allow-scratch` is passed for non-evidence runs.
