**Source:** *PrefixQuant: Eliminating Outliers by Prefixed Tokens for Large Language Models Quantization* — [PDF](https://arxiv.org/pdf/2410.05265) · [arXiv](https://arxiv.org/abs/2410.05265)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Ground PrefixQuant — the landmark method showing **per-tensor static** activation quantization can outperform per-token dynamic rotation baselines (QuaRot, SpinQuant, DuQuant) by isolating token-wise outliers offline (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Full paper + Appendices A–G (`extract/chen2024-prefixquant/chen2024-prefixquant.md:1-560`, Abstract, §§1–7, Tables 1–15, Figs. 1–7).

### Layer 0 — Triage card

- **Provenance:** Chen, Liu, Wang, Bin, Shao, Luo (HKU / Tongji / Shanghai AI Lab), Oct 2024 (arXiv:2410.05265); code: `ChenMnZ/PrefixQuant`.
- **Delta over baseline:** Combines (1) **training-free offline outlier-token isolation** (`0.2 min` for 8B, `1 min` for 70B — vs. CushionCache's `12h` search): detects the top-\(o\) high-frequency outlier tokens (e.g., `".\n[BOS]"` for LLaMA-2-7B, `"[BOS]"` for LLaMA-3-8B/Qwen-2-7B) and prefills them once in FP16 into a static reused KV-cache prefix, collapsing `down_proj` token max/median ratio from `461 → 2.4`; (2) QuaRot/SpinQuant Hadamard rotations (\(R_1, R_2\) folded offline; \(R_3, R_4\) online); and (3) **block-wise MSE fine-tuning** (`512 × 1024` tokens, jointly training weights + static activation scales/zero-points).
- **Evidence ceiling & failure boundary:** `single-source` across LLaMA-2 (7B/13B/70B), LLaMA-3 (8B/70B Base & Instruct), Mistral-7B-v0.3, Qwen-2-7B, including 8K long-context. **First method to beat dynamic per-token SpinQuant/DuQuant/QuaRot using static per-tensor activation ranges** (`PrefixQuant-O2`: static W8A8 LLaMA-3-8B `6.17` vs FP16 `6.14`; static W4A8KV4 `72.46%` vs FP16 `72.71%`; static W4A4KV4 `71.08%` vs dynamic SpinQuant `68.23%`). **Mobile NPU/TPU caveats:** (a) relies on **online Walsh-Hadamard transforms** on `down_proj` inputs (`R_4`) and post-RoPE Q/K (`R_3`), which must be supported or replaced on strict mobile TPU compilers; (b) prefixed FP16 KV cache applies cleanly to causal decoders, not unmodified bidirectional encoders; (c) block-wise fine-tuning modifies weights (needs `2.2h` on 1×A100 for 8B, though even `w/o FT` already beats QuaRot!).
- **Adopt-when trigger:** Top static-activation PTQ baseline for pretrained autoregressive LLMs (W8A8, W4A8, W4A4) whenever online WHT (or folded `R_1/R_2` + prefix isolation alone) is feasible on the target runtime.

### Claims and verified numbers

- **Why Hadamard rotation alone fails static per-tensor activation quant (§1, §4.1, Table 5, `extract/chen2024-prefixquant/chen2024-prefixquant.md:10-20, 95-115, 224-237`):**
  - 2 outlier tokens out of 2,048 cause **94.7%** of 4-bit activation quantization MSE in LLaMA-2-7B block 2 (Fig. 1).
  - Hadamard rotation spreads channel outliers within each token (`>1500 → ~15`), lowering `down_proj` `max(top-1/median)` only from `4161 → 461` — so under **static per-tensor** quantization on LLaMA-3-8B, `RTN + Hadamard + Grid Search + Static` STILL collapses to **W4A8KV4 PPL `29.07`** and **W4A4KV4 PPL `141.02`** (Table 5)!
  - **Adding offline prefixed outliers (no FT!)** cuts `down_proj` `max(top-1/median)` from **`461 → 2.4`**, `Q/K` lower-outlier `max(median/min-1)` from `>9 → <3.5`, and rescues static per-tensor LLaMA-3-8B immediately to **W4A8KV4 `6.90`** and **W4A4KV4 `7.93`** (`2.2h` blockwise FT further tightens to `6.62` and `7.41` vs FP16 `6.14`).
- **Static per-tensor W8A8 vs. CushionCache / QFeP (Appendix Table 13, `:494-508`):**
  - LLaMA-2-7B (FP16 `5.47`): CushionCache `5.87`, QFeP (dyn) `5.75`, **PrefixQuant-O2 (static) `5.48`** (`+0.01` PPL!).
  - LLaMA-2-13B (FP16 `4.88`): QFeP `6.00`, **PrefixQuant-O2 `4.89`** (`+0.01`!).
  - LLaMA-2-70B (FP16 `3.32`): QFeP `6.01`, **PrefixQuant-O2 `3.39`**.
  - LLaMA-3-8B (FP16 `6.14`): CushionCache `7.37`, **PrefixQuant-O2 `6.17`** (`+0.03`!).
- **Static per-tensor W4A8KV4 & W4A4KV4 vs. dynamic baselines (Tables 2–4, 14–15, `:160-220, 520-590`):**
  - **LLaMA-3-8B (FP16 `6.14` PPL / `72.71%` 5-task / `62.07%` MMLU):**
    - W4A8KV4: dynamic QuaRot `6.80 / 71.68%` (MMLU `38.37%` — note QuaRot MMLU collapse), dynamic SpinQuant MMLU `58.25%`, **static PrefixQuant-O2 `6.62 / 72.46%` (MMLU `59.20%`)**.
    - W4A4KV4: dynamic QuaRot `8.41 / 65.15%`, dynamic DuQuant `8.14 / 67.13%`, dynamic SpinQuant `7.36 / 68.23%` (MMLU `51.93%`), **static PrefixQuant-O2 `7.43 / 71.08%` (MMLU `54.65%`)** — `+2.85 pp` over dynamic SpinQuant! Even `PrefixQuant-O2 w/o FT` gets `68.37%`, beating SpinQuant!
  - **LLaMA-3-70B (FP16 `2.85` / `80.03%`):** W4A4KV4 dynamic QuaRot `68.39%`, dynamic DuQuant `74.89%`, dynamic SpinQuant `74.28%`, **static PrefixQuant-O2 `77.18%`** (`76.40%` w/o FT!).
  - **8192 long-context LLaMA-3-8B (Table 11, `:446-456`):** FP16 `5.54`, W4A8KV4 static PrefixQuant-O2 `6.04` (vs dynamic QuaRot `6.79`, DuQuant `6.19`); W4A4KV4 static `6.82` (vs dynamic QuaRot `8.41`, DuQuant `7.27`).
- **End-to-end GPU latency (W4A4 LLaMA-2-7B on RTX 3090, Table 6, `:245-254`):** Prefill (2048 tok) `489 ms → 178 ms` (`2.74×`); decode `43 → 93 tok/s` (`2.16×`), slightly faster than dynamic O1 (`183 ms`, `91 tok/s`).

### What it means for our goals

- **Decisive mechanistic proof for mobile TPU/NPU quantization:** Rotation (`QuaRot`/`SpinQuant`) solves *channel-wise* outliers, NOT *token-wise* massive activations — which is why static per-tensor activation quantization explodes (`PPL 141.02`) even after Hadamard rotation unless token-wise outliers are isolated!
- **For pretrained decoders:** Isolating the 1–4 sink tokens in a static FP16 KV prefix makes per-tensor static W8A8 virtually lossless (`+0.01–0.03` PPL!) and takes `<1` minute to discover.
- **For pretrained bidirectional encoders:** PrefixQuant's KV-cache trick cannot be pasted verbatim onto bidirectional encoder self-attention without checking if prepended sink tokens are respected, so **measuring whether encoder `wo`/`down_proj` outliers are token-localized (BOS/EOS/punctuation) vs. channel-localized across all tokens** is the exact fork between prefix/token isolation vs. static channel splitting / SVDQuant low-rank BF16 branch!

### What the paper does NOT show

- Does **not** ablate PrefixQuant-O2 *without* online Hadamard transforms (`R_3`, `R_4`) — important for mobile TPUs/NPUs where arbitrary online WHT ops may not fuse cleanly.
- Does **not** test encoder-decoder models or mobile NPU latency (only RTX 3090 CUDA).
