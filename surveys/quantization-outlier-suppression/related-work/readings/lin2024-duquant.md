**Source:** *DuQuant: Distributing Outliers via Dual Transformation Makes Stronger Quantized LLMs* — [PDF](https://arxiv.org/pdf/2406.01721) · [arXiv](https://arxiv.org/abs/2406.01721)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Ground block-diagonal greedy rotation + zigzag channel permutation for joint Normal + Massive outlier redistribution, and check its static/NPU deployability (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Main paper §§2–4.2 (`extract/lin2024-duquant/html/2406.01721.md:30-185, 974-1410`, Tables 5, 7, Figs. 1–3).

### Layer 0 — Triage card

- **Provenance:** Lin, Xu, Wu, Cui, Zhang, Mou, Song, Sun, Wei (Peking Univ. / Microsoft), Jun 2024, NeurIPS 2024 (arXiv:2406.01721).
- **Delta over baseline:** Explicitly separates **Normal Outliers** (persistent channels across all tokens) from **Massive Outliers** (`~1400` in LLaMA-2-7B Layer 1 `down_proj` input on 1 token — which cause SmoothQuant to inject massive outliers into `W_down` and OmniQuant/AffineQuant to suffer loss explosion). Applies a fast training-free **Dual Transformation** \(G = \Lambda \hat{R}_{(1)} P \hat{R}_{(2)}\): SmoothQuant diagonal \(\Lambda\) → greedy block-diagonal orthogonal rotation \(\hat{R}_{(1)}\) (reusing one block matrix across all \(K\) blocks) → **zigzag channel permutation** \(P\) balancing peak channels across blocks → second block-diagonal rotation \(\hat{R}_{(2)}\), plus optional learnable weight clipping (`DuQuant+LWC`), eliminating GPTQ entirely (uses simple RTN weights).
- **Evidence ceiling & failure boundary:** `replicated` (widely used W4A4/W6A6 baseline on LLaMA-1/2/3, Vicuna, Mistral, Phi-2). **Critical deployment boundaries for static mobile NPUs:** (1) Uses **per-token dynamic** activation quantization throughout (§3.1 `:61`, §4 `:177`), **NOT** static per-tensor; (2) Inserts **online** block-diagonal rotations + zigzag channel permutation on activations before every quantized linear layer (unlike QuaRot/SpinQuant's offline-folded `R_1, R_2`), requiring fused online kernels; (3) Later superseded in dynamic W4A4 accuracy by **FlatQuant** (`sun2024-flatquant`) and in static W4A4 accuracy by **PrefixQuant** (`chen2024-prefixquant`).
- **Adopt-when trigger:** Fast, training-free dynamic W4A4/W6A6 PTQ on GPUs when GPTQ is too slow and fused block-rotation kernels are available; **not** a drop-in solution for static per-tensor mobile NPU/TPU graphs.

### Claims and verified numbers

- **Why SmoothQuant / OmniQuant break on `down_proj` massive outliers (§2, Table 7, `extract/lin2024-duquant/html/2406.01721.md:37-44, 1240-1290`):**
  - Identifies massive outliers (`~1400`) specifically at the **input of FFN `down_proj`** on single tokens. SmoothQuant transfers this large factor \(\Lambda_j\) into `W_down`, creating huge weight outliers; OmniQuant/AffineQuant had to exclude `down_proj` from learnable transforms due to loss explosion.
  - Table 7 ablation (LLaMA-2-7B / 13B W4A4 WikiText-2): applying DuQuant rotation+permutation ONLY to Normal outliers gives `18.16 / 10.51`; ONLY to Massive outliers gives `10.88 / 7.87`; to **both** gives **`6.28 / 5.42`** — confirming massive outliers dominate 4-bit quantization loss.
- **LLaMA-3-8B dynamic W6A6 and W4A4 results (Table 5, `:974-1154`):**
  - FP16: WikiText-2 `6.14`, C4 `8.88`, 6-task QA Avg `74.22%`.
  - **W6A6:** SmoothQuant `7.07 / 71.68%`, OmniQuant `7.24 / 70.41%`, **DuQuant `6.27 / 73.59%`**, `DuQuant+LWC` `6.27 / 73.69%`.
  - **W4A4:** SmoothQuant `210.19 / 40.97%`, OmniQuant `3640 / 36.08%`, Atom `22.14 / 52.10%`, **DuQuant (RTN) `8.56 / 66.21%`**, **`DuQuant+LWC` `8.06 / 67.72%`**.
- **Cross-comparison context (from `chen2024-prefixquant` Table 2):** On LLaMA-3-8B W4A4KV4, dynamic DuQuant (`8.14 / 67.13%`) beats dynamic QuaRot (`8.41 / 65.15%`) but trails dynamic SpinQuant (`7.36 / 68.23%`) and static PrefixQuant-O2 (`7.43 / 71.08%`).

### What it means for our goals

- **Valuable diagnostic & negative lesson:** Confirms independently that `down_proj` (`wo`) massive outliers are the single biggest failure mode of scale migration (SmoothQuant) and naive learnable affine/smoothing transforms (OmniQuant/AffineQuant).
- **Not a static-NPU drop-in:** Because DuQuant relies on **per-token dynamic scales** AND **online block rotations + permutations**, it does not directly solve static per-tensor activation quantization on mobile TPUs/NPUs.

### What the paper does NOT show

- Does **not** test static per-tensor activation quantization or mobile NPU/TPU compilation.
- Does **not** compare against learned full-layer Kronecker transforms (FlatQuant) or outlier-token prefix isolation (PrefixQuant).
