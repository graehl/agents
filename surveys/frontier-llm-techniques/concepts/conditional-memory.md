# Conditional Memory (Scalable \(N\)-Gram Lookup Sparsity)

> A second axis of LLM sparsity—\(\mathcal{O}(1)\) deterministic lookup into massive static \(N\)-gram embedding tables—complementary to Mixture-of-Experts (MoE) conditional computation, enabling effective-depth gains, attention-capacity savings, and low-overhead host-DRAM offloading.

**Primary source (grounded fetch+read):**
- `cheng2026-engram` — *Conditional Memory via Scalable Lookup: A New Axis of Sparsity for Large Language Models* ([HTML](https://arxiv.org/html/2601.07372) · [PDF](https://arxiv.org/pdf/2601.07372) · [Code](https://github.com/deepseek-ai/Engram) · [reading note](../related-work/readings/cheng2026-engram.md))

---

## Core Concept & Contrast with Nearest Alternatives

Language modeling mixes two qualitatively different sub-tasks: dynamic compositional reasoning (suited to **conditional computation**, i.e., MoE) and local, stereotyped pattern/entity recall (multi-token named entities, idioms, formulaic phrases). Without a native lookup primitive, Transformers spend multiple early Attention + FFN layers reconstructing static associations (e.g., 6 layers to resolve "Diana, Princess of Wales" in PatchScopes; `cheng2026-engram`, Table 3).

**Conditional memory** (instantiated by **Engram**) adds constant-time \(\mathcal{O}(1)\) hashed \(N\)-gram embedding tables directly inside selected early/mid Transformer blocks, with four design elements that distinguish it from prior \(N\)-gram embedding scaling:
1. **Tokenizer compression:** A pre-computed surjective map \(\mathcal{P}: V \to V'\) (NFKC normalization, lowercasing, whitespace/diacritic folding) collapses surface-variant token IDs, shrinking DeepSeek-V3's 128k vocabulary by \(23.43\%\) (`cheng2026-engram`, §2.2, Appendix C).
2. **Multi-head hashing:** For suffix \(N\)-grams \(g_{t,n} = (x'_{t-n+1}, \dots, x'_t)\) (\(n \in \{2, 3\}\)), \(K=8\) multiplicative-XOR hash heads index prime-sized embedding tables \(\mathbf{E}_{n,k}\) and concatenate into \(\mathbf{e}_t \in \mathbb{R}^{d_{\text{mem}}}\).
3. **Context-aware gating + zero-init depthwise causal Conv1D:** Uses the layer's hidden state \(\mathbf{h}_t\) as Query against \(\mathbf{k}_t = \mathbf{W}_K \mathbf{e}_t\), \(\mathbf{v}_t = \mathbf{W}_V \mathbf{e}_t\) with RMSNorm on Q and K:
   \[
   \alpha_t = \sigma\!\left(\frac{\text{RMSNorm}(\mathbf{h}_t)^\top \text{RMSNorm}(\mathbf{k}_t)}{\sqrt{d}}\right), \qquad
   \mathbf{Y} = \text{SiLU}\!\left(\text{Conv1D}\!\left(\text{RMSNorm}(\alpha_t \cdot \mathbf{v}_t)\right)\right) + \alpha_t \cdot \mathbf{v}_t,
   \]
   suppressing hash-collision and polysemy noise before residual addition.
4. **Multi-branch (mHC) fusion & mid-layer placement:** Shares one embedding table and \(\mathbf{W}_V\) across \(M=4\) mHC branches with branch-specific \(\mathbf{W}_K^{(m)}\) fused into one FP8 GEMM, and places modules at layers 2 and 15 (rather than Layer 0) to balance early pattern offloading against contextualized gating queries and PCIe prefetch windows.

### Relation to Nearest Alternatives

| Method | Addressing | Placement | Key difference vs. Engram |
|---|---|---|---|
| **MoE** (e.g., DeepSeekMoE) | Runtime hidden-state router (dynamic) | Every FFN layer | Conditional *computation*; cannot prefetch ahead of routing; competes for GPU HBM |
| **OverEncoding** (Huang et al., 2025) | Token \(N\)-gram hash (deterministic) | Input Layer 0 (averaged w/ token embed) | Serializes lookup with input; no contextual gating; scales worse per parameter on MoE (`cheng2026-engram`, §3.2, §7) |
| **Dynamic parametric memory** (PKM, PEER, UltraMem/V2, Memory+) | Runtime hidden-state product-key lookup | Interior layers | Flexible semantic keys, but runtime addressing blocks deterministic host-DRAM prefetching |
| **Non-parametric RAG** (RETRO, REALM) | External corpus retrieval | Cross-attention / prompt | Editable external store, but high retrieval latency and external index maintenance |

---

## Effectiveness Grades

- **U-shaped Sparsity Allocation scaling law (MoE vs. Engram under iso-param / iso-FLOPs)** — **`single-source`**:
  - *Regime:* Compute budgets \(C = 2 \times 10^{20}\) (5.7B/568M active) and \(6 \times 10^{20}\) FLOPs (9.9B/993M active), sparsity ratio \(P_{\text{tot}}/P_{\text{act}} \approx 10\).
  - *Result:* Allocating \(20\%\text{--}25\%\) of inactive sparse parameters to Engram (\(\rho \approx 75\%\text{--}80\%\) MoE) beats pure MoE (\(\rho=100\%\)): at \(6\times 10^{20}\) FLOPs, val loss drops \(1.7248 \to 1.7109\) (\(\Delta = 0.0139\)); even \(\rho \approx 40\%\) matches pure MoE (`cheng2026-engram`, §3.1, Fig. 3 left).
- **Infinite-memory scaling vs. OverEncoding** — **`single-source`**:
  - *Regime:* Fixed 3B/568M-active MoE backbone, 100B tokens, sweeping Engram slots \(M \in [2.58\times 10^5, 1.0\times 10^7]\) (up to \(\approx 13\text{B}\) extra params).
  - *Result:* Strict log-linear power-law reduction in validation loss with steeper scaling efficiency than OverEncoding (`cheng2026-engram`, §3.2, Fig. 3 right).
- **Engram-27B vs. iso-parameter, iso-FLOPs MoE-27B** — **`single-source`**:
  - *Regime:* 30-layer MLA + mHC (\(M=4\)) backbone, 26.7B total / 3.8B active params, 262B tokens, Muon (backbone) + Adam \(5\times\) LR (Engram), 72 \(\to\) 55 routed experts reallocated to 5.7B Engram (\(\rho=74.3\%\)) at layers 2 & 15.
  - *Result:* Beats MoE-27B across all 27 evaluated metrics (`cheng2026-engram`, Table 1): Pile loss \(1.960 \to 1.950\), val loss \(1.634 \to 1.622\); knowledge (MMLU \(+3.0\), MMLU-Redux \(+3.4\), CMMLU \(+4.0\), C-Eval \(+4.7\), CCPM \(+7.5\)), general reasoning (BBH \(+5.0\), ARC-Challenge \(+3.7\), DROP \(+3.3\)), and code/math (HumanEval \(+3.0\), MATH \(+2.4\), GSM8K \(+2.2\), MGSM \(+2.6\)).
- **Long-context gains under iso-pretraining-loss & iso-FLOPs** — **`single-source`**:
  - *Regime:* 32K YaRN context extension (30B tokens) on MoE-27B (50k) vs. Engram-27B (41k, 46k iso-loss, 50k iso-FLOPs).
  - *Result:* At iso-loss (46k vs. 50k), LongPPL improves across all 4 domains (Book \(4.38 \to 4.19\), L-CoT \(14.16 \to 13.59\)) and RULER jumps on Multi-Query NIAH (\(84.2 \to 97.0\)), Variable Tracking (\(77.0 \to 87.2\), reaching \(89.0\) at 50k), and FWE (\(73.0 \to 98.6\)). Even at 82% pre-training compute (41k), Engram matches LongPPL and beats MoE on RULER (`cheng2026-engram`, Table 2).
- **Host-DRAM offloading overhead (100B Engram table)** — **`single-source`** (conservative dense-backbone benchmark only):
  - *Regime:* NVIDIA H800, `nano-vLLM`, 512 sequences of length \(\text{Uniform}(100,1024)\), 100B Engram table at block 2 entirely in host DRAM (no HBM Zipfian cache), overlapped with block 1 compute.
  - *Result:* \(1.9\%\) throughput drop on Dense-4B (\(9031.62 \to 8858.28\) tok/s) and \(2.8\%\) on Dense-8B (\(6315.52 \to 6140.02\) tok/s) (`cheng2026-engram`, Table 4).

---

## cheng2026-engram

- **Full reading note:** [cheng2026-engram.md](../related-work/readings/cheng2026-engram.md) · [HTML](https://arxiv.org/html/2601.07372) · [PDF](https://arxiv.org/pdf/2601.07372)
- **Mechanistic explanation of non-knowledge gains:** LogitLens shows systematically lower early-layer KL divergence to the final distribution, and linear CKA on Few-NERD named entities shows an upward off-diagonal shift where Engram-27B layer 5 aligns with MoE-27B \(\approx\) layer 12 (`cheng2026-engram`, §6.1, Fig. 4). Offloading local static reconstruction effectively deepens the backbone for reasoning and frees attention heads for global context.
- **Functional specialization (inference-time ablation):** Suppressing Engram at inference collapses factual benchmarks to \(29\text{--}44\%\) retained (TriviaQA \(29\%\)) while reading comprehension retains \(81\text{--}93\%\) (C3 \(93\%\)), confirming that Engram acts as the primary parametric knowledge store while attention handles context-grounded tasks (`cheng2026-engram`, §6.3, Fig. 6).
- **Ablation hierarchy (3B MoE, 100B tokens, §6.2 Fig. 5):** Single-layer placement peaks at Layer 2 (\(1.770\) vs. \(1.808\) baseline); splitting across Layers 2 & 6 reaches \(1.768\). Removing multi-branch (mHC) fusion, context-aware gating, or tokenizer compression causes the largest regressions; removing Conv1D is marginal; adding 4-grams slightly hurts at a fixed 1.6B budget.

---

## Contested, Negative, and Baseline-Sensitive Findings

- **Negative / regression results:**
  - **Engram-40B under-training regressions:** Scaling Engram from 5.7B to 18.5B (39.5B total) at a fixed 262B-token budget lowers loss further (\(1.622 \to 1.610\)) and improves most tasks, but *regresses* below Engram-27B on HumanEval (\(40.8 \to 38.4\)), MBPP (\(48.2 \to 46.2\)), C3 (\(63.6 \to 61.8\)), and MATH (\(30.7 \to 30.6\)) (`cheng2026-engram`, Table 1, §4.2).
  - **4-grams at 1.6B budget** slightly hurt vs. \(\{2,3\}\)-grams due to capacity dilution (`cheng2026-engram`, §6.2).
  - **OverEncoding** fails to yield meaningful gains on sparse MoE backbones even non-isoparametrically (`cheng2026-engram`, §7).
- **Baseline & system sensitivity:**
  - **Effect conditional on the mHC backbone:** All 27B/40B experiments, Engram and MoE arms alike, run on an mHC (\(M=4\)) backbone, and branch-specific gating is one of the top three ablation contributors; Engram's lift on a standard single-stream PreNorm or Block AttnRes backbone is unmeasured at 27B.
  - **Unmeasured training & realistic MoE-serving overheads:** Training All-to-All sharded embedding overhead is not benchmarked, and the \(<3\%\) host-DRAM offloading result uses a *dense* 4B/8B model at 512-sequence batch size (length 100–1024)—not low-batch decode or multi-GPU MoE+EP where PCIe/NVLink contention differs.
  - **Missing dynamic-memory baseline:** Competing dynamic-key memory networks (UltraMemV2, Memory+, PEER) are discussed in §7 but not benchmarked head-to-head.
  - **Internal citation discrepancy:** Abstract and §1 state MMLU \(+3.4\), whereas Table 1 and §4.2 show MMLU \(+3.0\) (\(57.4 \to 60.4\)) and MMLU-Redux \(+3.4\) (\(60.6 \to 64.0\)).
