# Autoresearch Harness — controlled ablation of context folding and skill deletion

Read method: full-text extract read (memory mechanisms, setup, analysis, MLEvolver, limitations), 2026-11-29 (4-neon).
Full text: [HTML](https://arxiv.org/html/2611.28244v1) ·
[PDF](https://arxiv.org/pdf/2611.28244) ·
[local extract](../related-work/extract/tam2026autoresearchharness/html/2611.28244.md).
arXiv 2611.28244v1 (2026-11-20). Tam, Nguyen, Zheng, Mo, Li, Xie, Tang, Ho, Song, Wong, See.

**What it is.** A controlled single-framework ablation of two harness memory dimensions for long-horizon ML/kernel autoresearch agents under a fixed 32K-token context budget (`2611.28244.md:65-169`):
1. **Context management** over growing attempt history $H_t$: *recency truncation* (baseline) vs *compaction* (running summary + recent tail) vs **context folding** (compact diagnostic digest for *every* past attempt + agent-selected on-demand unfolding of full records).
2. **Skill management** over a task-local skill library $L_t$: unmanaged vs **deletion** (prune any skill unselected for $\tau_d = 5$ consecutive iterations) vs *merging* (cosine $\ge 0.8$ consolidation) vs *promotion* (elevating skills that contributed to an improvement into always-on standing rules $R_t$).

**Evidence and regime** (`single-source`):
- *Ablation suite:* 10 MLE-Bench competitions (100 iterations each, gold-normalized score GNS) and 50 KernelBench problems (50 iterations each, geometric-mean speedup over PyTorch Eager) across `gpt-oss-120b`, `gpt-6-luna`, and `gpt-6-sol` (`:172-209`).
- *Context finding (`:431-445`):* **Folding wins across all 6 model–benchmark settings** (up to +19.2% over baseline). After the first 10% of iterations, folding's new-best discovery rate is **12.0%** vs 10.2% (truncation) and **9.7% (compaction)** — compaction loses individually addressable attempt records even at the same ~12.1k average context tokens.
- *Skill-management finding (`:447-461`):* Unmanaged skill library adds +2.1% over No-Skill. **Deletion gives the largest management gain (+4.1% total)**, beating **promotion (+3.0%)** and **merging (+2.2%)**. Promotion keeps earlier lessons as always-on standing rules after their conditions stop applying; merging blurs applicability conditions. Deletion shrank `gpt-oss-120b`'s library from 312 (unmanaged) / 330 (promotion) down to **31 live skills**.
- *Model-dependent retrieval (`:463-469`):* Stronger proprietary models retrieve far fewer skills per prompt (`gpt-6-sol` 0.5–0.6, `gpt-6-luna` 1.2–1.9 vs `gpt-oss-120b` 6.4–7.1) and skew defensive (74.6% defensive for `gpt-6-sol` vs 46.9% for `gpt-oss-120b`).
- *Combined system (MLEvolver = folding + deletion, `gpt-6-sol`, 100 iters, `:497-504`):* **72.7% medal rate** (16/22, 10 gold) on MLE-Bench Lite (+23.1% rel over AIDE, +14.3% over OpenEvolve); **94% $\mathrm{fast}_1$ / 62% $\mathrm{fast}_2$** on KernelBench Level 3 (>2× AIDE, >4× OpenEvolve on $\mathrm{fast}_2$).

**Limitations / what it does not show.** Evaluates linear sequential refinement loops with per-task reset skill libraries (not cross-task transfer or interactive CLI coding agents like Claude Code / Codex) (`:525`).

**Relevance to `~/agents` boot triage & `~/draft` ML autoresearch.** Directly governs two core problems here: (1) **Always-on promotion loses to selective retrieval + usage-based deletion** — promoting lessons into monolithic standing rules (`AGENTS.global.md`) degrades performance as conditions drift, whereas pruning persistently unused skills/routes keeps the catalog sharp; (2) for `~/draft` ML experiments, **folded individually-addressable attempt digests** beat rolling compaction summaries by +24% relative new-best rate in late iterations.
