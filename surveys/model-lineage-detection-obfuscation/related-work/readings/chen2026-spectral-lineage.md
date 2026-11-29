**Source:** *Who Built This Model? Tracing LLM Lineage via Spectral Fingerprints in Weight Space* — [PDF](https://arxiv.org/pdf/2608.07786) · [arXiv](https://arxiv.org/abs/2608.07786)

## 2026-11-29 — Gemini 4 Neon

- **Purpose:** Surveying base-model lineage detection and obfuscation feasibility.
- **Read scope:** Full paper including main text (§1–§6) and Appendices A–L (`extract/chen2026-spectral-lineage/html/2608.07786.md:1-1851`).

### What the paper claims

1. **Hierarchical 3-regime lineage formulation ("LLM Biometrics"):**
   - Evaluates **>110 open-weight LLM pairs** (57 clean pairs across 3 regimes + 57 Gaussian-noise-perturbed copies at $\sigma = 10^{-4}$): **S1 independent-origin** (27 pairs across Qwen2.5, LLaMA-2/3.1, Mistral, Gemma, Yi, Falcon, DeepSeek), **S2 same-series** (10 cross-scale pairs within Qwen2.5, Qwen3, Gemma, Pythia, Falcon, Mistral/Mixtral, LLaMA-2), and **S3 shared-base** (20 post-trained pairs spanning data-scale and algorithmic variants) (`extract/chen2026-spectral-lineage/html/2608.07786.md:39-55`, `440-597`).
   - Also tests 4 intermediate cross-series pairs (`Qwen2.5` vs `Qwen3`), obtaining mean `Trace = 0.479` (range **0.310–0.588**), between S1 mean (**0.311**) and S2 mean (**0.650**) (`extract/chen2026-spectral-lineage/html/2608.07786.md:203`, `1307-1321`).

2. **Coarse-grained metric — `Trace` (spectral energy profile):**
   - For each layer $l$ and component $c \in \{Q, K, V, O, \text{FFN}_{\text{UP}}, \text{FFN}_{\text{DOWN}}, \text{FFN}_{\text{GATE}}\}$, computes Frobenius norm $t(W_c^{(l)}) = \sqrt{\text{tr}(W^\top W)} = \sqrt{\sum_i \sigma_i^2}$, resamples layer sequences to $\max(L_a, L_b)$ via piecewise linear interpolation, and averages per-component Pearson correlation (`extract/chen2026-spectral-lineage/html/2608.07786.md:136-175`).
   - **Adjacent-regime AUC (Table A4):**
     - **S1 vs. S2:** `Trace = 0.850`, beating `PDF = 0.655` and `AWM = 0.256` (`HuReF` is `NA` on S2 due to depth mismatch) (`extract/chen2026-spectral-lineage/html/2608.07786.md:1291-1301`).
     - **S2 vs. S3:** `Trace = 1.000`, `PDF = 1.000`, `AWM = 1.000`; highest S2 `Trace` is **0.930** (`Pythia-1.4B vs 2.8B`, `0.9298`) while lowest S3 `Trace` is **0.997** (`extract/chen2026-spectral-lineage/html/2608.07786.md:1021`, `1295-1301`).

3. **Fine-grained metric — `Subspace Alignment` (directional geometry within S3):**
   - For scale-aligned shared-base pairs, takes top-$k=256$ left singular vectors $U_{c,k}^{(l)}$, forms $C_c^{(l)} = U_a^\top U_b$, averages the $J=3$ smallest singular values (worst-case principal-angle cosines), then averages the 3 lowest-similarity layers per component and averages across components (`extract/chen2026-spectral-lineage/html/2608.07786.md:235-267`, `1455-1511`).
   - **Data-scale sensitivity (Table 2):** While `AWM`, `HuReF`, `PDF`, and `Trace` all saturate at **0.997–1.000**, `Subspace Alignment` separates official post-trained variants (`Qwen2.5-7B-Instruct`: **0.823**, `Qwen2.5-14B-Instruct`: **0.632**, `Qwen3-4B-Instruct`: **0.208**, `Qwen3-4B-Thinking`: **0.184**, `Llama-3.1-8B-Instruct`: **0.814**) and monotonically tracks controlled `Llama-3.1-8B` Alpaca-SFT data scale: **0.976** (10%) $\to$ **0.935** (25%) $\to$ **0.903** (50%) $\to$ **0.889** (100%) (`extract/chen2026-spectral-lineage/html/2608.07786.md:275-288`).
   - **Algorithmic sensitivity (Fig. 9 & Table A7):** On `Qwen2.5-Math-7B`, `Subspace Alignment` distinguishes `SFT` (**0.934**), `DPO` (**0.957**), `RAFT-Zero` (**0.961**), `PPO-Zero` (**0.975**), and `DPO-Zero` (**0.992**); $K$ and $V$ projections remain near 1.0 while $Q$ (especially under PPO) and FFN (under RAFT) diverge most (`extract/chen2026-spectral-lineage/html/2608.07786.md:295-297`, `1727-1785`). On `Qwen3-14B` UniReason variants, `Subspace Alignment` is **0.356–0.360** (`extract/chen2026-spectral-lineage/html/2608.07786.md:1787-1821`).

4. **Transformation robustness (Appendix L, Table A8, `Qwen2.5-7B` & `Qwen2.5-Math-7B`):**
   - `Trace` stays at **0.999–1.000** across INT8/INT4 quantization, 10%–30% unstructured magnitude pruning, SLERP merging, and `DeepSeek-R1-Distill-Qwen-7B` data distillation (`extract/chen2026-spectral-lineage/html/2608.07786.md:1835-1849`).
   - `Subspace Alignment` remains high for INT8 (**0.947**) and SLERP merge (**0.965–0.978**), but drops sharply for INT4 (**0.357**), 20%–30% pruning (**0.679 $\to$ 0.491**), and data distillation (**0.401**)—though $K$ and $V$ sub-scores remain **1.000** across every row (`extract/chen2026-spectral-lineage/html/2608.07786.md:1839-1849`).

### Implications for detection and obfuscation/evasion

- **What it is invariant to:**
  - `Trace` (Frobenius norm per layer + Pearson correlation) is invariant to: (i) *orthogonal* transformations and permutations of rows/columns of $W_c^{(l)}$ (since $\|U W V^\top\|_F = \|W\|_F$); (ii) uniform positive scalar rescaling across all layers of a component (removed by Pearson correlation); and (iii) uniform depth scaling via linear interpolation. Empirically very stable under INT4/INT8 quantization, up to 30% unstructured pruning, SLERP merging, and fine-tuning-based distillation (`DeepSeek-R1-Distill-Qwen-7B` initialized from `Qwen2.5-Math-7B`).
  - `Subspace Alignment` is invariant to right-multiplication by orthogonal matrices ($W \mapsto W R$ leaves left singular vectors $U$ unchanged) and positive scalar rescaling of $W$.

- **What breaks it or remains untested (obfuscation openings):**
  1. **Zero invariance to non-orthogonal layerwise scaling (breaks `Trace` with zero utility loss):** Because `Trace` computes Frobenius norms of *individual* raw matrices $W_c^{(l)}$ (not invariant products $W_Q W_K^\top$ or $W_V W_O$), multiplying $W_Q^{(l)}$ by an arbitrary layer-dependent factor $c_l$ and $W_K^{(l)}$ by $c_l^{-1}$ (or $W_V^{(l)}$ by $c_l$ and $W_O^{(l)}$ by $c_l^{-1}$, or absorbing diagonal scales into RMSNorm $\gamma_l$) preserves model outputs identically while scrambling the layer-wise norm curve $\tau_c(\theta)$ and collapsing Pearson correlation!
  2. **Zero invariance to left-side permutations / orthogonal rotations (breaks `Subspace Alignment` with zero utility loss):** Left-multiplying $W_c^{(l)}$ by a permutation or orthogonal matrix $P$ (e.g., global residual permutation $P_E$, FFN hidden permutation $P_{\text{FFN}}$, or head-space rotation $C_1, C_2$) maps $U_{c,k}^{(l)} \mapsto P U_{c,k}^{(l)}$, completely decorrelating $U_a^\top U_b$.
  3. **Surprising sensitivity of `Trace` to tiny Gaussian noise on some families:** Under $\sigma = 10^{-4}$ noise, `Gemma-2B vs Gemma-7B` `Trace` collapses from **0.6169 to 0.0298**, `Mistral-7B-v0.3 vs Mixtral-8x7B` drops from **0.8679 to 0.4265**, and `Pythia-1.4B vs 2.8B` drops from **0.9298 to 0.6465** (`extract/chen2026-spectral-lineage/html/2608.07786.md:1001-1045`). (Note also a notation discrepancy: Appendix B.3 line 595 specifies $\sigma = 0.0001$, whereas Table A1/A2/A3/A7 captions print $\sigma^2 = 10^{-4}$.)
  4. **Non-uniform depth edits & structural pruning:** `Trace` uses naive linear interpolation across layer indices (no DP alignment like GhostSpec's POSA), and `Subspace Alignment` requires identical shapes/depths.
  5. **Distillation from scratch untested:** The "distillation" row in Table A8 (`DeepSeek-R1-Distill-Qwen-7B` vs `Qwen2.5-Math-7B`) is *fine-tuning* of the base checkpoint on teacher traces (shared initialization), not distillation into a freshly initialized student.

### What the paper does not show & leads worth fetching

- **Limitations / gaps:** No adversarial/functionality-preserving transform evaluation (no permutation, rotation, or scaling attacks); no comparison against `GhostSpec` or `SELF` despite citing both in §2 (`extract/chen2026-spectral-lineage/html/2608.07786.md:69`); small S2 sample size (10 clean pairs); no structured pruning or upcycling robustness tests; no explanation for why `Gemma` and `Mixtral` `Trace` scores collapse under tiny Gaussian noise.
- **Leads worth fetching:**
  - `yoon2025-pdf` (Yoon et al., *Intrinsic Fingerprint of LLMs*, arXiv:2507.03014) — the `PDF` layer-std correlation baseline that `Trace` directly improves upon.
  - `zeng2025-awm` (Zeng et al., *AWM*, arXiv:2510.06738) — CKA + Hungarian matching baseline.
  - `kaushik2025-universal-subspace` (Kaushik et al., *The Universal Weight Subspace Hypothesis*, arXiv:2512.05117) — relevant to whether independently trained models share low-rank subspaces.
  - `shuttleworth2024-lora-intruder` (Shuttleworth et al., *LoRA vs Full Fine-Tuning: An Illusion of Equivalence*, arXiv:2410.21228) — intruder dimensions in singular vectors under LoRA vs full FT.
