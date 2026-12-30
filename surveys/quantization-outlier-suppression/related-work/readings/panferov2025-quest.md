**Source:** *QuEST: Stable Training of LLMs with 1-Bit Weights and Activations* — [PDF](https://arxiv.org/pdf/2502.05003) · [arXiv](https://arxiv.org/abs/2502.05003)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Ground W+A QAT with Hadamard normalization + trust-masked gradients, establishing 4-bit W4A4 QAT Pareto-optimality and its interplay with optimizers (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Main paper §§1–6 (`extract/panferov2025-quest/html/2502.05003.md:1-420`, Tables 1–2, Figs. 1–6).

### Layer 0 — Triage card

- **Provenance:** Panferov, Chen, Tabesh, Castro, Nikdan, Alistarh (ISTA / Red Hat AI), Feb 2025, **ICML 2025** (arXiv:2502.05003); code: `IST-DASLab/QuEST`.
- **Delta over baseline:** Solves W+A QAT instability down to W1A1 by replacing learned scales + vanilla STE with two mechanisms: (1) **Hadamard + Gaussian MSE-optimal distribution fitting** (applies online Hadamard transform \(\mathrm{HT}(\cdot)\) to both weights and activations along the matmul dim, RMS-normalizes to \(\mathcal{N}(0,1)\), and projects with closed-form Gaussian MSE-optimal scale \(\alpha^*\)); and (2) **Trust Gradient Estimation** (masks out STE gradients in the Hadamard domain whenever \(|\hat{x}_h - x_h| > T = \alpha^*/(2^b-1)\), bounding gradient bias on clipped outliers while letting inverse-HT spread non-zero gradients back to all primal weights). Moves the overtrained W+A QAT Pareto frontier from 8-bit (`Kumar et al. 2024`) down to **INT4 W4A4** (`eff(4) = 0.70` vs LSQ `0.56`; `eff(8) = 1.02` vs LSQ `0.87`), outperforming FP4 at equal 4-bit precision.
- **Evidence ceiling & failure boundary:** `replicated` (core QAT engine also independently benchmarked across 6 optimizers up to 1.5B in `vlassis2025-beyond-outliers`). **Mobile-NPU / static-activation caveats:** (1) Uses **online Hadamard transforms + dynamic per-row/group RMS scaling** on activations at inference (§5 `:383-399`, where the Hadamard alone adds ~30% overhead on `down_proj` on RTX 4090!) — **NOT** static per-tensor activation quantization; (2) Only trained up to 1.6B (160B C4 tokens, decoder-only) — no 7B+ end-to-end validation; (3) Hadamard ablation (§4.6 `:371-374`) shows **trust estimation without Hadamard still converges stably and keeps W4A4 Pareto-optimal** (only W1A1 drops below BF16), meaning the **trust gradient mask** itself transfers to zero-Hadamard static QAT!
- **Adopt-when trigger:** Use **QuEST's trust gradient mask** (masking STE gradients on severely clipped entries) when doing low-bit W+A QAT, and use full QuEST (Hadamard + trust) when targeting W4A4 inference on GPUs with fused WHT + CUTLASS INT4 kernels.

### Claims and verified numbers

- **QAT method comparison (C4 val loss, `D = 100N`, Table 1, `extract/panferov2025-quest/html/2502.05003.md:245-262`):**
  - **50M Llama:**
    - `W4A4`: STE `4.040`, LSQ `3.240`, QuaRot-QAT `3.201`, **QuEST `3.135`**.
    - `W3A3`: STE `4.542`, LSQ `3.290`, QuaRot-QAT `3.695`, **QuEST `3.226`**.
    - `W2A2`: STE `5.162`, LSQ `3.501`, QuaRot-QAT `4.566`, **QuEST `3.441`**.
    - `W1A1`: STE `6.867`, LSQ `3.862`, AdaBin `3.843`, **QuEST `3.791`**.
- **Scaling-law parameter efficiency \(\mathrm{eff}(P)\) (30M–800M/1.6B, Table 2, `:300-313`):**
  - `QuEST`: `P=1 → 0.02`, `P=2 → 0.16`, `P=3 → 0.43`, **`P=4 → 0.70`**, **`P=8 → 1.02`**, `P=16 → 1.00`.
  - `LSQ`: `P=1 → 0.02`, `P=2 → 0.12`, `P=3 → 0.32`, `P=4 → 0.56`, `P=8 → 0.87`, `P=16 → 1.00`.
  - Under overtrained inference compute \(F = NP\), maximizing \(\mathrm{eff}(P)/P\) makes **INT4 W4A4** Pareto-optimal (beating BF16 models almost `4×` larger in size, and beating FP4 and 2:4-sparse INT4 on \(\mathrm{eff}(P)/P\), §4.5 `:353-364`). For **weight-only** QuEST (§4.6 `:367-370`), **2-bit** is Pareto-dominant (independently agreeing with `liu2025-paretoq`!).
- **Gradient alignment (§3.3, Fig. 2, `:217-227`):** QuEST keeps deep-layer quantized-vs-FP activation gradient cosine similarity \(\ge 0.8\) even at full depth, whereas vanilla STE degrades with depth and has high variance.
- **GPU runtime (RTX 4090, §5, `:391-402`):** Per-layer W4A4 speedups `1.2×–2.4×` at 1.6B (`2.3×–3.9×` at 7B shape), end-to-end prefill `1.3×–1.5×` at 1.6B; **online Hadamard on `down_proj` alone costs ~30%**.

### What it means for our goals

- **Portable QAT gradient trick:** Even without online Hadamard (which adds ~30% on `down_proj` and blocks strict static mobile NPUs), QuEST's **trust gradient mask** (`§4.6`) stabilizes W+A QAT by stopping heavily clipped outlier entries from injecting garbage STE gradients.
- **Precision-law alignment:** Independently confirms two clean targets: **W4A4** is optimal when both weights and activations are quantized (and INT4 beats FP4 when clipped on Gaussianized tensors!), while **W2** is optimal for weight-only storage/bandwidth regimes.

### What the paper does NOT show

- Does **not** evaluate static per-tensor activation quantization (uses dynamic RMS scaling + online Hadamard).
- Does **not** test QAT-from-pretrained (unlike `liu2025-paretoq`'s 90/10 rule) or models beyond 1.6B.
