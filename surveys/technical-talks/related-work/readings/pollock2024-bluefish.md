**Source:** *Bluefish: Composing Diagrams with Declarative Relations* — [PDF](https://arxiv.org/pdf/2307.00146) · [arXiv](https://arxiv.org/abs/2307.00146)

---
key: pollock2024-bluefish
title: "Bluefish: Composing Diagrams with Declarative Relations"
authors: [Josh Pollock, Catherine Mei, Grace Huang, Elliot Evans, Daniel Jackson, Arvind Satyanarayan]
year: 2024
venue: ACM UIST
arxiv: "2307.00146"
code_repo: https://github.com/bluefishjs/bluefish
regime: "Discrete technical/scientific diagrams (trees, circuits, parse trees, annotated stacks) in TypeScript/JSX"
adopt_triggers:
  - "Need cross-cutting annotations, callouts, or enclosing highlights over elements owned by different layout groups without manual bounding-box math"
  - "Building a reusable ML mechanistic diagram DSL (tensors + arrows + callouts + shared baselines)"
fails_on:
  - "Continuous geometric optimization / cyclic constraints (e.g., equilateral triangles, force-directed packing — use Penrose or ELK instead)"
  - "Zero-JS static Markdown authoring without a TypeScript/JSX build step"
---

## 2026-12-25 — `4-neon` (Stage 2 technical-talks survey; read Abstract, §§1–4)

### Layer 0 — Triage
- **Delta over prior:** Relaxes React/SwiftUI tree-owned UI components into *relations* (`StackH`, `StackV`, `Align`, `Distribute`, `Background`, `Arrow`) that share children via scoped `<Ref select="id" />` proxies (`extract/pollock2024-bluefish/html/2307.00146.md:107-115, 224-243`), backed by a compound scenegraph with lazy coordinate transforms and per-dimension bounding-box ownership (`:115-119`).
- **Evidence ceiling & failure boundary:** Demonstrated via a cross-domain gallery (quantum circuits, topologies, Python Tutor stack/heap, Ohm parse trees, physics pulleys) with linear layout scaling (`:121-125`). Uses local propagation rather than a global solver, so cyclic continuous constraints are out of scope (`:147-151`).
- **Adopt-when:** An ML diagram needs overlapping visual groupings (e.g., a token row aligned in a `StackH` while a specific token + its annotation share a `Background` and an `Arrow` to a logit bar) where hand-placed SVG coordinates break on every edit.

### Layer 1 — Operational notes for `talk_build`
- **Core primitives (`:131-135, 200-245`):** `Distribute` (uniform spacing), `Align` (axis alignment), `Background` (common region), `Arrow`/`Line` (connectedness), `StackH`/`StackV` (align + distribute), and `<Ref select="name" />` (non-owning proxy).
- **Why UI/SVG trees fail for talk diagrams (`:153-204`):** In a strict tree (or hand SVG), adding a callout label above one item in a horizontal row forces either (a) grouping label+item, which corrupts row spacing, or (b) dropping to manual `bbox` arithmetic (`top - 30`, `min/max` enclosing rect). Bluefish keeps both relations declarative.
- **Follow-up lead:** **GoFish** (Pollock & Satyanarayan, IEEE TVCG 2025, DOI `10.1109/TVCG.2025.3634250`, `gofish-graphics`) extends Bluefish's Gestalt operators into statistical charts (mosaic, waffle, ribbon, scatterpie) with automatic scale resolution — directly bridging charts and diagrams.
- **Implication for `talk_build`:** Bluefish/GoFish are JS/TS libraries that render SVG; they can run at build time (Node/headless) to emit static SVG with preserved `id`s for `at="target"`, or inspire a small declarative YAML/SVG relation layer for callouts/annotations inside `talk_build`.
