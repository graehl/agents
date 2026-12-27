**Source:** *Agentic Aggregation for Parallel Scaling of Long-Horizon Agentic Tasks* — [PDF](https://arxiv.org/pdf/2604.11753) · [arXiv](https://arxiv.org/abs/2604.11753)

- 2026-12-27 (Contributing-model: 4-neon): Grounded read of `extract/lee2026-aggagent/html/2604.11753.md` for multi-try work organization survey.

---

## Layer 0 — Triage Card

- **Provenance:** Yoonsang Lee, Howard Yen, Xi Ye, Danqi Chen (Princeton Language and Intelligence, Princeton University), 2026, arXiv:2604.11753 (preprint; code: [princeton-pli/AggAgent](https://github.com/princeton-pli/AggAgent)).
- **Delta over baseline:** Proposes **AggAgent**, an aggregation agent that treats \(K\) completed parallel trajectories as an **in-memory interactive environment** rather than compressing them into lossy summaries (Summary Aggregation) or reading only final answers (Solution Aggregation). Equipped with 4 zero-external-API-cost tools (`get_solution`, `search_trajectory`, `get_segment`, `finish`), it performs coarse-to-fine cross-trajectory verification and synthesis within a single context window (`extract/lee2026-aggagent/html/2604.11753.md:9, 76-97`).
- **Strongest supported claim, regime & failure boundary:** Across 6 long-horizon benchmarks (4 agentic search: BrowseComp, BrowseComp-Plus, HLE, DeepSearchQA; 2 deep research: Healthbench-Hard, ResearchRubrics) and 3 model families (GLM-4.7-Flash 30B, Qwen3.5-122B-A10B, MiniMax-M2.5 229B) at \(K=8\), AggAgent beats every heuristic and LLM-based baseline in every single model \(\times\) benchmark cell: **+13.3 to +17.9 pp** over Pass@1, **+2.4 to +5.3 pp** average over the strongest baseline (SolAgg), and up to **+10.3 pp** on deep research tasks (`md:9, 929-935`, Table 2). Crucially, **Summary Aggregation underperforms Solution Aggregation on deep research** (losing detail/coherence) and incurs **41% cost overhead** at \(K=8\), whereas AggAgent adds only **5.7% cost overhead** (vs. 3.7% for SolAgg) and is Pareto-optimal in both cost and latency (`md:935-939`). With a stronger aggregator (MiniMax-M2.5 over GLM-4.7-Flash rollouts), AggAgent reaches **48.59%** avg (vs. 47.90% same-model) and **surpasses Pass@8 on BrowseComp-Plus** via cross-trajectory synthesis (`md:949-951, 6666`). *Failure boundaries:* (1) On MiniMax-M2.5 cases where Pass@8 succeeds but AggAgent fails, **57.7–68.4%** are **evidence interpretation failures** (retrieving the right segment but misreading/ignoring it), while retrieval failure is only 0–11.1% (`md:1358-1375`, Table 8); (2) Synthesis beats best-trajectory selection heavily on open-ended deep research, whereas selection is competitive on single-answer agentic search (`md:959-961`); (3) Evaluated only on single-round parallel aggregation (no multi-round iterative refinement of rollouts, though Appendix D.2 shows complementarity with within-rollout context management, `md:1284-1356`).
- **Adopt-when trigger:** Parallel long-horizon tool-using rollouts (tens of thousands of tokens each, multi-answer or rubric-scored open-ended outputs) where summarizing every trajectory is too expensive/lossy, heuristics (MV/confidence) fail or don't apply, and full-fidelity on-demand inspection of raw tool observations is needed.

---

## Layer 1 — Operational Spec

### 1. Architecture & Tool Interface (`extract/lee2026-aggagent/html/2604.11753.md:76-97, 1105-1107`)
- **Initial context:** Problem \(q\) + lightweight metadata per trajectory \(T_i\) (step count, total token count, tool usage stats). Raw trajectories (12K–72K tokens each, 7–71 turns, Table 5 `md:1195-1224`) stay out of context in memory.
- **Tools (in-memory, zero external API cost/latency):**
  - `get_solution(traj_id)`: returns final answer(s) of one or all \(K\) trajectories (called ~1\(\times\)/query).
  - `search_trajectory(traj_id, query, role, k)`: keyword search within a single trajectory, ranked by ROUGE-L (dominates tool calls, `md:1001-1003`).
  - `get_segment(traj_id, start_step, end_step)`: reads raw thinking + tool observations for a contiguous step range (used selectively when keyword search is insufficient).
  - `finish()`: submits synthesized final answer + aggregation rationale.
- **Cost bound:** Bounded by a single 128K context window independent of \(K\), unlike SummAgg which requires \(K\) full-context summarization calls + 1 synthesis call (`md:95-97, 1125-1135`).

### 2. Main Quantitative Results at \(K=8\) (`md:125-935`, Table 2)
Average score across all 6 benchmarks (and 2 deep research benchmarks, Healthbench-Hard / ResearchRubrics):

| Model | Pass@1 | MV | WMV | BoN | FewTool | SolAgg | SummAgg | **AggAgent** |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| GLM-4.7-Flash (30B) | 30.01 | 32.84 | 37.61 | 38.99 | 34.65 | 42.58 | 41.21 | **47.90** |
| Qwen3.5-122B-A10B | 40.15 | 43.42 | 46.19 | 49.82 | 45.84 | 52.78 | 51.69 | **55.83** |
| MiniMax-M2.5 (229B) | 44.02 | 47.83 | 50.58 | 52.75 | 48.04 | 54.90 | 53.88 | **57.31** |

- **Deep research standout (`md:500-927`):** On Healthbench-Hard / ResearchRubrics with GLM-4.7-Flash: Pass@1 **8.67 / 37.47**, SolAgg **15.72 / 36.84**, SummAgg **7.35 / 31.72** (worse than Pass@1!), AggAgent **27.99 / 45.31** (+10.3 pp average over SolAgg).
- **Overhead (`md:937-939`):** At \(K=8\), aggregation cost overhead over the 8 rollouts is **5.7%** for AggAgent, **3.7%** for SolAgg, and **41%** for SummAgg; AggAgent's overhead does not scale linearly with \(K\) because consensus across more rollouts reduces verification work.

### 3. Key Ablations & Comparisons (`md:949-1003, 1256-1356`)
- **Adaptive agentic retrieval vs. one-shot Trajectory-RAG (`md:1262-1282`, Table 6):** Non-agentic Trajectory-RAG (indexing trajectory chunks, filling context with top retrieved chunks + final solutions) improves over SolAgg/SummAgg on GLM and MiniMax, but AggAgent beats all 3 RAG backends (ROUGE-L, BM25, Qwen3-Emb) across all 3 models: GLM **47.90** vs. best RAG **44.45**; Qwen3.5 **55.83** vs. **52.07**; MiniMax **57.31** vs. **56.32**.
- **Synthesis vs. best-trajectory selection (`md:959-961`, Fig. 5):** Synthesizing a new answer outperforms selecting a single winning trajectory overall, with a large gap on deep research (where rubric-satisfying facts are distributed across rollouts).
- **Stronger aggregator / asymmetric allocation (`md:949-951, 6666`, Table 15):** Upgrading the aggregator from GLM-4.7-Flash to MiniMax-M2.5 on GLM rollouts (\(K=8\)) raises SolAgg \(42.58 \to 45.02\), SummAgg \(41.21 \to 45.27\), and AggAgent \(47.90 \to 48.59\) (surpassing Pass@8 on BrowseComp-Plus).
- **Retrieval backend & thinking traces (`md:963-999`, Table 3):** ROUGE-L, BM25, and Qwen3-Embedding-8B perform similarly (within ~0.6–2.5 pts; exact string/fact lookup matters more than dense semantics). Hiding internal thinking traces causes only a small drop: GLM \(-2.77\) (45.13), Qwen3.5 \(-1.25\) (54.58), MiniMax \(-0.03\) (57.28)—all still beating every baseline, proving gains come mainly from verifiable tool observations.
- **Confidence calibration (`md:1256-1258`):** Self-reported confidence is calibrated on BrowseComp/BrowseComp-Plus, weakly calibrated on HLE/DeepSearchQA, and uncorrelated with quality (\(r \approx 0\)) on Healthbench-Hard and ResearchRubrics, explaining why BoN/WMV stall or degrade with \(K\).
- **Combining sequential + parallel scaling (`md:1284-1356`, Table 7):** Adding discard-all context management (at 80% window) to Qwen3.5-122B on BrowseComp lifts Pass@1 from **40.25 \(\to\) 46.50**, and AggAgent at \(K=8\) lifts it further to **68.00%** (vs. 66.67% SummAgg, 65.33% SolAgg, 62.67% BoN, 70.67% Pass@8).

### 4. Limitations (`md:105, 119-121, 1015, 1191, 1358-1375`)
- **Evidence interpretation bottleneck:** 57.7–68.4% of annotated Pass@8-to-AggAgent misses on BrowseComp/HLE/DeepSearchQA occur *after* the right segment is retrieved (`md:1360-1375`, Table 8).
- **No multi-round refinement or RL-trained aggregator:** Off-the-shelf models only; does not feed aggregated state back into a second wave of tool-using rollouts (`md:1015`).
- **Sampled eval & LLM-as-a-judge:** Evaluated on 100–155 sampled instances per benchmark (due to rollout cost) with GPT-4.1 / Qwen3.5-397B judges and at most 3 bootstrap combinations for LLM aggregators (`md:105, 119, 1191`).
