# Sparse and Hybrid Attention

**Grounding:** Grounded (fetch+read of 5 primary arXiv HTML extracts; coverage cutoff 2026-12-01).

Standard causal softmax attention scales as \(O(L^2)\) in compute and \(O(L)\) in KV-cache memory, becoming the dominant bottleneck in both long-context prefill/training and decoding-heavy RL/agentic workloads. Two architectural families have reached large-scale deployment in 2025 to break this bottleneck without post-hoc quality collapse:

1. **Trainable sparse attention** (`yuan2025-nsa`, `lu2025-moba`, `deepseek2025-v32`): retains the full KV cache in HBM, learns or routes a query-dependent subset of historical blocks or tokens during training and inference, and targets \(O(Lk)\) core attention compute and reduced KV-read bandwidth.
2. **Hybrid linear/recurrent attention** (`yang2024-gated-deltanet`, `kimi2025-linear`): replaces most softmax layers with fixed-size matrix-state linear recurrences using the gated delta rule (chunkwise-parallel \(O(L)\) training, \(O(1)\) decode state per linear layer), while keeping a minority of global softmax layers (or local SWA) to rescue exact long-range retrieval.

## Comparative Matrix: KV/State, Hardware Alignment, and Recall

| Mechanism | Primary Family | Core Complexity (Attn) | KV / State Footprint | Hardware Alignment Mechanism | Long-Context & Exact Recall Behavior | Retrofit vs. Scratch |
|---|---|---|---|---|---|---|
| **NSA** ([HTML](https://arxiv.org/html/2502.11089) · [PDF](https://arxiv.org/pdf/2502.11089)) | Trainable block-sparse (3-branch) | \(O(L(L/d + nl' + w))\) | Full KV cache + compressed KV + 3 branch KV projections | GQA-group-centric Triton kernel (\(h=16\) heads share selected blocks) | 100% 64K NIAH; beats Full Attn on LongBench (0.469 vs 0.437) at 27B/270B | From scratch (3 new KV projections) |
| **MoBA** ([HTML](https://arxiv.org/html/2502.13189) · [PDF](https://arxiv.org/pdf/2502.13189)) | Parameter-free block-sparse (MoE) | \(O(L(N/B + kB))\) | Full KV cache (0 extra params) | FlashAttention varlen + online softmax over query-grouped KV blocks | Matches Full Attn on RULER@128K (0.7818 vs 0.7849) **when decoding uses Full Attn**; pure MoBA degrades trailing loss & SFT | Drop-in continual pretraining (100B tok) |
| **DSA** ([HTML](https://arxiv.org/html/2512.02556) · [PDF](https://arxiv.org/pdf/2512.02556)) | Token-level sparse + FP8 indexer | \(O(Lk)\) core + \(O(L^2)\) low-cost FP8 indexer | Full MLA latent KV cache + indexer keys \(\mathbf{k}^I_s\) | Instantiated on MLA-MQA mode (1 shared latent vector per token across all heads) | Parity on ChatbotArena; +4 pts AA-LCR vs V3.1-Terminus at 128K; scales through frontier RL | Continued pretraining (2.1B warm-up + 943.7B sparse) |
| **Gated DeltaNet** ([HTML](https://arxiv.org/html/2412.06464) · [PDF](https://arxiv.org/pdf/2412.06464)) | Linear RNN (gated delta rule) + SWA hybrids | \(O(L)\) chunkwise matmul | \(O(1)\) per GDN layer (\(d_k \times d_v\)) + 2K SWA KV | Extended WY + UT transform chunkwise kernel (Tensor Core matmuls) | Pure GDN beats Mamba2/DeltaNet but trails Transformer++ on 2K retrieval (30.6 vs 37.0) and drops at 8K S-NIAH-2 (29.6%) | From scratch |
| **Kimi Linear / KDA** ([HTML](https://arxiv.org/html/2510.26692) · [PDF](https://arxiv.org/pdf/2510.26692)) | 3:1 Inter-layer hybrid (KDA + NoPE MLA) | 75% \(O(L)\) KDA + 25% \(O(L^2)\) MLA | **Up to 75% KV-cache reduction** (3:1 linear:MLA) | Constrained DPLR chunkwise kernel (~2× faster than general DPLR); NoPE MLA → pure MQA decode | Beats Full MLA & GDN-H at 128K (54.5 vs 52.2 / 51.2); 94.8 RULER@1M (5.7T); 6.3× batch-scaled TPOT at 1M | From scratch |

### Core Trade-Off Synthesis

1. **KV-cache capacity vs. bandwidth:** Sparse attention (NSA, MoBA, DSA) reduces attention FLOPs and decode KV-read *bandwidth*, but must still store the *entire* KV history in HBM so any past token/block remains selectable. Only hybrid linear attention (`kimi2025-linear`) shrinks KV-cache *capacity* (by up to 75% at 3:1), which directly unlocks larger serving batch sizes—explaining why Kimi Linear's 1M decode speedup jumps from 2.3× (batch=1) to 6.3× (memory-matched batching).
2. **Hardware alignment dictates the sparsity primitive:** Naive per-head sparse selection fails on GQA/MQA because loading the union of selected blocks across a query group destroys memory savings. NSA solves this by forcing shared block selection across a 16-head GQA group; DSA solves it more cleanly by running token-level top-\(k\) selection over MLA's MQA mode, where every token already has a single shared compressed latent vector \(\mathbf{c}_s\). Meanwhile, linear recurrences achieve hardware alignment via chunkwise WY/UT matrix-multiplication kernels (GDN, KDA).
3. **Exact recall vs. fixed-state compression:** Pure linear recurrences remain bounded by finite state capacity \(d_k \times d_v\): even Gated DeltaNet collapses on S-NIAH-2 at 8K (29.6%) and trails Transformer++ on 2K real-world retrieval (30.6 vs 37.0). Interleaving 25% global NoPE MLA layers (Kimi Linear) restores exact long-range retrieval (94.8 RULER@1M) while keeping 75% linear-layer efficiency. Notably, both labs shifted strategy across 2025: DeepSeek moved from 3-branch GQA block sparsity (NSA) to token-level FP8 indexing on MLA (DSA), while Moonshot moved from prefill-only block sparsity (MoBA) to 3:1 hybrid linear attention (Kimi Linear) to accelerate decoding-heavy RL and agent rollouts.

---

## Paper-by-Paper Synthesis

### `yuan2025-nsa` — Native Sparse Attention

- **Sources:** [arXiv HTML](https://arxiv.org/html/2502.11089) · [PDF](https://arxiv.org/pdf/2502.11089) · [Reading note](../related-work/readings/yuan2025-nsa.md)
- **Mechanism:** Three parallel branches gated by learned sigmoids \(g_t^c \in [0,1]\): (1) MLP token compression over blocks of length \(l=32\), stride \(d=16\); (2) top-\(n=16\) block selection (\(l'=64\)) reusing compression attention probabilities summed across all \(h=16\) heads in a GQA group; (3) sliding window (\(w=512\)) with independent K, V projections for all three branches to prevent local-context shortcutting.
- **Graded effectiveness claims:**
  - *General & long-context quality (`single-source`):* On a 27B/3B-active MoE pretrained on 260–270B tokens (8K → 32K YaRN), NSA exceeds Full Attention on general benchmarks (0.456 vs 0.443 avg, winning 7/9), achieves 100% 64K NIAH, and outperforms Full Attention (0.469 vs 0.437) and inference-only sparse baselines (Exact-Top 0.423, Quest 0.392, InfLLM 0.383, H2O 0.303) on 10 selected LongBench subsets.
  - *Distilled CoT reasoning (`single-source`):* After 10B-token R1-distillation SFT, NSA-R beats Full Attn-R on AIME 24 (0.121 vs 0.046 at 8K; 0.146 vs 0.092 at 16K).
  - *Speedup (`single-source`, partially analytical):* Up to 9.0× forward and 6.0× backward speedup at 64K on 8×A100 against Triton FlashAttention-2 (not CUDA FA2/3); 11.6× decoding speedup at 64K is an analytical estimate from KV token volume (5,632 vs 65,536), not measured wall-clock TPOT.
- **Limits:** Requires large GQA groups (\(h=16\)) for Tensor Core saturation, retains full KV cache plus separate branch KV projections, and was superseded in DeepSeek's own production line by DSA on MLA.

### `lu2025-moba` — Mixture of Block Attention

- **Sources:** [arXiv HTML](https://arxiv.org/html/2502.13189) · [PDF](https://arxiv.org/pdf/2502.13189) · [Reading note](../related-work/readings/lu2025-moba.md)
- **Mechanism:** Zero-parameter MoE-style block routing: splits context into blocks of size \(B\), scores each past block by \(s_i = \langle \mathbf{q}, \mathrm{mean\_pool}(\mathbf{K}[I_i]) \rangle\), selects top-\(k\) causal past blocks plus the mandatory causally-masked current block, and merges via `flash_attention_varlen` + online softmax. Because no parameters are added, layers can switch freely between MoBA and full attention.
- **Graded effectiveness claims:**
  - *Scaling laws (`single-source`):* Across 568M–2.1B dense models (10.8B–36.9B tokens, \(B=512\), top-3), 8K LM loss matches Full Attention within \(10^{-3}\) (\(2.625 C^{-0.063}\) vs \(2.622 C^{-0.063}\)), while 32K trailing LM loss (95.31% sparsity) starts higher but narrows with compute (\(1.546 C^{-0.108}\) vs \(1.464 C^{-0.097}\)).
  - *1M continual-pretraining parity (`single-source`, prefill-only caveat):* On Llama-3.1-8B extended to 1M (100B MoBA tokens, \(B=4096\), top-12, last 3 of 32 layers kept full), MoBA matches Full Attention on 16 benchmarks (RULER@128K 0.7818 vs 0.7849; LongBench@32K 0.4828 vs 0.4821)—**with MoBA used only for prefill and full attention restored for decoding**.
  - *Prefill speedup (`single-source`):* 6.5× attention-layer forward speedup at 1M tokens and 16× at 10M tokens (fixed 95.31% sparsity) over FlashAttention; backward pass, end-to-end training, and decoding speedups are not reported.
- **Limits:** Pure MoBA degrades trailing-token loss and SFT loss (requiring 90%/10% full-attention annealing or full-attention top layers); offers no decoding acceleration or KV-memory reduction as evaluated.

### `deepseek2025-v32` — DeepSeek Sparse Attention (DSA)

- **Sources:** [arXiv HTML](https://arxiv.org/html/2512.02556) · [PDF](https://arxiv.org/pdf/2512.02556) · [Reading note](../related-work/readings/deepseek2025-v32.md)
- **Mechanism:** Retrofitted onto 128K DeepSeek-V3.1-Terminus via two-stage continued pretraining: a lightweight FP8 **Lightning Indexer** \(I_{t,s} = \sum_{j=1}^{H^I} w_{t,j}^I \cdot \text{ReLU}(\mathbf{q}_{t,j}^I \cdot \mathbf{k}_s^I)\) selects top-\(k=2048\) individual MLA latent KV vectors \(\mathbf{c}_s\) per query token under MLA's MQA mode (all query heads share each selected latent). Dense warm-up (2.1B tokens, KL alignment) is followed by sparse training (943.7B tokens, detached indexer input trained only by KL on selected tokens).
- **Graded effectiveness claims:**
  - *Sparse-vs-dense parity at frontier scale (`externally-evaluated` for long-context/Arena; `single-source` for internal suite):* With identical post-training, DeepSeek-V3.2-Exp matches V3.1-Terminus on ChatbotArena Elo (Nov 2025) and standard benchmarks, and scores +4 points higher on independent AA-LCR (reasoning mode) and consistently higher on Fiction.liveBench.
  - *Frontier reasoning & agentic RL compatibility (`benchmark-reported`):* Under large-scale GRPO (>10% pretraining compute), DeepSeek-V3.2 reaches 93.1 AIME 2025, 83.3 LiveCodeBench, 73.1 SWE-bench Verified, and 80.3 \(\tau^2\)-Bench; DeepSeek-V3.2-Speciale reaches 96.0 AIME 2025, 99.2 HMMT Feb 2025, and gold-medal performance on IMO 2025 (35/42), CMO 2025 (102/126), IOI 2025 (492/600), and ICPC WF 2025 (10/12).
  - *Serving cost reduction (`single-source`):* Substantially lowers H800 per-token prefill and decode cost at long sequence positions (Fig. 3, $2/GPU-hr); exact tabulated latency/cost numbers and indexer dimensions (\(H^I, d^I\)) are omitted from the paper text.
- **Limits:** Capped at 128K context (>20% of BrowseComp queries overflow and need Discard-all context resets); Lightning Indexer remains \(O(L^2)\); full MLA latent KV cache remains in memory; requires 943.7B tokens of sparse continued pretraining.

### `yang2024-gated-deltanet` — Gated Delta Networks

- **Sources:** [arXiv HTML](https://arxiv.org/html/2412.06464) · [PDF](https://arxiv.org/pdf/2412.06464) · [Reading note](../related-work/readings/yang2024-gated-deltanet.md)
- **Mechanism:** Unifies Mamba2's scalar decay \(\alpha_t \in (0,1)\) with DeltaNet's rank-1 Householder update:
  \[\mathbf{S}_t = \mathbf{S}_{t-1}\left(\alpha_t(\mathbf{I} - \beta_t \mathbf{k}_t \mathbf{k}_t^\top)\right) + \beta_t \mathbf{v}_t \mathbf{k}_t^\top,\]
  interpreted as test-time SGD on \(\frac{1}{2}\|\mathbf{S}_t \mathbf{k}_t - \mathbf{v}_t\|^2\) with adaptive weight decay \(\alpha_t\). Parallelized for Tensor Cores via an extended WY representation and UT transform; paired with 2K SWA in GDN-H1 (GDN+SWA) and GDN-H2 (Mamba2+GDN+SWA).
- **Graded effectiveness claims:**
  - *Pure linear-RNN superiority at 1.3B/100B (`single-source`):* Beats Mamba2, DeltaNet, Mamba, RetNet, and HGRN2 on LM + zero-shot commonsense reasoning (55.32 avg vs Mamba2 54.89, DeltaNet 52.14, Transformer++ 52.25) and 14-task LongBench (16.6 vs 13.5–14.6).
  - *Hybrid advantage on 2K retrieval (`single-source` at 1.3B; `reproduced` for short-context and `contested`/bounded at 128K by `kimi2025-linear`):* At 1.3B, pure GDN lags Transformer++ on 2K real-world retrieval (30.6 vs 37.0), while SWA hybrids beat Transformer++ (GDN-H2 40.1, GDN-H1 39.0). At 48B/1.4T in `kimi2025-linear`, 3:1 GDN+MLA (GDN-H) confirms superiority over full MLA on short-context pretraining/SFT, but drops *below* full MLA on 128K long-context (51.2 vs 52.2).
  - *Throughput (`single-source`):* Matches DeltaNet on H100 (2–3K tok/s slower than Mamba2); 2K SWA hybrids are faster than pure GDN.
- **Limits:** Evaluated only at 1.3B/100B and 4K training length; pure GDN still fails exact long-range retrieval (29.6% on 8K S-NIAH-2; 27.6% on 4K S-NIAH-3); its SiLU output gate and scalar head-wise decay are subsequently outperformed by KDA's Sigmoid output gate and channel-wise decay.

### `kimi2025-linear` — Kimi Linear / Kimi Delta Attention (KDA)

- **Sources:** [arXiv HTML](https://arxiv.org/html/2510.26692) · [PDF](https://arxiv.org/pdf/2510.26692) · [Reading note](../related-work/readings/kimi2025-linear.md)
- **Mechanism:** Refines Gated DeltaNet's scalar decay into a **channel-wise diagonal forget gate** \(\operatorname{Diag}(\boldsymbol{\alpha}_t)\):
  \[\mathbf{S}_t = \left(\mathbf{I} - \beta_t \mathbf{k}_t \mathbf{k}_t^\top\right)\operatorname{Diag}(\boldsymbol{\alpha}_t)\mathbf{S}_{t-1} + \beta_t \mathbf{k}_t \mathbf{v}_t^\top,\]
  implemented via a constrained DPLR chunkwise kernel (~2× faster than general DPLR up to 64K) with ShortConv, L2-normalized \(\mathbf{q},\mathbf{k}\), head-wise RMSNorm, and a low-rank **Sigmoid** output gate. Interleaves KDA and **NoPE full MLA** at a **3:1 layer ratio** in a 48B-total / 3B-active MoE.
- **Graded effectiveness claims:**
  - *Matched-scale 1.4T superiority over Full MLA and GDN-H (`single-source`):* On identical 48B/3B-active MoE + 1.4T MuonClip training, Kimi Linear achieves ~1.16× compute efficiency in scaling laws and beats both Full MLA and GDN-H on short-context base (MMLU-Pro 51.0 vs 47.2 / 47.9; MMLU 73.8 vs 71.6 / 72.2), SFT (GPQA-Diamond 62.1 vs 57.1 / 58.6; MMLU-Pro 67.4 vs 65.7 / 64.8), 128K long-context (54.5 avg vs 52.2 MLA / 51.2 GDN-H; RULER 84.3 vs 81.3; MRCR 29.6 vs 22.6), and Math RLVR (faster and higher MATH500 / AIME 2025 accuracy than MLA).
  - *1M long-context capability (`single-source`, unmatched 5.7T baseline):* The released 5.7T checkpoint achieves 95.4 RULER@128K and 94.8 RULER@1M (Appendix D compares against 16B-total Moonlight, which is not parameter-matched).
  - *Memory & decoding efficiency (`single-source`):* Reduces KV cache by up to 75%; achieves 2.3× prefill speedup at 512K and 2.9× at 1M; achieves 2.3× decode TPOT speedup at 1M (batch=1) and **6.3×** (1.84 ms vs 11.48 ms) at 1M when reallocating saved KV memory to larger batches (3.98× at 128K RULER).
- **Limits:** Still retains 25% global MLA layers (linear KV growth at 1/4 rate); trails MLA slightly on LongBench V2 (35.0 vs 36.1) and Frames (58.8 vs 60.5) at 128K; not directly compared against NSA, MoBA, or DSA.

---

## Mandatory Survey Checks

### Contested Results

- **Block-level vs. token-level sparse selection:** `yuan2025-nsa` and `lu2025-moba` argue block-level selection is necessary for contiguous Tensor Core memory access and FlashAttention compatibility, whereas `deepseek2025-v32` revives token-level top-\(k\) selection by pairing an FP8 Lightning Indexer with MLA's MQA mode (where each selected token latent is shared across all query heads). No controlled head-to-head comparison exists on the same backbone.
- **Scalar vs. channel-wise decay in hybrid linear attention:** `yang2024-gated-deltanet` shows strong 1.3B gains with scalar head-wise decay \(\alpha_t\) and SiLU output gating; `kimi2025-linear` tests GDN-H at 48B/1.4T and finds that scalar-decay GDN-H falls *below* full MLA on 128K long-context (51.2 vs 52.2) and that SiLU output gating is significantly worse than Sigmoid (5.81 vs 5.65 val PPL).
- **RoPE vs. NoPE in hybrid attention layers:** `kimi2025-linear` finds that adding RoPE to the global MLA layers degrades 128K long-context average from 54.5 to 51.8 (RULER 84.3 → 78.8), arguing that KDA's channel-wise decay should serve as the sole positional bias. This has not yet been independently replicated outside Moonshot's 3:1 KDA+MLA setup.

### Negative / Quiet Results

- **Pure linear recurrence on exact retrieval:** Confirmed across both `yang2024-gated-deltanet` (pure GDN drops to 29.6% at 8K S-NIAH-2, 27.6% at 4K S-NIAH-3, and 30.6 vs 37.0 on 2K real-world retrieval) and `kimi2025-linear` (explicitly eschews pure KDA at 48B scale).
- **Pure MoBA on trailing tokens and SFT:** `lu2025-moba` explicitly documents that pure MoBA suffers elevated trailing-token loss and degraded SFT loss under prompt-token loss masking, requiring either 10% full-attention annealing or full-attention top layers.
- **Auxiliary-loss & heuristic block selection during training:** `yuan2025-nsa` (§6.1) reports that both SeerAttention-style KL-supervised block selection and Quest-style min-max heuristic selection (even with 1,000-step dense cold start) yield worse training loss than NSA on a 3B model; key-clustering (ClusterKV-style) suffers severe load imbalance in MoE Expert Parallelism.
- **Quiet architectural pivots:** DeepSeek shipped DSA on MLA in V3.2 rather than NSA; Moonshot shipped Kimi Linear (3:1 KDA+MLA) rather than extending MoBA to sparse decoding.

### Baseline Sensitivity

- **4K-trained Transformer++ on LongBench:** In `yang2024-gated-deltanet` (Table 5), Transformer++ scores only 11.0 on LongBench vs GDN 16.6, largely because Transformer++ was trained at 4K without RoPE extension (YaRN/PI). Against properly extended 128K MLA in `kimi2025-linear`, GDN-H loses (51.2 vs 52.2).
- **Triton-vs-Triton & attention-only microbenchmarks:** NSA's 9.0×/6.0× training speedup is measured against Triton FlashAttention-2 (not CUDA FA2/3); MoBA's 6.5×/16× speedup measures only attention-layer forward time; Kimi Linear's 6.3× decode speedup requires batch-size scaling from KV savings (2.3× at batch=1).
- **Unmatched parameter counts in Appendix D:** Kimi Linear@5.7T (48B total / 3B active) is compared against Moonlight (16B total / 3B active); only the 1.4T results are strictly controlled.

### Disconfirming Pass Recorded

Checked every headline claim across the 5 extracts for bounding conditions and confounds:
- Verified NSA's 11.6× decode speedup is analytical (Table 4), not measured wall-clock latency, and noted the 260B vs 270B token-count discrepancy and omitted LongBench subsets.
- Verified MoBA's Table 2 benchmark parity uses **full attention during decoding** (`:322`) and keeps 3 full-attention layers (`:320`).
- Verified DeepSeek-V3.2's 128K cap causes >20% BrowseComp context overflow (`:511`), requires 943.7B tokens for sparse adaptation (`:108`), and lacks tabulated sparse-vs-dense latency/parity numbers in the paper text.
- Verified Gated DeltaNet's real-world retrieval deficit vs Transformer++ (Table 4) and 8K S-NIAH-2 collapse (Table 2).
- Verified Kimi Linear's batch=1 (2.3×) vs batch-scaled (6.3×) 1M decode distinction (`:1012`), its slight deficits on LongBench V2 and Frames vs MLA (Table 5), and the unmatched 16B Moonlight baseline in Appendix D.
