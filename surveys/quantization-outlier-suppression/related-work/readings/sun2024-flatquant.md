**Source:** *FlatQuant: Flatness Matters for LLM Quantization* — [PDF](https://arxiv.org/pdf/2410.09426) · [arXiv](https://arxiv.org/abs/2410.09426)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Ground Kronecker-factored learnable affine transforms (currently the strongest dynamic W4A4 PTQ method) and rigorously audit its deployability on static mobile NPUs/TPUs (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Full paper + Appendices B–E (`extract/sun2024-flatquant/sun2024-flatquant.md:1-794`, §§1–5, Tables 1–22, Figs. 1–21).

### Layer 0 — Triage card

- **Provenance:** Sun, Liu, Bai, Bao, Zhao, Li, Hu, Yu, Hou, Yuan, Jiang, Liu, Yao (Huawei Noah's Ark Lab / Tsinghua / CUHK), Oct 2024, **ICML 2025** (PMLR 267, arXiv:2410.09426); code: `ruikangliu/FlatQuant`.
- **Delta over baseline:** Replaces fixed/global orthogonal rotations (QuaRot/SpinQuant) with **per-layer invertible Kronecker-product affine transforms** \(P = P_1 \otimes P_2\) (\(P_1 \in \mathbb{R}^{n_1 \times n_1}, P_2 \in \mathbb{R}^{n_2 \times n_2}, n_1 n_2 = n\)) + folded per-channel scaling \(\mathrm{diag}(c)\) + **post-transform learnable clipping thresholds (LCT)** \(\alpha_w, \alpha_a \in (0,1)\), trained block-wise via MSE on 128 WikiText-2 sequences (`0.9h` on 1 GPU for 8B). Because \(P\) is invertible (not restricted to orthogonal) and per-layer (preserving LayerNorm without global residual sharing), it flattens both weights and activations dramatically better than orthogonal rotations — achieving **`<1%` accuracy drop on W4A4 LLaMA-3-70B with simple RTN weights** (`79.01%` vs FP16 `79.95%`, crushing SpinQuant by `+7.35 pp`) and scaling to **671B DeepSeek-V3/R1 W4A4**.
- **Evidence ceiling & failure boundary:** `replicated` / strong ICML 2025 benchmark across LLaMA-2 (7B–70B), LLaMA-3/3.1 (8B/70B), Qwen-2.5 (7B/32B), DeepSeek-V3/R1 (671B). **Critical mobile NPU/TPU caveats:** (1) Evaluates **per-token dynamic** symmetric activation quantization (§4.1 `:177`) — **NOT static per-tensor!** (2) Inserts **5 online Kronecker matrix transforms per Transformer layer** (`P_a, P_o, P_h, P_ug, P_d`) in FP16 (`2.61%` FLOPs, `3.41 MB` on 7B), which are fast on CUDA/Triton (`2.30×` prefill, `1.76×` decode on RTX 3090 via fused SRAM kernel) **but require compiler/NPU kernel fusion** and cannot be folded offline into weights (unlike `R_1, R_2` in SpinQuant/Quant.npu).
- **Adopt-when trigger:** Current SOTA **dynamic per-token W4A4** PTQ on GPUs (or NPUs supporting fused small-matrix Kronecker ops + per-token dynamic scaling); for **static per-tensor** mobile TPUs without online transforms, prefer `Quant.npu` / `PrefixQuant` / `SVDQuant`, while borrowing FlatQuant's key insight that **learnable post-transform activation clipping (LCT)** adds `+4.15 pp` on top of transformations!

### Claims and verified numbers

- **Kronecker affine factorization & kernel cost (§3.1–3.3, §4.3, `extract/sun2024-flatquant/sun2024-flatquant.md:107-166, 223-244`):**
  - Reshapes \(X \in \mathbb{R}^{k \times n}\) to \(\tilde{X} \in \mathbb{R}^{k \times n_1 \times n_2}\) and computes \(P_1^\top \times_1 \tilde{X} \times_2 P_2\) (memory saved up to \(n/2\times\), compute saved \(\sqrt{n}/2\times\); e.g., `(64, 128)` for `n=8192`; `2.61%` extra FLOPs and `3.41 MB` extra memory on LLaMA-2-7B).
  - Fuses the Kronecker transform + on-the-fly quantization into a single Triton SRAM kernel (`1.5×–3×` prefill, `1.2×–4×` decode speedup over unfused PyTorch, Table 6 `:425-470`), adding only `0.07×` slowdown over vanilla INT4 vs. QuaRot's `0.26×` (`P_d` costs `0.04×` vs QuaRot's `0.17×`, Fig. 6 `:235-244`).
- **Dynamic W4A4KV4 accuracy (Tables 1–2, 7–9, 14, `:180-220, 480-540, 610-620`):**
  - **LLaMA-3-8B (FP16 `6.14` Wiki / `9.45` C4 / `73.23%` 6-task Avg):** QuaRot-GPTQ `8.16 / 13.38 / 65.79%`, SpinQuant-GPTQ `7.39 / 12.19 / 68.70%`, **FlatQuant-RTN `6.98 / 11.13 / 71.23%`**, FlatQuant-GPTQ `6.90 / 11.21 / 71.33%` (RTN matches GPTQ!).
  - **LLaMA-3-70B (FP16 `2.86 / 7.17 / 79.95%`):** QuaRot-RTN `55.44 / 35.36%`, QuaRot-GPTQ `6.60 / 70.45%`, SpinQuant-GPTQ `6.21 / 71.66%`, **FlatQuant-RTN `3.78 / 7.86 / 79.01%`** (`-0.94 pp` drop, `+7.35 pp` over SpinQuant-GPTQ!).
  - **Qwen-2.5-32B-Instruct (FP16 `5.32 / 75.10%`):** QuaRot-GPTQ `6.54 / 72.25%`, **FlatQuant-RTN `5.80 / 74.89%`** (`-0.21 pp`!).
  - **DeepSeek-V3-Base (671B, FP8 `90.10` C-Eval / `87.10` MMLU):** FlatQuant-W4A4 **`89.59` / `86.32`**; **DeepSeek-R1 AIME2024:** FP8 `79.8` → FlatQuant-W4A4 `73.3` (Table 9).
  - **Extreme W3A3KV3 on LLaMA-3-8B (Table 14):** QuaRot collapses (`686.54 / 30.33%`); FlatQuant retains `10.82 / 58.45%`.
- **Component & clipping ablations (Tables 3, 16, 18, 19, `:246-270, 640-715`):**
  - **LLaMA-3-8B W4A4:** RTN `1266.60 / 30.99%` → `+LT` (Kronecker affine) `8.50 / 66.82%` → `+PS` (per-channel scale) `7.95 / 67.08%` → **`+LCT` (post-transform learnable clipping) `6.98 / 71.23%`** (`+4.15 pp` from LCT alone!).
  - **Why post-transform LCT matters (Table 18):** LCT *before* transformation only gets `68.62%`; fixed QuaRot `0.9` threshold gets `69.87%`; **LCT after transformation** gets `71.23%`.
  - **Mixed-precision `down_proj` + top-5 layers at 8-bit (Table 19):** lifts LLaMA-3-8B W4A4 from `6.98 / 71.23%` to `6.61 / 72.18%` (`down_proj` 8-bit alone: `6.73 / 71.55%`).
  - **Robustness across calibration corpora (Table 17):** WikiText-2 (`71.23%`), C4 (`71.04%`), Pile (`71.16%`) — virtually zero calibration-set overfitting because weights stay frozen and only invertible transforms are learned.

### What it means for our goals

- **Establishes the GPU dynamic-W4A4 frontier, and clarifies why it's NOT automatically a mobile-TPU drop-in:** FlatQuant's non-orthogonal Kronecker transforms beat orthogonal rotations decisively on GPUs, and its **post-transform learnable clipping** + **mixed-precision `down_proj`** lessons transfer cleanly; however, its **per-token dynamic scaling** and **5 online FP16 Kronecker matmuls per layer** mean you must either fuse Kronecker transforms into the NPU/TPU graph + add static calibration, or use offline-only `Quant.npu` / `SVDQuant` / `PrefixQuant`.

### What the paper does NOT show

- Does **not** evaluate static per-tensor activation quantization (though Fig. 2 shows FlatQuant lowers pivot-token quantization MSE relative to QuaRot/SmoothQuant under dynamic scaling).
- Does **not** evaluate mobile NPU/TPU deployment or encoder-decoder models.
