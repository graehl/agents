# Weight Invariants & Parameter-Direction Lineage

> **Grounding:** Grounded (fetch+read of full-text extracts). Covers algebraic weight-space invariants and raw parameter-direction fingerprinting for base-model lineage detection.

## Overview

Weight-invariant fingerprinting exploits an empirical property of converged large language models: once pretraining converges, the global direction of the flattened parameter vector moves very little under standard post-training (SFT, LoRA, RLHF, multimodal attachment, moderate continued pretraining), whereas independently initialized models remain nearly orthogonal in weight space. Because raw parameter cosine similarity (PCS) is trivially broken by functionality-preserving weight rearrangements (neuron permutations and head-space invertible linear transforms), invariant-term methods contract adjacent Transformer weight matrices—and optionally input embeddings—into bilinear products where those gauge transformations algebraically cancel.

## zeng2024-huref

- **Primary source:** *HuRef: HUman-REadable Fingerprint for Large Language Models* (Zeng et al., NeurIPS 2024) — [arXiv HTML](https://arxiv.org/html/2312.04828) · [PDF](https://arxiv.org/pdf/2312.04828)
- **Reading note:** [zeng2024-huref.md](../related-work/readings/zeng2024-huref.md)

### Mechanism

HuRef extracts three bilinear invariant matrices from each of the last $r = 2$ Transformer layers (forming a 6-channel $K \times K \times 6$ tensor with $K = 4096$):

$$M_a = \hat{X} W_Q W_K^\top \hat{X}^\top, \quad M_b = \hat{X} W_V W_O \hat{X}^\top, \quad M_f = \hat{X} W_1 W_2 \hat{X}^\top$$

where $\hat{X} \in \mathbb{R}^{K \times d}$ holds the embedding rows of the $K$ least-frequent non-zero-count tokens on a fixed verifying corpus. Selecting rare non-zero tokens discards newly appended vocabulary tokens and minimizes fine-tuning drift while standardizing tensor dimensions across models of different hidden sizes. Lineage is scored either quantitatively via **Invariant Terms' Cosine Similarity (ICS)** or visually by passing the tensor through a synthetically trained CNN encoder + StyleGAN2 (AFHQ dog) generator, paired with a conceptual Zero-Knowledge Proof (ZKP) commitment protocol for private/black-box verification.

### Graded Effectiveness Claims

- **Shared-base identification under standard post-training (SFT, LoRA/QLoRA, RLHF, multimodal attachment, moderate continued pretraining):** **reproduced** (core shared-base ICS > 0.99 confirmed independently by `chen2026-spectral-lineage` Table 2 / Table A3 on 20 shared-base pairs including Qwen2.5, Qwen3, LLaMA-3.1, and RL/SFT variants).
  - *Original claim (`zeng2024-huref`):* **100%** top-1 base-model accuracy across 51 offspring from 18 base models (7B–180B); mean ICS **99.56%** across 7 base models × 2 descendants and **94.14%** across 13 `LLaMA-7B` descendants (lowest: `BiLLa` at **82.56%**, `Chinese-Alpaca` at **91.35%**), vs. **0.38%** mean ICS across 28 independently trained LLMs (and **2.08%–2.40%** across 4 `GPT-NeoX-350M` runs differing only by random seed). Outperforms black-box `Trap` (**11.94%** avg FSR) and white-box `IF_adapter` (**5.38% / 84.62%** avg FSR) on `LLaMA-7B` offspring (non-equivalent metric mapping noted in Appendix L). Human matching of generated dog images achieves **94.74%** (72 participants, 51 questions).
- **Same-series cross-scale / mismatched-depth lineage:** **failed-replication / inapplicable** (independently confirmed `NA` on all 10 same-series cross-scale pairs in `chen2026-spectral-lineage` Table A2; in `zeng2024-huref` Table 7, cross-scale pairs show inconsistent ICS—e.g., `OPT-6.7B` vs `OPT-30B` = **46.29%**, `LLaMA-7B` vs `LLaMA-13B` = **2.07%**).
- **Raw PCS under structured pruning, MoE upcycling, and adversarial weight transforms:** **contested / fails** (in `wang2025-ghost-transformer` Table 1, raw PCS collapses to **0.0000** on `Sheared-Llama-1.3B/2.7B`, **0.0204** on `Camelidae-8x7B` MoE upcycling, **0.3863** on permuted `Llama-2-7b`, and **0.5970** on scaled `Llama-2-7b`; HuRef's ICS was not directly tested on pruning or MoE upcycling).
- **Necessity of preserving parameter direction:** **single-source** (penalizing raw $|\text{PCS}|$ during Alpaca SFT on `LLaMA-7B` drops 8-benchmark zero-shot accuracy from **62.54%** to **40.25%** at PCS = 97.13% and **33.38%** at PCS = 87.21%, but does *not* test adaptive evasion of ICS specifically).

## Obfuscation & Evasion Surfaces

| Transformation / Attack | Effect on Raw PCS | Effect on HuRef ICS ($M_a, M_b, M_f$) | Notes / Feasibility |
|---|---|---|---|
| **Hidden-dim / FFN permutation ($P_E, P_{\text{FFN}}$)** | **Breaks** (drops to ~0.39 or near 0) | **Invariant** (algebraically cancels) | Zero-loss; HuRef explicitly designed to defeat this. |
| **Orthogonal residual rotation ($Q_E$)** | **Breaks** | **Invariant** ($Q_E Q_E^\top = I$ cancels in $\hat{X} \cdots \hat{X}^\top$) | Zero-loss for RMSNorm-based Transformers. |
| **Inner head-space linear transforms ($C_1, C_2$)** | **Breaks** | **Invariant** ($C_1 C_1^{-1} = I, C_2 C_2^{-1} = I$) | Zero-loss; RoPE restricts $C_1$ to 2×2-block-compatible transforms. |
| **RMSNorm/LayerNorm diagonal scaling ($\gamma \leftarrow \gamma \odot d, W \leftarrow W D^{-1}$)** | **Degrades** (modifies weight norms/directions) | **Breaks (untested)** — $D^{-1}$ does not cancel against $\hat{X}$ | **Exact zero-loss obfuscation opening:** absorbing positive diagonal scales into pre-attention/pre-FFN norm gains leaves outputs identical while distorting $M_a, M_b, M_f$. |
| **Rare-token embedding perturbation / tokenizer swap** | Minimal (tiny fraction of weights) | **Breaks (untested)** — directly scrambles $\hat{X}$ | **High-leverage opening:** $\hat{X}$ uses the $K=4096$ *rarest* tokens; perturbing or re-initializing rare-token rows has negligible impact on common-text perplexity while destroying ICS. |
| **Last-2-layer surgery (prune, duplicate, re-init + re-tune)** | Minimal (2 of $L$ layers) | **Breaks (untested)** — HuRef only reads the last $r=2$ layers | Cheap surgical evasion without touching earlier layers. |
| **Structured pruning / depth change / MoE upcycling** | **Breaks** (`0.0000`–`0.0204` in `wang2025`) | **Untested / likely breaks** (mismatched depth or replaced FFN; SwiGLU lacks $W_1 W_2$) | `chen2026` reports HuRef `NA` when depths mismatch. |
| **Continued pretraining** | Slowly degrades (`99.52%` on `Chinese-Alpaca`; `50.52%` on `Llemma-7B`) | Slowly degrades (`93.57%` `Chinese-LLaMA`, `82.56%` `BiLLa`) | Heavy continued pretraining erodes ICS, though moderate CP remains detectable. |
| **Knowledge distillation (fresh init)** | **Breaks** (independent init $\implies \sim 0$) | **Breaks** (different random seed $\implies \sim 2\%$) | Fresh-init student shares no weight direction with teacher. |

## Open Questions & Related Concepts

- Can an adversary combine **rare-token embedding perturbation** + **RMSNorm diagonal absorption** to drive HuRef ICS to ~0 with strictly zero benchmark loss?
- Follow-up work `zeng2025-awm` replaces raw ICS with layer-wise CKA + Hungarian matching to handle depth changes; see also [spectral-fingerprints.md](spectral-fingerprints.md) for data-free, embedding-free attention-product SVD approaches (`GhostSpec`) that remove the $\hat{X}$ and last-2-layer vulnerabilities.
