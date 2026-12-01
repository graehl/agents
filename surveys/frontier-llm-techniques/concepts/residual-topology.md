# Residual Topology (Multi-Stream Manifold Residuals & Depth-Wise Attention)

> Macro-architectural replacements for standard PreNorm additive residual connections \(\mathbf{h}_{l} = \mathbf{h}_{l-1} + f_{l-1}(\mathbf{h}_{l-1})\), addressing residual-stream width bottlenecks, PreNorm dilution, and cross-layer information retrieval.

**Primary sources (grounded fetch+read):**
- `xie2025-mhc` — *mHC: Manifold-Constrained Hyper-Connections* ([HTML](https://arxiv.org/html/2512.24880) · [PDF](https://arxiv.org/pdf/2512.24880) · [reading note](../related-work/readings/xie2025-mhc.md))
- `kimi2026-attnres` — *Attention Residuals* ([HTML](https://arxiv.org/html/2603.15031) · [PDF](https://arxiv.org/pdf/2603.15031) · [reading note](../related-work/readings/kimi2026-attnres.md); grounded on primary PDF because arXiv's LaTeXML HTML failed to render)

---

## Core Problem & Unified Formulation

Standard PreNorm Transformers accumulate every sub-layer output with fixed unit weights:
\[
\mathbf{h}_l = \mathbf{h}_{l-1} + f_{l-1}(\mathbf{h}_{l-1}) = \mathbf{h}_1 + \sum_{i=1}^{l-1} f_i(\mathbf{h}_i).
\]
This creates two structural bottlenecks at frontier depth and scale:
1. **Single-stream compression:** Every layer reads a single \(d\)-dimensional running sum \(\mathbf{h}_{l-1}\); earlier representations cannot be selectively retrieved or routed to different sub-layer types (attention vs. MLP).
2. **PreNorm dilution:** Unweighted accumulation causes \(\|\mathbf{h}_l\|\) to grow as \(\mathcal{O}(L)\), progressively diluting each layer's relative contribution, forcing deeper layers to produce ever-larger outputs, and concentrating gradient magnitude in the earliest layers (`kimi2026-attnres`, PDF §1, §2.1, Fig. 5).

Under the **structured-matrix unification** (`kimi2026-attnres`, PDF §6.2), every residual mechanism computes \(\mathbf{h}_l = \sum_{i=0}^{l-1} M_{i \to l} \mathbf{v}_i\) (with \(\mathbf{v}_0 = \mathbf{h}_1\), \(\mathbf{v}_i = f_i(\mathbf{h}_i)\)) for a lower-triangular depth-mixing matrix \(M \in \mathbb{R}^{L \times L}\):
- **Standard PreNorm residual:** \(M_{i \to l} = 1\) (all-ones, 1-semiseparable).
- **Multi-stream recurrence — mHC (`xie2025-mhc`):** Expands the recurrent state from \(d\) to \(n \times d\) (typically \(n=4\)) with input-dependent mixing matrices \(\mathcal{H}_l^{\mathrm{res}} \in \mathbb{R}^{n \times n}\) projected onto the **Birkhoff polytope** (doubly stochastic matrices) via Sinkhorn-Knopp. Unrolling gives \(M_{i \to l} = \beta_i^\top \left(\prod_{k=i+1}^{l} A_k\right) \alpha_l\), i.e., **\(n\)-semiseparable depth-wise linear attention** with matrix-valued states.
- **Cross-layer depth-wise softmax attention — AttnRes / Block AttnRes (`kimi2026-attnres`):** Replaces additive recurrence with softmax attention over preceding layer outputs (Full AttnRes, dense rank-\(L\) \(M\)) or over \(N \approx 8\) intra-block residual sums plus the current partial sum (Block AttnRes, effective rank \(N\) to \(N+S\)), using a single zero-initialized learned pseudo-query \(\mathbf{w}_l \in \mathbb{R}^d\) per layer and RMSNorm on keys.

### Mechanism & System Comparison

| Axis | Standard PreNorm | mHC (`xie2025-mhc`, \(n=4\)) | Full AttnRes (`kimi2026-attnres`) | Block AttnRes (`kimi2026-attnres`, \(N=8\)) |
|---|---|---|---|---|
| Depth-mixing class | Fixed unit sum (rank-1) | \(n\)-semiseparable doubly stochastic recurrence | Dense rank-\(L\) depth-wise softmax | Block-compressed softmax (rank \(N\) to \(N+S\)) |
| Stability guarantee | Identity path; \(\mathcal{O}(L)\) PreNorm dilution | \(\|\mathcal{H}^{\mathrm{res}}\|_2 \le 1\), closed under products; composite Amax gain \(\le 1.6\) (\(t_{\max}=20\)) | Softmax convex weights + key RMSNorm; bounded norms | Softmax resets norm at block boundaries; bounded periodic norms |
| Per-token residual I/O (typical \(L=128, N=8, S=16, n=4\)) | \(3d\) | \(34d\) unfused (`kimi2026-attnres` Table 1); reduced via fused TileLang kernels | \(24d\) (two-phase amortized) | \(5.5d\) (two-phase amortized) |
| PP stage communication | \(\mathcal{O}(d)\) | \(\mathcal{O}(n d)\) (overlapped in DualPipe) | \(\mathcal{O}(L d)\) | \(\mathcal{O}(N d)\), cut \(V\times\) by cross-stage caching |
| Reported training overhead | Baseline | \(6.7\%\) wall-clock (in-house large-scale DualPipe + TileLang) | Negligible without PP; \(\mathcal{O}(Ld)\) PP bottleneck | Negligible without PP; \(<4\%\) with PP |
| Reported inference latency overhead | Baseline | Not reported | Higher due to \(24d\) I/O | \(<2\%\) on typical workloads (two-phase + online softmax) |

---

## Effectiveness Grades

- **mHC vs. standard PreNorm residual on 27B MoE pre-training** — **`single-source`** (and **`reproduced`** at smaller 194M–528M active-param scale via `mHC-lite` in `kimi2026-attnres` Table 2):
  - *Regime:* 27B DeepSeek-V3-style MoE (4.14B active, 30 layers, MLA, 262B tokens, AdamW, \(n=4\)).
  - *Result:* \(-0.021\) final training loss; \(+7.2\) BBH (43.8 \(\to\) 51.0), \(+6.9\) DROP (47.0 \(\to\) 53.9), \(+7.1\) GSM8K (46.7 \(\to\) 53.8), \(+4.4\) MMLU (59.0 \(\to\) 63.4), \(+4.0\) MATH (22.0 \(\to\) 26.0), \(+3.3\) TriviaQA (54.3 \(\to\) 57.6) at \(6.7\%\) training overhead (`xie2025-mhc`, Table 4).
- **mHC vs. unconstrained HC on stability and 27B downstream quality** — **`single-source`**:
  - *Regime:* Same 27B MoE pre-training setup.
  - *Result:* Eliminates HC's 12k-step loss/gradient-norm spike and cuts composite Amax Gain Magnitude from \(\approx 3000\) to \(\approx 1.6\); beats HC on 7/8 benchmarks (BBH \(+2.1\), DROP \(+2.3\), TriviaQA \(+1.3\)) while trailing HC by \(-0.4\) on MATH (26.0 vs. 26.4).
- **Block AttnRes (\(N \approx 8\)) vs. standard PreNorm residual at 48B / 1.4T-token scale** — **`single-source`**:
  - *Regime:* Kimi Linear 48B MoE (3B active, 27 blocks / 54 layers, 3:1 KDA/MLA, Muon + WSD, 1.4T tokens).
  - *Result:* \(1.25\times\) compute-equivalent loss reduction in scaling laws (194M–528M active, Table 2); at 48B/1.4T, beats or matches baseline on all 15 benchmarks, largest on reasoning/code: GPQA-Diamond \(+7.5\) (36.9 \(\to\) 44.4), Math \(+3.6\) (53.5 \(\to\) 57.1), HumanEval \(+3.1\) (59.1 \(\to\) 62.2), C-Eval \(+2.9\) (79.6 \(\to\) 82.5), TriviaQA \(+1.9\), MBPP \(+1.9\), BBH \(+1.7\), MMLU \(+1.1\), with MMLU-Pro flat (52.2 \(\to\) 52.2), at \(<4\%\) PP training overhead and \(<2\%\) inference latency overhead (`kimi2026-attnres`, Table 3).
- **Full / Block AttnRes vs. mHC(-lite) head-to-head** — **`single-source`** (evaluated by the AttnRes authors, small-to-medium scale only):
  - *Regime:* 5-point Kimi Linear MoE scaling sweep (194M–528M active params, 38.7B–119B tokens, 8192 context; `kimi2026-attnres` Table 2) and 16-block ablation (Table 4).
  - *Result:* At 528M active / 119B tokens, Full AttnRes reaches \(1.692\) val loss, Block AttnRes \(1.693\), mHC(-lite) \(1.694\), Baseline \(1.719\). Full AttnRes beats mHC(-lite) at 4/5 scales; Block AttnRes matches mHC(-lite) within \(0.001\text{--}0.006\) at \(5.5d\) vs. \(34d\) unfused residual I/O. No 48B head-to-head exists.

---

## xie2025-mhc

- **Full reading note:** [xie2025-mhc.md](../related-work/readings/xie2025-mhc.md) · [HTML](https://arxiv.org/html/2512.24880) · [PDF](https://arxiv.org/pdf/2512.24880)
- **Key idea:** Restores identity-mapping conservation to \(n\)-stream Hyper-Connections by projecting \(\mathcal{H}_l^{\mathrm{res}} \in \mathbb{R}^{n \times n}\) onto the Birkhoff polytope (doubly stochastic matrices) via 20 iterations of Sinkhorn-Knopp on \(\exp(\tilde{\mathcal{H}}_l^{\mathrm{res}})\), and enforcing non-negativity on \(\mathcal{H}_l^{\mathrm{pre}} = \sigma(\cdot)\) and \(\mathcal{H}_l^{\mathrm{post}} = 2\sigma(\cdot)\).
- **Why it works:** Doubly stochastic matrices have spectral norm \(\le 1\) and are closed under matrix multiplication, preventing the \(\sim 3000\times\) composite signal/gradient explosion seen in unconstrained HC at 27B scale.
- **Systems contribution:** TileLang fused kernels (reordered RMSNorm division, fused Sinkhorn-Knopp fwd+on-chip bwd, fused post+res merge), stage-aligned selective recomputation (\(L_r^* \approx \sqrt{nL/(n+2)}\)), and DualPipe high-priority overlap keep training overhead to \(6.7\%\) at \(n=4\).
- **Gaps:** No inference latency/memory numbers; no head-to-head vs. AttnRes/MUDDFormer/RMT; only \(n=4, t_{\max}=20\) tested; public runs stop at 30 layers / 27B / 262B tokens. Note also that `cheng2026-engram` adopts mHC (\(M=4\)) as its default 27B/40B backbone and relies on branch-specific gating.

## kimi2026-attnres

- **Full reading note:** [kimi2026-attnres.md](../related-work/readings/kimi2026-attnres.md) · [HTML](https://arxiv.org/html/2603.15031) · [PDF](https://arxiv.org/pdf/2603.15031)
- **Key idea:** Applies sequence-to-depth duality to replace additive residual accumulation with softmax attention over preceding layer outputs (Full AttnRes) or \(N \approx 8\) block-level residual sums plus the intra-block partial sum (Block AttnRes), driven by a single zero-initialized pseudo-query \(\mathbf{w}_l \in \mathbb{R}^d\) per layer and RMSNorm on keys.
- **Why it works:** Breaks PreNorm dilution by resetting norm growth at block boundaries and introducing softmax competition across depth, yielding bounded periodic output magnitudes, uniform gradient norms, learned skip connections (embedding persistence + layer-type specialization between pre-attention and pre-MLP), and a shift in compute-optimal aspect ratio toward deeper/narrower models (\(d_{\text{model}}/L_b: 60 \to 45\)).
- **Systems contribution:** Cross-stage caching cuts interleaved-PP communication by \(V\times\) (\(<4\%\) training overhead); two-phase inference batches all \(S\) inter-block queries in Phase 1 and merges sequential intra-block attention via online softmax in Phase 2 (\(5.5d\) I/O, \(<2\%\) inference latency overhead); sequence-sharded TP + 16K chunked prefill keeps 128K-context block cache under \(0.3\,\text{GB}\)/device.
- **Gaps:** No 48B head-to-head vs. mHC; no AttnRes + mHC combination test; all runs use Kimi Linear (3:1 KDA/MLA) + Muon rather than pure Attention + AdamW; no long-context benchmark scores reported despite 32K extension.

---

## Contested, Negative, and Baseline-Sensitive Findings

- **Contested — Do you need Sinkhorn-Knopp / doubly stochastic mixing in mHC?**
  - `yang2026-mhc-lite` (arXiv:2601.05732, cited in `kimi2026-attnres` Table 2) argues 20 Sinkhorn-Knopp iterations are unnecessary and replaces them with an exact cheaper Birkhoff parameterization.
  - A Zhihu critique cited in `kimi2026-attnres` (§6.2, ref. [58], *Your DeepSeek mHC Might Not Need the "m"*) reports that replacing \(\prod \mathcal{H}^{\mathrm{res}}\) with the identity matrix still yields competitive performance, contesting how much of mHC's gain comes from doubly stochastic stream mixing vs. multi-stream state expansion alone. (Not yet independently fetched/verified; `contested`.)
- **Negative / quiet results:**
  - **Unconstrained Hyper-Connections (HC)** diverge with a \(\sim 3000\times\) composite gain spike around 12k steps at 27B scale (`xie2025-mhc`, §3.1).
  - **Static cross-layer weighting (DenseFormer)** gives *zero* gain over PreNorm baseline in `kimi2026-attnres` Table 4 (\(1.767\) vs. \(1.766\)); **sliding-window depth attention** (SWA, \(W=1+8\)) barely moves baseline (\(1.764\) vs. \(1.766\)), showing distant-layer access is load-bearing.
  - **Multi-head depth attention** (\(H=16\)) in Block AttnRes *hurts* loss (\(1.752\) vs. \(1.746\)): optimal depth mixing is channel-uniform.
  - **Removing key RMSNorm** or replacing **softmax with sigmoid** both degrade AttnRes (`kimi2026-attnres`, Table 4).
- **Baseline & architecture sensitivity:**
  - Both papers show gains under strong MoE baselines, but on different backbones and optimizers (DeepSeek-V3 MLA + AdamW for mHC; Kimi Linear 3:1 KDA/MLA + Muon for AttnRes). Whether Block AttnRes and mHC compose additively—or whether Block AttnRes supersedes mHC on pure-MLA/GQA backbones at \(\ge 30\text{B}\) scale—remains untested.
