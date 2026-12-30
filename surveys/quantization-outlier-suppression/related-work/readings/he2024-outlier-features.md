**Source:** *Understanding and Minimising Outlier Features in Neural Network Training* — [PDF](https://arxiv.org/pdf/2405.19279) · [arXiv](https://arxiv.org/abs/2405.19279)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Ground the interaction of normalization layers, signal propagation, and diagonal vs. non-diagonal optimizers (AdamW/Adafactor vs. SOAP/Shampoo) in Outlier Feature Emergence (OFE) (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Full main paper + Appendix A (`extract/he2024-outlier-features/he2024-outlier-features.md:1-510`, Abstract, §§1–7, Tables 1–2, Figs. 1–9).

### Layer 0 — Triage card

- **Provenance:** He, Noci, Paliotta, Schlag, Hofmann (ETH Zürich / Univ. of Geneva), NeurIPS 2024, arXiv:2405.19279; code: `bobby-he/simplified_transformers`.
- **Delta over baseline:** Proves via the trace identity \(n^2 d \cdot \operatorname{Kurt}(X) + \sum_{i\neq j}(\Sigma_F)_{ij}^2 = \sum_{\alpha,\beta}(\Sigma_I)_{\alpha\beta}^2\) that Outlier Feature Emergence (OFE) is co-driven by **bad signal propagation (near rank-collapse) in Pre/Post-Norm blocks** and **large diagonal adaptive learning rates (AdamW/Adafactor)**. Proposes (1) the unnormalized **Outlier Protected (OP) block** (remove Pre-Norms, add residual downscaling \(\beta = O(1/\sqrt{\text{depth}})\), QK-Norm entropy regulation) and (2) **non-diagonal preconditioning (SOAP / Shampoo)** optimizing in a rotated basis.
- **Evidence ceiling & failure boundary:** `single-source`. OP block matches Pre-LN loss up to 1.2B/90B tokens and 7B/6B tokens (under-trained at 7B; hyperparameters tuned for Pre-LN); static W8A8 PTQ benchmarked only at OPT-125M/12B tokens (`OP + SOAP`: `14.71 → 14.87` W8A8 PPL vs. `Pre-LN + AdamW`: `16.00 → 63.4`). **Key negative:** increasing Adam \(\epsilon\) (`1e-8 → 1e-5`) kills kurtosis at 7B but **significantly slows convergence** (Fig. 9), and hurts Pre-LN W8A8 on OPT-125M (`63.4 → 216.2` despite lower kurtosis `43.6`).
- **Adopt-when trigger:** Strong evidence for **non-diagonal / rotated optimizers** (SOAP/Shampoo/Muon) and **residual downscaling + QK-Norm** in from-scratch training; treat unnormalized OP blocks cautiously beyond 1.2B/90B until validated on multi-trillion-token runs.

### Claims and verified numbers

- **Metrics (§2, Eqs. 1–2, `extract/he2024-outlier-features/he2024-outlier-features.md:36-49`):**
  - Neuron-RMS kurtosis \(\operatorname{Kurt}(X) = \frac{\frac{1}{d}\sum_j s_j^4}{(\frac{1}{d}\sum_j s_j^2)^2} \in [1, d]\), where \(s_j = \sqrt{\frac{1}{n}\sum_\alpha X_{\alpha,j}^2}\).
  - Max-Median Ratio \(\operatorname{MMR}(X) = \operatorname{mean}_\alpha (\max_j |X_{\alpha,j}| / \operatorname{median}_j |X_{\alpha,j}|)\).
- **Weightless norms STILL cause OFE (§3, Fig. 2, `:64-73`):** On 130M Pre-Norm Transformers with AdamW, LayerNorm, RMSNorm, **Simple RMSNorm (`γ=1`, zero learnable weights)**, and Post-Norm all incur peak kurtosis `>10⁴` above init; Pre-SRMSNorm actually had the *highest* kurtosis. Thus learnable Norm weights \(\gamma,\beta\) are NOT the sole root cause of OFE.
- **OP block convergence & OFE suppression (§3 & §6, Table 1, Figs. 4 & 9, `:89-120, 198-206`):**
  - Languini Books (4.2B–3.3B tokens): OP matches Pre-LN at 100M (`18.9` vs `19.1` PPL), 320M (`16.2` vs `16.2`), and 1.2B (`13.9` vs `13.9`), while cutting residual-stream kurtosis by up to `4` orders of magnitude (max `~20` vs `>1000`).
  - FineWeb-Edu scaling: at **1.2B / 90B tokens**, OP matches Pre-LN loss with `≥10×` lower kurtosis; at **7B / 6B tokens**, Pre-LN kurtosis exceeds `600` while OP stays `<10` at matched loss.
  - **Negative on Adam \(\epsilon=10^{-5}\) at 7B:** Also holds kurtosis `<10` on Pre-LN, but causes a **significant convergence slowdown** (`:206`).
- **Signal propagation link (§4, Eq. 5, Fig. 5, `:130-156`):** Exact identity throughout training: \(n^2 d \cdot \operatorname{Kurt}(X) + \sum_{i\neq j} (\Sigma_F)_{ij}^2 = \sum_{\alpha,\beta}(\Sigma_I)_{\alpha\beta}^2\). In 1.2B Pre-LN, layer 2 (peak kurtosis `>1000`) is exactly the layer closest to rank collapse (avg input cosine `>0.8`). Downweighting residual branches \(h(x) = x + \beta f(x)\) (`\beta < 1`) improves signal propagation and lowers kurtosis.
- **Static W8A8 PTQ on OPT-125M (12B tokens BookCorpus+Wiki, Bondarenko et al. setup; Table 2, `:210-239`):**
  - `Pre-LN + AdamW default`: kurt `25.6`, FP16 `16.00` → W8A8 `63.4 ± 50.1`.
  - `Pre-LN + AdamW (-dropout, LR 1e-3)`: kurt `61.4`, FP16 `15.40` → W8A8 `59.0 ± 10.7`.
  - `Pre-LN + AdamW + Big ε (1e-5)`: kurt `43.6`, FP16 `15.19` → W8A8 `216.2 ± 87.5`.
  - **`Pre-LN + SOAP`**: kurt `5.1`, FP16 `14.80` → W8A8 **`16.43 ± 0.12`** (dramatically fixes even Pre-LN!).
  - `Gated Attn + AdamW (-dropout, LR 1e-3)`: kurt `28.8`, FP16 `14.99` → W8A8 `17.04 ± 0.09` (worse than with dropout/smaller LR).
  - `Gated Attn + SOAP`: kurt `16.7`, FP16 `14.65` → W8A8 `15.64 ± 0.01`.
  - **`OP + SOAP`**: kurt **`1.2`**, FP16 `14.71` → W8A8 **`14.87 ± 0.01`** (only `+0.16` PPL gap!).

### What it means for our goals

- **Establishes the dual-cause model of persistent channel outliers:** Even without trainable Norm weights (SRMSNorm) and even with Gated Attention (under no dropout + high LR), **diagonal adaptive preconditioning (AdamW/Adafactor) interacts with Pre-LN to create privileged-basis outliers**. Switching to a rotated/non-diagonal optimizer (**SOAP** / Shampoo, and later Muon) slashes kurtosis from `61.4 → 5.1` on unmodified Pre-LN while *improving* FP16 PPL (`15.40 → 14.80`).
- **Caution against high Adam \(\epsilon\):** Although raising \(\epsilon\) lowers kurtosis, it degrades convergence at 7B and actually *worsened* Pre-LN W8A8 on OPT-125M (`216.2`). Do not recommend large Adam \(\epsilon\) as a default.

### What the paper does NOT show

- Static W8A8 PTQ is evaluated only at 125M scale (OPT); no 4-bit quantization, no 1B+ PTQ validation, and no multi-trillion-token test of the unnormalized OP block (7B run is only 6B tokens, far under-trained).
- Does not test Muon or compare OP block against Peri-LN or G1 Gated Attention (`qiu2025-gated-attention`).
