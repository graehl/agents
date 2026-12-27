# Hybrid Parallel + Serial Aggregation & Distillation

> **Grounding:** Grounded (fetch + full-text read of primary extracts). Covers `venkatraman2025-rsa`, `kim2026-pdr-rtv`, and `lee2026-aggagent`.

## Overview & Mechanism

When no cheap exact verifier exists (or trajectories are too long to concatenate verbatim), pure Best-of-\(N\) hits a selection ceiling while pure sequential refinement locks in or regresses. Three 2025–2026 mechanisms organize communication across parallel tries at **structured synthesis boundaries** rather than free-form chat:

1. **Recursive Self-Aggregation (`RSA`, `venkatraman2025-rsa`):** Maintains a population \(\mathcal{P}_t\) of \(N\) candidate reasoning chains; at each of \(T\) serial rounds, samples \(K\)-subsets from \(\mathcal{P}_{t-1}\) and asks the model to synthesize a stronger candidate by combining valid fragments—bridging parallel exploration (\(N\)) and serial refinement (\(T\)).
2. **Parallel-Distill-Refine + Recursive Tournament Voting (`PDR+RTV`, `kim2026-pdr-rtv`):** For long-horizon agentic coding, distills each parallel rollout into a compact **structured summary**, runs pairwise tournament voting (\(G=2\)) over summaries to select the top \(K\) candidates, then launches fresh-container Iter-1 rollouts conditioned on those \(K\) summaries before a final RTV selection.
3. **Agentic Aggregation (`AggAgent`, `lee2026-aggagent`):** Instead of lossily compressing long-horizon trajectories into flat text summaries, mounts \(K\) parallel trajectories as an **in-memory searchable tool environment** (`get_solution`, `search_trajectory`, `get_segment`, `finish`) so an aggregator agent selectively inspects evidence on demand.

---

## Graded Effectiveness Claims

| Claim | Grade | Baseline, Benchmark & Regime | Sources |
| :--- | :--- | :--- | :--- |
| **RSA beats budget-matched Majority Voting, rejection sampling, and 10-step self-refinement** | `single-source` | Qwen3-4B-Instruct-2507 (\(N=16, K=4, T=10\), 160 samples): beats MV and self-refinement on **5/6** benchmarks — AIME-25 **73.18%** vs. **68.33%** MV / **53.33%** self-refine / **43.91%** base; HMMT-25 **47.55%** vs. **39.17%**; LiveCodeBench-v6 **56.72%** vs. **51.40%**. *Loses* to MV on multiple-choice SuperGPQA (**47.39%** vs. **48.2%**). On ARC-AGI-2, Gemini 3 Flash + RSA jumps **37.78% \(\to\) 59.31%** (~10% of Deep Think cost). | `venkatraman2025-rsa` |
| **Standard RL degrades test-time aggregation unless aggregation-aware RL is used** | `single-source` | Training with standard RLOO hurt test-time RSA on **4/5** tasks due to train/test shift; 50/50 aggregation-aware RL fixed the regression and transferred OOD to LiveCodeBench. Largest marginal gain comes from \(K=1 \to 2\). | `venkatraman2025-rsa` |
| **PDR+RTV lifts frontier coding Pass@1 while halving second-round step count** | `single-source` | 5 frontier models (\(N=16, T=2, K=4, G=2, V=8\)): lifts Pass@1 by **+4.35 to +8.39 pp** on SWE-Bench Verified (Claude-4.5-Opus **70.94% \(\to\) 77.60%**, Gemini-3.1-Pro **72.25% \(\to\) 76.60%**) and **+7.32 to +16.20 pp** on Terminal-Bench v2.0 (Opus **46.95% \(\to\) 59.09%**, Gemini-3.1-Pro **52.49% \(\to\) 64.77%**), cutting Iter-1 steps roughly in half (Opus 41.23 \(\to\) 14.31). Select-\(K\) beats random-\(K\) and single-rollout refinement. | `kim2026-pdr-rtv` |
| **PDR exhibits sharp bimodal context-quality polarization (can hurt Pass@16)** | `single-source` | Iter-1 Pass@1 swings from **0.0–3.8%** (when 0/4 selected summaries pass) to **91.0–99.8%** (4/4 pass). On SWE-Bench, Opus Iter-1 **Pass@16 drops 85.40% \(\to\) 81.20%** as 0/16-pass tasks rise (73 \(\to\) 94) while 16/16-pass tasks jump (209 \(\to\) 350). | `kim2026-pdr-rtv` |
| **Tool-based AggAgent beats solution-only, summary, and RAG aggregation at low cost overhead** | `single-source` | \(K=8\) parallel trajectories across 6 long-horizon benchmarks & 3 models: **+13.3 to +17.9 pp** over Pass@1 and **+2.4 to +5.3 pp** avg over best baseline (`SolAgg`), up to **+10.3 pp** on deep research, adding only **5.7%** cost overhead (vs. **41%** for Summary Aggregation, which even drops below Pass@1 on GLM Healthbench-Hard: **7.35** vs. **8.67** vs. AggAgent **27.99**). | `lee2026-aggagent` |

---

## Per-Paper Summaries

### venkatraman2025-rsa
- **Primary links:** [arXiv HTML](https://arxiv.org/html/2509.26626) · [PDF](https://arxiv.org/pdf/2509.26626) · [Reading note](../related-work/readings/venkatraman2025-rsa.md)
- **Contribution:** Population-based parallel+serial aggregation (`RSA`) plus aggregation-aware RL; shows cross-pollinating reasoning fragments beats both pure parallel MV and pure serial self-refinement on math, coding, and ARC-AGI-2.
- **Limits:** Loses to MV on multiple-choice SuperGPQA; scaling \(N\) too high without enough \(K\) or \(T\) slows mixing; standard RL checkpoints suffer train/test shift during aggregation.

### kim2026-pdr-rtv
- **Primary links:** [arXiv HTML](https://arxiv.org/html/2604.16529) · [PDF](https://arxiv.org/pdf/2604.16529) · [Reading note](../related-work/readings/kim2026-pdr-rtv.md)
- **Contribution:** Scales long-horizon coding agents via structured rollout summaries, pairwise tournament voting (`RTV`, beating \(G \in \{4,8,16\}\)), and fresh-container `PDR` refinement.
- **Limits:** Conditioning on bad summaries induces severe bimodal polarization (killing Pass@16 on tasks where all 4 selected summaries failed).

### lee2026-aggagent
- **Primary links:** [arXiv HTML](https://arxiv.org/html/2604.11753) · [PDF](https://arxiv.org/pdf/2604.11753) · [Reading note](../related-work/readings/lee2026-aggagent.md)
- **Contribution:** Replaces lossy trajectory summarization with an interactive tool environment over \(K\) parallel logs; upgrading only the aggregator model can surpass Pass@\(K\) (BrowseComp-Plus).
- **Limits:** Main remaining failure mode is **evidence interpretation** (57.7%–68.4% of Pass@8 misses), not retrieval (0%–11.1%); single-round final aggregation rather than iterative multi-round evolution.
