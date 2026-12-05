**Source:** *Bayesian Optimization of Risk Measures* — [PDF](https://arxiv.org/pdf/2007.05554) · [arXiv](https://arxiv.org/abs/2007.05554)

## 2026-12-05 — 4-neon

**Purpose:** Ground VaR/CVaR risk-averse hyperparameter optimization over environmental/domain uncertainty \(W\).
**Read:** Sections 1–5.2 (`extract/cakmak2020-bo-risk/html/2007.05554.md:1-180`).

### Claims and evidence
- Formulates risk-averse HPO \(\min_{x \in \mathcal{X}} \rho[F(x, W)]\) where \(\rho\) is \(\text{VaR}_\alpha\) or \(\text{CVaR}_\alpha\) over environmental variable \(W\) (domains, noise levels, splits) (`2007.05554.md:46-76`).
- Key architectural insight (`2007.05554.md:19-25`): do NOT model the collapsed scalar \(\rho[F(x, W)]\) directly as a black-box function of \(x\); model the joint surface \(F(x, w)\) and compute \(\rho\) over \(w\), allowing selective evaluation of the specific `(x, w)` pairs that actually determine the risk tail!
- Provides `ρKG` and faster `ρKG^apx` acquisition functions with exact SAA gradients (`2007.05554.md:130-180`).

### Implications for decode-hyperparam tuning
- Directly supports storing **per-domain / per-fold** rows (never only a collapsed scalar `J`) in the shared tuning DB, and using \(\text{mean} + \gamma \cdot \text{CVaR}_\alpha\) across domains/folds (or across utterances/perturbation-ball samples) as the risk-aware selection criterion.
- Also explains why evaluating cheap/informative folds or domains first before paying full multi-domain decode cost is statistically valid when modeled jointly!
