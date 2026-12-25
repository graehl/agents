**Source:** *Transformer Explainer: Learning LLM Transformers with Interactive Visual Explanation and Experimentation* — [PDF](https://arxiv.org/pdf/2408.04619) · [arXiv](https://arxiv.org/abs/2408.04619)

---
key: cho2024-transformer-explainer
title: "Transformer Explainer: Learning LLM Transformers with Interactive Visual Explanation and Experimentation"
authors: [Aeree Cho, Grace C. Kim, Alexander Karpekov, Seongmin Lee, Alec Helbling, Benjamin Hoover, Zijie J. Wang, Minsuk Kahng, Duen Horng Chau]
year: 2026
venue: ACM CHI
arxiv: "2408.04619"
code_repo: https://github.com/poloclub/transformer-explainer
regime: "Interactive browser-based mechanistic explanation of decoder-only LLMs (GPT-2) for learners and talks"
adopt_triggers:
  - "Explaining token-level architectural mechanisms (attention, residual streams, sampling/temperature) where generic box-and-arrow block diagrams fail to show how concrete tokens transform"
  - "Need progressive zoom from high-level dataflow into one concrete math operation while preserving visual continuity"
fails_on:
  - "Directly embedding a live ONNX/WASM GPT-2 runtime inside a 1-minute offline conference slide deck (heavy payload, unnecessary live inference risk)"
  - "Arbitrary non-Transformer architectures without bespoke visual authoring"
---

## 2026-12-25 — `4-neon` (Stage 2 technical-talks survey; read Abstract, §§1–5)

### Layer 0 — Triage
- **Delta over prior:** Replaces static box-and-arrow Transformer diagrams (`Alammar 2018`) and unabstracted 3D tensor views (`Bycroft`) with a **token-centric Sankey-inspired continuous dataflow** where band width encodes embedding dimensionality, paired with animated abstraction-level expansion into Q/K/V attention and sampling distributions (`extract/cho2024-transformer-explainer/html/2408.04619.md:57-67, 113-122`).
- **Evidence ceiling & failure boundary:** 90-participant between-subjects user study showed statistically significant understanding and engagement gains over conventional blog and video resources (`:63-67`); over 490,000 real-world users (`:67`). However, it is a full interactive web app running live GPT-2 in-browser (Svelte + ONNX Runtime Web), not a reusable declarative slide grammar.
- **Adopt-when:** Distilling *visual idioms* for ML talk slides — specifically (1) foregrounding concrete input tokens as continuous visual ribbons, (2) encoding tensor width/dimensionality directly in ribbon thickness, and (3) animating the effect of a single hyperparameter (e.g., temperature / top-p) on a real next-token distribution.

### Layer 1 — Operational notes for `talk_build`
- **Four mechanistic design challenges (`:99-108`):**
  1. *C1 (Disconnected views):* Box-and-arrow component diagrams fail to show how each token representation evolves end-to-end; a continuous Sankey-like token ribbon preserves identity across layers (`:101, 117`).
  2. *C2 (Math overload):* Showing full Q/K/V matrix equations upfront overwhelms audiences; expand one component in-place via animated transition while keeping the surrounding flow visible (`:61, 103, 119`).
  3. *C3 (Sampling opacity):* Showing concrete logits → softmax → temperature/top-k/top-p probability bars beats anthropomorphizing temperature as "creativity" (`:63, 105`).
- **Distillation for 1-minute conference talks:** In `talk.md`, never ship a live WASM model in a slide deck; instead pre-compute 2–3 concrete states (e.g., `T=0.2` vs `T=1.0`, or before/after intervention) and step through them with `at="target" to="state"` in a declarative chart or baked `.scene.js` SVG.
