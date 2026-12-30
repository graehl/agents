**Source:** *ParetoQ: Improving Scaling Laws in Extremely Low-bit LLM Quantization* — [PDF](https://arxiv.org/pdf/2502.02631) · [arXiv](https://arxiv.org/abs/2502.02631)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Ground the QAT budget-allocation rule (~90% FP pretrain + ~10% QAT) and bit-width-specific quantizer grid laws (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Main paper §§1–5.2 + Table 1 (`extract/liu2025-paretoq/html/2502.02631.md:11-360`, Figs. 1–8).

### Layer 0 — Triage card

- **Provenance:** Liu, Zhao, Huang, Chen, Zhang, Xiong, Tian, Blankevoort (Meta Reality Labs / AI), Feb 2025 (arXiv:2502.02631).
- **Delta over baseline:** Systematic 5-axis study \(\mathcal{L}(N, D, P, S_{\mathrm{train}}, \mathcal{F})\) across 8 models (`MobileLLM 125M–1.5B`, `LLaMA-3 1B/3B/8B`) and 5 weight precisions (`1, 1.58, 2, 3, 4`-bit). Establishes three clean empirical laws: (1) **90/10 FP→QAT budget split** beats training quantized from scratch at every bit-width (`1–4`-bit) — challenging BitNet-style ternary-from-scratch recipes (`3–4`-bit QAT saturates in ~10B tokens as *compensation* with 10–20% L1 weight shift; `1–2`-bit needs ~30B tokens as *reconstruction* with ~40% L1 weight shift); (2) **Learnable scales (LSQ / SEQ)** with proper gradient scaling beat stats-based scales across all bit-widths; (3) **Grid symmetry transition:** `3–4`-bit prefers LSQ (including zero), whereas `1.58–2`-bit strongly prefers symmetric zero-free **Stretched Elastic Quant (SEQ)** (e.g., `(-1.5, -0.5, 0.5, 1.5)`). On accuracy-vs-size and CPU accuracy-vs-speed, **2-bit QAT** beats 4-bit (e.g., 2-bit MobileLLM-1B beats 4-bit MobileLLM-600M by `+1.8` pts at smaller size) and is far more hardware-friendly than 1.58-bit ternary.
- **Evidence ceiling & failure boundary:** `single-source` (comprehensive Meta study across 8 models). **Important scope boundary:** ParetoQ is **weight-only QAT** (activations remain full precision, embeddings & output head unquantized, §5.1 `:222`)! It therefore answers *how to schedule QAT and choose weight grids/bit-widths*, **not** static activation quantization.
- **Adopt-when trigger:** Use the **90% FP pretraining + 10% QAT fine-tuning** rule (never QAT from scratch when full-precision pretraining is affordable!) and **LSQ learnable weight scales** for 3–4-bit QAT (SEQ for 2-bit).

### Claims and verified numbers

- **FP→QAT budget allocation (§2.1–2.2, Figs. 2–4, `extract/liu2025-paretoq/html/2502.02631.md:43-110`):**
  - On MobileLLM-125M at fixed 100B total tokens across `1.58, 2, 3, 4`-bit, accuracy peaks at **~90% full-precision pretraining + ~10% QAT** and drops sharply above 90% FP (insufficient QAT recovery) and below 90% (lower starting capability; 0% FP = QAT-from-scratch is strictly worse at every bit-width).
  - Fine-tuning saturates at **~10B tokens** for 3–4-bit (L1 weight change `10–20%`, "compensation") and **~30B tokens** for 1–2-bit (L1 weight change `~40%`, "reconstruction").
- **LLaMA-3-8B sub-4-bit weight QAT vs. PTQ/QAT baselines (Table 1, `:226-340`, 5-task Avg / WikiText-2 PPL):**
  - FP16 baseline: **`74.6%` / `6.15`**.
  - **2-bit per-channel:** RTN `35.7% / 1.2e6`, GPTQ `35.9% / 160`, SpinQuant `38.1% / 31.2`, LLM-QAT `54.3% / 29.5`, EfficientQAT (2.12b g128) `65.5% / 9.6`, AQLM (2.27b VQ) `70.2%`, **ParetoQ-2bit `71.2% / 8.0`** (`-3.4 pp` vs FP16!).
  - **1.58-bit ternary:** 1-bit Era `65.6% / 11.7`, **ParetoQ-1.58bit `69.0% / 8.6`** (cuts gap to FP16 by `37.8%` with `30%` of the tokens).
  - **1-bit binary:** BiLLM `39.3% / 38.5`, **ParetoQ-1bit `67.8% / 9.5`**.
- **Training recipe (§5.1, `:222`):** AdamW with **zero weight decay** (`wd = 0`), cosine decay to 0, `lr = 1e-5` for 3–4-bit (`40k` iters) and `2e-5` for 1–2-bit (`120k` iters), initialized from pretrained FP weights; embeddings and output head unquantized.

### What it means for our goals

- **Decisive recipe guidance for QAT scheduling:** Pretrain in full/mixed precision with an outlier-free architecture first, then run a **short ~10% QAT stage** (using LSQ learnable scales and zero weight decay) rather than paying QAT instability from step 0.
- **Weight-only scope reminder:** Because ParetoQ leaves activations unquantized, pair its QAT scheduling/LSQ weight recipe with static-activation calibration/QAT (e.g., `Quant.npu` / `SASQ` / KD-anchored QAT) when targeting INT8/INT4 activations on mobile NPUs.

### What the paper does NOT show

- Does **not** quantize activations (neither dynamic nor static) or embeddings/LM head.
- Does **not** compare cross-entropy QAT vs. KL-distillation QAT (`gemma2025-gemma3`, `hu2025-ostquant`).
