# Field map: frontier LLM architectural & training techniques

**Mode:** grounded (fetch \(\to\) full-text Markdown \(\to\) citation-verified).
**Coverage cutoff:** 2026-12-01.
**Manifest:** 22 primary papers in [related-work/papers.yaml](related-work/papers.yaml), all 22 fetched and read from committed full-text extracts (`related-work/extract/<key>/`) with committed per-paper reading notes (`related-work/readings/<key>.md`) and 9 concept pages (`concepts/*.md`).
**Cross-survey links:** Rather than duplicating extracts or maps already maintained in this repository, **looped / depth-recurrent transformers** are linked directly to [`surveys/looped-transformers/survey.md`](../looped-transformers/survey.md) (grounded through 2026-11-30) and [`surveys/looped-transformers/frontier.md`](../looped-transformers/frontier.md); **async RL / rollout-scheduling / training-systems efficiency** is linked to [`surveys/training-efficiency/survey.md`](../training-efficiency/survey.md) (grounded through 2026-10-10); and **activation-outlier suppression & static-activation quantization** (from-scratch Peri-LN/SSNorm/`HadaSmooth`/optimizer-PTQ effects and mobile NPU static INT8/INT4 PTQ/QAT) is linked to [`surveys/quantization-outlier-suppression/survey.md`](../quantization-outlier-suppression/survey.md) (grounded through 2026-12-30).
**Search scope & anchors:** Anchors — `dai2024-deepseekmoe`, `deepseek2024-v2`, `wang2024-lossfree`, `qiu2025-gated-attention`, `liu2025-moonlight-muon`, `xie2025-mhc`. OpenAlex forward-citation snowballing (both `cited_by_count:desc` and recent 2026 citers) plus targeted arXiv/web disconfirming searches through 2026-12-01.

---

## Architecture map at a glance

Frontier 2025–2026 LLMs have largely converged on a **sparse, low-KV-footprint, stability-hardened stack** — while diverging sharply on *how* they compress long-context state, route residuals, and optimize weights:

| Axis | Leading technique(s) | Main bottleneck addressed | Evidence grade (headline) | Concept page / cross-link |
| :--- | :--- | :--- | :--- | :--- |
| **MoE load balancing** | Loss-Free Balancing; Exact Quantile Balancing (EQB) + Normalized LEI | Auxiliary-loss gradient interference & local EP stragglers | Loss-Free `single-source` (ablation; production-adopted); EQB+LEI `single-source` | [moe-load-balancing.md](concepts/moe-load-balancing.md) |
| **MoE granularity** | Fine-grained experts (\(G \ge 4\)) + optional shared expert | Combinatorial specialization per active FLOP | Fine-grained `reproduced`; shared expert at high \(G\) `contested` | [fine-grained-moe.md](concepts/fine-grained-moe.md) |
| **Attention gating** | Post-SDPA headwise/elementwise sigmoid gate (`G1`) | Attention sinks, massive activations, LR spikes, YaRN extrapolation | `single-source` (sink removal corroborated on encoders) | [gated-attention.md](concepts/gated-attention.md) |
| **KV compression** | Multi-Head Latent Attention (MLA); TransMLA | HBM KV-cache capacity & decode memory bandwidth | vs. MHA `single-source`; vs. GQA **uncontrolled** in core papers | [mla.md](concepts/mla.md) |
| **Depth recurrence** | Looped Transformers (Huginn, Parcae, Ouro, LooM, MELT, Looped CED, MoLT) | Test-time / serial compute within a fixed weight & KV budget | `single-source` per variant (see sibling survey) | [../looped-transformers/survey.md](../looped-transformers/survey.md) |
| **Long-context compute/state** | Trainable sparse (NSA, MoBA, DSA) vs. 3:1 Hybrid Linear (Kimi Linear / KDA) | \(O(L^2)\) prefill & KV-cache growth at 128K–1M | DSA `externally-evaluated` (parity); NSA/MoBA/KDA `single-source` | [sparse-and-hybrid-attention.md](concepts/sparse-and-hybrid-attention.md) |
| **Residual topology** | Manifold-Constrained Hyper-Connections (mHC); Block Attention Residuals (AttnRes) | Single-stream bottleneck & PreNorm depth dilution | mHC `reproduced` (small) / `single-source` (27B); AttnRes `single-source` | [residual-topology.md](concepts/residual-topology.md) |
| **Conditional memory** | Engram (hashed \(N\)-gram lookup tables + context gate) | Spending early-layer compute simulating static factual/lexical lookup | `single-source` (measured only on an mHC backbone at 27B/40B) | [conditional-memory.md](concepts/conditional-memory.md) |
| **Training objective & recipe** | Sequential Multi-Token Prediction (MTP); online fine-grained FP8 | Representation density, speculative decode, H800 training cost | MTP `contested` (quality) / `single-source` (1.8\(\times\)–3\(\times\) decode); FP8 `contested` | [mtp-and-recipes.md](concepts/mtp-and-recipes.md) |
| **Optimizers** | Muon (WD + RMS match) & MuonClip (QK-Clip) | Pretraining FLOP efficiency & MLA attention-logit explosion | `contested` (pretrain win `reproduced` small; SFT/forgetting reverses at high TPR) | [optimizers.md](concepts/optimizers.md) |

---

