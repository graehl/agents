**Source:** *Sequence-to-Sequence Learning as Beam-Search Optimization* — [PDF](https://arxiv.org/pdf/1606.02960) · [arXiv](https://arxiv.org/abs/1606.02960)

## 2026-12-05 — 4-neon

**Purpose:** Ground beam-survival / gold-prefix fall-off traces and search-aware margin losses for non-recombining neural beam search.
**Read:** Sections 1–5.3 (`extract/wiseman2016-bso/html/1606.02960.md:1-250`).

### Claims and evidence
- Formalizes a step-level beam-survival margin violation whenever the gold prefix \(y_{1:t}\) falls within margin \(1\) of (or below) the \(K\)-th ranked beam hypothesis \(\hat{y}_{1:t}^{(K)}\), scaled by mistake-specific partial cost \(\Delta(\hat{y}_{1:t}^{(K)})\) (e.g., inverse partial BLEU; `1606.02960.md:83-95`).
- At terminal step \(t=T\), switches the competitor from the \(K\)-th beam item to the highest-scoring incorrect hypothesis (`1606.02960.md:96, 169`).
- Adopts delayed LaSO-style beam reset after a violation so search continues from \(\text{succ}(y_{1:t})\) and backward propagation stays \(O(T)\) rather than \(O(T^2)\) (`1606.02960.md:102, 153-157`).
- Footnote 2 (`1606.02960.md:102`): **early-update did not work well**, even after pretraining; LaSO-style continuation was necessary.
- Footnote 4 (`1606.02960.md:217`): random initialization failed; pretraining with local cross-entropy plus a curriculum increasing beam width from \(2 \to K_{tr}\) was required (`1606.02960.md:219`).

### Implications for decode-hyperparam tuning
- Establishes the exact tuple needed for a **beam survival / eviction trace**: `(step, good_prefix_features, cutoff_K_features, partial_cost_delta)`.
- Directly motivates generalizing from exact gold \(y_{1:t}\) (too brittle for ASR orthography variants or paraphrased MT) to **high-fitness prefixes under cheap partial edit-distance** plus optional protected hope slots (LaSO analogue that does not disrupt the natural beam).

### Limits / leads
- Exact-gold prefix assumption breaks when the exact reference is unaligned or suboptimal under a normalized scoring view (like ASR ER2).
- Leads: Huang et al. 2012 (`huang2012-violation`, max-violation vs early-update); Collobert et al. 2019 (`collobert2019-diff-beam`).
