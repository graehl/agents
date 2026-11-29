# Directional Provenance & Witness-Based Lineage Orientation

> **Grounding:** Grounded (fetch+read of full-text extract). Covers Stage-2 family-internal directional provenance: orienting parent–child edges, identifying the family root, separating parent–child from sibling pairs, and ordering sequential fine-tuning chains.

## Overview

Most weight-space, representation-based, and behavioral lineage detectors solve **Stage 1 (family detection)**: given two checkpoints $A$ and $B$, decide whether they are related. Because their similarity scores are symmetric ($S(A, B) = S(B, A)$), they cannot tell *which* checkpoint is the ancestor and which is the descendant. **Directional provenance (Stage 2)** assumes an upstream Stage-1 step has already grouped same-family checkpoints $\mathcal{F}$ sharing a common architecture and aligned parameter space, and recovers the direction of derivation.

Whereas earlier Stage-2 methods rely on global per-checkpoint scalar heuristics—such as lower parameter norm (`Neural Phylogeny`, Yu & Wang 2025) or kurtosis outlier monotonicity (`MoTHer`, Horwitz et al. 2025)—witness-based geometry uses a **third same-family checkpoint $W$** as a local reference to expose an anchor-conditioned directional asymmetry in high-dimensional weight-update space.

## li2026-witness-overlap

