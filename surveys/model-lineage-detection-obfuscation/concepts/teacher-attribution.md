# Teacher & Distillation Lineage Attribution

> Post-hoc auditing methods that determine whether a released student LLM was trained on synthetic outputs from a specific teacher LLM, without requiring proactive watermarks or API request logs — and the structural surfaces where such attribution fails or can be evaded.

## Overview & Regime Comparison

Post-hoc teacher attribution splits along two axes: **(1) auditor access** (token log-probabilities + a pre-distillation checkpoint $R$ vs. text outputs only) and **(2) signal carrier** (likelihood shifts over teacher completions vs. recurring syntactic/stylistic structure). The two primary papers in this node represent the leading methods on each side and directly evaluate one another on shared benchmarks:

| Dimension | DistillDetect (`rawat2026-ref-distillation`) | SCOUT (`jang2026-scout`) |
| --- | --- | --- |
| **Auditor access** | Logits of student $S$ + pre-distillation reference $R$; candidate texts $T_k(x)$ | Current text outputs of $S$ and candidates $T_k$ only (no weights, logprobs, or $R$) |
| **Signal carrier** | Reference-normalized NLL gap $-\big(\ell_S(x, y^{(k)}) - \ell_R(x, y^{(k)})\big)$ + o1 Unicode/ASCII loss gap | Contrast-filtered ($\lambda = 0.15$) PoS $n$-gram ($n \in \{3,4,5\}$) cosine distance, pool-centered & scaled |
| **Closed-set math (immediate SFT & R1-distill)** | **100% Agg.** (19/19 controlled, 7/7 wild) — `reproduced` | **100%** (19/19 controlled, 7/7 wild original pool) — `single-source` |
| **Retrospective after RL / DPO / self-play** | **12/12** math if true $S^{(0)}$ known; **3/12** if $R = S^{(1)}$; **0/12** OASST1, **4/12** Dolly — `single-source` | **12/12** across all 4 probes (OMI, s1, OASST1, Dolly) — `single-source` |
| **Open-set detection (threshold transfer)** | **13/19** (0 FP S-out) / **5/19 FP** T-out (`rawat2026`); **11/19** math, **13/19** conv, **3–12/19 FP** (`jang2026`) — `contested` | **18/19** math, **15/19** conv, **0/19 FP** (both S-out & T-out); AUC **1.000 / 0.970** — `single-source` |
| **Sibling-enriched candidate pool (16-way)** | **6/7** exact DeepSeek-R1 recovery (`R = S^{(0)}`) — `single-source` | **1/7** exact recovery (all output-only methods collapse) — `single-source` |
| **Second-stage SFT on new source $B$** | Redirects to $B$ in **14/18** arms — `single-source` | Redirects to $B$ in **18/18** (and **36/36** at $\ge 25\%$); recovery of $A$ with $B$ removed drops to **6/18** (chance) — `single-source` |

---

## rawat2026-ref-distillation

