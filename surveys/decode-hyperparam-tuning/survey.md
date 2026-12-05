# Decode-Time Hyperparameter Tuning for Neural Beam Search (LM Fusion, Length Reward, Robust Selection)

**Grounding:** grounded. 26 manifested papers: 21 with committed full-text extracts read for the claims cited (11 arXiv HTML derivations + 10 marker-pdf extracts including the full MERT / Regularized-MERT / Batch-MIRA / Search-Aware-Tuning / Drem / WMT16-Tuning-Task lineage) and 5 background/historical papers cited by verified metadata only ([manifest](related-work/papers.yaml)).
**Coverage cutoff:** 2026-12-05. **Search scope:** OpenAlex forward/backward citation snowballing (`publication_date:desc` and `cited_by_count:desc`), ACL Anthology BibTeX/PDFs, arXiv API (`cs.CL`, `eess.AS`, `stat.ML`).
**Anchors:** Och 2003 (MERT), Smith & Eisner 2006 (Minimum Risk Annealing), Cer et al. 2008 (Regularized MERT), Cherry & Foster 2012 (Batch Tuning), Galley et al. 2013 (Regularized MERT), Liu & Huang 2014 (Search-Aware Tuning), Erdmann & Gwinnup 2015 (Drem), Wiseman & Rush 2016 (BSO), Murray & Chiang 2018 (Length Bias), Bogunovic et al. 2018 (`STABLEOPT`), Sagawa et al. 2020 (Group DRO), Bates et al. 2024 (CV).

## Why this literature went quiet — and where the problem still lives

The classic 2003–2016 linear decode-weight tuning literature nearly vanished after 2016–2018 for two asymmetric reasons:
- **In single-model NMT/LLMs:** the linear feature vector collapsed from \(D \approx 14\text{–}3600\) (PBMT phrase/reordering/LM features) to \(D \in \{0, 1\}\) (at most a length reward, solvable by 1D search or perceptron; `murray2018-length-bias`). Multi-model MT migrated to MBR decoding, QE reranking, and RL/distillation.
- **In E2E ASR + LM fusion (and multi-scorer/steered decoding):** the problem did *not* disappear — it shrank to \(D = 2\text{–}6\) (`lm_weight`, `prior/ilm_weight`, `length_bonus`, second LM / LODR). Academic ASR papers default to ad-hoc single-dev grid search (`zhou2022-ilm-rnnt`, `zeineldeen2021-ilm`, through 2025–2026 citers), which breaks down under **multi-scorer combinations**, **small low-resource dev sets** (e.g., 183 Lao clips overfitting 3 weights by `+0.27` ER2), and **cross-domain deployment safety**.

## Surviving winners in the field

