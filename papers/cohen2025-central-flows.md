---
key: cohen2025-central-flows
title: "Understanding Optimization in Deep Learning with Central Flows"
authors:
  - Jeremy M. Cohen
  - Alex Damian
  - Ameet Talwalkar
  - J. Zico Kolter
  - Jason D. Lee
year: 2025
date: 2024-10-31
venue: ICLR 2025
arxiv: "2410.24206"
openreview: "https://openreview.net/forum?id=sIE2rI3ZPs"
url: "https://arxiv.org/abs/2410.24206"
html_url: "https://arxiv.org/html/2410.24206"
pdf_url: "https://arxiv.org/pdf/2410.24206"
code_repo: "https://github.com/locuslab/central_flows"
code_sha: null
fields:
  - frontier-llm-techniques
  - forgetting-resistant-pretraining
regime: "Deterministic (full-batch) GD, Scalar RMSProp, and RMSProp (Adam without momentum) on ResNet, ViT, Transformer, Mamba, and CNNs (CIFAR-10 / synthetic sequence tasks; MSE and CE loss)"
adopt_triggers:
  - "Reasoning about Edge-of-Stability (EOS) dynamics, progressive sharpening, or how LR / beta_2 shape implicit curvature regularization in adaptive optimizers"
  - "Explaining why higher LR can initially slow optimization yet accelerate it later ('acceleration via regularization') or why RMSProp's implicit preconditioner is suboptimal"
fails_on:
  - "Not an online stopping-time or compute-horizon predictor (simulating the central flow requires Hessian eigenvectors + CCP solves at every step, far costlier than training)"
  - "Full-batch deterministic setting only; does not cover mini-batch SGD noise, momentum (beta_1 > 0 / full AdamW), or decoupled weight decay"
  - "Approximation degrades at very large LRs, non-smooth activations, sub/super-quadratic landscapes (4th-order terms), and large CE loss spikes (App. B.4)"
---

# Understanding Optimization in Deep Learning with Central Flows

