**Source:** *HuRef: HUman-REadable Fingerprint for Large Language Models* — [PDF](https://arxiv.org/pdf/2312.04828) · [arXiv](https://arxiv.org/abs/2312.04828)

## 2026-11-29 — Gemini 4 Neon

- **Purpose:** Surveying base-model lineage detection and obfuscation feasibility.
- **Read scope:** Full paper including main text (§1–§6) and Appendices A–L (`extract/zeng2024-huref/html/2312.04828.md:1-776`).

### What the paper claims

1. **Parameter vector direction stability (sufficiency & necessity):**
   - Flattening all LLM weights into a single vector, raw parameter cosine similarity (PCS) between `LLaMA-7B` and 10 diverse descendants (SFT, LoRA, multimodal MiniGPT-4, continued Chinese pretraining) stays between **99.52% and 99.91%**, whereas independently pretrained 7B models (`Baichuan`, `OpenLLaMA`, `InternLM`, `LLaMA-2`) score **0.28%–1.51%** (`extract/zeng2024-huref/html/2312.04828.md:48-56`).
   - Continuing Alpaca SFT on `LLaMA-7B` with an extra penalty $L_A$ minimizing $|\text{PCS}|$ collapses average 8-benchmark zero-shot accuracy from **62.54%** (Alpaca) / **61.36%** (LLaMA) to **40.25%** at PCS = 97.13% and **33.38%** (near random) at PCS = 87.21% (`extract/zeng2024-huref/html/2312.04828.md:80-84`, `525-536`).
   - During pretraining of `GPT-NeoX-350M` (360k steps on Pile), cosine similarity between consecutive 50k-step checkpoints rises from **56.23%** (10k–60k) to **94.25%** (310k–360k) (`extract/zeng2024-huref/html/2312.04828.md:658-668`). Four `GPT-NeoX-350M` runs identical except for global random seed have pairwise ICS of only **2.08%–2.40%** (`extract/zeng2024-huref/html/2312.04828.md:634-647`).

2. **Three Transformer invariant terms (ICS):**
   - To survive functionality-preserving weight rearrangements—invertible linear transforms on $(W_Q, W_K)$ and $(W_V, W_O)$, FFN hidden permutations $P_{\text{FFN}}$, and global embedding/residual permutation $P_E$ (`extract/zeng2024-huref/html/2312.04828.md:128-177`)—HuRef constructs three matrices per layer for the last $r=2$ layers (6 channels total):
     $$M_a = \hat{X} W_Q W_K^T \hat{X}^T,\quad M_b = \hat{X} W_V W_O \hat{X}^T,\quad M_f = \hat{X} W_1 W_2 \hat{X}^T$$
     where $\hat{X} \in \mathbb{R}^{K \times d}$ ($K=4096$, `extract/zeng2024-huref/html/2312.04828.md:546`) contains the embeddings of the $K$ least-frequent non-zero-count tokens when tokenizing a fixed verifying corpus (`extract/zeng2024-huref/html/2312.04828.md:185-202`).
   - Across 7 base models (7B–40B) and 2 descendants each, average ICS is **99.56%** (range **98.98%–99.99%**) (`extract/zeng2024-huref/html/2312.04828.md:260-267`).
   - Across `LLaMA-7B` and 13 descendants (including RLHF `Beaver`, QLoRA `Guanaco`, and continued-pretrained `Chinese-LLaMA`, `Chinese-Alpaca`, `BiLLa`), average pairwise ICS is **94.14%**; base-to-descendant ICS is **99.20%–99.97%** for standard SFT/RLHF/multimodal, dropping to **93.57%** (`Chinese-LLaMA`), **92.62%** (`Guanaco`), **91.35%** (`Chinese-Alpaca`), and **82.56%** (`BiLLa`) (`extract/zeng2024-huref/html/2312.04828.md:269-290`).
   - Across 28 independently trained open-source LLMs (774M to 180B), average pairwise ICS is **0.38%** (`extract/zeng2024-huref/html/2312.04828.md:294`, `595-626`), though same-series pairs can be substantially higher (e.g., `OPT-6.7B` vs `OPT-30B` = **46.29%**, `GPT2-Large` vs `Cerebras-GPT-1.3B` = **18.06%**, `Falcon-7B` vs `Falcon-180B` = **-11.07%**).
   - On 51 offspring models from 18 base models, nearest-neighbor ICS achieves **100%** top-1 base-model identification accuracy, vs. average FSR of **11.94%** for Trap, **5.38%** for $\text{IF}_{\text{adapter}}^1$, and **84.62%** for $\text{IF}_{\text{adapter}}^2$ on LLaMA-7B offspring (`extract/zeng2024-huref/html/2312.04828.md:298-317`).

3. **Human-readable image mapping & ZKP:**
   - A 4-layer CNN encoder trained purely on synthetic random-matrix triples via contrastive + GAN loss maps the $4096 \times 4096 \times 6$ invariant tensor to a 512-d Gaussian vector, fed into a pretrained StyleGAN2 (AFHQ dog) generator (`extract/zeng2024-huref/html/2312.04828.md:208-222`, `542-563`).
   - In a 72-participant human study matching 51 offspring dog images to 18 base models, accuracy is **94.74%** (`extract/zeng2024-huref/html/2312.04828.md:323`, `750`).
   - A conceptual ZKP protocol ($\pi_1, \pi_2$ over cryptographic commitments to model weights) is sketched for private/black-box verification (`extract/zeng2024-huref/html/2312.04828.md:224-246`, `565-583`), but not benchmarked or implemented end-to-end.

### Implications for detection and obfuscation/evasion

- **What HuRef is invariant to:**
  - Exact algebraic invariance to: (i) invertible head-space transforms $\tilde{W}_Q = W_Q C_1, \tilde{W}_K = W_K C_1^{-T}$ and $\tilde{W}_V = W_V C_2, \tilde{W}_O = W_O C_2^{-1}$; (ii) FFN intermediate-neuron permutations $P_{\text{FFN}}$; (iii) global residual-stream permutation $P_E$ (and in fact any orthogonal residual rotation $Q_E$ since $Q_E Q_E^T = I$); and (iv) vocabulary *extension* (appending new tokens that are zero-shot on the verifying corpus).
  - Empirically robust to SFT, LoRA/QLoRA, RLHF, multimodal projection attachment (`MiniGPT-4`), and moderate continued pretraining (`Chinese-LLaMA`, `BiLLa`).

- **What breaks HuRef or remains untested (obfuscation openings):**
  1. **Rare-token embedding perturbation or tokenizer replacement:** Because $\hat{X}$ selects the $K=4096$ *rarest* tokens on a verifying corpus (`extract/zeng2024-huref/html/2312.04828.md:196-200`), an adversary can randomly re-initialize, permute, or add noise to rare-token embedding rows—or swap/re-embed the tokenizer—with negligible effect on normal-text utility while completely decorrelating $M_a, M_b, M_f$.
  2. **Last-2-layer surgical modification:** HuRef only reads the last $r=2$ layers (`extract/zeng2024-huref/html/2312.04828.md:202`). Pruning, duplicating, or re-initializing and re-tuning just the final two layers breaks ICS without disturbing the rest of the network.
  3. **RMSNorm / LayerNorm diagonal rescaling:** Absorbing a diagonal scaling matrix $D$ into pre-attention/pre-FFN norm gains ($\gamma \leftarrow \gamma \odot d$) and inversely scaling $W_Q, W_K, W_V, W_1$ (without touching $\hat{X}$) does *not* cancel in $\hat{X} W_Q W_K^T \hat{X}^T$ unless $D = I$, altering $M_a, M_b, M_f$ with zero functional change.
  4. **Untested structural transformations:** No experiments on structured pruning (width/depth), unstructured pruning, dense-to-MoE upcycling, quantization, cross-model merging (beyond one LoRA merge), or knowledge distillation. Later papers (`chen2026-spectral-lineage` Table A2) mark HuRef `NA` when architectures/depths differ, and `wang2025-ghost-transformer` Table 1 shows PCS collapses on `Sheared-LLaMA` (0.0000) and `Camelidae-8x7B` (0.0204).
  5. **SwiGLU / gated FFN assumption:** Eq. 2 & Eq. 8 assume a 2-matrix FFN ($W_1, W_2$); modern gated MLPs (gate, up, down) do not have a single bilinear product $W_1 W_2$.
  6. **Necessity test does not test invariant-term evasion:** Minimizing raw PCS ($L_A$) destroys utility, but says nothing about evading ICS specifically (via rare-token or last-2-layer attacks).

### What the paper does not show & leads worth fetching

- **Limitations / gaps:** No actual ZKP implementation or proving-time benchmarks (merely cites `zkLLM`, Sun et al. 2024); no adaptive adversary targeting ICS rather than raw PCS; no evaluation of pruning, quantization, distillation, or MoE upcycling; baseline comparison against Trap and IF uses an admittedly non-equivalent metric mapping (`extract/zeng2024-huref/html/2312.04828.md:772-776`); restricted to Transformer architectures (`extract/zeng2024-huref/html/2312.04828.md:758`).
- **Leads worth fetching:**
  - `zeng2025-awm` (Zeng et al., *AWM: Accurate Weight-Matrix Fingerprint for Large Language Models*, arXiv:2510.06738) — follow-up by the same group addressing HuRef's depth/layer limitations via CKA + Hungarian matching.
  - `sun2024-zkllm` (Sun et al., *zkLLM: Zero Knowledge Proofs for Large Language Models*, arXiv:2404.16109) — ZKP feasibility for binding commitments to served inference.
  - `xu2024-if` (Xu et al., *Instructional Fingerprinting of Large Language Models*, arXiv:2401.12255) — active backdoor-style fingerprinting baseline.
