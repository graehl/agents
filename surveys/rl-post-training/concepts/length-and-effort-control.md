# Length Penalties, Controllable Trade-offs, and Reasoning-Effort Transfer

This concept page synthesizes the grounded full-text extracts on optimizing the **accuracy–cost (length/latency) Pareto frontier** via RL: why linear reward penalties have a clean average-Pareto justification yet fail or collapse on hard prompts, why concave power utilities (PowerRL) and multiplicative budget gating (LCPO-Max) behave differently, what current evidence actually shows about **single-effort RL transferring across reasoning-effort tiers**, and how token efficiency vs. accuracy generalize out of distribution.

**Primary sources (all fetched and read):**
- `cognition2026-swe2`: Cognition (Sept 2026), *Introducing SWE-2: Pushing the Pareto Frontier* — [original page](https://cognition.ai/blog/swe-2) · [reading notes](../related-work/readings/cognition2026-swe2.md)
- `baselabs2026-nibbling`: Partridge et al. / Base Labs (Dec 2026), *Nibbling: Open-source post-training of Inkling 2 Small* — [original page](https://labs.baseten.co/articles/nibbling-open-source-post-training) · [reading notes](../related-work/readings/baselabs2026-nibbling.md)
- `liu2026-controllable-tradeoffs`: Liu et al. (Dec 2026), *Learning Controllable Trade-offs in Language Models* (PowerRL) — [HTML](https://arxiv.org/html/2612.17821v1) · [PDF](https://arxiv.org/pdf/2612.17821v1) · [reading notes](../related-work/readings/liu2026-controllable-tradeoffs.md)
- `aggarwal2025-l1`: Aggarwal & Welleck (COLM 2025), *L1: Controlling How Long A Reasoning Model Thinks With Reinforcement Learning* (LCPO) — [HTML](https://arxiv.org/html/2503.04697v2) · [PDF](https://arxiv.org/pdf/2503.04697v2) · [reading notes](../related-work/readings/aggarwal2025-l1.md)
- `yu2025-dapo`: Yu et al. (Mar 2025), *DAPO* (Overlong Filtering & Soft Overlong Punishment) — [HTML](https://arxiv.org/html/2503.14476v2) · [PDF](https://arxiv.org/pdf/2503.14476v2) · [reading notes](../related-work/readings/yu2025-dapo.md)

---

## 1. The Core Tension: Linear Cost Penalties vs. Concave Trade-off Utilities

Two rigorous 2026 theorems illuminate the exact tradeoff behind length-penalty design:

1. **Jensen's functional equation (`cognition2026-swe2`, Appendix B):** If the expected RL objective depends *only* on dataset-average solve rate \(\mathbb{E}[S]\) and average cost \(\mathbb{E}[C]\) across arbitrary rollout distributions — \(\mathbb{E}[h(C, S)] = f(\mathbb{E}[C, S])\) — then \(h\) is **uniquely forced to be affine**: \(R = S - \lambda_e C\) (`extract/cognition2026-swe2/blog/swe-2.md:361-381`). Matching \(\lambda_e\) to the local tangent slope \(m = ds/dc\) of the base model's Pareto frontier makes iso-reward lines tangent to the frontier so reward gains cannot be gamed by sliding high effort down to medium effort (`:211-219`).
2. **Why linear scalarization breaks in practice (`liu2026-controllable-tradeoffs`, `aggarwal2025-l1`, `baselabs2026-nibbling`):**
   - **Zero restoring force (`liu2026-controllable-tradeoffs`, Prop. 3–4):** *Any* per-response scalarized reward \(R(y) = f(R_1(y), R_2(y))\) yields a policy-independent preference gradient \(g_- = f(1, 0) - f(0, 1)\) (`extract/liu2026-controllable-tradeoffs/liu2026-controllable-tradeoffs.md:80,527,546-552`). When accuracy lags on hard prompts, the linear cost term does not back off.
   - **Empirical confirmation across three independent papers:**
     - `aggarwal2025-l1` App. A.7: additive linear penalty under max-budget training **collapses to ultra-short CoTs** with severely degraded accuracy, forcing multiplicative gating (`extract/aggarwal2025-l1/html/2503.04697v2.md:587-613`).
     - `baselabs2026-nibbling` §6: a single linear penalty per effort caused **excessively early stopping on hard tasks**, forcing theoretically suboptimal per-environment penalties (and on STEM, penalizing only *correct* answers exceeding a p75 baseline budget; `extract/baselabs2026-nibbling/articles/nibbling-open-source-post-training.md:379,560`).
     - `liu2026-controllable-tradeoffs` §2 & §4: finite-\(G\) GRPO's std normalization *erases* \(\lambda\) on all-wrong groups (collapsing GSM8K to 15% accuracy / 100% short at all \(\lambda\)), and GDPO's decoupled per-objective std induces a U-shaped \(h'(p) = 1/\sqrt{p(1-p)}\) that is convex for \(p > 1/2\) — making balances unstable for \(p_1 + p_2 > 1\) and collapsing DAPO-Math-17k to **1-token empty responses in 130 steps** and HotpotQA/MuSiQue to **0 searches in 20 steps** (`extract/liu2026-controllable-tradeoffs/liu2026-controllable-tradeoffs.md:82-86,265,295,856-863,901,1090`).
3. **Concave Power Utilities (`liu2026-controllable-tradeoffs`, PowerRL, Theorem 1):** Requiring stable balances (strictly decreasing \(h'\)) and scale invariance uniquely selects per-prompt concave power utilities \(u_r(p) = (p^r - 1)/r\) (\(r < 1\)), ascending \(J_r(\theta; \lambda) = \mathbb{E}_x[\sum_i \lambda_i u_r(p_i(x))]\) with globally attracting balance rays \(p_i \propto \lambda_i^{1/(1-r)}\) (`:98-120,554-601`). Implemented via a closed-form unbiased rank-weighted group advantage estimator over \(G\) rollouts (generalizing continuous rewards via threshold survival integrals, Eq. 7–9, Alg. 1; default \(r = 0.5\)), PowerRL trains all effort/trade-off weights in **one RL stage** and dominates ORBIT, L1-Max\(^*\), GDPO, PreciseCoder, and AnySearch in Pareto hypervolume across all 7 benchmarks (e.g., AIME24 0.356 vs. ORBIT 0.319, L1-Max\(^*\) 0.187; AIME25 29.0% at 3.3K tokens vs. 4-stage ORBIT Mid 26.0% at 4.9K; `:263,870-934`).

**Reconciliation:** Cognition SWE-2's affine reward is optimal *if* you only care about dataset-average cost/accuracy and carefully maintain tangent slopes (or per-environment penalties as in Nibbling); PowerRL trades away pure dataset-average linearity in exchange for **per-prompt** concave restoring forces that prevent hard prompts from collapsing into early stopping without manual per-environment slope tuning.

---

## 2. Length & Effort Control Recipes Compared

| Recipe | Mechanism | Effort / Budget conditioning | Failure mode prevented / remaining | Evidence grade |
|---|---|---|---|---|
| **Pareto-tangent linear cost penalty** (`cognition2026-swe2`) | \(R = S - \lambda_e C\) (\(C\) = USD + wall time); \(\lambda_e = m\) tangent to base frontier; joint RL on all efforts | Discrete effort tiers (`medium`, `high`, `max`) in 1 RL run | Avoids high-effort sliding down to medium; breaks if base Pareto curve is noisy/non-convex (`baselabs2026-nibbling`) or causes early stopping on hard prompts | `single-source` (2.8T Kimi K3 \(\to\) SWE-2, +4.5–5.8 pts; unablated vs alternatives) |
| **Smooth-curve / multi-cost / p75-thresholded linear penalty** (`baselabs2026-nibbling`) | Smooth monotonic curve (not base Pareto fit); SWE prices 1 new input tok = 0.2 out tok and 1s tool = 50 out tok; STEM penalizes only *correct* rollouts \(> \text{p75}\) linearly to 0; per-env tuning | Per-effort & per-env during teacher RL, merged via MOPD | Stops SWE file-read & slow-tool reward hacking; concedes per-env tuning needed to avoid hard-task early stopping; **OOD efficiency (~35–40% fewer tok) generalized, accuracy gains largely vanished** | `single-source` (594B Inkling 2 Small; unablated) |
| **PowerRL concave utility** (`liu2026-controllable-tradeoffs`) | Unbiased rank-weighted group advantages ascending \(\sum_i \lambda_i u_{0.5}(p_i(x))\) | Continuous preference weight \(\lambda\) in prompt, 1 RL stage | Prevents GDPO 1-token/0-search collapse & GRPO weight erasure; soft preference \(\lambda\) (not hard token cap); single-seed LLM runs, \(m=2\) only | `single-source` (0.6B–9B, 7 benchmarks across math/code/search) |
| **LCPO-Exact / LCPO-Max** (`aggarwal2025-l1`) | Prompt `"Think for N tokens"`; L1-Exact: \(\mathbb{I} - \alpha|n_{\text{gold}} - n_y|\); L1-Max: multiplicative \(\mathbb{I} \cdot \operatorname{clip}(\alpha(n_{\text{gold}}-n_y)+\delta, 0, 1)\) | Explicit integer token budget (100–4,000) | Beats S1 budget-forcing by +20–25 pts at 512–1024 tok; L1-Max uses up to \(2\times\) fewer tokens than L1-Exact; additive max-mode collapses; 9% hard violations; no extrapolation \(>4\text{K}\); trailed by PowerRL/ORBIT on AIME hypervolume | `reproduced` (L1-Max\(^*\) externally benchmarked in ORBIT / `liu2026-controllable-tradeoffs`) |
| **Overlong Filtering + Soft Overlong Punishment / Forced Interruption** (`yu2025-dapo`, `khatri2025-scalerl`) | Mask truncated rollouts + linear penalty in final cache window `[L_max - L_cache, L_max]`, or inject end-of-thinking phrase at random lengths | Max-cap hygiene only (no user effort knob) | Prevents truncation reward noise (+6 and +3 pts in DAPO); `khatri2025-scalerl` finds forced interruptions match/beat soft length penalty at 16K GPU-h | `reproduced` |

---

## 3. Reasoning-Effort Transfer & OOD Efficiency vs. Accuracy

### Does RL at a single reasoning effort transfer to all effort tiers?
The claim circulating in social-media summaries of `baselabs2026-nibbling` ("all RLs done at medium effort, transferring to all effort tiers, with MOPD eliminating per-effort length tuning") is **stronger than what Nibbling actually tested**:

- **What Nibbling actually ran (`extract/baselabs2026-nibbling/articles/nibbling-open-source-post-training.md:406,420-424,444`):**
  1. **SWE:** Randomized effort across `low`–`xhigh` during RL (not single-effort).
  2. **STEM:** Trained at **two** efforts (`low` + `high`) for 250 updates — already delivering most of the gain on the 3 unseen efforts (`minimal` +0.21, `medium` +0.13, `xhigh` +0.17) — but adding 192 updates across **all 5 efforts** still added +0.06 / +0.07 / +0.03 (`:444`).
  3. **Knowledge Work:** Trained 3 single-environment sub-experts at **`medium` only**, merged via MOPD scoring base rollouts across all 4 efforts — **but then ran an extra post-MOPD RL pass** specifically to cut response length (`:420-424`).
- **Verdict (`single-source`, uncontrolled):** Partial cross-effort transfer of *reasoning skill* is real (`baselabs2026-nibbling` STEM), but **complete transfer and "MOPD eliminates per-effort length tuning" remain unestablished**. No published head-to-head yet compares single-effort RL + multi-effort MOPD against joint multi-effort RL (`cognition2026-swe2`, `liu2026-controllable-tradeoffs`).

### OOD Generalization Split: Efficiency Travels Farther Than Accuracy
- In `baselabs2026-nibbling` (Table 3, 15 unseen benchmarks at `high` effort), **token efficiency (~35–40% fewer output tokens) transferred robustly**, whereas **in-distribution accuracy gains (+12 pts on held-out envs) largely vanished OOD** (SWE-bench Pro 60.1 \(\to\) 59.0, SWE-Atlas RF 50.0 \(\to\) 44.6, HLE-Diamond 22.7 \(\to\) 21.6, ZeroBench 41.0 \(\to\) 38.2; gains on BrokenArXiv +5.3, GDP.pdf v2 +4.0, CritPt v2 +2.1, TB 4.0 +1.5; `extract/baselabs2026-nibbling/articles/nibbling-open-source-post-training.md:502,516,532-548`).
- Nibbling also notes (citing Vals AI, Dec 2026) that closed-recipe efficiency post-trains like Fireworks Ember-1 had mixed OOD generalization (`:159`).
- Separately, `cognition2026-swe2` Appendix C notes **effort inversion** even on frontier closed models: Fable 5.1 Max scores 50.3% at $12.83 < Medium 50.9% at $3.28 on FrontierCode 1.1 Main (`extract/cognition2026-swe2/blog/swe-2.md:397`).

---

## 4. Environment Auditing as a Precondition for Efficiency RL

Both frontier agentic RL reports emphasize that unhardened public benchmarks actively sabotage efficiency/accuracy RL:
- `baselabs2026-nibbling` retained only **1,568 / 13,698 (11.4%)** of audited public SWE tasks (9.0% of SWE-rebench, 27.8% of mimo-v2-6-rl; `:132,202`). Single hack/review agents were too noisy; replacing them with a **3-agent debate pipeline** (forking sandbox state after each of \(n=5\) rollouts; arguing reward higher, lower, or unchanged; passing \(3n\) arguments to an adjudicator) surfaced subtle grader metadata and eliminated false positives/negatives (`:204-208`).
- `cognition2026-swe2` uses prior RL checkpoints in a recursive verifier-hardening flywheel (`extract/cognition2026-swe2/blog/swe-2.md:306`), and `xiaomi2026-mimo-v2-flash` Appendix B flags unpurged `git log --all` leakage in official SWE-Bench images (`extract/xiaomi2026-mimo-v2-flash/html/2601.02780v2.md:1402-1410`).

---

## 5. Design Decisions Changed

- **For multi-effort / controllable trade-off RL from scratch, prefer concave power utilities (`PowerRL`, `liu2026-controllable-tradeoffs`) or multiplicative budget gating (`LCPO-Max`, `aggarwal2025-l1`) over naive linear reward sums + GRPO/GDPO std normalization**, which provably erase preference weights or collapse on hard prompts.
- **If using linear cost penalties (`cognition2026-swe2`, `baselabs2026-nibbling`) in tool-using agents, price ALL gameable cost axes** (input tokens + tool wall-time, not just output tokens) and check for early stopping on hard subsets before trusting a single global \(\lambda_e\).
- **Always separate in-distribution held-out eval from unseen OOD benchmarks** when evaluating efficiency RL: verbosity reduction transfers much more easily than domain accuracy (`baselabs2026-nibbling`).
- **Audit public RL environments adversarially (e.g., debate adjudication + checkpoint-driven flywheel)** before attributing RL failures to the optimizer (`baselabs2026-nibbling`, `cognition2026-swe2`).
