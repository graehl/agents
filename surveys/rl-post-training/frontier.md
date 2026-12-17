# Frontier overlay: RL post-training for language models

**Mode:** grounded overlay on [survey.md](survey.md), searched through 2026-12-17.
**Depth:** analysis only (provisional claim inbox, void map, falsification gate, and ranked capstone candidates; no runs launched).

---

## Provisional claim inbox

### 1. Single-effort RL transfers across all effort tiers, and MOPD eliminates per-effort length-penalty tuning
- **Exact claim:** Training RL teachers at a single reasoning effort (`medium`) transfers capability to all effort tiers (`low`–`xhigh`), and running multi-effort MOPD removes the need to tune length penalties per effort.
- **Incumbent:** Joint multi-effort RL with per-effort linear cost penalties (`cognition2026-swe2`) or single-stage preference-conditioned PowerRL (`liu2026-controllable-tradeoffs`).
- **Regime & status:** Social-media extrapolation of `baselabs2026-nibbling` (Dec 15, 2026). **Verified mismatch against primary text:** Nibbling only ran single-effort (`medium`) RL on Knowledge Work sub-experts — and *still* ran a post-MOPD RL length-reduction pass; STEM used 2 efforts (`low`+`high`) then all 5 (gaining another +0.03–0.07 on unseen tiers), and SWE trained across `low`–`xhigh`. No controlled head-to-head exists yet.
- **Authors control train & eval:** Yes (`baselabs2026-nibbling`).
- **Relevance to live decisions:** High for multi-effort RL compute budgets (avoids \(4\times\) length-penalty tuning if true).
- **Cheapest discriminating check:** Fixed-compute 2-arm ablation on a 4B–8B reasoning model (e.g., Qwen3-4B/8B on MATH/code): (A) single-effort `medium` RL + multi-effort MOPD vs. (B) joint multi-effort PowerRL (`liu2026-controllable-tradeoffs`) vs. (C) joint multi-effort linear cost penalty (`cognition2026-swe2`), reporting Pareto hypervolume across `low`/`medium`/`high`/`xhigh` on both held-out and unseen OOD suites.
- **Revisit condition:** Unscheduled reminder: 2027-03-17, or upon publication of an open multi-effort ablation (check *Rethinking Reasoning Effort Training in LLMs* and the quoted lab's next release).

### 2. Sequence-Level Score Centering (`SeqSC`) replaces MoE Routing Replay (R3) with ~2\(\times\) fewer steps
- **Exact claim:** Martingale optional-stopping `GSPO + SeqSC` trains 30B MoE models under FP4/INT4 KV quantization with 0% collapse and ~2\(\times\) fewer steps than `GSPO + SC`, eliminating R3 and its ~1 KB/token expert-index provenance cost (`zhang2026-seq-score-centering`).
- **Incumbent:** Token-level `SC + TIS + R3` (`marek2026-score-centering`, `baselabs2026-nibbling`, `zheng2025-stabilizing-rl`).
- **Regime & confounds:** Short sequences (max 1,024 tokens), plain SGD (`lr=1e-2`), 128–512 batch; **no direct head-to-head against `GSPO + R3` or `SC + TIS + R3`**, and Table 10 shows simple token-level `REINFORCE + SC` (\(a=0\)) already reaches 56.6%/52.2% with 0% collapse on the same 30B quantization benchmark.
- **Independent reproduction:** None yet (`single-source`, Dec 1, 2026).
- **Relevance to live decisions:** Directly affects MoE RL stack complexity (whether R3 storage/replay is needed for MoE single-GPU or cluster RL).
- **Cheapest discriminating check:** Matched 30B-A3B (or smaller MoE) run at 8K–16K context with AdamW under FP8 inference comparing `SC + TIS + R3` vs. `GSPO + SeqSC` vs. `SC + TIS` (no R3) on wall-clock time-to-quality and collapse rate.
- **Revisit condition:** Unscheduled reminder: 2027-03-17, or before building R3 plumbing for an MoE RL run.

### 3. Router Drift Control (`RDC + TIS`) outperforms Routing Replay (`R3`) on async MoE RL
- **Exact claim:** Dropping the top-8% length-bucketed responses by layer-averaged expert-usage TV distance (`RDC + TIS`) avoids R3's proven gradient bias and beats R3 by +4.5 pts on async AIME24/25 (`jin2026-router-drift`).
- **Incumbent:** `GRPO/MiniRL + R3 + TIS` (`zheng2025-stabilizing-rl`) or `SC + TIS + R3` (`baselabs2026-nibbling`).
- **Regime & confounds:** Qwen3-30B-A3B (thinking disabled), mild async sync (every 4 local updates), single-run peak checkpoint; **missing `GRPO + R3 + TIS` control** (compares `R3` without TIS against `RDC + TIS`) and no ablation against random 8% dropping or probability-space KL sequence filtering (TRM).
- **Independent reproduction:** None yet (`single-source`, Oct 2026).
- **Cheapest discriminating check:** Add `GRPO + R3 + TIS` and `GRPO + TIS + random-8%-drop` controls on the same Qwen3-30B-A3B FP8-vLLM async setup.
- **Revisit condition:** Unscheduled reminder: 2027-03-17.

### 4. Small-batch SC + TIS collapse and "lower \(\eta\) beats KL-to-sampler" under AdamW/Muon
- **Exact claim:** At small batch / high staleness, `SC + TIS` and `SC + MIS` still collapse via vocabulary-tail probability leaks, and lowering \(\eta\) (or raising \(B\)) strictly beats KL-to-sampler penalties (`liu2026-drift-distance`).
- **Incumbent:** `SC + TIS` / `StableReinforce` (SC + constant KL penalty) under AdamW (`baselabs2026-nibbling`, Tinker).
- **Regime & confounds:** Plain SGD only (`lr=0.03`), dense 0.8B/4B models, cyclic emulated staleness; AdamW normalizes per-parameter updates (coupling effective step size to batch variance differently from SGD).
- **Relevance to live decisions:** High for `~/draft/research/single-gpu-rl/` (small single-GPU batch sizes!).
- **Cheapest discriminating check:** Replicate 0.8B/4B staleness-15/63 small-batch grid under AdamW (`lr` swept) comparing `SC + TIS` vs. `SC + TIS + KL` vs. `SC + lower lr`.
- **Revisit condition:** Before running async single-GPU RL with batch size \(\le 64\) (unscheduled reminder: 2027-03-17).

### 5. PowerRL (`r=0.5`) scales to frontier multi-objective agentic RL without manual per-environment length tuning
- **Exact claim:** Concave power utilities (`PowerRL`, single RL stage) eliminate linear-scalarization / GDPO collapse and Pareto-dominate multi-stage baselines across reasoning effort, code precision, and search cost (`liu2026-controllable-tradeoffs`).
- **Incumbent:** Pareto-tangent linear cost penalty (`cognition2026-swe2`) or smooth/per-environment linear penalty (`baselabs2026-nibbling`).
- **Regime & confounds:** Dense 0.6B–9B models, \(m=2\) objectives only, single training seed on LLM benchmarks, strictly on-policy unbiasedness proofs (light PPO clipping used empirically), soft \(\lambda\) rather than hard budget caps.
- **Cheapest discriminating check:** Test PowerRL (\(r=0.5\)) vs. `cognition2026-swe2` Pareto-tangent linear penalty under off-policy/async SC+TIS on a 2–3 objective agentic task (accuracy + output tokens + tool time).
- **Revisit condition:** Unscheduled reminder: 2027-03-17.

### 6. OAPL survives extreme lag (`50`–`418` steps) without IS under MoE / FP8 TIM
- **Exact claim:** Squared regression of \(\beta_2 \ln(\pi/\pi_{\text{vllm}})\) onto \(r - \hat V^\star(x)\) eliminates IS, clipping, and engine alignment (`ritter2026-oapl`).
- **Incumbent:** Bounded-staleness async `SC + TIS` (`marek2026-score-centering`, `baselabs2026-nibbling`).
- **Regime & confounds:** Dense 4B/14B only, BF16 inference, clears replay buffer at every sync, unablated \(1000\times\) decoupling (\(\beta_1=1, \beta_2=10^{-3}\)), no MoE or FP8/NVFP4 stress test.
- **Cheapest discriminating check:** Stress-test OAPL on Qwen3-30B-A3B under FP8/INT4-KV sampler against `SC + TIS + R3` and `GSPO + SeqSC`.
- **Revisit condition:** Unscheduled reminder: 2027-03-17.

---

## Void map

Axes: **Training paradigm** \(\times\) **Unresolved regime / interaction**.

| Paradigm \ Regime | **AdamW / Muon + Small Batch + Async Lag** | **MoE + Quantized Sampler + Long-Horizon (>16K)** | **Far-Apart / Multi-Effort Teachers on Shared Prompts** | **Hybrid Dense OPD + Sparse ORM + TIM** |
|---|---|---|---|---|
| **Token-level SC + TIS/MIS** | `untried` (SGD only in `liu2026-drift-distance`; critical for single-GPU RL) | `filled` (production in `baselabs2026-nibbling` w/ R3, unablated) | N/A (single policy) | `untried` (ORM re-introduces \(R\delta\) drift; `yu2026-opd-mismatch` flags open) |
| **Sequence-level SC (`SeqSC`) / RDC** | `untried` (SGD, large batch, 1K len in `zhang2026-seq-score-centering`) | `untried` (`SeqSC` untested >1K len or vs. R3; `RDC` lacks `R3+TIS`) | N/A | `untried` |
| **IS-Free Regression (`OAPL`)** | `filled` (dense 4B/14B AdamW in `ritter2026-oapl`) | `untried` (MoE + FP8/NVFP4 untested; buffer clear limits async) | N/A | N/A |
| **Concave Utility Trade-offs (`PowerRL`)** | `untried` (on-policy proof; async/SC+TIS interaction untested) | `untried` (0.6B–9B dense, \(m=2\) only; \(m\ge 3\) SWE multi-cost untested) | `untried` (PowerRL vs. single-effort RL + MOPD uncompared) | N/A |
| **MOPD / Multi-Teacher OPD** | `filled` (pure OPD >200\(\times\) TIM tolerance in `yu2026-opd-mismatch`) | `filled` (`xiaomi2026-mimo-v2-flash`, `baselabs2026-nibbling`) | `in-progress` (routed MOPD filled; non-routed mixture / closest-teacher / shift-composition active in `Δ-MOPD`, `TrustMOPD`, `MOPD-Router`, `TROPD`, `arXiv:2612.11322`) | `untried` (`xiaomi2026-mimo-v2-flash` uses unablated ICEPOP+R3; `yu2026-opd-mismatch` only tests pure OPD) |

---

## Falsification gate record

`prior-art-checked` (2026-12-17):
1. *Query:* `"on-policy distillation" "mixture" OR "soft-min" OR "minimum KL" OR "closest teacher" "multiple teachers" LLM 2025 2026` + `"2606.30406" OR "2612.11322" "on-policy distillation" "multi-teacher"`.
   - **Found:** Multi-teacher non-routed aggregation is **NOT** an empty void — active 2026 work includes **\(\Delta\)-MOPD** (composing teacher-minus-base logit shifts to avoid conflicting base priors), **MOPD-Router / TrustMOPD** (dynamic confidence/reliability mixtures), **TROPD** (proximal trust-region / closest-teacher selection), **Ma et al. (2026, `arXiv:2606.30406`)** (dedicated MOPD paper), and **`arXiv:2612.11322`** (*Not All Teachers Are Reachable: A Statistical Manifold View of OPD*, Dec 2026, showing domain-routed MOPD outperforms unrouted mixtures on manifold reachability). Reclassified from `untried` to `in-progress`; **however**, specifically testing *trajectory-level soft-min / mixture reverse KL \(D_{\text{KL}}(\pi_\theta \,\|\, \sum_m w_m \pi_{T_m})\) on intentionally far-apart teachers (e.g., distinct reasoning styles or RL seeds on the same prompt) to test whether soup-like synergy emerges vs. mode collapse* remains a sharp discriminating experiment once those preprints are fetched and audited.
2. *Query:* `"single effort" "multi-effort" RL "reasoning effort" ablation LLM 2026`.
   - **Found:** *Rethinking Reasoning Effort Training in Large Language Models* (2026, documenting parameter-sharing collapse when mixing effort tiers in RL), alongside `cognition2026-swe2`, `baselabs2026-nibbling`, and `liu2026-controllable-tradeoffs`. No controlled iso-compute head-to-head of (single-effort RL + multi-effort MOPD) vs. (joint multi-effort PowerRL / linear-penalty RL) was located.
3. *Query:* `"CORO" off-policy RL LLM reinforcement learning 2026 arXiv` + OpenAlex forward-cites of `marek2026-score-centering` and `zheng2025-stabilizing-rl`.
   - **Found:** `liu2026-drift-distance` (Dec 14, 2026), `zhang2026-seq-score-centering` (Dec 1, 2026), `yu2026-opd-mismatch` (Nov 8, 2026), and `jin2026-router-drift` (Oct 15, 2026) — all fetched and grounded above. None tests `SC + TIS` small-batch collapse under AdamW/Muon, nor `SeqSC` vs. `R3 + SC + TIS` head-to-head on long-horizon MoE, nor mismatch budgets for hybrid `OPD + ORM`.

---

## Ranked capstone candidates

1. **Off-policy PowerRL + Multi-Cost Agents vs. Single-Effort RL + MOPD (Grid: `PowerRL` \(\times\) `Multi-Effort / Multi-Cost` & `Async SC+TIS`)**
   - *Why unexplored:* `liu2026-controllable-tradeoffs` (Dec 11, 2026) and `baselabs2026-nibbling` (Dec 15, 2026) appeared days apart from different communities (academic theory on 0.6B–9B dense vs. frontier 594B MoE engineering).
   - **Impact:** High — directly resolves whether single-stage concave power utilities (`PowerRL`) replace both Cognition's manual Pareto-tangent slopes and Nibbling's per-environment length penalties + MOPD effort consolidation, and tests whether efficiency RL can preserve OOD accuracy.
   - **Tractability:** High — PowerRL is a drop-in rank-weighted group advantage estimator testable on 4B–8B models in a single-node/Spot budget, directly extensible to \(m=3\) (accuracy + output tokens + tool latency) and async `SC + TIS`.
   - **Novelty-confidence:** High after falsification gate (no controlled head-to-head located; verify *Rethinking Reasoning Effort Training* first).

2. **MoE Long-Horizon Async Stabilizer Showdown: `SC + TIS + R3` vs. `GSPO + SeqSC` vs. `RDC + TIS` vs. `OAPL` under AdamW/Muon (Grid: `Stabilizers` \(\times\) `AdamW/Small-Batch` & `MoE Long-Horizon`)**
   - *Why unexplored:* `marek2026`, `liu2026-drift-distance`, and `zhang2026-seq-score-centering` all standardized on plain SGD at 512–1,024 tokens, while `jin2026-router-drift` omitted `R3 + TIS` and `ritter2026-oapl` tested dense BF16 only.
   - **Impact:** High — settles whether R3's ~1 KB/token provenance plumbing is actually needed on MoE RL, whether `liu2026-drift-distance`'s small-batch SC+TIS collapse persists under AdamW/Muon (directly governing `single-gpu-rl`), and whether IS-free OAPL survives FP8 MoE.
   - **Tractability:** High — runnable on Qwen3-30B-A3B (or a smaller MoE like Qwen3-MoE / Gemma-4-MoE) at 4K–16K context under matched realized \(\mathrm{KL}(q \,\|\, p)\).
   - **Novelty-confidence:** High — exact missing intersection confirmed across all 7 grounded stabilizer papers.

3. **Mismatch Thresholds & Stabilizers for Hybrid `OPD + ORM` Long-Horizon Consolidation (Grid: `MOPD` \(\times\) `Hybrid OPD+ORM + TIM`)**
   - *Why unexplored:* `yu2026-opd-mismatch` established `>200×` TIM tolerance for *pure* reverse-KL OPD (`SC/TIS` off), explicitly flagging that adding an ORM term (as in `xiaomi2026-mimo-v2-flash` Eq. 9 to counter `li2026-rethinking-opd`'s 10K–15K suffix collapse) re-introduces RL's non-vanishing \(R\delta\) bias.
   - **Impact:** Medium–High — determines whether production long-horizon MOPD+ORM pipelines should keep SC/TIS only on the ORM term (leaving the OPD term uncorrected!) rather than applying ICEPOP to both.
   - **Tractability:** High — simple decoupled loss ablation (`SC+TIS` on ORM only vs. both vs. neither) on a 7B model at 12K–16K trajectories under FP8/NVFP4 rollout engines.
   - **Novelty-confidence:** High — directly identified as open in `yu2026-opd-mismatch` (§8) and unablated in `xiaomi2026-mimo-v2-flash`.

4. **"Close-to-Any" Mixture Reverse-KL / Soft-Min & Separate-Lineage MOPD (Grid: `MOPD` \(\times\) `Far-Apart / Separate-Lineage Teachers`)**
   - *Why unexplored / status:* Multi-model upside spans a spectrum: nearby checkpoints (safe to weight-average, low upside) \(\to\) branched same-lineage specialists (different data/domains — where domain-routed MOPD already works today) \(\to\) **separate-lineage / separate-architecture teachers** (maximum ensemble upside, but blocked in vanilla OPD by tokenizer mismatch, low initial top-\(k\) overlap per `li2026-rethinking-opd`, and mode-intersection crushing under averaged reverse KL). Active `in-progress` 2026 neighborhood (`Δ-MOPD`, `TrustMOPD`, `MOPD-Router`, `TROPD`, `arXiv:2612.11322`, `arXiv:2606.30406`) must be grounded before claiming novelty.
   - **Impact:** High — bridging separate-lineage/separate-architecture teachers via trajectory-level mixture reverse KL \(D_{\text{KL}}(\pi_\theta \,\|\, \sum_m w_m \pi_{T_m})\) (plus tokenizer-bridged or SFT-warmstarted alignment) is where true soup-exceeding multi-model synergy lives.
   - **Tractability:** Medium — requires multi-teacher scoring on shared prompts (and cross-tokenizer logit/span alignment when architectures differ) plus auditing whether `arXiv:2612.11322` / `Δ-MOPD` / `TROPD` already bound reachability.
   - **Novelty-confidence:** Moderate (downgraded by falsification gate until the 2026 multi-teacher aggregation preprints are fetched and read).
