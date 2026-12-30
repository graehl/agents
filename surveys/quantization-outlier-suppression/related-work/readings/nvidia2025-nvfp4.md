**Source:** *Pretraining Large Language Models with NVFP4* — [PDF](https://arxiv.org/pdf/2509.25149) · [arXiv](https://arxiv.org/abs/2509.25149)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Ground what native 4-bit (NVFP4) pretraining requires to survive activation/gradient outliers at multi-trillion-token scale (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Main paper + Appendix A.1 (`extract/nvidia2025-nvfp4/nvidia2025-nvfp4.md:1-290`, Abstract, §§1–6, Tables 1–3, Figs. 1–6).

### Layer 0 — Triage card

- **Provenance:** NVIDIA (Abecassis, Agrusa, Micikevicius, Shoeybi, et al.), Sept 2025, arXiv:2509.25149; code: `NVIDIA/TransformerEngine#2177`.
- **Delta over baseline:** Demonstrates stable 12B-parameter (Nemotron-H hybrid Mamba-2 + Attention + `ReLU²` FFN) pretraining over **10T tokens** in Blackwell native **NVFP4** (E2M1, 1×16 microblocks with FP8-E4M3 block scales + FP32 tensor scale) using four required ingredients: (1) **Random Hadamard Transforms (`16×16`) on Wgrad inputs** to disperse block-level outliers, (2) **2D `16×16` weight block scaling** for Fprop/Dgrad chain-rule consistency, (3) **stochastic rounding on gradients** (RTN on weights/activations), and (4) **keeping ~15% sensitive linear layers (especially final 4–8 blocks) + attention/embed/head/norms in BF16/FP8**.
- **Evidence ceiling & failure boundary:** `single-source`, evaluated in **BF16** (not quantized inference!), on a hybrid Mamba-Transformer (`ReLU²`, NoPE, 6 attention layers out of 62). Matches FP8 baseline across benchmarks (MMLU-Pro `62.58%` vs `62.62%`, GSM8k `92.27%` vs `89.08%`, though Code trails slightly `56.67%` vs `59.52%`) with `<1%` relative loss gap during stable phase widening to `~1.5%` in decay (closable by BF16 cooldown). **Critical boundary:** Quantizing *all* linear layers (especially the final blocks) **diverges**; removing any of SR, RHT, or 2D scaling degrades convergence; MXFP4 (UE8M0, block-32) requires **36% more tokens** (`1.36T` vs `1T`) to match NVFP4 loss at 8B.
- **Adopt-when trigger:** Reference recipe when pretraining in native Blackwell NVFP4 for training-speedups; note it relies on **fine-grained dynamic microscaling (`1×16`)** and does **not** solve static per-tensor INT8 deployment on mobile NPUs.

### Claims and verified numbers

- **Format comparison (Table 1, §2, §5, `extract/nvidia2025-nvfp4/nvidia2025-nvfp4.md:45-92, 185-205`):**
  - NVFP4 (`E2M1`, `E4M3` scale, block `16` + FP32 tensor scale) vs MXFP4 (`E2M1`, `UE8M0` scale, block `32`): both offer `4×` GB200 / `6×` GB300 peak math over BF16 (`2×`/`3×` over FP8), but on 8B hybrid over 1T tokens, NVFP4 holds `~1.5%` relative loss error vs BF16 while MXFP4 sits at `~2.5%` and needs **36% more tokens** (`1.36T`) to match NVFP4 loss (Fig. 6).
- **12B / 10T-token NVFP4 vs. FP8 (Table 2, Figs. 2–3, `:95-140`):**
  - Evaluated in BF16: General `69.82` vs `68.99` (MMLU `76.57` vs `77.36`, MMLU-Pro `62.58` vs `62.62`), Math `86.88` vs `86.20` (GSM8k `92.27` vs `89.08`, MATH `81.48` vs `83.32`), Multilingual `80.24` vs `77.93`, Commonsense `76.75` vs `77.29`, Code `56.67` vs `59.52` (HumanEval+ `57.43` vs `59.93`, MBPP+ `55.91` vs `59.11`).
  - Switching NVFP4 → BF16 during final WSD decay closes the late `~1.5%` loss widening.
- **Four mandatory outlier/precision mitigations (§4, Fig. 4, `:142-182`):**
  1. **Selective BF16 layers (`~15%`):** Final 4–8 blocks (and first 2 blocks conservatively) MUST stay BF16 or training diverges due to late-layer outlier dynamic range; attention, embeddings, LM head, norms, and master weights stay BF16/FP32.
  2. **Random Hadamard Transform (`16×16`) on Wgrad only:** Disperses gradient/activation outliers across blocks (`d=16` beats `d=4` and matches `d=128`); shared random sign vector prevents Hadamard-aligned structured outliers over multi-trillion tokens. Omitted on weights/Fprop/Dgrad to avoid forward/backward quantization mismatch.
  3. **2D `16×16` weight scaling** (`1×16` on activations/gradients): Prevents chain-rule mismatch between \(W_{\text{fprop}}\) and \(W_{\text{bprop}}\).
  4. **Stochastic rounding on gradients only:** Eliminates directional bias in quantized gradients; harmful on forward tensors.

### What it means for our goals

- **Corroborates late-layer outlier concentration independently:** Even with `ReLU²` FFN and `1×16` microblocks, NVIDIA had to keep the **final 4–8 blocks in BF16** to prevent divergence — matching `xu2026-incoherent-feedback`'s finding that late layers near the LM head accumulate the worst activation dynamic range, and suggesting `HadaSmooth` could reduce the high-precision layer tax of NVFP4 pretraining too.
- **Separates training microscaling from mobile static-INT8:** Dynamic `1×16` NVFP4 training on Blackwell does not automatically produce a static-INT8-friendly checkpoint (evaluations were in BF16, and RHT was only applied on Wgrad).

### What the paper does NOT show

- No end-to-end wall-clock training speedup measurements (explicitly algorithmic focus, §1), no pure-Transformer 10T run (12B is 56/62 Mamba-2+FFN blocks with only 6 attention layers), and no quantized-inference evaluation of the resulting checkpoint.
