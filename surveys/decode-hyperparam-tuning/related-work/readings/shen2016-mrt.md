**Source:** *Minimum Risk Training for Neural Machine Translation* — [PDF](https://arxiv.org/pdf/1512.02433) · [arXiv](https://arxiv.org/abs/1512.02433)

## 2026-12-05 — 4-neon

**Purpose:** Ground Boltzmann / near-best-in-inference expected risk over finite candidate sets (`N`-best / samples) as a smooth, differentiable alternative to brittle piecewise-constant MERT.
**Read:** Sections 1–3 (`extract/shen2016-mrt/html/1512.02433.md:1-250`).

### Claims and evidence
- Defines expected sequence-level risk over a finite candidate subset \(\mathcal{S}(x^{(s)})\) using temperature-sharpened posterior \(Q(y \mid x; \theta, \alpha) = P(y \mid x; \theta)^\alpha / \sum_{y' \in \mathcal{S}} P(y' \mid x; \theta)^\alpha\) (`1512.02433.md:183-200`).
- Closed-form gradient is the covariance between \(\nabla_\theta \log P(y \mid x; \theta)\) and the non-differentiable sequence loss \(\Delta(y, y^{(s)})\), scaled by sharpness \(\alpha\) (`1512.02433.md:246-250`). For log-linear decoding weights \(s(y; \theta) = \theta^\top \phi(y)\), \(\nabla_\theta \log Q = \alpha(\phi(y) - \mathbb{E}_Q[\phi])\), so the gradient is simply \(\alpha \operatorname{Cov}_Q(\phi, \Delta)\).
- Algorithm 1 explicitly seeds \(\mathcal{S}\) with the gold reference \(y^{(s)}\) before sampling \(k\) candidates (`1512.02433.md:206`).

### Implications for decode-hyperparam tuning
- Provides the exact smooth surrogate for **near-best-in-inference risk**: keeping \(\alpha = 1/\tau\) finite (not annealed to \(\infty\)) penalizes hyperparameter settings where high-error runners-up sit close in score to top-1.
- Unlike full-weight NMT training, injecting an un-decoded gold reference into \(\mathcal{S}\) during decode-weight tuning risks overfitting to unreachable hypotheses unless kept in a separate `is_oracle_protected` role.

### Limits / leads
- Optimizes all neural model weights on training data rather than low-dimensional decode weights on held-out dev folds; does not address cross-domain robustness or search-support extrapolation.
- Lead: Smith & Eisner 2006 (`smith2006-mra`) for log-linear Minimum Risk Annealing over N-best lists.
