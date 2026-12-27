# Glossary: multi-try-work-organization

Survey-scoped vocabulary governing `surveys/multi-try-work-organization/`.

| Term | Definition | Source |
| :--- | :--- | :--- |
| **Solo** | A single continuous agent thread running for a long horizon without context/workspace resets; prone to behavioral lock-in and tooling entrenchment. | `robinson2026-swarm-scaling-laws` |
| **Fleet** | \(N\) independent parallel agent runs with zero inter-agent communication, evaluated via Best-of-\(N\) / Pass@\(k\) selection. | `robinson2026-swarm-scaling-laws`, `brown2024-large-language-monkeys` |
| **Relay** | A serial chain of short-lived stateless agents where each leg inherits *only* the current best verified artifact (plus a target score), wiping all context and workspace tooling when a reviewer judges the leg stuck. | `robinson2026-swarm-scaling-laws` |
| **Relay Swarm (Artifact-Only Swarm)** | \(N\) relays running in parallel whose only shared state is the current best verified artifact (no direct inter-agent chat). | `robinson2026-swarm-scaling-laws` |
| **Lock-in (Behavioral)** | Stagnation in long-running continuous agents where the agent stops exploring architectural changes and endlessly tunes local parameters (0 breakthroughs after $20 across 1,027 solo transcripts). | `robinson2026-swarm-scaling-laws` |
| **Tooling entrenchment** | Persistent workspace artifacts (e.g., parameter-sweep scripts) written by an earlier run that bias even a fresh-context agent away from structural breakthroughs (0% vs. 27.8% breakthroughs). | `robinson2026-swarm-scaling-laws` |
| **Plasticity decay** | Declining probability of discovering an unfound architectural idea across successive relay legs (17% on leg 1 \(\to\) 0% after leg 25) caused by anchoring on the inherited best artifact. | `robinson2026-swarm-scaling-laws` |
| **Fitness-gated archive** | A persistent database (e.g., MAP-Elites / islands + novelty weighting) where every inter-try handoff is an evaluated program/artifact with an automated score and zero free-form chat (`AlphaEvolve`, `ShinkaEvolve`). | `novikov2025-alphaevolve`, `lange2025-shinkaevolve` |
| **RSA (Recursive Self-Aggregation)** | Population-based test-time scaling that maintains \(N\) candidate chains and iteratively synthesizes new candidates from \(K\)-subsets over \(T\) serial rounds. | `venkatraman2025-rsa` |
| **PDR + RTV** | *Parallel-Distill-Refine* + *Recursive Tournament Voting*: summarizes parallel coding rollouts into structured cards, selects top \(K\) via pairwise tournament voting (\(G=2\)), and conditions fresh-container next-round rollouts on those summaries. | `kim2026-pdr-rtv` |
| **AggAgent** | Agentic aggregation over \(K\) parallel long-horizon trajectories mounted as an in-memory searchable tool environment (`get_solution`, `search_trajectory`, `get_segment`) rather than flat-text summaries. | `lee2026-aggagent` |
| **MAST** | Multi-Agent System Failure Taxonomy (14 failure modes across System Design, Inter-Agent Misalignment, and Task Verification) derived from 1,642 traces across 7 MAS frameworks. | `cemri2025-mast` |
