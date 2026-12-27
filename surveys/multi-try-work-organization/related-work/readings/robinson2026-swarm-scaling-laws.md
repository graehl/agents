**Source:** *Swarm Scaling Laws* — [original page](https://www.paradigm.xyz/writing/swarm-scaling-laws)

- 2026-12-27 (Contributing-model: 4-neon): Grounded full-text read of `extract/robinson2026-swarm-scaling-laws/writing/swarm-scaling-laws.md` for the `multi-try-work-organization` field survey (seed source).

---

## Layer 0 — Triage Card

- **Provenance:** Dan Robinson & Josu San Martin, Paradigm, Dec 18, 2026 ([blog](https://www.paradigm.xyz/writing/swarm-scaling-laws), [nanoclimb](https://github.com/paradigmxyz/nanoclimb), [transcripts](https://github.com/paradigmxyz/nanoclimb/releases/tag/experimental-runs-v1)).
- **Delta over baseline:** Introduces **relays** (short-lived stateless agents that inherit *only* the current best artifact, wiping all context and workspace tooling when a reviewer LLM judges them stuck) and **swarms of relays** (parallel relays sharing only the best solution, zero direct inter-agent chat), backed by >$75,000 of experiments (up to 128 agents, primarily Opus 5.5 on the Anthropic Take-Home Challenge).
- **Evidence ceiling & failure boundary:** Strongest result is eliminating single-agent **lock-in**: across 1,027 continuous transcripts, solo agents produced **0 major architectural breakthroughs** after the first $20 ($6,490 spent afterward); wiping workspace tooling raised structural breakthroughs from **0% to 27.8%**. A $400 4-agent `nanoclimb` relay swarm beat a $3,481 128-agent vanilla Claude Code swarm; at $80, `nanoclimb` reached median **907.5 cycles** vs. **956** for Karpathy's `autoresearch`; a 16-agent run hit **873** (top 25 of ~600 human submitters). *Caveats:* single primary benchmark (Anthropic Take-Home Challenge, cheap objective scalar metric), small sample sizes on key contrasts (swarms-of-relays vs. serial relays \(p = 0.31\text{--}0.46\), not statistically significant; no-direct-chat vs. direct-chat also small-\(N\) / non-significant).
- **Adopt-when trigger:** Objective, cheaply computable scalar metric with bumpy landscape / local optima (e.g., kernel optimization, algorithm engineering). Do **not** use for tasks with huge setup cost or very long time-to-first-valid-solution (e.g., long Lean proofs), where wiping the workspace destroys prerequisite work.

---

## Layer 1 — Operational Spec

### 1. Taxonomy & Mechanisms (`writing/swarm-scaling-laws.md:13-22, 65-95`)
- **Solos:** One continuous agent. Suffers **behavioral lock-in** + **tooling entrenchment** (agents write parameter-sweep scripts that trap even fresh agents if the workspace isn't wiped: 0% breakthroughs with old scripts vs. 27.8% with clean code file only, `md:173`).
- **Fleets:** \(N\) independent agents, Best-of-\(N\). Avoids lock-in across draws but cannot compound breakthroughs across agents; uniformly beaten by swarms across tested difficulties and sizes (`md:127`).
- **Swarms (chatty vs. artifact-only):** Parallel agents sharing state. Performed best when **no direct inter-agent messaging** was allowed—only passing the best artifact (`md:81`).
- **Relays (`nanoclimb`):** Serial legs of short-lived agents. Each leg inherits only the best artifact + an auto-generated aggressive target score (different targets per agent in a swarm to push architectural exploration rather than minor tweaks, `md:151`), runs until a reviewer LLM flags it as stuck, then wipes context and workspace (`md:65, 151`).

### 2. Quantitative Findings & Scaling Model
- **Lock-in in solos (`md:53`):** 1,027 continuous transcripts \(\to\) **0** major architectural breakthroughs after the first $20 despite $6,490 additional spend. Not a context-window/compaction artifact—behavioral mode-locking.
- **Plasticity decay even in relays (`md:85`):** Inheriting the best artifact still anchors architecture: probability of discovering an unfound architectural idea drops **17%** (leg 1) \(\to\) **5.6%** (legs 4–6) \(\to\) **<1%** (legs 11–16) \(\to\) **0%** (after leg 25).
- **Superlinear swarm scaling (`md:87, 105-115`):** On hard targets, a 4-relay swarm edged ahead of a serial relay past ~$350 (\(p = 0.31\text{--}0.46\), directional only). Fitted two-term cost model (baseline polishing cost scaling with \(N\) + suboptimal-architecture penalty shrinking as \(1/N\)) achieved log-cost \(R^2 = 0.98\) across 59 median target crossings (0.964 on expected hitting costs; authors note grain of salt due to parameter count and small large-swarm \(N\)).
- **Premature-convergence risk (`md:133`):** Observed a failure where a swarm discarded a higher-ceiling architecture from one agent in favor of a lower-ceiling, more-polished architecture from another.
- **Skills vs. harnesses (`md:171`):** Prompted/skill heuristics instructing agents when to stop sweeping and try architectural changes had **no impact** in controlled runs; wiping tuning scripts via the harness produced the desired behavior automatically.
