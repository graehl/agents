# Fitness-Gated Evolutionary / Archive-Mediated Search

> **Grounding:** Grounded (fetch + full-text read of primary extracts). Covers `novikov2025-alphaevolve` and `lange2025-shinkaevolve`.

## Overview & Mechanism

In domains with an automated, programmatic evaluator, **evolutionary program search** enforces the strictest possible communication protocol: **zero inter-agent chat; every unit of communication is a fitness-scored artifact (code diff/file) persisted to a shared database.**

- **AlphaEvolve (`novikov2025-alphaevolve`):** Asynchronous MAP-Elites + island-model program database fed by an ensemble of frontier LLMs (Gemini 2.0 Flash for throughput + Pro for deep jumps) proposing full-file diffs, evaluated by automated multi-metric/cascade verifiers, with optional meta-prompt evolution.
- **ShinkaEvolve (`lange2025-shinkaevolve`):** Open-source, sample-efficient evolution targeting 10s–100s of samples rather than thousands via three mechanisms: (1) **performance + novelty weighted parent sampling** (avoiding both Hill Climbing's local optima and Best-of-\(N\)'s lack of compounding), (2) **code-embedding rejection sampling** (\(\eta = 0.95\)) to filter near-duplicate mutations before expensive evaluation, and (3) **UCB1 bandit LLM ensemble selection** shaped by improvement over parent baseline.

This paradigm is the direct cousin of Paradigm's artifact-only relay swarms (`robinson2026-swarm-scaling-laws`), generalizing "pass only the single best artifact" to a **diversity-preserving fitness archive** that guards against premature convergence onto a polished lower-ceiling design.

---

## Graded Effectiveness Claims

| Claim | Grade | Baseline, Benchmark & Regime | Sources |
| :--- | :--- | :--- | :--- |
| **Archive-mediated LLM evolution discovers novel algorithms and production systems improvements in thousands of samples** | `single-source` | Surpasses SOTA on **14/54** matrix-multiplication tensor sizes (matches 38/54), including **rank-48** \(4\times 4\) complex matmul (first improvement over Strassen's 49 in 56 years, 15-mutation lineage); beats SOTA on **~20%** (matches ~75%) of >50 open math problems (11D kissing **593** vs. 592; \(n=26\) circle packing **2.635** vs. 2.634). Production: **+0.7%** Google Borg fleet compute, **+23%** Gemini Pallas matmul kernels (**1%** end-to-end training cut), **+32%** XLA FlashAttention kernel IR. | `novikov2025-alphaevolve` |
| **Removing archive evolution (independent Best-of-\(N\)) substantially degrades discovery** | `single-source` | 3-seed ablations on tensor decomposition & kissing numbers (`novikov2025-alphaevolve` Fig. 8) and circle packing (`lange2025-shinkaevolve` Fig. 9): Best-of-\(N\) performs worst, pure Hill Climbing plateaus early, and archive-mediated evolution wins cleanly. *(Exact numeric table omitted in AlphaEvolve Fig. 8.)* | `novikov2025-alphaevolve`, `lange2025-shinkaevolve` |
| **Novelty-weighted parent sampling + embedding rejection + UCB1 LLM bandit cuts sample budget by an order of magnitude** | `single-source` | Beats AlphaEvolve's \(n=26\) circle packing SOTA (2.635) in only **150 samples**, reaching **2.635983** (2.6359828 exact after \(10^{-8}\) shrink). Also evolves a 7-call AIME scaffold in **75 gens**, lifts ALE-Bench LITE by **+2.3%** in **50 gens**, and discovers a transferring MoE load-balancing loss in **20–30 gens**. Code-embedding rejection (\(\eta=0.95\)) gives a large lift; adding an LLM novelty judge adds only marginal extra gain. | `lange2025-shinkaevolve` |

---

## Per-Paper Summaries

### novikov2025-alphaevolve
- **Primary links:** [arXiv HTML](https://arxiv.org/html/2506.13131) · [PDF](https://arxiv.org/pdf/2506.13131) · [Reading note](../related-work/readings/novikov2025-alphaevolve.md)
- **Contribution:** Scales FunSearch from single functions + millions of samples to full multi-function codebases + thousands of frontier LLM samples using MAP-Elites/island archives and cascade evaluators.
- **Limits:** Proprietary system; database hyperparameters, exact per-task sample counts, and dollar costs are undisclosed; requires an automated programmatic evaluator.

### lange2025-shinkaevolve
- **Primary links:** [arXiv HTML](https://arxiv.org/html/2509.19349) · [PDF](https://arxiv.org/pdf/2509.19349) · [Reading note](../related-work/readings/lange2025-shinkaevolve.md)
- **Contribution:** Open-source (Apache 2.0) sample-efficient program evolution combining weighted parent sampling, embedding-based novelty rejection, and UCB1 bandit LLM selection; also shows relaxed surrogate verification + exact post-processing improves sample efficiency.
- **Limits:** Appendix B reveals not all three innovations are enabled on every benchmark (AIME disables UCB1, ALE-Bench disables embedding rejection, Circle Packing sets `migration_rate=0.0`); async queues suffer "off-archiveness" bias toward faster LLMs.
