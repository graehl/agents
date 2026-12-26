# Survey: Slide-ready infoviz, diagram, and animation systems for technical ML talks

**Mode:** grounded (fetch + read of primary academic anchors, plus live 2025–2026 web survey of visualization, diagramming, and presentation toolchains). Academic citations live in [related-work/papers.yaml](related-work/papers.yaml); full texts are under `related-work/extract/<key>/` with per-paper reading notes in `related-work/readings/`.

**Coverage cutoff:** 2026-12-25. **Search scope:** Web survey of 2024–2026 slide/infoviz/diagram/animation ecosystems (Observable Plot, Vega-Lite/`vl-convert`, D3, Apache ECharts, Typst Touying/CeTZ/Fletcher/Lilaq, D2, Mermaid/ELK, Bluefish/GoFish, Penrose, Pikchr, Chalk, Rough.js/Excalidraw, Shiki Magic Move, GSAP Flip, CSS View Transitions, Slidev, Reveal.js Auto-Animate, Manim Slides, Motion Canvas) and mechanistic ML visualizers (Transformer Explainer, 3Blue1Brown, `bbycroft.net/llm`, Distill/Transformer Circuits, Sasha Rush), grounded against our live `talk_build` implementation (`talk_build/chart.py`, `talk_build/motion.py`, `talk_build/table.py`, `topics/slide-visuals.md`, `topics/paper-talk.md`).

**Cross-link note (Stage 1 / Gate 1–2):** This survey is Stage 2 of the Boss-gated Talk Authoring System Plan and is structured to cross-link directly with Stage 1's concrete `~/draft` failure specimens in `gaps/sketches/talk-system-plan.md` at Gate 1/2.

**Target regime:** Technical/ML conference and lab talks — projector-legible (≥30 px on a 1600–1700 px stage), viewed for ~45–75 seconds while listening, with **meaningful state transitions and progressive click reveals (`at=`, `to=`) as first-class goals**, and a **hard zero-network runtime constraint** when presenting or viewing. Single-file HTML output is a nice plus (not a hard blocker), and build speed is not a hard blocker.

Vocabulary: [GLOSSARY.md](GLOSSARY.md). Concept pages:
- [declarative-charts-and-grammars](concepts/declarative-charts-and-grammars.md)
- [declarative-diagrams-and-relations](concepts/declarative-diagrams-and-relations.md)
- [animated-transitions-and-motion](concepts/animated-transitions-and-motion.md)
- [mechanistic-ml-specimens](concepts/mechanistic-ml-specimens.md)
- [presentation-ui-qa-and-voice-aids](concepts/presentation-ui-qa-and-voice-aids.md) *(Stage 4A addendum: Q&A navigation, sandbox-safe presenter HUD, and optional offline local-ASR aids)*

## Reading depth

All 4 primary academic anchors were fetched cleanly via `arxiv-html` (99.7–100.0% block fidelity) and read through Abstract, Introduction, Related Work, and core system design:
- `pollock2024-bluefish` ([reading](related-work/readings/pollock2024-bluefish.md)) — declarative relations & compound scenegraphs
- `cho2024-transformer-explainer` ([reading](related-work/readings/cho2024-transformer-explainer.md)) — token-centric Sankey ML dataflow & abstraction zoom
- `kim2020-gemini` ([reading](related-work/readings/kim2020-gemini.md)) — declarative staged chart transitions & perceptual cost
- `zong2022-animated-vegalite` ([reading](related-work/readings/zong2022-animated-vegalite.md)) — unifying static, interactive, and animated encodings

---

## 1. Bottom line

1. **Do NOT replace `talk_build`'s core chart engine with Vega-Lite, Observable Plot, or ECharts.** General-purpose charting libraries do not enforce projector typography (≥30 px, direct end-labels, zero legends), grayscale-safe semantic roles (`.focus`/`.rival`/`.good`/`.wrong`/`.estimated`), or deterministic `<g id="chart.item">` click-highlight + reading-view parity. Wiring those invariants onto an external chart library costs more glue code than implementing the missing canonical ML forms directly in `talk_build/chart.py` (~120–200 lines of Python SVG per form).
2. **Add 4–5 missing canonical ML-talk forms natively to `talk_build/chart.py` (Tier 1):** `pareto` (2D scatter + step frontier + iso-slope/budget curves), `waterfall` (component-by-component gain/loss bridge), `dumbbell` / `slope` (paired before→after with optional multi-seed intervals), and `stacked` (diverging win/tie/loss and 100% error-taxonomy breakdown), plus extending `states:` to `lines` and new forms.
3. **Integrate 2 lightweight build-time tools offline (Tier 2):**
   - **Token-level diff + FLIP morphing** (Shiki Magic Move style, ~100 lines of zero-network JS + build-time tokenizer/diff) for both **annotated ASR/MT/LLM text diffs** and **progressive code/pseudocode reveals**.
   - **D2 (`d2` Go binary, offline CLI)** compiled at build time into inline SVG with `steps:` mapped onto `talk_build` states and `at=` node/edge targets — eliminating hand-authored coordinate SVGs for pipeline/architecture diagrams.
