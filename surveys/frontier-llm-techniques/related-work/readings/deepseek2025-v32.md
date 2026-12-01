**Source:** *DeepSeek-V3.2: Pushing the Frontier of Open Large Language Models* — [PDF](https://arxiv.org/pdf/2512.02556) · [arXiv](https://arxiv.org/abs/2512.02556)

## 2026-12-01

- **Contributing-model:** 4-neon
- **Purpose:** Ground DeepSeek Sparse Attention (DSA) and its Lightning Indexer in a frontier-scale production MoE+MLA model, contrasting it with NSA, MoBA, and hybrid linear attention.
- **Coverage read:** `extract/deepseek2025-v32/html/2512.02556.md:1-800` (full body: abstract, DSA architecture, continued pretraining, parity eval, inference costs, post-training/GRPO/agentic synthesis, evaluation tables, limitations, Appendices A–C).

### Claims and Verified Numbers

- **DeepSeek Sparse Attention (DSA) under MLA:** The *only* architectural change from DeepSeek-V3.1-Terminus to DeepSeek-V3.2 (`extract/deepseek2025-v32/html/2512.02556.md:38`). Consists of two modules (`:42-62`):
  1. *Lightning Indexer:* Computes token-level index scores \(I_{t,s} = \sum_{j=1}^{H^I} w_{t,j}^I \cdot \text{ReLU}(\mathbf{q}_{t,j}^I \cdot \mathbf{k}_s^I)\) (`:49`) using a small number of heads, ReLU activation, and FP8 execution (`:54`). Remains \(O(L^2)\) but with much lower constant factor than MLA (`:126`).
  2. *Fine-grained token-level top-\(k\) selection:* Selects top-\(k\) (\(k=2048\), `:108`) MLA latent KV vectors \(\mathbf{c}_s\) per query token (`:56-62`). Instantiated under the **MQA mode of MLA** so each selected compressed latent vector is shared across all query heads of the query token (`:74`, Appendix A `:706-722`), reducing core attention complexity from \(O(L^2)\) to \(O(Lk)\) (`:126`).
- **Two-stage continued pre-training from 128K DeepSeek-V3.1-Terminus (`:78-108`):**
  1. *Dense Warm-up:* Freeze main model, train indexer with KL divergence \(\mathcal{L}^I = \sum_t \mathbb{D}_{\mathrm{KL}}(p_{t,:} \| \text{Softmax}(I_{t,:}))\) against L1-normalized head-summed main attention scores; LR \(10^{-3}\), 1,000 steps × 16 seqs × 128K = **2.1B tokens** (`:84-94`).
  2. *Sparse Training:* Enable top-\(k=2048\) selection, unfreeze all weights, align indexer on selected set \(\mathcal{S}_t\) with **detached indexer inputs** (indexer trained only by \(\mathcal{L}^I\), main model only by LM loss); LR \(7.3 \times 10^{-6}\), 15,000 steps × 480 seqs × 128K = **943.7B tokens** (`:98-108`).
- **Parity evaluation (DeepSeek-V3.2-Exp vs V3.1-Terminus, identical post-training, `:110-122`):**
  - Standard benchmarks and ChatbotArena Elo (Nov 10, 2025): closely matched with no substantial degradation (`:114`, `:118`).
  - Independent long-context benchmarks: **+4 points** on AA-LCR in reasoning mode and consistently higher on Fiction.liveBench (`:122`).
- **Inference cost (H800 cluster at $2/GPU-hr, Fig. 3, `:126-140`):** Substantially lowers end-to-end per-token prefill and decode cost at long sequence positions vs V3.1-Terminus; short-sequence prefill uses a masked MHA mode to simulate DSA (`:126`).
- **Frontier RL & agentic performance (Tables 2–4, `:323-620`):** Post-training RL compute >10% of pretraining cost (`:30`, `:507`) with unbiased KL, off-policy sequence masking, Keep Routing, and Keep Sampling Mask (`:187-235`).
  - *DeepSeek-V3.2 Thinking:* MMLU-Pro 85.0, GPQA Diamond 82.4, HLE (text) 25.1, LiveCodeBench 83.3, Codeforces 2386, AIME 2025 93.1, HMMT Feb 2025 92.5, SWE-bench Verified 73.1, SWE Multilingual 70.2, Terminal Bench 2.0 46.4 (Claude Code), BrowseComp 51.4 (67.6 with Discard-all context management), \(\tau^2\)-Bench 80.3 (`:347-501`).
  - *DeepSeek-V3.2-Speciale* (relaxed length penalty): AIME 2025 96.0 (23k tok), HMMT Feb 2025 99.2 (27k), IMOAnswerBench 84.5 (45k), LiveCodeBench 88.7 (27k), Codeforces 2701 (77k); gold medals in IMO 2025 (35/42), CMO 2025 (102/126), IOI 2025 (492/600), ICPC WF 2025 (10/12, 2nd) (`:539-619`).

### Implications for Frontier LLM Architecture Design

- **MLA's MQA mode solves the sparse-attention KV-sharing problem cleanly:** Because MLA already compresses all KV heads into a single shared latent vector \(\mathbf{c}_s\) per token, token-level top-\(k\) selection under MLA-MQA automatically shares every fetched KV entry across all query heads without needing NSA's 3-branch GQA grouping (`:74`).
- **Decoupled FP8 indexer + KL distillation enables frontier-scale sparse retrofitting:** Detaching the indexer input and supervising it purely via KL against main attention scores (`:108`) avoids the optimization instability of end-to-end discrete selection while preserving frontier reasoning and agentic RL scaling (`:144`, `:507`).
- **DeepSeek's architectural pivot from NSA to DSA:** Despite publishing NSA earlier in 2025, DeepSeek shipped DSA (token-level FP8 indexer over MLA) in V3.2 rather than NSA (3-branch block-sparse over GQA), signaling that MLA compatibility and continued-pretraining retrofittability outweighed NSA's block-compression design in production.

### What the Paper Does NOT Show

- **Sparse-vs-dense parity numbers are mostly qualitative/offloaded:** Section 2.2 (`:114-122`) reports no numerical table comparing V3.2-Exp and V3.1-Terminus, and Figure 3 (`:140`) gives dollar-cost curves without tabulated ms/tok or exact speedup ratios in prose. Exact indexer dimensions (\(H^I, d^I\)) are omitted from the paper and delegated to the inference code (`:74`).
- **Context length capped at 128K:** Over 20% of BrowseComp cases and long MCP-Mark trajectories overflow 128K and require external context-reset heuristics (`:511`, `:513`, `:655`). DSA's \(O(L^2)\) Lightning Indexer is not tested at 512K–1M tokens, where its quadratic term will eventually dominate.
- **No KV-cache capacity reduction:** DSA reduces attention FLOPs and KV-read bandwidth at decode, but the full MLA latent KV cache (plus indexer keys \(\mathbf{k}_s^I\)) must still be stored in memory.
- **Expensive retrofit budget:** Sparse adaptation required 943.7B tokens (`:108`), and there is no ablation comparing DSA against NSA, MoBA, or hybrid linear attention on the same checkpoint.
- **Token efficiency lag:** Authors explicitly note V3.2 / Speciale require substantially longer generation trajectories than Gemini-3.0-Pro (e.g., Codeforces 77k vs 22k tokens, Table 3 `:576-579`, `:601`, `:665`).

### Leads Worth Fetching

- DeepSeek-V3.2-Exp release notes / HuggingFace inference code (`https://huggingface.co/deepseek-ai/DeepSeek-V3.2-Exp/tree/main/inference`) for exact indexer hyperparameters (\(H^I, d^I\)) and V3.2-Exp vs V3.1-Terminus parity tables.
- `deepseek2024-v2` (MLA, arXiv:2405.04434) — foundational MLA latent KV compression that DSA builds on.
