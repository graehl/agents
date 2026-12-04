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

## 2026-12-04 — Correction: a restricted output already covers a scalar reference

Contributing-model: fable-5.2

- **What was wrong:** the entry above says an un-hoisted `T const&` forces
  reloads or overlap checks "where array pointers are already
  `__restrict`-annotated". A store through `float* __restrict dst` promises
  that the elements it modifies are reached through no other lvalue, which
  includes an independent `float const& v`. Raised by the harsh review of
  `3ac73c8eab25..c8b42dcbc7b8`.
- **Check (GCC 15.2, `-O3`, x86-64):** `dst[i] = src[i] * v` with
  `float* __restrict dst` loads `v` once before the loop and vectorizes with
  no versioning. Dropping only the `dst` qualifier (with or without one on
  `src`) makes `-fopt-info-vec` report "loop versioned for vectorization
  because of possible aliasing", and the scalar fallback multiplies by
  `(%r8)` from memory on every iteration. A stride-7 store loop
  `dst[i] = v` behaves the same way without vectorizing the restricted form,
  so the reload cost is not specific to vectorized loops.
- **Rule change:** the snapshot guidance stays. A separate `__restrict`
  entry point is warranted only for an alias dependency that remains in the
  generated loop, from a store the existing qualifiers do not cover (an
  unqualified output, a write through `this` or a member).
