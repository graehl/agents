**Source:** *Minimum Error Rate Training in Statistical Machine Translation* — [PDF](https://aclanthology.org/P03-1021.pdf)

## 2026-12-05 — 4-neon

**Purpose:** Ground original MERT, iterative n-best accumulation, and Och's smoothed vs. unsmoothed error comparison.
**Read:** Full text (`extract/och2003-mert/och2003-mert.md:1-255`).

### Claims and evidence
- Introduces exact 1D upper-envelope line minimization on the piecewise-constant corpus error surface (`och2003-mert.md:107-137`) and the iterative decode → accumulate n-best → re-optimize outer loop (200-best, ~5–7 iterations; `och2003-mert.md:147-149`).
- Also defines the Boltzmann smoothed error count \(\sum_{s,k} E(e_{s,k}) p(e_{s,k} \mid f)^\alpha / \sum_{k'} p^\alpha\) (`Eq. 7`, `och2003-mert.md:98-105`, Fig. 1 with \(\alpha = 3\)): visually far smoother with fewer local optima, and matched unsmoothed MERT on 8 features (`mWER 68.2%` vs `68.3%`, Table 3).
- Explicitly warns in §9 (`och2003-mert.md:225-228`) that optimizing unsmoothed error directly over more parameters risks overfitting and metric gaming (e.g., mWER vs BLEU length shifts, `22.9k` vs `28.0k` words in Table 3).