4. **Keep bespoke mechanistic/geometric visuals at a clean boundary (Tier 3):** Use `talk_build`'s `.scene.js` (or Python `chalk-diagrams` / Bluefish compiled at build time to SVG with `<g id>`) for 2D tensor/attention/token-flow mechanisms, and offline local `<video>` (Manim Slides / Motion Canvas) **only** for true 3D camera/vector-space animations. Use `vl-convert` (Vega-Lite) or Observable Plot (`linkedom`) strictly as an offline static-SVG escape hatch for one-off statistical plots.

---

## 2. Broad package & authoring-system comparison matrix

| Package / System | Category | Offline / zero-network build & runtime | Click-target (`at=`) & semantic role wiring | Animation / state transitions | ML-talk fit & verdict |
|---|---|---|---|---|---|
| **`talk_build` (current)** | Markdown deck + Python SVG (`bars`, `lines`, `dots`, `table`, `.scene.js`) | **100% offline**, single HTML, 0 chart runtime JS | **Native:** `<g id="chart.item">`, `var(--focus..wrong)`, grayscale dashes/markers | Build-time 30fps SVG frame-diff (`bars`, `dots`, `.scene.js`); strict same-DOM invariant | **Keep as backbone;** expand native chart forms + relax motion bottlenecks |
| **Observable Plot** ([docs](https://observablehq.com/plot/)) | Declarative JS mark grammar | Node + `linkedom` → static SVG (0 KB runtime) | Needs custom wrapper for `<g id>` + role CSS + direct-label collision | Static; needs external FLIP/baked frames | **Escape hatch / inspiration:** concise idioms for waterfall, slope, dumbbell, Pareto |
| **Vega-Lite + `vl-convert`** ([repo](https://github.com/vega/vl-convert)) | JSON Grammar of Graphics | Rust/Python binary → static SVG (**zero Node/browser**) | Moderate (`mark-*` groups; needs post-tagging for `at=`) | Static SVG only; [Animated Vega-Lite](related-work/readings/zong2022-animated-vegalite.md) needs Vega JS runtime | **Offline escape hatch** for non-canonical exploratory plots (matches `pareto-figures.md`) |
| **Apache ECharts** ([docs](https://echarts.apache.org/)) | Declarative JS option chart engine | Offline JS bundle (~150–300 KB tree-shaken) or SSR SVG | Poor for external CSS `at=` dimming; owns DOM & theme | **Best-in-class `universalTransition`** (morphs bar↔pie↔scatter by `id`) | **Embedded widget only** when cross-chart-type live morphing is essential |
| **D3** ([d3js.org](https://d3js.org/)) | Low-level JS scales/DOM/transitions | Node or small offline bundle (~20–30 KB modular) | Full manual control | Imperative `.transition()` (high bug rate: 7/11 devs erred in [Gemini](related-work/readings/kim2020-gemini.md)) | **Avoid for routine slides;** only for bespoke interactive/mechanistic scenes |
| **D2 (Terrastruct)** ([d2lang.com](https://d2lang.com/)) | Declarative text-to-diagram (`dagre`/`elk`/`tala`) | Single offline Go binary → SVG | Good: node/edge IDs + CSS vars; themeable | **Native `steps:` / `scenarios:`** progressive inheritance → animated/multi-board SVG | **Top Tier-2 candidate** for architecture/pipeline/state-step diagrams |
| **Mermaid + ELK** ([mermaid](https://mermaid.js.org/), [elkjs](https://github.com/kieler/elkjs)) | Typology diagrams / graph layout | `mmdc` (heavy Puppeteer) or `elkjs` + `elkjs-svg` (Node) | Awkward defaults; rigid styling | Static; requires manual SVG post-processing | **Skip Mermaid** (inferior layout/aesthetics vs. D2); `elkjs` useful only if building a custom graph renderer |
| **Bluefish / GoFish** ([bluefish](https://bluefishjs.org/), [reading](related-work/readings/pollock2024-bluefish.md)) | Relational diagramming (`<Ref>`) + Gestalt chart operators | TS/JSX (Node) → static SVG | Named marks (`name=`) map cleanly to `<g id>` | Static per render; parameterized state functions | **High architectural influence** (named-anchor annotations); optional build-time SVG generator for custom ML schematics |
| **Penrose (CMU)** ([cmu](https://penrose.cs.cmu.edu/)) | Constraint-optimized math diagrams (L-BFGS) | `roger` CLI → SVG / SVG-TeX | Good substance/style split | Poor determinism across seeds for frame-to-frame tweening | **Niche:** mathematical/topological proofs only |
| **Pikchr** ([pikchr.org](https://pikchr.org/)) | Procedural PIC-style markup | Single ANSI-C binary → raw SVG | Clean raw SVG | None | **Skip** in favor of D2 (automatic routing + `steps:`) |
| **Chalk** ([docs](https://chalk-diagrams.github.io/)) | Python functional diagram combinators (`\|`, `/`, `+`) | Pure Python (PyCairo) → SVG/PDF | Clean programmatic SVG | Frame generation in Python | **Strong build-time helper** for ML authors drawing proportional tensor/attention grids |
| **Rough.js / Excalidraw** ([roughjs](https://roughjs.com/)) | Sketchy hand-drawn SVG/Canvas | <9 kB JS or offline SVG export (`excalidraw-animate` SMIL) | Manual `<g id>` | Draw-on / pulse SMIL/CSS | **Optional aesthetic mode** for conceptual intuition sketches (never measured benchmarks) |
| **Shiki Magic Move** ([docs](https://shiki-magic-move.netlify.app/)) | Token-level diff + FLIP code morphing | Build-time Shiki tokenization + ~5 KB offline FLIP JS | Native per-click token highlighting & morph | **Best-in-class** for progressive code/pseudocode/text diffs | **Top Tier-2 candidate** (pattern + tiny runtime for code & transcript diffs) |
| **GSAP Flip / CSS View Transitions** | DOM/SVG layout FLIP / browser snapshot morph | Offline (~35 KB GSAP; 0 KB native CSS View Transitions) | Works on any DOM/SVG container | Great for layout/card/panel shifts; CSS View Transitions cannot morph internal SVG path vertices | Use **CSS View Transitions** (0 KB) for panel/card shifts; keep SVG vertex tweening in `motion.py` |
| **Typst (Touying + CeTZ + Fletcher + Lilaq)** | Unified Rust typesetting + slides + plots + diagrams | Millisecond offline CLI (`typst compile`) → PDF/SVG | N/A for HTML `at=`; native `#pause`/`#meanwhile` | Discrete step frames (no smooth tweening); **article mode** mirrors `talk.md` reading view | **Strong alternative ecosystem** if moving to PDF/Beamer replacement; incompatible with `talk.md` single-HTML interactive clicks |
| **Slidev / Reveal.js Auto-Animate** | Vue SPA slides / HTML section morphing | Static SPA dir (Slidev) / already in `talk_build` (Reveal.js) | `v-clicks` (Slidev) / `data-id` across sections (Reveal.js) | Magic Move + slide-to-slide auto-animate | **Do not migrate to Slidev** (loses reading view, `check`/`shots`, single-HTML); borrow Magic Move idiom instead |
| **Manim Slides / Motion Canvas** | Python math engine / TS Canvas generator | Offline HTML + local WebM/MP4 clips | Clip-level pause/loop (no inline SVG `at=`) | **Unmatched** for 3D geometry, vector spaces, continuous fields | **Reserve strictly for 3D/geometric clips** embedded as local offline `<video>` |

---

## 3. Canonical ML-talk slide patterns: specimens, `talk.md` friction, and verdicts

### Pattern 1: Pareto frontiers with iso-slope / budget curves

- **Why it matters in ML talks:** Quality vs. cost (WER vs. latency/RTFx, accuracy vs. params/VRAM/FLOPs, win-rate vs. inference tokens) is the single most common ML decision slide. Tables hide dominance; a 2D scatter with a step frontier and iso-slope/budget reference curves makes the trade-off immediate (`topics/pareto-figures.md`).
- **Superior external specimen & compact source (Observable Plot):**
  ```js
  Plot.plot({
    x: {type: "log", label: "Model size (MB, log scale) →"},
    y: {label: "↑ Accuracy (%)", domain: [70, 96]},
    marks: [
      // Iso-budget / ceiling rule + iso-slope trade-off contour
      Plot.ruleX([1000], {strokeDasharray: "6,6", stroke: "#888"}),
      Plot.line(isoCurve, {x: "mb", y: "acc", stroke: "#cbd5e1", strokeDasharray: "4,4"}),
      // Step Pareto frontier through non-dominated points
      Plot.line(frontier, {x: "mb", y: "acc", curve: "step-after", stroke: "var(--focus)", strokeWidth: 3}),
      // Dominated (hollow) vs frontier (solid) points + direct labels
      Plot.dot(models, {x: "mb", y: "acc", fill: d => d.frontier ? `var(--${d.role})` : "#fff", stroke: d => `var(--${d.role})`, r: 7}),
      Plot.text(models, {x: "mb", y: "acc", text: "name", dx: 10, textAnchor: "start"})
    ]
  })
  ```
- **Current `talk.md` workaround & concrete friction:**
  - `talk_build/chart.py` only supports `bars`, `lines`, and `dots` (`chart.py:27-31`).
  - Authors either (a) split the trade-off into two side-by-side `.compare .own-scales` bar charts (like `#own-scales` in `talk_build/specimen/talk.md:240-272`), which **destroys 2D dominance geometry**, or (b) drop to a Matplotlib script or hand-authored 1600px SVG with manual label collision avoidance, manual frontier step paths, and manual `<g id="...">` grouping.
  - Even if hacked into `form: lines`, `chart.py:154` (`distinct()`) forbids two series sharing a role, `lines` connects points monotonically rather than plotting 2D labeled systems, and there is no vertical reference line, frontier step-line, or iso-curve primitive.
- **Click highlights (`at=`), roles, & animation:**
  - Native `form: pareto` gives every system point + direct label `<g id="chart.sys-id">`, every iso-curve/budget line `<g id="chart.budget">`, and the frontier `<g id="chart.frontier">`.
  - Roles map cleanly: frontier points solid (`--focus`/`--rival`), dominated points hollow, `--estimated` dashed ring.
  - **Animation (`states:`):** Moving a system's `(x, y)` after quantization/pruning/repair (e.g., `to="quantized"`) animates the dot gliding toward the upper-left/upper-right while updating the frontier step-line — high perceptual payoff.
- **Zero-network offline verdict:** 100% pure Python SVG in `talk_build/chart.py`; zero external runtime.
- **Architectural verdict:** **Add native `talk_build` declarative `form: pareto` (P0).**

---

### Pattern 2: Factor-decomposition / waterfall bridges (component-by-component gain/loss)

- **Why it matters in ML talks:** Ablation recipes, training-stage gains (stock → SFT → noise aug → LM fusion → pruning), or latency/memory breakdowns where each bar starts where the previous bar ended and shows signed \(\Delta\) contributions plus start/end totals.
- **Superior external specimen & compact source (Observable Plot):**
  ```js
  Plot.plot({
    x: {domain: steps.map(d => d.name)},
    y: {label: "WER (%)"},
    marks: [
      Plot.barY(steps, {
        x: "name", y1: "prior", y2: "accu",
        fill: d => d.total ? "var(--context)" : d.delta < 0 ? "var(--good)" : "var(--wrong)"
      }),
      Plot.ruleY(steps, {x1: "name", x2: (d, i) => steps[i+1]?.name, y: "accu", strokeDasharray: "3,3"}),
      Plot.text(steps, {x: "name", y: "accu", text: d => d.total ? `${d.accu}%` : `${d.delta > 0 ? "+" : ""}${d.delta}`, dy: -12})
    ]
  })
  ```
- **Current `talk.md` workaround & concrete friction:**
  - `talk_build/specimen/talk.md:290-308` (`#step-by-step`) approximates this with `form: bars` + `from=previous`: each row draws a full bar from `0` to the new total (`24.6 → 19.2 → 16.8 → 13.4`).
  - **Friction:** Because `bars` always anchors at `0` (`slide-visuals.md:208`), the audience must mentally subtract adjacent bar lengths to see *which* component drove the biggest gain (e.g., `-5.4` vs `-2.4` vs `-3.4`), and **regressions (positive error deltas) or trade-off components (+0.6 WER cost for -60% memory)** cannot be visually distinguished as floating signed deltas with connector rules.
- **Click highlights (`at=`), roles, & animation:**
  - Each step is `<g id="bridge.step-id">` (floating bar + connector dashed line + signed delta label).
  - Semantic roles auto-assign `.good` / `.wrong` by `better: lower|higher` sign, with `.focus` on the key proposed component and `.context` on start/end total anchors.
  - **Animation:** Progressive click reveal (`ahead=blur` or growing each floating bar from `prior` to `accu` along the connector line) directly mirrors how speakers walk through a recipe.
- **Zero-network offline verdict:** 100% pure Python SVG in `talk_build/chart.py`.
- **Architectural verdict:** **Add native `talk_build` declarative `form: waterfall` (P0).**

---

### Pattern 3: Before/after slopegraphs, paired dumbbells, and multi-seed uncertainty intervals

- **Why it matters in ML talks:** Comparing one intervention across 4–8 benchmarks/languages/slices (before vs. after alignment, clean vs. noisy, base vs. merged), where the *length and direction of the gap* per slice is the claim, often alongside multi-seed uncertainty ranges.
- **Superior external specimen & compact source (Observable Plot dumbbell + slopegraph):**
  ```js
  // Paired dumbbell with directional connector + multi-seed range
  Plot.plot({
    y: {domain: rows.map(d => d.task)},
    marks: [
      Plot.ruleY(rows, {y: "task", x1: "before", x2: "after", stroke: d => d.after < d.before ? "var(--good)" : "var(--wrong)", strokeWidth: 5}),
      Plot.dot(rows, {y: "task", x: "before", fill: "var(--rival)", r: 7}),
      Plot.dot(rows, {y: "task", x: "after", fill: "var(--focus)", r: 7}),
      Plot.text(rows, {y: "task", x: "after", text: d => `${d.after - d.before > 0 ? "+" : ""}${(d.after - d.before).toFixed(1)}`, dx: 12})
    ]
  })
  ```
- **Current `talk.md` workaround & concrete friction:**
  - `talk_build/chart.py` already has `form: dots` with multi-series values (`#dots` in `specimen/talk.md:173-194`) and single-series seed range whiskers `[val, lo, hi]` (`#ranges` in `specimen/talk.md:196-214`).
  - **Friction:** (1) Multi-series `dots` draws isolated dots with **no connecting segment or directional arrowhead** between paired `before`→`after` series, so viewers cannot scan delta magnitude or sign reversals (regressions vs. improvements) across rows; (2) no automatic delta label (`-10.5%`); (3) no two-column slopegraph mode for rank-crossing comparisons (`A` overtakes `B`).
- **Click highlights (`at=`), roles, & animation:**
  - `at="chart.row-id"` highlights the whole dumbbell (start dot + directional connector + end dot + delta) or `at="chart.before"` / `at="chart.after"` highlights one side; `to="after"` animates the end dot sliding out from the start dot while stretching the connector bar (strongest object-constancy cue in Heer & Robertson 2007).
- **Zero-network offline verdict:** 100% pure Python SVG — a small extension to `dots` (`connect: [before, after]` / `form: dumbbell` + optional `form: slope`).
- **Architectural verdict:** **Extend native `talk_build/chart.py` (`connect:` on `dots` / `form: dumbbell` & `slope`, P1).**

---

### Pattern 4: Stacked win/tie/loss & error-taxonomy breakdowns

- **Why it matters in ML talks:** LLM-as-a-judge / human preference evaluations (Win / Tie / Loss diverging around 0%), ASR/NLP error taxonomies (Substitution / Deletion / Insertion), or GPU step-time / memory breakdowns (Compute / Comms / Optimizer / Activations) summing to 100%.
- **Superior external specimen & compact source (Observable Plot diverging stacked bar):**
  ```js
  Plot.plot({
    x: {tickFormat: Math.abs, label: "Preference share (%)"},
    marks: [
      Plot.barX(evals, {
        y: "model", x1: "x0", x2: "x1",
        fill: d => ({win: "var(--good)", tie: "var(--context)", loss: "var(--wrong)"})[d.outcome]
      }),
      Plot.ruleX([0], {stroke: "var(--ink)", strokeWidth: 2})
    ]
  })
  ```
- **Current `talk.md` workaround & concrete friction:**
  - Completely unsupported in `talk_build/chart.py`: `bars` takes a single scalar `value` per row (`chart.py:234`).
  - Authors must either print a 3-column table (hiding the proportional balance and zero-center symmetry) or hand-author an SVG with manual segment `x`/`width` math and label-fitting checks (hiding small labels <6% so they don't collide).
- **Click highlights (`at=`), roles, & animation:**
  - Supports both `mode: 100%` (composition/taxonomy) and `mode: diverging` (centered on `tie` or `0` for Win/Tie/Loss).
  - `at="chart.win"` highlights the Win segment across all models; `at="chart.model-a"` highlights one full row; `states:` smoothly morphs segment shares across iterations (e.g., before vs. after RLHF).
- **Zero-network offline verdict:** 100% pure Python SVG in `talk_build/chart.py`.
- **Architectural verdict:** **Add native `talk_build` declarative `form: stacked` (with `mode: parts | 100% | diverging`, P1).**

---

### Pattern 5: Mechanistic / tensor / attention / decoding / distribution visuals

- **Why it matters in ML talks:** Explaining *how* attention routes information, how LoRA low-rank factors compress updates, how KV-cache scales, or how temperature/top-p reshapes next-token probabilities. As shown in `cho2024-transformer-explainer` ([reading](related-work/readings/cho2024-transformer-explainer.md)), **token-centric dataflows, proportional tensor grids, and live/stepped probability distributions beat both raw equations and generic box-and-arrow diagrams**.
- **Superior external specimens & compact source:**
  - *Token-centric dataflow & attention zoom:* [Transformer Explainer](https://poloclub.github.io/transformer-explainer/) (Sankey-style token strips whose width = embedding dim, expanding in-place into Q/K/V and softmax bars).
  - *Relational diagram with cross-cutting callouts (Bluefish JSX, `2307.00146.md:214-243`):*
    ```jsx
    <Bluefish>
      <StackH spacing={24}>
        <Token name="t1">The</Token>
        <Token name="t2">cat</Token>
        <Token name="t3">sat</Token>
      </StackH>
      <Arrow stroke="var(--focus)"><Ref select="t3" /><Ref select="t2" /></Arrow>
      <Background fill="var(--focus-bg)"><StackV spacing={12}><Text>subject</Text><Ref select="t2" /></StackV></Background>
    </Bluefish>
    ```
  - *Proportional tensor contraction (Python `chalk-diagrams`):*
    ```python
    # Low-rank LoRA bottleneck W + A @ B drawn to scale
    W = rectangle(8, 8).fill_color("lightgray")
    A = rectangle(1, 8).fill_color("#2563eb")
    B = rectangle(8, 1).fill_color("#2563eb")
    diagram = W | text("+") | (A | text("×") | B)
    diagram.render_svg("lora_rank.svg")
    ```
- **Current `talk.md` workaround & concrete friction:**
  - `talk_build` provides raw hand SVG (`<g id="...">`) or `.scene.js` (`talk_build/motion.py`).
  - **Friction:** (1) Hand-writing 1600px SVG strings for matrices, token arcs, or attention heatmaps is tedious and brittle on edits; (2) `.scene.js` enforces a strict **same-element-tree invariant** (`motion.py:57-67`), so expanding a collapsed block into a Q/K/V sub-diagram requires pre-allocating every hidden sub-element at `opacity: 0` in all frames; (3) no built-in primitive for attention heatmaps/token arcs or distribution bars with shaded cutoff regions.
- **Click highlights (`at=`), roles, & animation:**
  - Pre-baking 2–3 curated states (e.g., `overview` → `attn-expanded` → `T=0.2`) into SVG with `<g id>` groups + `var(--focus)` preserves 100% offline speed and full `at=`/`to=` control.
  - True 3D geometric intuitions (3Blue1Brown / `bbycroft`) should be pre-rendered via **Manim Slides** to local offline WebM/MP4 clips rather than embedding WebGL/ONNX runtimes.
- **Zero-network offline verdict:** Static/baked SVG (from `.scene.js`, `chalk-diagrams`, or build-time Bluefish) or local `<video>` — 100% offline.
- **Architectural verdict:** **Hybrid — (a) add lightweight native `form: heatmap` / `token-arcs` or `region:` shading on `bars` for decoding/attention slides (P2); (b) keep bespoke 2D mechanisms in `.scene.js` / build-time `chalk` or Bluefish SVG (relaxed `motion.py` enter/exit opacity); (c) keep 3D geometry as offline Manim Slides `<video>`.**

---

### Pattern 6: Annotated text / sequence / transcript / translation diffs & progressive code morphs

- **Why it matters in ML talks:** Opening with concrete specimens (`topics/paper-talk.md` § Decide what the talk says) — ASR transcripts (ref vs. baseline vs. proposed with SUB/DEL/INS alignment), MT/LLM before→after generations, prompt ablations, or 10-line algorithm/PyTorch pseudocode walkthroughs.
- **Superior external specimen & compact source (Shiki Magic Move in Slidev):**
  ````markdown
  ````md magic-move
  ```python
  loss = cross_entropy(logits, targets)
  ```
  ```python
  loss = cross_entropy(logits, targets, reduction="none")
  keep = loss < quantile(loss, 0.9)   # drop memorized outliers
  loss = loss[keep].mean()
  ```
  ````
  ````
  Tokens that remain unchanged glide smoothly via FLIP to their new positions; removed tokens fade out; inserted tokens fade in — preserving visual continuity without duplicating slides.
- **Current `talk.md` workaround & concrete friction:**
  - `talk_build/specimen/talk.md:57-76` (`#before-and-after`) stacks two separate `::: {.card}` blocks with manually authored `[fifth council]{.mark .wrong}` spans.
  - **Friction:** (1) No automatic word/token diffing — authors hand-tag every differing span, risking silent mismatch with real eval outputs; (2) no aligned token-by-token correspondence between ref/hyp1/hyp2; (3) no smooth FLIP transition when stepping through a 3-stage prompt/code/transcript transformation, forcing cluttered multi-card slides.
- **Click highlights (`at=`), roles, & animation:**
  - A native `::: {.diff}` / `::: {.code-steps}` block computes token-level Myers diff at build time, wraps diff hunks in semantic classes (`.wrong` for deletions/errors, `.good` for insertions/fixes, `.focus` for active hunk) with auto-generated IDs for `at="diff.step2"`, and animates unchanged tokens via a ~100-line zero-network FLIP pass in `talk.js`.
  - Reading/print view cleanly renders the side-by-side or annotated inline diff without JS.
- **Zero-network offline verdict:** 100% offline (build-time tokenization/diff + tiny inline FLIP JS in `talk.js`; no CDN Shiki WASM at runtime).
- **Architectural verdict:** **Add native `talk_build` `diff` / `magic-move` block (build-time diff + offline FLIP runtime, P1).**

---

### Pattern 7: Architecture / dataflow / pipeline state-step diagrams

- **Why it matters in ML talks:** Training pipelines, RLHF/GRPO rollout loops, distributed parallelism (DP/TP/PP), or multi-stage inference systems where showing *which stage is active or changed* on each click is the point.
- **Superior external specimen & compact source (D2 with progressive `steps:`):**
  ```d2
  prompt: Prompt Batch -> policy: Policy LLM -> reward: Reward Model
  steps: {
    active_rollout: {
      policy.style.stroke: "var(--focus)"
      policy.style.stroke-width: 4
    }
    add_kl: {
      ref: Frozen Ref LLM
      policy -> ref: KL penalty { style.stroke: "var(--rival)" }
    }
  }
  ```
- **Current `talk.md` workaround & concrete friction:**
  - `topics/slide-visuals.md:72` routes all mechanisms/flows to hand-authored 1600px SVG (`<g id="...">`).
  - **Friction:** Every added box or longer label requires recomputing `x`, `y`, `width`, and orthogonal `<path d="M... L...">` arrow coordinates by hand. Hand-coded SVGs also frequently drift into `drawn-words` anti-patterns or suffer text overflow on `talk shots`.
- **Click highlights (`at=`), roles, & animation:**
  - Running the offline `d2` Go binary at build time compiles `.d2` blocks (or `.d2` files) into inline SVG with automatic ELK/dagre routing.
  - Post-processing D2 node/edge IDs into `talk_build`'s `<g id="diag.node">` + mapping D2 classes (`focus`, `rival`, `good`, `wrong`, `estimated`) to `var(--focus)` CSS variables wires D2 directly into `at="diag.policy"` and `to="add_kl"`!
- **Zero-network offline verdict:** 100% offline (`d2` is a single static Go binary; outputs pure inline SVG with zero runtime JS).
- **Architectural verdict:** **Wrap offline-bundled `d2` CLI at build time (P1), with thin post-processor for `<g id>` targets and `talk_build` CSS role variables.**

---

## 4. Ranked Stage 3 build candidates

| Rank | Candidate | Mechanism | Patterns unlocked | Zero-network & `at=`/`role` fit | Est. effort |
|---|---|---|---|---|---|
| **P0-1** | **Native `form: pareto`** in `talk_build/chart.py` | Pure Python SVG: 2D scatter (`log` x/y), step frontier, iso-slope/budget curves, solid/hollow dominance, direct label collision avoidance, `states:` | Pattern 1 (Pareto frontiers) | 100% native; 0 KB runtime | Small–Medium (~200 LOC) |
| **P0-2** | **Native `form: waterfall`** in `talk_build/chart.py` | Pure Python SVG: floating `prior→accu` delta bars, dashed connectors, signed labels, total anchors, `better:` auto-roles, `states:` / progressive reveal | Pattern 2 (factor decomposition / ablation bridges) | 100% native; 0 KB runtime | Small (~150 LOC) |
| **P1-1** | **Native `connect:` / `form: dumbbell` & `slope`** in `talk_build/chart.py` | Extend `dots` with paired directional connectors + delta labels + multi-seed range bars + two-column slopegraph mode | Pattern 3 (before/after paired comparisons) | 100% native; 0 KB runtime | Small (~140 LOC) |
| **P1-2** | **Native `form: stacked`** (`parts \| 100% \| diverging`) in `talk_build/chart.py` | Pure Python SVG: horizontal stacked & zero-centered diverging bars with smart inside/outside label placement and `states:` | Pattern 4 (win/tie/loss, error taxonomy, latency breakdown) | 100% native; 0 KB runtime | Small (~150 LOC) |
| **P1-3** | **Offline `d2` build-time integration** | Invoke local `d2` binary for `.d2` fenced blocks/files; map node/edge IDs → `at=` targets, D2 `steps:` → `to=` states, classes → `var(--role)` | Pattern 7 (architecture & pipeline diagrams) | 100% offline SVG; 0 KB runtime | Medium (~200 LOC glue + binary check) |
| **P1-4** | **Native `diff` / `magic-move` block** | Build-time Myers token diff (text/ASR/MT or code via Pygments/Shiki) + ~100-line offline FLIP runtime in `talk.js` | Pattern 6 (transcript/translation diffs & code walkthroughs) | 100% offline; ~3 KB JS | Medium (~250 LOC) |
| **P2-1** | **Relax `motion.py` + `lines` `states:` + staged transitions** | Allow `states:` on `lines`; add Gemini-inspired staged steps (`rescale` → `move`) and auto enter/exit `opacity` fading so `.scene.js` doesn't crash on dynamic elements | Patterns 1–5 (smooth motion across all forms) | 100% offline build-time diffing | Medium (~200 LOC) |
| **P2-2** | **Mechanistic helpers (`heatmap` / `bars` cutoff region / offline `<video>` slot)** | Native attention heatmap / distribution cutoff shading in `chart.py`; clean offline `<video>` support for Manim Slides 3D clips; optional `vl-convert` / `chalk` static SVG escape hatch | Pattern 5 (mechanistic ML visuals) | 100% offline | Small–Medium |

### Explicit anti-patterns (do NOT build in Stage 3)
- **Do not** embed live browser ML runtimes (ONNX/WASM GPT-2) or heavy dashboard chart runtimes (full Vega/ECharts) as the default path for slide decks.
- **Do not** adopt Mermaid (inferior routing and aesthetics compared to D2) or migrate away from `talk.md` to Slidev/Typst (would sacrifice our single-file HTML reading+slides+presenter parity, `talk check`, and `talk shots` QA loop).
- **Do not** rely on Reveal.js `data-auto-animate` across duplicated slides as a substitute for in-slide `states:` (breaks one-beat-many-clicks authoring and reading-view collapse).

### Stage 4A addendum: Natural Q&A search UI, Presenter HUD, & offline voice-query sketch
See [concepts/presentation-ui-qa-and-voice-aids.md](concepts/presentation-ui-qa-and-voice-aids.md) for the grounded Stage 4A survey, Stage 4B-2 concrete implementation targets, and future-phase local-ASR voice-query sketch (explicitly **excluding** heuristic speech-to-talk-position alignment or auto-advance):
- **Stage 4B-2 target (P0):** Replace opaque `Details: 1 · 2 · … · 11` (`talk_build/talk.js:264-274`) with compact labeled detour chips + `+N more (/)` overflow pill; add a ~150-LOC zero-dependency `/` / `Cmd+K` **natural-search Q&A Jump Palette** searching beats, detours, notes, tooltips, and evidence entries; add a return-to-main-spine jump stack (`Alt+←`).
- **Stage 4B-2 target (P1):** Sandbox-safe in-tab **Presenter HUD** (`?view=presenter` / `P`) + `BroadcastChannel` two-tab sync (bypassing `window.open` popup blocks in YA/iframe viewers).
- **Future-phase sketch (not Stage 4B-2):** Optional localhost-only (`ws://127.0.0.1:18765`) **local-ASR voice-query companion** (comparing Sherpa-ONNX Zipformer INT8, Parakeet TDT 0.6B INT8, Moonshine ONNX, and `whisper.cpp` laptop CPU/RAM/latency budgets, plus push-to-talk / room-PA echo / privacy guardrails) feeding spoken queries into the same search box without ever hijacking the projector.

---

## 5. Primary literature anchors (Layer 0 triage)

- **`pollock2024-bluefish`** ([arXiv:2307.00146](https://arxiv.org/abs/2307.00146) · [reading](related-work/readings/pollock2024-bluefish.md)) — *Bluefish: Composing Diagrams with Declarative Relations* (UIST '24). Relaxes tree-owned UI components into overlapping declarative relations (`<Ref>`), solving cross-hierarchy callouts and enclosures without manual bounding-box math.
- **`cho2024-transformer-explainer`** ([arXiv:2408.04619](https://arxiv.org/abs/2408.04619) · [reading](related-work/readings/cho2024-transformer-explainer.md)) — *Transformer Explainer* (CHI '26). Empirical proof (\(n=90\)) that token-centric Sankey dataflows + progressive abstraction zoom + concrete logit/sampling visualizations outperform static blogs/videos for mechanistic ML understanding.
- **`kim2020-gemini`** ([arXiv:2009.01429](https://arxiv.org/abs/2009.01429) · [reading](related-work/readings/kim2020-gemini.md)) — *Gemini* (IEEE TVCG '20). Separates start/end states from staged transition specs; 7/11 experienced D3 devs introduced animation bugs that declarative staged transitions eliminated.
- **`zong2022-animated-vegalite`** ([arXiv:2208.03869](https://arxiv.org/abs/2208.03869) · [reading](related-work/readings/zong2022-animated-vegalite.md)) — *Animated Vega-Lite* (IEEE TVCG '22). Unifies static small multiples, interactive selections, and keyframe animations under one spec with explicit `key` constancy and `rescale` viewport policy.
