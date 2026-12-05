**Source:** *Cross-validation: what does it estimate and how well does it do it?* — [PDF](https://arxiv.org/pdf/2104.00673) · [arXiv](https://arxiv.org/abs/2104.00673)

## 2026-12-05 — 4-neon

**Purpose:** Ground K-fold CV estimands, selection variance, and confidence-interval pitfalls for hyperparameter tuning.
**Read:** Sections 1–3.1 (`extract/bates2024-cv/html/2104.00673.md:1-180`).

### Claims and evidence
- Proves CV estimates the average prediction error across hypothetical training sets (`Err`), not the conditional error of the single realized fit (`Err_XY`) (`2104.00673.md:11, 135-157`).
- Shows **naïve CV confidence intervals drastically under-cover** (e.g., 31% miscoverage at nominal 10% level, needing ~1.6× wider intervals) because fold errors are correlated when data points appear in both train and validation across folds (`2104.00673.md:15-35, 119`).
- Introduces **Nested Cross-Validation (NCV)** to obtain an unbiased MSE estimator and calibrated intervals (`2104.00673.md:15, 53`), and notes that model comparison is statistically easier than absolute error estimation (`2104.00673.md:49`).

### Implications for decode-hyperparam tuning
- Directly shapes Consideration #1 (K-fold CV on dev):
  1. Use **group-stratified K-fold CV** (keeping speaker/recording/document/clean+noisy pairs atomic in the same fold) for **out-of-fold hyperparameter selection AND fold-stability diagnostics** (if \(\hat{\theta}^{(-k)}\) jumps wildly across folds, the parameter is overfitting!).
  2. Never treat naïve K-fold error bars as valid test confidence intervals; compute paired cluster-bootstrap CIs on out-of-fold predictions and confirm the single frozen final \(\theta^*\) on a disjoint untouched test split (or nested outer fold when no separate test exists).
