**Source:** *Minimum Risk Annealing for Training Log-Linear Models* — [PDF](https://aclanthology.org/P06-2101.pdf)

## 2026-12-05 — 4-neon

**Purpose:** Ground Boltzmann expected-risk optimization with temperature/entropy annealing on accumulated n-best lists for low-dimensional log-linear combinations.
**Read:** Full text (`extract/smith2006-mra/smith2006-mra.md:1-300`).

### Claims and evidence
- Optimizes expected loss \(\mathbb{E}_{p_{\gamma,\theta}}[L(y)] - T \cdot H(p_{\gamma,\theta})\) over accumulated 200-best lists via BFGS with a deterministic cooling schedule (`smith2006-mra.md:79-101`, Eq. 5–7), plus second-order Taylor expectation for nonlinear corpus metrics like BLEU/F1 (`smith2006-mra.md:132-160`).
- **Low-data generalization win (`smith2006-mra.md:207-244`, Table 1):** On 8 dense features tuned on only **200 dev sentences**, annealed minimum risk beat MERT significantly on all 3 language pairs (`p < 0.001`: Fi-En `16.43` vs `10.27`, Fr-En `27.31` vs `26.16`, De-En `21.30` vs `20.94`) and beat MERT on Slovenian parsing (`31.16` vs `22.52`, Table 2).
- **Why it generalizes better (`smith2006-mra.md:243`):** Did *not* always win on the tuning set — its gain came from **multiple low-loss near-best hypotheses per sentence** guiding \(\theta\) into a better region rather than chasing a brittle 1-best optimum; notes early-stopping cooling (`T > 0`) as a direct regularizer (`smith2006-mra.md:114`).
- **Scale-invariance note (`smith2006-mra.md:96`):** Without entropy penalty or pinned base weight, \(\gamma \cdot \theta\) is redundant.
