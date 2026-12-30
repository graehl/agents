**Source:** *QuaRot: Outlier-Free 4-Bit Inference in Rotated LLMs* — [PDF](https://arxiv.org/pdf/2404.00456) · [arXiv](https://arxiv.org/abs/2404.00456)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Ground the canonical Hadamard-rotation PTQ method (computational invariance + offline/online WHTs) and establish its exact static-activation / mobile-NPU boundaries (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Main paper §§3–5 + Tables 1–2 (`extract/ashkboos2024-quarot/html/2404.00456.md:90-535`).

### Layer 0 — Triage card

- **Provenance:** Ashkboos, Mohtashami, Croci, Li, Jaggi, Alistarh, Hoefler, Hensman (ETH Zurich / IST Austria / EPFL / Microsoft Research), Apr 2024, NeurIPS 2024 (arXiv:2404.00456).
- **Delta over baseline:** Uses **computational invariance** of RMSNorm (\(\mathrm{RMSNorm}(X) = \mathrm{RMSNorm}(X Q^\top) Q\) after folding RMSNorm scales \(\alpha\) into adjacent weights) to fuse a global randomized Hadamard rotation \(Q\) offline across the entire residual stream (zero runtime cost), plus three intra-block transforms: head-wise \(H_{d_h}\) folded into \(W_v, W_{\mathrm{out}}\), an **online** cross-head Hadamard before \(W_{\mathrm{out}}\), an **online** Hadamard before FFN `down_proj` (`W_down`), and **online** post-RoPE head-wise Hadamard on Q/K for 4-bit KV cache. Uses **per-token dynamic** symmetric activation quantization (clip `0.9`), group-128 asymmetric KV cache (clip `0.95`), and GPTQ per-channel weights.
- **Evidence ceiling & failure boundary:** `replicated` widely across LLaMA-2/3, Qwen, Mistral as the standard dynamic-activation rotation baseline. **Critical mobile-NPU / static-activation failures (independently confirmed in `chen2024-prefixquant`, `wang2025-mergequant`, `zhang2026-quantnpu`):** (1) **Per-token dynamic activations ONLY** — fails catastrophically under static per-tensor activation ranges because Hadamard mixes channels *within* each token and leaves token-wise massive activations intact (`down_proj` max/median still `461×`; LLaMA-3-8B static W4A4KV4 PPL `141.02` in `chen2024-prefixquant` Table 5, static W4A4 `18.23` in `wang2025-mergequant` Table 4, static W4A4 `481.82` on LLaMA-3.2-3B-it in `zhang2026-quantnpu` Table 1); (2) **Online FP16 Walsh–Hadamard ops** (`down_proj`, `o_proj`, post-RoPE Q/K) incur ~2× overhead or lack native kernels on strict mobile NPUs (`zhang2026-quantnpu`); (3) **High seed variance** (up to 6–13 pts across random orthogonal/Hadamard draws, `liu2024-spinquant`) and **poor LLaMA-3-70B RTN** (`55.44` PPL, `35.36%` QA in `sun2024-flatquant` Tables 1–2).
- **Adopt-when trigger:** Offline residual rotation \(Q\) (`R_1`) and head-wise \(V/O\) rotation (`R_2`) are **free offline primitives** to fold into any RMSNorm Transformer; never adopt full QuaRot verbatim for **static per-tensor** mobile NPU/TPU deployment without replacing or pairing its online/dynamic pieces (see PrefixQuant, Quant.npu).

### Claims and verified numbers

- **Four rotation placements (§4 Stages 1a–1d, `extract/ashkboos2024-quarot/html/2404.00456.md:108-220`):**
  - *Stage 1a (offline, free):* Fold RMSNorm scales \(\mathrm{diag}(\alpha)\) into input weights (`W_q/k/v`, `W_up/gate`), multiply left by \(Q^\top\) and output weights (`W_out`, `W_down`) on right by \(Q\). Residual stream stays rotated as \(XQ\).
  - *Stage 1b (online):* Insert online FP16 fast WHT before `W_down` (`down_proj`), folding \(H\) into \(W_{\mathrm{down}} \leftarrow H W_{\mathrm{down}} Q\).
  - *Stage 1c (half-offline, half-online):* Fold head-wise \(I \otimes H_{d_h}\) into \(W_v, W_{\mathrm{out}}\); insert online cross-head \(H_{n_h} \otimes I\) before `W_out`.
  - *Stage 1d (online):* Apply online post-RoPE head-wise \(H_{d_h}\) to Q and K so attention scores are invariant and K cache can be quantized to 4-bit.
- **Dynamic per-token W4A4KV4 accuracy on LLaMA-2 (Tables 1–2, `:248-413`):**
  - **WikiText-2 PPL (GPTQ):** LLaMA-2-7B `5.47 → 6.10` (`5.93` with 128G, vs SmoothQuant `83.12`, OmniQuant `14.26`, QUIK-4B `8.87`); 13B `4.88 → 5.40`; 70B `3.32 → 3.79` (`3.61` 128G).
  - **6-task Zero-shot Avg (W4A4KV4 GPTQ):** 7B `69.82% → 65.64%` (`-4.18 pp`); 13B `72.59% → 69.79%` (`-2.80 pp`); 70B `77.07% → 75.98%` (`-1.09 pp`).
- **RTX 3090 single-block CUDA/CUTLASS speedups (§5.2, `:414-432`):** Prefill (2048 tok) `1.97×–2.16×` on 7B and up to `3.33×` on 70B vs. FP16.

### What it means for our goals

- **Separating the reusable half from the non-portable half:** QuaRot's **offline** residual + head-wise rotations (`R_1, R_2`) require zero runtime ops and are reused by SpinQuant and Quant.npu; its **online** transforms (`R_3, R_4`) and **dynamic per-token** scaling are the exact assumptions that break on static mobile TPUs/NPUs.

### What the paper does NOT show

- Does **not** evaluate static per-tensor activation quantization or mobile NPU/TPU execution.
- Does **not** handle token-wise massive activations (confirmed in `chen2024-prefixquant` and `sun2024-flatquant`).
