# Representation-Based Lineage Fingerprints

> **Grounding:** Grounded from full-text fetch+read of primary extracts (coverage through 2026-11-29).
> **Scope:** Intrinsic, white-box lineage detection via intermediate hidden-state geometry (Centered Kernel Alignment and linear/neural representation probes), contrasted with weight-space fingerprints (PCS, ICS) and output-logit fingerprints.

## Concept overview

Representation-based fingerprinting treats a model's **hidden-layer activation geometry on a shared probe set** as an intrinsic lineage signature. Rather than comparing raw parameter coordinates (which break under neuron permutation, structured pruning, or extensive continued pretraining) or vocabulary-indexed output logits (which break under vocabulary expansion or permutation of output layers), representation fingerprints compare the pairwise sample-similarity structure ($m \times m$ Gram matrix $K_X = XX^\top$) induced by intermediate hidden states across $m$ shared inputs.

- **Nearest alternatives:**
  1. *Weight-space fingerprints* (e.g., PCS / ICS in HuRef): cheaper (no forward pass), but break under structured pruning, weight permutation (PCS, and ICS on Llama-2-7B), and continued pretraining beyond ~1.8B–13B tokens.
  2. *Logit-space fingerprints* (e.g., Yang & Wu 2024): require only output logits rather than hidden states, but degrade under vocabulary expansion (e.g., Chinese-Llama-2) and collapse under output-dimension permutation or cross-architecture distribution merging.
  3. *Black-box behavioral fingerprints* ([blackbox-fingerprints.md](blackbox-fingerprints.md)): work over text-only APIs where representation fingerprints cannot run, but are far more fragile to post-training persona fine-tuning and multi-turn stylistic contagion.
- **Hard regime boundary:** Strictly requires **white-box access** to intermediate hidden-state activations of both the suspect and reference (victim) models. It is inapplicable to closed API-only deployments unless weights are leaked, escrowed, or inspected by a regulator.

---

## zhang2025-reef

