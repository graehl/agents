**Source:** *SVDQuant: Absorbing Outliers by Low-Rank Components for 4-Bit Diffusion Models* — [PDF](https://arxiv.org/pdf/2411.05007) · [arXiv](https://arxiv.org/abs/2411.05007)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Ground the low-rank 16-bit outlier-absorption paradigm (`SmoothQuant + SVD low-rank BF16 branch`) as a direct, rotation-free upgrade over static channel splitting (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Full paper + Appendices A–F (`extract/li2024-svdquant/li2024-svdquant.md:1-663`, §§1–5, Tables 1–4, Figs. 1–19).

### Layer 0 — Triage card

- **Provenance:** Muyang Li, Yujun Lin, Zhekai Zhang, Tianle Cai, Xiuyu Li, Junxian Guo, Enze Xie, Chenlin Meng, Jun-Yan Zhu, Song Han (MIT / NVIDIA / CMU / Princeton / UC Berkeley / SJTU), Nov 2024, **ICLR 2025 Spotlight** (arXiv:2411.05007); code: `mit-han-lab/deepcompressor` & `mit-han-lab/nunchaku`.
- **Delta over baseline:** Solves the fundamental bottleneck of SmoothQuant (migrating activation outliers into weights via \(\hat{X} = X\operatorname{diag}(\lambda)^{-1}, \hat{W} = \operatorname{diag}(\lambda)W\) makes \(\hat{W}\) unquantizable) **without** needing orthogonal rotations (which cannot fold through runtime-generated AdaLN in DiTs). Decomposes the outlier-migrated weight via iterative SVD into a tiny **16-bit low-rank branch** \(L_1 L_2\) (rank \(r=16\) for W8A8, \(r=32\) for W4A4) plus an outlier-free **quantized residual** \(R = \hat{W} - L_1 L_2\):
  \[
  X W = \hat{X} L_1 L_2 + \hat{X} R \approx \underbrace{(\hat{X} L_1) L_2}_{\text{16-bit low-rank}} + \underbrace{Q(\hat{X}) Q(R)}_{\text{low-bit residual}}.
  \]
  Co-designs the **Nunchaku** CUDA kernel fusing \(L_1\) into the quantization kernel and \(L_2\) into the 4-bit GEMM kernel to eliminate extra DRAM round-trips (cutting low-rank overhead from ~18–57% down to 5–10% when applied to *all* layers).
- **Evidence ceiling & failure boundary:** `replicated` / ICLR 2025 Spotlight across 6 diffusion backbones (FLUX.1-dev/schnell 12B, PixArt-\(\Sigma\), SANA-1.6B, SDXL, SDXL-Turbo) in W8A8, INT4 W4A4, and NVFP4 W4A4. **Two critical caveats when transferring to static-INT8 LLMs/MT:** (1) Originally benchmarked on **diffusion models** using per-token dynamic (W8A8) or group-64 dynamic (INT4) / group-16 (NVFP4) activation quantization (Appendix D, `:475-485`) — **NOT** directly benchmarked on LLMs or static per-tensor activation ranges in this paper; (2) Applying SVDQuant to *every* layer without kernel fusion adds ~18% latency (`212 → 250 ms` on FLUX, Table 4 `:612-616`) due to extra activation reads/writes — though selectively applying it to just the **2–5 worst `down_proj`/`wo` layers** on a mobile TPU/NPU requires **zero custom ops** (plain BF16 matmul + add) at negligible total-model latency!
- **Adopt-when trigger:** First-class, zero-custom-op alternative to static BF16 channel splitting or full-layer INT16 fallback whenever a few linear layers (especially `down_proj`/`wo` where \(\lambda^{-1}\) folds offline into `W_up`) break static INT8/INT4 due to massive activation outliers that would otherwise ruin \(\hat{W}\) under plain SmoothQuant.

### Claims and verified numbers

- **Why SVD on \(\hat{W}\) breaks the SmoothQuant trade-off (§4.2, Figs. 4–5, Props. 4.1–4.2, `extract/li2024-svdquant/li2024-svdquant.md:145-196`):**
  - Migrating outliers from \(X\) to \(W\) via per-channel \(\lambda_i = \max(|X_{:,i}|)^\alpha / \max(|W_{i,:}|)^{1-\alpha}\) (with per-layer \(\alpha\) searched by calibration MSE) sharply compresses \(\hat{X}\) while concentrating \(\hat{W}\)'s magnified outliers into its **top few singular values** (Fig. 5: sharp drop across top 32 singular values).
  - Subtracting \(L_1 L_2\) (rank 16–32, refined iteratively by re-decomposing \(\hat{W} - Q(R)\)) collapses both \(\|R\|_F\) and \(\max(|R|)\), directly tightening Proposition 4.2's residual quantization error bound.
- **Quality & ablation results (Table 1 `:230-265`, Table 3 `:545-596`):**
  - **FLUX.1-dev (12B, 50 steps, MJHQ):** BF16 FID `20.3`, ImageReward `0.953`. INT W8A8 (`r=16`): FID `20.4`, IR `0.948`, PSNR `27.0` (LPIPS `0.089`). INT W4A4 (`r=32`): FID `19.9`, IR `0.935`, LPIPS `0.223` (beats NF4 W4A16 `0.910 / 0.272` and naive INT4 without low-rank `0.908 / 0.322`, Table 3). NVFP4 W4A4: FID `20.4`, IR `0.937`, LPIPS `0.208`, PSNR `21.4`.
  - **PixArt-\(\Sigma\) (600M, MJHQ, Table 3 ablation):** Naive INT4 collapses (`IR -1.226`, LPIPS `0.762`, PSNR `9.1`); adding GPTQ alone still fails (`-0.902 / 0.763 / 9.9`); **adding only the low-rank branch (no GPTQ!)** rescues it to **`+0.858 / 0.356 / 17.0`** (`+0.878 / 0.323 / 17.6` with GPTQ; NVFP4+SVDQuant hits `0.940 / 0.271` vs BF16 `0.944`), crushing ViDiT-Q W4A8 (`0.573 / 0.611`) and ViDiT-Q W4A4 (`-2.27 / 0.854`).
  - **SDXL (30 steps, MJHQ):** TensorRT W8A8 gets FID `20.2`, IR `0.591`, PSNR `22.0`; SVDQuant W8A8 hits FID `16.6` (exact FP16 match), IR `0.718`, PSNR `26.4`; even SVDQuant INT4/NVFP4 (`IR 0.601 / 0.640`) matches or beats TensorRT W8A8!
- **Memory & latency (Fig. 8 `:275-282`, Table 4 `:612-616`, §4.3 `:198-206`):**
  - 12B FLUX.1 model size: `22.2 GiB → 6.1 GiB` (`3.6×` smaller; low-rank branch adds only `0.3 GiB`).
  - Desktop RTX 4090 single-step latency (Table 4): BF16 `657 ms`, INT8 `282 ms`, Naive INT4 `212 ms`, unfused SVDQuant `250 ms` (`+18%`), fused `SVDQuant + Nunchaku` `218 ms` (`+2.8%`; `3.0×` faster than NF4 W4A16; `3.1×` faster on RTX 5090 with NVFP4).

### What it means for our goals

- **High-leverage transfer to static-INT8 mobile TPUs (e.g., `down_proj`/`wo` outliers):** For an FFN `down_proj` layer \(Y = (\sigma(XW_g) \odot XW_u) W_d\) where a handful of channels exhibit extreme spikes (even `10^4–10^5`), folding \(\operatorname{diag}(\lambda)^{-1}\) offline into \(W_u\) compresses those channels *before* static INT8 quantization (zero runtime cost), while BF16's 8-bit exponent preserves full relative precision on the scaled-down channels feeding the tiny rank-16/32 BF16 branch \((\hat{X} L_1) L_2\) that absorbs the magnified rows of \(\hat{W}_d = \operatorname{diag}(\lambda) W_d\). Applied selectively to just the few catastrophic `wo` layers (instead of all layers), it requires **zero custom fused kernels** (just standard LiteRT/QNN BF16 MatMul + Add) and directly generalizes static BF16 channel splitting to correlated low-rank subspaces. *(Mechanistic extrapolation — not yet directly benchmarked on static-INT8 LLMs/MT.)*

### What the paper does NOT show

- Does **not** evaluate autoregressive LLMs, encoder-decoder MT models, or static per-tensor activation quantization (all benchmarks are vision diffusion models with dynamic per-token/per-group activation ranges).
- Does **not** evaluate mobile NPU/TPU compilers (only NVIDIA RTX 4090/5090 CUDA).
