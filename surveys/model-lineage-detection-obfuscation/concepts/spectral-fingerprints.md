# Spectral Fingerprints in Weight Space

> **Grounding:** Grounded (fetch+read of full-text extracts). Covers white-box, data-free lineage detection via singular value spectra, layer-wise spectral energy (Frobenius trace), and singular subspace alignment.

## Overview

Spectral fingerprinting treats the singular value decomposition $W = U \Sigma V^\top$ of Transformer weight matrices as an intrinsic "biometric" of model provenance. Random Matrix Theory analyses of pretrained Transformers (Staats et al., 2024) suggest that large singular values encode stable foundational structure whereas post-training updates concentrate in low-magnitude spectral components and localized subspace rotations. Two recent lines of work exploit this geometry for different goals:

1. **Transformation-invariant binary reuse detection (`wang2025-ghost-transformer`, GhostSpec):** extracts truncated singular value spectra of *invariant attention matrix products* ($W_q W_k^\top, W_v W_o$) and uses dynamic-programming layer alignment (POSA) to survive permutations, inner head scaling, pruning, merging, and MoE upcycling.
2. **Hierarchical coarse-to-fine lineage discrimination (`chen2026-spectral-lineage`, Trace + Subspace Alignment):** uses raw layer-wise Frobenius norms (`Trace`) to separate independent-origin, same-series (cross-scale), and shared-base regimes, and worst-case principal angles of top-$k$ left singular subspaces (`Subspace Alignment`) to distinguish post-training data scale and alignment algorithms within a shared base.

## wang2025-ghost-transformer

