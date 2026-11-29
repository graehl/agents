# Self-Improvement Memory (SIM) — continual harness evolution across shifts

Read method: full-text extract read (method, setup, cross-dataset, paired analysis, limitations), 2026-11-29 (4-neon).
Full text: [HTML](https://arxiv.org/html/2611.18856v1) ·
[PDF](https://arxiv.org/pdf/2611.18856) ·
[local extract](../related-work/extract/yu2026sim/html/2611.18856.md).
arXiv 2611.18856v1 (2026-11-13). Yu, Xia, Pan, Tang, Liu, Yu, Jiang, Chen, Xue, Yu.

**What it is.** Studies **Continual Recursive Self-Improvement (CRSI)** — resuming harness optimization after a benchmark shift or policy-model swap — and introduces **Self-Improvement Memory (SIM)** for the *harness optimizer* (proposer + selector), not the task-solving policy (`2611.18856.md:80-117`). Each SIM entry groups edits by recurring harness root-cause hypothesis $c_i$:
$$m_i = \big(c_i, [(a_{ij}, o_{ij}, p_{ij})]_j\big)$$
storing modification + rationale $a_{ij}$, **pre-registered predicted and observed task outcomes** $o_{ij}$ (recorded even when an edit fails or regresses), and provenance $p_{ij}$ (domain, benchmark, policy, round). Both proposer and selector read the full SIM without truncation, enabling them to retain, revise, replace, or remove inherited edits when the target model or domain changes (`:96-114`).

**Evidence and regime** (`single-source`, 4 domains: Coding TB2.1→TB4, Text classification 3→8 datasets, Workspace Harvey→JobBench/GDPval/APEX, Engineering EngDesign→Frontier-Eng; cross-model Opus 5.5 → Gemini 3.8 Flash):
- *Cross-dataset CRSI (`:156-166`):* Full SIM finishes highest in **all 6/6 transitions**, beating Harness Transfer (no SIM) by **+2.43 to +4.35 points** and Problem-Only Memory (root causes without edit/outcome history) by **+0.20 to +6.06 points**.
- *Paired 10-run coding study (TB2.1→TB4, Terminus-2, Table 3, `:262-283`):* From 10 independent source runs, SIM wins **9/10 pairs** (mean **+2.36 pp**, 95% CI $[1.05, 3.68]$, paired $t(9)=4.06$, $p=0.003$, $d_z = 1.28$).
- *Source retention (`:294`):* On AHE TB2.1→TB4, Full SIM loses only 3/225 source rollouts vs 6/225 for Harness Transfer while gaining +6.67 vs +0.61 on TB4.
- *Mechanism (`:284-290`):* Without SIM, continuation misattributes inherited gates and introduces completion deadlocks; with SIM, the optimizer reads why an inherited rule existed, keeps the invariant, and adapts its implementation to the new model/domain.

**Limitations / what it does not show.** Multi-run replication is restricted to coding (single run per condition in other 3 domains); SIM is injected in full into the optimizer prompt without scaling/pruning tests for very long histories (`:98, 302`).

**Relevance to `~/agents` harness evolution.** Directly validates and upgrades `~/agents`'s `.evidence.md` ledger + predicted-impact contracts: **optimizer-side memory grouped by root cause — storing rationale, pre-registered predicted vs observed outcomes (including regressions), and model/domain provenance — is load-bearing whenever we pivot models (Opus → Neon → Astra) or domains (`~/ya` → `~/draft` → `~/fusion`)**, because it lets future sessions safely *revise or retire* inherited boot rules instead of treating them as untouchable folklore.
