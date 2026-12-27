**Source:** *Large Language Monkeys: Scaling Inference Compute with Repeated Sampling* — [PDF](https://arxiv.org/pdf/2407.21787) · [arXiv](https://arxiv.org/abs/2407.21787)

- 2026-12-27 (Contributing-model: 4-neon): Grounded read of `extract/brown2024-large-language-monkeys/html/2407.21787.md` for multi-try work organization survey.

---

## Layer 0 — Triage Card

- **Provenance:** Bradley Brown*, Jordan Juravsky*, Ryan Ehrlich*, Ronald Clark, Quoc V. Le, Christopher Ré, Azalia Mirhoseini (*equal contribution; Stanford University, University of Oxford, Google DeepMind). arXiv:2407.21787 (Jul 2024, preprint).
- **Delta over baseline:** Systematically scales **zero-communication parallel independent sampling** (up to \(k = 10{,}000\) samples/problem on math, formal proofs, and competitive coding; \(k = 250\) multi-turn trajectories on SWE-bench Lite) across 13 models (70M–70B parameters), establishing an exponentiated power-law scaling model for coverage and isolating the **verification/selection bottleneck** when automatic verifiers are absent.
- **Strongest supported claim, regime, and failure boundary:**
  - *Strongest claim:* Coverage (\(\text{pass@}k\)) scales smoothly—often log-linearly over 4 orders of magnitude—approximated by \(c \approx \exp(a k^b)\). With automatic verifiers, repeated sampling amplifies weaker models past frontier single-sample SOTA: on SWE-bench Lite, DeepSeek-Coder-V2-Instruct jumps from **15.9% (\(k=1\)) to 56% (\(k=250\))**, beating the 43% single-sample SOTA (GPT-4o + Claude 3.5 Sonnet), and at \(k = 5\) solves **29.62%** vs. GPT-4o's **24.00%** and Claude 3.5 Sonnet's **26.70%** at \(3.6\times\) and \(4.7\times\) lower API cost (`md:10, 42, 141-163`).
  - *Failure boundary:* (1) **Precision collapse without automatic verifiers:** on MATH with Llama-3-8B-Instruct, coverage climbs from **82.9% (\(k=100\)) to 98.44% (\(k=10{,}000\))**, yet majority voting and reward-model selection (ArmoRM-Llama3-8B-v0.1, Best-of-\(N\) and RM-weighted majority vote) plateau around \(k \approx 100\), improving at most from **40.50% to 41.41%** (`md:44, 224-239`); (2) **Zero-floor competence:** Pythia (70M–12B) achieves **0% coverage** on CodeContests even at \(k = 10{,}000\) (`md:111`); (3) **Imperfect software verifiers:** 11.3% (34/300) of SWE-bench Lite tasks have flaky tests, and 28.7% (35/122) of CodeContests Python3 problems fail ground-truth solutions (`md:257-269, 471-475`).
- **Adopt-when trigger:** Use embarrassingly parallel repeated sampling (zero inter-attempt communication) whenever a **high-precision automatic verifier** exists (proof checker, unit test suite, compiler/executor) and the base model has non-zero pass@1. Do **not** scale \(k \gg 100\) with standard majority vote or off-the-shelf outcome reward models alone—invest in verification precision or sequential/interactive refinement instead.

---

## Layer 1 — Operational Spec

### 1. Parallel Sampling Protocol & Baselines (`extract/brown2024-large-language-monkeys/html/2407.21787.md:26-42, 55-91, 379-470`)
- **Zero-communication architecture:** All \(k\) attempts are generated **completely independently** with identical prompt and positive temperature (no inter-sample communication, no multi-turn execution feedback on CodeContests/MiniF2F, no learning from prior attempts, `md:26, 279-285`).
- **Two-factor decomposition (`md:28-36`):** Task success requires both **Coverage** (unbiased \(\text{pass@}k = \frac{1}{M}\sum_i (1 - \binom{N-C_i}{k}/\binom{N}{k})\), Eq. 1, `md:73-77`) and **Precision** (ability of a verifier/selector to pick a correct sample from a pool of mostly-incorrect ones).
- **Benchmarks & sampling budgets (`md:59-71, 381-470`):**
  - *Automatic-verifier tasks:* MiniF2F-MATH (130 Lean4 problems, \(k \le 10{,}000\), \(T = 0.5\), max 200 tok, 10s tactic timeout), CodeContests (140 non-image Python3 problems, \(k \le 10{,}000\), \(T = 0.6\), \(\text{top-}p = 0.95\), max 1024 tok), SWE-bench Lite (300 issues via off-the-shelf Moatless Tools + Voyage AI retrieval, \(k \le 250\) independent multi-turn trajectories, \(T = 1.6\) selected via 50-problem sweep over \(\{1.0, 1.4, 1.6, 1.8\}\)).
  - *Non-automated-verifier tasks:* GSM8K (128 random test problems, \(k \le 10{,}000\), \(T = 0.6\), max 512 tok), MATH (128 random test problems, \(k \le 10{,}000\), \(T = 0.6\), max 512 tok).
- **Models tested (`md:89-109`):** Llama-3 (8B, 8B-Instruct, 70B-Instruct), Gemma (2B, 7B), Pythia (8 sizes, 70M–12B), DeepSeek-Coder-V2-Instruct (SWE-bench Lite), vs. single-sample GPT-4o and SWE-bench Lite SOTA (CodeStory Aide: GPT-4o + Claude 3.5 Sonnet, 43%).

### 2. Quantitative Coverage Scaling & Cost-Performance Trade-offs (`md:38-42, 87-213`)
- **Coverage gains across 4 orders of magnitude (`md:38, 109`):**
  - Gemma-2B on CodeContests: \(0.02\%\) (\(\text{pass@}1\)) \(\to 7.1\%\) (\(\text{pass@}10\text{k}\)), a \(>300\times\) increase.
  - Pythia-160M on MATH: \(0.27\%\) (\(\text{pass@}1\)) \(\to 57\%\) (\(\text{pass@}10\text{k}\)).
  - DeepSeek-Coder-V2-Instruct on SWE-bench Lite: \(15.9\%\) (\(k=1\)) \(\to 56\%\) (\(k=250\)), beating 43% single-attempt SOTA by \(+13\) pp (`md:40, 91`).
  - Llama-3-8B-Instruct exceeds single-attempt GPT-4o on CodeContests and MiniF2F-MATH (`md:40, 91`).
- **Exponentiated power law (`md:174-203, 497-512`):** Coverage \(c\) as a function of sample count \(k\) fits \(\log(c) \approx a k^b\), i.e. \(c \approx \exp(a k^b)\) (Eqs. 2–3). Fit is strong across most tasks/models, though noisier than training scaling laws (e.g., Llama-3-8B-Instruct on MiniF2F-MATH deviates visibly, `md:180, 202`).
- **Self-similar S-curves within model families (`md:204-213`):** On a \(\log k\) axis, models of different sizes within the same family trace nearly identical S-curve slopes differing only by a horizontal shift \(\log(\text{pass@}k^{-1}(c))\): the multiplicative increase in \(k\) needed to move from coverage \(c\) to \(c'\) is approximately constant across model sizes within a family.
- **FLOPs-matched and dollar-matched trade-offs (`md:113-163`):**
  - *FLOPs-matched (Llama-3-8B-Instruct vs. 70B-Instruct):* On MiniF2F, GSM8K, and MATH, **8B + more samples** strictly dominates 70B at every fixed FLOP budget; on CodeContests, **70B + fewer samples** is almost always more FLOP-efficient (`md:129-135`).
  - *API-dollar-matched on SWE-bench Lite (Moatless Tools fixed, Table 1, `md:139-163`):* DeepSeek-Coder-V2-Instruct at \(k = 5\) costs \(\$0.0072/\text{attempt}\) (\(\$10.8\) total, \(1\times\)) and solves **29.62%**, beating single-attempt GPT-4o (24.00%, \(\$39\), \(3.6\times\) cost) and Claude 3.5 Sonnet (26.70%, \(\$51\), \(4.7\times\) cost).
  - *Systems efficiency note (`md:129, 287`):* Unlike latency-bound chatbot serving, parallel repeated sampling shares a single prompt prefix across \(k\) completions, enabling large batch sizes and shared-prefix attention optimizations (e.g., Hydragen, SGLang, Bifurcated Attention).

### 3. Verifier & Selection Bottlenecks (`md:214-273, 471-496, 513-529`)
- **Why standard verifiers fail to scale (`md:218-241, 513-516`):** Evaluated three selectors on 10,000-sample pools (GSM8K, MATH; Llama-3-8B/70B-Instruct) using ArmoRM-Llama3-8B-v0.1: (1) Majority Vote (plurality final answer), (2) RM + Best-of-\(N\), (3) RM + Majority Vote (sum of RM scores per unique final answer). All three **plateau around \(k \approx 100\)** while oracle coverage climbs past 95% (e.g., MATH Llama-3-8B: coverage \(82.9\% \to 98.44\%\) from \(k = 100\) to \(10{,}000\), best selector \(40.50\% \to 41.41\%\), `md:44, 237`). Majority vote cannot surface rare correct solutions (\(\le 1\%\) frequency, `md:216, 273`), and outcome RMs suffer false positives as the haystack grows.
- **Faithful reasoning signal exists (`md:239-252`):** Manual grading of 105 correct Llama-3-8B-Instruct GSM8K chains-of-thought (3/problem across pass@1 strata, Table 2) found **\(>90\%\) faithful CoTs** (96/102 valid excluding 1 mislabeled GSM8K test item, index 1042, `md:239, 517-529`), including 11/12 valid CoTs in the hardest \(0\text{--}10\%\) pass@1 bin. Thus verifier failure is a **verifier capability bottleneck**, not lucky guessing.
- **Imperfect software verifiers (`md:253-271, 471-496`):**
  - *SWE-bench Lite flakiness:* 34/300 (11.3%) instances have flaky test suites (30/34 fail even on gold solutions; e.g., unordered Python sets causing "lucky" passes). Authors re-ran flaky tests \(11\times\) with majority vote and verified trends hold on the 266-problem clean subset (`md:259, 473-496`).
  - *CodeContests false negatives:* 35/122 (28.7%) Python3 test problems have ground-truth solutions that fail the benchmark's own tests (due to multiple valid outputs or spec-violating mutated inputs), turning repeated sampling partly into "rolling the dice" against test quirks (`md:265-269`).

### 4. Relation to Sequential Scaling & Communication (`md:275-290`)
- This paper occupies the **pure parallel, zero-communication extreme** (analogous to Kim et al.'s Independent topology, except paired with an **exact/automatic verifier** rather than unverified concatenation).
- **Explicit limitations noted by authors (`md:277-290`):** (1) Diversity relies solely on sampling temperature (no prompt/metadata conditioning); (2) no multi-turn execution feedback on CodeContests/MiniF2F despite verifier availability; (3) complete isolation between attempts—no cross-attempt learning or sequential refinement; (4) no evaluation on open-ended/subjective tasks without pass-fail criteria.