## 1. MoE expert load balancing: Loss-Free & Quantile Balancing

- **Mechanism:** Replaces or supplements gradient-interfering GShard auxiliary losses with **token-independent per-expert routing biases** \(b_e\) applied only to top-\(K\) selection (not gating weights).
  - **Loss-Free Balancing** (`wang2024-lossfree`, deployed in `deepseek2024-v3`): updates \(b_e \leftarrow b_e + u \cdot \operatorname{sign}(e_e)\) after each step from expert load error \(e_e\).
  - **Quantile Balancing (QB)** (Jianlin Su, Feb 2026) and **Exact Quantile Balancing (EQB)** (`neitemeier2026-eqb`): eliminates the bias learning-rate hyperparameter \(u\) by setting \(b_e\) directly from the \(K/E\)-quantile of routing margins \(\tau_t - z_{t,e}\) (cutoff minus expert logit; the bottom 2.34% for \(K=6, E=256\)), then centering. EQB computes **exact global-batch BF16 quantiles** across data-parallel ranks via two-pass 8-bit radix selection (\(24\text{ MiB/step}\) across 48 layers, \(E=256\), independent of sequence length \(T\)).
  - **Normalized Load-Error Injection (LEI)** (`neitemeier2026-eqb`): because token-independent biases cannot prevent microbatch-level *local* expert-parallel imbalance, LEI injects bounded diagonal straight-through gradients \(\operatorname{grad}_{s_{t,e}} \mathrel{+}= \eta \widetilde{\rho}_e\) (with \(\tanh(\xi)/\xi\) bound) directly into router scores.
- **Nearest alternatives:** GShard batch-wise / sequence-wise auxiliary loss; Expert Choice routing (ruled out for autoregressive LMs due to future-token causality leakage — `reproduced` in `wang2024-lossfree` and `muennighoff2024-olmoe`).
- **Graded effectiveness:**
  - Loss-Free vs. GShard (\(\alpha=10^{-3}\)) with sigmoid routing (`wang2024-lossfree`, `single-source` ablation; adopted in production by `deepseek2024-v3`, whose own 228.7B ablation is same-lab, so the controlled gain is not independently reproduced): val PPL **9.50 vs. 9.56** at 1B/100B (\(\operatorname{MaxVio}_{\text{global}}\) 0.04 vs. 0.72) and **7.92 vs. 7.97** at 3B/200B (0.04 vs. 0.52). With softmax routing, gain narrows to 9.599 vs. 9.604.
  - EQB vs. rank-averaged QB (`neitemeier2026-eqb`, `single-source`, 7.5B/0.5B MoE, 16K ctx, 100B tok): worst-layer Global MaxVio **0.92 \(\to\) 0.74**, Local MaxVio **5.96 \(\to\) 5.38**, 6-benchmark English mean BPB **0.6782 \(\to\) 0.6570**.
  - EQB + Normalized LEI vs. EQB + GShard loss (`neitemeier2026-eqb`, `single-source`): at 100B tok, cuts worst-layer Local MaxVio to **3.52 vs. 4.71** (EQB + GShard) / **4.30** (EQB + norm. GShard) at lower BPB than either (0.6720 vs. 0.6853 / 0.6758), though above pure EQB's 0.6570 (Local MaxVio 5.38); at 500B tok (\(\eta=2\times 10^{-5}\)), cuts Local MaxVio **5.14 \(\to\) 4.15** against pure EQB (\(\eta=0\)) at 48.56% vs. 48.25% 4-benchmark accuracy.
- **Design decision changed:** Drop sequence-wise auxiliary loss in favor of bias-based global balancing (Loss-Free or EQB), and add a *bounded* local term (tiny seq-wise \(\alpha=10^{-4}\) or normalized LEI) only when EP microbatch skew hurts step time.
- **Details:** [concepts/moe-load-balancing.md](concepts/moe-load-balancing.md)

## 2. Fine-grained MoE experts & shared-expert isolation

- **Mechanism:** Splits each coarse FFN expert into \(G\) smaller experts (\(G \cdot E\) total, activating \(G \cdot K\) per token at fixed active FLOPs), exponentially increasing active-expert combinations \(\binom{GE}{GK}\). Optionally reserves \(K_s\) always-on **shared experts** to absorb common syntactic/world knowledge (`dai2024-deepseekmoe`).
- **Nearest alternatives:** Coarse top-2 MoE (GShard / Mixtral, \(G=1\)); ultra-fine 1-million-expert product-key routing (PEER); dense FFN.
- **Graded effectiveness:**
  - **Fine-grained segmentation (\(G \ge 4\)) vs. coarse MoE (\(G=1\)):** `reproduced` across `dai2024-deepseekmoe`, `krajewski2024-fgmoe-scaling`, and `muennighoff2024-olmoe`. DeepSeekMoE 2B (\(G=4\)) beats iso-FLOP GShard 2B (Pile 1.808 vs. 1.867) and matches GShard\(\times 1.5\); DeepSeekMoE 145B/22.2B active beats GShard 137B (MMLU 39.4 vs. 26.3). OLMoE ablations show 8(top-1) \(\to\) 32(top-4) yields ~10% MMLU/HellaSwag gain at 130B tokens, with diminishing returns (+1–2%) at 64(top-8). `krajewski2024-fgmoe-scaling` fits \(\mathcal{L}(N,D,G) = c + (gG^{-\gamma}+a)N^{-\alpha} + bD^{-\beta}\) (\(\gamma=0.58\)), finding \(G=1\) suboptimal at nearly all compute budgets and compute-optimal \(G\) rising with compute (`single-source`, Expert Choice routing).
  - **Shared experts at fine granularity:** `contested` (see § Contested results).
