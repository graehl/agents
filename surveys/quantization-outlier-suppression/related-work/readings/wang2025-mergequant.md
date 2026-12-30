**Source:** *MergeQuant: Accurate 4-bit Static Quantization of Large Language Models by Channel-wise Calibration* — [PDF](https://arxiv.org/pdf/2503.07654) · [arXiv](https://arxiv.org/abs/2503.07654)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Evaluate whether static **per-channel** activation quantization with offline scale migration + channel splitting can eliminate dynamic quantizers (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Full main paper + Table 1 + Appendices B–D (`extract/wang2025-mergequant/html/2503.07654.md:1-165, 646-765, 846-1342`).

### Layer 0 — Triage card

- **Provenance:** Wang, Zhang, Dong, Gao, Wang, Yang, Wu, Zhao, Li (Mar 2025, arXiv:2503.07654).
- **Delta over baseline:** Replaces per-tensor static activation calibration with **per-channel static calibration** on structured-outlier linear inputs (`q/k/v_proj`, `up/gate_proj`) via **Quantization Step Migration (QSM)**: folds per-channel input activation scales \(s_k\) into the preceding FP16 RMSNorm/LN weights (\(\gamma_k / s_k\)) and dequantization scales into subsequent linear weights (\(s_k W_k\)). To prevent extreme \(s_k\) from ruining weight quantization after migration, applies **Dimension Reconstruction** (splitting channels with \(s_k > T = \mu + \alpha\sigma\) into chunks \(\le T\), while Hessian-pruning equal numbers of low-importance neighboring channels to keep exact matrix dimensions) + joint activation/weight **adaptive clipping** + folded **LoRA quantization compensation** \(q(W + AB)\).
- **Evidence ceiling & failure boundary:** `single-source` on LLaMA-2 (7B/13B/70B) and LLaMA-3 (8B/70B) at W4A4 and W3A4 (RTX 3090 CUTLASS). **Critical deployment caveat caught in §4.2 (`:149`) and §5 (`:648`):** MergeQuant is **NOT fully static** — for `down_proj` (`wo`) and `o_proj`, the authors explicitly fall back to **per-token dynamic calibration** (plus optional online Hadamard for the headline numbers; without online Hadamard, `MergeQuant_{n-h}` still trails FP16 noticeably on LLaMA-2-7B `8.39` vs `5.47`).
- **Adopt-when trigger:** Useful technique specifically for **folding per-channel static activation scales into preceding RMSNorm/LN layers** (and fixed-dimension channel splitting + neighbor pruning) on GPU or NPU graphs where `q/k/v` and `up/gate` are the bottleneck, **paired** with a separate solution for `down_proj`/`o_proj`.

### Claims and verified numbers

- **How QSM + Dimension Reconstruction works (§4.1–4.3, `extract/wang2025-mergequant/html/2503.07654.md:118-164`):**
  - Migrates per-channel static scales \(s^{\tilde{X}}_k\) of inputs after RMSNorm into the FP16 RMSNorm scaling vector (zero runtime quantization division!) and into the input columns of the following linear weight matrix \(W^X\).
  - **Strong-channel splitting + Hessian neighbor pruning:** Any channel with \(s_k > T = \mu(s) + \alpha\sigma(s)\) is split into pieces \(\le T\) (creating \(M\) extra channels); \(M\) low-Hessian adjacent/other channels are pruned so tensor shapes stay standard multiples for hardware GEMM kernels.
  - **Explicit partial-static admission (§4.2 `:149`, §5 `:648`):** *"For the down-linear layers in FNN and the out-linear layers in MHA, we do not observe obvious structured outliers. We use the per-token dynamic calibration..."*
- **W4A4 accuracy results (Table 1, `:165-645`; ablation Table 4, `:725-741`):**
  - **LLaMA-2-7B** (FP16 WikiText-2 `5.47`, C4 `7.26`, 5-task Avg `68.95%`): SmoothQuant (static) `254.5 / 37.90%`; `QuaRot_{n-h}` (dyn) `16.43 / 50.78%`; `SpinQuant_{n-h}` (dyn) `9.2 / 57.64%`; **`MergeQuant_{n-h}` `8.39 / 57.79%`**; with online Hadamard: QuaRot (dyn) `6.10 / 64.92%`, SpinQuant (dyn) `5.96 / 65.22%`, **MergeQuant `6.09 / 66.20%`**.
  - **LLaMA-2-70B** (FP16 `3.32 / 76.54%`): `MergeQuant_{n-h}` `5.36 / 66.58%` (vs `QuaRot_{n-h}` `12.47 / 53.53%`); MergeQuant (w/ Hadamard) `3.78 / 75.19%` (vs SpinQuant `3.70 / 75.06%`).
  - **LLaMA-3-8B** (FP16 Wiki `6.14`, C4 `9.45`, Avg `72.77%`, Table 1 & Table 4):
    - `QuaRot & Static` (no QSM): Wiki `18.23`, C4 `23.56`.
    - `+ QSM`: Wiki `10.61`, C4 `15.42`.
    - `+ Clipping`: Wiki `9.20`, C4 `13.40`.
    - `+ LoRA fine-tuning` (= full MergeQuant): Wiki `7.92`, C4 `11.71`, Avg **`68.51%`** (vs dynamic SpinQuant `7.42 / 12.22 / 68.22%`, dynamic QuaRot `8.16 / 13.38 / 66.41%`).
  - **LLaMA-3-70B** (FP16 `2.86 / 80.06%`): MergeQuant `6.86 / 70.59%` (vs dynamic SpinQuant `6.21 / 71.61%`).
- **Clipping ratios (Appendix D, `:1244`):** Optimal clipping ratios for `o_proj` are `0.7–0.8`, and for `down_proj` are more aggressive at `0.6–0.7`.
- **RTX 3090 W4A4 speedups (Tables 2–3, §5.2, `:672-724`):** Prefill (2048 tok) up to `2.715×` (`2.305×` bs=1 vs QuaRot `2.014×`), decode `1.765×`, end-to-end `2.064×`; peak memory `3.87 GB` vs QuaRot `4.16 GB`.

### What it means for our goals

- **Valuable warning against headline-only reading:** Although titled *"4-bit Static Quantization"*, MergeQuant does **not** solve static activation quantization for `down_proj` (`wo`) or `o_proj` — the exact two layers that break static INT8 on mobile TPUs/NPUs (including MADLAD encoder `wo`!).
- **What IS genuinely transferable:** (1) Folding per-channel static scales into preceding RMSNorm/LN weights (`QSM`) is exact and zero-overhead whenever an RMSNorm immediately precedes a linear layer (`q/k/v`, `up/gate`); (2) **Dimension Reconstruction** (splitting strong channels + Hessian-pruning equal unimportant neighbors) is a neat hardware-friendly alternative to naive channel duplication when tensor shapes must stay fixed for NPU/TPU tiling.

### What the paper does NOT show

- Does **not** evaluate static quantization on `down_proj` or `o_proj`, nor W8A8, nor mobile NPU/TPU execution.
- Does **not** compare against PrefixQuant (which actually quantizes `down_proj` statically per-tensor).
