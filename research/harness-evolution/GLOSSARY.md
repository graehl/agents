# Glossary: Harness and Instruction Evolution

Program-scoped terms for `research/harness-evolution/`. General repository
vocabulary lives in [`../../GLOSSARY.agents.md`](../../GLOSSARY.agents.md).

| term | definition | read |
|---|---|---|
| archived-trace replay gate | Screening a candidate triggered rule or policy against historical session logs without fresh rollouts, rejecting triggers that fire indiscriminately ($n_\pm / N \ge 0.9$) or single out successes more than failures ($n_- < n_+$). | [transharness](../../surveys/agent-prompting-orchestration/concepts/transharness.md) |
| boot triage | Partitioning always-loaded boot rules into Tier 0 (unconditional safety/core invariants under 24 KB), Tier 1 (execution-context-triggered read-when packets), and Tier 2 (pruned/retired or weak-model-only rules) by expected value ($a_D v_D$) and subsequent-use rate. | [methodology](methodology.md) |
| claim-indexed audit (C1–C5) | Separating product gain (C1), accumulation (C2), full-loop repeatability (C3), same-start improver swap tests (C4), and compounding (C5) so product checks are not overclaimed as process validation. | [auditing-rsi](../../surveys/agent-prompting-orchestration/concepts/auditing-rsi.md) |
| context folding | Retaining compact, individually addressable digests of all prior attempts with on-demand unfolding, rather than a lossy rolling compaction summary. | [autoresearch-harness](../../surveys/agent-prompting-orchestration/concepts/autoresearch-harness.md) |
| deterministic ratchet | A cheap, repeatable structural or operational check (e.g., dependency-DAG lower-triangularity check, boot-size ceiling, link/audit check, smoke test) that locks in an adopted practice without live downstream benchmark rollouts. | [elite](../../surveys/agent-prompting-orchestration/concepts/elite.md) |
| `ELITE` (Explore-then-Integrate) | Evaluation-free evolution loop that implements $K$ focused hypotheses independently from the same parent, filters via deterministic structural/smoke gates, and synthesizes compatible mechanisms. | [elite](../../surveys/agent-prompting-orchestration/concepts/elite.md) |
| exposure × conditional value | Expected transfer gain $\Delta_D = a_D v_D$, bounded for strong baselines ($p_0$) by $\Delta = (1-p_0)r - p_0 q$, requiring regression rate $q < \frac{1-p_0}{p_0}r$. | [transharness](../../surveys/agent-prompting-orchestration/concepts/transharness.md) |
| improvement ratchet | See *deterministic ratchet*. | [methodology](methodology.md) |
| `RSI Tax` | All tokens spent on verification, exploration, and writing during self-improvement, plus the share $r_{\mathrm{no\text{-}use}}$ spent on artifacts never used in later tasks. | [rsi-tax](../../surveys/agent-prompting-orchestration/concepts/rsi-tax.md) |
| `SIM` (Self-Improvement Memory) | Optimizer-side memory grouped by recurring root-cause hypothesis, storing edit rationale, pre-registered predicted vs observed outcomes (including regressions), and model/domain provenance. | [sim](../../surveys/agent-prompting-orchestration/concepts/sim.md) |
| `SRN` (Simple Reflection with Notes) | Bounded-note baseline (2,048 tokens) updated periodically from failure excerpts with zero candidate re-execution (<0.4% RSI Tax). | [rsi-tax](../../surveys/agent-prompting-orchestration/concepts/rsi-tax.md) |
| subsequent-use pruning | Deleting or demoting standing rules, routes, or skills that remain persistently unused across recent sessions, rather than accumulating or promoting them unconditionally. | [autoresearch-harness](../../surveys/agent-prompting-orchestration/concepts/autoresearch-harness.md) |
