**Source:** *Gemini: A Grammar and Recommender System for Animated Transitions in Statistical Graphics* — [PDF](https://arxiv.org/pdf/2009.01429) · [arXiv](https://arxiv.org/abs/2009.01429)

---
key: kim2020-gemini
title: "Gemini: A Grammar and Recommender System for Animated Transitions in Statistical Graphics"
authors: [Younghoon Kim, Jeffrey Heer]
year: 2020
venue: IEEE TVCG (VIS)
arxiv: "2009.01429"
code_repo: https://github.com/uwdata/gemini
regime: "Declarative multi-stage animated transitions between two single-view Vega statistical graphics"
adopt_triggers:
  - "Designing declarative state-to-state chart transitions (scale zoom, mark reorder, filtering, chart-type morph) without hand-coding imperative D3/JS timelines"
  - "Wanting staged transitions (e.g., rescale axes -> pause -> extend lines) with perceptual cost grounding"
fails_on:
  - "Multi-view/dashboard transitions or arbitrary non-chart mechanistic diagrams"
  - "Custom spatial trajectories (bundling, vector fields) — explicitly out of scope"
---

## 2026-12-25 — `4-neon` (Stage 2 technical-talks survey; read Abstract, §§1–3.1)

### Layer 0 — Triage
- **Delta over prior:** Separates animation authoring into explicit **start state**, **end state**, and a declarative **transition spec** composed of `step := (component, change, timing, enumerator)` blocks synchronized or concatenated on a timeline (`extract/kim2020-gemini/html/2009.01429.md:124-142`), avoiding both `gganimate`'s single-spec limit and D3's tangled imperative transitions (`:108-124`).
- **Evidence ceiling & failure boundary:** Summative study with 8 experienced D3 developers implementing 11 transitions: 9/11 replicable exactly in Gemini, 8/11 reachable by editing a top suggestion, and **7/11 hand-coded D3 animations had bugs that all Gemini transitions avoided** (`:41-47`). Limited to single-view Vega specs; no custom trajectory fields (`:69`).
- **Adopt-when:** Designing `talk_build`'s next-generation `states:` transition engine — specifically adopting explicit start/end keyframe declarations plus optional staged sub-steps (axis rescale before mark enter/exit) and slow-in/slow-out pacing.

### Layer 1 — Operational notes for `talk_build`
- **Empirical takeaways from prior perceptual studies (`:55-68`):**
  - Heer & Robertson (2007) found significant gains for animated transitions in object tracking and value estimation, with viewers preferring **staged** animations over simultaneous multi-change morphs (`:60-66`).
  - Robertson et al. (2008) noted animation was less efficient than static small multiples for exploratory analysis, **but preferred in a presentation context** (`:60`) — directly matching our dual reading-view (small multiples / final state) + slide-view (animated state transition) architecture.
  - Slow-in/slow-out easing outperformed linear pacing in object-tracking tasks (`:66`).
- **Contrast with `talk_build/motion.py`:** `talk_build` already uses the start/end state separation for `bars` and `dots` (`states:`), which is why it feels clean. Its main gap vs. Gemini is lack of *staging* (e.g., rescale axis first, then grow bars/lines) and inability to cleanly enter/exit marks without pre-allocating hidden `opacity:0` nodes in every frame (`talk_build/motion.py:57-67`).
