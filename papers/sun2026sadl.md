---
key: sun2026sadl
title: "SADL: On the Demand-Supply Geometry of Representation Collapse"
authors:
  - Junhan Sun
  - Yigui Feng
  - Mingzhe Liu
  - Haoyan Xu
  - Lei Ye
  - Ziqi Han
  - Hanru Bai
  - Yanzhao Zhang
  - Hao Zhao
  - Guofeng Zhang
year: 2026
date: 2026-11-16
venue: arXiv preprint
arxiv: "2611.21596"
url: "https://arxiv.org/abs/2611.21596"
html_url: "https://arxiv.org/html/2611.21596"
pdf_url: "https://arxiv.org/pdf/2611.21596"
code_repo: null
code_sha: null
fields:
  - self-supervised-representation-learning
regime: "JEPA latent world models (LeWM, INTACT; ViT-Tiny + BN-MLP projector, 4-task robotic control) and image SSL (ViT-S/8, ResNet-18 on ImageNet-LT, Galaxy10, CIFAR-10, Imagenette)"
adopt_triggers:
  - "Joint-embedding / JEPA / non-contrastive SSL training where a collapse-prevention regularizer acts only after a BatchNorm projector"
  - "Encoder representation H collapses or degrades into a shared-mean component while endpoint Z appears superficially healthy"
  - "FlashAttention / BF16 instability causes seed-dependent rank collapse in JEPA world models"
fails_on:
  - "Not a BatchNorm replacement; does not apply when there is no projector/endpoint regularizer bottleneck (e.g. standard supervised ASR/LLM training)"
  - "Null-space analysis is specific to BatchNorm projectors; LayerNorm/RMSNorm projectors have different invariances (not analyzed)"
  - "Transmission term k_tr is linear/second-order only (CCA); exact rank-0 constant H has zero first-order gradient"
---

# SADL: On the Demand-Supply Geometry of Representation Collapse