- **Design decision changed:** Default to fine-grained MoE (\(G=4\text{--}16\), e.g., 64–384 experts, top-6 to top-8) and keep layer 1 dense (`dai2024-deepseekmoe`, `muennighoff2024-olmoe`); treat shared experts as an architecture-specific choice rather than a free win at high \(G\), and budget for EP All-to-All overlap (DualPipe / COMET) as \(G\) grows.
- **Details:** [concepts/fine-grained-moe.md](concepts/fine-grained-moe.md)

## 3. Gated attention (post-SDPA gating)

- **Mechanism:** Multiplies the output of Scaled Dot-Product Attention (SDPA) — *before* the output projection \(W_O\) — by a query-dependent sigmoid gate: \(Y' = Y \odot \sigma(X W_\theta)\) (`G1`, `qiu2025-gated-attention`), either headwise (one scalar per head) or elementwise. Introduces non-linearity between the low-rank \(W_V W_O\) pair and query-dependent output sparsity that lets heads output near-zero without dumping probability mass onto token 0.
- **Nearest alternatives:** Pre-norm / Sandwich Norm / QK-Norm (stabilize logits/norms without removing sinks); softmax-1 / sink tokens; Differential Transformer; value gating (`G2`).
- **Graded effectiveness (`single-source` in `qiu2025-gated-attention`; sink removal corroborated on encoders):**
  - On 15A2B MoE (400B tok, GQA \(q=32, k=4\)): `G1` beats all other positions (`G2`–`G5`) and param-expanded baselines. **Headwise `G1`** adds only **+1.6M params (<0.01%)** and **<2% wall-time** for PPL **6.026 \(\to\) 5.792**, MMLU **58.79 \(\to\) 60.05**, GSM8K **52.92 \(\to\) 54.44**; **elementwise `G1`** (+201M) reaches **5.761 / 60.82 / 55.27**.
  - **Sink & massive-activation elimination:** First-token attention share drops **46.7% \(\to\) 4.8%** (elementwise) / **7.3%** (headwise); max activation drops **1053 \(\to\) 94 / 98**.
  - **LR tolerance & YaRN extrapolation (1.7B dense, elementwise `G1`):** Converts LR \(8\times 10^{-3}\) on 48L/1T (where baseline diverges and Sandwich Norm merely stabilizes without beating LR \(4\times 10^{-3}\)) into PPL **7.078** vs. baseline's best **7.363**. Training-free YaRN \(32\text{K}\to 128\text{K}\) on RULER jumps **31.65 \(\to\) 58.82** at 128K.
- **Design decision changed:** Add a headwise `G1` sigmoid gate after SDPA as a near-zero-cost default for **from-scratch pretraining** of standard GQA Transformers — especially deep stacks, MoE, long-context YaRN targets, and activation-quantized deployments (adopted in Qwen3-Next / Qwen3.5). Do **not** assume naive post-hoc CPT grafting onto an already-converged checkpoint works (near-identity init stays trapped in the pretrained sink basin, and raw L1 sparsity is absorbed by \(W_O\) rescaling); validate before assuming additive gains alongside MLA or QK-Norm (untested in `qiu2025-gated-attention`).
- **Details:** [concepts/gated-attention.md](concepts/gated-attention.md)

## 4. Multi-Head Latent Attention (MLA)

- **Mechanism:** Jointly projects each token's KV representation into a single low-rank latent vector \(\mathbf{c}_t^{KV} \in \mathbb{R}^{d_c}\) (\(d_c \ll n_h d_h\), e.g. 512) and caches only \(\mathbf{c}_t^{KV}\) plus a small **decoupled RoPE** shared key \(\mathbf{k}_t^R \in \mathbb{R}^{d_h^R}\) (\(d_h^R = 64\)) (`deepseek2024-v2`). During decode, up-projection matrices \(\mathbf{W}^{UK}, \mathbf{W}^{UV}\) are **absorbed** into \(\mathbf{W}^Q\) and \(\mathbf{W}^O\) so full keys/values are never materialized from HBM.
- **Nearest alternatives:** Grouped-Query Attention (GQA) / Multi-Query Attention (MQA); cross-layer KV sharing (CLA / YOCO); hybrid linear attention (`kimi2025-linear`).
- **Graded effectiveness:**
  - **MLA vs. MHA (`deepseek2024-v2`, `single-source`):** On 16B MoE (1.33T tok) at **14% KV cache**, MLA beats MHA (BBH 39.0 vs. 37.9, MMLU 50.0 vs. 48.7); on 250B MoE (420B tok) at **4% KV cache**, MLA beats MHA (BBH 50.7 vs. 46.6, MMLU 59.0 vs. 57.5). End-to-end DeepSeek-V2 93.3% KV cut / 5.76\(\times\) throughput is `benchmark-reported` (confounded with MoE + FP8 + 6-bit KV quant).
  - **Post-hoc conversion (`meng2025-transmla`, `single-source`):** Proves \(\text{GQA} < \text{MLA}_{\text{Factorized}} < \text{MQA}_{2gd}\) at matched KV size \(2gd\) (ignoring RoPE and allowing extra projection parameters). Converts MHA LLaMA-2-7B via `RoRoPE + FreqFold + BKV PCA` to **-68.75% KV** in 500M tokens (6-bench avg 59.82 vs. 59.85 orig) and **-92.97% KV** in 6B tokens (58.68), yielding **4.0\(\times\)–9.7\(\times\)** (up to 10.6\(\times\)) vLLM 8K speedup.
  - **Hardware roofline (`geens2025-mla-hardware`, `single-source`):** Analytical DSE (DeepSeek-V3 dims, `batch=1`) shows MLA stays memory-bound on commercial GPUs but flat across sequence length; recompute-on-chip (\(\texttt{MLA}_{\texttt{rc}}\)) beats precompute/reuse (\(\texttt{MLA}_{\texttt{ru}}\)) only when fused kernels (e.g. FlashMLA) prevent the \(3\times\)-larger absorbed weights from spilling to DRAM.
- **Design decision changed:** Choose MLA over MHA for long-context, high-batch decode serving when you can afford custom fused kernels (FlashMLA) and handle single-latent TP replication; note that controlled MLA vs. GQA pretraining/serving ablations remain missing from these primary papers (see § Baseline sensitivity).
- **Details:** [concepts/mla.md](concepts/mla.md)

## 5. Looped & depth-recurrent transformers (cross-survey link)

- **Mechanism:** Reuses a shared \(k\)-layer block \(n\) times per token (within-token recurrence: Universal Transformers, Huginn, Parcae, Ouro) or feeds deeper completed states from strict prefix positions \(j < t\) back into shallow layers (cross-token feedback: Feedback Transformer, MoLT-KV), optionally paired with learned or post-hoc adaptive halting (PonderNet, Ouro Q-exit, AdaPonderLM) and fixed-size persistent KV rules (Huginn ring buffer, LooM write-once, KV Replay, MELT single-bank, Looped CED).
- **Nearest alternatives:** Untied deeper stacks at matched memory; explicit chain-of-thought (CoT) tokens; cross-layer KV sharing (LCKV / CLA).
- **Graded summary (full evidence & citations in [`../looped-transformers/survey.md`](../looped-transformers/survey.md)):**
  - Extra loops can trade inference FLOPs for lower CE / stronger math & code scores at fixed weights (`single-source` across Huginn, Parcae, LooM, MoLT), **provided** persistent KV does not grow with loop count.
  - **Key caveats:** (1) Random-depth training can *hurt* at the smallest inference budget (LooM 6-call random-depth CE 3.1941 vs. 3.0506 single-pass); (2) U-MoLT at 700M reached OLMo3's 400B-token CE at 232.8B tokens but used \(2.01\times\) FLOPs/token (~17% more training FLOPs); (3) early logit exit saves recurrent compute only when serving skips deeper KV writes (AdaPonderLM ~10% inference compute cut); (4) adaptive halting creates **mid-trajectory resumability hazards** under async RL weight updates ([`../training-efficiency/survey.md`](../training-efficiency/survey.md)).
- **Open comparisons & voids:** [`../looped-transformers/frontier.md`](../looped-transformers/frontier.md) (matched peak-GPU-memory curves vs. untied/CLA baselines; decoupled logit-readout vs. KV-writer depth).

## 6. Trainable sparse & hybrid linear attention

- **Mechanism:** Two distinct strategies for breaking \(O(L^2)\) long-context attention:
  1. **Trainable sparse attention** (retains full KV cache in HBM, cuts compute & decode HBM *reads*): **NSA** (`yuan2025-nsa`, 3-branch GQA block-sparse: compressed + top-\(k\) selected + sliding window); **MoBA** (`lu2025-moba`, parameter-free MoE block routing over KV chunks); **DSA** (`deepseek2025-v32`, detached FP8 Lightning Indexer selecting top-\(k=2048\) tokens on MLA-MQA, trained via KL distillation).
  2. **Hybrid linear / recurrent attention** (cuts KV cache *capacity* in HBM via fixed-size state matrices): **Gated DeltaNet** (`yang2024-gated-deltanet`, scalar decay + delta-rule update); **Kimi Linear / KDA** (`kimi2025-linear`, channel-wise diagonal decay + DPLR delta rule in a **3:1 KDA : NoPE-MLA** hybrid).
- **Nearest alternatives:** Dense FlashAttention-3 / MLA; inference-only KV eviction (Quest, H2O — inferior to native sparse training in `yuan2025-nsa`); pure SSMs (Mamba-2).
- **Graded effectiveness:**
  - **DSA (`deepseek2025-v32`):** `externally-evaluated` parity with dense DeepSeek-V3.1-Terminus on ChatbotArena (Nov 2025) and +4 pts on AA-LCR after 943.7B sparse continued pretraining; `benchmark-reported` frontier RL (93.1 AIME 2025, 73.1 SWE-bench Verified). Capped at 128K; indexer itself remains \(O(L^2)\).
  - **NSA (`yuan2025-nsa`, `single-source`):** 27B/3B MoE beats Full Attn on LongBench (0.469 vs. 0.437) and general avg (0.456 vs. 0.443); 9.0\(\times\) fwd / 6.0\(\times\) bwd at 64K vs. *Triton* FA2 (decode 11.6\(\times\) is analytical KV-volume, not measured TPOT).
  - **MoBA (`lu2025-moba`, `single-source`):** Matches Full Attn on Llama-3.1-8B\(\to\)1M (RULER@128K 0.7818 vs. 0.7849), 6.5\(\times\) fwd at 1M — but **prefill-only** (reverts to full attention at decode) and requires full-attention top layers (last 3/32) to prevent SFT/trailing-token degradation.
  - **Kimi Linear (`kimi2025-linear`, `single-source`):** At matched 48B/3B-active / 1.4T tokens, beats full MLA and GDN-H across base (MMLU-Pro 51.0 vs. 47.2 / 47.9), SFT (GPQA-Diamond 62.1 vs. 57.1 / 58.6), 128K long-context (54.5 vs. 52.2 / 51.2), and Math RLVR, while cutting KV cache **75%** and speeding 1M decode **2.3\(\times\) (batch=1) / 6.3\(\times\) (batch-scaled)**.
- **Design decision changed:** If you need **KV memory capacity reduction** for high-batch 128K–1M serving/RL rollouts, use a **3:1 channel-gated linear + NoPE-MLA hybrid** (Kimi Linear), accepting that recurrent states cannot be spliced across async-RL policy versions ([`../training-efficiency/survey.md`](../training-efficiency/survey.md)). If you must retrofit an existing dense MLA checkpoint for lower long-context FLOPs without changing KV architecture, use **DSA**.
- **Details:** [concepts/sparse-and-hybrid-attention.md](concepts/sparse-and-hybrid-attention.md)

## 7. Residual-stream topology: mHC & Attention Residuals

- **Mechanism:** Attacks the fixed single-stream PreNorm residual \(h_l = h_{l-1} + f_l(h_{l-1})\), which suffers from \(O(L)\) norm growth and early-layer dilution:
  - **mHC** (`xie2025-mhc`): widens the residual stream by \(n=4\times\) (Hyper-Connections) and projects the \(n\times n\) residual mixing matrix onto the **Birkhoff polytope** (doubly stochastic matrices) via \(t_{\max}=20\) Sinkhorn-Knopp iterations, restoring identity-preserving norm bounds.
  - **Attention Residuals (`AttnRes` / `Block AttnRes`)** (`kimi2026-attnres`): replaces uniform additive accumulation across depth with **depth-wise softmax attention** over preceding layer outputs (or \(N \approx 8\) block summaries in Block AttnRes) using learned per-layer pseudo-queries.
- **Nearest alternatives:** Standard PreNorm / DeepNorm; unconstrained Hyper-Connections (HC); static cross-layer weighted sums (`DenseFormer`).
- **Graded effectiveness:**
  - **mHC (`xie2025-mhc`):** `single-source` at 27B/4.14B MoE (262B tok) — cuts training loss by **-0.021**, eliminates HC's 12k-step spike (composite Amax Gain \(\approx 3000 \to 1.6\)), and lifts BBH **43.8 \(\to\) 51.0**, DROP **47.0 \(\to\) 53.9**, GSM8K **46.7 \(\to\) 53.8**, MMLU **59.0 \(\to\) 63.4** at **6.7% training wall-time overhead** (with custom TileLang fused kernels). `reproduced` at 194M–528M active scale (`mHC-lite`) in `kimi2026-attnres`.
  - **Block AttnRes (`kimi2026-attnres`, `single-source`):** Matches a **1.25\(\times\)-compute** PreNorm baseline in 194M–528M scaling laws and ties `mHC(-lite)` at 528M active (1.693 vs. 1.694 vs. baseline 1.719) at much lower residual I/O (**\(5.5d\)** vs. \(34d\) unfused mHC). On 48B/3B Kimi Linear (1.4T tok), beats or ties baseline on all 15 tasks (GPQA-Diamond **36.9 \(\to\) 44.4**, Math **53.5 \(\to\) 57.1**, HumanEval **59.1 \(\to\) 62.2**) at **<4% training PP overhead** and **<2% inference latency overhead**.
- **Design decision changed:** Prefer **Block AttnRes (\(N \approx 8\))** when systems simplicity and low residual memory I/O matter (no custom TileLang kernels or \(4\times\) wide stream); consider **mHC** when you already have fused residual-stream kernels and want parallel intra-layer state lanes. Whether mHC and Block AttnRes compose additively is untested.
- **Details:** [concepts/residual-topology.md](concepts/residual-topology.md)

## 8. Conditional memory: Engram

- **Mechanism:** Introduces **\(O(1)\) static lookup sparsity** orthogonal to MoE's conditional computation (`cheng2026-engram`). Compresses token IDs via a surjective lexical normalization, hashes local \(N\)-grams (\(N=2,3\)) via multi-head hashing into massive embedding tables, and fuses retrieved vectors into hidden states via a **context-aware scalar gate** + depthwise conv.
- **Nearest alternatives:** MoE routed experts (dynamic compute); PEER / UltraMem (hidden-state-keyed memory layers that cannot be prefetched from token IDs alone); RAG.
- **Graded effectiveness (`single-source`, `cheng2026-engram`):**
  - **U-shaped Sparsity Allocation law:** At \(P_{\text{tot}}/P_{\text{act}} \approx 10\), allocating **20%–25%** of sparse parameters to Engram and **75%–80%** to MoE minimizes validation loss (1.7248 \(\to\) 1.7109 at \(6\times 10^{20}\) FLOPs).
  - **Engram-27B vs. iso-param/iso-FLOP MoE-27B (262B tok, on mHC \(M=4\) + MLA + Muon):** Wins all 27 metrics — MMLU **57.4 \(\to\) 60.4** (+3.0; MMLU-Redux +3.4), BBH **50.9 \(\to\) 55.9** (+5.0), HumanEval +3.0, MATH +2.4; 32K Multi-Query NIAH **84.2 \(\to\) 97.0**. CKA shows layer 5 of Engram-27B aligns with ~layer 12 of MoE-27B (freeing early layers from local pattern reconstruction).
  - **Host-DRAM offloading:** Deterministic token-ID addressing allows prefetching a 100B-param table from CPU DRAM over PCIe with only **1.9%–2.8%** throughput loss on H800 (Dense-4B/8B, batch 512).
- **Design decision changed:** Offload static lexical/factual memorization to hashed \(N\)-gram lookup tables (20–25% of sparse budget) when host DRAM is cheap and early-layer depth is precious — but verify standalone lift without mHC and at small serving batch sizes first (see § Baseline sensitivity).
- **Details:** [concepts/conditional-memory.md](concepts/conditional-memory.md)

## 9. Multi-Token Prediction (MTP) & frontier integration recipes

- **Mechanism:** Augments next-token prediction with auxiliary future-token prediction heads — either **parallel independent heads** (`gloeckle2024-mtp`, \(n=4\), sequential per-head backward for \(O(V+d)\) logit memory) or a **sequential causal chain** (`deepseek2024-v3`, \(D=1\) shared embedding + lightweight Transformer block feeding into next-token prediction), serving both as a training signal and as built-in self-speculative drafting at inference.
- **Nearest alternatives:** Standard NTP; external speculative drafters (EAGLE-3 / DFlash — see [`../training-efficiency/survey.md`](../training-efficiency/survey.md) for RL online draft co-training).
- **Graded effectiveness:**
  - **Self-speculative decode speedup:** `single-source` per variant, consistent direction — `gloeckle2024-mtp` achieves **3.05\(\times\)** on code / **2.74\(\times\)** on Wikipedia (7B `n=4`, greedy, batch 42); `deepseek2024-v3` achieves **85%–90%** 2nd-token acceptance \(\to\) **1.8\(\times\) TPS** (\(D=1\)).
  - **Pretraining quality:** `contested` — helps code at \(\ge\)7B–13B (`gloeckle2024-mtp` MBPP +4.5 pp at 13B; `deepseek2024-v3` HE +9.2 pp on 229B MoE), but hurts <1B models, regresses on NL MC/NLL benchmarks in `gloeckle2024-mtp`, dips MMLU -0.9 pp in `deepseek2024-v3`, and was dropped from `liu2025-moonlight-muon` for yielding *"no significant benefits to pretraining"*.
  - **Frontier FP8 training (`deepseek2024-v3` vs. `kimi2025-k2`):** `contested` — DeepSeek-V3 trains 671B/37B on 14.8T tokens in **2.664M H800 GPU-h** with online 1\(\times\)128 act / 128\(\times\)128 wt FP8-E4M3 + CUDA-core FP32 promotion (<0.25% rel. loss error vs. BF16 measured up to 230B / ~0.9T tokens; no BF16 control at 671B), whereas Kimi K2 rejected FP8 GEMM compute due to degradation risks (keeping FP8 only for stored activations) and rejected DualPipe due to \(2\times\) parameter memory at >1T scale.
- **Design decision changed:** Adopt sequential \(D=1\) MTP primarily for **free built-in 1.8\(\times\) speculative decoding** (with code/reasoning upside at \(\ge\)10B+ scale), not as a guaranteed general NL perplexity win.
- **Details:** [concepts/mtp-and-recipes.md](concepts/mtp-and-recipes.md)

## 10. Matrix-orthogonalized optimizers: Muon & MuonClip

- **Mechanism:** Replaces AdamW on 2D hidden weight matrices with **Newton-Schulz (NS) orthogonalization** (\(N=5\) bf16 iterations) of the momentum buffer, approximating spectral-norm steepest descent (`liu2025-moonlight-muon`). Requires three scaling stabilizers: (1) decoupled weight decay (\(\lambda=0.1\)), (2) shape-aware RMS update matching (\(0.2\sqrt{\max(A,B)}\)), and (3) **QK-Clip (`MuonClip`)** (`kimi2025-k2`), which rescales unshared MLA query/key head weights whenever per-head max attention logit \(S_{\max}^h > \tau\). Non-matrix weights stay on AdamW.
- **Nearest alternatives:** AdamW; SOAP / Shampoo; QK-Norm (for MHA/GQA where K is materialized).
- **Graded effectiveness:**
  - **Pretraining loss & compute efficiency:** `reproduced` at small scale, `contested` on scaling persistence — `liu2025-moonlight-muon` reports **~52% FLOPs** vs. AdamW on dense 399M–1.5B (compute-optimal) and 10/11 benchmark wins on 3B/16B MoE at 1.2T (HE +7.9 pp, MATH +3.7 pp; BBH -2.1 pp) at **50% optimizer-state memory**. `kimi2025-k2` trains 1.04T/32.6B on 15.5T tokens with **zero loss spikes** (QK-Clip self-deactivates after 70k steps, no matched AdamW control).
  - **Downstream fine-tuning / forgetting reversal (`li2026-muon-adamw-reversal`, `single-source`):** Across ~600 pretraining and 29,000 fine-tuning runs (30M–600M dense OLMo, 150M–154B DCLM tokens), **AdamW overtakes Muon on the learning–forgetting Pareto frontier** beyond a crossover token–parameter ratio (TPR) that **shrinks with model size** (**320 TPR at 30M \(\to\) 10 TPR at 600M** on StackMathQA), even though Muon keeps lower pretraining loss. Explained by AdamW's higher **Margin-to-Spread Ratio (MSR)** (\(\rho^{\mathrm{GD}}/\rho^{\mathrm{Muon}} \to 3\pi/8 \approx 1.18\)).
- **Design decision changed:** MuonClip is proven for spike-free 1T MLA pretraining with half the optimizer memory, **but** do not select Muon on pretraining loss alone for heavily over-trained models destined for SFT — evaluate post-training learning–forgetting (or test Muon\(\to\)AdamW cooldown switching) and avoid mixing Muon/AdamW blindly across pretrain and SFT (`liu2025-moonlight-muon`).
- **Details:** [concepts/optimizers.md](concepts/optimizers.md)

---

## Composition & interaction matrix

Techniques do not compose freely; verified interactions from our corpus:

- **MLA + QK-Norm \(\to\) incompatible:** MLA never materializes full keys during absorbed inference, blocking standard QK-Norm; scaling Muon on MLA therefore requires **QK-Clip** (`kimi2025-k2`) or gated attention (`qiu2025-gated-attention`, untested with MLA).
- **Engram + mHC:** Engram's 27B/40B headline wins sit on an mHC (\(M=4\)) backbone with branch-specific gating as a top-3 ablation driver (`cheng2026-engram`).
- **Hybrid linear attention (KDA) + RoPE \(\to\) harmful:** Adding RoPE to Kimi Linear's MLA layers drops 128K avg from **54.5 \(\to\) 51.8** (RULER 84.3 \(\to\) 78.8); **NoPE** on the periodic full-attention layers is strictly better (`kimi2025-linear`).
- **Hybrid linear / Looped + AsyncRL \(\to\) resumability hazard:** Fixed-size recurrent states (KDA/GDN) cannot be spliced across async-RL policy versions without full re-prefill, and adaptive halting in looped models shifts suffix depth on weight updates ([`../training-efficiency/survey.md`](../training-efficiency/survey.md)).
- **Fine-grained MoE + AsyncRL \(\to\) routing drift:** Discrete top-\(K\) flips between sampler and learner require Routing Replay ([`../training-efficiency/survey.md`](../training-efficiency/survey.md)).

---

## Contested results

1. **Shared experts at fine MoE granularity:** `dai2024-deepseekmoe` claims shared experts improve specialization, but only ablated 0 vs. 1 shared expert at *coarse* GShard granularity (16 experts, top-2); at 32/64 experts it never tested 0 shared. `muennighoff2024-olmoe` directly ablated 0 shared (32 routed, top-4: 35,960 combos) vs. 1 shared + 31 routed (top-3: 4,495 combos) and found shared experts performed **slightly worse**.
2. **Muon vs. AdamW at scale & after fine-tuning:** `liu2025-moonlight-muon` reports ~2\(\times\) compute-optimal pretraining efficiency and 10/11 MoE wins at 1.2T; `li2026-muon-adamw-reversal` finds AdamW overtakes Muon on the SFT learning–forgetting frontier above a shrinking crossover TPR (10 TPR at 600M). Both `liu2025-moonlight-muon` and `li2026-muon-adamw-reversal` show strong pretrain–SFT optimizer coupling.
3. **mHC doubly stochastic mixing vs. simpler multi-stream variants:** `xie2025-mhc` uses 20 Sinkhorn-Knopp iterations; `yang2026-mhc-lite` and a Zhihu critique cited in `kimi2026-attnres` argue simpler or identity residual mixing retains most of the gain, contesting whether the Birkhoff projection itself or the widened state drives quality.
4. **Multi-Token Prediction (MTP) pretraining quality:** Helps code at \(\ge\)7B–13B (`gloeckle2024-mtp`, `deepseek2024-v3`) but regresses on NL MC/NLL (`gloeckle2024-mtp`), dips MMLU -0.9 pp (`deepseek2024-v3`), and was dropped from `liu2025-moonlight-muon` for no significant pretraining benefit.
5. **Scalar-decay Gated DeltaNet hybrids at long context:** `yang2024-gated-deltanet` shows GDN-H beating Transformer++ at 1.3B/100B, but at 48B/1.4T `kimi2025-linear` finds GDN-H falls *below* full MLA on 128K long-context (51.2 vs. 52.2) and that GDN's Swish gate underperforms Sigmoid (5.81 vs. 5.65 PPL).
6. **FP8 GEMM training at frontier scale:** `deepseek2024-v3` validates online fine-grained FP8 (<0.25% rel. loss error vs. BF16 up to 230B / ~0.9T tokens; the 671B run completed in FP8 without a BF16 control), whereas `kimi2025-k2` rejected FP8 GEMM compute due to preliminary degradation risks.
7. **Sparse upcycling crossover:** `muennighoff2024-olmoe` finds from-scratch MoE catches an upcycled over-trained 1B dense model in 500B tokens (25% of dense compute vs. 120% in Komatsuzaki et al. 2022).

## Negative / quiet results

- **Expert Choice causality leakage (`wang2024-lossfree`, `muennighoff2024-olmoe`):** Provable \(\ge K\log_2((1-R)/R)\) bits/token future-token leakage per layer (>50 bits/token across 9 layers) causing ~10% fake loss drop that vanishes under cross-chunk shuffling.
- **Unconstrained Hyper-Connections (`xie2025-mhc`):** Explode to \(\approx 3000\times\) composite Amax gain with a 12k-step loss/gradient spike at 27B.
- **Static / local / multi-head depth residuals (`kimi2026-attnres`):** `DenseFormer` gives zero gain over PreNorm (1.767 vs. 1.766); sliding-window depth attention (`W=1+8`) barely moves (1.764); multi-head Block AttnRes (`H=16`) hurts (1.752 vs. 1.746).
- **Non-`G1` attention gating & residual clipping (`qiu2025-gated-attention`):** `G3`/`G4`/`G5` gating is ineffective; value gating (`G2`) cuts massive activations without removing attention sinks (29.7% first-token share); naive residual clipping fails to match `G1`'s LR \(8\times 10^{-3}\) stability.
- **Block-wise 128\(\times\)128 FP8 Dgrad (`deepseek2024-v3`):** Diverges on 16B MoE around 300B tokens; 1\(\times\)128 tile granularity is required for activations.
- **Muon-SFT on AdamW base models (`liu2025-moonlight-muon`):** Loses to AdamW-SFT on all 4 benchmarks on Qwen2.5-7B (GSM8K 85.8 vs. 89.8).
- **Unbounded score-side local MoE balancing under SWA (`neitemeier2026-eqb`):** Both GShard and unbounded LEI trigger runaway SWA attention logit LSE; the \(\tanh(\xi)/\xi\) bound is required.
- **`OverEncoding` on MoE & 4-gram Engram (`cheng2026-engram`):** `OverEncoding` yields no meaningful gain on sparse MoE; 4-grams slightly hurt Engram at 1.6B; Engram-40B regresses slightly below Engram-27B on HumanEval/MBPP/MATH (under-trained at 262B tokens).
- **Quiet lab pivots:** DeepSeek pivoted from 3-branch GQA **NSA** to token-level **DSA** on MLA for V3.2 (`deepseek2025-v32`); Moonshot pivoted from prefill-only **MoBA** to 3:1 **Kimi Linear** for decode-heavy RL/agent workloads (`kimi2025-linear`).

## Baseline sensitivity

- **No controlled MLA vs. GQA pretraining or serving ablation in the core MLA corpus:** `deepseek2024-v2` puts GQA only in Table 8 (7B dense) and MLA only in Table 9 (MoE vs. MHA); `geens2025-mla-hardware` omits GQA and RoPE; `meng2025-transmla` frames its 10.6\(\times\) speedup as vs. GQA in the intro, but the benchmarked conversions (SmolLM-1.7B, LLaMA-2-7B) are **MHA** models.
- **No head-to-head between EQB and Loss-Free Balancing:** `neitemeier2026-eqb` compares EQB against rank-averaged QB and GShard, never against `wang2024-lossfree`'s sign-update bias controller; furthermore, *pure* EQB beats EQB+LEI on BPB at 100B tokens (0.6570 vs. 0.6720), reversing only at 500B.
- **Batch-wise vs. sequence-wise aux-loss (`deepseek2024-v3` §4.5.3):** DeepSeek-V3's headline Loss-Free gain is against *sequence-wise* aux-loss; on 1B/3B MoE, *batch-wise* aux-loss matches Loss-Free validation loss identically (2.253 vs. 2.253; 2.080 vs. 2.080).
- **Engram's gain is conditional on mHC (`cheng2026-engram`):** The 27B/40B Engram and MoE arms share an mHC (\(M=4\)) backbone, so their contrast estimates Engram's effect on that backbone; branch-specific gating is a top-3 ablation factor, and whether the gain transfers to a single-stream backbone at 27B is unmeasured. Also note an internal paper discrepancy: Abstract/§1 report MMLU +3.4, while Table 1 & §4.2 show MMLU +3.0 (57.4 \(\to\) 60.4) and MMLU-Redux +3.4 (60.6 \(\to\) 64.0).
- **NSA's Triton FA2 baseline (`yuan2025-nsa`):** 9.0\(\times\)/6.0\(\times\) speedups are measured against *Triton* FlashAttention-2, not CUDA FlashAttention-2/3; 11.6\(\times\) decode speedup is analytical KV volume, not measured TPOT.
- **Kimi K2 & AttnRes missing scale controls:** `kimi2025-k2` has no matched AdamW control at 53B or 1T; `kimi2026-attnres` has no mHC control at 48B/1.4T.
