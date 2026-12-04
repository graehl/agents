# C++ topic — evidence ledger

## 2026-12-04 — Hot-path aliasing (`__restrict` and `T const&` hoisting)

Contributing-model: 4-neon

- **Why added:** Models know the C++ `T const&` aliasing pessimization in
  principle, but default to textbook `T const&` template signatures without
  hoisting cheap scalars or offering an opt-in `__restrict` variant unless
  explicitly prompted. In auto-vectorized CPU kernels where array pointers are
  already `__restrict`-annotated, a single un-hoisted `T const&` parameter
  silently forces reloads or runtime overlap checks across the loop.
- **Placement:** Added as a short section in `topics/cpp.md` (already
  conditionally loaded on first C/C++ edit, 36 lines prior) rather than a new
  `cpp-perf` route, adding zero compaction-protected tokens to
  `AGENTS.global.md`.
- **Wording guards (from discussion with graehl, 2026-12-04):**
  - Distinguish copy-cost ("copying is undesirable") from "reference semantics"
    (observable aliasing would make `__restrict` UB).
  - Separate safe entry-value snapshot (by-value / pre-loop local copy in
    generic code, avoiding non-deduced `in_param_t<T>` traps) from opt-in
    `__restrict` variants that require caller-guaranteed disjointness.
  - Use explicit `__restrict` (no-alias) rather than "restricted" (avoids
    C++20 `requires`-constrained overload ambiguity), and note dedicated
    in-place overloads so callers do not pass the same buffer to two
    `__restrict` parameters.
