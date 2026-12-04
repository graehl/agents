# Multi-Head Latent Attention (MLA)

> **Grounding:** Grounded (fetch+read of 3 primary full-text extracts).  
> **Primary sources:**
> - [DeepSeek-AI (2024) — DeepSeek-V2](https://arxiv.org/html/2405.04434) ([PDF](https://arxiv.org/pdf/2405.04434)) · Reading note: [`deepseek2024-v2.md`](../related-work/readings/deepseek2024-v2.md)
> - [Meng et al. (2025) — TransMLA](https://arxiv.org/html/2502.07864) ([PDF](https://arxiv.org/pdf/2502.07864)) · Reading note: [`meng2025-transmla.md`](../related-work/readings/meng2025-transmla.md)
> - [Geens & Verhelst (2025) — Hardware-Centric Analysis of MLA](https://arxiv.org/html/2506.02523) ([PDF](https://arxiv.org/pdf/2506.02523)) · Reading note: [`geens2025-mla-hardware.md`](../related-work/readings/geens2025-mla-hardware.md)

## Mechanism

Multi-Head Latent Attention (MLA) compresses the Key-Value cache into a single low-dimensional latent vector per token per layer while preserving multi-head expressivity via learned up-projections that can be algebraically **absorbed** into the query and output projections during autoregressive decode.

### 1. Low-Rank KV Joint Compression & Query Compression

For token hidden state \(\mathbf{h}_t \in \mathbb{R}^d\) (`deepseek2024-v2`, Eqs. 9–13, 37–47):

\[
\mathbf{c}_t^{KV} = W^{DKV}\mathbf{h}_t \in \mathbb{R}^{d_c}, \qquad
\mathbf{k}_t^C = W^{UK}\mathbf{c}_t^{KV}, \qquad
\mathbf{v}_t^C = W^{UV}\mathbf{c}_t^{KV}
\]

with \(d_c \ll n_h d_h\). Queries are optionally compressed via \(\mathbf{c}_t^Q = W^{DQ}\mathbf{h}_t \in \mathbb{R}^{d_c'}\), \(\mathbf{q}_t^C = W^{UQ}\mathbf{c}_t^Q\) to reduce training activation memory (this does not affect KV-cache size; DeepSeek-V2-Lite omits query compression). Post-compression RMSNorm layers and bottleneck scaling factors are applied to \(\mathbf{c}_t^Q, \mathbf{c}_t^{KV}\) to stabilize training.

### 2. Decoupled RoPE

Standard RoPE inserts a position-dependent rotation matrix between \(W^{UQ}\) and \(W^{UK}\) that does not commute, blocking weight absorption and forcing prefix keys to be recomputed at every decode step. MLA solves this by concatenating separate positional vectors—per-head RoPE queries \(\mathbf{q}_{t,i}^R = \operatorname{RoPE}(W^{QR}\mathbf{c}_t^Q) \in \mathbb{R}^{d_h^R}\) and a **single shared** RoPE key \(\mathbf{k}_t^R = \operatorname{RoPE}(W^{KR}\mathbf{h}_t) \in \mathbb{R}^{d_h^R}\)—onto the RoPE-free content vectors:

\[
\mathbf{q}_{t,i} = [\mathbf{q}_{t,i}^C;\, \mathbf{q}_{t,i}^R], \qquad
\mathbf{k}_{t,i} = [\mathbf{k}_{t,i}^C;\, \mathbf{k}_t^R], \qquad
\mathbf{o}_{t,i} = \sum_{j=1}^{t} \operatorname{Softmax}_j\!\left(\frac{\mathbf{q}_{t,i}^\top \mathbf{k}_{j,i}}{\sqrt{d_h + d_h^R}}\right)\mathbf{v}_{j,i}^C
\]

Only the boxed pair \([\mathbf{c}_t^{KV};\, \mathbf{k}_t^R]\) is cached, requiring \((d_c + d_h^R)l\) elements/token across \(l\) layers. With DeepSeek-V2/V3 defaults (\(n_h=128, d_h=128, d_c=512=4d_h, d_h^R=64=d_h/2\)), the KV cache is \(\frac{9}{2}d_h l\) elements/token—identical to GQA with `2.25` KV groups, or `1.76%` of 128-head MHA (`576` vs. \(2 n_h d_h = 32{,}768\) elements per token per layer).

### 3. Weight Absorption (Training vs. Decode Duality)

- **Training / Prefill (unabsorbed MHA-like mode):** Materialize \(\mathbf{k}_t^C, \mathbf{v}_t^C\) and run FlashAttention over asymmetric head dims (\(d_h + d_h^R = 192\) for Q/K, \(d_h = 128\) for V).
- **Autoregressive Decode (absorbed MQA-like mode):** By matrix associativity, absorb \(W_i^{UK}\) into the query side and \(W_i^{UV}\) into the output side:

\[
\hat{\mathbf{q}}_{t,i} = \left[(W_i^{UK})^\top \mathbf{q}_{t,i}^C;\, \mathbf{q}_{t,i}^R\right], \qquad
\hat{\mathbf{k}}_j = [\mathbf{c}_j^{KV};\, \mathbf{k}_j^R], \qquad
\mathbf{y}_t = W^O \left[W_1^{UV}\hat{\mathbf{o}}_{t,1}; \dots; W_{n_h}^{UV}\hat{\mathbf{o}}_{t,n_h}\right]
\]

All \(n_h\) query heads attend directly to the single shared cached vector \(\hat{\mathbf{k}}_j \in \mathbb{R}^{d_c + d_h^R}\), avoiding KV expansion.

### 4. Why MLA Subsumes GQA (Expressivity Hierarchy)

`meng2025-transmla` (Proposition 1, Appendix A) proves that at equal KV-cache size (\(2gd\) elements/token/layer) and equal query head count \(h\) (with unfactorized queries and omitting RoPE):

\[
\text{GQA} < \text{MLA}_{\text{Factorized}} < \text{MQA}_{\text{dim}=2gd}
\]

Any GQA layer is an exact special case of \(\text{MLA}_{\text{Factorized}}\) with \(r_{kv}=2gd\), \(W^{DKV}=[W^K; W^V]\), and sparse block-identity selector matrices for \(W_i^{UK}, W_i^{UV}\). Because general MLA learns dense up-projections, it synthesizes \(h\) distinct key/value projections from the shared latent rather than replicating \(g\) heads. Conversely, absorbed MLA is a rank-\(d\)-constrained special case of MQA with head dimension \(2gd\) (whose bilinear score matrix can have rank up to \(2gd\)).

### 5. Roofline, Arithmetic Intensity, and Systems Trade-Offs

- **Recompute (\(\texttt{MLA}_{\texttt{rc}}\)) vs. Reuse (\(\texttt{MLA}_{\texttt{ru}}\)) absorbed weights (`geens2025-mla-hardware`):** Precomputing and caching \(W_{\text{absorb}} = W_{\text{up}}^Q W_{\text{up}}^{K,\top}\) (\(\texttt{MLA}_{\texttt{ru}}\)) saves FLOPs but increases weight reads whenever \(D_{Q,l} D_{KV,l} > D_{Q,l} D_{QK} + D_{QK} D_{KV,l}\) (\(3\times\) larger for DeepSeek-V3's `1536×512` vs. `1536×128 + 128×512`). Recomputing \(W_{\text{up}}^Q W_{\text{up}}^{K,\top}\) on the fly (\(\texttt{MLA}_{\texttt{rc}}\)) minimizes off-chip DRAM traffic and raises decode operational intensity (OI), shifting attention toward the compute-bound regime—**provided** the intermediate product is fused on-chip and never spills to DRAM. Because both modes share identical weights, serving engines can switch dynamically by hardware roofline or energy target.
- **TP and kernel trade-offs:**
  - *Kernel complexity:* Training requires asymmetric QK/V FlashAttention kernels (`192` vs. `128`), and absorbed decode requires fused high-head-dim MQA kernels (`576`-dim K, `512`-dim V, e.g. FlashMLA) to avoid spilling intermediates to HBM.
  - *Tensor Parallelism (TP):* Unlike GQA (where \(g\) KV heads shard cleanly across up to \(g\) TP ranks, dividing KV cache per GPU by TP degree), MLA's single shared latent \(\mathbf{c}_t^{KV}\) cannot be sharded across TP ranks without either replicating the entire KV cache on every rank or paying an all-gather per layer. DeepSeek-V2 avoided TP in training (`16`-way PP + `8`-way EP + ZeRO-1 DP); grouped variants like Grouped Latent Attention (GLA, Zadouri et al. 2025) specifically target this TP bottleneck.

## Graded Effectiveness Claims

| Claim | Grade | Baseline, Benchmark & Regime |
|---|---|---|
| MLA matches or exceeds full MHA quality while cutting KV cache to 4%–14% | `single-source` (widely deployed in DeepSeek-V2/V3/R1, but controlled MHA ablation is DeepSeek-V2 Table 9) | Controlled MoE ablations (`deepseek2024-v2` Table 9): Small MoE (15.7B/2.4B active, 1.33T tokens, `14%` KV cache) beats MHA on BBH (`39.0` vs. `37.9`), MMLU (`50.0` vs. `48.7`), CMMLU (`53.4` vs. `52.3`), slight dip on C-Eval (`50.9` vs. `51.6`). Large MoE (247B/21.5B active, 420B tokens, `4%` KV cache) beats MHA on all four: BBH `50.7` vs. `46.6`, MMLU `59.0` vs. `57.5`, C-Eval `59.2` vs. `57.9`, CMMLU `62.5` vs. `60.7`. |
| DeepSeek-V2 (MLA + DeepSeekMoE + FP8 + 6-bit KV) boosts serving throughput `5.76×` and cuts KV cache `93.3%` | `benchmark-reported` (confounded) | vs. DeepSeek 67B dense on 8× H800 (`>50K tok/s` decode, `>100K tok/s` prefill). Confounded by MoE sparsity (21B vs. 67B active), FP8 weights, and 6-bit KV quantization; does not isolate MLA vs. GQA. |
| MLA is strictly more expressive than GQA at equal KV-cache size | `single-source` (theoretical proof with scope caveats) | `meng2025-transmla` Proposition 1 proves \(\text{GQA} < \text{MLA}_{\text{Factorized}} < \text{MQA}_{2gd}\) at KV size \(2gd\), assuming unfactorized queries, omitting RoPE from the core inequality, and allowing MLA extra projection parameters (\(W^{UK}, W^{UV}\)). |
| Post-training MHA-to-MLA conversion (TransMLA: RoRoPE + FreqFold + BKV PCA) recovers accuracy with 0.5B–6B tokens and accelerates vLLM decode | `single-source` | On LLaMA-2-7B (MHA, orig 6-bench avg `59.85`): `-68.75%` KV drops only `1.65` pts training-free (`58.20`) and recovers to `59.82` in 500M tokens; `-92.97%` KV recovers to `58.68` in 6B tokens and yields `4.0×`–`9.7×` (up to `10.6×` in Fig. 5) vLLM speedup at 8K context across 24GB–64GB GPUs. **Not** yet demonstrated end-to-end on a GQA checkpoint. |
| Absorbed MLA raises decode operational intensity and outperforms MHA across cache lengths on bandwidth-limited accelerators | `single-source` (analytical DSE simulation) | `geens2025-mla-hardware` (Stream simulator, `batch=1`, 400 GB/s DRAM, DeepSeek-V3 dims, no RoPE): \(\texttt{MLA}_{\texttt{rc}}\) beats \(\texttt{MHA}_{\texttt{l}}\) and \(\texttt{MHA}_{\texttt{s}}\) across typical compute-to-bandwidth ratios and maintains near-flat throughput across KV-cache sizes; all methods remain memory-bound at `batch=1` on commercial GPUs/SoCs. |

## Contested Points, Baseline Sensitivity & Negative Findings

- **Missing controlled MLA vs. GQA-at-matched-KV-budget pretraining ablation:** `deepseek2024-v2` ablates MHA vs. GQA-8 vs. MQA on 7B dense (Table 8) and MLA vs. MHA on MoE (Table 9), but never puts GQA in Table 9. Likewise, `geens2025-mla-hardware` omits GQA entirely, and `meng2025-transmla`'s headline Table 1 and vLLM speedups convert **MHA** models (SmolLM-1.7B, LLaMA-2-7B), not GQA models.
- **Active-parameter / stability confounds in Table 9:** In DeepSeek-V2's Large MoE ablation, MLA uses `21.5B` vs. `25.0B` active params (420B tokens, undertrained) and adds post-latent RMSNorms not present in the MHA baseline.
- **Energy trade-off reverses on low-TOPS/W hardware:** `geens2025-mla-hardware` finds that while \(\texttt{MLA}_{\texttt{rc}}\) maximizes decode throughput, its higher compute makes its energy efficiency sensitive to on-chip TOPS/W, whereas \(\texttt{MLA}_{\texttt{ru}}\) is more hardware-agnostic in energy.
- **Unverified long-context quality after TransMLA conversion:** Removing RoPE from `31/32` heads via RoRoPE + FreqFold is evaluated only on short-context commonsense benchmarks and WikiText-2 PPL, leaving long-context retrieval (NIAH/RULER) untested.

---

## deepseek2024-v2

- **Sources:** [arXiv HTML](https://arxiv.org/html/2405.04434) · [PDF](https://arxiv.org/pdf/2405.04434) · Reading note: [`../related-work/readings/deepseek2024-v2.md`](../related-work/readings/deepseek2024-v2.md)
- **Summary:** Introduces MLA (low-rank KV joint compression + query compression + decoupled RoPE + weight absorption + latent RMSNorms) inside DeepSeek-V2 (236B/21B active MoE, 8.1T tokens, 128K context via YaRN on \(\mathbf{k}_t^R\)) and DeepSeek-V2-Lite (15.7B/2.4B active). Controlled MoE ablations (Appendix D.2) show MLA beats MHA at 14% KV cache (16B MoE) and 4% KV cache (250B MoE). End-to-end serving on 8× H800 reaches `>50K tok/s` decode (`5.76×` DeepSeek 67B) with `93.3%` smaller KV cache, though confounded with MoE, FP8, and 6-bit KV quantization.

## meng2025-transmla

- **Sources:** [arXiv HTML](https://arxiv.org/html/2502.07864) · [PDF](https://arxiv.org/pdf/2502.07864) · Reading note: [`../related-work/readings/meng2025-transmla.md`](../related-work/readings/meng2025-transmla.md)
- **Summary:** Proves \(\text{GQA} < \text{MLA}_{\text{Factorized}} < \text{MQA}_{2gd}\) at fixed KV-cache size (Proposition 1, unfactorized Q, no RoPE) and introduces TransMLA to convert pretrained checkpoints into DeepSeek-compatible Absorb-ready MLA via head merging, RoPE-invariant orthogonal PCA (`RoRoPE` + `4D FreqFold`), and Balanced KV (`BKV`) joint PCA. Outperforms MHA2MLA training-free (`1.65` vs. `21.95`-pt drop on LLaMA-2-7B at `-68.75%` KV) and recovers near-baseline accuracy with `0.5B`–`6B` tokens while delivering `4×`–`10.6×` vLLM throughput gains at 8K context on LLaMA-2-7B (MHA). Lacks end-to-end GQA benchmark/speedup validation and long-context quality checks.

## geens2025-mla-hardware

- **Sources:** [arXiv HTML](https://arxiv.org/html/2506.02523) · [PDF](https://arxiv.org/pdf/2506.02523) · Reading note: [`../related-work/readings/geens2025-mla-hardware.md`](../related-work/readings/geens2025-mla-hardware.md)
- **Summary:** First hardware-centric roofline and Stream DSE modeling study of DeepSeek-V3 MLA (`batch=1` decode, omitting RoPE and GQA). Formalizes the runtime trade-off between recomputing absorbed weights on-chip (\(\texttt{MLA}_{\texttt{rc}}\): higher OI, lowest DRAM traffic, highest throughput when fused on-chip, energy sensitive to TOPS/W) and precomputing/reloading absorbed weights (\(\texttt{MLA}_{\texttt{ru}}\): lower compute, `3×` larger weight reads, wins on very compute-limited hardware). Shows MLA keeps decode throughput nearly invariant to KV-cache length unlike MHA, though batch-1 decode remains memory-bound on commercial accelerators.
