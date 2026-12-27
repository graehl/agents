# Free-Form Chat, Multi-Agent Debate & MAS Failure Modes

> **Grounding:** Grounded (fetch + full-text read of `wynn2025-talk-isnt-cheap` and `cemri2025-mast`; abstract-depth read of `zhang2025-stop-overvaluing-mad`).

## Overview & Mechanism

A pervasive prior in multi-agent design is that letting agents **converse, critique, and debate** in natural language should outperform isolated parallel tries. Controlled 2025–2026 evaluations largely **falsify** that assumption for unverified, free-form chat:

1. **Sycophancy & conformity collapse (`wynn2025-talk-isnt-cheap`):** When agents read peer messages without an objective verifier, `correct -> incorrect` flips outnumber `incorrect -> correct` flips, intensify with more rounds, peak when a correct agent is isolated (0 agreeing peers), and are *not* fixed by explicit correctness-payoff prompting.
2. **Homogeneous clone stagnation (`zhang2025-stop-overvaluing-mad`):** Debating clones of the same model acts as an expensive, correlated form of Self-Consistency and frequently loses to simpler single-agent CoT / Self-Consistency baselines; model heterogeneity is required to break echo-chamber correlation.
3. **Structural orchestration & verification failures (`cemri2025-mast`):** Across 1,642 annotated traces from 7 open-source MAS frameworks, task failure rates run **41.0%–86.7%**, split across System Design (44.2%), Inter-Agent Misalignment (32.3%), and Task Verification (23.5%), with prompt/topology patches hitting a low ceiling.

Together with `robinson2026-swarm-scaling-laws` (artifact-only beat direct chat) and `kim2025-scaling-agent-systems` (super-linear coordination cost, message saturation at 0.39 msgs/turn), this establishes a strong negative result: **unverified free-form chat is usually a negative-ROI spend compared to independent sampling or fitness-gated artifact handoffs.**

---

## Graded Effectiveness Claims

| Claim | Grade | Baseline, Benchmark & Regime | Sources |
| :--- | :--- | :--- | :--- |
| **Multi-Agent Debate degrades accuracy vs. zero-debate majority voting in most configs** | `single-source` | 30 `(3-agent config, benchmark)` cells across CSQA, MMLU, GSM8K (GPT-4o-mini, LLaMA-3.1-8B, Mistral-7B; 100 samples \(\times\) 5 seeds, \(T=2\) rounds): debate **hurt** vs. `w/o Debate` MV in **21/30** cells — **10/10** on CSQA (up to **\(-8.0\) pp**) and **7/10** on MMLU (up to **\(-12.0\) pp**) — at \(\ge 3\times\) turns. Even strong-majority groups dropped (`2x` GPT-4o-mini + `1x` Mistral: \(-2.2 / -2.0 / -0.4\) pp). | `wynn2025-talk-isnt-cheap` |
| **Homogeneous MAD fails to beat CoT / Self-Consistency; model heterogeneity is needed** | `single-source` *(abstract-depth)* | 5 representative MAD methods \(\times\) 9 benchmarks \(\times\) 4 foundation models: homogeneous MAD frequently fails to beat single-agent CoT/Self-Consistency despite higher compute; model heterogeneity consistently improves MAD. | `zhang2025-stop-overvaluing-mad` |
| **Open-source chat-based MAS frameworks fail 41%–87% of tasks due to design, misalignment, and weak verification** | `single-source` | 1,642 traces across 7 frameworks / 4 model families (MAST taxonomy, human IAA \(\kappa=0.88\)): failure rates span **41.0%** (AG2) to **86.7%** (AppWorld) on >15k-line traces. Breakdown: **FC1 System Design 44.2%** (step repetition 15.7%, termination blindness 12.4%), **FC2 Inter-Agent Misalignment 32.3%** (reasoning–action mismatch 13.2%), **FC3 Verification 23.5%**. Prompt + topology fixes on ChatDev lift success only **25.0% \(\to\) 40.6%** (59.4% failure remains). | `cemri2025-mast` |

---

## Per-Paper Summaries

### wynn2025-talk-isnt-cheap
- **Primary links:** [PDF](https://arxiv.org/pdf/2509.05396) · [arXiv](https://arxiv.org/abs/2509.05396) · [Reading note](../related-work/readings/wynn2025-talk-isnt-cheap.md)
- **Contribution:** Controlled 3-agent debate study isolating sycophantic `correct -> incorrect` flips across homogeneous and heterogeneous groups, showing isolated correct agents cave ~17–31% of the time and explicit payoff prompts fail to prevent conformity.
- **Limits:** Evaluated on 7B–8B + GPT-4o-mini models and short QA/math benchmarks (CSQA, MMLU, GSM8K) without external tool/code verification.

### zhang2025-stop-overvaluing-mad
- **Primary links:** [PDF](https://arxiv.org/pdf/2502.08788) · [arXiv](https://arxiv.org/abs/2502.08788) · [Reading note](../related-work/readings/zhang2025-stop-overvaluing-mad.md)
- **Contribution:** Large-scale critique of 5 MAD methods across 9 benchmarks showing homogeneous debate fails to beat Self-Consistency and advocating model heterogeneity.
- **Limits:** Read at abstract depth only (arXiv HTML omitted body text).

### cemri2025-mast
- **Primary links:** [arXiv HTML](https://arxiv.org/html/2503.13657) · [PDF](https://arxiv.org/pdf/2503.13657) · [Reading note](../related-work/readings/cemri2025-mast.md)
- **Contribution:** Introduces the 14-mode **MAST** failure taxonomy over 1,642 traces (6 frameworks) and demonstrates that surface prompt/topology tweaks leave 59%+ failure rates intact; MetaGPT's rigid SOPs cut FC1/FC2 by 60–68% vs. ChatDev but increase FC3 verification failures \(1.56\times\).
- **Limits:** Evaluates general-purpose open-source MAS frameworks rather than minimal artifact-relay or evolutionary-archive harnesses.