| Method | Core mechanism | What it won & regime | Evidence grade |
|---|---|---|---|
| **Batch k-best Hope-Fear MIRA (`kb-mira`)** ([mert-and-risk](concepts/mert-and-risk.md)) | Passive-aggressive margin separating `hope` (\(\arg\max w\cdot\phi + f\)) vs `fear` (\(\arg\max w\cdot\phi - f\)) over accumulated k-best pools, step cap \(C\), weight averaging. | **#1 overall** in Cherry & Foster 2012 (8 tuners × 3 LPs × 3 feature sizes × 5 subsampled dev draws) AND **#1 on both `cs-en` (`0.114`) and `en-cs` (`0.160`)** in blind human-ranked WMT16 Tuning Task, beating MERT even on small dense features. | `externally-evaluated`, `reproduced` |
| **Regularized Minimum Risk (`MR` / `MRA`)** ([mert-and-risk](concepts/mert-and-risk.md)) | Smooth Boltzmann expected loss \(\sum_h p_\tau(h; \theta) L(h)\) + L2 regularization via GD/BFGS over accumulated n-best lists. | Within `0.2` BLEU of `lb-mira` everywhere without oracle selection; beats MERT significantly on tiny 200-sentence dev sets (`p < 0.001`, Smith & Eisner 2006); cleaner overfitting knob (\(\lambda\)) than MIRA's \(C\) (`cherry2012-batch-tuning` §5.1). | `reproduced` |
| **Trust-Region + Stale-N-Best Interpolation (`Drem`)** ([mert-and-risk](concepts/mert-and-risk.md)) | Within-utterance feature whitening + distance-based fade-out penalty on cached n-best hypotheses + derivative-free trust-region linear model over \(\alpha=1\) Boltzmann smoothed metrics. | #2 on `cs-en` (`0.095` TrueSkill) and mid-cluster on `en-cs` (`0.139`) in WMT16; directly solves stale n-best extrapolation across runs. | `externally-evaluated` |
| **Search-Aware Tuning with Potential Fitness (`SA-MIRA^pot`)** ([survival-and-diff-beam](concepts/survival-and-diff-beam.md)) | Extends hope/fear margin updates to intermediate beam bins using *potential* fitness (prefix + cheap future completion), avoiding forced-gold reachability collapse. | **+1.8 avg BLEU** (+1.3 to +2.6 across 5 NIST test sets) over standard MIRA, +1.6 oracle BLEU, beam-4 matching beam-16 MERT (`liu2014-search-aware`). | `single-source` |
| **Anchor-Regularized MERT + Expected-Metric Directions** ([mert-and-risk](concepts/mert-and-risk.md)) | \(\|w - w_0\|_2^2\) (or pinned base weight \(w_1=1\)) + expected-BLEU gradient search directions inside exact piecewise-quadratic 1D line search. | +0.5–0.8 BLEU over unregularized MERT across 224–3601 features; exact recovery in 1000-D synthetic tests (`galley2013-reg-mert`). | `single-source` |
| **\(\epsilon\)-Stable / Risk-Averse Robust Selection (`STABLEOPT`, `CVaR-BO`, `Group-DRO`, `MVAR`)** ([robust-hpo-and-cv](concepts/robust-hpo-and-cv.md)) | Optimize worst-case / CVaR over a perturbation ball \(\Delta_\epsilon(\theta)\) and across domain groups (with \(C/\sqrt{n_g}\) size adjustments and Chebyshev joint scalarization). | Prevents narrow-peak failure of standard BO/argmin (`bogunovic2018-arbo`, `cakmak2020-bo-risk`, `daulton2022-robust-mobo`, `sagawa2020-group-dro`). | `reproduced` (in HPO/DRO benchmarks; unmeasured in ASR/MT fusion) |

## Contested results

- **Exact MERT vs. smoothed expected risk at small \(D\):** Och 2003 (`och2003-mert`) saw smoothed and unsmoothed MERT tie on 8 features (`640` dev sentences), whereas Smith & Eisner 2006 (`smith2006-mra`, `200` dev sentences) saw annealed risk crush MERT (`p < 0.001`), Cer et al. 2008 (`cer2008-reg-mert`) saw plateau-smoothed MERT gain `+0.75–1.15` BLEU, and WMT16 (`jawaid2016-wmt16-tuning`) saw `kb-mira` beat MERT on small dense features. Axis: dev set size, n-best staleness, and human vs. exact-metric evaluation.
- **Spatial smoothing on top of Boltzmann depth smoothing:** Cer et al. 2008 gained strongly from 1D plateau-window smoothing over unsmoothed MERT, whereas Erdmann & Gwinnup 2015 (`erdmann2015-drem` §4) saw no further gain from spatial weight averaging once \(\alpha=1\) Boltzmann depth smoothing was already active. Axis: whether the base objective already penalizes near-best runners-up.
- **Length reward vs. length normalization:** Murray & Chiang 2018 (`murray2018-length-bias`) found additive per-word reward slightly beat length normalization and decomposed cleanly in beam search; Meister et al. 2020 (`meister2020-beam-search`) preferred length division empirically while noting both still degrade at extreme beam widths without stopping/budget hygiene.

## Negative and quiet results

