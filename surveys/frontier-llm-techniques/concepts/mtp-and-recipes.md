# Multi-Token Prediction (MTP) & Large-Scale Training Recipes

> **Grounding:** Grounded (fetch + full-text read of primary extracts). Covers `gloeckle2024-mtp` and `deepseek2024-v3`, plus cross-paper negative/divergent evidence from `liu2025-moonlight-muon` and `kimi2025-k2`.

## Overview & Mechanism

Standard autoregressive LLM pretraining minimizes next-token cross-entropy \(L_1 = -\sum_t \log P_\theta(x_{t+1} \mid x_{1:t})\). **Multi-Token Prediction (MTP)** augments this objective so each position predicts \(n\) (or \(1+D\)) future tokens, aiming for two distinct payoffs: (1) denser training supervision and lookahead representation planning, and (2) native **self-speculative decoding** heads at inference without training a separate draft model.

Two architectural designs dominate the literature:

1. **Parallel independent heads** (`gloeckle2024-mtp`): A shared trunk \(f_s\) feeds \(n\) independent single-layer transformer heads \(f_{h_i}\) sharing one unembedding matrix \(f_u\), factorizing \(P_\theta(x_{t+1:t+n} \mid z_t) = \prod_{i=1}^n P_\theta(x_{t+i} \mid z_t)\). Sequential per-head forward/backward cuts peak logit memory from \(O(nV+d)\) to \(O(V+d)\). Nearest alternative: Medusa-style post-hoc linear/MLP heads (no pretraining representation benefit).
2. **Sequential causal-chain MTP** (`deepseek2024-v3`): \(D\) sequential modules preserve token-to-token causal dependencies by concatenating the previous depth's hidden state \(\mathbf{h}_i^{k-1}\) with the ground-truth embedding \(\mathrm{Emb}(t_{i+k})\), projecting via \(M_k \in \mathbb{R}^{d\times 2d}\), and applying a transformer block \(\mathrm{TRM}_k\) before a shared \(\mathrm{OutHead}\). Nearest alternative: EAGLE feature-conditioned speculative drafting (applied post-hoc for inference rather than pretraining).

At frontier scale, MTP is rarely evaluated in isolation: `deepseek2024-v3` embeds sequential \(D=1\) MTP inside an integrated **MLA + fine-grained DeepSeekMoE + auxiliary-loss-free load balancing + fine-grained FP8 + DualPipe** recipe. Cross-comparing with `liu2025-moonlight-muon` and `kimi2025-k2` shows which pieces of this recipe generalize and which remain contested or scale-bound.

---

## Graded Effectiveness Claims

