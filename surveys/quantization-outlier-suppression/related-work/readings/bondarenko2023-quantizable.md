**Source:** *Quantizable Transformers: Removing Outliers by Helping Attention Heads Do Nothing* — [PDF](https://arxiv.org/pdf/2306.12929) · [arXiv](https://arxiv.org/abs/2306.12929)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Ground attention-side from-scratch outlier suppression (clipped softmax and early gated attention) under static per-tensor INT8 PTQ (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Full main paper (`extract/bondarenko2023-quantizable/html/2306.12929.md:1-790`, Abstract, §§1–7, Tables 1–3, Figs. 1–8).

### Layer 0 — Triage card

- **Provenance:** Bondarenko, Nagel, Blankevoort (Qualcomm AI Research), NeurIPS 2023, arXiv:2306.12929; code: `qualcomm-ai-research/outlier-free-transformers`.
- **Delta over baseline:** Replaces vanilla softmax attention during from-scratch pretraining with either (a) **clipped softmax** \(\operatorname{clip}((\zeta-\gamma)\operatorname{softmax}(x)+\gamma, 0, 1)\) with \(\gamma < 0, \zeta = 1\) so exact attention zeros occur at finite logits, or (b) **per-head post-SDPA gated attention** \(\sigma(G_i(x_{i,t,:})) \odot \operatorname{SDPA}_i(x)\) (`~d_model` extra params/layer, `<0.009%` on BERT-base).
- **Evidence ceiling & failure boundary:** `single-source` on BERT-base (109M), OPT-125M/350M/1.3B, ViT-S/16 (22M) under **static per-tensor** W8A8 PTQ. **Clipped softmax fails catastrophically on causal OPT-125M** (kurtosis `1778 → 19728`, W8A8 PPL `21.18 → 37.20`), and even gated attention still leaves a non-trivial static-W8A8 gap at OPT-1.3B (`12.21 → 29.95` vs. vanilla `989.6`).
- **Adopt-when trigger:** Historical/mechanistic baseline for encoder/decoder no-op gating; prefer modern full-input `G1` gated attention (`qiu2025-gated-attention`) or learned sink/KV-bias + optimizer/norm controls over clipped softmax on causal LMs.

### Claims and verified numbers

- **Root cause diagnosis (§3, `extract/bondarenko2023-quantizable/html/2306.12929.md:94-157`):** In BERT-base MNLI layers 10–11, `>97%` of FFN-output outliers (`>6σ`) align with delimiter tokens (`[SEP]`, `.`, `,`) and a few fixed channels (e.g., dim 180 → head 3). Because softmax cannot output exact zeros without infinite logit range and LayerNorm re-scales hidden states, previous-layer FFN outputs grow extreme outliers to drive no-op attention onto low-value delimiter tokens.
- **Clipped softmax ablation on BERT-base (Table 1, `extract/bondarenko2023-quantizable/html/2306.12929.md:295-374`):** Only lower stretch \(\gamma < 0\) (enabling exact zeros) matters; \(\zeta > 1\) alone fails (`W8A8 ppl 1469` at \(\zeta=1.03\)). Setting \(\gamma = -0.03, \zeta = 1\) cuts max \(\|x\|_\infty\) `735 → 20`, avg kurtosis `3076 → 80`, FP16 PPL `4.49 → 4.41`, static W8A8 PPL `1294 → 4.55`. Scaling rule across sequence length \(T\) (BERT-6L, Fig. 6, `:376-402`): \(\gamma = -\alpha/T\) with \(\alpha \in [2,4]\).
- **Main static per-tensor W8A8 PTQ results (Table 2, `extract/bondarenko2023-quantizable/html/2306.12929.md:429-515`):** Symmetric weights, asymmetric **static** activation ranges, all layers quantized except final LM head:
  - **BERT-base (109M, MLM PPL):** Vanilla FP16 `4.49` → W8A8 `1294±1046` (max `735`, kurt `3076`); Clipped softmax FP16 `4.39` → W8A8 `4.52±0.01` (max `21.5`, kurt `80`); Gated attn FP16 `4.45` → W8A8 `4.65±0.04` (max `39.2`, kurt `201`).
  - **OPT-125M (CLM PPL):** Vanilla FP16 `15.84` → W8A8 `21.18±1.89` (max `340`, kurt `1778`); **Clipped softmax FAILS** — FP16 `16.29` → W8A8 `37.20±2.40` (kurt `19728±7480`); Gated attn FP16 `15.55` → W8A8 `16.02±0.07` (max `8.7`, kurt `18.9`).
  - **ViT-S/16 (22M, ImageNet top-1):** Vanilla FP32 `80.75%` → W8A8 `69.24±6.93%` (kurt `1018`); Clipped softmax `80.89%` → `79.77%` (kurt `22.9`); Gated attn `81.01%` → `79.82%` (kurt `19.9`).
- **Larger OPT models with gated attention (Table 3, `extract/bondarenko2023-quantizable/html/2306.12929.md:525-565`):**
  - **OPT-350M:** Vanilla FP16 `13.19` → W8A8 `37.52±3.84` (kurt `2689`); Gated FP16 `13.01` → W8A8 `14.42±0.06` (kurt `261`).
  - **OPT-1.3B:** Vanilla FP16 `12.13` → W8A8 `989.6±175` (kurt `2756`); Gated FP16 `12.21` → W8A8 `29.95±0.42` (kurt `444`).
- **Gate bias initialization sensitivity (§5.3, Fig. 7, `:404-427`):** Too open (\(\pi_{\text{init}} \to 1\)) reverts to vanilla outliers; too closed hurts FP16. Safe \(\pi_{\text{init}}\) range: `[0.25, 0.9]` for BERT, `[0.1, 0.5]` for ViT.

### What it means for our goals

- Directly tests **static per-tensor W8A8 PTQ** (matching mobile NPU/TPU constraints) and proves that giving attention heads a learned no-op gate sharply reduces FFN-output outliers in both bidirectional encoders (BERT, ViT) and causal decoders (OPT).
- **Important warning:** Gating alone did **not** completely eliminate static-W8A8 degradation at 1.3B (`12.21 → 29.95` PPL, kurtosis still `444`), foreshadowing that non-attention sources (AdamW privileged basis, RMSNorm gain, LM-head feedback) also drive outliers at scale.
- **Clipped softmax is unsafe for causal LMs** (and sequence-length sensitive via \(\gamma = -\alpha/T\)); prefer gated attention (`G1`).

### What the paper does NOT show

- No models above 1.3B, no modern SwiGLU/RoPE/RMSNorm architectures (uses older LayerNorm/ReLU/GELU OPT/BERT), no 4-bit static activation tests in the main text, and no explanation for why clipped softmax explodes kurtosis on OPT-125M.
- Does not isolate attention-side gating from optimizer (AdamW) or normalization-side outlier causes.
