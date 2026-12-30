**Source:** *SASQ: Static Activation Scaling for Quantization-Aware Training in Large Language Models* — [PDF](https://arxiv.org/pdf/2512.14481) · [arXiv](https://arxiv.org/abs/2512.14481)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Evaluate frozen-weight QAT optimizing only static activation scales, and verify whether its "beats FP16" headline holds on zero-shot and autoregressive generation (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Full paper (`extract/mao2025-sasq/html/2512.14481.md:1-790`, §§1–6, Tables 1–3, Figs. 1–4).

### Layer 0 — Triage card

- **Provenance:** Mao, Chen, Kang (USTC), Dec 2025 (arXiv:2512.14481).
- **Delta over baseline:** Freezes all pretrained weights and applies end-to-end STE QAT **exclusively to static per-channel symmetric activation scaling factors** \(S_x\) (`6 epochs` on WikiText-103, `AdamW lr=2e-4`, initialized from Pile PTQ averages; ~15h on 2×A800 for 13B). Ablation (Table 3) proves the gain comes from **learned clamping/truncation of outliers** (`w/o clamp` reverts to FP16 PPL; `FP weights` with only learned activation clamping matches full W8A8 SASQ).
- **Evidence ceiling & failure boundary:** `provisional` (single-source Dec 2025 preprint; W8A8 on LLaMA-1/2/3 and Qwen-2.5). **Three critical caveats uncovered by primary-source reading (contradicting a superficial read of the abstract):** (1) **Calibration-domain CE overfitting:** While WikiText-2 PPL drops *below* FP16 (`5.473 → 5.214` on LLaMA-2-7B; `6.140 → 6.124` on LLaMA-3-8B), **6-task zero-shot QA accuracy drops `1.0–2.7 pp` across all models** (LLaMA-2-7B `72.18% → 70.62%`, LLaMA-3-8B `75.50% → 74.48%`, Qwen-2.5-7B `75.74% → 73.05%`), mirroring the exact WikiText-CE overfitting `hu2025-ostquant` Table 1 exposed; (2) **Uses per-channel (not per-tensor) static activation scales**, which require block-wise accumulation or RMSNorm folding (unlike per-tensor static scales); (3) **Pure static SASQ collapses completely on autoregressive generation (`MATH-500 3.0%` vs FP16 `81.2%`; `AIME2024 0%` vs `26.6%`, Table 2)**, forcing §4.4 to switch to **dynamic per-token quantization during decode ("Phased Quantization")**!
- **Adopt-when trigger:** Take the narrow validated insight — **end-to-end gradient tuning of static activation scales with frozen weights** is a cheap, safe way to learn optimal outlier clamping thresholds — **but replace WikiText hard-CE loss with KL-Top distillation (`hu2025-ostquant`, `gemma2025-gemma3`) and do NOT trust static-scale-only tuning alone for long autoregressive decoding without prefix isolation or selective high-bit `down_proj`**.

### Claims and verified numbers

- **W8A8 perplexity vs. zero-shot QA discrepancy (Table 1, `extract/mao2025-sasq/html/2512.14481.md:190-611`):**
  - **LLaMA-2-7B:** FP16 Wiki2 `5.473` / 6-task Avg `72.18%`; SmoothQuant-Static collapses (`Wiki2 448.524`); SmoothQuant-Dynamic `5.510 / 71.79%`; **SASQ (per-channel static)** `5.214 / 70.62%` (`-1.56 pp` QA despite `-4.7%` Wiki2 PPL!).
  - **LLaMA-2-13B:** FP16 `4.884 / 74.94%`; QuaRot `4.90 / 74.86%`; SASQ `4.645 / 73.37%` (`-1.57 pp` QA).
  - **LLaMA-3-8B:** FP16 `6.140 / 75.50%`; SMQ-Dyn `6.243 / 75.00%`; SASQ `6.124 / 74.48%` (`-1.02 pp` QA).
  - **Qwen-2.5-7B:** FP16 `6.850 / 75.74%`; SMQ-Dyn `6.994 / 73.61%`; SASQ `6.526 / 73.05%` (`-2.69 pp` QA).
- **Autoregressive generation collapse under pure static vs. Phased Quantization (Table 2, §4.4, `:154-166, 622-692`):**
  - **DeepSeek-R1-Distill-Qwen-1.5B:** FP16 MATH-500 `81.2%`, AIME2024 `26.6%`. **Pure Static (best of SMQ-static & SASQ-static): `3.0%` / `0%`!** Phased SASQ (per-channel static prefill + **dynamic per-token decode**): `64.8%` (`79.8%` retention) / `23.3%` (`87.5%` retention).
  - **Qwen2.5-MATH-1.5B:** FP16 `58.6% / 6.67%`; Pure Static **`1.4% / 0%`**; Phased SASQ `44.0% / 6.67%`.
- **Mechanism ablation: clamping drives the effect (Table 3, `:709-785`):**
  - LLaMA-2-7B (FP16 `5.473` Wiki2 / `27.780` PTB3 / `6.783` Wiki103): Full SASQ `5.214 / 12.581 / 5.492`; `w/o round` `5.241 / 13.051 / 5.581`; **`FP weights` (only clamped activations) `5.214 / 12.633 / 5.493`**; **`w/o clamp` reverts to FP16 `5.467 / 26.060 / 6.747`**.

### What it means for our goals

- **Valuable cautionary result for static-INT8 QAT:** Freezing weights and learning static activation scales via global STE works mechanically because clamping truncates harmful outliers, **but** (a) optimizing hard CE on a narrow corpus overfits PPL while costing 1–2.7 pp on zero-shot tasks (use KL-distillation instead), and (b) pure static scales alone still fail open-ended autoregressive decoding unless combined with outlier-removing transforms or selective high-bit handling (`Quant.npu`, `PrefixQuant`).

### What the paper does NOT show

- Does **not** test per-tensor static quantization (uses per-channel static in prefill + per-token dynamic in decode), nor KL-distillation loss, nor real hardware NPU/GPU latency benchmarks.