**Source:** *SADL: On the Demand-Supply Geometry of Representation Collapse* — [arXiv](https://arxiv.org/abs/2611.21596) · [HTML](https://arxiv.org/html/2611.21596) · [PDF](https://arxiv.org/pdf/2611.21596)

- 2026-12-22 (Contributing-model: 4-neon-medium): Grounded full-text read from arXiv HTML (main text + Appendices A–J) to evaluate JEPA world-model architecture, BN-projector collapse mechanism, and potential transfer to `~/draft` ASR work.

---

## Layer 0 — Triage Card

- **Provenance:** Sun et al., arXiv:2611.21596 (submitted 2026-11-16, online 2026-12-17; no public code URL in paper).
- **Delta over pretraining prior:** Identifies why endpoint regularizers (SIGReg, VISReg, QQWorld, VICReg) placed *after* a BatchNorm projector \(Z = P_\phi(H)\) fail to prevent encoder collapse in JEPA world models: from initialization, \(>99.9\%\) of \(H\)'s energy is a shared across-sample mean component that lies in the null space of the BN projector Jacobian (\(\|J_P[\mathbf{1}c^\top]\| = 0\)), so neither task nor endpoint-regularizer gradients reach it. Adds **SADL** (Supply And Demand Loss), an adaptive, one-sided, parameter-free auxiliary loss \(\lambda_S \mathcal{S}(H, \operatorname{sg}(Z))\) directly on \(H\) that activates only when encoder *supply* (minimum of uncentered-energy-normalized log-det excitation \(k_{\mathrm{exc}}\) and regularized CCA transmission \(k_{\mathrm{tr}}\)) falls below detached endpoint *demand* \(q = \sqrt{q_{\mathrm{reg}} q_{\mathrm{exc}}}\).
- **Evidence ceiling & failure boundary:** Strongest result is on 4-task robotic control world models (ViT-Tiny, 192-d, BF16): eliminates 10-seed FlashAttention collapse in LeWM (50% \(\to\) 0%), raises epoch-1 encoder effective rank \(3.4\)–\(6.4\times\), cuts latent prediction loss \(20\)–\(303\times\), and lifts epoch-1 INTACT Direct control SR from 28–54% to 95.4–95.6% across 8 Gaussian and non-Gaussian demand regularizers with \(\approx 0.5\)–\(2\%\) step-time overhead and stability across \(100\times\) \(\lambda_S\) sweep (\([0.01, 1.0]\)). On image SSL (ViT-S/8, ResNet-18), yields faster early convergence and modest final gains (+0.35 to +0.79 pp on ImageNet-LT/Galaxy10/Imagenette; within noise on CIFAR-10 at epoch 100). Limited to ViT-Tiny/ViT-S/ResNet-18, BN projectors, and second-order linear transmission; no large-scale (ImageNet-1K/ViT-L) or speech/audio experiments.
- **Adopt-when trigger:** Use when training a JEPA / self-predictive / non-contrastive SSL encoder with a BN projector (especially in BF16 + FlashAttention) where endpoint regularization alone leaves \(H\) low-rank or shared-mean dominated. Do *not* adopt as a BatchNorm replacement or for standard supervised training (CTC/RNN-T/AED ASR) without a collapse-prone joint-embedding projector.

---

## Layer 1 — Operational Spec

### 1. Symbol & Shape Table

| Symbol | Shape / Type | Meaning & Default |
|---|---|---|
| \(H = E_\theta(X)\) | \(\mathbb{R}^{N \times d_H}\) | Pre-projector encoder representation (sequences flattened in batch-time order \(N = BS\); \(d_H = 192\) in control, 384 in ViT-S) |
| \(Z = P_\phi(H)\) | \(\mathbb{R}^{N \times d_Z}\) | Projector endpoint (MLP + BatchNorm, hidden 2048, \(d_Z = 192\) in control) |
| \(\mu_U, \bar{U}, \Sigma_U\) | \(\mathbb{R}^{d_U}, \mathbb{R}^{N\times d_U}, \mathbb{R}^{d_U\times d_U}\) | Batch mean, centered features \(U - \mathbf{1}\mu_U^\top\), centered covariance \(\frac{1}{N}\bar{U}^\top\bar{U}\) |
| \(e_U\) | scalar \(\ge \epsilon\) | Uncentered mean energy per coordinate: \(\max\{\|U\|_F^2 / (N d_U), \epsilon\}\) |
| \(f_U\) | scalar \(\in [0, 1]\) | Sample-variation energy fraction: \(\operatorname{tr}(\Sigma_U)/(d_U e_U)\) |
| \(\tau_U\) | scalar \(\ge \epsilon\) | Centered mean variance per coordinate: \(\max\{\operatorname{tr}(\Sigma_U)/d_U, \epsilon\}\) |
| \(F_{\mathrm{exc}}(U)\) | scalar \(\in [0, 1]\) | Excitation capacity (normalized log-det of \(I + \gamma \Sigma_U / e_U\)) |
| \(F_{\mathrm{tr}}(H, Z)\) | scalar \(\in [0, 1]\) | Transmission capacity (normalized log-det of \(I + \gamma K^\top K\), regularized CCA) |
| \(F_{\mathrm{reg}}(Z)\) | scalar \(\in [0, 1]\) | Demand regularizer satisfaction: \(\operatorname{clip}(1 - \mathcal{D}(Z)/\mathcal{D}(0), 0, 1)\) |
| \(q\) | scalar \(\in [0, 1]\) | Detached demand capacity: \(\exp((1-\alpha)\log(q_{\mathrm{reg}}+\epsilon) + \alpha\log(q_{\mathrm{exc}}+\epsilon))\), \(\alpha = 0.5\) |
| \(k\) | scalar \(\in [0, 1]\) | Supply capacity: \(\min\{k_{\mathrm{exc}}, k_{\mathrm{tr}}\}\) |
| \(\gamma, \rho, \epsilon\) | scalars | Capacity SNR \(\gamma = 9\), CCA ridge \(\rho = 10^{-3}\), floor/smoothing \(\epsilon = 10^{-6}\) |
| \(\lambda_S\) | scalar | Supply regularizer weight, default \(0.01\) (stable over \([0.01, 1.0]\)) |

### 2. Minimal Equations & Diff-Pseudocode

Core measurement functions (Section 3.2, Eqs. 2–6):

\[
F_{\mathrm{exc}}(U) = \frac{\log\det(I + \gamma \Sigma_U / e_U)}{m_U \log(1 + \gamma d_U / m_U)}, \qquad m_U = \min(d_U, N - 1)
\]

\[
A_H = \Sigma_H + \rho \tau_H I, \quad A_Z = \Sigma_Z + \rho \tau_Z I, \quad K = A_H^{-1/2} \Sigma_{HZ} A_Z^{-1/2}
\]

\[
F_{\mathrm{tr}}(H, Z) = \frac{\log\det(I + \gamma K^\top K)}{m \log(1 + \gamma)}, \qquad m = \min(d_H, d_Z, N - 1)
\]

Demand, supply, and one-sided Supply Regularizer (Section 3.3–3.4, Eqs. 7–10):

\[
q_{\mathrm{reg}} = F_{\mathrm{reg}}(\operatorname{sg}(Z)), \quad q_{\mathrm{exc}} = F_{\mathrm{exc}}(\operatorname{sg}(Z)), \quad q = \sqrt{q_{\mathrm{reg}}\, q_{\mathrm{exc}}}
\]

\[
k = \min\bigl\{F_{\mathrm{exc}}(H),\; F_{\mathrm{tr}}(H, \operatorname{sg}(Z))\bigr\}, \qquad \mathcal{S}\bigl(H, \operatorname{sg}(Z)\bigr) = \left[\log\frac{q + \epsilon}{k + \epsilon}\right]_+^2
\]

\[
\mathcal{L} = \mathcal{L}_{\mathrm{task}} + \lambda_D \mathcal{D}(Z) + \lambda_S \mathcal{S}\bigl(H, \operatorname{sg}(Z)\bigr)
\]

Minimal PyTorch implementation delta (FP32 with autocast disabled; Appendix B):

```python
# H: (N, d_H), Z: (N, d_Z), D_val: scalar D(Z), D0: cached D(zeros_like(Z))
with torch.amp.autocast(device_type=H.device.type, enabled=False):
    Hf, Zf = H.float(), Z.detach().float()
    N, dH, dZ = Hf.shape[0], Hf.shape[1], Zf.shape[1]

    def f_exc(U):
        Uc = U - U.mean(0, keepdim=True)
        S = (Uc.T @ Uc) / N
        e = (U.pow(2).mean()).clamp_min(eps)  # keeps grad for H!
        m = min(U.shape[1], N - 1)
        I = torch.eye(U.shape[1], device=U.device, dtype=U.dtype)
        L = torch.linalg.cholesky(I + (gamma / e) * S)
        logdet = 2.0 * L.diagonal().log().sum()
        return logdet / (m * math.log(1.0 + gamma * U.shape[1] / m))

    # Demand (fully detached)
    q_reg = (1.0 - D_val.detach().float() / D0).clamp(0.0, 1.0)
    q_exc = f_exc(Zf).detach()
    q = torch.exp((1.0 - alpha) * torch.log(q_reg + eps) + alpha * torch.log(q_exc + eps))

    # Supply: excitation + regularized CCA transmission (via Cholesky solves)
    k_exc = f_exc(Hf)
    Hc, Zc = Hf - Hf.mean(0, keepdim=True), Zf - Zf.mean(0, keepdim=True)
    SH, SZ, SHZ = (Hc.T @ Hc) / N, (Zc.T @ Zc) / N, (Hc.T @ Zc) / N
    tau_H = (SH.diagonal().mean()).clamp_min(eps)  # keeps grad!
    tau_Z = (SZ.diagonal().mean()).clamp_min(eps)
    LH = torch.linalg.cholesky(SH + rho * tau_H * torch.eye(dH, device=Hf.device))
    LZ = torch.linalg.cholesky(SZ + rho * tau_Z * torch.eye(dZ, device=Hf.device))
    K_tilde = torch.linalg.solve_triangular(LH, SHZ, upper=False)
    K_tilde = torch.linalg.solve_triangular(LZ, K_tilde.T, upper=False).T
    gram = K_tilde.T @ K_tilde if dZ <= dH else K_tilde @ K_tilde.T
    Lg = torch.linalg.cholesky(torch.eye(gram.shape[0], device=Hf.device) + gamma * gram)
    m_tr = min(dH, dZ, N - 1)
    k_tr = (2.0 * Lg.diagonal().log().sum()) / (m_tr * math.log(1.0 + gamma))

    k = torch.minimum(k_exc, k_tr)
    S_loss = torch.relu(torch.log(q + eps) - torch.log(k + eps)).pow(2)
```

### 3. Load-Bearing Hyperparameters & Gotchas

- **Uncentered energy \(e_H\) is essential:** Dividing \(\Sigma_H\) by uncentered mean energy \(e_H = \|H\|_F^2/(Nd_H)\) (instead of centered \(\operatorname{tr}(\Sigma_H)/d_H\)) is what makes \(F_{\mathrm{exc}}\) detect a huge shared mean \(\mu_H\). It yields \(\langle H, \nabla_H k_{\mathrm{exc}} \rangle_F = 0\) (energy-preserving flow that shrinks \(\|\mu_H\|\) and boosts weak nonzero eigenmodes \(\propto 1/(1 + \gamma\nu_i)\); Appendix A.6, Prop. 1).
- **Keep gradients through \(e_H\) and \(\tau_H\):** Detaching \(\tau_H\) breaks scale invariance of \(k_{\mathrm{tr}}\) and creates a spurious radial gradient when transmission is active (Appendix B).
- **Stop-gradient on \(Z\) and \(q\):** Necessary so SADL only updates encoder \(\theta\) (\(\nabla_\phi^{\mathrm{AD}} \mathcal{S} = 0\)) instead of reducing demand \(q\) to zero out the deficit.
- **FP32 with autocast off:** Cholesky/log-det must run in FP32 even when training in BF16.
- **Per-task local batch stats:** In multi-task training, compute \(F_{\mathrm{exc}}, F_{\mathrm{tr}}\) within each task's local minibatch before averaging gradients across tasks (Appendix C.1).
- **Image SSL uses image-mean pooling across views:** In multi-crop image SSL (4 global views), compute \(k_{\mathrm{exc}}, q_{\mathrm{exc}}\) on the mean representation of each image's views (Appendix H), and use the finite-batch normalization \(m_U \log(1 + \gamma d_U / m_U)\) when \(N - 1 < d_U\) (Appendix I.5).
- **Caching \(\mathcal{D}(0)\):** Compute once on a shape-matched zero tensor while saving/restoring RNG state (Appendix B). Requires \(0 < \mathcal{D}(0) < \infty\).
- **Default hyperparameters:** \(\alpha = 0.5, \gamma = 9, \rho = 10^{-3}, \epsilon = 10^{-6}, \lambda_S = 0.01\). Stable across \(\lambda_S \in [0.01, 1.0]\), \(\gamma \in [3, 27]\), \(\rho \in [10^{-4}, 10^{-2}]\) (Tables 45, 47, 48).

### 4. Flat Evidence & Ablation Matrix

| Setting / Contrast | Metric | Baseline (\(\mathcal{D}\)-only) | +SADL | Locator |
|---|---|---|---|---|
| 4-task LeWM, SIGReg, Flash (10 seeds, Ep. 1) | Collapse / degraded / normal (N/O/D/C) | 0/0/5/5 (50% collapse) | 10/0/0/0 (0% collapse) | Table 1, Table 14 |
| 4-task LeWM, SIGReg, Flash (10 seeds, Ep. 1) | Official Pure-CEM SR / \(f_H\) / \(\operatorname{erank}(H)\) / \(L_{\mathrm{pred}}\) | 31.9% / .033 / 14.5 / .995 | 65.0% / .986 / 52.7 / .017 | Table 1 |
| 4-task INTACT, SIGReg, Flash (3 seeds, Ep. 1) | Official Direct SR / \(f_H\) / \(\operatorname{erank}(H)\) / \(L_{\mathrm{pred}}\) | 45.8% / .046 / 14.8 / 1.007 | 95.4% / .983 / 52.5 / .017 | Table 1 |
| 4-task INTACT, matched MATH backend (Ep. 1 / Ep. 2) | Official Direct SR | 40.5% / 70.0% | 94.9% / 96.3% | Table 40 |
| 4-task INTACT, 8 Demand Regularizers (G + NG, Ep. 1) | Official Direct SR | (LeWM \(\mathcal{D}\)-only: 23.8–47.7%) | INTACT 92.3–95.8% (7/8 > 95%); LeWM 62.8–75.3% | Table 5, Table 37 |
| Direct regularizers on \(H\) (4-task INTACT, \(\lambda\) sweep) | Best SR / Worst seed across \(\lambda\) | MCR²: 94.75 / 13.33; Always-on: 95.28 / 25.00; VCReg: 94.75 / 87.42 | SADL (\(\lambda_S \in [.01, 1]\)): 95.42 / 91.17 (15/0/0/0) | Table 2, Table 45 |
| Dual regularization (\(\mathcal{R}(H)+\mathcal{R}(Z)+\text{floor}\)) vs SADL (4-task INTACT SIGReg) | Ep. 1 / Ep. 5 Official Direct SR | 83.50% / 95.81% | 95.58% / 97.19% | Table 34 |
| ImageNet-LT (ViT-S/8, VISReg, Ep. 100, 3 seeds) | Online Top-1 acc | 22.02 ± 0.41% | 22.81 ± 0.20% (+0.79 pp, 3/3 wins) | Table 38 |
| Imagenette (ViT-S/8, SIGReg, Ep. 20 / Ep. 800, 7 seeds) | Online Top-1 acc | 35.60% / 90.25% | 44.51% (+8.91) / 90.69% (+0.44, 6/7 wins) | Table 38 |
| CIFAR-10 (ResNet-18, SIGReg, Ep. 1 / 50 / 100, 10 seeds) | Held-out ridge acc | 50.81 / 75.16 / 78.50% | 52.64 / 75.84 / 78.52% (finite-batch norm: +0.19 at Ep. 100) | Table 38, Table 49 |
| Compute overhead (H20/H200, B=256, 8 frames) | Step time / Peak VRAM | Baseline MATH/Flash | +0.5–0.8% step time (+2% fast path), ~0 VRAM change | Sec. I.3, Table 51 |

### 5. Composability & Skeptics' Notes

- **Why FlashAttention triggered collapse:** Component-swap ablations (Appendix D.2, Table 10–11) show a tiny \(1.49\times 10^{-8}\) BF16 backward perturbation in late encoder Flash-SDPA layers gets amplified when \(H\) has 99.99% shared-mean energy and zero restoring gradient through the BN projector. MATH attention didn't fix the pathology—every MATH \(\mathcal{D}\)-only seed still ended *degraded* (\(f_H \approx 0.03\)–\(0.22\)), just below the collapse cliff.
- **Transmission term rarely fires at default \(\lambda_S = 0.01\):** Across all 25,396 audited steps at \(\lambda_S = 0.01\), \(k_{\mathrm{exc}} < k_{\mathrm{tr}}\) everywhere, so SADL reduced to `exc-only` (Appendix C.1, Table 47). \(k_{\mathrm{tr}}\) only activates at higher \(\lambda_S \ge 0.3\) (up to 63% of TwoRoom steps; Table 43) or synthetic transmission-deficit interventions (Table 32B).
- **Scale & domain ceiling:** Only tested up to ViT-S/8 (384-d) and ViT-Tiny (192-d) with batch size 256. No ImageNet-1K, no ViT-B/L, no non-BN projectors (e.g., LayerNorm/RMSNorm), and no audio/speech SSL (e.g., wav2vec2/HuBERT/BEST-RQ/Audio-JEPA).
- **Post-collapse repair is non-monotone:** Resuming near-collapsed checkpoints with SADL rescues several seeds (+11 to +49 pp) but fails on others and behaves non-monotonically with \(\lambda_S\) (Appendix D.6, Table 16). Prevention from step 0 is the reliable regime.
- **Not a BatchNorm alternative:** SADL keeps BatchNorm intact in the projector; it adds an upstream loss on \(H\) to compensate for BN's batch-mean invariance blocking downstream regularization gradients.

---

## Layer 2 — Primary Artifact Pointers

- Abstract & metadata: [arXiv:2611.21596](https://arxiv.org/abs/2611.21596)
- Full text (HTML): [arxiv.org/html/2611.21596](https://arxiv.org/html/2611.21596)
- Full text (PDF): [arxiv.org/pdf/2611.21596](https://arxiv.org/pdf/2611.21596)
- Key sections: §3.1 Collapse Mechanism (Eq. 1), §3.2–3.4 Measurement Functions & SADL (Eqs. 2–10), §4.2 Collapse & Repair (Table 1), §4.3 Ablations (Tables 2–3), §4.5 Eight Demand Regularizers (Table 5), App. A.6 Gradient Paths & Prop. 1 (Eqs. 13–15), App. B Numerical Implementation, App. D Collapse Diagnosis, App. H Image SSL (Table 38), App. J Runtime/Memory (Table 51).
