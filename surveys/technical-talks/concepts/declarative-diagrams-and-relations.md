# Concept: Declarative diagrams, graph layout, and relational composition

**Layer 0 — Triage**
- **Scope:** Text-to-diagram and relational layout tools that generate offline SVG for architectures, pipelines, mathematical structures, and mechanistic ML diagrams: **D2 (Terrastruct)**, **Mermaid + ELK**, **Bluefish (MIT)**, **Penrose (CMU)**, **Pikchr**, **Typst Fletcher / CeTZ**, **Chalk (Python)**, and **Rough.js / Excalidraw**.
- **Delta over hand-authored coordinate SVG:** Eliminates brittle manual pixel placement (`x="420" y="185"`) and orthogonal arrow routing that break whenever one node label grows or a stage is inserted.
- **Evidence ceiling & failure boundary:** Graph-layout tools (D2, Mermaid/ELK) excel at node-edge pipelines and multi-step state highlights (`D2 steps:`), but produce generic box-and-arrow visuals if misused for tensor/mechanistic explanations. Relational/combinator DSLs (Bluefish, Chalk, CeTZ) preserve domain-specific visual encodings (matrices, callouts, shared alignments) but require JS/TS, Python, or Typst build steps.
- **Adopt-when:** A slide needs a directed pipeline, system architecture, or multi-step flow diagram (use **D2** with `steps:` compiled offline to SVG), or a custom mathematical/tensor schematic with overlapping annotations (use **Bluefish** / **Chalk** / **CeTZ** at build time).

---

## Layer 1 — Operational comparison

