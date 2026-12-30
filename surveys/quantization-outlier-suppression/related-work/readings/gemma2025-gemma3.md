**Source:** *Gemma 3 Technical Report* — [PDF](https://arxiv.org/pdf/2503.19786) · [arXiv](https://arxiv.org/abs/2503.19786)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Ground Google's production from-scratch architecture choices (Peri-LN + QK-Norm replacing logit soft-capping) and lightweight KD-anchored QAT recipe (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Architecture, Pre-training & QAT sections (`extract/gemma2025-gemma3/html/2503.19786.md:40-200`, §2–§2.4, Tables 1–3).

### Layer 0 — Triage card

- **Provenance:** Gemma Team (Google DeepMind), Mar 2025 (arXiv:2503.19786).
- **Delta over baseline:** Production validation across `1B / 4B / 12B / 27B` (`2T–14T` tokens) of two key architectural choices bearing on activation stability and quantization: (1) **Both pre-norm and post-norm with RMSNorm (Peri-LN / Sandwich Norm)** around every attention and FFN sublayer; and (2) **QK-Norm** explicitly replacing Gemma 2's attention logit soft-capping (`§2 :45`), paired with 5:1 local-sliding-window:global attention. For quantization (`§2.3 :127-131`), releases official quantized checkpoints obtained via **short ~5,000-step KD-anchored QAT** using **probabilities from the non-quantized checkpoint** (same distillation mechanism as pretraining: 256 logits/token sampled proportional to teacher probability, renormalized) on a mixture matching pretraining and post-training distributions, targeting per-channel INT4, block-32 INT4, and switched FP8 (`SFP8`) with 8-bit KV cache.
- **Evidence ceiling & failure boundary:** `benchmark-reported` (production architecture & QAT release; the technical report `2503.19786` documents the exact recipe and memory footprints in Table 3, but **does not publish a controlled PTQ-vs-QAT accuracy ablation table** or activation-outlier metrics inside the paper itself). Also note that Gemma 3's QAT targets weight quantization (`int4`, `int4_blocks=32`, `SFP8`) + 8-bit KV cache for open engines like `llama.cpp`, rather than strict static per-tensor INT8 activations.
- **Adopt-when trigger:** Reference production template for **from-scratch normalization (`Peri-LN + QK-Norm`)** and **short (~5k-step) self-distillation KD-QAT** (matching the non-quantized checkpoint's top/sampled logit distribution on the train+post-train mix so QAT preserves capabilities without overfitting a tiny calibration corpus).

### Claims and verified numbers

- **Production architecture for bounded activations & logits (§2, `extract/gemma2025-gemma3/html/2503.19786.md:43-58`):**
  - Uses GQA with **both pre-norm and post-norm RMSNorm** (matching `kim2025-peri-ln`'s linear-variance residual geometry).
  - **Replaces Gemma 2's attention logit soft-capping with QK-Norm** (citing Dehghani et al. 2023, Wortsman et al. 2023, Chameleon 2024).
  - Interleaves 5 local sliding-window attention layers per 1 global layer (10k RoPE base on local, 1M on global; 128K context for 4B–27B, 32K for 1B).
- **Short KD-anchored QAT recipe (§2.2–2.3, Table 3, `:123-195`):**
  - Fine-tunes each raw checkpoint for **~5,000 steps** using QAT (`Jacob et al. 2018`).
  - **Loss target:** probabilities from the non-quantized checkpoint (self-distillation; pretraining KD uses 256 sampled teacher logits per token, renormalized), on data adapted to match pretraining and post-training distributions.
  - **Target formats & memory footprints (Table 3, weights / +32K INT8-KV):**
    - `1B`: BF16 `2.0 / 2.9 GB` → `Int4` `0.5 / 1.4 GB`, `Int4_b32` `0.7 / 1.6 GB`, `SFP8` `1.0 / 1.9 GB`.
    - `4B`: BF16 `8.0 / 12.7 GB` → `Int4` `2.6 / 7.3 GB`, `Int4_b32` `2.9 / 7.6 GB`, `SFP8` `4.4 / 9.1 GB`.
    - `27B`: BF16 `54.0 / 72.7 GB` → `Int4` `14.1 / 32.8 GB`, `Int4_b32` `15.3 / 34.0 GB`, `SFP8` `27.4 / 46.1 GB`.

### What it means for our goals

- **Production corroboration of our two main pillars:** (1) On the **from-scratch** side, Gemma 3 independently validates **Peri-LN + QK-Norm** at 1B–27B / 14T-token scale; (2) on the **pretrained QAT** side, Gemma 3 confirms that **only ~5,000 steps of KD-anchored QAT** (distilling from the non-quantized checkpoint's logit distribution on a matched data mix, never hard CE on a tiny calibration set) suffices to adapt a pretrained model cleanly to quantization.

### What the paper does NOT show

- Does **not** publish controlled QK-Norm vs. soft-capping or PTQ vs. QAT accuracy tables inside arXiv:2503.19786.
- Does **not** address static per-tensor activation quantization (targets weight INT4/SFP8 + 8-bit KV cache).
