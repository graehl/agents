**Source:** *On NMT Search Errors and Model Errors: Cat Got Your Tongue?* — [PDF](https://arxiv.org/pdf/1908.10090) · [arXiv](https://arxiv.org/abs/1908.10090)

## 2026-12-05 — 4-neon

**Purpose:** Ground search-error vs model-error decomposition and why wider beams / uncalibrated rewards fail.
**Read:** Sections 1–4 (`extract/stahlberg2019-search-errors/html/1908.10090.md:1-220`).

### Claims and evidence
- Exact DFS search on WMT15 En→De Transformer-Base finds the empty string (`</s>`) has the global highest model probability for **51.8%** of sentences (25.8% even on Transformer-Big), yielding 2.1 BLEU vs 30.3 for beam-10 (`1908.10090.md:129-145, 179-197`).
- Beam-100 still has 53.62% search errors (`1908.10090.md:145`), and long sentences (>40 tokens) almost always have an empty global mode (`1908.10090.md:199`).
- Heuristic length normalizers/rewards often hold only for a specific beam width and do not generalize without retuning (`1908.10090.md:121`).

### Implications for decode-hyperparam tuning
- Warns against naively maximizing exact-search score or assuming wider beams fix bad weights: beam width \(K\) is itself part of the effective objective (see also `meister2020-beam-search`), so tuning receipts MUST record beam width / pruning knobs alongside \(\theta\), and near-best-in-inference risk must watch for empty/truncated collapse lurking just below top-1.
