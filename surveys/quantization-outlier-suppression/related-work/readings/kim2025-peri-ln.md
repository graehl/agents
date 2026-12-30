**Source:** *Peri-LN: Revisiting Normalization Layer in the Transformer Architecture* — [PDF](https://arxiv.org/pdf/2502.02732) · [arXiv](https://arxiv.org/abs/2502.02732)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Ground Peri-LN (peripheral input+output normalization around each sublayer, as used in Gemma 2/3 and OLMo 2) as an activation-variance and massive-activation-growth stabilizer in from-scratch pretraining (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Main paper + Appendices A–D (`extract/kim2025-peri-ln/kim2025-peri-ln.md:1-590`, Abstract, §§1–8, Table 1, Figs. 1–11, Propositions 3.1 / B.1 / C.1–C.3).

### Layer 0 — Triage card

- **Provenance:** Kim, Lee, Park, Oh, Kim, Yoo, Shin, Han, Shin, Yoo (NAVER Cloud / KAIST), ICML 2025, arXiv:2502.02732.
- **Delta over baseline:** Formalizes **Peri-LN** (Sandwich/Output-LN, independently adopted in Gemma 2/3 and OLMo 2): \(y_l = x_l + \operatorname{Norm}(\operatorname{Module}(\operatorname{Norm}(x_l)))\) plus optional embedding norm and final norm. Prevents Pre-LN's *exponential* hidden-state variance growth during training (replacing it with linear/sub-exponential growth \(\operatorname{Var}(x_{l+1}) \approx \operatorname{Var}(x_l) + \beta_0\)) and self-regularizes final-layer gradients via the \(1/\|a\|\) Jacobian damping factor (Prop. 3.1).
- **Evidence ceiling & failure boundary:** `single-source` controlled multi-seed study (5 seeds each at 400M, 1.5B, 3.2B on 30B DCLM tokens, LLaMA-3 SwiGLU+RoPE+RMSNorm, AdamW) — corroborated in production adoption by Gemma 2/3 and OLMo 2. **Limits:** only 30B tokens per scale; does **not** run PTQ/QAT quantization benchmarks or measure excess kurtosis (tracks global top-100 abs activations and hidden-state variance instead); leaves the main residual stream unnormalized so massive activations can still accumulate additively, though kept below the FP16 ceiling (`<65,504`) at 3.2B where Pre-LN overflows by 0.5B tokens.
- **Adopt-when trigger:** Strong, low-risk drop-in architectural upgrade over Pre-LN for from-scratch pretraining (especially deep models, FP16/BF16 stability, and reducing seed-to-seed variance), **compatible with** attention gating (`G1`), QK-Norm, and Muon/SOAP; note that per-channel RMSNorm \(\gamma\) in Output-LN can still permit channel scaling unless constrained (`SSNorm` or weight decay).

### Claims and verified numbers

- **Pre-LN vs. Peri-LN forward variance & FP16 overflow (§3.2, §5.1, §7.2, Figs. 1, 6, 11, `extract/kim2025-peri-ln/kim2025-peri-ln.md:45-105, 198-215, 290-303`):**
  - Pre-LN's linear variance growth holds only at initialization; during training, Pre-LN variance grows **exponentially** with depth and steps, driving 3.2B global top-100 absolute hidden activations past the **FP16 maximum (`65,504`) within 0.5B tokens** (Fig. 11).
  - Peri-LN maintains bounded, sub-exponential hidden-state variance and keeps global top-100 activations well below FP16 max throughout 30B tokens at 3.2B.
- **Self-regularizing gradient bound (Prop. 3.1 / C.2, `:110-137, 456-517`):** In Pre-LN, \(\|\partial \mathcal{L}/\partial W_{ij}^{(2)}\| \propto \|h_i\|\) explodes under massive MLP activations; in Peri-LN, Output-RMSNorm introduces a \(1/\|a\|\) damping factor: \(\|\partial \mathcal{L}/\partial W_{ij}^{(2)}\| \le \frac{4\gamma\sqrt{D}\|h\|}{\|a\|}\).
- **5-seed controlled pretraining + LIMA SFT results (30B DCLM tokens, 8192 ctx, AdamW, WD `0.033`, LR `2e-3`; Table 1, `:160-175`):**
  - **400M:** Post-LN `42.45` avg (`7.46` C4 loss), Pre-LN `49.69` (`3.43`, SFT `49.96`), **Peri-LN `51.57`** (`3.34`, SFT `51.96`).
  - **1.5B:** Post-LN `45.49` (`5.38`), Pre-LN `53.71` (`3.29`, SFT `53.89`), **Peri-LN `56.55`** (`3.18`, SFT `56.94`).
  - **3.2B:** Post-LN `46.45` (`4.43`), Pre-LN `56.69` (`3.20`, SFT `57.08`), **Peri-LN `58.56`** (`3.11`, SFT `59.02`).
  - Seed-to-seed benchmark std drops by `>2×` with Peri-LN (e.g., 3.2B ARC-Easy `±0.57` vs `±2.32`; HellaSwag `±0.21` vs `±2.32`), and early-stage divergence (frequent in Pre-LN across seeds, Fig. 4) is eliminated.
- **Weightless Output-LN ablation (§5.3, Fig. 8, `:220-232`):** Fixing Output-RMSNorm \(\gamma = 1\) still suppresses gradient spikes and beats Pre-LN loss (learnable \(\gamma\) adds a small further lift) — directly composable with `park2025-osp`'s Single-Scale RMSNorm (`SSNorm`)!
- **Representation diversity (§5.4, Fig. 9, `:234-244`):** Pre-LN suffers severe deep-layer angular redundancy as the residual norm swamps sublayer contributions; Peri-LN keeps higher inter-layer angular distance.
- **Hyperparameter robustness (§6, Fig. 10, `:246-277`):** Raising WD `10×` (`0.033 → 0.33`) rescues a divergent Pre-LN seed but still trails Peri-LN; Peri-LN is insensitive to initialization variance where Pre-LN diverges.

### What it means for our goals

- **Directly solves the deep-layer Pre-LN FP16/INT8 explosion axis** observed in deep Pre-LN encoder-decoder and decoder stacks: placing RMSNorm (especially single-scale or weightless RMSNorm) on the **output** of each attention and FFN sublayer caps every sublayer's additive residual contribution before it hits the residual highway!
- **Cleanly bridges `he2024-outlier-features` and `park2025-osp`:** Unlike He et al.'s unnormalized OP block (risky at multi-trillion scale), Peri-LN is already battle-tested in Gemma 2/3 and OLMo 2, and §5.3 proves Output-LN works even with fixed \(\gamma = 1\) (or scalar `SSNorm`).

### What the paper does NOT show

- **No quantization evaluation** (no W8A8/W4A4 PTQ, no excess kurtosis or MMR measurement) — only top-100 abs activations and variance.
- Trained only for **30B tokens** (under-trained at 1.5B/3.2B compared to modern 1T+ runs) and only with **AdamW** (untested with Muon/SOAP or alongside `G1` gated attention).
- Remember `qiu2025-gated-attention` Table 2 showed Sandwich Norm (= Peri-LN) on 48L 1.7B dense stabilized LR `8e-3` without beating LR `4e-3`, whereas `G1` beat both (`7.325` vs `7.407`); so Peri-LN is a variance/stability complement, not a replacement for attention-sink removal (`G1` / learned sink).
