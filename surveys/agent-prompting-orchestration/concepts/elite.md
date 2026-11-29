# ELITE — evaluation-free explore-then-integrate harness evolution

Read method: full-text extract read (method, experiments, transfer, ablations, limitations), 2026-11-29 (4-neon).
Full text: [HTML](https://arxiv.org/html/2611.21056v1) ·
[PDF](https://arxiv.org/pdf/2611.21056) ·
[local extract](../related-work/extract/ren2026elite/html/2611.21056.md).
arXiv 2611.21056v1 (2026-11-16). Ren, Rong, Chen, Li, Piękos, Ostaszewski, Guo, Schmidhuber.

**What it is.** Replaces evaluate-and-select harness search with **Explore-then-Integrate** using **zero downstream task rollouts** inside the evolution loop (`2611.21056.md:61-152`):
1. **Limitation-driven same-parent exploration:** From current agent $\mathcal{A}_t$ and a compact evolution history $m_t$, propose $K$ focused improvement hypotheses (default $K=7$), each naming capability objective, current limitation, mechanism, and completion conditions. Implement each independently against the *same parent* $\mathcal{A}_t$, then filter with a deterministic structural/operational validity gate $G_{\mathrm{exp}}$ (compile, import, interface assertions).
2. **Compatibility-aware mechanism integration:** Shift the evolutionary unit from *whole children* to *implemented mechanisms*. An integrator LLM inspects the valid patches along five axes (*complementary, redundant, conflicting, overly complex, incomplete*) and reimplements a coherent compatible subset onto $\mathcal{A}_t$, gated by a stricter deterministic smoke test $G_{\mathrm{acc}}$ (tool-call protocol + main execution flow).

**Evidence and regime** (`single-source`, 3 independent evolution runs for DeepSeek-V4-Flash across all methods; 3 ELITE runs / 1 baseline run for Qwen-3.7-Plus; SWE-bench Pro 60-task subset for evolution, SWE-bench Verified & Polyglot for transfer):
- *Main results (DeepSeek-V4-Flash, `:174`):* Initial 60.0% → ELITE **85.6%** on Pro (vs DGM 86.7%, HGM 88.3% which use Pro task outcomes inside the loop), while beating both on zero-shot transfer: **73.3%** SWE-bench Verified and **69.3%** Polyglot, at **3.2–8.8× lower wall-clock evolution time** and zero candidate task evaluations.
- *Established scaffold (`mini-swe-agent` v2.4.6 + Claude Opus 5.5, Table 3, `:355-367`):* 10 rounds (6 accepted) lift Pro 71.7 → **83.3%** (+11.7), Verified 70.0 → **78.0%** (+8.0), Polyglot 72.0 → **78.0%** (+6.0).
- *Cross-backbone portability (`:333-335`):* DeepSeek-evolved ELITE scaffold transfers best to Qwen-3.7-Plus across all three benchmarks.
- *Ablations (Table 4, `:371-466`):* Full ELITE avg **76.1%** vs Evaluation-based Select-one 74.6% (higher Pro 91.7% but worse transfer: Verified 70.0%, Polyglot 62.0%), Direct joint implementation 72.1%, LLM Select-one 71.8%, w/o hypothesis generation 71.0%, Single exploration ($K=1$) 69.9%, SIFT pairwise Select-one 67.7%, **w/o deterministic gates 52.0%** (catastrophic collapse without deterministic structural checks).

**Limitations / what it does not show.** Post-hoc trajectories are non-monotonic (two intermediate regressions out of 5 accepted updates, `:347`); single lineage (no archive); evaluated on coding scaffolds starting from relatively lean Python agents rather than an already-heavy 70 KB behavioral instruction corpus (`:477`).

**Relevance to `~/agents` harness evolution & expensive-to-verify domains.** Crucial paradigm shift for domains where downstream verification is prohibitively expensive (instruction revision, ML training, UI): **model judgment guided by concrete independent exploratory implementations + deterministic structural/smoke gates + compatibility-aware mechanism synthesis** achieves better *transfer* than evaluate-and-select while paying zero downstream verification tax inside the loop. Directly supports adopting neglected field-expert practices (e.g. static dependency analysis) via design-and-integrate ratchets rather than waiting for 500-task SWE-bench sweeps.
