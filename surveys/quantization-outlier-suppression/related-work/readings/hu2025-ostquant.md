**Source:** *OSTQuant: Refining Large Language Model Quantization with Orthogonal and Scaling Transformations for Better Distribution Fitting* — [PDF](https://arxiv.org/pdf/2501.13987) · [arXiv](https://arxiv.org/abs/2501.13987)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Ground joint orthogonal + scaling transformations with KL-Top distillation loss (fixing SpinQuant's wiki-CE overfitting), and check its static/NPU applicability (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Main paper §§4–5.1 + Tables 1–2 (`extract/hu2025-ostquant/html/2501.13987.md:185-900`).

### Layer 0 — Triage card

- **Provenance:** Hu, Cheng, Fang, Zhou, Cheng (CASIA / UCAS), Jan 2025, **ICLR 2025** (arXiv:2501.13987).
- **Delta over baseline:** Extends SpinQuant by pairing every learnable orthogonal matrix \(O\) (RiemannAdam on Stiefel manifold, initialized via **Weight Outlier Minimization Initialization (WOMI)** from weight-covariance eigenvectors \(Q_W H^\top\)) with a learnable diagonal scaling matrix \(\Lambda\) (`T = \Lambda O`) across both residual (`R_res, S_attn, S_ffn`) and intra-block (`R_ov, S_ov, S_qk, S_ffn-up/down`) pairs — all fused offline except online QuaRot Hadamards on post-RoPE Q/K and `down_proj`. Crucially introduces **KL-Top loss** (KL divergence over the full-precision model's top-\(k=1000\) logits instead of single-label cross-entropy), eliminating SpinQuant's WikiText-2 overfitting on zero-shot reasoning tasks!
- **Evidence ceiling & failure boundary:** `single-source` across LLaMA-1 (7B–30B), LLaMA-2 (7B/13B/70B), LLaMA-3 (8B/70B) at W4A16, W4A4KV16, W4A4KV4 (150 steps on 1,000 WikiText-2 samples). **Mobile-NPU / static-activation caveats:** (1) Uses **per-token asymmetric dynamic** activation quantization (§5 `:322`) — **NOT** static per-tensor; (2) Still keeps QuaRot's online Hadamard transforms on Q/K and `down_proj`; (3) On LLaMA-3-8B W4A4KV4 (`65.37%` 9-task Avg, `7.29` Wiki PPL), beats SpinQuant (`64.10%` / `7.35`) and closes LLaMA-3-70B W4A4KV4 sharply (`71.69% / 4.01` vs SpinQuant `66.31% / 6.24`), though FlatQuant (`sun2024-flatquant`) goes further with non-orthogonal Kronecker transforms.
- **Adopt-when trigger:** Two highly portable ingredients for **any** PTQ/QAT rotation or scale optimization (including static NPU pipelines): (1) **KL-Top distillation loss** (`top-k` teacher logits instead of hard CE on a small calibration set, preventing calibration-set overfitting while cutting vocab-KL memory); (2) **joint learnable diagonal scales \(\Lambda\) + orthogonal rotations \(O\)** folded offline into RMSNorm / adjacent projections.

### Claims and verified numbers

- **Why KL-Top beats cross-entropy on small calibration sets (§4.2, Table 1, `extract/hu2025-ostquant/html/2501.13987.md:245-285`):**
  - On 1,000 WikiText-2 calibration samples, optimizing standard CE ("Origin") artificially lowers WikiText-2 PPL (LLaMA-2-7B `5.38`, even *below* FP16 `5.47`!) while **hurting** ARC-Easy (`69.87`) and ARC-Challenge (`42.41`). Switching to **KL-Top (`k=1000`)** lifts ARC-Easy **`69.87 → 72.69`** (`+2.82 pp`) and ARC-Challenge **`42.41 → 44.62`** (`+2.21 pp`) at honest PPL `5.94`.
- **Dynamic W4A4KV4 & W4A4KV16 results (Table 2, `:326-805`, 9-task 0-shot Avg / WikiText-2 PPL):**
  - **LLaMA-3-8B (FP16 `68.09% / 6.14`):** W4A4KV4 QuaRot `61.38% / 8.18`, SpinQuant `64.10% / 7.35`, **OSTQuant `65.37% / 7.29`**.
  - **LLaMA-3-70B (FP16 `73.81% / 2.86`):** W4A4KV4 QuaRot `65.33% / 6.60`, SpinQuant `66.31% / 6.24`, **OSTQuant `71.69% / 4.01`** (`+5.38 pp` over SpinQuant!).
  - **LLaMA-2-7B (FP16 `65.21% / 5.47`):** W4A4KV4 SpinQuant `62.01% / 5.96`, **OSTQuant `63.18% / 5.91`**; W4A4KV16 **OSTQuant `63.90% / 5.60`** (vs SpinQuant `57.37% / 6.78`).

### What it means for our goals

- **Directly fixes the calibration-overfitting trap in QAT / static-scale optimization:** Whenever optimizing rotations, static activation scales, or lightweight QAT on a small calibration corpus (~1k samples), **replace hard CE loss with `KL-Top` (`k=256–1000`) against the FP16/BF16 model's own logits** (matching Gemma 3's 256-sampled-logit KD QAT recipe too!).
- **Not a standalone static-NPU solution:** Still uses per-token dynamic activation quantization and online Hadamards on Q/K and `down_proj`.

### What the paper does NOT show

- Does **not** evaluate static per-tensor activation quantization or mobile NPU execution without online Hadamards.