- **Primary source:** *Ghost in the Transformer: Detecting Model Reuse with Invariant Spectral Signatures* (Wang et al., AAAI 2026 / arXiv 2025) — [arXiv HTML](https://arxiv.org/html/2511.06390) · [PDF](https://arxiv.org/pdf/2511.06390)
- **Reading note:** [wang2025-ghost-transformer.md](../related-work/readings/wang2025-ghost-transformer.md)

### Mechanism

For each Transformer layer $i$, GhostSpec forms the attention invariant products $M_{qk}^{(i)} = W_q^{(i)} (W_k^{(i)})^\top$ and $M_{vo}^{(i)} = W_v^{(i)} W_o^{(i)}$ (or $W_q^\top W_k, W_o W_v$ in stored-transpose layout), computes their singular value vectors via randomized truncated SVD, truncates paired spectra to their minimum effective rank $r_{p,ij}$, and min-max normalizes them to $[0, 1]$. Two metrics compare models of potentially different depths ($N$ vs. $M$ layers):
- **`GhostSpec-mse`:** builds an $N \times M$ layerwise MSE distance matrix, finds the minimum-cost monotonic layer alignment via **POSA** (DP with gap penalty $\rho = 0.002$), and maps average path MSE through an inverted sigmoid ($\tau = 0.00371, k = 1000$).
- **`GhostSpec-corr`:** summarizes each layer by the mean of its top-$K$ normalized singular values, aligns the sequences, and computes distance correlation (`dCor`).

### Graded Effectiveness Claims

- **Binary reuse detection across fine-tuning, pruning (up to 70% unstructured & structured `Sheared-Llama`), merging, MoE upcycling (`Camelidae-8x7B`), layer expansion, and inner scaling/permutation:** **single-source** (not yet independently reproduced).
  - *Benchmark & baseline:* On 55 open-weight pairs anchored on `Llama-2-7b` and `Mistral-7B`, `GhostSpec-mse` reaches peak **F1 = 0.9867** and `GhostSpec-corr` reaches **F1 = 0.9730** (at dataset-tuned thresholds $\tau^*_{\text{mse}}=0.85, \tau^*_{\text{corr}}=0.61$), beating data-aware `QueRE`, `Logits`, `REEF` and data-free `PCS`. Maintains high similarity on `Sheared-Llama-1.3B/2.7B` (`mse = 0.8886 / 0.9045` vs. `PCS = 0.0000`), `Camelidae-8x7B` (`0.9761` vs. `PCS = 0.0204`), `Pruned-70%-Retrained` (`0.9653`), and scaled/permuted `Llama-2-7b` (`0.9761` vs. naive direct SVD `0.2585`).
- **Out-of-sample threshold transfer (3B and 32B scales):** **single-source** (small sample: 6 pairs each on `Qwen2.5-3B` and `Qwen2.5-32B`, 12/12 correct using 7B thresholds, though unrelated `MiniMA-3B` scores `GhostSpec-corr = 0.6097` vs. threshold `0.61`).
- **Resistance to adaptive spectral-divergence fine-tuning (`L_task - \lambda D_SVD`):** **single-source / unquantified** (prose-only claim on `Llama-3.2-1B-instruct` with no reported numbers or Pareto curve).

## chen2026-spectral-lineage

- **Primary source:** *Who Built This Model? Tracing LLM Lineage via Spectral Fingerprints in Weight Space* (Chen et al., 2026) — [arXiv HTML](https://arxiv.org/html/2608.07786) · [PDF](https://arxiv.org/pdf/2608.07786)
- **Reading note:** [chen2026-spectral-lineage.md](../related-work/readings/chen2026-spectral-lineage.md)

### Mechanism

Operates directly on raw per-layer weight matrices $W_c^{(l)}$ across all 7 projection types ($Q, K, V, O, \text{FFN}_{\text{UP}}, \text{FFN}_{\text{DOWN}}, \text{FFN}_{\text{GATE}}$) using two complementary metrics:
1. **`Trace` (coarse-grained):** computes the layer-wise Frobenius norm $t(W_c^{(l)}) = \sqrt{\text{tr}(W^\top W)} = \sqrt{\sum_i \sigma_i^2}$, resamples differing depths to $\max(L_a, L_b)$ via piecewise linear interpolation, and averages per-component Pearson correlation.
2. **`Subspace Alignment` (fine-grained, same-architecture shared-base only):** takes the top-$k=256$ left singular vectors $U_{c,k}^{(l)}$, forms $C_c^{(l)} = U_a^\top U_b$, averages the $J=3$ smallest singular values (worst-case principal-angle cosines), and averages the 3 lowest-similarity layers per component, then across components.

### Graded Effectiveness Claims

- **Coarse-grained separation of independent-origin (S1) vs. same-series cross-scale (S2) vs. shared-base (S3):** **single-source** (evaluated on 57 clean pairs + 57 $\sigma=10^{-4}$ Gaussian-perturbed pairs = 114 pairs; not compared against `GhostSpec` or `SELF`).
  - *Benchmark & baseline:* On S1 vs. S2 (27 vs. 10 pairs), `Trace` achieves **AUC = 0.850**, outperforming `PDF` (**0.655**) and `AWM` (**0.256**; `HuReF` is `NA` on S2). On S2 vs. S3, `Trace`, `PDF`, and `AWM` all achieve **AUC = 1.000** (max S2 `Trace` = **0.930**, min S3 `Trace` = **0.997**). Cross-series `Qwen2.5` vs `Qwen3` sits cleanly in between (mean **0.479** vs. S1 **0.311** and S2 **0.650**).
- **Fine-grained post-training discrimination (data scale & alignment algorithm) within S3:** **single-source**.
  - *Benchmark & baseline:* Where `AWM`, `HuReF`, `PDF`, and `Trace` all saturate at **0.997–1.000**, `Subspace Alignment` tracks `Llama-3.1-8B` Alpaca-SFT data scale monotonically (**0.976** at 10% $\to$ **0.935** at 25% $\to$ **0.903** at 50% $\to$ **0.889** at 100%), separates official Instruct/Thinking models (**0.184–0.823**), and separates `Qwen2.5-Math-7B` alignment algorithms (`SFT` **0.934**, `DPO` **0.957**, `RAFT-Zero` **0.961**, `PPO-Zero` **0.975**, `DPO-Zero` **0.992**).
- **Robustness to quantization, pruning, SLERP merging, and FT-distillation:** **single-source** (Appendix L, Table A8 on `Qwen2.5-7B` / `Qwen2.5-Math-7B`). `Trace` stays **0.999–1.000** across all settings, while `Subspace Alignment` drops sharply under INT4 (**0.357**), 30% unstructured pruning (**0.491**), and `DeepSeek-R1-Distill-Qwen-7B` (**0.401**), though $K$ and $V$ sub-scores remain **1.000**.

## Obfuscation & Evasion Surfaces

| Transformation / Attack | `GhostSpec` (`wang2025`) | `Trace` (`chen2026`) | `Subspace Alignment` (`chen2026`) |
|---|---|---|---|
| **Permutations ($P_E, P_{\text{FFN}}$, head perm)** | **Invariant** (algebraic cancellation in $M_{qk}, M_{vo}$; MLPs ignored) | **Invariant** ($\|P W Q\|_F = \|W\|_F$) | **Breaks (zero-loss)** — left permutation $P$ maps $U \mapsto P U$, decorrelating $U_a^\top U_b$ |
| **Orthogonal residual rotation ($R$)** | **Invariant** (singular values of $R^\top M R$ preserved) | **Invariant** (Frobenius norm orthogonally invariant) | **Breaks (zero-loss)** — left rotation $R$ rotates $U$ |
| **Inner head linear transforms ($C_1, C_2$)** | **Invariant** (cancels in $W_q^\top W_k, W_o W_v$) | **Breaks (zero-loss)** — non-orthogonal $C_1, C_2$ change $\|W_c^{(l)}\|_F$ per layer | **Breaks (zero-loss)** — alters $U$ for $Q, K, V, O$ |
| **RMSNorm / LayerNorm diagonal absorption ($\gamma_l \leftarrow \gamma_l \odot d_l, W \leftarrow W D_l^{-1}$)** | **Breaks (zero-loss, untested)** — outer $D_l^{-1}$ does *not* cancel in $W_q^\top W_k$ or $W_o W_v$, non-orthogonally distorting singular values | **Breaks (zero-loss, untested)** — layer-dependent $D_l^{-1}$ scrambles the layer-wise Frobenius norm profile $\tau_c(\theta)$ | **Breaks (zero-loss, untested)** — non-orthogonal column scaling changes left singular vectors $U$ |
| **Small Gaussian weight noise ($\sigma = 10^{-4}$)** | Untested | **Partially fragile:** S2 `Trace` collapses on `Gemma-2B/7B` (`0.6169 -> 0.0298`) and drops on `Mistral/Mixtral` (`0.8679 -> 0.4265`) | Robust on S3 (changes $\le 0.017$) |
| **Structured pruning / depth change / MoE upcycling** | **Robust** (`Sheared-Llama` 0.89–0.90, `Camelidae-8x7B` 0.98 via POSA + attention-only) | **Vulnerable** to non-uniform layer removal (linear interp, no DP); Mixtral-8x7B tested only on S2 | **Inapplicable** (requires identical shapes/depths) |
| **Unstructured pruning** | **Robust** up to 70% (`GhostSpec-mse = 0.9653`, though `corr` drops to `0.7045`) | **Robust** up to 30% (`1.000`) | **Degrades** (`0.855` at 10% $\to$ `0.491` at 30%) |
| **Quantization (INT8 / INT4)** | Untested | **Robust** (`1.000` at INT8 & INT4) | Robust at INT8 (`0.947`), **degrades** at INT4 (`0.357`) |
| **Continued pretraining** | Moderate CP (`Llemma-7B`): `mse=0.9532`, `corr=0.7595`; heavy CP untested | Untested beyond post-training | Untested beyond post-training |
| **Distillation** | Untested | FT-distillation (`DeepSeek-R1-Distill`): `0.999`; **fresh-init distillation untested** | FT-distillation drops to `0.401` (K/V still `1.000`); fresh-init inapplicable |

### Key Takeaway for Obfuscation

Both papers leave a major **exact, zero-loss obfuscation opening**: **RMSNorm/LayerNorm diagonal rescaling** ($\gamma_l \leftarrow \gamma_l \odot d_l$, $W_{q,k,v,\text{up},\text{gate}}^{(l)} \leftarrow W^{(l)} \operatorname{diag}(d_l)^{-1}$). Because this transformation acts on the *input* side of $W_q, W_k, W_v$ without touching $W_o$ or the residual stream, it is bit-for-bit functionality-preserving (up to float rounding) yet breaks GhostSpec's singular value spectra, Chen et al.'s `Trace` profile, and Chen et al.'s `Subspace Alignment` simultaneously. Furthermore, `chen2026-spectral-lineage` applies no invariant products at all, making `Trace` additionally vulnerable to layerwise scalar rescaling $(c_l W_Q, c_l^{-1} W_K)$ and `Subspace Alignment` vulnerable to simple neuron permutations.
