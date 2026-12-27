# Parallel vs. Serial Test-Time Compute Baselines

> **Grounding:** Grounded (fetch + full-text read of primary extracts). Covers `brown2024-large-language-monkeys` and `snell2024-test-time-compute`.

## Overview & Mechanism

Before adding inter-try communication, two zero-communication or single-thread baselines set the bar:

1. **Repeated Independent Sampling (`Best-of-N` / `Pass@k`):** Draw \(k\) independent samples with zero inter-try communication (`brown2024-large-language-monkeys`). Coverage scales log-linearly over orders of magnitude (\(c \approx \exp(a k^b)\)), but realized accuracy is strictly gated by the **selection/verification bottleneck**.
2. **Difficulty-Conditioned Parallel vs. Sequential Allocation:** Trade off parallel exploration (Best-of-\(N\), PRM beam/lookahead search) against sequential revision (iteratively conditioning on the previous attempt) based on estimated problem difficulty (`snell2024-test-time-compute`).

Together, these baselines explain *both* why naive communication is hard to beat (independent sampling already covers massive solution space cheaply) *and* why pure parallel sampling fails on hard problems (without an exact verifier, selection plateaus near \(k \approx 100\), and uniform allocation wastes up to \(4\times\) compute).

---

## Graded Effectiveness Claims

| Claim | Grade | Baseline, Benchmark & Regime | Sources |
| :--- | :--- | :--- | :--- |
| **Independent repeated sampling scales coverage log-linearly and lets weaker models beat frontier single-shot** | `single-source` | SWE-bench Lite: DeepSeek-Coder-V2-Instruct rises from **15.9%** (\(k=1\)) to **56%** (\(k=250\)), surpassing 43% single-shot SOTA (GPT-4o / Claude 3.5 Sonnet); at \(k=5\), solves **29.62%** vs. GPT-4o (**24.00%**) and Sonnet (**26.70%**) at **\(3.6\times\text{--}4.7\times\)** lower API cost. | `brown2024-large-language-monkeys` |
| **Without an automatic verifier, Best-of-\(N\) / Majority Vote plateaus around \(k \approx 100\)** | `single-source` | MATH (Llama-3-8B-Instruct): oracle coverage rises **82.9%** (\(k=100\)) \(\to\) **98.44%** (\(k=10{,}000\)), yet Majority Vote, ArmoRM Best-of-\(N\), and RM-weighted MV all plateau near \(k=100\) (best moves only **40.50% \(\to\) 41.41%**). Even software test suites are noisy: **11.3%** of SWE-bench Lite and **28.7%** of CodeContests Python3 problems fail gold solutions. | `brown2024-large-language-monkeys` |
| **Difficulty-conditioned parallel+sequential allocation cuts test-time compute by up to \(4\times\) vs. uniform Best-of-\(N\)** | `single-source` | MATH (PaLM 2-S*, 5 difficulty bins): adaptive allocation matches uniform Best-of-\(N\) using **\(4\times\) less compute** for both iterative revisions (64 vs. 256 samples) and PRM tree search (16 vs. 64 samples). Easy bins (1–2) favor **100% sequential revision**; hard bins (3–4) favor an **interior parallel+sequential mix** or PRM beam search; bin 5 sees minimal gain from any strategy. | `snell2024-test-time-compute` |
| **Unverified sequential revision regresses frequently** | `single-source` | On MATH, **\(\approx 38\%\)** of correct answers regress to incorrect on the next sequential revision step, making verifier-based selection across revisions mandatory. PRM beam/lookahead search also degrades on easy bins by over-optimizing PRM flaws. | `snell2024-test-time-compute` |

---

## Per-Paper Summaries

### brown2024-large-language-monkeys
- **Primary links:** [arXiv HTML](https://arxiv.org/html/2407.21787) · [PDF](https://arxiv.org/pdf/2407.21787) · [Reading note](../related-work/readings/brown2024-large-language-monkeys.md)
- **Contribution:** Establishes power-law coverage scaling (\(c \approx \exp(a k^b)\)) up to \(k=10{,}000\) across GSM8K, MATH, MiniF2F, CodeContests, and SWE-bench Lite, and isolates the verifier/selection plateau vs. automatic-verifier regimes.
- **Limits:** Zero inter-try communication; relies on oracle test suites for SWE-bench/CodeContests coverage curves (noting flaky tests on 11.3%–28.7% of problems).

### snell2024-test-time-compute
- **Primary links:** [arXiv HTML](https://arxiv.org/html/2408.03314) · [PDF](https://arxiv.org/pdf/2408.03314) · [Reading note](../related-work/readings/snell2024-test-time-compute.md)
- **Contribution:** Formulates compute-optimal test-time scaling conditioned on model-specific difficulty bins, comparing Best-of-\(N\), PRM beam/lookahead search, and sequential revisions, plus a pretraining-vs-inference FLOP exchange equation \(M + \frac{3}{R}(M-1)\).
- **Limits:** Evaluated primarily on MATH with PaLM 2-S* + custom PRMs; bin-5 hardest problems still resist pure test-time scaling and favor larger pretrained models at high inference load (\(R = 22\)).
