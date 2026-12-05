**Source:** *Drem: The AFRL Submission to the WMT15 Tuning Task* — [PDF](https://aclanthology.org/W15-3054.pdf)

## 2026-12-05 — 4-neon

**Purpose:** Ground derivative-free trust-region tuning, feature whitening, and stale-n-best distance fading ("decode score interpolation").
**Read:** Full text (`extract/erdmann2015-drem/erdmann2015-drem.md:1-231`).

### Claims and evidence
- **Feature-covariance whitening (§3.1.1, `erdmann2015-drem.md:51-75`):** Computes mean within-segment feature covariance \(M\) across good decodes and transforms \(\varphi = A f\), placing scaled weights \(\lambda\) on the unit sphere with cosine trust-region distance \(\operatorname{acos}(\lambda_1^\top \lambda_2)\) — eliminating feature scale disparities and collinear ridges!
- **Decode-score interpolation / stale-hypothesis fading (§3.2.1, `erdmann2015-drem.md:115-139`):** Penalizes each pooled n-best candidate by a non-positive distance penalty \(p(j, t, \varphi, \lambda)\) based on distance \(d\) from the nearest decode weight that actually produced it (\(p=0\) at \(d=d_{\min}\), fading smoothly to \(-\infty\) as \(d \to d_{\max}\)). Guarantees exact reproduction at decoded weights and prevents stale far-away n-best candidates from hallucinating fake optima!
- **Derivative-free trust-region regression (§3.1.2–3.1.3, `erdmann2015-drem.md:76-110`):** Fits a local **linear** regression surrogate on \(2(k-1)+1\) stencil points in a fresh random orthogonal basis within trust radius \(\delta\); expands/shrinks \(\delta\) on accept/reject. Quadratic models gave no improvement (§4, `erdmann2015-drem.md:174`).
- **Near-best Boltzmann smoothing (§3.3.1, `erdmann2015-drem.md:158-161`):** Smooths expected sufficient statistics over n-best candidates with \(\alpha = 1\); once depth-smoothing was active, extra spatial weight-averaging (`E_dev,robust`) gave no additional WMT15 gain (§4, `erdmann2015-drem.md:176-180`).
- **Merging replicates (§3.2.4, `erdmann2015-drem.md:148-153`):** Pools n-best lists across independent runs into one shared pseudo-decoder before final selection.