- **Primary sources:** *REEF: Representation Encoding Fingerprints for Large Language Models* — [arXiv HTML](https://arxiv.org/html/2410.14273) · [PDF](https://arxiv.org/pdf/2410.14273) · [Reading note](../related-work/readings/zhang2025-reef.md)
- **Mechanism:** Extracts hidden-layer activations $X \in \mathbb{R}^{m \times p_1}$ (suspect, layer $l$) and $Y \in \mathbb{R}^{m \times p_2}$ (victim, layer $l'$) on $m \approx 200\text{--}300$ shared inputs (default: TruthfulQA, layer 18 of Llama-2-7B) and computes **Linear CKA** $\text{CKA}(X, Y) = \text{HSIC}(X, Y) / \sqrt{\text{HSIC}(X, X)\text{HSIC}(Y, Y)}$ with $K_X = XX^\top$. Because CKA compares $m \times m$ Gram matrices rather than $p$-dimensional feature vectors, $p_1$ and $p_2$ need not match, and Theorem 1 proves exact invariance to column-wise permutation ($XP_1, YP_2$) and uniform positive scalar scaling ($c_1 X, c_2 Y$).

### Graded effectiveness claims

| Claim / regime | Quantitative result | Baseline & benchmark | Evidence grade |
|---|---|---|---|
| **Derived vs. unrelated separation** (Llama-2-7B victim, layer 18, $m=200$ TruthfulQA) | Mean CKA **0.9585** (derived; diagonal **0.9930**, layer-18 **0.9973**) vs. **0.2361** (unrelated Qwen-1.5/Baichuan-2/Mistral; layer-18 **0.2223**); same-architecture from-scratch models (OpenLLaMA-7B, Amber) also low | Linear/MLP/CNN/GCN hidden-state probes (~80% derived vs. ~50% unrelated, break on pruning/permutation) | `single-source` |
| **Survival under extensive continued pretraining / SFT** (Llama-2-7B $\to$ 5M to 700B tokens: Finance, Vicuna, WizardMath, Chinese-Llama-2, CodeLlama-500B, Llemma-700B) | REEF **0.9947–0.9985** (Llemma-700B: **0.9962**; Chinese-Llama-2 vocab-expanded: **0.9974**) | PCS collapses at 1.8B (**0.0250**); ICS drops to **0.4996** (13B) and **0.2257** (700B); Logits drops to **0.7033** (Chinese-Llama-2) and **0.6367** (700B) | `single-source` |
| **Survival under structured & unstructured pruning** (Sheared-LLaMA 1.3B/2.7B; SparseGPT/Wanda/GBLM; LLM-Pruner up to 90% block, 27/32 layers, 60% channel) | Sheared-LLaMA **0.9278–0.9991**; unstructured **0.9985–0.9991**; remains high up to 90% block pruning | PCS **0.0000** on structured pruning; ICS **0.3510–0.6055** on Sheared-LLaMA and fails on layer pruning; Logits matches REEF (**0.9967–0.9999**) on Sheared/unstructured | `single-source` |
| **Survival under weight & cross-architecture distribution merging** (EvoLLM-JP-7B; FuseLLM-7B) | EvoLLM-JP **0.9374–0.9635**; FuseLLM-7B **0.9996** (Llama-2 pivot), **0.6713** (OpenLLaMA-2), **0.6200** (MPT-7B) | PCS/Logits fail on non-pivot FuseLLM parents (**0.00–0.02**); ICS fails on all three (**0.10–0.25**) | `single-source` |
| **Survival under FuseChat-7B multi-scale distribution merging** (InternLM2-20B, Mixtral-8x7B, Qwen-1.5-72B) | Table 1 reports **0.9278, 0.9701, 0.9991**, but these three numbers are **digit-for-digit identical** to the Sheared-LLaMA-2.7B cells in the same table | PCS/Logits **0.0000**, ICS **0.01–0.18** | `contested` (likely Table 1 copy-paste anomaly; needs verification against code/logs) |
| **Invariance to column permutation & uniform scaling** (Llama-2-7B, Mistral-7B, Qwen-1.5-7B; scale 0.8) | Exact **1.0000** (Theorem 1 + empirical) | PCS and Logits collapse to **0.0000** under permutation; ICS drops to **0.1918** on Llama-2-7B | `single-source` (mathematical invariance is exact) |
| **Resistance to adversarial anti-CKA fine-tuning** (OPT-1.3B, LoRA, E2E NLG, $\mathcal{L}_{\text{task}} + \lambda \cdot \text{CKA}(\text{LG}_{\text{ori}}, \text{LG}_{\text{ft}})$) | Joint loss ($\lambda \in [0.5, 3.0]$) fails to lower similarity; CKA-only loss collapses outputs to `"and and and..."` | No full-FT or hidden-layer-only anti-CKA baseline tested | `single-source` (weak evasion test; see below) |

---

## Obfuscation and evasion surfaces

For an adversary attempting to launder a derived model against REEF (and for an auditor assessing whether REEF is sufficient):

1. **Closed API deployment (complete bypass):** Because REEF requires hidden-state activations, serving a derived model exclusively behind a text-only API (the Jev/Qwen scenario) prevents REEF entirely. Detection then falls back to [black-box behavioral / tokenizer fingerprints](blackbox-fingerprints.md).
2. **Non-orthogonal / non-isotropic hidden-space transforms (untested mathematical gap):** Theorem 1 proves CKA invariance only under orthogonal column permutations $P$ and *uniform* scalar scaling $cI$. Linear CKA is **not** invariant to arbitrary invertible linear transforms $XA$ or non-uniform per-channel diagonal scaling $XD$ (where channels are unevenly rescaled and compensated in adjacent projections, up to LayerNorm/RMSNorm constraints). An open-weight launderer could attempt to distort pairwise sample distances $XX^\top$ via non-isotropic reparameterization or architectural adapters that decouple intermediate Gram geometry without changing next-token probabilities.
3. **Hidden-layer anti-CKA training vs. logit anti-CKA training (untested):** REEF's Appendix D evasion experiment penalized CKA on **output logits** with LoRA on OPT-1.3B—which directly fights cross-entropy on the output distribution. Full-parameter fine-tuning or representation-space adversarial training that explicitly distorts *intermediate* layer Gram matrices while matching teacher logits (or black-box knowledge distillation into a freshly initialized student architecture) has not been ruled out.
4. **Cross-architecture distillation:** Even in FuseLLM-7B, CKA to non-pivot teachers already drops to 0.62–0.67. Distilling a victim model's behavior into a newly initialized model of a different architecture/tokenizer is the cleanest conceptual path to breaking representation-space lineage while preserving capability—though at much higher compute cost than weight-level laundering.
5. **What does NOT evade REEF (in open-weight releases):** Neuron/channel permutation, uniform weight rescaling, 4-bit quantization, structured/unstructured pruning (even up to 90% block pruning or changing hidden dimension), vocabulary expansion, and standard continued pretraining / SFT up to 700B tokens all leave REEF above 0.92.
