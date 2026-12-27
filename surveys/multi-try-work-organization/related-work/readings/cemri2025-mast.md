**Source:** *Why Do Multi-Agent LLM Systems Fail?* — [PDF](https://arxiv.org/pdf/2503.13657) · [arXiv](https://arxiv.org/abs/2503.13657)

- 2026-12-27 (Contributing-model: 4-neon): Grounded read of `extract/cemri2025-mast/html/2503.13657.md` (with Figures 1 & 5 SVG labels verified) for multi-try work organization survey.

---

## Layer 0 — Triage Card

- **Provenance:** Mert Cemri\(^*\), Melissa Z. Pan\(^*\), Shuyi Yang\(^*\), Lakshya A Agrawal\(^*\), Bhavya Chopra, Rishabh Tiwari, Kurt Keutzer, Aditya Parameswaran, Dan Klein, Kannan Ramchandran, Matei Zaharia, Joseph E. Gonzalez, Ion Stoica (UC Berkeley; Intesa Sanpaolo), arXiv:2503.13657 (v3, 2025; `extract/cemri2025-mast/html/2503.13657.md:1-13`).
- **Delta over baseline:** Introduces **MAST** (Multi-Agent System Failure Taxonomy: 14 failure modes in 3 categories, derived via Grounded Theory from 150+ traces averaging >15,000 lines each, human IAA \(\kappa = 0.88\)) and **MAST-Data** (1,642 annotated traces across 7 open-source MAS frameworks and 4 model families, scaled via an OpenAI o1 few-shot LLM-as-a-Judge achieving \(\kappa = 0.77\) in-domain and \(\kappa = 0.79\) out-of-domain; `md:9, 28, 114-133`).
- **Strongest supported claim, regime & failure boundary:** Popular open-source multi-agent frameworks exhibit **41.0% to 86.7% task failure rates** (`md:24`, Fig. 5) despite offering minimal gains over single-agent frameworks or best-of-\(N\) sampling (`md:24`). Nearly **one-third (32.3%)** of all observed failures are pure inter-agent misalignment (FC2), **44.2%** are system/specification/looping design failures (FC1), and **23.5%** are missing/superficial/wrong verification (FC3; Fig. 1, `md:149-169`). Tactical prompt and topology fixes yield only modest gains (ChatDev on ProgramDev-v0: \(25.0\% \to 34.4\%\) with prompts, \(\to 40.6\%\) with a cyclic CTO-review topology, still 59.4% failure; AG2 on GSM-Plus with GPT-4: 3-role topology gain \(84.75\% \to 85.50\%\) is non-significant, \(p = 0.4\); `md:518-571`, Table 5). *Failure boundary:* descriptive/diagnostic taxonomy rather than a controlled MAS vs. single-agent/best-of-\(N\) head-to-head; cross-MAS failure rates in Fig. 5 are on *different* benchmarks and not directly comparable; LLM-as-a-Judge exhibits moderate inter-mode conflation (max pairwise correlation \(0.63\); `md:454`) and costs \(\$1.8\)/trace on average (`md:877`).
- **Adopt-when trigger:** Use MAST as a **diagnostic checklist and architectural warning** when deciding whether to introduce multi-agent chat/role hierarchies vs. single-agent loops or fitness-gated parallel trials: if a task cannot be backed by programmatic/external verification and crisp handoff state, multi-agent role-play adds 32%+ coordination failure overhead and 44%+ orchestration/looping debt.

---

## Layer 1 — Operational Spec

### 1. Empirical Failure Rates Across SOTA Open-Source MAS (`extract/cemri2025-mast/html/2503.13657.md:24-62, 343-392`)
Baseline motivation: authors note MAS gains are often minimal vs. single-agent systems (Agentless, Xia et al. 2024) or simple best-of-\(N\) sampling (Kapoor et al. 2024; `md:24`). Empirical failure rates across 6 frameworks in Fig. 5 (each on its respective benchmark, GPT-4o / Claude-3.7-Sonnet; `md:349`, SVG verified):
- **AG2 (MathChat, GSM-Plus):** 41.0% failure (59.0% success).
- **MetaGPT (ProgramDev):** 60.0% failure (40.0% success).
- **Magentic-One (GAIA):** 62.0% failure (38.0% success).
- **ChatDev (ProgramDev):** 66.7% failure (33.3% success).
- **HyperAgent (SWE-Bench Lite, Claude-3.7-Sonnet):** 74.7% failure (25.3% success).
- **AppWorld (Test-C, star topology):** 86.7% failure (13.3% success).
- Closed-source **Manus** (evaluated on ProgramDev without internal traces): 40% failure (60% success; `md:392`).

### 2. MAST Taxonomy & Prevalence Across 1,642 Traces (Fig. 1, `md:135-171, 300-341`)
Inter-category correlations are low (\(0.17\text{--}0.32\)), confirming distinct root-cause clusters (`md:452`):

- **FC1 — System Design Issues (44.2% of failures):**
  - `FM-1.1` Disobey task specification: **11.8%**
  - `FM-1.2` Disobey role specification: **1.50%**
  - `FM-1.3` Step repetition (redundant loops/re-execution): **15.7%** (single largest failure mode overall)
  - `FM-1.4` Loss of conversation history (context truncation/reversion): **2.80%**
  - `FM-1.5` Unaware of termination conditions (unnecessary continuation): **12.4%** (fatal: 0% in ChatDev/MetaGPT successful runs vs. 10.0–11.1% in failed runs, Table 7, `md:752-855`)
- **FC2 — Inter-Agent Misalignment (32.3% of failures):**
  - `FM-2.1` Conversation reset: **2.20%**
  - `FM-2.2` Fail to ask for clarification (proceeding on wrong assumptions): **6.80%**
  - `FM-2.3` Task derailment: **7.40%**
  - `FM-2.4` Information withholding: **0.85%** (0.80% in Fig. 1; fatal: 0% in successful runs vs. 5.0–5.6% in failed runs, Table 7)
  - `FM-2.5` Ignored other agent's input: **1.90%**
  - `FM-2.6` Reasoning-action mismatch: **13.2%** (second largest mode overall)
  - *Root cause noted by authors (`md:161`):* *"collapse of 'theory of mind'"*—even within the same framework using natural language, agents fail to model peers' informational needs, so wire-format protocols (MCP/A2A) alone do not fix FC2.
- **FC3 — Task Verification (23.5% of failures):**
  - `FM-3.1` Premature termination: **6.20%**
  - `FM-3.2` No or incomplete verification: **8.20%**
  - `FM-3.3` Incorrect verification: **9.10%**
  - *Critical observation (`md:169-171`):* Prompted verifier agents routinely perform only superficial checks (e.g., checking syntax/compilation or leftover `TODO`s while missing runtime chess rules). Moreover, FM-3.2 and FM-3.3 occur frequently even in *successful* runs (10–20% in Table 7, `md:754`), showing that passable outputs often slip through broken verification.

### 3. Architecture, Model, & Intervention Findings (`md:183-199, 466-596, 861-873`)
- **Architecture trade-offs (ProgramDev-v2, GPT-4o, `md:187, 482`):** MetaGPT (assembly-line SOPs) cuts FC1 and FC2 failures by **60–68%** vs. ChatDev (hierarchical chat), but suffers **\(1.56\times\)** more FC3 verification failures because it lacks ChatDev's explicit review/test phases.
- **Model scaling & open-source gap (`md:187, 480, 587-596`):** In MetaGPT, GPT-4o has **39% fewer FC1 failures** than Claude-3.7-Sonnet, yet *both* still suffer high FC3 verification failures. Open-source models (`Qwen2.5-Coder-32B-Instruct`, `CodeLlama-7b-Instruct-hf`, 400 traces, Table 6) show markedly higher failure frequencies—e.g., `FM-1.3` step repetition occurs in 96–99/100 traces for ChatDev/CodeLlama and 96/100 for ChatDev/Qwen.
- **Harder benchmarks amplify all 3 categories (AG2 + GPT-4o, Table 8, `md:863-873`):** Normalized failure rates per trace rise from GSM (`0.53` FC1 / `1.33` FC2 / `0.37` FC3) to MMLU (`1.06 / 1.01 / 0.60`) to OlympiadBench (`1.19 / 1.21 / 0.67`).
- **Tactical interventions hit a low ceiling (Appendix H, Table 5, `md:518-571`):**
  - **ChatDev on ProgramDev-v0 (32 tasks):** Baseline **25.0%** \(\to\) improved role/verifier prompts **34.4%** (\(+9.4\) pp) \(\to\) cyclic topology requiring CTO review sign-off **40.6%** (\(+15.6\) pp). On HumanEval: \(89.6\% \to 90.3\% \to 91.5\%\).
  - **AG2 MathChat on GSM-Plus (200 problems, 6 reps):**
    - GPT-4: Baseline \(84.75 \pm 1.94\%\) \(\to\) structured prompt w/ verification \(89.75 \pm 1.44\%\) \(\to\) 3-role topology (Solver + Coder + Verifier) \(85.50 \pm 1.18\%\) (Wilcoxon \(p = 0.4\), non-significant).
    - GPT-4o: Baseline \(84.25 \pm 1.86\%\) \(\to\) improved prompt \(89.00 \pm 1.38\%\) \(\to\) 3-role topology \(88.83 \pm 1.51\%\) (\(p = 0.03\)).
  - *Takeaway:* Topology fixes outperform prompt tweaks on MAST error counts (`md:575`), yet even after both interventions ChatDev still fails ~60% of straightforward coding tasks—structural redesign (external/programmatic verification, standardized state/protocols, confidence gating) is required (`md:193-199, 492-512`).

### 4. Relevance to Multi-Try Work Organization & Limitations
- **Why free-form multi-agent chat wastes spend:** Multi-agent chat traces average **>15,000 lines** (`md:28`), with **15.7%** step repetition, **12.4%** termination blindness, and **32.3%** inter-agent misalignment—overhead that does not exist in independent parallel sampling or stateless fitness-gated artifact handoffs. Without strong external verification (testing/symbolic checks), adding more conversational roles merely shifts failures from FC1/FC2 into FC3 or vice versa.
- **Limitations (`md:28, 349, 454, 877`):** (1) No direct controlled comparison against single-agent or best-of-\(N\) at matched token budget (cited only from prior work); (2) cross-framework failure rates in Fig. 5 span different benchmarks and models; (3) ProgramDev tasks (Tic-Tac-Toe, Chess, Sudoku) are intentionally simple (`md:446`); (4) LLM-as-a-Judge relies on OpenAI o1 (0.77 recall, 0.833 precision, 0.80 F1, \(\$1.8\)/trace avg; Table 2 & Table 9) and can conflate modes with similar surface symptoms (max pairwise \(r = 0.63\)); (5) only 21 traces in `MAST-Data-human` have triple human annotation (`md:26`).
