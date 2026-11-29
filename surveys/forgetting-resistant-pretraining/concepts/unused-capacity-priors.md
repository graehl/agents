# unused-capacity-priors: shipping non-text geometry and frequency priors

## Sources (read)

- **Chavan, Sareen, Tiwari, & Chandra**, *Towards Continual Learning: Mitigating Forgetting With Subspace Tuning*, 2026 — [HTML](https://arxiv.org/html/2610.22293) · [PDF](https://arxiv.org/pdf/2610.22293) · [extract](../related-work/extract/chavan2026-subspace-tuning/html/2610.22293.md).
  - Read: §§1–5 (lines 1–213).
  - **Core mechanism:** Decompose any weight update $\Delta W$ into four blocks using the top-$k$ left/right singular vectors $(U_k, V_k)$ of $W_{\text{ref}}$ ($k = \lfloor 0.99 \min(d_{\text{out}}, d_{\text{in}}) \rfloor$). Keep only the free-to-free block: $\Pi(\Delta W) = (I-U_kU_k^\top)\Delta W(I-V_kV_k^\top)$ (`2610.22293.md:64-84`).
  - **Crucial optimizer finding:** Project the **applied optimizer update**, NOT the raw gradient. Under Adam, projecting raw gradients leaks **69%** of the final weight change back into protected directions (+0.72 held-out NLL); re-projecting cumulative weight deltas hurts (+3.28 NLL); projecting the applied update achieves 0% leakage and +0.13 NLL (`2610.22293.md:92-106`).
  - **Key results:** On Qwen3-8B across Science, Finance, Pathology, Medicine, SST stays within ~1% of base capability while matching/beating SFT, reduces WikiText-2 KL drift by 2–4×, composes with SDFT and Muon, and makes 2- and 3-stage continual SFT cumulative (`2610.22293.md:45-50,142-182`).
  - **Caveat for compact models:** Forgetting shrinks with scale (stronger at 8B–32B than 1.7B, `2610.22293.md:39,146`), because small models have less spare tail capacity.

- **Liang & Li**, *InfLoRA: Interference-Free Low-Rank Adaptation for Continual Learning*, CVPR 2024 — [HTML](https://arxiv.org/html/2404.00228) · [PDF](https://arxiv.org/pdf/2404.00228) · [extract](../related-work/extract/liang2024-inflora/html/2404.00228.md).
  - Read: §§1–3.3 (lines 1–217).
  - **Core mechanism:** For LoRA branch $A_t B_t$, freezing $B_t$ and training only $A_t$ is equivalent to projecting full-weight updates onto $\text{span}(\text{rows}(B_t))$ (`2404.00228.md:73-125`). By setting rows of $B_t$ to the top-$r$ singular vectors of the new task's activations projected into the **DualGPM null space** $\mathcal{M}_t^\bot$ of old tasks (`2404.00228.md:140-176`), LoRA updates are guaranteed orthogonal to old-task gradients with zero replay data, and merge cleanly into $W_t = W_{t-1} + A_t B_t$.

- **Saha, Garg, & Roy**, *Gradient Projection Memory for Continual Learning*, ICLR 2021 — [HTML](https://arxiv.org/html/2103.09762) · [PDF](https://arxiv.org/pdf/2103.09762) · [extract](../related-work/extract/saha2021-gpm/html/2103.09762.md).
  - Foundational activation-SVD basis $M_l$ for null-space gradient projection without storing prior training data.

- **Lin, Zettlemoyer, Ghosh, Yih, Markosyan, Berges, & Oğuz**, *Continual Learning via Sparse Memory Finetuning*, 2025 — [HTML](https://arxiv.org/html/2510.15103) · [PDF](https://arxiv.org/pdf/2510.15103) · [extract](../related-work/extract/lin2025-sparse-memory-ft/html/2510.15103.md).
  - Read: §§1–6 (lines 1–160).
  - **Core mechanism:** Replace one middle FFN with a 1M-slot product-key memory layer. Ship a static 1D vector of **background memory-slot access counts** computed on 1,000 pretraining batches (zero text shipped!). During downstream FT, rank batch-accessed slots by **TF-IDF** against the shipped background vector and update only the top-$t$ task-specific slots (`2510.15103.md:64-88`).
  - **Key results:** On 1.3B LM learning TriviaQA facts, NaturalQuestions F1 drops **89%** (full FT) and **71%** (LoRA), vs. only **11%** with sparse memory FT at matched learning (`2510.15103.md:9,21`). SGD outperforms AdamW on sparse slot updates (`2510.15103.md:96`).

## Design implications for shipping prior weights

Every method here ships **zero pretraining text**, only compact geometric or statistical metadata:
1. **Zero-byte prior (SST):** Recipient computes SVD of $W_0$ and projects applied updates onto the bottom $(1-r)$ singular tail.
2. **Data-weighted subspace prior (Publisher-GPM + SST / InfLoRA):** Because the publisher *has* the non-redistributable pretraining data, the publisher computes the **activation-covariance basis** $M_l$ on the exact *remembered* subset (not just generic weight SVD!) and ships $M_l$ (or pre-initialized frozen LoRA-$B$ matrices) alongside $W_0$. This protects the *remembered population specifically* rather than uniformly freezing 99% of $W_0$.
3. **Frequency-prior for modular/MoE/memory architectures:** Shipping a 1D pretraining routing/activation-frequency vector lets the recipient use TF-IDF-weighted per-parameter LR scaling (freezing heavily-used pretraining units/slots while opening rarely-used ones).
