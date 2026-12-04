# MoE Load Balancing

> **Grounding mode:** Grounded (fetched HTML extracts read in full; citation-verified).

Sparse Mixture-of-Experts (MoE) layers require balanced routing at two distinct scales:

1. **Global balance** (across an optimizer step or corpus): prevents routing collapse, where a few experts absorb most tokens and the remaining experts become undertrained dead weights.
2. **Local balance** (within a single rank-local expert-parallel (EP) microbatch or sequence): prevents straggler devices and dispatch skew in distributed execution. Global balance does *not* imply local balance because opposite microbatch skews can cancel when aggregated over an optimizer step.

## Mechanism & Nearest Alternatives

| Method | Scale Controlled | Interfering LM Gradients? | Causality / Inference Safe? | Key Tuning Knob |
| --- | --- | --- | --- | --- |
| **Auxiliary Load Balancing Loss (GShard / Switch)** | Local (microbatch/seq) & Global | Yes (conflicts with LM loss via normalized probability Jacobian) | Yes | Loss weight \(\alpha\) |
| **Expert Choice (EC)** | Exact local (per chunk) | No | **No** (intra-sequence future-token leakage unless cross-sequence chunked; awkward for autoregressive decoding) | Capacity factor |
| **Loss-Free Balancing (`wang2024-lossfree`)** | Global (token-independent bias \(b_i\)) | No | Yes (updates from prior batch) | Bias update rate \(u\) |
| **Quantile Balancing / EQB (`Su, 2026`; `neitemeier2026-eqb`)** | Global (token-independent bias \(b_i\)) | No | Yes (updates from prior step) | None (step-size-free) |
| **Normalized Load-Error Injection (LEI, `neitemeier2026-eqb`)** | Local (EP microbatch) | Direct diagonal STE gradient on router scores \(s_{t,e}\) | Yes | Gradient weight \(\eta\), bound \(c\) |

### Core Bias-Based Mechanism

Bias-based load balancing decouples *routing selection* from *expert output weighting*:
\[
g_{i,t} = \begin{cases}
s_{i,t}, & s_{i,t} + b_i \in \operatorname{Topk}(\{s_{j,t} + b_j\}_{j=1}^{E}, K), \\
0, & \text{otherwise},
\end{cases}
\]
where \(s_{i,t}\) is typically a sigmoid router score (or logits \(z_{t,e} + b_e\) for selection with \(s_{t,e}=\operatorname{sigmoid}(z_{t,e})\) for weighting). Because \(b_i\) never enters the mixture weights \(g_{i,t}\), no auxiliary-loss gradient interferes with the language-modeling objective.

### Quantile Balancing Background (`Su, 2026`, via `neitemeier2026-eqb`)