- **Paper:** Rawat, Chen, Anand, Duan, Rotsted, & Min (2026), *Reference-Based Distillation Detection in LLMs* — [arXiv HTML](https://arxiv.org/html/2607.09692) · [PDF](https://arxiv.org/pdf/2607.09692)
- **Reading note:** [rawat2026-ref-distillation.md](../related-work/readings/rawat2026-ref-distillation.md)

### Mechanism
DistillDetect adapts reference-based membership inference to teacher attribution. Rather than scoring candidate teacher outputs $y^{(k)} = T_k(x_i)$ under $S$ directly (which favors generically high-probability text), it measures the relative log-likelihood gain over an earlier-generation or pre-distillation checkpoint $R$ from the same lineage: $\mathbf{f}(T_k(x_i), S) = -(\ell_S(x_i, y_i^{(k)}) - \ell_R(x_i, y_i^{(k)}))$, truncating outputs to 2,048 tokens. Binary open-set detection tests whether the top-two mean score margin $\delta = \bar{s}_1 - \bar{s}_2$ significantly exceeds a calibration-fold F1-optimal threshold $\tau$ (one-sided paired $t$/Wilcoxon test with Bonferroni correction $p^* = \min(1, (K-1)p) < 0.05$) and requires agreement across two prompt sets. A complementary **o1/o3 glyph diagnostic** measures the reference-normalized loss increase $\Delta_{\text{ASCII}} = \overline{\mathcal{L}}_{\text{ASCII}} - \overline{\mathcal{L}}_{\text{Unicode}}$ when non-ASCII UTF-8 characters are `\uXXXX`-escaped.

### Graded effectiveness claims
- **Closed-set single-teacher identification on math SFT (`reproduced`):** Against non-reference MIA (raw likelihood, ZLIB, Min-$k$, reverse likelihood) and string/embedding baselines on 19 controlled 1.5–4B SFT students (4-way pool, cross-dataset OMI/s1 probes) and 7 real-world DeepSeek-R1 distills (10-way pool), DistillDetect achieves **100.0% Agg.** (99.9–100.0% Per-sample controlled; 97.2% wild) vs. 0.0% Agg. for non-reference logit baselines on reasoning teachers. Independently reproduced by `jang2026-scout` on the 7 wild R1 models (7/7) and 12 post-RL R1 descendants on math probes (12/12 when given true $S^{(0)}$). Emerges after as few as **32 SFT examples** (`single-source`) and transfers to code probes (MBPP, 100.0% Agg., `single-source`).
- **Open-set binary detection (`contested` / regime-sensitive):** Against teacher-removed controls, `rawat2026-ref-distillation` reports 82.9% cell accuracy (63/76, 0/19 FP, 13/19 detected — 12/12 on reasoning teachers but only **1/7** on non-reasoning Llama-3.3-70B-Instruct) under student holdout, dropping to 60.5% (46/76, 5/19 FP) under teacher holdout, and 92.9% (26/28, 6/7 detected, 0/7 FP) on wild R1 distills. Re-evaluation by `jang2026-scout` on the same 1.5–4B math cohort and a new conversation cohort finds weaker open-set separation (AUC 0.859 math / 0.826 conv; 11/19 and 13/19 detected; 3–5/19 FP S-out, 10–12/19 FP T-out).
- **o1/o3 Unicode–ASCII diagnostic (`single-source`):** On 100 OMI probes, separates 4/4 controlled o1-distilled students ($\Delta_{\text{ASCII}} \in [+0.0573, +0.0732]$, $p < 10^{-15}$) from 9 U.S. within-family controls (all $\le +0.0373$, CIs disjoint), and flags large positive gaps on DeepSeek-R1 ($+0.937$) and GPT-OSS-120B/20B ($+0.32$ to $+0.83$), though the authors explicitly caveat wild calls as non-conclusive cues.

### Key failure modes
- **Hidden reasoning traces:** Scoring DeepSeek-R1 final answers without CoT collapses accuracy from **100.0% to 0.0% Agg.** (0.5% Per-sample).
- **Missing or mismatched reference $R$:** Using a non-instruct base model as $R$ for an instruct student collapses GPT-OSS-120B teacher identification from **100.0% to 0.0% Agg.**; using an already-distilled checkpoint $R = S^{(1)}$ collapses retrospective R1-descendant attribution to **3/12** (`jang2026-scout`).
- **Custom distillation templates:** Unknown OMI CoT instructions drop accuracy from **100.0% to 50.0% Agg.** (partially recovered to 75.0% via student few-shot exemplars).
- **Out-of-domain conversation probes on math-distilled descendants:** Drops to **0/12** on OASST1 and **4/12** on Dolly (`jang2026-scout`).

---

## jang2026-scout

- **Paper:** Jang, Kim, Oh, Hwang, & Ok (2026), *Retrospective Distillation Attribution via Normalized Response Similarity* — [arXiv HTML](https://arxiv.org/html/2609.32749) · [PDF](https://arxiv.org/pdf/2609.32749)
- **Reading note:** [jang2026-scout.md](../related-work/readings/jang2026-scout.md)

### Mechanism
SCOUT is a training-free, output-only method that requires only current text responses from $S$ and candidate teachers $\mathcal{T}$. It extracts NLTK Penn Treebank PoS $n$-gram counts ($n \in \{3, 4, 5\}$) from the first 2,000 characters of each response, averages each candidate's vectors into a centroid profile $\Phi(T_k)$, drops the lowest-contrast $\lambda = 0.15$ fraction of features (by coordinatewise coefficient of variation across candidates), computes cosine distance $\delta_i(S, T_k)$, and standardizes each candidate's distance against inter-candidate null prompt means $\mu_i(T_k)$ and pooled standard deviation $\sigma(T_k)$ to yield $Z(S, T_k)$. Open-set abstention thresholds the top-two gap $G(S)$.

### Graded effectiveness claims
- **Retrospective closed-set attribution after RL / DPO / self-play (`single-source`):** Against DistillDetect, PoS Templates, and LLM judges (Mistral Medium 3.1, Solar Pro 4) on 12 public DeepSeek-R1-Distill descendants (10 with no further R1 exposure) + 2 parents + 2 pre-distillation bases in 10-way pools, SCOUT achieves **12/12 descendants, 2/2 parents, 2/2 bases** on all four probes (OMI, s1, OASST1, Dolly), whereas all other output-only methods drop to **0–1/12** on conversation probes and DistillDetect ($R = S^{(0)}$) drops to **0/12** (OASST1) and **4/12** (Dolly). Achieves **10.7/12** (OMI) and **11.7/12** (Dolly) with only **5 prompts**.
- **Controlled open-set detection & threshold transfer (`single-source`):** Against DistillDetect, PoS Templates, and LLM judges on 1.5–4B Math (19 students), 1.5–4B Conversation (19 students), and 7–8B Math (21 students), SCOUT attains student-level AUCs of **1.000**, **0.970**, and **0.993** (19/19, 17/19, 20/21 at 0 FP), and under fold-fitted thresholds detects **18/19** math and **15/19** conversation students with **0/19 FP** under both student-backbone and teacher holdouts (vs. 3–12/19 FP for DistillDetect).
- **Trajectory persistence & diffusion LLMs (`single-source`):** Across 13 public checkpoint ladders (OLMo 2/3, OLMoE, Skywork-OR1, AceReason, Sky-T1, DeepDive, Merlinite), teacher-directed margin $\Delta G_T > 0$ holds in **68/68** post-distillation checkpoint–probe observations (including 42 post-DPO/RL observations). On masked-diffusion **Dream-7B** (mixed GPT-4o + Claude 3.5 Sonnet SFT) and 4 post-training branches, margins toward *both* teachers remain positive across all branches.
- **Robustness to surface controls (`single-source`):** Retains 19/19 positive $\Delta G_T$ across all 24 markup-canonicalization $\times$ window-length (500–2,000 chars) $\times$ window-position conditions, survives `<think>`/channel scaffold stripping, and is invariant to teacher/candidate decoding changes (0/39 verdict flips; 19/19 under equalized decoding).

### Key failure modes
- **Second-stage SFT source switching:** Continuing SFT on a second source $B$ redirects SCOUT to $B$ in **36/36** arms by 25% of an 800-example round, and after 1,000 examples reduces recovery of original teacher $A$ (even with $B$ removed from the pool) to **6/18 — exact random chance**.
- **Sibling-enriched candidate pools:** Adding 6 R1-distilled sibling models to the 10-candidate pool collapses SCOUT (and every other output-only method) from **7/7 to 1/7** exact DeepSeek-R1 selections, matching Proposition 3's limit on pair-specific lineage affinity.
- **Contrast-filter $\lambda$ sensitivity:** Zero-FP open-set detection and 12/12 conversation attribution hold only around $\lambda \in [0.10, 0.15]$; at $\lambda = 0.25$, false positives spike to 13–21/21 on math and OASST1 retrospective attribution falls to **1/12**.

---

## Obfuscation & Evasion Analysis

Combining both papers clarifies what **does not** hide distillation versus what **credibly breaks** current attribution:

### Ineffective / weak obfuscation attempts
1. **Standard RL / DPO / self-play post-training:** Optimizes task reward without rewriting the student's syntactic or likelihood profile. Both DistillDetect (on math, given $S^{(0)}$) and SCOUT (on math and conversation, without $S^{(0)}$) still achieve 12/12 attribution on public RL/DPO descendants of R1-Distill.
2. **Cosmetic surface stripping & decoding changes:** Removing `<think>` tags, channel labels, Markdown/LaTeX formatting, truncating outputs, or changing sampling temperature/top-$p$ leaves PoS $n$-gram signatures intact (19/19 positive $\Delta G_T$; 0/39 flips).
3. **Training on small volumes or different domains:** As few as 32 SFT examples trigger DistillDetect; math-distilled models still leak on code (DistillDetect) and conversation (SCOUT) probes.

### Credible evasion & obfuscation surfaces
1. **Second-stage SFT "style laundering" (strongest demonstrated evasion):** Following unauthorized distillation from $A$ with a modest SFT round ($\approx 200$–$1{,}000$ responses) from a clean/permitted teacher $B$ overwrites output-only syntactic profiles completely (18/18 redirection; 6/18 chance recovery of $A$ even with $B$ removed) and also redirects reference-based DistillDetect in **14/18** arms (`jang2026-scout`, Appendix C.5). *Utility bottleneck:* switching to a weaker $B$ costs 10.5–13.6 pts on math benchmarks; using a matched-strength or self-rewritten/RL-verified clean corpus $B$ is the key open evasion regime.
2. **Breaking the reference-checkpoint anchor (defeats DistillDetect):** Reference-based MIA fails without a closely matched, instruction-aligned pre-distillation checkpoint $R$ (0% Agg. with base-vs-instruct mismatch; 3/12 when $R = S^{(1)}$; inconclusive on GPT-OSS). Distilling during pretraining/midtraining prior to any public checkpoint, or withholding intermediate checkpoints and logprobs, neutralizes DistillDetect entirely.
3. **Withholding reasoning traces + ASCII/style normalization (defeats DistillDetect & o1 glyph cues):** Training on final answers or heavily rewritten/compressed traces collapses DistillDetect to 0% Agg. on R1; canonicalizing non-ASCII Unicode to ASCII eliminates the o1 $\Delta_{\text{ASCII}}$ signal; custom system prompts during teacher generation halve DistillDetect accuracy (100% $\to$ 50% Agg.) before few-shot adaptation.
4. **Lineage / sibling crowding (defeats output-only exact attribution):** In ecosystems with many public derivatives of the same teacher, output-only methods collapse to 1/7 exact teacher recovery (`jang2026-scout`, Appendix D.2), creating plausible deniability among siblings unless a pre-distillation checkpoint $S^{(0)}$ is available.
5. **Unresolved high-priority evasion surfaces (neither paper tests):**
   - **Pre-SFT paraphrasing / rewriting pipelines** (teacher $A$ generates reasoning, cheaper/open model $B$ rewrites syntax & formatting before SFT) — explicitly flagged as open by both papers.
   - **Multi-teacher mixtures** (e.g., 3–5 teachers blended per batch) in blind open-set attribution — only teacher-aware Dream-7B margins are measured in `jang2026-scout`, and `rawat2026-ref-distillation` assumes single-teacher SFT.
   - **Adaptive syntactic/likelihood-regularized training** (e.g., penalizing distinctive teacher PoS $n$-grams or mixing human-written trajectories) and **non-English / code-only** regimes.
