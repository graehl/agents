**Source:** *If beam search is the answer, what was the question?* — [PDF](https://arxiv.org/pdf/2010.02650) · [arXiv](https://arxiv.org/abs/2010.02650)

## 2026-12-05 — 4-neon

**Purpose:** Ground why beam width acts as an implicit regularizer (uniform information density) and why decode parameters interact with beam pruning.
**Read:** Sections 1–3 (`extract/meister2020-beam-search/html/2010.02650.md:1-180`).

### Claims and evidence
- Shows exact MAP decoding degrades quality because neural decoders are poorly calibrated, whereas finite-width beam search acts as an exact solver for a regularized objective penalizing per-step surprisal variance / greedy deviation (`2010.02650.md:49-53, 140-176`).
- Explicitly observes that heuristic length/coverage rewards still degrade when beam width grows too large (`2010.02650.md:132`).

### Implications for decode-hyperparam tuning
- Reinforces that beam width \(K\) and pruning thresholds (`score_beam`, `token_candidates`) are **coupled hyperparameters** that alter the implicit regularization of search: tuned \(\theta^*\) must always be bound to the exact beam geometry in run provenance, and local-surrogate extrapolation cannot assume infinite-beam equivalence.
