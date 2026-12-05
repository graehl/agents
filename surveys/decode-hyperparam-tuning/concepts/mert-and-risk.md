# MERT, Hope-Fear Margin (`kb-mira`), Regularized Risk, and Trust-Region Interpolation (`Drem`)

This concept page distills the linear decode-weight tuning lineage and identifies the empirically surviving winners under both automatic and blind human evaluation.

## `och2003-mert` — Minimum Error Rate Training

Full text: [ACL PDF](https://aclanthology.org/P03-1021.pdf) · [reading](../related-work/readings/och2003-mert.md).

- Introduced exact 1D upper-envelope minimization of piecewise-constant corpus metrics inside an iterative decode → pool n-best → re-optimize loop (`extract/och2003-mert/och2003-mert.md:107-149`).
- Also introduced Boltzmann smoothed error (`Eq. 7`, Fig. 1), noting it eliminates jagged local optima while matching unsmoothed MERT on 8 features (`och2003-mert.md:98-105, 194`), and warned of overfitting and metric gaming as parameter count rises (`och2003-mert.md:225-228`).

## `smith2006-mra` — Minimum Risk Annealing

Full text: [ACL PDF](https://aclanthology.org/P06-2101.pdf) · [reading](../related-work/readings/smith2006-mra.md).

- Minimizes Boltzmann expected loss \(\mathbb{E}_{p_{\gamma,\theta}}[L(y)] - T \cdot H(p_{\gamma,\theta})\) via BFGS over accumulated 200-best lists (`extract/smith2006-mra/smith2006-mra.md:79-101`).
- On small 200-sentence dev sets (8 features), significantly beat MERT (`p < 0.001`) on Fi-En (`16.43` vs `10.27`), Fr-En (`27.31` vs `26.16`), and De-En (`21.30` vs `20.94`) (`smith2006-mra.md:214-228`), because **multiple near-best low-loss hypotheses** regularize weight estimation; stopping cooling early (`T > 0`) explicitly trades training fit for generalization (`smith2006-mra.md:114, 243`).

## `cer2008-reg-mert` — Plateau-Window Regularization and Random Directions

Full text: [ACL PDF](https://aclanthology.org/W08-0304.pdf) · [reading](../related-work/readings/cer2008-reg-mert.md).

- Replaces each 1D plateau score with the `avg` or `max` over 3–7 adjacent plateaus, gaining +0.75 to +1.15 test BLEU (`p < 0.01`) over coordinate MERT AND improving dev BLEU too because stale n-best lists already require generalization to the next decode (`extract/cer2008-reg-mert/cer2008-reg-mert.md:166-179, 213-236`).
- Random Gaussian directions beat Powell and coordinate descent (`p \le 0.005`), because global line jumps invalidate Powell's quadratic curvature basis. Acknowledged limit: 1D window smoothing is direction-dependent (`cer2008-reg-mert.md:174, 241`).

## `cherry2012-batch-tuning` & `jawaid2016-wmt16-tuning` — The Surviving Winners (`kb-mira` and `MR`)

Full texts:
- Cherry & Foster 2012 (NAACL 2012): [ACL PDF](https://aclanthology.org/N12-1047.pdf) · [reading](../related-work/readings/cherry2012-batch-tuning.md)
- Jawaid et al. 2016 (WMT16 Tuning Shared Task): [ACL PDF](https://aclanthology.org/W16-2303.pdf) · [reading](../related-work/readings/jawaid2016-wmt16-tuning.md)

- **Surviving winner #1 — Batch k-best Hope-Fear MIRA (`kb-mira`):** Inside MERT's parallel batch-decode outer loop, runs passive-aggressive margin updates separating **hope** (\(e^+ = \arg\max_e [w \cdot \phi(e) + f(e)]\)) from **fear** (\(e^- = \arg\max_e [w \cdot \phi(e) - f(e)]\)) with step cap \(C = 0.01\) and weight averaging (`cherry2012-batch-tuning.md:122-166`). Won **#1 overall** in Cherry & Foster's 8-tuner comparison (3 LPs × 3 feature sizes × 5 subsampled dev draws) AND won **#1 on both directions** (`cs-en` `0.114`, `en-cs` `0.160`) under blind human TrueSkill evaluation in WMT16 — even on small dense feature sets where MERT finished dead last on `cs-en` (`0.000`) (`jawaid2016-wmt16-tuning.md:166-218`).
- **Surviving winner #2 — Regularized Minimum Risk (`MR`):** Smooth Boltzmann expected loss + \(\frac{\lambda}{2}\|w\|^2\) via gradient descent; within `0.2` BLEU of `lb-mira` everywhere without oracle selection, and provides cleaner overfitting control via explicit \(\lambda\) than MIRA's step cap \(C\) (`cherry2012-batch-tuning.md:293-338`, Fig. 1).
- **Negative results:** `PRO` sampler was fragile across LPs and lagged `kb-mira` and `MR`; `FJFI-PSO` lagged `kb-mira` and `MERT`; naive weight-combining (`USAAR-HMM`) collapsed (`0.20` BLEU).

## `galley2013-reg-mert` — Regularized MERT & Expected-Metric Gradient Directions

Full text: [ACL PDF](https://aclanthology.org/D13-1201.pdf) · [reading](../related-work/readings/galley2013-reg-mert.md).

- Solves MERT's L2 scale-invariance trap via anchor-centered \(\|w - w_0\|_2^2\) or pinning one weight \(w_1 = 1\) (matching ASR/MT base-model weight = 1), preserving closed-form piecewise-quadratic 1D line search (`extract/galley2013-reg-mert/galley2013-reg-mert.md:83-116`).
- Uses the first-order Taylor gradient of Boltzmann expected metric (cosine > 0.99 with exact/2nd-order) as the line-search direction; gains +0.5–0.8 test BLEU over unregularized MERT across 224–3601 features (`galley2013-reg-mert.md:124-157, 219-260`).

## `erdmann2015-drem` — Derivative-Free Trust-Region + Stale-N-Best Fading (`Drem`)

Full text: [ACL PDF](https://aclanthology.org/W15-3054.pdf) · [reading](../related-work/readings/erdmann2015-drem.md).

- Introduces three directly reusable ideas for modern neural n-best pools:
  1. **Feature-covariance whitening** (\(\varphi = A f\)) from within-utterance N-best covariance to remove scale/ridge distortion (`extract/erdmann2015-drem/erdmann2015-drem.md:51-75`);
  2. **Decode-score interpolation ("fade away" penalty)** penalizing cached hypotheses by distance from the nearest decode weight that actually produced them, guaranteeing exact interpolation at decoded points and preventing stale far-away n-best artifacts (`erdmann2015-drem.md:115-139`);
  3. **Derivative-free trust-region linear regression** over Boltzmann-smoothed (\(\alpha = 1\)) expected sufficient statistics (`erdmann2015-drem.md:76-110, 158-161`).
- Placed #2 on `cs-en` (`0.095` TrueSkill) and mid-pack on `en-cs` (`0.139`) in WMT16 (`jawaid2016-wmt16-tuning.md:166-191`).

## `shen2016-mrt` — Minimum Risk Training for NMT

Full text: [PDF](https://arxiv.org/pdf/1512.02433) · [arXiv](https://arxiv.org/abs/1512.02433) · [reading](../related-work/readings/shen2016-mrt.md).

- Generalizes Boltzmann expected risk over finite candidate subsets with sharpness \(\alpha\) and covariance gradient to arbitrary non-differentiable metrics (`extract/shen2016-mrt/html/1512.02433.md:183-250`).

## Lattice Precedents (verified metadata only)

- `macherey2008-lattice-mert` ([ACL PDF](https://aclanthology.org/D08-1076.pdf)) & `tromble2008-lattice-mbr` ([ACL PDF](https://aclanthology.org/D08-1065.pdf)): exact upper-envelope MERT and consensus MBR over recombining WFST lattices — applicable only when decoder states recombine (not neural beam tries), though **n-best pairwise centroid-MBR self-risk** transfers directly as an unsupervised beam-dispersion diagnostic.
