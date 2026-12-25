# Concept: Evocative mechanistic & conceptual ML-talk specimens

**Layer 0 — Triage**
- **Scope:** High-signal ML communication idioms that beat walls of equations and generic box-and-arrow block diagrams — spanning **Transformer Explainer (Polo Club)**, **3Blue1Brown (Manim)**, **Brendan Bycroft (`bbycroft.net/llm`)**, **Distill / Anthropic Transformer Circuits**, and **Sasha Rush (Annotated Transformer / Named Tensors / Chalk)**.
- **Delta over generic ML block diagrams:** Replaces labeled rectangles (`[Encoder] → [Attention] → [MLP]`) with **concrete, data-bearing visual encodings** — token-centric ribbons, geometric vector updates, live/pre-baked attention matrices, logit-to-probability bars under hyperparameter shifts, and aligned tensor-dimension grids.
- **Evidence ceiling & failure boundary:** Empirical user study (`cho2024-transformer-explainer`, \(n=90\)) confirms token-centric flow + progressive abstraction zoom significantly outperforms static blog/video explanations. Failure mode in live talks: dumping a full 3D WebGL explorer (`bbycroft`) or dense Distill essay onto a 1-minute slide overwhelms listeners; **conference talks must freeze 2–4 curated states** and step through them with speaker clicks.
- **Adopt-when:** Explaining *how* an algorithm, loss, attention pattern, decoding rule, or training intervention works mechanistically — especially right after opening with a concrete specimen and before showing aggregate benchmarks (`topics/paper-talk.md` § Decide what the talk says).

---

## Layer 1 — Five superior ML mechanistic idioms & how to distill them for 1-minute slides

### 1. Token-centric Sankey dataflow (`cho2024-transformer-explainer`)
- **Specimen:** [Transformer Explainer](https://poloclub.github.io/transformer-explainer/) ([reading](../related-work/readings/cho2024-transformer-explainer.md)). Input tokens (*"Data"*, *"visualization"*, *"powers"*) persist as 1D heatmap strips whose ribbon width scales with embedding dimension; clicking/expanding a block smoothly opens the internal Q/K/V matrix product without losing the surrounding token flow.
- **Why it beats block diagrams:** Listeners track *what happens to one concrete token* rather than memorizing abstract box names (`2408.04619.md:101, 117`).
- **1-minute slide distillation:** Pre-bake 2–3 states (overview ribbon → expanded attention head → output probability shift) as a structured SVG or `.scene.js` with `at="flow.tokens"`, `at="flow.attn" to="expanded"`, `at="flow.probs"`. Zero live ONNX/WASM needed.

### 2. Geometric vector-space updates (3Blue1Brown / Manim)
- **Specimen:** Grant Sanderson's *Deep Learning Ch. 5–6* ([3blue1brown.com/lessons/attention](https://www.3blue1brown.com/lessons/attention)). Words appear as vectors in space; attention computes a weighted sum of value-update arrows that *physically translate* an embedding vector from generic `"creature"` toward `"fluffy blue creature"`.
- **Why it beats formulas:** Turns \(\sum_j \alpha_{ij} W_V x_j\) into visible vector addition and direction alignment.
- **1-minute slide distillation:** For 2D projections (e.g., LoRA subspace update, representation collapse, weight averaging vs. repair), a declarative 2D vector/scatter scene (`*.scene.js` or native `scatter` with vector arrows + `states:`) conveys the geometry in <50 KB of SVG without needing a full Manim video render. Reserve Manim Slides strictly for true 3D camera rotations.

### 3. Logit-to-probability hyperparameter morph (Transformer Explainer / Distill)
- **Specimen:** Live softmax bar chart under `temperature` / `top-k` / `top-p` shifts (`2408.04619.md:63, 105`), showing how lowering \(T\) sharpens mass onto the top token while `top-p` truncates the tail with a visible cutoff line.
- **Why it beats prose:** Replaces vague metaphors (*"temperature = creativity"*) with exact probability mass redistribution on a real prompt.
- **1-minute slide distillation:** Already nearly supported by `talk_build` `form: bars` + `states:` + `reference:`! Adding a shaded "kept vs. truncated" region or stacked-mass indicator makes decoding/sampling slides 100% declarative in `talk.md`.

### 4. Circuit / attribution sub-graph over concrete tokens (Anthropic Transformer Circuits & Distill)
- **Specimen:** Elhage et al. (2021) *Mathematical Framework for Transformer Circuits* and Olah et al. (Distill) induction-head diagrams: a small 4–8 token prompt on the bottom, thin curved attention arcs whose opacity/width encodes weight, and highlighted residual-stream nodes showing the exact copy circuit (`[A][B] ... [A] → [B]`).
- **Why it beats generic graphs:** Every edge is grounded in a real prompt and measured attention/attribution weight, not schematic arrows.
- **1-minute slide distillation:** Declarative **token-arc / attention-matrix** primitive or small Bluefish/Chalk-compiled SVG where each arc group carries `<g id="head-3">` for `at="circuit.head-3"`.

### 5. Shape-faithful tensor contraction grids (Sasha Rush / `chalk-diagrams` / `bbycroft.net/llm`)
- **Specimen:** Sasha Rush's *Annotated Transformer* / *Named Tensors* / [Chalk](https://chalk-diagrams.github.io/) tensor-block diagrams and Brendan Bycroft's [3D LLM Visualization](https://bbycroft.net/llm). Matrix dimensions \((B, T, d)\) are drawn proportionally as tiled grids so broadcasting, head splitting, KV-cache growth, or low-rank \(A \cdot B\) bottlenecks are visually obvious by area.
- **Why it beats equations:** A low-rank LoRA bottleneck (\(d \times r\) times \(r \times d\)) or KV-cache memory explosion is immediately palpable when drawn to scale.
- **1-minute slide distillation:** 2D proportional tensor blocks built with Python `chalk-diagrams` (or a small `talk_build` tensor-grid helper) exported to SVG with `<g id>` per matrix factor, avoiding 3D WebGL complexity during live talks.

---

## Layer 2 — Primary artifact pointers
- Transformer Explainer (Cho et al., CHI '26): [arXiv:2408.04619](https://arxiv.org/abs/2408.04619) · [reading](../related-work/readings/cho2024-transformer-explainer.md) · [poloclub.github.io/transformer-explainer](https://poloclub.github.io/transformer-explainer/)
- 3Blue1Brown Attention & Transformers: [3blue1brown.com/lessons/attention](https://www.3blue1brown.com/lessons/attention)
- Brendan Bycroft LLM 3D Visualization: [bbycroft.net/llm](https://bbycroft.net/llm)
- Sasha Rush — The Annotated Transformer & Chalk: [nlp.seas.harvard.edu/annotated-transformer](https://nlp.seas.harvard.edu/annotated-transformer/) · [chalk-diagrams.github.io](https://chalk-diagrams.github.io/)
- Anthropic Transformer Circuits: [transformer-circuits.pub](https://transformer-circuits.pub/)