| Claim | Grade | Baseline, Benchmark & Regime | Sources |
| :--- | :--- | :--- | :--- |
| **Parallel MTP (\(n=4\)) improves code generation at \(\ge\) 7B–13B** | `single-source` | vs parameter-matched \(n=1\) dense Llama-style models; 13B / 91B code tokens: MBPP @1 +4.5 pp (30.5 vs 26.0), HumanEval @1 +1.7 pp (15.8 vs 14.1); 7B / 200B code tokens: MBPP @1 +3.8 pp (33.8 vs 30.0), HE @1 +1.2 pp (24.0 vs 22.8). *Regresses below 1.3B; narrows/mixed at 1T (4 epochs).* | `gloeckle2024-mtp` |
| **Parallel MTP (\(n=8\)) unlocks byte-level code models** | `single-source` | vs \(n=1\) next-byte 7B dense model on 313B–314B code bytes: MBPP @1 32.3 vs 19.3 (+67% rel.), HE @1 21.8 vs 18.1, greedy speedup 6.39\(\times\). | `gloeckle2024-mtp` |
| **Parallel MTP improves general natural language / math** | `contested` | At 7B dense (200B–500B NL tokens), \(n=4\) **regresses** on 6–8 standard MC/NLL NLP benchmarks and GSM8K; \(n=2\) beats \(n=1\) on GSM8K at 200B but **reverses at 500B**; summarization ROUGE-L improves but narrows from 200B to 500B. | `gloeckle2024-mtp` |
| **Sequential MTP (\(D=1\)) improves MoE pretraining quality** | `contested` | In `deepseek2024-v3` (vs no-MTP inference-matched MoE; extra training block): 15.7B/2.4B (1.33T) gains on HE (+6.1 pp), GSM8K (+6.0 pp), MMLU (+3.3 pp); 228.7B/20.9B (540B) gains on HE (+9.2 pp), DROP (+2.1 pp), GSM8K (+1.7 pp), but MMLU dips (-0.9 pp). **Contested by** `liu2025-moonlight-muon` (App. C), which omitted MTP after finding *"no significant benefits to pretraining in our experiments"* on the same DeepSeek-V3-Small MoE family. | `deepseek2024-v3`, `liu2025-moonlight-muon` |
| **MTP enables high-acceptance native speculative decoding** | `reproduced` (mechanism) / `single-source` (per arch) | Parallel 4-head 7B greedy blockwise decoding: **3.05\(\times\)** speedup (3.50 tok/fwd) on code, **2.74\(\times\)** on Wikipedia (`gloeckle2024-mtp`). Sequential \(D=1\) 671B DeepSeek-V3: **85%–90%** 2nd-token acceptance \(\to\) **1.8\(\times\) TPS** (`deepseek2024-v3`). | `gloeckle2024-mtp`, `deepseek2024-v3` |
| **Fine-grained online FP8 (1\(\times\)128 act / 128\(\times\)128 wt, E4M3, FP32 CUDA-core promotion every \(N_C=128\)) matches BF16** | `contested` | `deepseek2024-v3` shows **< 0.25% relative loss error** vs BF16 on 16B MoE (1.33T) and 230B MoE (~0.9T) and trains 671B / 14.8T with zero spikes. **Bounded/contested by** `kimi2025-k2` (Sec. 2.4.3), which uses 1\(\times\)128 FP8-E4M3 only for *activation storage* and rejects FP8 *computation* due to degradation risks observed in preliminary study. | `deepseek2024-v3`, `kimi2025-k2` |
| **Auxiliary-loss-free MoE load balancing outperforms sequence-wise auxiliary loss** | `single-source` (mechanism partially explained by batch-wise scope) | `deepseek2024-v3` (228.7B/20.9B, 578B tokens): improves Pile BPB (0.656 \(\to\) 0.652), HE (+6.1 pp), GSM8K (+3.8 pp), MATH (+2.4 pp), while MMLU dips (-1.1 pp). Sec. 4.5.3 shows **batch-wise auxiliary loss** matches aux-loss-free validation loss identically on 1B/3B MoE (2.253 vs 2.253; 2.080 vs 2.080). | `deepseek2024-v3` |

---

## Contested, Negative, and Baseline-Sensitivity Findings

- **MTP training benefit is not universal:** `liu2025-moonlight-muon` explicitly tested MTP on DeepSeek-V3-Small and dropped it for lack of significant pretraining benefit. Even inside `gloeckle2024-mtp`, parallel MTP hurts below 1.3B, regresses on NL MC/NLL and GSM8K at \(n=4\), reverses on GSM8K at 500B for \(n=2\), and narrows on 4-epoch code (where APPS/Intro regresses). Meanwhile, `deepseek2024-v3`'s MTP ablation is inference-parameter-matched rather than training-FLOP-matched (the extra MTP transformer block adds training compute).
- **FP8 quantization granularity has a sharp cliff:** `deepseek2024-v3` Appendix B.2 documents that switching activation-gradient (Dgrad) quantization from 1\(\times\)128 tiles to 128\(\times\)128 blocks causes **training divergence** on a 16B MoE around 300B tokens due to token-correlated outliers. Separately, Hopper's ~14-bit FP8 Tensor Core accumulation produces up to ~2% error on \(K=4096\) GEMMs without CUDA-core FP32 promotion every \(N_C=128\) elements. And `kimi2025-k2` still declined FP8 compute at 1T scale due to preliminary degradation risks.
- **DualPipe's 2\(\times\) parameter memory breaks at >1T scale:** While DualPipe enabled DeepSeek-V3 (671B, EP64) to hide ~1:1 MoE all-to-all overhead with 20/132 H800 SMs and zero TP, `kimi2025-k2` (1.04T, EP16) rejected DualPipe as memory-prohibitive, reverting to interleaved 1F1B + decoupled weight-gradient overlap + CPU activation offloading.
- **Aux-loss-free vs batch-wise aux loss:** The main advantage of DeepSeek-V3's aux-loss-free bias update over DeepSeek-V2's sequence-wise auxiliary loss is **batch-wise balancing scope** (enabling domain-level expert specialization across sequences), not solely the elimination of gradient interference.