Jianlin Su ([*Travels in MoE: 6. Promoting load balance via optimal assignment*](https://spaces.ac.cn/archives/11619), Feb 2026, cited in `neitemeier2026-eqb`) derives a step-size-free bias update directly from the LP dual of the balanced top-\(K\) assignment problem. For optimizer step \(q\), let \(\tau_t = (z_t + b^{(q)})_{[K+1]}\) be the \((K+1)\)st largest biased logit for token \(t\). A balanced expert should be selected for a fraction \(K/E\) of tokens, so Quantile Balancing (QB) sets the next step's bias to the centered \(K/E\)-quantile of the routing margins \(\tau_t - z_{t,e}\):
\[
\widehat{b}_e^{(q+1)} = \operatorname{quantile}_{K/E}\{\tau_t - z_{t,e} : t \in \mathcal{B}_{\mathrm{g}}\}, \qquad
b^{(q+1)} = \widehat{b}^{(q+1)} - \operatorname{mean}(\widehat{b}^{(q+1)})\mathbf{1}.
\]
In distributed data-parallel training, no single rank sees \(\mathcal{B}_{\mathrm{g}}\): `Su (2026)` and MARIN (`Dial, 2026`) average rank-local quantiles (partition-dependent, since quantiles do not commute with averaging), while `Kimi Team (2026)` (Kimi K3) all-reduces a global margin histogram (partition-invariant, but limited by bin width). `neitemeier2026-eqb` eliminates the approximation with two-pass BF16 radix selection (EQB).

## Graded Effectiveness Claims

- **Loss-Free Balancing beats GShard auxiliary loss on validation perplexity and global load balance with sigmoid routing** — `single-source` (controlled ablation in `wang2024-lossfree`; adopted in production by DeepSeek-V3, whose own 228.7B ablation is same-lab): against GShard auxiliary loss (\(\alpha=10^{-3}\)) on 1B (100B tokens) and 3B (200B tokens) DeepSeekMoE models (64 routed + 2 shared experts, \(K=6\), sigmoid gate), validation PPL improves from \(9.56 \to 9.50\) (1B) and \(7.97 \to 7.92\) (3B) while \(\operatorname{MaxVio}_{\text{global}}\) drops from \(0.72 \to 0.04\) and \(0.52 \to 0.04\). *Caveat:* with softmax gating, the PPL gain shrinks to \(0.005\) (\(9.604 \to 9.599\)) and requires switching from \(\operatorname{sign}(e_i)\) to linear \(u \cdot e_i\).
- **Expert Choice leaks future tokens in causal autoregressive LMs** — `reproduced` (independently corroborated by `wang2024-lossfree` and `muennighoff2024-olmoe` on autoregressive failure modes): `wang2024-lossfree` proves a lower bound of \(K\log_2((1-R)/R)\) bits/token per layer and shows an abnormal \(\sim 10\%\) training-loss drop on a 2B MoE when shrinking EC chunk size from 8192 to 512 tokens that disappears when tokens are shuffled across chunks.
- **EQB outperforms rank-averaged QB on global balance and downstream BPB** — `single-source`: on a 7.5B/0.5B MoE (\(E=256, K=6\), 16K context, 100B tokens, 64 DP ranks), EQB reduces worst-layer Global MaxVio from \(0.92 \to 0.74\) (\(-19.4\%\)), Local MaxVio from \(5.96 \to 5.38\) (\(-9.8\%\)), and 6-benchmark English mean BPB from \(0.6782 \to 0.6570\) using \(24\text{ MiB/step}\) of all-reduce communication across 48 MoE layers.
- **Normalized LEI outperforms GShard auxiliary loss for local microbatch balance when paired with EQB** — `single-source`: at 100B tokens (7.5B/0.5B MoE, \(E=256\)), EQB + normalized LEI reduces worst-layer Local MaxVio to \(3.52\) vs. \(4.71\) (GShard) and \(4.30\) (normalized GShard) with slightly better mean BPB (\(0.6720\) vs. \(0.6853 / 0.6758\)); at 500B tokens, EQB + normalized LEI (\(\eta=2\times 10^{-5}\)) cuts Local MaxVio from \(5.14 \to 4.15\) while improving 4-benchmark accuracy from \(48.25\% \to 48.56\%\) (and \(\eta=5\times 10^{-6}\) reaches \(50.53\%\) at Local MaxVio \(4.68\)).

## Contested, Negative, and Baseline-Sensitive Findings

- **Missing head-to-head: EQB vs. Loss-Free sign-update (`wang2024-lossfree`):** `neitemeier2026-eqb` compares EQB only against rank-averaged QB, never against the tuned sign-update bias controller from `wang2024-lossfree` or Kimi K3's histogram QB. Whether exact quantiles beat a well-tuned \(u\cdot\operatorname{sign}(e_i)\) controller at scale remains untested in this pair.
- **Local balance hurts BPB at 100B tokens, helps accuracy at 500B tokens:** In `neitemeier2026-eqb`, *pure* EQB has the best 100B-token English mean BPB (\(0.6570\)), beating every local-balance variant (`EQB + norm. LEI` is \(0.6720\)). At 500B tokens, moderate normalized LEI (\(\eta=5\times 10^{-6}\)) improves accuracy by \(+2.28\%\) over pure EQB despite *worsening* Global MaxVio (\(0.44 \to 0.94\)), whereas stronger \(\eta=8\times 10^{-5}\) cuts Local MaxVio to \(3.54\) at a slight accuracy cost (\(48.00\%\)). Single-seed variance is not estimated.
- **Negative / stability finding — unbounded score-side local balancing destabilizes SWA attention:** Both unbounded GShard auxiliary loss and unbounded LEI trigger runaway sliding-window attention logit log-sum-exp (LSE) in `neitemeier2026-eqb`; applying the direction-preserving \(\tanh(\xi)/\xi\) bound is required for stability.
- **No measured EP throughput in either paper:** Both papers evaluate load balance via MaxVio proxies rather than end-to-end wall-clock EP training throughput.

---

## Per-Paper Digests

### wang2024-lossfree

- **Primary source:** [HTML](https://arxiv.org/html/2408.15664) · [PDF](https://arxiv.org/pdf/2408.15664)
- **Reading note:** [`../related-work/readings/wang2024-lossfree.md`](../related-work/readings/wang2024-lossfree.md)

Introduces Loss-Free Balancing: an expert-wise additive bias \(b_i\) applied exclusively to top-\(K\) selection (not expert output weighting) and updated after each batch via \(b_i \leftarrow b_i + u \cdot \operatorname{sign}(\bar{c}_i - c_i)\). On 1B (100B tokens) and 3B (200B tokens) DeepSeekMoE models with sigmoid routing (64 routed + 2 shared, \(K=6\)), it outperforms GShard auxiliary loss (\(\alpha=10^{-3}\)) in both validation PPL (\(9.50\) vs. \(9.56\) at 1B; \(7.92\) vs. \(7.97\) at 3B) and \(\operatorname{MaxVio}_{\text{global}}\) (\(0.04\) vs. \(0.72/0.52\)). Ablations favor additive over multiplicative bias, \(\operatorname{sign}(e_i)\) over linear \(u\cdot e_i\) (for sigmoid), and \(u=10^{-3}\). Also proves and empirically demonstrates intra-sequence future-token leakage in Expert Choice routing. Limitations: internal validation PPL only (no downstream benchmarks), \(\le 3\text{B}\) scale, 2048 context length, and no microbatch-level local balance control.

### neitemeier2026-eqb

- **Primary source:** [HTML](https://arxiv.org/html/2609.28053) · [PDF](https://arxiv.org/pdf/2609.28053)
- **Reading note:** [`../related-work/readings/neitemeier2026-eqb.md`](../related-work/readings/neitemeier2026-eqb.md)

Addresses two gaps in bias-based balancing on a 7.5B/0.5B MoE (\(E=256, K=6\), 16K context, 4:1 SWA:full attention, 48 MoE layers): (1) **Exact Quantile Balancing (EQB)** computes the exact global-batch BF16 quantile required by Jianlin Su's Quantile Balancing (`Su, 2026`) via two-pass 8-bit radix selection, communicating \(24\text{ MiB/step}\) independent of token count and improving Global MaxVio (\(0.92 \to 0.74\)), Local MaxVio (\(5.96 \to 5.38\)), and 6-benchmark mean BPB (\(0.6782 \to 0.6570\)) over rank-averaged QB at 100B tokens. (2) **Load-Error Injection (LEI)** recasts local balancing as an STE of \(\frac{1}{2}\|F-Q\|_2^2\) with a constant diagonal Jacobian (unnormalized scores \(P_e^{\mathrm{L}}\)) rather than GShard's coupled normalized-probability Jacobian, plus a \(\tanh(\xi)/\xi\) norm bound that prevents SWA attention LSE blow-up. At 500B tokens, EQB + normalized LEI reduces worst-layer Local MaxVio from \(5.14 \to 4.15\) (at \(\eta=2\times 10^{-5}\)) or \(3.54\) (at \(\eta=8\times 10^{-5}\)) while matching or exceeding pure EQB's 4-benchmark accuracy (\(48.56\% / 48.00\%\) vs. \(48.25\%\); peaking at \(50.53\%\) for \(\eta=5\times 10^{-6}\)). Limitations: single scale/seed, no comparison to `wang2024-lossfree`'s sign-update controller, and no measured EP wall-clock throughput.
