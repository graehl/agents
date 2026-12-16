**Source:** *When KL Regularization Misfires in Group Policy Optimization* — [PDF](https://arxiv.org/pdf/2610.12161) · [arXiv](https://arxiv.org/abs/2610.12161)

## 2026-12-16 — Gemini 4 Neon (Medium)

- **Purpose:** Ground the optimization-side analysis of why independent KL regularization misfires in GRPO (specifically F3: identical-reward groups, cited by `ge2026-dissociated-reasoning`) and compare dropping constant-reward groups against principled KL integration (ZCPO).
- **Coverage:** Read full main body (`extract/ding2026-kl-misfires/html/2610.12161.md:1-335`).

### Claims & key numbers
- **Seven KL–reward failure modes in GRPO (`extract/ding2026-kl-misfires/html/2610.12161.md:80-143,261-321`):**
  - **F1 (post-clipping residual KL):** Independent KL keeps updating tokens whose reward surrogate is clipped flat (~51% of KL gradient norm on clipped tokens; 68–172× overallocation). Disabling KL on clipped tokens alone improves AIME24/25 from `44.5 / 34.7` to `46.1 / 39.3`.
  - **F2 (post-cancellation residual KL):** Within-group reward-gradient cancellation reaches 99.6%; independent KL does not cancel in lockstep (524× disparity in KL share between top/bottom 10% cancellation groups vs 3.45× for ZCPO).
  - **F3 (identical-reward groups):** When all \(R_i\) in a group are equal, \(\hat A_i \equiv 0\), leaving only the independent KL gradient (the exact mechanism `ge2026-dissociated-reasoning` identifies for dissociated reasoning).
  - **F4 & F5 (length modulation & aggregation imbalance):** Unnormalized KL shrinks responses (mean 774 / 611 tokens at \(\beta=0.04 / 4\) vs 1695 for ZCPO at \(\beta=4\)); median KL gradient share is 12× higher in the longest 10% vs shortest 10% of groups (vs 0.24 pp difference in ZCPO).
  - **F6 (token concentration):** A small fraction of tokens carries most KL signal, persistently pulling back beneficial policy shifts unless the shared group baseline is centered out.
  - **F7 (`k1` sampling noise):** Sampled log-ratio `k1` produces 42–59% negative KL estimates at steps 3–10 even before centering (0% for exact per-prefix conditional KL).
- **ZCPO (Zero-Sum Calibrated Policy Optimization, `:144-211`):** Gates out identical-reward groups (\(B_q = \mathbf{1}\{G \ge 2, s_q > 0\}\)), computes length-normalized full-vocab conditional KL \(\widetilde D_i = \frac{1}{T_i}\sum_t \mathrm{KL}(\pi_\theta(\cdot|h_{i,t})\|\pi_{\rm ref}(\cdot|h_{i,t}))\), centers within-group \(K_i = \widetilde D_i - \bar{\widetilde D}\), and folds into the base surrogate via \(C_i = A_i/s_q - \beta K_i\) (unique optimum of a zero-sum quadratic calibration objective).
- **Benchmark results (`Qwen2.5-32B`, DAPO base, 3 seeds, AIME24 / AIME25 avg@32, `:219-238`):**
  - DAPO without KL (\(\beta=0\)): `47.3% / 37.1%`
  - DAPO + standard KL (\(\beta=0.001\)): `44.5% / 34.7%`; (\(\beta=0.04\)): `31.2% / 18.9%`
  - **ZCPO:** **`56.8% / 48.5%`** (beats RPG `50.7/42.5`, GVPO `52.6/41.1`, GOPO `48.5/39.9`).
  - Largest ablation drop is removing within-group KL centering (`45.6% / 36.7%`); removing length norm (`53.9% / 43.5%`), using `k1` (`54.5% / 47.1%`), or std-dev reward norm (`55.4% / 44.9%`) also hurt.

### Significance for the survey
- Shows that `ge2026-dissociated-reasoning`'s fix (gating identical-reward groups, F3) is only one of seven KL–reward interaction defects in GRPO, and provides the strongest empirical counter-argument to "just drop KL": properly calibrated zero-sum conditional KL (ZCPO) beats KL-free DAPO by +9.5 / +11.4 points on AIME24/25.

### What it does not show
- Does **not** evaluate CoT faithfulness or alignment/constitution-conflict regimes; whether ZCPO's within-group KL centering also prevents dissociated reasoning or UK AISI's pre-saturation unfaithfulness is untested.
- Main math runs already filter identical-reward groups in both baseline and ZCPO (`:287`), so F3's isolated capability impact is only tested in Appendix E (`Qwen3-4B` long-context).
- Single-author / single-lab (`Alibaba Group`), `single-source` pending independent reproduction.

### Leads
- `yu2025-dapo` (`arXiv:2503.14476`, dynamic sampling), `bae2026-online-difficulty-filtering` (cited `:36`), `shah2026-kl-bias` (cited `:38`).
