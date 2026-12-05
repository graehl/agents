**Source:** *Adversarially Robust Optimization with Gaussian Processes* — [PDF](https://arxiv.org/pdf/1810.10775) · [arXiv](https://arxiv.org/abs/1810.10775)

## 2026-12-05 — 4-neon

**Purpose:** Ground trust-region / flat-basin selection (\(\epsilon\)-stable max-min optimization) and robustness to unknown domain parameters.
**Read:** Sections 1–4 (`extract/bogunovic2018-arbo/bogunovic2018-arbo.md:1-220`).

### Claims and evidence
- Formulates \(\epsilon\)-stable optimization \(\arg\max_{x \in D} \min_{\delta \in \Delta_\epsilon(x)} f(x + \delta)\) to favor broad flat plateaus over narrow sharp optima that degrade under shift (`bogunovic2018-arbo.md:71-96`, Fig. 1).
- Shows standard GP-UCB targets the non-robust global peak \(x_0^*\) and fails badly under perturbation (`bogunovic2018-arbo.md:97-120`).
- Introduces **STABLEOPT**: optimistic outer selection of \(\tilde{x}_t = \arg\max_x \min_\delta \text{ucb}(x+\delta)\) paired with pessimistic inner query \(\delta_t = \arg\min_\delta \text{lcb}(\tilde{x}_t + \delta)\), reporting the max-min LCB point (`bogunovic2018-arbo.md:106-164`).
- Extends directly to **multi-domain / unknown-environment tuning** (§4, `bogunovic2018-arbo.md:190-217`): \(\max_{x \in D} \min_{\theta \in \Theta} f(x, \theta)\), where \(\theta\) indexes distinct data domains/types!

### Implications for decode-hyperparam tuning
- Formalizes graehl's exact intuition for **grid search trust-region selection**: never select a bare argmin \(\theta^*\) on dev; select \(\theta^*\) minimizing worst-case (or smoothed) risk over a local perturbation ball \(\Delta_\epsilon(\theta)\) AND across domains!
- Even better: when N-best/survival traces exist at \(\theta_t\), evaluating the local ball \(\Delta_\epsilon(\theta_t)\) is nearly free analytically without extra decoder runs!
