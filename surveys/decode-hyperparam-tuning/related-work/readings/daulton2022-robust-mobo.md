**Source:** *Robust Multi-Objective Bayesian Optimization Under Input Noise* — [PDF](https://arxiv.org/pdf/2202.07549) · [arXiv](https://arxiv.org/abs/2202.07549)

## 2026-12-05 — 4-neon

**Purpose:** Ground joint multi-objective (multi-domain / quality-vs-RTF) robustness under parameter perturbation \(\theta + \xi\).
**Read:** Sections 1–5.1 (`extract/daulton2022-robust-mobo/daulton2022-robust-mobo.md:1-150`).

### Claims and evidence
- Formalizes **Multivariate Value-at-Risk (MVAR)** for multi-objective optimization under input perturbation \(f(x \diamond \xi)\), showing that computing VaR independently per objective is overly optimistic because objectives co-vary under perturbation (`daulton2022-robust-mobo.md:97-105`, Fig. 1).
- Proves a bijection between MVAR and VaR of **Chebyshev scalarizations** \(\min_i w_i(y_i - r_i)\) (`daulton2022-robust-mobo.md:133-149`, Lemma 5.1), yielding scalable random-scalarization robust MOBO (`MARS`).

### Implications for decode-hyperparam tuning
- When balancing multiple domains (clean read, noisy, media, OOD) plus latency/RTF under parameter perturbation \(\theta + \xi\) (proxy for domain calibration drift), evaluate the **joint worst-weighted scalarization** across objectives inside the perturbation ball rather than checking each domain's sensitivity independently.
