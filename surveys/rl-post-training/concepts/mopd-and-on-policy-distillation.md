# Multi-Teacher On-Policy Distillation (MOPD) and OPD Dynamics

This concept page synthesizes the grounded full-text extracts on **Multi-Teacher On-Policy Distillation (MOPD)** and single-teacher **On-Policy Distillation (OPD)**: when dense reverse-KL token feedback succeeds or catastrophically fails, how much training–inference mismatch OPD tolerates without RL stabilizers, what students inherit vs. forget across domains, and the open design space for combining far-apart teachers.

**Primary sources (all fetched and read):**
- `xiaomi2026-mimo-v2-flash`: Xiaomi LLM-Core Team (Jan 2026), *MiMo-V2-Flash Technical Report* — [HTML](https://arxiv.org/html/2601.02780v2) · [PDF](https://arxiv.org/pdf/2601.02780v2) · [reading notes](../related-work/readings/xiaomi2026-mimo-v2-flash.md)
- `li2026-rethinking-opd`: Li et al. (Apr 2026), *Rethinking On-Policy Distillation of Large Language Models: Phenomenology, Mechanism, and Recipe* — [HTML](https://arxiv.org/html/2604.13016v2) · [PDF](https://arxiv.org/pdf/2604.13016v2) · [reading notes](../related-work/readings/li2026-rethinking-opd.md)
- `yu2026-opd-mismatch`: Yu et al. (Nov 2026), *How Much Training-Inference Mismatch Can On-Policy Distillation Tolerate?* — [HTML](https://arxiv.org/html/2611.11450v1) · [PDF](https://arxiv.org/pdf/2611.11450v1) · [reading notes](../related-work/readings/yu2026-opd-mismatch.md)
- `adhikari2026-opd-recovery`: Adhikari, Strub & Hosking (Dec 2026), *Recovery, Transfer and Forgetting with On-Policy Distillation* — [HTML](https://arxiv.org/html/2612.13544v2) · [PDF](https://arxiv.org/pdf/2612.13544v2) · [reading notes](../related-work/readings/adhikari2026-opd-recovery.md)
- `baselabs2026-nibbling`: Partridge et al. / Base Labs (Dec 2026), *Nibbling: Open-source post-training of Inkling 2 Small* — [original page](https://labs.baseten.co/articles/nibbling-open-source-post-training) · [reading notes](../related-work/readings/baselabs2026-nibbling.md)

**Cross-links:** Foundational single-teacher on-policy GKD (`agarwal2024-gkd`, ICLR 2024) and DistiLLM live in [`../../distillation/survey.md`](../../distillation/survey.md#generative-and-context-distillation). RL forgetting resistance (*RL's Razor*) lives in [`../../forgetting-resistant-pretraining/concepts/rls-razor-and-replay.md`](../../forgetting-resistant-pretraining/concepts/rls-razor-and-replay.md).

---

## 1. Mechanism: Why MOPD Replaced Multi-Task RL and Weight Merging

Standard multi-domain RL suffers from reward-scale, rollout-length, and domain-interference ("see-saw") trade-offs; post-hoc weight merging degrades specialized RL checkpoints; and offline SFT distillation suffers exposure bias and weaker OOD transfer (`extract/xiaomi2026-mimo-v2-flash/html/2601.02780v2.md:630-644`, `extract/adhikari2026-opd-recovery/adhikari2026-opd-recovery.md:245`).

**Three-stage MOPD blueprint (`xiaomi2026-mimo-v2-flash`, `baselabs2026-nibbling`):**
1. **Stage 1 (Shared SFT / base initialization \(\pi_0\)):** Establishes compatible thinking patterns and high initial token overlap (`li2026-rethinking-opd`).
2. **Stage 2 (Domain-specialized RL teachers \(\pi_{T_d}\)):** Train separate experts per domain (avoiding cross-domain reward/length interference).
3. **Stage 3 (Multi-Teacher On-Policy Distillation):** Roll out trajectories \(y \sim \mu_\theta(\cdot \mid x)\) from the student on prompts \(x\) from domain \(d\), score each generated token in one forward pass of domain teacher \(\pi_{T_d}\) (or `Self` for non-specialized domains to anchor general capabilities), and apply the per-token reverse-KL advantage (optionally hybridized with sparse ORM/GRPO reward, Eq. 9 of `xiaomi2026-mimo-v2-flash`):
   \[
   A_{i,t}^{\text{MOPD}} = \beta \operatorname{sg}\!\left[\log \frac{\pi_{T_{d(x)}}(y_{i,t} \mid s_{i,t})}{\pi_\theta(y_{i,t} \mid s_{i,t})}\right] \;\; (+ \;\alpha \hat{A}_{\text{ORM}}).
   \]

**Granularity (`li2026-rethinking-opd`, `baselabs2026-nibbling`):** Unbiased single sampled-token log-ratio matches Student Top-\(k\) (\(k \in \{4, 16, 64\}\)) without needing full-vocabulary teacher logits; only deterministic argmax Top-1 fails via biased mode collapse (`extract/li2026-rethinking-opd/html/2604.13016v2.md:459-483`).

---

## 2. Empirical Evidence Matrix

| Claim / Phenomenon | Quantitative finding (baseline, benchmark, regime) | Evidence grade | Primary sources |
|---|---|---|---|
| **MOPD recovers RL domain teachers in one model** | MiMo-V2-Flash (309B/15B MoE): \(-0.8\) to \(+1.8\) pts vs. best RL teacher across AIME25 (94.1 vs 93.9), HMMT (84.4 vs 82.6), LiveCodeBench (83.2 vs 82.6), SWE-Verified (73.4 vs 74.2), Tau2 (80.3 vs 79.6). Nibbling (594B MoE): 74.0 vs 74.7 teachers at high effort (within ~1 pt across low/high/xhigh, 40% fewer tokens than base). Adhikari et al. (30B MoE): **97%** recovery single-teacher, **94%** two-teacher MOPD. | `reproduced` (3 independent groups across 30B–594B MoE) | `xiaomi2026-mimo-v2-flash`, `baselabs2026-nibbling`, `adhikari2026-opd-recovery` |
| **RL teachers beat SFT teachers in OPD/MOPD** | Adhikari et al. (NMC-Base 30B): **96% recovery / 61% transfer** from RL teachers vs. **75% / 28%** from SFT teachers (partially confounded by RL prompt overlap). Independently echoed in MiMo-V2-Flash Table 7: sole large shortfall (`-6.3` pts, 45.4 vs 51.7 on BrowseComp) occurs on its SFT teacher. | `reproduced` (2 independent labs; prompt-overlap confound noted) | `adhikari2026-opd-recovery`, `xiaomi2026-mimo-v2-flash` |
| **Sample efficiency & mix insensitivity** | `~3K` in-domain prompts suffice for `93–98%` recovery (prompt count, not token count, governs plateau); any domain mix share \(\ge 5\%\) recovers `91–102%` by step 75–100. | `single-source` (same-init 30B MoE) | `adhikari2026-opd-recovery` |
| **OOD transfer & zero forgetting (same-init RL experts)** | With **zero** prompts from teacher's secondary domain \(B\), OPD transfers **55%** single-teacher / **71%** two-teacher MOPD (`+39` pts over matched-prompt non-expert controls, growing `+5.6%` per token doubling, beating offline CE's `39%`). Held-out domain \(C\) shows `+18%` (zero systematic forgetting over 400 steps). | `single-source` (proprietary data/NMC-Base + Qwen3-30B) | `adhikari2026-opd-recovery` |
| **Stronger teacher can fail or regress student** | Distilling RL-trained JustRL-1.5B from *larger, higher-scoring* R1-Distill-7B regresses it identically to its pre-RL 1.5B checkpoint despite `0.75` sequence-reward AUROC. Requires (1) compatible thinking patterns (shared top-\(k\) overlap carrying 97–99% mass) and (2) genuinely new post-training knowledge beyond same-pipeline scale. | `reproduced` (mechanism in `li2026`; live failure of Qwen3-4B \(\leftarrow\) Qwen3-30B-A3B in `yu2026-opd-mismatch` App. B.6) | `li2026-rethinking-opd`, `yu2026-opd-mismatch` |
| **Long-horizon back-to-front suffix collapse** | Sweeping max length 0.5K–15K (math, 1.5B): sweet spot 3K–7K; at 10K–15K entropy spikes start in the suffix and propagate back-to-front; teacher continuation gain drops from `+0.37` (1K prefix) to `+0.02` (16K prefix). | `single-source` (1.5B math; motivates MiMo-V2-Flash's OPD+ORM hybrid) | `li2026-rethinking-opd` |
| **OPD tolerates >200\(\times\) BF16 TIM without SC/TIS; SC/TIS slightly hurt** | Plain OPD (trainer-computed \(\log p_\theta\) in \(A_t\)) passes all 12 configs up to \(D = 0.184\) nats/token (FP8 w/ L0 BF16 + async \(k=8\) gives \(1.62\times\) faster time-to-KL; emulated NVFP4 w/ L0 BF16 passes) where uncorrected REINFORCE/GRPO break at \(12\times\text{–}60\times\). Adding SC or TIS worsens held-out KL (`+2.3%` to `+7.0%`) and fails to rescue over-budget configs because failure is driven by prefix shift \(S\) (\(5.3\times\) vs. \(2.1\times\) per-token error \(T\)). | `single-source` (dense 1.5B–7B math, 200 steps; directly explains `baselabs2026-nibbling` Table 2 turning SC off in MOPD; challenges `xiaomi2026-mimo-v2-flash`'s unablated ICEPOP in MOPD) | `yu2026-opd-mismatch`, `baselabs2026-nibbling` |

---

## 3. Why OPD Tolerates Mismatch While RL Collapses (`yu2026-opd-mismatch`)

Unlike REINFORCE (whose mismatch bias \(R\delta\) stays constant even near optimality), reverse-KL OPD with **trainer-computed** \(\log p_\theta\) in \(A_t = \log p_T - \log p_\theta\) is **teacher-anchored stationary**: at a fixed prefix, logit-gradient bias satisfies \(\|g_{\text{bias}}^z\|_1 \le 2\|\delta\|_1 \|A\|_\infty \to 0\) as \(p_\theta \to p_T\) for *any* rollout engine \(q\), and corresponds to minimizing the PSD-at-optimum squared log-ratio \(\frac{1}{2}\mathbb{E}_q[(\log p_\theta - \log p_T)^2]\) (`extract/yu2026-opd-mismatch/html/2611.11450v1.md:335-346,860-872`).

**Two crucial caveats:**
1. **Must use trainer \(\log p_\theta\), not sampler \(\log q\), inside \(A_t\)** — otherwise teacher-anchored stationarity breaks (`:115,346,872`).
2. **Hybrid OPD + ORM (`xiaomi2026-mimo-v2-flash` Eq. 9) re-introduces RL's non-vanishing \(R\delta\) bias**, so mismatch tolerance of pure OPD does *not* automatically carry over when \(\alpha \hat{A}_{\text{ORM}}\) is active (`:1856`).
3. **Architecture-specific quantization traps dominate mismatch:** On DeepSeek-R1-Distill-Qwen-7B/1.5B, layer-0 **key** quantization (due to huge key-projection bias without QK-norm) accounts for **82.5% of offline mismatch and 99.95% of fixed-prefix KL** (`:259,740-760`); keeping just L0 KV cache in BF16 drops \(D\) by \(>100\times\) and makes FP8/NVFP4 pass cleanly. A 24-minute single-GPU offline admission check \(\widehat{D}(c)\) catches over-budget engines before wasting a full run (`:161-183,277-283`).

---

## 4. Far-Apart Teachers: Soup-Like Synergy vs. Mode Conflict (Open Frontier)

A natural question is whether combining **far-apart teachers** via MOPD yields model-soup-like synergy — and whether the right objective on shared prompts is "close to the average" vs. "close to *any* teacher":

- **What current MOPD actually does (domain-routed, single teacher per prompt):** Both `xiaomi2026-mimo-v2-flash` and `baselabs2026-nibbling` (and `adhikari2026-opd-recovery` §7.1) route each prompt \(x\) to **one** domain teacher \(\pi_{T_{d(x)}}\). There is no cross-teacher mixing on the same prompt.
- **What happens across the teacher-distance spectrum:**
  - *Nearby checkpoints:* Safe to weight-average directly, low upside.
  - *Branched same-lineage specialists (different data exposure or domains):* Current MOPD's sweet spot. `adhikari2026-opd-recovery` shows two same-init RL teachers \(\pi_T^{AB}, \pi_T^{BC}\) distilled only on \(A, C\) prompts transfer **71%** of shared unseen skill \(B\) (up from 55% single-teacher), with zero forgetting (though unwanted teacher traits transfer silently too, `:140,251`).
  - *Separate lineage / separate architecture (highest multi-model upside, hardest for OPD):* Different tokenizers block direct per-token reverse KL outright; even with a shared tokenizer, `li2026-rethinking-opd` demonstrates that **low initial top-\(k\) token overlap causes unrecoverable failure** unless bridged by off-policy SFT cold start (`:209,331-347`). And on shared prompts, summing per-teacher reverse KLs \(\sum_m w_m D_{\text{KL}}(\pi_\theta \,\|\, \pi_{T_m})\) optimizes toward the **geometric mean** \(\propto \prod_m \pi_{T_m}^{w_m}\) (the *intersection* of teacher supports), which crushes paths where distinct lineages disagree.
- **Alternative — "close to *any* teacher" (mixture reverse KL / soft-min / shift composition):** Minimizing \(D_{\text{KL}}\!\left(\pi_\theta \,\|\, \sum_m w_m \pi_{T_m}\right)\) or trajectory/token-level closest-teacher selection lets a student track whichever teacher's mode matches its current prefix without mode-intersection collapse. Our falsification search (2026-12-17) found this is an active `in-progress` 2026 neighborhood — notably **\(\Delta\)-MOPD** (composing teacher-minus-base logit shifts to avoid conflicting base priors), **MOPD-Router / TrustMOPD** (dynamic reliability mixtures), **TROPD** (proximal closest-teacher selection), and **`arXiv:2612.11322`** (*Not All Teachers Are Reachable*, showing domain-routed MOPD improves manifold fit over unrouted mixtures) — logged for follow-up grounding in [`../frontier.md`](../frontier.md).

---

## 5. Design Decisions Changed

- **Use Stage 1 SFT \(\to\) Stage 2 domain RL teachers \(\to\) Stage 3 MOPD** instead of multi-domain RL balancing or weight merging when consolidating 3+ domains (`xiaomi2026-mimo-v2-flash`, `baselabs2026-nibbling`, `adhikari2026-opd-recovery`), keeping `~3K` prompts per domain (mix ratio \(\ge 5\%\) is forgiving) and using `Self` as teacher on non-specialized domains to guard general skills.
- **Verify thinking-pattern compatibility before running OPD** (check initial top-\(k\) overlap ratio \(\mathcal{M}_{\text{overlap}}\) and overlap mass); if teacher and student diverge in style/family, run a short off-policy SFT cold start first (`li2026-rethinking-opd`). Prefer **RL teachers over SFT teachers** (`adhikari2026-opd-recovery`, `xiaomi2026-mimo-v2-flash`).
- **For pure reverse-KL OPD, keep SC/TIS off and screen rollout quantization with a cheap offline KL check \(\widehat{D}(c)\)** (protecting outlier layers like L0 keys on non-QK-norm architectures), always computing \(A_t\) with trainer \(\log p_\theta\) (`yu2026-opd-mismatch`, `baselabs2026-nibbling`). If adding an ORM term for long-horizon (`>10K`) trajectories to counter back-to-front suffix collapse (`li2026-rethinking-opd`), re-enable RL mismatch stabilizers (`xiaomi2026-mimo-v2-flash`).
