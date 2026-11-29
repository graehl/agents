**Source:** *Ghost in the Transformer: Detecting Model Reuse with Invariant Spectral Signatures* — [PDF](https://arxiv.org/pdf/2511.06390) · [arXiv](https://arxiv.org/abs/2511.06390)

## 2026-11-29 — Gemini 4 Neon

- **Purpose:** Surveying base-model lineage detection and obfuscation feasibility.
- **Read scope:** Full paper including main text (§1–§6) and Appendices A–D (`extract/wang2025-ghost-transformer/html/2511.06390.md:1-1763`).

### What the paper claims

1. **Invariant spectral fingerprint (`GhostSpec`):**
   - Grounded in Random Matrix Theory observations (Staats et al., 2024) that large singular values encode foundational pretrained structure while fine-tuning perturbs small singular values (`extract/wang2025-ghost-transformer/html/2511.06390.md:83-87`).
   - For each layer $i$, forms two attention invariant products—$M_{qk}^{(i)} = W_q^{(i)} (W_k^{(i)})^T$ and $M_{vo}^{(i)} = W_v^{(i)} W_o^{(i)}$ (in stored-transpose convention: $M_{q^\top k} = W_q^\top W_k$ and $M_{ov} = W_o W_v$, `extract/wang2025-ghost-transformer/html/2511.06390.md:464`, `823-850`)—and extracts their singular value vectors via randomized truncated SVD.
   - Truncates each pair of layer spectra to their minimum effective rank $r_{p,ij} = \min(\text{eff\_rank}(\mathbf{s}_{p,A}^{(i)}), \text{eff\_rank}(\mathbf{s}_{p,B}^{(j)}))$ (`extract/wang2025-ghost-transformer/html/2511.06390.md:502`, `867`) and applies min-max normalization to $[0, 1]$.
   - **Two similarity metrics:**
     - `GhostSpec-mse`: builds an $N \times M$ layerwise MSE distance matrix, runs **POSA** (Penalty-based Optimal Spectral Alignment, a DP alignment with gap penalty $\rho = 0.002$) to handle mismatched depths, and maps average path MSE $d_{\text{path}}$ through an inverted sigmoid ($\tau = 0.00371, k = 1000$) (`extract/wang2025-ghost-transformer/html/2511.06390.md:418-449`, `494-517`, `892-896`).
     - `GhostSpec-corr`: computes per-layer mean of top-$K$ normalized singular values, aligns the two depth sequences via POSA-like DP, and computes distance correlation (`dCor`) (`extract/wang2025-ghost-transformer/html/2511.06390.md:521-538`, `872-886`).

2. **Main detection results (55 model pairs built around `Llama-2-7b` and `Mistral-7B`):**
   - Peak F1 scores across all 55 pairs: **GhostSpec-mse = 0.9867**, **GhostSpec-corr = 0.9730**, outperforming all data-aware (`QueRE`, `Logits`, `REEF`) and data-free (`PCS`) baselines (`extract/wang2025-ghost-transformer/html/2511.06390.md:597`).
   - Selected Table 1 similarity scores (`Llama-2-7b` primary; optimal thresholds $\tau^*_{\text{mse}}=0.85, \tau^*_{\text{corr}}=0.61$, `extract/wang2025-ghost-transformer/html/2511.06390.md:180-322`, `902-911`):
     - Fine-tuning: `Vicuna-7b-v1.5` (`mse=0.9760, corr=0.9992`), `Llemma_7b` (`mse=0.9532, corr=0.7595`; `PCS` drops to `0.5052`).
     - Adversarial transforms (scaling + permutation): `Llama-2-7b-scaled` (`mse=0.9761, corr=1.0000`; `PCS=0.5970`), `Llama-2-7b-permuted` (`mse=0.9761, corr=1.0000`; `PCS=0.3863`).
     - Unstructured pruning + retrain: `Pruned-50%-Retrained` (`mse=0.9727, corr=0.8967`), `Pruned-70%-Retrained` (`mse=0.9653, corr=0.7045`).
     - Structured pruning (depth + width): `Sheared-Llama-1.3B` (`mse=0.8886, corr=0.9398`; `PCS=0.0000`), `Sheared-Llama-2.7B` (`mse=0.9045, corr=0.9414`; `PCS=0.0000`).
     - Merging & MoE upcycling: `Llama2-7b-func-call-slerp` (`mse=0.9760, corr=0.9998`), `Camelidae-8x7B` (`mse=0.9761, corr=0.9999`; `PCS=0.0204`).
     - Unrelated models: `Qwen2.5-7B` (`mse=0.0000, corr=0.2940`), `OPT-6.7b` (`mse=0.5025, corr=0.3423`).
   - `Mistral-7B` primary (`extract/wang2025-ghost-transformer/html/2511.06390.md:359-411`): `OpenHermes-2.5` (`mse=0.9760`), `Triunvirato-7b` merge (`0.9759`), `Chunky-Lemon-Cookie-11B` layer expansion (`0.9758`), `OpenHermes-pruned50` (`0.9753`), vs. unrelated `Qwen2.5-7B` (`0.0083`) and `Yi-1.5-6B` (`0.0581`). Note `REEF` produces high false positives on unrelated Mistral pairs (`0.7473`, `0.8301`).

3. **Ablations, efficiency, out-of-sample generalization, and case study:**
   - **Invariant product ablation** on scaled + permuted `Llama-2-7b-chat-hf`: direct raw-matrix SVD drops to `mse=0.2585, corr=0.5684`, whereas invariant products hold `mse=0.9761, corr=1.0000` (`extract/wang2025-ghost-transformer/html/2511.06390.md:1048-1058`).
   - **QK vs VO ablation** (28 pairs): combining both yields the largest discriminative gap ($\Delta_{\text{mse}}=0.7370, \Delta_{\text{corr}}=0.4672$) vs. QK-only ($0.7099 / 0.3962$) or VO-only ($0.5739 / 0.4568$) (`extract/wang2025-ghost-transformer/html/2511.06390.md:1089-1095`).
   - **POSA ablation** (7 mismatched-depth pairs): POSA achieves $\Delta_{\text{mse}}=0.921, \Delta_{\text{corr}}=0.655$ vs. Front Truncation ($0.322$ corr), Back Truncation ($0.474$ corr), and Proportional Subsampling ($0.457$ corr) (`extract/wang2025-ghost-transformer/html/2511.06390.md:1135`, `1159-1167`).
   - **Out-of-sample thresholds** ($\tau_{\text{mse}}=0.85, \tau_{\text{corr}}=0.61$ transferred from 7B): 6/6 correct on `Qwen2.5-3B` (related `mse=0.9618–0.9761`, unrelated `0.0000`, though `MiniMA-3B` gets `corr=0.6097`, just 0.0003 below 0.61) and 6/6 on `Qwen2.5-32B` (related `mse=0.9761`, unrelated `0.0003`) (`extract/wang2025-ghost-transformer/html/2511.06390.md:960-1002`).
   - **Runtime:** One-time extraction on 1× RTX 4090 takes **30.7 s** (`Qwen3-1.7B`), **46.6 s** (`Qwen3-4B`), **132.0 s** (`Qwen3-8B`); pairwise comparison takes **0.24–0.62 s** on CPU (`extract/wang2025-ghost-transformer/html/2511.06390.md:944-952`).
   - **MLP spectra:** Distinguishes Llama-2-7b fine-tunes (>0.96) from unrelated (~0), but is slower and breaks under dense-to-MoE upcycling (`extract/wang2025-ghost-transformer/html/2511.06390.md:641-647`).
   - **Case study:** Reports high `GhostSpec-mse` similarity between `Pangu-Pro-MoE` and `Qwen2.5-14B` / `OpenMath-Nemotron-14B` (`extract/wang2025-ghost-transformer/html/2511.06390.md:633-639`).

### Implications for detection and obfuscation/evasion

- **What GhostSpec is invariant to:**
  - Exact algebraic invariance to: (i) block-diagonal invertible V-O head transforms $\tilde{W}_v = C W_v, \tilde{W}_o = W_o C^{-1}$; (ii) RoPE-compatible doubly block-diagonal Q-K transforms $\tilde{W}_q = P W_q, \tilde{W}_k = (P^\top)^{-1} W_k$; (iii) MLP hidden permutations (since MLPs are ignored); (iv) orthogonal residual-stream rotations $R$ (singular values of $R^\top M R$ equal those of $M$); and (v) uniform global scalar rescaling (removed by min-max normalization).
  - Empirically resilient to SFT, DPO, math continued pretraining (`Llemma-7B`), SLERP/TIES merging, dense-to-MoE upcycling (`Camelidae-8x7B`, since attention is retained), layer expansion (`Chunky-Lemon-Cookie-11B`), and structured/unstructured pruning up to 70% sparsity.

- **What breaks GhostSpec or remains untested (obfuscation openings):**
  1. **Non-orthogonal RMSNorm/LayerNorm diagonal absorption (exact, zero-loss bypass):** In any Pre-LN / RMSNorm Transformer, multiplying the pre-attention norm gain $\gamma$ by an arbitrary positive diagonal vector $d$ and dividing columns of $W_q, W_k, W_v$ by $d$ preserves the model's input-output function identically without touching $W_o$ or the residual stream. However, $M_{q^\top k} = W_q^\top W_k \mapsto D^{-1} W_q^\top W_k D^{-1}$ and $M_{ov} = W_o W_v \mapsto W_o W_v D^{-1}$, which **non-orthogonally distorts the singular value spectra** of both invariant products. Because `GhostSpec` only cancels *inner* head-space transforms ($C, P$), this outer diagonal scaling breaks its spectral fingerprint with zero utility loss.
  2. **Attention-only blind spot:** Replacing or distilling attention modules (e.g., GQA/MQA/MLA re-parameterization, linear attention conversion, or freezing MLPs while re-initializing/re-training attention) directly targets the only matrices GhostSpec inspects.
  3. **Severe continued pretraining & knowledge distillation:** Not tested on heavy continued pretraining (hundreds of billions of tokens) or black-box/logit distillation into a fresh initialization. Note that `GhostSpec-corr` already drops to `0.7595` on `Llemma_7b` and `0.7045` on `Pruned-70%-Retrained` (`extract/wang2025-ghost-transformer/html/2511.06390.md:220`, `224`).
  4. **Unreported evasion numbers:** The adversarial fine-tuning evasion test in §5.3 (`L_total = L_task - \lambda D_SVD` on `Llama-3.2-1B-instruct`) reports **no quantitative numbers, tables, or trade-off curves**—only a 2-sentence qualitative assertion (`extract/wang2025-ghost-transformer/html/2511.06390.md:613-631`).

### What the paper does not show & leads worth fetching

- **Limitations / gaps:** Optimal thresholds $\tau^*$ are fit on the 55-pair evaluation set itself (`extract/wang2025-ghost-transformer/html/2511.06390.md:567-584`); out-of-sample validation is small (12 pairs total, and `MiniMA-3B` sits at `corr=0.6097` vs. threshold `0.61`); does not specify how GQA head-count mismatches between $W_q, W_o$ and $W_k, W_v$ are handled when forming $W_q^\top W_k$ and $W_o W_v$; omits quantization, distillation, and non-Transformer architectures; omits quantitative evidence for adaptive evasion.
- **Leads worth fetching:**
  - `staats2024-rmt` (Staats et al., *Small Singular Values Matter: A Random Matrix Analysis of Transformer Models*, arXiv:2410.17770) — theoretical RMT basis for spectral stability under fine-tuning.
  - `zhang2025-self` (Zhang & Zheng, *SELF: A Robust Singular Value and Eigenvalue Approach for LLM Fingerprinting*, arXiv:2512.03620) — closely related spectral/eigenvalue invariant method.
  - `yoon2025-pdf` (Yoon et al., *Intrinsic Fingerprint of LLMs: Continue Training is Not All You Need to Steal a Model!*, arXiv:2507.03014) — parameter-distribution fingerprinting baseline.
