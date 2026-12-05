**Source:** *Regularization and Search for Minimum Error Rate Training* — [PDF](https://aclanthology.org/W08-0304.pdf)

## 2026-12-05 — 4-neon

**Purpose:** Ground plateau-window regularization and random search directions for MERT.
**Read:** Full text (`extract/cer2008-reg-mert/cer2008-reg-mert.md:1-264`).

### Claims and evidence
- **Plateau smoothing (§3.2, Fig. 3, Table 4, `cer2008-reg-mert.md:166-179, 213-236`):** Replaces each 1D MERT plateau score with the `avg` or `max` loss over a window of 3–7 adjacent plateaus along the search line, discounting narrow spurious pits.
- On NIST Zh→En (MT02 dev → MT03/MT05 test, 100-best lists): plain coordinate MERT gets `30.78 / 29.58` test BLEU; window-3 `max` regularization jumps to **`31.93 / 30.33`** (+1.15 / +0.75 BLEU, `p < 0.01`), and window-5 `avg` Powell jumps from `30.69 / 29.78` to `31.78 / 30.33`.
- **Crucial explanation (`cer2008-reg-mert.md:235`):** Regularization improved *dev* BLEU too (`30.97 → 31.54`) because MERT optimizes over stale cached n-best lists, so generalizing from the cached n-best to the next real decode is itself a generalization problem!
- **Random Gaussian directions (`d ~ N(0,1)`, §3.1, Table 3):** Beat both Powell and coordinate descent (`31.75 / 30.19`, `p = 0.002 / 0.005`) because global 1D line jumps violate Powell's local quadratic curvature assumptions; adding 1D window smoothing on top of random directions gave no reliable further gain (`cer2008-reg-mert.md:233`).
- **Acknowledged limit (`cer2008-reg-mert.md:174, 241`):** 1D line-window smoothing depends on the approach direction — motivating isotropic multi-D perturbation-ball / Boltzmann smoothing.
