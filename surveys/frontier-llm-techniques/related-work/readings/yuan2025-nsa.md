**Source:** *Native Sparse Attention: Hardware-Aligned and Natively Trainable Sparse Attention* — [PDF](https://arxiv.org/pdf/2502.11089) · [arXiv](https://arxiv.org/abs/2502.11089)

## 2026-12-01

- **Contributing-model:** 4-neon
- **Purpose:** Ground the trainable sparse attention axis of the frontier LLM techniques survey, comparing hardware-aligned native sparsity against MoBA, DSA, and hybrid linear attention.
- **Coverage read:** `extract/yuan2025-nsa/html/2502.11089.md:1-589` (full body: abstract, motivation, method, kernel design, experiments, efficiency analysis, discussion/ablations, related work, conclusion; skipped only the qualitative AIME transcript in Appendix A).

### Claims and Verified Numbers

- **Three-branch hierarchical sparse attention:** Replaces full KV pairs with three parallel branches combined via learned sigmoid gates \(g_t^c \in [0,1]\) (`extract/yuan2025-nsa/html/2502.11089.md:125`, `:130`):
  1. *Token compression* (`:153`, `:158`): learnable MLP \(\varphi\) with intra-block positional encoding compresses blocks of length \(l\) at stride \(d < l\) into coarse KV tokens.
  2. *Blockwise token selection* (`:164-216`): selects top-\(n\) contiguous blocks of size \(l'\), deriving selection importance scores directly from compression attention probabilities \(\mathbf{p}_t^{\text{cmp}}\) mapped across strides (`:183`) and summed across all \(H\) query heads within a GQA group (`:193`) so all heads in a group fetch identical KV blocks.
  3. *Sliding window* (`:220`): dedicated local window \(w\) with **independent K, V projections for all three branches** to prevent local-pattern shortcutting during training.
- **Hardware-aligned Triton kernel:** Loads all \(h\) query heads of a GQA group at a single query position \(t\) into SRAM (grid over query positions/groups) and sequentially fetches shared contiguous KV blocks of size \(B_k \mid l'\) in the inner loop, avoiding the scattered KV loads of temporally-batched FlashAttention (`:226-234`).
- **Pretraining setup:** 27B total / 3B active DeepSeekMoE backbone (30 layers, \(d=2560\), GQA \(g=4\) groups, 64 heads, \(h=16\) heads/group, \(d_q=d_k=192, d_v=128\), 72 routed + 2 shared experts, top-6) (`:248`). NSA hyperparameters: \(l=32, d=16, l'=64, n=16\) (including 1 fixed initial + 2 local blocks), \(w=512\) (`:248`). Pretrained on 8k texts (260B tokens in intro `:36`, 270B tokens in §4.1 `:248`), then continued training + SFT at 32k with YaRN (`:248`).
- **General benchmarks (Table 1, `:283-305`):** NSA averages **0.456** vs Full Attention **0.443** (+0.013), winning 7/9 tasks: DROP 0.545 vs 0.503 (+0.042), GSM8K 0.520 vs 0.486 (+0.034), BBH 0.521 vs 0.497, CMMLU 0.587 vs 0.576, MMLU-Pro 0.286 vs 0.279, MATH 0.264 vs 0.263, HumanEval 0.348 vs 0.335; slightly behind on MMLU (0.565 vs 0.567) and MBPP (0.466 vs 0.482).
- **Long-context benchmarks:**
  - 64k Needle-in-a-Haystack: **100%** retrieval across all depths (`:432`, `:438`).
  - LongBench (10 selected subsets, budget matched to 2,560 tokens/query for sparse baselines, Table 2, `:346-422`, `:440-442`): NSA **0.469** vs Full Attn **0.437** (+0.032), Exact-Top **0.423**, Quest **0.392**, InfLLM **0.383**, H2O **0.303**. Largest gains over Full Attn on multi-hop QA (HPQ 0.437 vs 0.350, 2Wiki 0.356 vs 0.305), PassR-en (0.905 vs 0.830), and LCC (0.232 vs 0.163).
- **CoT reasoning (Table 3, `:444-457`):** Distilled from DeepSeek-R1 via 10B tokens of 32k math traces; AIME 24 (avg@16): NSA-R **0.121** vs Full Attn-R **0.046** at 8k limit (+0.075), and **0.146** vs **0.092** at 16k limit (+0.054).
- **Efficiency (8×A100, `:461-487`):**
  - Training/prefill (Triton NSA vs Triton FlashAttention-2, Fig. 6, `:471`): up to **9.0×** forward and **6.0×** backward speedup at 64k context.
  - Decoding (Table 4, `:475-487`): analytical KV memory-access volume drops from 65,536 to 5,632 equivalent tokens at 64k, yielding an **expected 11.6×** speedup (4.0× at 8k, 6.4× at 16k, 9.1× at 32k).
- **Alternative selection ablations (3B model, §6.1, `:497-511`):** Auxiliary-loss block selection (SeerAttention-style KL supervision) and parameter-free min-max heuristic selection (Quest-style, with or without 1,000-step dense cold start) both yielded higher training loss than NSA.

### Implications for Frontier LLM Architecture Design

- **GQA-aligned shared block selection is load-bearing for sparse decoding:** Independent per-head KV selection breaks GQA's memory-bandwidth advantage because a group must load the union of its heads' selected blocks (`:54`, `:188-198`). Sharing selection across a GQA group (\(h=16\)) also gives enough query rows at a single position \(t\) to saturate Tensor Cores without batching across query positions (`:226-234`).
- **Branch isolation avoids local-context shortcutting:** Separating compressed, selected, and sliding-window branches with independent KV projections and learned sigmoid gates lets sparse pretraining match or beat full attention (`:220`).
- **Native pretraining vs retrofit:** NSA requires training from scratch (or heavy adaptation) with three new KV projections, which likely explains why DeepSeek-V3.2 later chose DSA (an FP8 Lightning Indexer over existing MLA latents) for continued pretraining instead of retrofitting NSA.

### What the Paper Does NOT Show

- **No measured decoding wall-clock speedups:** The headline 11.6× decoding speedup at 64k (`:475-487`) is an analytical estimate from equivalent KV token count loaded, not measured end-to-end TPOT or serving throughput.
- **Triton-vs-Triton baseline:** Training speedups (9.0× fwd / 6.0× bwd, `:471`) compare Triton NSA against Triton FlashAttention-2 rather than CUDA FlashAttention-2/3, which can overstate practical speedup.
- **KV cache storage is not reduced:** Full-resolution KV states must still be retained in HBM so arbitrary blocks can be selected at future steps, plus compressed KVs and separate branch projections (`:220`).
- **Rigid hardware/architecture coupling:** The kernel relies on large GQA groups (\(h=16\)); it does not directly transfer to MHA, small-group GQA, or MLA without redesign.
- **Sub-frontier scale and omitted LongBench subsets:** Tested only at 27B/3B-active on 260–270B tokens and \(\le 64\text{k}\) context (minor 260B vs 270B inconsistency between `:36` and `:248`); LongBench omits unnamed low-scoring subsets (`:440`). No comparison against MoBA, DSA, or hybrid linear attention.

### Leads Worth Fetching

- `gao2024-seerattention` (SeerAttention, arXiv:2410.13276) — auxiliary-loss block-sparse attention compared conceptually in §6.1.
- `tang2024-quest` (Quest, arXiv:2406.10774) and `xiao2024-infllm` (InfLLM) — inference-time query-aware block selection baselines.
- `deepseek2025-v32` (already fetched) — DeepSeek's subsequent production sparse attention (DSA), which moved away from NSA's 3-branch GQA design to token-level FP8 indexing over MLA.