- **Primary source:** *Witness Overlap: Directional Provenance Inside Open-Weight Model Families* (Li et al., 2026) — [arXiv HTML](https://arxiv.org/html/2609.31784) · [PDF](https://arxiv.org/pdf/2609.31784)
- **Reading note:** [li2026-witness-overlap.md](../related-work/readings/li2026-witness-overlap.md)

### Mechanism

Given a candidate pair $(A, B)$ and a third same-family witness $W \in \mathcal{F} \setminus \{A, B\}$, Witness Overlap forms the outgoing weight deltas from anchor $A$: $\Delta_{AB}^{(\ell)} = W_B^{(\ell)} - W_A^{(\ell)}$ and $\Delta_{AW}^{(\ell)} = W_W^{(\ell)} - W_A^{(\ell)}$ across all 2D dense projection tensors $\ell$ (excluding embeddings, `lm_head`, and normalization weights). It measures delta alignment via either:
1. **Frobenius cosine** $\mathrm{overlap}_{\cos}^{(\ell)}(A; B, W) = \frac{\langle \Delta_{AB}^{(\ell)}, \Delta_{AW}^{(\ell)} \rangle_F}{\|\Delta_{AB}^{(\ell)}\|_F \|\Delta_{AW}^{(\ell)}\|_F}$, or
2. **SVD top-$k{=}16$ right-singular subspace overlap** $\mathrm{overlap}_{\mathrm{svd}}^{(\ell)}(A; B, W) = \frac{1}{k} \| V_{AW}^{(\ell)\top} V_{AB}^{(\ell)} \|_F^2$.

Scores are averaged within each projection block role and then across roles. When $A$ is the parent $p$ and $B, W$ are independently fine-tuned descendants ($\theta_i = \theta_p + u_i, \theta_j = \theta_p + u_j$), outgoing updates $u_i, u_j$ are nearly orthogonal in high dimensions (low overlap: empirical LLM mean **0.0232** cosine / **0.0725** SVD). When anchored at child $i$, both deltas ($-u_i$ and $u_j - u_i$) share the reverse update component $-u_i$ (high overlap: empirical LLM mean **0.5527** cosine / **0.3961** SVD). **Proposition 4.1** proves that for Frobenius cosine, $C(i; p, j) > C(p; i, j)$ holds if and only if:

$$\rho < \frac{\lambda}{2} = \frac{\|u_i\|}{2\|u_j\|}$$

where $\rho = C(p; i, j)$ is the cosine alignment between child and witness updates. The lower-overlap anchor is predicted as the parent; the checkpoint with the lowest mean overlap over all witness pairs is predicted as the root; $\min\{s_A, s_B\}$ separates parent–child (low–high) from sibling (high–high) pairs via a calibrated threshold; and sorting by average overlap to a known base orders sequential SFT chains.

### Graded Effectiveness Claims

All results below are **single-source** (evaluated on 176 LLM checkpoints from 16 HuggingFace families, 16 VLM checkpoints from 4 families, and 20 Diffusion checkpoints from 5 families; lineage labels derived from HuggingFace model-card metadata):

- **Root identification (training-free):** `Witness Overlap (SVD top-k=16)` reaches **100.0%** (16/16) LLM, **100.0%** (4/4) VLM, and **80.0%** (4/5) Diffusion; `Frobenius cosine` reaches **93.8%** (15/16) LLM, **100.0%** VLM, and **80.0%** Diffusion. Strongly outperforms `L2 medoid` (**81.3% / 75.0% / 60.0%**), `Neural Phylogeny (norm)` (**18.8% / 0.0% / 20.0%**), and `MoTHer` (**18.8% / 25.0% / 60.0%**).
- **Parent–child orientation (training-free):**
  - At $N_w = 1$ witness: `Frobenius cosine` reaches **95.3%** LLM combined (**96.2%** SFT, **91.4%** RLHF), **100.0%** VLM, **85.0%** Diffusion; `SVD` reaches **93.5%** LLM (**95.2%** SFT, **86.4%** RLHF), **87.5%** VLM, **90.0%** Diffusion—beating `Neural Phylogeny (norm)` (**76.9% / 50.0% / 50.0%**) and `MoTHer kurtosis` (**74.4% / 68.8% / 70.0%**).
  - Witness pooling ($N_w = 1 \to 3 \to \text{all}$ on LLMs): lifts `SVD` from **94.1% $\to$ 97.9% $\to$ 100.0%** and `cosine` from **95.6% $\to$ 97.9% $\to$ 99.4%**.
- **Sibling vs. parent–child discrimination (supervised calibration via leave-one-family-out logistic regression, $N_w = 1$):** `Frobenius cosine` reaches **0.898 AUROC / 82.4% bal. acc.** (LLM), **0.903 / 79.9%** (VLM), **0.855 / 80.3%** (Diffusion); `SVD` is weaker (**0.780 / 68.6%** on LLM).
- **Single-chain ordering (training-free, known base):** Recovers **5/5** controlled 3-step SFT chains (`base -> MMLU -> UltraChat -> PubMedQA`).
- **Robustness to perturbations:**
  - *Single Stage-1 false positive:* **100%** root ID (22/22) and all-witness direction (220/220) when injecting 1 `Llama-3-8B` into `Mistral-7B` or vice versa.
  - *Same-family TIES/SLERP merges:* **95.70%–97.03%** ($N_w=1$) and **97.50%–100%** ($N_w=\text{all}$) root-to-merge orientation.
  - *INT8 quantization:* **3/3** roots and **37/37** all-witness directions when all checkpoints are quantized (**97.0%** cosine / **93.1%** SVD at $N_w=1$); child-only INT8 raises $N_w=1$ accuracy to **99.25%**.
  - *Child-only Gaussian noise ($\alpha \le 10$) and child-only magnitude pruning ($\le 50\%$):* stable or accuracy-increasing (shared child-side residual amplifies child-anchor overlap).
  - *All-descendant magnitude pruning (GPT-2):* **degrades severely** — at 10% sparsity, cosine drops to **50.0%** ($N_w=\text{all}$) while SVD holds **70.0%**; at 30%–50% sparsity, cosine collapses to **17.8%–20.0%** and SVD drops to **41.1%–50.0%** (30%) and **17.8%–20.0%** (50%).

## Obfuscation & Evasion Surfaces

| Transformation / Attack | Effect on Witness Overlap | Notes / Mechanism |
|---|---|---|
| **Permutations ($P_E, P_{\text{FFN}}$), orthogonal rotations, inner scaling ($C_1, C_2$), RMSNorm scaling** | **Breaks parameter alignment** (untested) | Requires elementwise $W_B - W_A$ in a shared aligned coordinate space. Note a subtle asymmetry: applying a gauge transform *only to the child* creates a huge orthogonal residual that actually *amplifies* child-anchor overlap if the child stays in the Stage-1 family—so gauge transforms work primarily by defeating Stage-1 weight-aligned screening, or by transforming the *parent*/family inconsistently. |
| **Exploiting the $\rho \ge \lambda/2$ failure boundary (small child update or witness-aligned fine-tuning)** | **Reverses orientation** (observed in 73/1542 natural LLM cosine triplets, e.g., 34/182 in `SmolLM2-135M`) | **Exact geometric evasion:** if a descendant makes a small update ($\|u_i\| \ll \|u_j\|$) or trains on data/recipes strongly correlated with another public descendant ($\rho$ large), $\rho \ge \lambda/2$ flips the predicted parent–child direction. |
| **All-descendant magnitude pruning (10%–50%)** | **Breaks** (cosine collapses to 50% at 10% and 18%–20% at 30%–50%; SVD to 18%–20% at 50%) | Shared pruning-toward-zero delta creates high parent-anchor correlation across pruned descendants. |
| **Child-only noise / INT8 / pruning** | **Does NOT evade** (strengthens child-anchor signal) | Child-only residuals enter both child-anchored deltas ($\Delta_{ip}, \Delta_{ij}$), making the child *easier* to identify as descendant. |
| **Structured pruning, layer expansion, MoE upcycling, cross-architecture distillation** | **Inapplicable / breaks** | Elementwise $W_B^{(\ell)} - W_A^{(\ell)}$ is undefined when tensor shapes or layer counts differ. |
| **Private / isolated release (no public witness $W$)** | **Inapplicable** (must abstain) | Cannot orient $(A, B)$ without at least one third same-family checkpoint. |
| **Continued pretraining** | Untested at large scale (likely stays child-side unless $\rho$ is large) | Large norm $\|u_i\|$ increases $\lambda = \|u_i\|/\|u_j\|$, which makes $\rho < \lambda/2$ *easier* to satisfy—so heavy continued pretraining alone does not invert direction. |
| **Cross-family merges** | **Inapplicable** (explicitly outside scope) | Violates shared-root update geometry. |

## Open Questions & Related Concepts

- **Stage-1 coupling:** Because Witness Overlap relies on Stage 1 to form $\mathcal{F}$ and requires coordinate-aligned dense weights, any Stage-1 obfuscation (such as gauge transforms or architecture edits; see [weight-invariants.md](weight-invariants.md) and [spectral-fingerprints.md](spectral-fingerprints.md)) prevents Witness Overlap from being invoked unless the auditor first solves weight alignment (e.g., git re-basin / permutation matching).
- **Multi-generation DAGs:** Beyond 3-step sequential SFT chains with a known root, full arbitrary-DAG recovery (multi-branch grandchildren, merges with unknown contributors) remains open.
