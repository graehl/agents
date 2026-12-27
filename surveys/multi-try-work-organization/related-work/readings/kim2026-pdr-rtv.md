**Source:** *Scaling Test-Time Compute for Agentic Coding* — [PDF](https://arxiv.org/pdf/2604.16529) · [arXiv](https://arxiv.org/abs/2604.16529)

- 2026-12-27 (Contributing-model: 4-neon): Grounded read of `extract/kim2026-pdr-rtv/html/2604.16529.md` for multi-try work organization survey.

---

## Layer 0 — Triage Card

- **Provenance:** Joongwon (Daniel) Kim, Winnie Yang, Kelvin Niu, Hongming Zhang, Yun Zhu, Eryk Helenowski, Ruan Silva, Zhengxing Chen, Srini Iyer, Manzil Zaheer, Daniel Fried, Hannaneh Hajishirzi, Sanjeev Arora, Gabriel Synnaeve, Ruslan Salakhutdinov, Anirudh Goyal (Meta Superintelligence Labs, University of Washington, NYU, Google DeepMind, CMU, Princeton), 2026, arXiv:2604.16529 (preprint; extract date: August 24, 2026).
- **Delta over baseline:** Frames long-horizon agentic test-time scaling as a **representation, selection, and reuse** problem. Converts each raw multi-turn bash rollout into a compact **structured summary** (hypotheses, decisions, progress, failure modes) and combines two operators: **Recursive Tournament Voting (RTV)** for parallel selection via repeated small-group (\(G=2, V=8\)) summary comparisons, and **agentic Parallel-Distill-Refine (PDR)** for sequential reuse by launching fresh-container rollouts conditioned on the top-\(K\) RTV-selected summaries (`extract/kim2026-pdr-rtv/html/2604.16529.md:7-15, 82-214`).
- **Strongest supported claim, regime & failure boundary:** Across 5 frontier models (Claude-4.5-Opus, Gemini-3.1-Pro, Claude-4.5-Sonnet, Gemini-3-Flash, GPT-5-0825) on SWE-Bench Verified (mini-SWE-agent) and Terminal-Bench v2.0 (Terminus 1, 88/89 tasks) with \(N=16, T=2, K=4, G=2, V=8\), **PDR+RTV** raises Pass@1 by **+4.35 to +8.39 pp** on SWE-Bench Verified (e.g., Claude-4.5-Opus **70.94% \(\to\) 77.60%**, Gemini-3.1-Pro **72.25% \(\to\) 76.60%**) and **+7.32 to +16.20 pp** on Terminal-Bench v2.0 (Claude-4.5-Opus **46.95% \(\to\) 59.09%**, Gemini-3.1-Pro **52.49% \(\to\) 64.77%**, Claude-4.5-Sonnet **40.62% \(\to\) 56.82%**), while cutting iteration-1 rollout steps roughly in **half** (e.g., Opus 41.23 \(\to\) 14.31 steps on SWE-Bench) (`md:521-622`). Structured summaries beat raw trajectories for parallel selection, and select-\(K\) beats random-\(K\) and single-rollout refinement (`md:229-340`). *Failure boundaries:* (1) Iteration-1 quality is tightly gated by refinement-context quality—when 0/4 selected summaries pass, iteration-1 Pass@1 collapses to **0.0–3.8%** (`md:690-700`); (2) RTV filtering shrinks Pass@16 from Iter 0 to Iter 1 (e.g., Opus 85.40% \(\to\) 81.20% on SWE-Bench) and increases 0/16-pass tasks (Opus 73 \(\to\) 94 out of 500), creating a sharper bimodal distribution (`md:702, 959-1035`); (3) Self-judge pairwise accuracy is modest on SWE-Bench (**48.3–67.0%**) vs. Terminal-Bench (**75.8–82.3%**), limiting final-stage lift when diffs/hidden tests are subtle (`md:884-898`).
- **Adopt-when trigger:** Long-horizon container/terminal coding tasks with no test-time ground-truth oracle where raw rollouts are too verbose to compare directly, parallel container execution is available, and fresh-container replay from distilled findings is cheap enough to run 2 iterations. Avoid relying solely on textual summaries when prerequisite workspace state is expensive to rebuild from scratch (`md:908`).

---

## Layer 1 — Operational Spec

### 1. Unified Pipeline: Select \(\to\) Reuse \(\to\) Select (`extract/kim2026-pdr-rtv/html/2604.16529.md:82-214`)
1. **Iteration 0 (Parallel Exploration):** Execute \(N=16\) independent rollouts \(\mathcal{P}_0 = \{\mathcal{R}_1, \dots, \mathcal{R}_N\}\) in separate containers; summarize each rollout via the same LLM into a structured summary \(S_i = \Pi_{\mathrm{LM}}[\mathcal{P}_{\mathrm{sum}}(\mathcal{R}_i)]\) (`md:86-94, 206`).
2. **Select-\(K\) (RTV Narrowing):** Run Recursive Tournament Voting over \(\{S_i\}\) in groups of size \(G=2\), taking \(V=8\) majority comparison votes per group (`md:117-146, 223`), stopping when \(K=4\) summaries remain (`md:208`).
3. **Iteration 1 (Sequential Reuse via Agentic PDR):** Concatenate the \(K=4\) selected summaries as refinement context \(\mathcal{C}_i^{(1)}\) and launch \(N=16\) new rollouts in **freshly initialized environments** (`md:148-200, 210`).
4. **Final RTV:** Summarize Iteration-1 rollouts and run RTV down to 1 final candidate (`md:212`).

### 2. Representation & Aggregation Ablations (`md:229-519`)
- **Structured summaries vs. raw trajectories (`md:229-247`, Fig. 4):** Across Gemini-3-Flash and Claude-4.5-Sonnet on both benchmarks, structured summaries consistently outperform full rollout traces in RTV, with the largest advantage in the final tournament round (Round 4) where remaining candidates are hard to distinguish (`md:247`).
- **Group size \(G\) & vote count \(V\) (`md:249-263`, Fig. 5):** On Gemini-3-Flash, pairwise recursive tournaments (\(G=2\), 4 rounds) outperform flatter comparisons (\(G \in \{4, 8, 16\}\)); scaling votes \(V \in \{1, 2, 4, 8, 16\}\) improves accuracy with diminishing returns around \(V=8\).
- **Standalone RTV (`md:265-267`, Fig. 6):** At \(N=16, G=2, V=8\) without Iteration 1, RTV alone lifts Pass@1 by **5–6 pp** on SWE-Bench Verified and **8–12 pp** on Terminal-Bench v2.0 (e.g., Claude-4.5-Sonnet \(67.4\% \to 73.6\%\) and \(40.6\% \to 54.6\%\)).
- **Refinement context ablation on 100 SWE-Bench tasks (`md:269-340`, Table 1, \(N=16, K=4\)):**
  - *Single-rollout* (each rollout refines its own summary): Sonnet **69.87% \(\to\) 70.87%** (+1.00); Gemini-3.1-Pro **72.69% \(\to\) 73.75%** (+1.06).
  - *Random-\(K\)* (vanilla PDR): Sonnet **69.87% \(\to\) 75.06%** (+5.19); Gemini-3.1-Pro **72.69% \(\to\) 76.94%** (+4.25). Tasks with 16/16 passes rise from 40/100 (single-rollout) to 51/100 (random-\(K\)) for Sonnet (`md:340`).
  - *Select-\(K\)* (RTV-selected): Sonnet **69.87% \(\to\) 78.06%** (+8.19); Gemini-3.1-Pro **72.69% \(\to\) 79.25%** (+6.56). Select-\(K\) increases 4/4-passing contexts from 52.8 \(\to\) 62 tasks (Sonnet) and 58.5 \(\to\) 71 tasks (Gemini-3.1-Pro) (`md:519`).

### 3. Main Results & Search Efficiency (`md:521-622`, Tables 3–4)
Full PDR+RTV (\(N=16, T=2, K=4, G=2, V=8\)) average Pass@1 (%) across stages:

| Model | SWE Iter 0 | SWE Sel-\(K\) | SWE Iter 1 | SWE Final | TB2 Iter 0 | TB2 Sel-\(K\) | TB2 Iter 1 | TB2 Final |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Claude-4.5-Opus | 70.94 | 75.00 | 76.04 | **77.60** | 46.95 | 54.26 | 52.49 | 59.09 |
| Gemini-3.1-Pro | 72.25 | 75.30 | 76.16 | 76.60 | 52.49 | 59.66 | 56.89 | **64.77** |
| Claude-4.5-Sonnet | 67.41 | 72.60 | 74.01 | 75.60 | 40.62 | 50.85 | 50.00 | 56.82 |
| Gemini-3-Flash | 70.79 | 73.55 | 74.28 | 76.00 | 37.93 | 45.45 | 43.68 | 48.86 |
| GPT-5 (0825) | 61.41 | 65.25 | 67.73 | 69.80 | 31.32 | 35.23 | 35.30 | 38.64 |

- **Step reduction (`md:529-531, 622`, Table 4):** Conditioning on distilled summaries cuts average rollout steps by \(\sim 50\%\) across all models and benchmarks: Claude-4.5-Opus **41.23 \(\to\) 14.31** (SWE-Bench) and **24.43 \(\to\) 12.14** (TB2); Gemini-3.1-Pro **35.56 \(\to\) 17.95** (SWE-Bench) and **21.57 \(\to\) 10.95** (TB2).
- **New solution discovery beyond Iter-0 Pass@16 (`md:1109-1170`, Tables 9–12):** Even when all 16 Iter-0 rollouts fail, PDR+RTV discovers passing Iter-1 solutions on **5** SWE-Bench tasks and **13** Terminal-Bench v2.0 tasks across models (including Gemini-3.1-Pro solving `large-scale-text-editing`, which 0/5 models solved in Iter 0).

### 4. Dynamics & Limitations (`md:690-704, 739-908, 947-1079`)
- **Context-quality sensitivity (`md:690-700`, Table 5):** Iter-1 Pass@1 scales monotonically with the number of passing rollouts in the \(K=4\) context—for Opus on SWE-Bench: **0.1%** (0/4 passing), **33.4%** (1/4), **55.5%** (2/4), **85.4%** (3/4), **99.2%** (4/4).
- **Bimodal polarization & Pass@16 drop (`md:702, 761, 959-1035`):** On SWE-Bench, Opus increases 16/16-pass tasks from 209 \(\to\) 350 (+141) but also increases 0/16-pass tasks from 73 \(\to\) 94 (+21), reducing Iter-1 Pass@16 from 85.40% \(\to\) 81.20% (and mixed tasks from 218 \(\to\) 56).
- **Judge bottleneck (`md:884-898`, Table 6):** Pairwise self-judge accuracy on mixed pairs is higher on Terminal-Bench (75.8–82.3%) than SWE-Bench (48.3–67.0%) because terminal command outputs are easier to verify from summaries than subtle code diffs. Gemini-3.1-Pro also suffered API/infrastructure failures during final RTV, limiting its SWE-Bench Iter-1 \(\to\) Final lift to +0.44 pp (`md:898`).
- **Ephemeral workspaces (`md:908`):** Reuses textual summaries only, discarding persistent artifacts (partial patches, derived tests, debugging scripts) across iterations.
- **No compute-matched single-iteration baseline:** Main Table 3 compares Iter 0 (\(N=16\)) to \(T=2, N=16\) (32 total rollouts + summarization + RTV calls) without a \(N=32\) Iter-0-only RTV control (`md:223, 521-527`).