- **Exact forced-gold survival (`MAXFORCE`):** Only 12% of dev sentences / 7% of words had reachable gold paths in `liu2014-search-aware` Table 6, losing ~5 BLEU vs non-forced search-aware tuning.
- **Naive partial-prefix fitness without completion:** Prorated partial BLEU hurt (`SA-PRO^par` −1.0 to −2.7 BLEU; `SA-MERT^par` flat/negative) because easy-span prefixes scored artificially high (`liu2014-search-aware` §3.1).
- **Early-update in neural BSO:** Failed even after pretraining; LaSO-style continuation was required (`wiseman2016-bso` fn. 2).
- **Unprotected differentiable beam search:** Normalizing solely over natural beam \(\mathcal{B}\) failed to converge when targets fell off the beam; explicit target tracking and custom scalar autograd were required (`collobert2019-diff-beam` §4.1–4.2).
- **PRO (`Hopkins & May 2011`), PSO (`FJFI-PSO`), and naive weight averaging (`USAAR-HMM`):** PRO's primary sampler did not transfer cleanly across LPs (`cherry2012-batch-tuning`); PSO trailed `kb-mira` and MERT; harmonic-mean combining of MERT+MIRA weights collapsed to `0.20` BLEU (`jawaid2016-wmt16-tuning`).
- **Naïve K-fold CV confidence intervals:** Severely undercover (~31% miscoverage at nominal 10%) due to fold overlap; use K-fold CV for selection and stability diagnostics, and nested CV or untouched test splits for error CIs (`bates2024-cv`).

## Baseline sensitivity & transfer to `draft`

- **1D length reward needs no heavy machinery:** Batch perceptron \(\gamma \leftarrow \gamma + \eta(|e^*|-|\hat{e}|)\) or 1D bracketed secant search suffices (`murray2018-length-bias`), and can be profiled out inside higher-D fusion sweeps to cut dimensionality by 1.
- **2D–6D ASR/MT fusion has diagonal ridges:** External LM scale \(\lambda_1\), prior/ILM scale \(\lambda_2\), and length bonus \(\beta\) trade off insertions vs. deletions along a ridge (`zhou2022-ilm-rnnt` §3.3), so feature whitening (`erdmann2015-drem`) or coupled trust-region steps beat 1D sweeps.
- **Modern neural beams do not recombine:** Lattice MERT/MBR do not directly apply; the winning practical stack for non-recombining neural beam search combines:
  1. **Accumulated deduplicated N-best pool** (DuckDB/Parquet, with Drem-style distance fading + optional compact surface digests);
  2. **Generalized survival / eviction traces** (non-forced partial/potential edit-distance fitness + optional `is_oracle_protected` hope slot, following `liu2014-search-aware` + `wiseman2016-bso` + `collobert2019-diff-beam`);
  3. **Smooth Boltzmann near-best risk + hope-fear margin / differentiable soft-survival GD** inside a **trust region** (avoiding MERT's sparse-support extrapolation);
  4. **Unprivileged multi-domain K-fold CV + \(\epsilon\)-stable / size-adjusted worst-domain final selection** (`bogunovic2018-arbo`, `sagawa2020-group-dro`, `cakmak2020-bo-risk`, `bates2024-cv`).

## Retrieval and limits

- **Databases:** OpenAlex API (forward/backward snowballing on `cited_by_count:desc` and `publication_date:desc`), arXiv API, ACL Anthology BibTeX/PDFs.
- **Read status:** 21 papers fully fetched and read; 5 historical/background papers (`macherey2008-lattice-mert`, `tromble2008-lattice-mbr`, `clark2011-instability`, `huang2012-violation`, `li2018-hyperband`) cited by verified metadata only.
- **Recent 2025–2026 ASR citers verified via OpenAlex/arXiv:** `Delayed Fusion` (ICASSP 2025), `Label-Context-Dependent ILM for CTC` (Interspeech 2025), and `Zeineldeen et al. 2026` (`arXiv:2607.05612`), confirming mainstream E2E ASR still relies on dev grid search rather than risk-aware/search-aware tuners.
