**Source:** *Witness Overlap: Directional Provenance Inside Open-Weight Model Families* — [PDF](https://arxiv.org/pdf/2609.31784) · [arXiv](https://arxiv.org/abs/2609.31784)

## 2026-11-29 — Gemini 4 Neon

- **Purpose:** Surveying base-model lineage detection and obfuscation feasibility.
- **Read scope:** Full paper including main text (§1–§6) and Appendices A–N (`extract/li2026-witness-overlap/html/2609.31784.md:1-1452`).

### What the paper claims

1. **Problem & core geometric insight (Stage-2 directional provenance):**
   - Existing weight/representation/behavioral provenance detectors (Stage 1) are largely symmetric and cannot tell *which* checkpoint came first. Given a same-family set $\mathcal{F}$ (same architecture, aligned parameter space), **Witness Overlap** uses a third same-family checkpoint $W$ as a witness and compares outgoing weight deltas $\Delta_{AB}^{(\ell)} = W_B^{(\ell)} - W_A^{(\ell)}$ and $\Delta_{AW}^{(\ell)} = W_W^{(\ell)} - W_A^{(\ell)}$ over 2D dense projection tensors (excluding embeddings, `lm_head`, and norm weights) (`extract/li2026-witness-overlap/html/2609.31784.md:53-62`).
   - Two prompt-free, training-free statistics: **Frobenius cosine** $\mathrm{overlap}_{\cos}$ and **SVD top-$k{=}16$ right-singular subspace overlap** $\mathrm{overlap}_{\mathrm{svd}}$ (`extract/li2026-witness-overlap/html/2609.31784.md:69-89`).
   - **Proposition 4.1 (exact sufficient & necessary condition for Frobenius cosine):** For $\theta_i = \theta_p + u_i, \theta_j = \theta_p + u_j$, child-anchor overlap exceeds parent-anchor overlap ($C(i; p, j) > C(p; i, j)$) if and only if
     $$\rho < \frac{\lambda}{2} = \frac{\|u_i\|}{2\|u_j\|}$$
     where $\rho = C(p; i, j)$ is update alignment between child and witness (`extract/li2026-witness-overlap/html/2609.31784.md:179-197`; SVD analog in Prop. C.1, `584-718`). Across LLM triplets, empirical median $\rho / \lambda = 8.08 \times 10^{-4} \ll 0.5$, and mean parent-anchor vs. child-anchor overlap is **0.0232 vs. 0.5527** (cosine) and **0.0725 vs. 0.3961** (SVD) (`extract/li2026-witness-overlap/html/2609.31784.md:312`, `906-944`).

2. **Main results across 176 LLM checkpoints (16 families), 16 VLM checkpoints (4 families), and 20 Diffusion checkpoints (5 families):**
   - **Task 1 — Root identification (Table 1):** `Witness Overlap (SVD)` reaches **100.0%** (16/16) LLM, **100.0%** (4/4) VLM, **80.0%** (4/5) Diffusion; `Frobenius cosine` reaches **93.8%** (15/16) LLM, **100.0%** VLM, **80.0%** Diffusion. Beats `L2 medoid` (**81.3% / 75.0% / 60.0%**), `Neural Phylogeny (norm)` (**18.8% / 0.0% / 20.0%**), and `MoTHer` (**18.8% / 25.0% / 60.0%**) (`extract/li2026-witness-overlap/html/2609.31784.md:219-225`, `242`).
   - **Task 2 — Parent–child orientation at $N_w = 1$ (Table 2):** `Frobenius cosine` achieves **95.3%** LLM combined (**96.2%** SFT, **91.4%** RLHF), **100.0%** VLM, **85.0%** Diffusion; `SVD` achieves **93.5%** LLM (**95.2%** SFT, **86.4%** RLHF), **87.5%** VLM, **90.0%** Diffusion. Beats `Neural Phylogeny (norm)` (**76.9% / 50.0% / 50.0%**) and `MoTHer kurtosis` (**74.4% / 68.8% / 70.0%**) (`extract/li2026-witness-overlap/html/2609.31784.md:231-236`, `246`).
   - **Witness pooling ($N_w$ ablation):** On LLMs, pooling from $N_w=1 \to 3 \to \text{all}$ lifts `SVD` from **94.1% $\to$ 97.9% $\to$ 100.0%** and `cosine` from **95.6% $\to$ 97.9% $\to$ 99.4%** (`extract/li2026-witness-overlap/html/2609.31784.md:336`).
   - **Task 3 — Pair-type discrimination (parent-child vs. sibling, $N_w=1$, leave-one-family-out logistic regression on $\min\{s_A, s_B\}$, Table 3):** Not training-free. `Frobenius cosine` gets **0.898 AUROC / 82.4% bal. acc.** on LLM, **0.903 / 79.9%** on VLM, **0.855 / 80.3%** on Diffusion; `SVD` is weaker (**0.780 / 68.6%** on LLM) (`extract/li2026-witness-overlap/html/2609.31784.md:270-290`).
   - **Task 4 — Single-chain ordering:** Correctly recovers all **5/5** controlled sequential SFT chains (`base -> MMLU -> UltraChat -> PubMedQA`) via monotonically increasing average Frobenius-cosine overlap $s_{\text{chain}}(A)$ (`extract/li2026-witness-overlap/html/2609.31784.md:294`).

3. **Stress tests (Stage-1 contamination, merges, INT8 quantization, pruning, noise):**
   - **Stage-1 false positive (Appendix B):** Injecting 1 unrelated architecture-compatible checkpoint (`Llama-3-8B` into `Mistral-7B` or vice versa, 22 pools) keeps **22/22 (100%)** root ID and **220/220 (100%)** all-witness direction (**97.50%** cosine / **96.09%** SVD at $N_w=1$) (`extract/li2026-witness-overlap/html/2609.31784.md:425-432`).
   - **Same-family merges (Appendix H, Table 7):** TIES and SLERP merges of two children are placed on the descendant side of the root at **96.88%–97.03%** (TIES) and **95.70%–96.56%** (SLERP) for $N_w=1$, rising to **100%** (TIES both, SLERP SVD) and **97.50%–98.13%** (SLERP cosine) for all witnesses (`extract/li2026-witness-overlap/html/2609.31784.md:832-841`).
   - **INT8 quantization (Appendix I, Tables 8–9):** All-checkpoint INT8 retains **3/3** roots, **37/37** all-witness directions, and **97.0%** cosine / **93.1%** SVD at $N_w=1$; child-only INT8 actually *increases* $N_w=1$ accuracy from **94.00%/91.38%** to **99.25%** (because the child-only quantization residual enters both child-anchored deltas) (`extract/li2026-witness-overlap/html/2609.31784.md:849-875`).
   - **Child Gaussian noise (Appendix M, Table 15):** Adding isotropic noise $\alpha \in [0.1, 10]$ times $\|u_\ell\|_F$ to the child never reduces accuracy and pushes it to **100%** at $\alpha \ge 5$ for the same shared-residual reason (`extract/li2026-witness-overlap/html/2609.31784.md:1145-1158`).
   - **Magnitude pruning (Appendix L, Tables 12–14, GPT-2):** Child-only pruning stays at **80.0%** ($N_w=1$) and **100.0%** ($N_w=\text{all}$) up to 50% sparsity. Half-descendant pruning at 50% drops to **62.2%–64.4%** ($N_w=1$) / **80.0%** ($N_w=\text{all}$). **All-descendant pruning collapses both methods:** at 10% sparsity, cosine drops to **53.3%** ($N_w=1$) / **50.0%** ($N_w=\text{all}$) while SVD holds **77.8% / 70.0%**; at 30%–50%, cosine collapses to **17.8%–20.0%** and SVD drops to **41.1%–50.0%** (30%) and **17.8%–20.0%** (50%) (`extract/li2026-witness-overlap/html/2609.31784.md:1050-1105`).

### Implications for detection and obfuscation/evasion

- **What Witness Overlap is robust to:**
  - Single-checkpoint perturbations on the descendant (Gaussian noise, child-only INT8 quantization, child-only unstructured magnitude pruning up to 50%) actually *reinforce* the child-anchor asymmetry because any child-specific residual is shared by both child-anchored deltas.
  - Same-family TIES/SLERP merges, all-checkpoint INT8 quantization, and single-checkpoint Stage-1 contamination.

- **What breaks Witness Overlap or remains untested (obfuscation openings):**
  1. **Zero invariance to gauge transformations (permutations, rotations, scaling):** Witness Overlap computes elementwise differences $W_B - W_A$ and explicitly requires a shared, aligned parameter space (`extract/li2026-witness-overlap/html/2609.31784.md:370`). Any functionality-preserving permutation ($P_E, P_{\text{FFN}}$), orthogonal rotation, or scaling ($C_1, C_2$, RMSNorm absorption) destroys coordinate alignment. (If applied only to a child, it breaks Stage-1 weight-aligned screening or creates a massive orthogonal shift; if applied to the *parent* or inconsistently across checkpoints, it breaks directionality.)
  2. **Exact geometric failure regime ($\rho \ge \lambda/2$):** Proposition 4.1 provides a direct recipe for reversing parent–child orientation: if a child update is small relative to a witness ($\eta = \|u_j\|/\|u_i\| = 1/\lambda$ large) or strongly aligned with the witness ($\rho$ large, e.g., fine-tuned on similar data/recipes), orientation flips! In the natural HF corpus, **73/1542** cosine triplets (34/182 in `SmolLM2-135M`) and **100/1542** SVD triplets fail for exactly this reason (`extract/li2026-witness-overlap/html/2609.31784.md:340`, `962-1039`).
  3. **All-descendant magnitude pruning:** Applying 10%–30% unstructured pruning across descendants creates a shared pruning-induced delta pointing toward zero, causing Frobenius cosine orientation to collapse to **50%** (10% sparsity) and **17.8%–20%** (30%–50% sparsity), and SVD to **17.8%–20%** at 50% (`extract/li2026-witness-overlap/html/2609.31784.md:1092-1105`).
  4. **Structural / architectural changes:** Layer pruning, expansion, width pruning, dense-to-MoE upcycling, and cross-architecture distillation make $W_B^{(\ell)} - W_A^{(\ell)}$ undefined.
  5. **Witness availability & isolated pairs:** Cannot orient a pair $(A, B)$ when no third same-family checkpoint is publicly available; must abstain (`extract/li2026-witness-overlap/html/2609.31784.md:366`).

### What the paper does not show & leads worth fetching

- **Limitations / gaps:** Ground-truth lineage labels come from HuggingFace model-card metadata rather than verified training logs (`extract/li2026-witness-overlap/html/2609.31784.md:211`); no adversarial tampering/evasion tests (explicitly deferred, `374`); no INT4 quantization or structured pruning; no cross-family merges or multi-branch DAG reconstruction beyond simple 3-step chains; sibling vs. parent-child accuracy remains modest (**82.4%** balanced accuracy, supervised threshold).
- **Leads worth fetching:**
  - `horwitz2025-mother` (Horwitz et al., *Unsupervised Model Tree Heritage Recovery*, ICLR 2025) — kurtosis-based directional tree recovery baseline.
  - `yu2025-neural-phylogeny` (Yu & Wang, *Neural Phylogeny: Fine-Tuning Relationship Detection Among Neural Networks*, ICLR 2025) — norm-based and learned directional baselines.
  - `nikolic2025-provenance` (Nikolic et al., *Model Provenance Testing for Large Language Models*, NeurIPS 2025) — Stage-1 black-box hypothesis-testing baseline (99.32% precision / 91.25% recall on this paper's 176 LLMs, `extract/li2026-witness-overlap/html/2609.31784.md:407-415`).
  - `zhu2025-independence` (Zhu et al., *Independence Tests for Language Models*, ICML 2025) — white-box statistical-independence Stage-1 provenance.
