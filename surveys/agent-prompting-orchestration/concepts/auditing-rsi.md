# Auditing the Product, Not the Recursion — meta-audit of RSI evaluation claims

Read method: full-text extract read (framework, 3 propositions, discussion, reporting standard, limitations), 2026-11-29 (4-neon).
Full text: [HTML](https://arxiv.org/html/2610.27610v1) ·
[PDF](https://arxiv.org/pdf/2610.27610) ·
[local extract](../related-work/extract/chen2026auditingrsi/html/2610.27610.md).
arXiv 2610.27610v1 (2026-10-20). Zihan Chen, Di Zhu, Lei Nico Zheng.

**What it is.** A reproducible full-text census of 114 eligible arXiv studies (90 self-described as RSI, frozen October 2026) paired with three formal propositions explaining why standard product evaluations cannot license process/recursion claims (`2610.27610.md:76-171`). Establishes a **claim-indexed reporting standard** (C1–C5, Table 2 & Table 9, `:96-103, 688-698`):
- **C1 Product** (final > initial): requires tasks unused for *any* selection/checkpoint/hyperparameter choice + audit grader independent of development judge + matched eval budget.
- **C2 Accumulation**: audited scores at predeclared rounds on a fixed audit set.
- **C3 Repeatability**: $\ge 2$ independent reruns of the *full loop* (not eval seeds of one evolved system).
- **C4 Improver gain**: **swap test** — run earlier and later improvers from *identical starting artifacts* at matched budget and audit successors.
- **C5 Compounding**: repeated swap tests over a stated horizon with total cost.

**Three formal barriers (`:120-170`):**
1. **Null-loop benchmark (Prop. 1):** Scoring $N$ zero-gain proposals with i.i.d. noise $\sigma$ accepts $\sum_{i=2}^{N+1} 1/i$ changes (4.2 for $N=99$) and reports spurious development gain $\sigma m_{N+1}$ ($2.51\sigma$ at $N=100$).
2. **Coupled audits (Prop. 2):** If the audit grader shares bias $b$ with the development judge at coupling $\lambda$, audited gain overstates true gain by $\lambda \mathbb{E}[b(S_{\mathrm{final}}) - b(s_0)]$ — even on held-out tasks! Evolving the judge adds criterion drift.
3. **Diagonal non-identification (Prop. 3):** When solver state $S_t$ and improver $I_t$ co-evolve along one trajectory, improver gain $g(s, I') - g(s, I)$ is *statistically unidentifiable* from any number of on-diagonal trajectories; identification requires off-diagonal **swap tests**.

**Census findings (`single-source`, 90 RSI studies + human-coded random sample, Abstract & `:688-705`):**
- 60% report evaluation on tasks unused for selection (**45%** in human-coded random sample); 32% use the development signal in a headline result.
- Only **22%** (**14%** human-coded) audit $\ge 2$ reruns of the full loop (73% run once or omit run count).
- Only **4 of 26** studies claiming a better improver run a same-start matched-budget swap test.
- Null controls: 19%; noise-aware promotion: 19%; budget-matched comparators: 37%.

**Relevance to `~/agents` harness evolution.** Gives our program a crisp, minimal **claim-indexed evidence discipline**: do not conflate C1 (this harness/boot edit improved outcomes) with C4 (our evolution workflow itself got better); never use a coupled LLM judge as an independent audit; and when testing whether a revised evolution procedure/prompt actually beats an older one, run a same-start swap test.