| Tool | Layout model | Offline SVG build | Step/state animation | Click-target (`at=`) & role styling | Key limitation for ML talks |
|---|---|---|---|---|---|
| **D2 (Terrastruct)** ([d2lang.com](https://d2lang.com/)) | Automatic layered/DAG layout (`dagre`, `elk`, `tala`); supports `layers`, `scenarios`, `steps` | Single Go binary (`d2 in.d2 out.svg`) — 100% offline | **Native `steps:`** inherits progressively from prior step; compiles to multi-board animated SVG | Node/edge IDs map cleanly to SVG class/id attributes; theme overrides can map to `--focus`/`--rival` | Auto-play SVG animation ignores Reveal.js/speaker clicks unless each `step` is exported as a frame or mapped to `talk_build` states |
| **Mermaid + ELK** ([mermaid.js.org](https://mermaid.js.org/), [elkjs](https://github.com/kieler/elkjs)) | Flowchart/sequence/state typologies; `elk` layout for dense graphs | `mmdc` (Puppeteer) or `elkjs` + `elkjs-svg` in Node | Static; click-reveal requires post-processing `<g id>` | Awkward default styling; low aesthetic ceiling for conference talks | Expressivity cliff ([Bluefish](../related-work/readings/pollock2024-bluefish.md) §1): cannot customize shapes/annotations beyond rigid diagram types |
| **Bluefish** ([bluefishjs.org](https://bluefishjs.org/), [reading](../related-work/readings/pollock2024-bluefish.md)) | **Declarative relations** (`StackH`, `StackV`, `Align`, `Distribute`, `Background`, `Arrow`) + `<Ref>` cross-hierarchy sharing | TS/JSX build via Node → SVG | Static per render; easy to parameterize state functions | Named marks (`name="mercury"`) map directly to `<g id>` semantics | Requires TS/JSX authoring; no global cyclic constraint solver |
| **Penrose (CMU)** ([penrose.cs.cmu.edu](https://penrose.cs.cmu.edu/)) | Trio DSL (`.domain` / `.substance` / `.style`) + L-BFGS numerical constraint optimization | `roger` CLI / Node API → SVG / SVG-TeX | Static per optimization run (stochastic seeds can jump between runs) | Good separation of substance vs. style | Overkill for standard ML slides; numerical optimization makes deterministic frame-to-frame tweening hard |
| **Pikchr** ([pikchr.org](https://pikchr.org/)) | Relative PIC-style procedural markup (`box; arrow; box`) | Single ANSI-C file / `pikchr-cli` → raw SVG | None | Minimalist technical aesthetic; raw SVG easy to style | Manual relative ordering; no automatic graph routing |
| **Typst Fletcher + CeTZ** ([fletcher](https://typst.app/universe/package/fletcher/), [cetz](https://typst.app/universe/package/cetz/)) | Grid-coordinate node/arrow diagrams (Fletcher) + TikZ-grade canvas (CeTZ) | `typst compile --format svg` (milliseconds) | Native incremental `#pause` frames via `touying-reduce` | Clean math-first typography; HTML `at=` requires SVG post-tagging | Tied to Typst syntax; no smooth SVG interpolation between clicks |
| **Chalk** ([chalk-diagrams.github.io](https://chalk-diagrams.github.io/)) | Functional combinators (`\|` beside, `/` above, `+` atop) in Python over PyCairo | Pure Python → SVG/PNG/PDF | Programmatic frame generation | Great for ML authors already in Python (tensors, attention grids, neural blocks) | PyCairo dependency; no built-in graph router or automatic callout avoidance |
| **Rough.js / Excalidraw** ([roughjs.com](https://roughjs.com/), [excalidraw.com](https://excalidraw.com/)) | Hand-drawn/sketchy stroke rendering (<9 kB JS) or whiteboard JSON | Offline SVG export (plus `excalidraw-animate` SMIL/CSS SVG) | Draw-on / pulse SVG effects | Distinct "conceptual sketch" aesthetic (signals intuition, not measured precision) | Risk of looking informal in benchmark slides; reserve strictly for conceptual/whiteboard intuition |

### Why Bluefish's relational model matters for `talk_build`
In [pollock2024-bluefish](../related-work/readings/pollock2024-bluefish.md) (`2307.00146.md:153-245`), Pollock et al. diagnose the exact pain point of hand-authored SVG diagrams in talks:
- Suppose a slide shows a horizontal sequence of tokens or model stages (`StackH`), and on click 2 the speaker wants to label one token above it (`StackV`) and draw a highlight box (`Background`) around *both* the token and its label, plus an `Arrow` to a logit bar.
- In raw SVG or HTML/CSS trees, an element has one parent — so adding the annotation either breaks the horizontal spacing or forces fragile bounding-box arithmetic.
- With `<Ref select="tok3" />`, multiple overlapping relations reference the same element without owning it. Even if `talk_build` does not bundle Bluefish directly, adopting **named-anchor relations** (or compiling D2 `steps:` / Bluefish specs at build time into `<g id>` SVG) directly eliminates the worst hand-SVG coordinate maintenance.

---

## Layer 2 — Primary artifact pointers
- Bluefish UIST '24 paper & reading: [arXiv:2307.00146](https://arxiv.org/abs/2307.00146) · [reading](../related-work/readings/pollock2024-bluefish.md) · [bluefishjs.org](https://bluefishjs.org/)
- D2 Terrastruct (`layers`/`scenarios`/`steps`): [d2lang.com/tour/composition](https://d2lang.com/tour/composition/)
- Penrose (Ye et al., SIGGRAPH 2020): DOI `10.1145/3386569.3392375` · [penrose.cs.cmu.edu](https://penrose.cs.cmu.edu/)
- Pikchr: [pikchr.org](https://pikchr.org/) · `elkjs`: [github.com/kieler/elkjs](https://github.com/kieler/elkjs)
- Chalk (Python functional diagrams): [chalk-diagrams.github.io](https://chalk-diagrams.github.io/)
- Typst Fletcher & CeTZ: [typst.app/universe/package/fletcher](https://typst.app/universe/package/fletcher/), [typst.app/universe/package/cetz](https://typst.app/universe/package/cetz/)
- Rough.js: [roughjs.com](https://roughjs.com/)