---

## Per-Paper Summaries

### gloeckle2024-mtp

- **Primary links:** [arXiv HTML](https://arxiv.org/html/2404.19737) · [PDF](https://arxiv.org/pdf/2404.19737) · [Reading note](../related-work/readings/gloeckle2024-mtp.md)
- **Contribution:** Introduces parallel \(n\)-token prediction with \(n\) independent single-layer transformer heads over a shared trunk and shared unembedding, plus a sequential head forward/backward schedule cutting peak logit memory from \(O(nV+d)\) to \(O(V+d)\) (though FSDP still sees 7–9% wall-time overhead at 6.7B–13B).
- **Key results:** Parameter-matched code models (300M–13B, 91B+ tokens) show a scale crossover: \(n=4\) hurts at 0.3B–0.6B but beats \(n=1\) at 13B (+17.3% rel. MBPP @1: 30.5 vs 26.0; +12.1% rel. HumanEval @1: 15.8 vs 14.1). Byte-level 7B \(n=8\) gains +67% rel. on MBPP @1 (32.3 vs 19.3). Greedy blockwise self-speculative decoding reaches 3.05\(\times\) speedup on code (3.50 tok/fwd) and 2.74\(\times\) on Wikipedia.
- **Limits:** Oracle temperatures used for pass@k; greedy-only speculative benchmarks; NL benchmarks at 7B are mixed/negative (\(n=4\) regresses on MC/NLL and GSM8K; \(n=2\) reverses on GSM8K by 500B tokens).

### deepseek2024-v3

- **Primary links:** [arXiv HTML](https://arxiv.org/html/2412.19437) · [PDF](https://arxiv.org/pdf/2412.19437) · [Reading note](../related-work/readings/deepseek2024-v3.md)
- **Contribution:** Scales an integrated **671B total / 37B active** MoE stack (MLA + 256 routed / 1 shared DeepSeekMoE + aux-loss-free balancing + sequential \(D=1\) MTP + fine-grained online FP8 + DualPipe) across **14.8T tokens** in **2.664M H800 GPU hours** (2.788M total, $5.576M @ $2/GPU-h) with zero irrecoverable loss spikes.
- **Key results:** Sequential MTP (\(D=1\), \(\lambda=0.3 \to 0.1\)) preserves the causal chain via \(\mathbf{h}_i^{\prime k} = M_k[\mathrm{RMSNorm}(\mathbf{h}_i^{k-1}); \mathrm{RMSNorm}(\mathrm{Emb}(t_{i+k}))]\), improving 228.7B/20.9B MoE HumanEval (+9.2 pp), DROP (+2.1 pp), and GSM8K (+1.7 pp) while delivering **85%–90%** 2nd-token speculative acceptance (**1.8\(\times\) TPS**). Fine-grained online FP8 (1\(\times\)128 activations, 128\(\times\)128 weights, E4M3 everywhere, CUDA-core FP32 promotion every \(N_C=128\) to bypass Hopper's 14-bit MMA truncation) stays **< 0.25%** relative loss error vs BF16 up to 230B / ~0.9T tokens.
- **Limits:** MTP ablation is not training-FLOP-matched; no BF16 control at 671B/14.8T; minimum serving units are 32 GPUs (prefill) and 320 GPUs (decode); Dgrad 128\(\times\)128 block quantization diverges at ~300B tokens.
