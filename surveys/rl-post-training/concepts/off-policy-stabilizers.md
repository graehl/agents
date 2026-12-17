# Off-Policy Stabilizers, Training–Inference Mismatch, and MoE Routing

This concept page synthesizes the grounded full-text extracts covering why ostensibly "on-policy" LLM RL collapses under decoupled inference engines, quantization, asynchronous staleness, and Mixture-of-Experts (MoE) routing — and how additive score centering, importance-sampling truncation/masking, routing replay/filtering, second-moment trust regions, and KL-regression objectives compare.

**Primary sources (all fetched and read):**
- `marek2026-score-centering`: Marek & Ryabinin (Sept 2026), *Score Centering Stabilizes Off-policy Reinforcement Learning* — [HTML](https://arxiv.org/html/2609.20807v1) · [PDF](https://arxiv.org/pdf/2609.20807v1) · [reading notes](../related-work/readings/marek2026-score-centering.md)
- `liu2026-drift-distance`: Liu, Fang & Agarwal (Dec 2026), *Drift and Distance: When Is Score Centering Enough in Asynchronous RL?* — [HTML](https://arxiv.org/html/2612.21267v1) · [PDF](https://arxiv.org/pdf/2612.21267v1) · [reading notes](../related-work/readings/liu2026-drift-distance.md)
- `zhang2026-seq-score-centering`: Zhang (Dec 2026), *Sequence-Level Score Centering Stabilizes Off-Policy LLM Reinforcement Learning* — [HTML](https://arxiv.org/html/2612.02448v1) · [PDF](https://arxiv.org/pdf/2612.02448v1) · [reading notes](../related-work/readings/zhang2026-seq-score-centering.md)
- `zheng2025-stabilizing-rl`: Zheng et al. / Qwen Team (Dec 2025), *Stabilizing Reinforcement Learning with LLMs: Formulation and Practices* — [HTML](https://arxiv.org/html/2512.01374v3) · [PDF](https://arxiv.org/pdf/2512.01374v3) · [reading notes](../related-work/readings/zheng2025-stabilizing-rl.md)
- `jin2026-router-drift`: Jin et al. (Oct 2026), *Router Drift Control: Mitigating Off-Policy Degradation in Mixture-of-Experts Reinforcement Learning* — [HTML](https://arxiv.org/html/2610.21682v2) · [PDF](https://arxiv.org/pdf/2610.21682v2) · [reading notes](../related-work/readings/jin2026-router-drift.md)
- `zheng2025-m2po`: Zheng, Zhao & Chen (Oct 2025), *Prosperity before Collapse: How Far Can Off-Policy RL Reach with Stale Data on LLMs?* — [HTML](https://arxiv.org/html/2510.01161v2) · [PDF](https://arxiv.org/pdf/2510.01161v2) · [reading notes](../related-work/readings/zheng2025-m2po.md)
- `ritter2026-oapl`: Ritter et al. (Feb 2026), *LLMs Can Learn to Reason Via Off-Policy RL* (OAPL) — [HTML](https://arxiv.org/html/2602.19362v2) · [PDF](https://arxiv.org/pdf/2602.19362v2) · [reading notes](../related-work/readings/ritter2026-oapl.md)
- `baselabs2026-nibbling`: Partridge et al. / Base Labs (Dec 2026), *Nibbling: Open-source post-training of Inkling 2 Small* — [original page](https://labs.baseten.co/articles/nibbling-open-source-post-training) · [reading notes](../related-work/readings/baselabs2026-nibbling.md)

**Cross-links:** Rollout scheduling, partial rollouts, latency lanes, and speculative decoding during RL live in [`../../training-efficiency/survey.md`](../../training-efficiency/survey.md). Practical mixed-policy defaults live in [`../../../topics/mixed-policy-rl.md`](../../../topics/mixed-policy-rl.md).

---

## 1. Error Decomposition: Drift, Distance, and Router Discontinuity

Decoupled LLM RL systems sample rollouts from an inference policy \(q\) (vLLM/SGLang, quantized weights/KV, stale weights) and compute gradients on a training policy \(p_\theta\) (Megatron/FSDP, BF16/FP32). Three distinct error mechanisms drive collapse:

1. **Additive gradient drift (`marek2026-score-centering`, `liu2026-drift-distance`):** At any prefix \(y_{<t}\), the expected off-policy policy gradient splits by the covariance identity (`extract/marek2026-score-centering/html/2609.20807v1.md:98-112`, `extract/liu2026-drift-distance/html/2612.21267v1.md:58-69`):
   \[
   \mathbb{E}_{q}[R\,s_{y_t}] = \underbrace{\mathbb{E}_{q}[R]\,\bar{s}}_{\text{drift}} + \underbrace{\mathrm{Cov}_{q}(R, s_{y_t})}_{\text{signal}}, \qquad \bar{s} = \mathbb{E}_{q}[\nabla_\theta \log p_\theta(y_t \mid y_{<t})] = -\nabla_\theta \mathcal{H}(q, p_\theta).
   \]
   On-policy (\(q = p\)), \(\bar{s} = 0\). Off-policy, \(\bar{s}\) distills the trainer toward a moving, biased copy of itself on every prefix where conditional expected advantage \(\mathbb{E}_q[A \mid y_{<t}] \neq 0\) — **which GRPO group centering does not eliminate**, because promising and flawed prefixes have nonzero conditional expectation even when prompt-level advantages average to zero (`extract/marek2026-score-centering/html/2609.20807v1.md:114-116`). Clipped or masked importance sampling (TIS, MIS, PPO, DAPO, GSPO) also leaves nonzero residual drift on clipped/masked tokens (`extract/marek2026-score-centering/html/2609.20807v1.md:66,147`).
2. **Policy distance / reweighting error (`liu2026-drift-distance`):** Even after drift is zeroed, the remaining signal is \(\mathrm{Cov}_q(R, s_{y_t})\) instead of \(\mathrm{Cov}_p(R, s_{y_t})\), whose error scales with \(\sqrt{\mathrm{KL}(q \,\|\, p_k)}\). After \(k\) SGD steps of learning rate \(\eta\) at batch size \(B\) on stale data (`extract/liu2026-drift-distance/html/2612.21267v1.md:271-297`):
   \[
   \mathrm{KL}_k \approx c_{\text{noise}}\,\frac{\eta^2 k}{B} + c_{\text{signal}}\,\eta^2 k^2.
   \]
   Larger batch \(B\) shrinks *only* the noise term (\(1/B\)); lower \(\eta\) shrinks both as \(\eta^2\); smaller staleness \(k\) shrinks noise as \(k\) and signal as \(k^2\).
3. **MoE discrete routing discontinuity (`zheng2025-stabilizing-rl`, `jin2026-router-drift`):** In top-\(K\) MoE models, token probability ratios factor into train–inference discrepancy and policy staleness conditioned on discrete active expert sets \(e_t^\pi, e_{\text{old},t}^\pi, e_{\text{old},t}^\mu\) (`extract/zheng2025-stabilizing-rl/html/2512.01374v3.md:142-154`). Worse, `jin2026-router-drift` constructs an exact counterexample proving two disjoint expert sets can produce **identical token logits, probabilities, IS ratios, and KL** while sending direct gradients to completely disjoint parameter blocks (`extract/jin2026-router-drift/html/2610.21682v2.md:227-261`). Pure probability-space stabilizers (TIS, CISPO, GSPO, SC) cannot detect this shift.

---

## 2. Stabilizer Families Compared

| Stabilizer family | Mechanism | Kills drift? | Handles distance / staleness? | Handles MoE routing? | Key overhead / failure mode | Evidence grade |
|---|---|---|---|---|---|---|
| **Token-level TIS / MIS** (`yao2025`, `zheng2025-stabilizing-rl`, `marek2026-score-centering`) | Weight by \(w_t = \min(r_t, C)\) (TIS, \(C\in[2,5]\)) or \(r_t \mathbf{1}\{r_t \in [a,b]\}\) (MIS) | Partial (residual drift on clipped/masked tokens) | Moderate (breaks under severe quantization / small batch) | No | Low (1 float/token); collapses at high noise/INT4 KV (`marek2026` 12% vs SC 30%) | `reproduced` (necessary baseline under FP8 TIM; insufficient alone at severe TIM/staleness) |
| **Token-level Score Centering (SC) + TIS/MIS** (`marek2026-score-centering`, `liu2026-drift-distance`, `baselabs2026-nibbling`) | Subtract \(\mathbb{E}_{\hat q}[w_v s_v]\) via top-\(k\) (\(k=32\text{–}128\)) head + tail rescaling | **Exact** (token-level; \(<1\%\) overhead) | **Regime-dependent:** succeeds at large \(B\) / low \(\eta\); **collapses \(5\text{–}7/9\)** at small \(B\) + high \(k\) via tail probability leaks | Partial (needs R3 or SeqSC at heavy MoE drift) | Needs top-\(k\) sampler logprobs (~1 KB/tok with R3 = 15 GB/min at 4K rollouts in `baselabs2026-nibbling`); **breaks sequence-level RL** | `reproduced` (for drift removal & quantized/large-batch RL); `contested` / bounded at small-\(B\) high-staleness (`liu2026-drift-distance`) |
| **Sequence-Level Score Centering (SeqSC)** (`zhang2026-seq-score-centering`) | Left-to-right mean-one ratio martingale \(M_t\) with optional stopping \(\tau\) + exact closed-form centering | **Exact** (\(<10^{-14}\) tabular drift; fixes GSPO 99% neg-masking) | Good (composes with per-token TIS at 64-step lag) | **Promising without R3** (30B MoE FP4/INT4 KV: 0% collapse, ~2\(\times\) fewer steps vs GSPO+SC) | \(<1\%\) step time over SC; untested vs R3 head-to-head, untested at long-CoT/AdamW | `single-source` |
| **MoE Routing Replay (R2 / R3)** (`zheng2025-stabilizing-rl`, `jin2026-router-drift`, `baselabs2026-nibbling`) | Freeze trainer expert indices to trainer-rollout (R2) or sampler-rollout (R3) | No (must pair with TIS/SC) | R2 best at \(N=2\); R3 needed at \(N=4,8\) (`zheng2025`) | **Directly** | **Proven gradient bias** (`jin2026` Props. 1–2): zeroes gradients on newly preferred experts; hurts on-policy (\(N=1\)) and degrades late in async RL (`jin2026`) | `reproduced` (production-adopted in MiMo-V2-Flash & Nibbling) with `contested` bias/staleness tradeoff |
| **Router Drift Control (RDC) + TIS** (`jin2026-router-drift`) | Drop top \(q=8\%\) responses per length bucket by layer-averaged expert-usage TV distance; keep native routing | Via paired TIS | Tested sync up to 16 mini-steps and mild async (4-step sync) | **Directly, unbiased on retained data** | Drops 8% data; `jin2026` lacks `GRPO+R3+TIS` control (confounded vs `GRPO+R3` without TIS) | `single-source` |
| **Second-Moment Trust Region (M2PO)** (`zheng2025-m2po`) | Greedily mask highest-\((\log r_i)^2\) trust-region tokens until batch \(\hat{M}_2 \le 0.04\) | No (residual drift on masked tokens; pure staleness tested) | Strong under low-LR AdamW (\(10^{-6}\)): matches on-policy at \(s=256\) across 6 dense models (1.7B–32B), cutting clipping \(20\times\) | Untested (dense only) | Untested under numerical/quantization TIM, MoE, or high-LR regimes; true breaking point \(>256\) unlocated | `single-source` |
| **KL-Regularized Optimal Advantage Regression (OAPL)** (`ritter2026-oapl`) | Regress \(\beta_2 \ln(\pi / \pi_{\text{vllm}})\) onto \(r - \hat V^\star(x)\) directly on lagged samples (no IS, no clipping) | Avoids IS altogether | Tolerates \(L=50\text{–}100\) (math) and \(L=418\) offline steps (14B code, ~3\(\times\) fewer samples than DeepCoder) | Untested (dense 4B/14B only) | Requires clearing buffer \(\mathcal{D}\) at each sync; \(1000\times\) empirical decoupling \(\beta_1=1, \beta_2=10^{-3}\) unablated; unnormalized seq log-ratio scales with length | `single-source` |

---

## 3. Paper-Specific Syntheses

### `marek2026-score-centering` — Additive Score Centering
- Proves TIM instability is online moving-teacher distillation drift \(\mathbb{E}_q[R]\bar{s}\) (`extract/marek2026-score-centering/html/2609.20807v1.md:72-116`).
- Derives the \(O(k)\) top-\(k\) tail-rescaled scalar loss (`:338-412`):
  \[
  L = -R\Big(\operatorname{sg}[w_{y_t}]\log p_{y_t} - \sum_{v \in H}\operatorname{sg}[q_v w_v - \alpha\,p_v]\log p_v\Big), \qquad \alpha = \rho\,f(1/\rho), \quad \rho = \frac{1 - \sum_{v\in H} q_v}{1 - \sum_{v\in H} p_v}.
  \]
- **Empirical highlights (296 runs, ~6,180 H100-h, SGD \(\text{lr}=10^{-2}\), max len 512–1024):** Under Qwen3-30B-A3B INT8 W/A + INT4 KV (no R3), SC reaches 30% training accuracy vs. TIS 12% and all other methods <5%; under 64-step staleness (0.6B), **SC + TIS / SC + MIS beat vanilla SC** (`:209-223`). Both \(k=32\) and \(k=128\) match full-vocab SC (`:414-422`).
- **Reading note:** [`../related-work/readings/marek2026-score-centering.md`](../related-work/readings/marek2026-score-centering.md).

### `liu2026-drift-distance` — When SC + TIS Breaks (and How to Rescue It)
- Reconciles Marek & Ryabinin (batch 512 \(\implies\) SC+TIS stable) vs. small-batch async collapses via \(\mathrm{KL}_k \approx c_{\text{noise}}\eta^2 k / B + c_{\text{signal}}\eta^2 k^2\) (`extract/liu2026-drift-distance/html/2612.21267v1.md:271-297`).
- Across 9 high-distance runs (0.8B staleness 63 batch 32/64; 4B staleness 15 batch 16), **SC alone (7/9), SC+TIS (5/9), and SC+MIS (7/9) all go unstable**, collapsing via a **9–11 step steady KL climb and vocabulary-tail probability leak** (entropy exploding 1.3–8.9) before extreme IS weights appear (`:392,629-735`).
- **Four rescues compared (`:329-442`):**
  1. *Distance at source wins:* Raising \(B\) (\(32\to 512\)), cutting \(\eta\) \(3\times\) (70% end reward, 0/3 collapse), or cutting staleness \(63\to 15\) rescues SC cleanly.
  2. *Top-\(p\) mask replay:* Prevents tail-leak collapse (0/3 for SC+TIS/MIS+top-\(p\)) but induces **entropy collapse / reward drops** (2/3 unstable for SC+MIS+top-\(p\)).
  3. *KL-to-sampler penalty (constant or decaying):* Stops collapse (0/3) but exponentially discounts earlier mini-batches in a rollout by \((1-\eta\beta\lambda)^{k-j}\), requires per-model tuning (\(\beta=0.01\) too weak on 0.8B yet stalls 4B!), and at best trails \(\eta/3\) (68.1% vs. 69.9%).
  4. *EMA-KL:* Fails at staleness 63 (3/3 collapse) because EMA drifts away from the fixed sampler.
- **Caveat:** Plain SGD only; AdamW/Muon coupling of effective step size to batch remains open (`:466-468`).
- **Reading note:** [`../related-work/readings/liu2026-drift-distance.md`](../related-work/readings/liu2026-drift-distance.md).

### `zhang2026-seq-score-centering` — Sequence-Level Score Centering (SeqSC)
- Proves naive token-level SC on sequence-level weights \(w(y)\) leaves covariance drift \(A\,\mathrm{Cov}_{q_t}(W_t(y_t), s_t(y_t))\) — even *injecting* full drift into unclipped sequence IS and causing **73% collapse on GSPO + SC** at 0.6B \(\sigma=0.01\) (`extract/zhang2026-seq-score-centering/html/2612.02448v1.md:23,81-91,888-913`).
- Replaces post-hoc sequence bounds with a mean-one running ratio martingale \(M_t = \prod_{u=1}^t r_u^a / \mu_u\) stopped at first exit \(\tau\) from predictable band \(\mathcal{B}_t\), giving exact closed-form centering (tabular drift \(<10^{-14}\), \(<1\%\) step time over SC; `:131-174,1016-1024`).
- Explains and fixes a major GSPO TIM failure: because \(\mathbb{E}_q[\log r_t] = -\mathrm{KL}\), GSPO+SC masks **99–100% of negative-rollout tokens** on 30B FP4 KV; dividing by \(\mu_t\) cuts masking to **14%** (`:639`).
- Across 15 settings (0.6B–30B), achieves **0% collapse from 4B–30B and across all quantized samplers**, lifting mean eval accuracy by **+12.7 pts (GSPO)**, **+14.6 pts (Seq-TIS)**, and **+6.6 pts (TOPR)** over token-level +SC (`:299,523-619`). On Qwen3-30B-A3B **without R3**, reaches 54.8% (GSPO+SeqSC) in **49–55% of the steps** of GSPO+SC (`:623-631`) — though note Table 10 shows simple unweighted REINFORCE+SC (\(a=0\)) already reaches 56.6%/52.2% with 0% collapse on 30B quantization (`:1716-1717`).
- **Reading note:** [`../related-work/readings/zhang2026-seq-score-centering.md`](../related-work/readings/zhang2026-seq-score-centering.md).

### `zheng2025-stabilizing-rl` & `jin2026-router-drift` — MoE Routing Replay (R2/R3) vs. Router Drift Control (RDC)
- `zheng2025-stabilizing-rl` maps three MoE regimes under FP8-infer/BF16-train on Qwen3-30B-A3B (max len 32K, mbs 1024): (1) on-policy (\(N=1\)): TIS alone wins; adding R3 adds bias with no gain; (2) mild off-policy (\(N=2\)): clipping + R2 beats R3 (keeps 1st mini-batch unbiased); (3) stronger off-policy (\(N=4,8\)): clipping + R3 is required to avoid collapse (`extract/zheng2025-stabilizing-rl/html/2512.01374v3.md:299-333`). Also shows \(\frac{1}{|y|}\) length normalization breaks the sequence-to-token first-order Taylor approximation (`:273-300`).
- `jin2026-router-drift` formalizes R3's gradient bias (Props. 1–2: zeroes expert and router-logit gradients for newly preferred experts \(j \in S^{\text{cur}} \setminus S^{\text{roll}}\); `:646-705`), shows R3 degrades late under async RL and at 16 mini-steps, and introduces **RDC** (length-bucketed top-8% response filtering by layer-averaged expert-usage TV distance) + TIS, lifting async AIME24/25 avg peak accuracy to 65.4 vs. 59.9 (TIS) and 60.9 (R3) (`:408-439`). **Critical confound:** `jin2026-router-drift` compares `GRPO+R3` *without* TIS against `GRPO+TIS+RDC`, omitting `GRPO+R3+TIS`.
- **Reading notes:** [`zheng2025-stabilizing-rl.md`](../related-work/readings/zheng2025-stabilizing-rl.md), [`jin2026-router-drift.md`](../related-work/readings/jin2026-router-drift.md).

### `zheng2025-m2po` & `ritter2026-oapl` — High-Staleness Alternatives (Dense Models)
- `zheng2025-m2po` diagnoses that fixed \(\epsilon\)-clipping scales up with staleness and preferentially kills high-entropy pivotal reasoning tokens (*First, verify, simplify*); batch-level second-moment masking (\(\hat{M}_2 \le 0.04\)) slashes clipping \(20\times\) (1.22% \(\to\) 0.06% on 32B) and matches/beats on-policy GRPO at \(s=256\) across 6 dense models (`extract/zheng2025-m2po/html/2510.01161v2.md:89-107,258-488,539`). Caveat: low-LR AdamW (\(10^{-6}\)) keeps per-step KL tiny; quantization TIM and MoE are untested.
- `ritter2026-oapl` bypasses IS entirely via KL-regularized optimal-advantage squared regression against \(\pi_{\text{vllm}}\), tolerating \(L=50\text{–}100\) (4B math, preserving entropy and Pass@256) and \(L=418\) offline steps (14B code, ~3\(\times\) fewer generations than DeepCoder; `extract/ritter2026-oapl/html/2602.19362v2.md:103-145,219-285`). Caveats: dense only, clears replay buffer at every sync, unablated \(1000\times\) \(\beta_1/\beta_2\) decoupling.
- **Reading notes:** [`zheng2025-m2po.md`](../related-work/readings/zheng2025-m2po.md), [`ritter2026-oapl.md`](../related-work/readings/ritter2026-oapl.md).

---

## 4. Design Decisions Changed

- **Never rely on GRPO group centering or bare TIS/MIS under quantized or async samplers:** Add **Score Centering** (\(k=32\text{–}128\)) + TIS/MIS for token-level RL (`marek2026-score-centering`, `baselabs2026-nibbling`), or **SeqSC** for sequence-level objectives like GSPO/TOPR (`zhang2026-seq-score-centering`) — never bolt naive token-level SC onto GSPO/Seq-TIS.
- **Keep within-rollout KL distance small at the source rather than patching small-batch SC+TIS with KL penalties:** Raise batch size \(B\) (kills noise term \(\eta^2 k / B\)), lower \(\eta\), or tighten sync staleness \(k\) before adding a KL-to-sampler penalty (`liu2026-drift-distance`).
- **On MoE models, treat routing mismatch explicitly:** For token-level RL at \(N \ge 4\) or async lag, pair SC+TIS with **R3** (production-proven in `baselabs2026-nibbling` and `xiaomi2026-mimo-v2-flash`, minding the ~1 KB/token provenance I/O cost) — or benchmark **RDC+TIS** or **SeqSC** head-to-head against `R3+SC+TIS` to avoid R3's proven frozen-route gradient bias (`jin2026-router-drift`, `zhang2026-seq-score-centering`).
- **Do NOT blindly port SC/TIS into pure on-policy distillation (OPD/MOPD):** See [`mopd-and-on-policy-distillation.md`](mopd-and-on-policy-distillation.md) (`yu2026-opd-mismatch`) — reverse-KL OPD has teacher-anchored stationarity and is slightly *hurt* by SC/TIS inside its mismatch budget.
