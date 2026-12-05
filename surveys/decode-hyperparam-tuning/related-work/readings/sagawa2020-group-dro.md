**Source:** *Distributionally Robust Neural Networks for Group Shifts: On the Importance of Regularization for Worst-Case Generalization* — [PDF](https://arxiv.org/pdf/1911.08731) · [arXiv](https://arxiv.org/abs/1911.08731)

## 2026-12-05 — 4-neon

**Purpose:** Ground multi-domain / worst-group selection and why small dev groups need size-adjusted generalization penalties.
**Read:** Sections 1–4 (`extract/sagawa2020-group-dro/html/1911.08731.md:1-220`).

### Claims and evidence
- Shows average-risk minimization (ERM) achieves high mean accuracy while failing catastrophically on minority/atypical groups (`1911.08731.md:106-120`).
- Formalizes Group DRO as \(\min_\theta \max_{g \in \mathcal{G}} \mathbb{E}_{P_g}[\ell(\theta; x, y)]\), i.e., minimax over any simplex mixture of known domain groups (`1911.08731.md:62-78`).
- **Crucial generalization-gap insight (§3.3, `1911.08731.md:154-175`):** Smaller groups have larger empirical-to-test generalization gaps; adding a \(C / \sqrt{n_g}\) group adjustment (`Eq. 5`) improved worst-group test accuracy by +5.9% on Waterbirds and +1.1% on CelebA.
- Shows simple inverse-frequency upweighting fails when easy vs hard groups trade off non-convexly (`1911.08731.md:200-213`).

### Implications for decode-hyperparam tuning
- When tuning across heterogeneous dev sets (e.g., clean FLEURS read + noisy MUSAN + MediaSpeech + similarity-retrieved proxy dev), pooling all clips lets the largest/cleanest set dominate, while raw minimax without regularization overfits the smallest noisy slice.
- Use **size/SE-adjusted worst-domain / CVaR-domain selection** (e.g., penalizing each domain's upper confidence bound \(\hat{R}_g(\theta) + z \cdot \widehat{\text{SE}}_g(\theta)\)) alongside mean risk, paired with strong regularization (trust-region smoothing / L2 prior toward default \(\theta_0\)).
