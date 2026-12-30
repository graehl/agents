# Attention Sinks & Massive Activation Origins

> **Grounding:** Grounded (fetch+read of primary full-text extracts).  
> **Primary sources:** [Bondarenko et al. (2023)](https://arxiv.org/html/2306.12929) ([PDF](https://arxiv.org/pdf/2306.12929)) · [Sun et al. (2024)](https://arxiv.org/html/2402.17762) ([PDF](https://arxiv.org/pdf/2402.17762)) · [Gu et al. (2025)](https://arxiv.org/html/2410.10781) ([PDF](https://arxiv.org/pdf/2410.10781)) · Cross-link: [`qiu2025-gated-attention`](../../frontier-llm-techniques/concepts/gated-attention.md) ([HTML](https://arxiv.org/html/2505.06708))

## Layer 0 — Triage & Mechanism

Two **distinct** activation outlier phenomena coexist in Transformers and must be separated before designing either a pretraining prior or a static-INT8 PTQ fix (`sun2024-massive-activations` §2.3):

1. **Massive activations (token-localized spikes):** Scalar activations `>100` and `~1,000–10,000×` the layer median, appearing in **2–4 fixed hidden channels** on **extremely few low-semantic tokens** (BOS/starting token, first `.`/`\n`, or weak words like `"and"`/`"of"`, or background patches in ViTs). They emerge abruptly in 1–2 early layers, remain nearly constant through the middle trunk, have near-zero variance across inputs, and have **zero channel overlap** with Dettmers' outlier features in LLaMA2-7B/13B.
2. **Persistent outlier features (channel-wise outliers):** Hidden channels with elevated magnitude (`>6.0`) across **most tokens** of every sequence (Dettmers et al., 2022; `he2024-outlier-features`), driven primarily by optimizer/norm geometry (diagonal AdamW preconditioning, RMSNorm per-channel gains, and LM-head feedback).

**Why massive activations & attention sinks form:** Standard softmax attention forces \(\sum_j A_{i,j} = 1\) with \(A_{i,j} > 0\). When an attention head needs a **no-op** (not updating the residual stream for a token), it must dump probability mass onto a common, always-visible, low-semantic token whose value vector \(\mathbf{v}_1\) has small \(\ell_2\)-norm (`bondarenko2023-quantizable` §3; `gu2024-attention-sink` §3.1). Because LayerNorm rescales hidden states before QKV projection, the preceding FFN/residual stream grows extreme spikes on the sink token so that post-LN \(\mathbf{k}_1\) aligns tightly in cosine angle with all queries (`gu2024-attention-sink` §3.1), injecting an implicit constant attention bias (`sun2024-massive-activations` §4.2).

## Architectural Escape Hatches (From Scratch)

| Mechanism | Formula / Delta | Eliminates sinks? | Eliminates massive acts? | Quality vs. standard softmax | Evidence grade & regime |
|---|---|---|---|---|---|
| **Post-SDPA `G1` sigmoid gate** (`qiu2025-gated-attention`, `bondarenko2023-quantizable`) | \(Y' = Y \odot \sigma(XW_\theta)\) before \(W_O\) (headwise `+0.01%` or elementwise) | Yes (`46.7% → 4.8–7.3%`) | Yes (`M-Act 1053 → 94–98`) | **Improves** PPL, MMLU, GSM8k, LR stability, YaRN | `single-source` (15A2B MoE / 400B; 1.7B dense / 3.5T); corroborated on BERT/OPT/ViT static W8A8 |
| **Explicit per-head K-only / KV bias (or learned sink logit)** (`sun2024-massive-activations`, `gu2024-attention-sink`, `gpt-oss`) | Append learnable \(\mathbf{k}^*\) with \(\mathbf{v}^*=\mathbf{0}\) (or scalar sink logit \(s_h\) in softmax denom, generalizing `softmax1`) | Moves sink off token 1 (`18.18% → 0.00%`) | **Yes** (no massive acts in token stream) | **Matches** baseline val loss (`3.72` vs `3.73`) | `single-source` controlled ablations (60M LLaMA2 / GPT-2); production-used in `gpt-oss-20b/120b` (`arXiv:2508.10925`) |
| **Learnable sink prefix token (`x*`)** (StreamingLLM) | Prepend fixed learnable token embedding | Moves sink to `x*` (`0.00%` on token 1) | **No** — massive activations still live in `x*` | Matches (`3.72` vs `3.73`) | `single-source` (`gu2024-attention-sink` Fig. 7) — **bad for static-INT8** unless `x*` is isolated |
| **Clipped softmax** (`bondarenko2023-quantizable`) | \(\operatorname{clip}((1-\gamma)\operatorname{softmax}(x)+\gamma, 0, 1)\), \(\gamma = -\alpha/T < 0\) | Yes on BERT/ViT | Yes on BERT/ViT; **FAILS on causal OPT** | **Hurts OPT-125M** (`15.84 → 16.29` FP16; kurtosis `1778 → 19728`; W8A8 `21.18 → 37.20`) | `single-source` (`bondarenko2023-quantizable` Table 2) — avoid on causal LMs |
| **Unnormalized sigmoid attention** (`gu2024-attention-sink`) | Replace softmax with \(\sigma(QK^\top/\sqrt{d_h})\), no row sum normalization | Yes (`45.1% → 2.46%*` at 1B) | Yes | Slight regression at 1B (`3.10` vs `3.07` val loss) | `single-source` (`gu2024-attention-sink` §7.4) |

## Key Invariants & Negative Findings

- **Post-LN, positional encodings (RoPE/ALiBi/NoPE/Abs/Rel), FFN variants, and value-only biases (`+ v*`) do NOT prevent massive activations or sinks** (`gu2024-attention-sink` §§7.1–7.3). In Post-LN models, massive activations simply move immediately before the Post-LN block (`gu2024-attention-sink` Fig. 7 Left).
- **Attention-side fixes alone do not solve all static-INT8 outliers at scale:** Even with `bondarenko2023-quantizable`'s gated attention, static per-tensor W8A8 OPT-1.3B still degraded from `12.21 → 29.95` PPL (avg kurtosis `444`), and `qiu2025-gated-attention`'s `G1` left `M-Act = 94` (down from `1053`). Eliminating the *second* outlier source (persistent channel outliers and late-layer residual spikes) requires pairing attention-side no-op relief with **norm + optimizer + head-boundary controls** (see [`from-scratch-outlier-suppression.md`](from-scratch-outlier-suppression.md) and [`optimizer-effects-on-quantization.md`](optimizer-effects-on-quantization.md)).
- **Post-hoc retrofitting fails cheaply:** Instruction tuning leaves pretrained sinks untouched (`99.02% → 98.85%` in LLaMA3-8B, `gu2024-attention-sink` Table 1), and naive CPT grafting of `G1` stays trapped in the pretrained sink basin ([`gated-attention.md`](../../frontier-llm-techniques/concepts/gated-attention.md)).
- **Why massive activations break static-INT8 PTQ yet are trivially exploitable:** Zeroing 4 massive activations destroys LLaMA2-7B (`PPL inf`), but replacing them with their **constant empirical mean** gives zero degradation (`5.47 → 5.47`, `sun2024-massive-activations` Table 3). This directly motivates offline prefix-token isolation (`PrefixQuant`, `CushionCache`) and static constant-bias/BF16-channel splitting on pretrained models.

## Per-Paper Readings

- [`bondarenko2023-quantizable`](../related-work/readings/bondarenko2023-quantizable.md) — No-op diagnosis, clipped softmax (works on BERT/ViT, fails on causal OPT), and per-head gated attention under static W8A8 PTQ.
- [`sun2024-massive-activations`](../related-work/readings/sun2024-massive-activations.md) — Massive activations vs. outlier features (zero overlap), mean-replacement invariance, explicit per-head KV biases, ViT registers as constant biases.
- [`gu2024-attention-sink`](../related-work/readings/gu2024-attention-sink.md) — Controlled emergence study (LR, data, weight decay amplification, Post-LN/PE invariance, key-only bias `v*=0`, unnormalized sigmoid at 1B).
- Cross-linked: [`qiu2025-gated-attention`](../../frontier-llm-techniques/related-work/readings/qiu2025-gated-attention.md) — Modern `G1` post-SDPA sigmoid gate at 15A2B MoE / 3.5T dense scale.
