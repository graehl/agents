# Robust Selection, Trust Regions, Risk Measures, and Cross-Validation

This concept page distills how to select decode hyperparameters that actually transfer across unseen domains without falling victim to dev-set winner's curse or sharp fragile optima.

## `bogunovic2018-arbo` — Adversarially Robust Optimization with Gaussian Processes (`STABLEOPT`)

Full text: [PDF](https://arxiv.org/pdf/1810.10775) · [arXiv](https://arxiv.org/abs/1810.10775) · [reading](../related-work/readings/bogunovic2018-arbo.md).

- **Mechanism:** Replaces point optimization \(\max_x f(x)\) with \(\epsilon\)-stable max-min optimization \(\max_x \min_{\delta \in \Delta_\epsilon(x)} f(x + \delta)\), preferring wide flat plateaus over narrow high peaks (`extract/bogunovic2018-arbo/bogunovic2018-arbo.md:71-96`, Fig. 1).
- **Failure of standard BO:** Standard GP-UCB converges to narrow non-robust peaks that collapse under perturbation (`bogunovic2018-arbo.md:97-120`).
- **Multi-domain extension (§4):** Directly generalizes to \(\max_x \min_{d \in \mathcal{D}} f(x, d)\) where \(d\) indexes distinct data domains (`bogunovic2018-arbo.md:190-217`).

## `cakmak2020-bo-risk` — Bayesian Optimization of Risk Measures (`VaR` / `CVaR`)

Full text: [PDF](https://arxiv.org/pdf/2007.05554) · [arXiv](https://arxiv.org/abs/2007.05554) · [reading](../related-work/readings/cakmak2020-bo-risk.md).

- **Mechanism:** Optimizes \(\min_x \rho[F(x, W)]\) where \(\rho \in \{\text{VaR}_\alpha, \text{CVaR}_\alpha\}\) over environmental variable \(W\) (domains/folds/noise conditions; `extract/cakmak2020-bo-risk/html/2007.05554.md:46-76`).
- **Structural insight:** Model \(F(x, w)\) jointly instead of collapsing to a single scalar \(\rho[F(x, W)]\) — this retains per-domain information and lets the optimizer focus queries on the risk-determining tail (`2007.05554.md:19-25`).

## `daulton2022-robust-mobo` — Robust Multi-Objective BO Under Input Noise (`MVAR`)

Full text: [PDF](https://arxiv.org/pdf/2202.07549) · [arXiv](https://arxiv.org/abs/2202.07549) · [reading](../related-work/readings/daulton2022-robust-mobo.md).

- **Mechanism:** Shows per-objective VaR under input perturbation \(\theta + \xi\) is overly optimistic because objectives co-vary; proves MVAR is captured by VaR of **Chebyshev scalarizations** \(\min_i w_i (y_i - r_i)\) (`extract/daulton2022-robust-mobo/daulton2022-robust-mobo.md:97-105, 133-149`).
- **Takeaway:** Evaluate perturbation-ball robustness jointly over the multi-domain / latency objective vector rather than domain-by-domain independently.

## `sagawa2020-group-dro` — Distributionally Robust Optimization for Group Shifts

Full text: [PDF](https://arxiv.org/pdf/1911.08731) · [arXiv](https://arxiv.org/abs/1911.08731) · [reading](../related-work/readings/sagawa2020-group-dro.md).

- **Mechanism:** Minimizes worst-group loss across mixtures of known groups, coupled with strong regularization (L2 or early stopping) and **group-size generalization adjustments** \(C / \sqrt{n_g}\) (`extract/sagawa2020-group-dro/html/1911.08731.md:62-78, 154-175`).
- **Takeaway:** Unregularized worst-domain selection overfits small noisy dev slices; pair worst-domain / CVaR-domain objectives with both sample-size / SE adjustments and prior regularization toward the conservative baseline \(\theta_0\).

## `bates2024-cv` — Cross-Validation: What Does It Estimate and How Well Does It Do It?

Full text: [PDF](https://arxiv.org/pdf/2104.00673) · [arXiv](https://arxiv.org/abs/2104.00673) · [reading](../related-work/readings/bates2024-cv.md).

- **Mechanism:** Proves K-fold CV estimates average error across hypothetical training sets (`Err`) rather than the single realized fit (`Err_XY`), and shows naïve CV confidence intervals severely undercover (e.g., 31% miscoverage at nominal 10% level) due to cross-fold observation overlap (`extract/bates2024-cv/html/2104.00673.md:11-35, 119`).
- **Takeaway:** Use group-stratified K-fold CV to **select** \(\theta\) and measure **fold-to-fold parameter stability** (\(\operatorname{std}_k(\hat{\theta}^{(-k)})\)), never as a standalone test CI; use nested CV or a disjoint untouched test split for final error claims.

## `clark2011-instability` & `li2018-hyperband` (verified metadata)

- Clark et al. 2011 ([ACL PDF](https://aclanthology.org/P11-2031.pdf)): showed MERT/optimizer variance across random restarts often rivals claimed system improvements; established multi-start variance accounting before claiming tuning gains.
- Li et al. 2018 ([arXiv](https://arxiv.org/abs/1603.06560)): Hyperband multi-armed bandit / successive halving over resource budgets (e.g., utterance subsets) — useful as a black-box baseline, but strictly weaker than trace-informed surrogates when decomposed feature scores are available.
