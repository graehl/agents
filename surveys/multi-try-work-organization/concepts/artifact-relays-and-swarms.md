# Artifact-Only Relays & Multi-Agent Topology Scaling

> **Grounding:** Grounded (fetch + full-text read of primary extracts). Covers `robinson2026-swarm-scaling-laws` and `kim2025-scaling-agent-systems`.

## Overview & Mechanism

When scaling test-time compute on hard problems, work can be organized into four primary topologies:

1. **Solos (continuous serial):** One agent running for a long horizon. Fails via **behavioral lock-in** and **tooling entrenchment** (building parameter-sweep scripts that trap even fresh agents if left in the workspace).
2. **Fleets (independent parallel / Best-of-\(N\)):** \(N\) isolated agents with zero communication. Avoids cross-run lock-in but cannot compound breakthroughs across tries.
3. **Relays (stateless serial handoffs):** Short-lived agents that inherit *only* the current best verified artifact (plus an aggressive target score), run until a reviewer LLM flags stagnation, and wipe all context and workspace tooling before handing off (`robinson2026-swarm-scaling-laws`).
4. **Swarms (communicating parallel):** Either **artifact-only relay swarms** (parallel relays sharing only the best artifact, zero direct chat) or **message-passing MAS** (Centralized hub-and-spoke, Decentralized peer-to-peer, Hybrid; `kim2025-scaling-agent-systems`).

The core empirical finding across both studies is that **communication must be minimal and structure-matched**: passing only verified artifacts beats both isolated fleets and chatty swarms, while message-passing MAS hurts whenever single-agent baseline capability already exceeds \(P_{\text{SA}}^* \approx 45\%\) or the task is strictly sequential.

---

## Graded Effectiveness Claims

| Claim | Grade | Baseline, Benchmark & Regime | Sources |
| :--- | :--- | :--- | :--- |
| **Artifact-only relays eliminate solo lock-in and tooling entrenchment** | `single-source` | Anthropic Take-Home Challenge (>$75k spend, Opus 5.5): across 1,027 solo transcripts, **0** major architectural breakthroughs occurred after the first $20 ($6,490 spent afterward). Wiping workspace tuning scripts lifted fresh-agent breakthroughs from **0% to 27.8%**. At $80, `nanoclimb` reached median **907.5 cycles** vs. **956** for Karpathy's `autoresearch`. | `robinson2026-swarm-scaling-laws` |
| **Artifact-only relay swarms outperform both vanilla chatty swarms and independent fleets** | `single-source` | Anthropic Take-Home Challenge: a **$400 4-agent `nanoclimb` relay swarm** beat a **$3,481 128-agent vanilla Claude Code swarm**; a 16-agent run hit **873** (top 25 of ~600 submitters). Swarms uniformly beat fleets across tested sizes/difficulties. Direct-chat vs. artifact-only and 4-relay swarm vs. serial relay past ~$350 (\(p=0.31\text{--}0.46\)) are directional / small-\(N\). | `robinson2026-swarm-scaling-laws` |
| **Even relays suffer plasticity decay from inheriting the best artifact** | `single-source` | Probability of discovering an unfound architectural idea drops **17%** (leg 1) \(\to\) **5.6%** (legs 4–6) \(\to\) **<1%** (legs 11–16) \(\to\) **0%** (after leg 25); premature convergence onto a polished lower-ceiling design was also observed. | `robinson2026-swarm-scaling-laws` |
| **Message-passing MAS yields near-zero mean gain over single agents and hurts above ~45% baseline** | `single-source` | \(N=260\) token-matched configs (6 agentic benchmarks, 5 topologies, 3 LLM families): mean MAS delta over SAS is **\(-0.3\%\)** (95% CI \([-58.7\%, +77.2\%]\)), swinging from **\(+80.8\%\)** (Centralized on parallel-decomposable Finance Agent) to **\(-70.0\%\)** (Independent on sequential PlanCraft). Diminishing/negative returns above \(P_{\text{SA}}^* \approx 45\%\) (\(p_{\text{Holm}}=0.018\); 94% match on SWE-bench/Terminal-Bench). | `kim2025-scaling-agent-systems` |
| **Coordination overhead scales super-linearly and message utility saturates early** | `single-source` | Reasoning turns scale as \(T = 2.72(n+0.5)^{1.724}\) (\(R^2=0.974\)), hitting a per-agent budget wall past 3–4 agents; overhead is **58%** (Independent), **263%** (Decentralized), **285%** (Centralized), **515%** (Hybrid). Success saturates at **\(c^* \approx 0.39\) msgs/turn** (\(S = 0.73 + 0.28\ln c\), \(R^2=0.68\)). Unverified Independent MAS amplifies trace errors **\(17.2\times\)** vs. **\(4.4\times\)** under Centralized gating. | `kim2025-scaling-agent-systems` |

---

## Per-Paper Summaries

### robinson2026-swarm-scaling-laws
- **Primary links:** [Original blog](https://www.paradigm.xyz/writing/swarm-scaling-laws) · [nanoclimb](https://github.com/paradigmxyz/nanoclimb) · [Reading note](../related-work/readings/robinson2026-swarm-scaling-laws.md)
- **Contribution:** Defines the Solo / Fleet / Swarm / Relay taxonomy, documents behavioral lock-in and tooling entrenchment in >$75k of Opus 5.5 runs, fits a two-term polishing+architecture scaling law (\(R^2=0.98\) log-cost across 59 median crossings), and releases `nanoclimb`.
- **Limits:** Single primary benchmark with a cheap scalar metric; small-\(N\) on swarm-vs-relay (\(p=0.31\text{--}0.46\)) and chat-vs-no-chat contrasts; workspace wiping fails on tasks with expensive setup or long time-to-first-valid-solution (e.g., long Lean proofs).

### kim2025-scaling-agent-systems
- **Primary links:** [arXiv HTML](https://arxiv.org/html/2512.08296) · [PDF](https://arxiv.org/pdf/2512.08296) · [Reading note](../related-work/readings/kim2025-scaling-agent-systems.md)
- **Contribution:** Token-matched scaling study across 260 configs (SAS, Independent, Centralized, Decentralized, Hybrid) deriving quantitative overhead, message-saturation, and error-amplification laws plus a predictive topology selector (**87%** held-out accuracy).
- **Limits:** Evaluates message-passing MAS topologies rather than evolutionary archives or stateless artifact relays; cross-task variance is huge (task decomposability dominates topology choice).
