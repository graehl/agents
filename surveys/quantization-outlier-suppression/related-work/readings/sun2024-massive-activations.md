**Source:** *Massive Activations in Large Language Models* — [PDF](https://arxiv.org/pdf/2402.17762) · [arXiv](https://arxiv.org/abs/2402.17762)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Ground the structural taxonomy separating massive activations from persistent channel outlier features, and evaluate explicit KV biases as a from-scratch suppression prior (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Full main paper (`extract/sun2024-massive-activations/sun2024-massive-activations.md:1-340`, Abstract, §§1–7, Tables 1–5, Figs. 1–16).

### Layer 0 — Triage card

- **Provenance:** Sun, Chen, Kolter, Liu (CMU / Meta AI / Bosch), COLM 2024, arXiv:2402.17762; code: `locuslab/massive-activations`.
- **Delta over baseline:** Separates **massive activations** (scalar spikes `>100` and `~1,000–10,000×` median in 2–4 fixed dims at *very few* tokens: BOS, first `.`/`\n`, weak words) from Dettmers' **outlier features** (persistent across most tokens), proves they act as **input-agnostic constant attention biases**, and eliminates them in GPT-2 pretraining by concatenating learnable per-head key/value bias vectors \(\mathbf{k}', \mathbf{v}' \in \mathbb{R}^{d_h}\) to K/V.
- **Evidence ceiling & failure boundary:** Observational/interventional taxonomy is `reproduced` across LLaMA2-7B/13B/70B, Mixtral-8x7B, Mistral-7B, Falcon-40B, Phi-2, GPT-2, CLIP/DINOv2 ViT-L. Explicit KV-bias pretraining fix is `single-source` on small GPT-2 only (no multi-billion scale or quantization benchmark reported).
- **Adopt-when trigger:** Always distinguish **token-localized massive activations** vs. **all-token channel outliers** before choosing a static-INT8 PTQ fix; consider explicit per-head K/KV biases (or learned attention sinks) as a cheap architectural alternative to gated attention when training from scratch.

### Claims and verified numbers

- **Magnitude & sparsity (Table 1, `extract/sun2024-massive-activations/sun2024-massive-activations.md:57-63`):**
  - LLaMA2-7B: Top-1 `2622.0`, Top-2 `1547.0`, Top-3 `802.0`, Top-4 `477.3` vs. median `0.2` (dims `1415, 2533` at start token + first `.`/`\n`; `:80`).
  - LLaMA2-13B: Top-1 `1264.0`, Top-2 `781.0` vs. median `0.4` (dims `2100, 4743`, start token only; `:82`).
  - Mixtral-8x7B: Top-1 `7100.0`, Top-2 `5296.0` vs. median `0.3` (dims `2070, 3398`, start + delimiters + `"and"`/`"of"`; `:84`).
  - LLaMA2-70B reaches `>15,000` (`:16`).
- **Zero overlap with Dettmers outlier features (§2.3, `:97-103`):** Using Dettmers' threshold (`|x|>6.0` in `>25%` layers, `>6%` tokens, `>90%` sequences) yields 10 outlier features in LLaMA2-7B and 25 in LLaMA2-13B; **none** match the massive-activation feature dimensions.
- **Layer trajectory (§2.1, Fig. 4, `:69-75`):** Emerge abruptly after a single early layer (layer 2 in LLaMA2-7B, layer 4 in 13B), remain nearly constant through the middle trunk, and diminish in the last few layers.
- **Causal intervention proves constant-bias role (Tables 2–3, `:121-139`):**
  - Low relative variance: LLaMA2-13B Top-1 is `-1277.5 ± 14.6` across 100 sequences (CV ~1.1%).
  - **Set to zero** at emergence layer: LLaMA2-7B WikiText PPL `5.47 → inf` (zero-shot `68.95% → 36.75%`); LLaMA2-13B `4.88 → 5729` (`71.94% → 37.50%`).
  - **Set to empirical mean:** LLaMA2-7B WikiText `5.47 → 5.47` (zero-shot `68.95% → 68.94%`); LLaMA2-13B `4.88 → 4.88` (`71.94% → 71.92%`).
- **Explicit attention bias fix (§4.3, Eq. 3, Figs. 9–10, `:190-206`):** Concatenate learnable \(\mathbf{k}', \mathbf{v}' \in \mathbb{R}^{d_h}\) per head inside softmax attention: \(\operatorname{softmax}(Q[K^\top\ \mathbf{k}']/\sqrt{d})\begin{bmatrix}V \\ \mathbf{v}'^\top\end{bmatrix}\). On GPT-2 pretraining, matches convergence of standard GPT-2 and sink-token GPT-2 while **completely eliminating massive activations** (whereas prepending a sink token retains massive activations on that token).
- **ViT registers equivalence (§5, Table 5, `:224-267`):** Replacing *all* 4 register-token features at *every* layer of DINOv2-reg ViT-S/B/L/G with their 10k-image dataset mean leaves ImageNet top-1 virtually unchanged (`87.0% → 87.0%` on ViT-G).

### What it means for our goals

- **Critical diagnostic for static-INT8 PTQ (e.g., encoder `wo` outliers):** Because massive activations live on **2–4 channels × 1–4 low-semantic tokens** and can be replaced by a **constant mean** with zero quality loss, they explain why:
  1. Per-token dynamic quantization survives them while **static per-tensor** quantization explodes (those 1–4 tokens blow up the global scale for every other token!).
  2. Prefix-token isolation (`PrefixQuant`, `CushionCache`) and static channel splitting / constant bias replacement work so cleanly on pretrained models.
- For from-scratch pretraining, explicit per-head \(\mathbf{k}', \mathbf{v}'\) (or \(\mathbf{k}'\) alone per `gu2024-attention-sink`, or learned scalar sink logits as in `gpt-oss`) gives a minimal-overhead alternative to attention gating.

### What the paper does NOT show

- Explicit KV-bias pretraining tested only on small GPT-2; no multi-billion scale, no quantization evaluation, and no comparison against gated attention (`G1`) or QK-Norm.
- Does not address persistent all-token channel outliers (Dettmers' outlier features) or late-layer FFN/residual-stream outliers driven by optimizer geometry.
