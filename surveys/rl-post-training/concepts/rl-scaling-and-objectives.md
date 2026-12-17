# RL Scaling Laws, Batch Size, and Policy-Gradient Objectives

This concept page synthesizes the grounded full-text extracts on how verifiable-reward RL (RLVR) scales with compute, batch size, and context length, and how objective design choices (GRPO, Dr. GRPO, DAPO, CISPO, GSPO, length-weighted baselines, and LM-head precision) separate into **asymptotic-ceiling (\(A\)) levers** versus **compute-efficiency (\(B\)) levers**.

**Primary sources (all fetched and read):**
- `khatri2025-scalerl`: Khatri et al. (Oct 2025), *The Art of Scaling Reinforcement Learning Compute for LLMs* (ScaleRL) — [HTML](https://arxiv.org/html/2510.13786v1) · [PDF](https://arxiv.org/pdf/2510.13786v1) · [reading notes](../related-work/readings/khatri2025-scalerl.md)
- `yu2025-dapo`: Yu et al. (Mar 2025), *DAPO: An Open-Source LLM Reinforcement Learning System at Scale* — [HTML](https://arxiv.org/html/2503.14476v2) · [PDF](https://arxiv.org/pdf/2503.14476v2) · [reading notes](../related-work/readings/yu2025-dapo.md)
- `liu2025-drgrpo`: Liu et al. (Mar 2025), *Understanding R1-Zero-Like Training: A Critical Perspective* (Dr. GRPO) — [HTML](https://arxiv.org/html/2503.20783v2) · [PDF](https://arxiv.org/pdf/2503.20783v2) · [reading notes](../related-work/readings/liu2025-drgrpo.md)
- `cognition2026-swe2`: Cognition (Sept 2026), *Introducing SWE-2: Pushing the Pareto Frontier* (Appendix C optimal length-weighted baseline) — [original page](https://cognition.ai/blog/swe-2) · [reading notes](../related-work/readings/cognition2026-swe2.md)
- `liu2026-drift-distance`: Liu, Fang & Agarwal (Dec 2026), *Drift and Distance: When Is Score Centering Enough in Asynchronous RL?* (batch-size noise-distance term) — [HTML](https://arxiv.org/html/2612.21267v1) · [PDF](https://arxiv.org/pdf/2612.21267v1) · [reading notes](../related-work/readings/liu2026-drift-distance.md)
- `baselabs2026-nibbling`: Partridge et al. / Base Labs (Dec 2026), *Nibbling: Open-source post-training of Inkling 2 Small* — [original page](https://labs.baseten.co/articles/nibbling-open-source-post-training) · [reading notes](../related-work/readings/baselabs2026-nibbling.md)

**Cross-links:** Off-policy / TIM stabilizers (SC, TIS, SeqSC, R3, RDC, M2PO, OAPL) live in [`off-policy-stabilizers.md`](off-policy-stabilizers.md). Multi-objective length/effort trade-offs live in [`length-and-effort-control.md`](length-and-effort-control.md).

---

## 1. Sigmoidal Scaling: Ceiling (\(A\)) vs. Compute Efficiency (\(B\))

Across \(> 400{,}000\) GB200 GPU-hours (up to 100K GPU-h on 8B dense and 50K GPU-h on Llama-4 Scout 17B\(\times\)16 MoE), `khatri2025-scalerl` finds held-out i.i.d. pass rate follows a predictable saturating sigmoid (`extract/khatri2025-scalerl/html/2510.13786v1.md:39-51,521-562`):
\[
R_C - R_0 = (A - R_0) \cdot \frac{1}{1 + (C_{\text{mid}} / C)^B},
\]
where \(A \in [0, 1]\) is the asymptotic pass-rate ceiling, \(B > 0\) is compute efficiency, and \(C_{\text{mid}}\) is the half-gain compute midpoint. Power-law fits are unstable in low/mid compute (predicting \(A=1.0\) from 1.5K–50K GPU-h on the 100K 8B run), whereas the sigmoid predicts \(A = 0.645\) stably across sub-windows (matching full-run \(0.655 \pm 0.02\)).

| Lever | Shifts ceiling \(A\) or mainly efficiency \(B\)? | Key quantitative evidence | Evidence grade |
|---|---|---|---|
| **Larger global batch size (\(B_{\text{glob}}\))** | **Lifts \(A\), prevents OOD stagnation, AND shrinks async KL distance** | `khatri2025-scalerl`: bs 2048 (\(A=0.645\)) beats bs 768 (\(A=0.610\)) and bs 512 (\(A=0.605\)) and prevents AIME stagnation (`:319-322,698-713`). `liu2026-drift-distance`: within-rollout KL noise scales as \(c_{\text{noise}}\eta^2 k / B\); raising \(B\) \(8\times\) cuts median KL \(\sim 8\times\) and rescues SC (`:291-297,329`). `baselabs2026-nibbling`: uses 768 (48\(\times\)16) on SWE, ~1K target (`:226,406`). | `reproduced` (direction across 3 independent studies; exact optimal \(B\) is scale/regime-dependent) |
| **Generations per prompt (\(G\), fixed total batch)** | **Second-order** | `khatri2025-scalerl`: sweeping \(G \in \{8, 16, 24, 32\}\) at bs 768 leaves \(A \in [0.585, 0.610]\) (within \(\pm 0.02\) noise; `:323-325,700-704`). | `single-source` (untested at bs \(\ge 2048\)) |
| **Loss type (CISPO vs. DAPO vs. GSPO)** | **Lifts \(A\) and robustness** | `khatri2025-scalerl`: CISPO (stop-grad truncated IS) beats DAPO on efficiency (\(B=2.01\) vs \(1.77\)) and is insensitive across \(\epsilon_{\max} \in \{4,5,8\}\), whereas DAPO's \(\varepsilon_{\max}\) shifts \(A\) itself and GSPO diverges unrecoverably on Scout MoE (`:198-211,289,765-813`). | `contested` (GSPO instability on MoE under TIM is later explained and fixed via SeqSC in `zhang2026-seq-score-centering`) |
| **FP32 LM-head logits** | **Lifts \(A\) (especially MoE)** | `khatri2025-scalerl`: lifts \(A\) from \(0.52 \to 0.61\) in forward ablation and stays decisive in Scout 17B\(\times\)16 MoE LOO (`:213-216,287`). | `single-source` (corroborates TIM sensitivity of logit numerics) |
| **Generation length budget** | **Lifts \(A\)** | `khatri2025-scalerl`: 14K \(\to\) 32K slows early climb (\(C_{\text{mid}}\) 2.5K \(\to\) 11.3K) but lifts \(A\) from \(0.610 \to 0.645\) (`:315-318,701`). | `single-source` |
| **Loss aggregation (prompt-token vs. sample mean vs. const)** | **Mainly \(B\) at scale; critical for length bias in short runs** | `liu2025-drgrpo` proves GRPO's \(1/|o_i|\) inflates incorrect response lengths (and flags dynamic `masked_mean` bugs in `trl`/`OpenRLHF`/`verl`/`SimpleRL-Zero`/`ORZ`); `zheng2025-stabilizing-rl` shows \(1/|y|\) breaks the first-order sequence-to-token approximation (`:273-300`); `yu2025-dapo` (+1 pt, stabilizes length) & `khatri2025-scalerl` find prompt-level token averaging \(1/\sum_{g=1}^G |y_g|\) wins in forward ablations (`:217-220`). | `reproduced` (drop per-response \(1/|o_i|\)); `contested` (constant `MAX_TOKENS` vs. prompt-group token mean) |
| **Advantage std normalization (prompt-std vs. batch-std vs. none)** | **Second-order on single-objective math; DANGEROUS on multi-objective** | `liu2025-drgrpo` removes per-prompt \(\operatorname{std}(\mathbf{R})\) to eliminate difficulty bias; `khatri2025-scalerl` finds prompt-std, batch-std, and none perform similarly at scale (`:221-224`); **however**, `liu2026-controllable-tradeoffs` proves finite-\(G\) prompt-std erases preference weights in multi-objective RL (`:493,856-863`). | `reproduced` (drop prompt-std for multi-objective; optional/batch-std for single-objective) |
| **Zero-variance filtering / Dynamic Sampling / No-Positive-Resampling** | **Mainly \(B\) (huge on sync GRPO)** | `yu2025-dapo`: Dynamic Sampling adds **+8 pts** on AIME24 (42 \(\to\) 50) by refilling zero-gradient prompts (`:328-345`). `khatri2025-scalerl`: dynamic resampling stalls load-imbalanced generators; simple zero-variance dropping + retiring prompts at \(\text{pass\_rate} \ge 0.9\) improves \(A\) in forward ablations and \(B\) in LOO (`:225-232,753`). | `reproduced` |
| **Length-weighted optimal reward baseline** | **Variance & KL stability** | `cognition2026-swe2` (App. C): \(\|\nabla_\theta \log \pi(y_i \mid x)\|^2 \propto L_i\) on 1K Kimi K3 rollouts; replacing mean baseline with \(\widehat b = \sum R_i L_i / \sum L_i\) markedly lowers train–infer KL (`:235-267,385-395`). | `single-source` (builds on Greensmith et al. 2004 / Hao et al. 2025) |

---

## 2. Diagnostic Pitfalls and Reversals

- **Early-compute winners lose at scale ("Bitter Lesson" of RL):** In `khatri2025-scalerl`, smaller batches (512–768) and shorter contexts (14K) climb faster early yet saturate at lower \(A\) and stagnate on downstream AIME (`extract/khatri2025-scalerl/html/2510.13786v1.md:59-61,315-322`).
- **Validation entropy is NOT a reliable predictor of scaling ceiling:** `khatri2025-scalerl` Appendix A.12 shows bs 768 and bs 2048 follow *nearly identical* per-step validation entropy curves while bs 2048 climbs far higher on AIME (`:664-676`), bounding the entropy-tracking narratives of `yu2025-dapo` and Cui et al. (2025).
- **Training reward decouples from held-out accuracy:** Both `yu2025-dapo` (`:379`) and `khatri2025-scalerl` (`:321`) document regimes where training or even i.i.d. validation reward climbs while OOD/downstream AIME stagnates or overfits.
- **Base-model template confounders:** `liu2025-drgrpo` shows Qwen2.5-Math base models are already SFT-like without templates (no-template 38.2% vs. R1-template 0.0% on 7B) and DeepSeek-V3-Base already emits "Aha" self-reflections pre-RL (`extract/liu2025-drgrpo/html/2503.20783v2.md:51-89`), invalidating claims of dramatic R1-Zero emergence measured from a template-crippled baseline.
- **Truncation rate is a cleaner instability alarm than entropy:** In `khatri2025-scalerl`, 10–15% response truncation at bs 768 precedes unrecoverable collapse, whereas stable runs stay \(< 5\%\) (`:733-742`).

---

## 3. Design Decisions Changed

- **Drop per-response \(1/|o_i|\) length normalization everywhere** (check framework defaults for hidden `masked_mean`!) and avoid per-prompt \(\operatorname{std}(\mathbf{R})\) whenever mixing objectives or varying difficulty (`liu2025-drgrpo`, `zheng2025-stabilizing-rl`, `liu2026-controllable-tradeoffs`).
- **Default to truncated/clipped IS REINFORCE (CISPO / TIS + SC) over fragile PPO/DAPO ratio clipping** when scaling compute, and keep LM-head logits in FP32 on MoE models (`khatri2025-scalerl`, `marek2026-score-centering`, `baselabs2026-nibbling`).
- **Scale global batch size \(B\) (e.g., 768–2,048 rollouts/step) rather than chasing small-batch step count** whenever cluster memory/throughput allows: it simultaneously lifts asymptotic ceiling \(A\) (`khatri2025-scalerl`), shrinks within-rollout async KL noise \(\eta^2 k / B\) (`liu2026-drift-distance`), and amortizes offloaded optimizer steps (`baselabs2026-nibbling`).
- **Evaluate on OOD/held-out benchmarks and watch truncation rates**, not just training reward or entropy (`yu2025-dapo`, `khatri2025-scalerl`).
