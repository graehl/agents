**Source:** *Regularized Minimum Error Rate Training* — [PDF](https://aclanthology.org/D13-1201.pdf)

## 2026-12-05 — 4-neon

**Purpose:** Ground scale-invariant L2/L0 regularization and expected-metric gradient direction finding for MERT.
**Read:** Sections 1–7 (`extract/galley2013-reg-mert/galley2013-reg-mert.md:1-264`).

### Claims and evidence
- **Scale-invariance trap (§3, `galley2013-reg-mert.md:29, 83-90`):** Standard \(\|w\|_2^2\) fails with MERT because scaling \(w \to \epsilon w\) leaves argmax unchanged while driving the penalty to 0. Fixes: (v1) anchor-centered \(\|w - w_0\|_2^2\) toward a safe low-D baseline \(w_0\); (v2) pinning one coordinate \(w_1 = 1\) (which matches ASR/MT decoding where base model weight = 1!); (v3) L1-normalized \(w/\|w\|_1\); or scale-invariant L0.
- **Exact piecewise-quadratic line search (§3.1, `galley2013-reg-mert.md:91-116`):** Adding L2 keeps the exact same upper-envelope breakpoints as Och 2003, with a closed-form vertex \(\gamma = -w_t^\top d_t / \|d_t\|^2\) per segment.
- **Expected-BLEU gradient direction finder (§4, `galley2013-reg-mert.md:120-167`):** Computes the first-order Taylor gradient of Boltzmann expected BLEU (cosine > 0.99 with finite-diff / 2nd-order) as the line-search direction, with annealed sharpness \(\mu: 0.01 \to 1000\). Recovers ground-truth \(w^*\) to cosine > 0.999 in 1000-D synthetic tests where coordinate/Powell/random directions fail (`galley2013-reg-mert.md:207-214`).
- **Results (Tables 2–3, `galley2013-reg-mert.md:219-260`):** `L2 MERT (v1: ||w - w_0||)` beats unregularized MERT by +0.5–0.8 test BLEU on 224–3601 features (Zh-En, Fi-En, Ar-En) and ties/edges PRO.