**Source:** *Understanding Optimization in Deep Learning with Central Flows* — [OpenReview](https://openreview.net/forum?id=sIE2rI3ZPs) · [arXiv](https://arxiv.org/abs/2410.24206) · [HTML](https://arxiv.org/html/2410.24206) · [PDF](https://arxiv.org/pdf/2410.24206) · [Code](https://github.com/locuslab/central_flows)

- 2026-12-27 (Contributing-model: 4-neon): Grounded read from local ICLR 2025 PDF (`~/pub/drop/7864_Understanding_Optimizatio.pdf`, main text §§1–6 + App. B.4) to explain central flows, check whether the paper provides a run-horizon/stopping measurable (it does not), and place it in the frontier optimizer / sharpness surveys.

---

## Layer 0 — Triage Card

- **Provenance:** Cohen, Damian, Talwalkar, Kolter, Lee — ICLR 2025 (`arXiv:2410.24206`, OpenReview `sIE2rI3ZPs`, code `locuslab/central_flows`).
- **Delta over pretraining prior:** Replaces naive gradient/stable flows (which diverge from real optimizers once sharpness hits the Edge of Stability, \(S(w) = 2/\eta\)) with **central flows**—continuous-time ODEs for the *time-averaged* trajectory \(\bar{w}(t)\) derived via third-order Taylor expansion of oscillatory steps. Shows (1) GD's central flow is sharpness-constrained gradient flow whose loss \(L(\bar{w}(t))\) decreases monotonically even when raw \(L(w_t)\) spikes; (2) RMSProp's stationary preconditioner \(P(w) = \operatorname{diag}(\sqrt{\bar{\nu}(w)}/\eta)\) implicitly solves a convex program trading off \(\operatorname{tr}(P)\) against \(\frac{1}{\eta^2}\|\nabla L(w)\|_{P^{-1}}^2\) subject to \(H(w) \preceq 2P\); and (3) adaptive optimizers gain much of their speed via **acceleration via regularization** (oscillations penalize curvature, steering into flatter regions where larger effective steps are stable).
- **Evidence ceiling & failure boundary:** Empirically matches real full-batch trajectories and oscillation covariances \(\Sigma(t)\) over thousands of steps on ResNet, ViT, Transformer, and Mamba (CIFAR-10 / synthetic tasks). Restricted to **deterministic (full-batch)** GD, Scalar RMSProp, and RMSProp (**no momentum \(\beta_1\)**, no mini-batch noise, no weight decay); accuracy degrades at very large LRs, non-smooth activations, strong 4th-order sub/super-quadraticity, and large CE spikes (App. B.4).
- **Adopt-when trigger:** Use as a conceptual lens for LR / \(\beta_2\) effects, EOS curvature regularization, and adaptive preconditioning design (e.g., why RMSProp's second term \(\|\nabla L\|_{P^{-1}}^2\) slows optimization). Do *not* treat it as a practical runtime forecasting or stopping-criterion tool.

---

## Layer 1 — Operational Spec

### 1. Core Equations (EOS Regime)

- **Gradient Descent (single unstable eigenvalue, §3.2.1):**
  \[
  \frac{\mathrm{d}w}{\mathrm{d}t} = -\eta\left[\nabla L(w) + \tfrac{1}{2}\sigma^2(t)\nabla S(w)\right], \qquad \sigma^2(t) = \frac{2\langle \nabla S(w), -\nabla L(w)\rangle}{\|\nabla S(w)\|^2}.
  \]
  With multiple unstable eigenvalues (§3.2.2), \(\sigma^2 \nabla S(w)\) generalizes to \(\nabla_w \langle H(w), \Sigma(t)\rangle\) where PSD oscillation covariance \(\Sigma(t)\) solves a **cone complementarity problem (CCP)** (equivalent to projected gradient flow onto \(\{w : S(w) \le 2/\eta\}\)).
- **Loss decomposition (§3.3, Prop. 1):** \(L(\bar{w}(t))\) is monotonically non-increasing (\(\mathrm{d}L/\mathrm{d}t \le 0\)); observed time-averaged loss is
  \[
  \mathbb{E}[L(w_t)] \approx L(\bar{w}(t)) + \tfrac{1}{2}\langle H(\bar{w}(t)), \Sigma(t)\rangle = L(\bar{w}(t)) + \tfrac{1}{2} S(\bar{w}(t))\operatorname{tr}(\Sigma(t)).
  \]
- **Scalar RMSProp at EOS (§4.3):** Effective sharpness \(S^{\text{eff}} = \eta S(w)/\sqrt{\nu} = 2 \implies\) effective step size \(\eta/\sqrt{\nu} = 2/S(w)\) (the maximal locally stable step size). Eliminating \(\nu\) gives
  \[
  \frac{\mathrm{d}w}{\mathrm{d}t} = -\frac{2}{S(w)}\left[\nabla L(w) + \tfrac{1}{2}\sigma^2(w; \eta, \beta_2)\nabla S(w)\right].
  \]
  At EOS, \(\eta\) and \(\beta_2\) do **not** directly set the effective step size—they modulate the sharpness-penalty weight \(\sigma^2\). Higher \(\eta\) increases \(\sigma^2\), initially slowing descent but steering into flatter regions where \(2/S(w)\) is larger (**acceleration via regularization**, Fig. 6).
- **RMSProp stationary preconditioner (§5.2.1, Prop. 2–3):** Holding \(w\) fixed, \(\nu\) converges to a unique stationary \(\bar{\nu}(w)\) whose preconditioner \(P(w) = \operatorname{diag}(\sqrt{\bar{\nu}(w)}/\eta)\) solves
  \[
  P(w) = \arg\min_{P\text{ diag},\, P \succeq 0} \operatorname{tr}(P) + \frac{1}{\eta^2}\|\nabla L(w)\|_{P^{-1}}^2 \quad \text{s.t.} \quad H(w) \preceq 2P.
  \]
  Minimizing \(\operatorname{tr}(P)\) maximizes harmonic-mean step size subject to local stability \(S^{\text{eff}} \le 2\); the second term \(\|\nabla L(w)\|_{P^{-1}}^2\) is the instantaneous loss-decrease rate, so minimizing it *slows* optimization—showing RMSProp's implicit preconditioner is suboptimal.
- **Stationary RMSProp flow (§5.2.2, eq. 12):**
  \[
  \frac{\mathrm{d}w}{\mathrm{d}t} = -P(w)^{-1}\left[\nabla L(w) + \tfrac{1}{2}\nabla_w \langle \Sigma, H(w)\rangle\right],
  \]
  which predicts instantaneous optimization speed from \(w(t)\) alone (Figs. 26–27). Removing the curvature penalty \(\frac{1}{2}\nabla_w\langle \Sigma, H(w)\rangle\) drives the optimizer into sharper regions and slows long-run training (Fig. 19).

### 2. Known Failure Modes & Scope Limits (App. B.4)

1. **Large learning rates:** Approximation error accumulates faster; very large LRs can explosively diverge while the central flow stays smooth (Fig. 28).
2. **Sub/super-quadraticity:** Non-zero 4th derivatives shift equilibrium sharpness away from exact \(2/\eta\) (e.g., \(1.9/\eta\) or \(2.1/\eta\)), causing slow drift.
3. **Non-smooth activations:** Degrades as activations sharpen toward non-smoothness (Fig. 29, \(\alpha\)-GeLU); BatchNorm also induces sub/super-quadraticity.
4. **Cross-entropy loss & large gradient spikes:** Sub/super-quadraticity and spikes occur more frequently under CE than MSE, making MSE fits tighter.
5. **Omitted practical ingredients:** Deterministic full-batch only; no mini-batch noise, no first-moment momentum (\(\beta_1 > 0\), i.e., Adam), no decoupled weight decay.

---

## Layer 2 — Primary Pointers

- OpenReview (ICLR 2025): <https://openreview.net/forum?id=sIE2rI3ZPs>
- arXiv: <https://arxiv.org/abs/2410.24206> ([HTML](https://arxiv.org/html/2410.24206) · [PDF](https://arxiv.org/pdf/2410.24206))
- Official implementation: <https://github.com/locuslab/central_flows>
