**Source:** *Incoherent Feedback: Eliminating Massive Activations at Softmax Boundaries* — [PDF](https://arxiv.org/pdf/2612.31016) · [arXiv](https://arxiv.org/abs/2612.31016)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Ground the late-2026 mechanistic explanation of why Muon-trained trunks still grow late-layer massive activations and evaluate zero-overhead offline-foldable `HadaSmooth` / `Dual-Hadamard` under static W8A8 PTQ (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Main paper (`extract/xu2026-incoherent-feedback/xu2026-incoherent-feedback.md:1-340`, Abstract, §§1–6, Propositions 1–2, Tables 1–5, Figs. 1–4).

### Layer 0 — Triage card

- **Provenance:** Xu & Sun (Huawei Foundation Model Dept.), Dec 2026 (arXiv:2612.31016); code: `BellXP/IncoherentFeedback`.
- **Delta over baseline:** Traces residual-stream massive activations in Muon-pretrained models to a **boundary mismatch** at the AdamW LM head: per-token RMSNorm/LN leaves a nonzero cross-token mean \(\mu = \mathbb{E}_t[h_t]\), generating a rank-1 common-mode gradient \(G_{\mathrm{cm}} = \bar{\delta}\mu^\top\) where AdamW outpaces scalar biases by **\(\|\mu\|_1 : 1 = \Theta(\sqrt{d})\|\mu\|_2\)** and returns aligned gradients into late trunk layers. Fixes it via **HadaSmooth** (fixed normalized Kronecker Hadamard matrix \(H \in O(d)\) between final RMSNorm and LM head, plus \(H^\top\) on tied input embeddings for **Dual-Hadamard**): **zero extra parameters**, **+0.10% training step time**, **folds identically offline into \(W_{\mathrm{deploy}} \leftarrow WH\)** for **0.0% inference overhead**.
- **Evidence ceiling & failure boundary:** `single-source` (Dec 2026 preprint), well-controlled across Frozen-Head, 110M tied, 163M dense, 3B-A0.5B standard MoE, and **9B MoE (134.2B tokens, MLA + mHC + Sandwich/Peri-LN + SwiGLU + Muon)**. On **AdamW trunks** (rather than Muon), HadaSmooth cuts final-layer \(\mu_1\) by `5.5–6.0×`, while middle layers still keep trunk-AdamW outliers. Also proves dynamic-warmup EMA centering eliminates dead experts on **Softmax MoE routers** (foldable into static bias), while **collapsing Sigmoid+ALF routers** (60% rank-1 collapse, max `|x|` spikes to `688`).
- **Adopt-when trigger:** **Immediate near-zero-risk default for ALL from-scratch LM/seq2seq trainings** (especially with Muon, and still helpful at the final layer with AdamW; works with tied or untied embeddings via Dual-Hadamard): +0.10% train cost, 0 params, exact offline fold, matches BF16 loss (`2.0700` vs `2.0682` at 9B), and directly lifts **zero-overhead static per-tensor W8A8** by `+5.34 pp` and residual INT8 by `+8.50 pp` (and saturates BF16 when paired with folded SmoothQuant!).

### Claims and verified numbers

- **Common-mode gradient identity & AdamW asymmetry (§2.1, Prop. 1, `extract/xu2026-incoherent-feedback/xu2026-incoherent-feedback.md:45-64`):**
  - Exact decomposition: \(G = \mathbb{E}_t[\delta_t h_t^\top] = \bar{\delta}\mu^\top + \operatorname{Cov}_t(\delta_t, h_t)\).
  - Under AdamW, \(|\Delta(w_j^\top \mu)| = \eta \|\mu\|_1\) vs. \(|\Delta b_j| = \eta\) — an exact \(\|\mu\|_1 : 1 = \Theta(\sqrt{d})\|\mu\|_2\) asymmetry. Adding learnable vocab biases (zero-init or even exact \(\log f\)-init) **fails** to prevent the spike (Table 2 Block A2: `\mu_1 = 0.211 / 0.302` vs baseline `0.242`).
  - **Frozen-Head sufficiency (§4.1, `:160`):** A trained frozen LM head atop a *random* Muon trunk rebuilds the exact dominant coordinate (layer-24 share `0.147` by step 500, final RMSNorm `0.537` by step 1000), while a frozen random head stays flat at `0.0025`.
- **HadaSmooth & Dual-Hadamard (§3.1, Eqs. 7–8, `:121-145`):**
  - Untied: \(\ell = W(H h_{\mathrm{res}})\), return grad \(H^\top W^\top r\) scatters uniformly with \(|H_{ij}| = d^{-1/2}\) (vs. Haar random `~14×` higher peak energy share at `d=1280`). Supports composite widths via Paley-I \(\times\) Sylvester Kronecker factors (`H_1024 = H_2^{\otimes 10}`, `H_1280 = H_20 \otimes H_64`, `H_768 = H_12 \otimes H_64`).
  - Tied embeddings (`E = W`): apply \(H^\top\) to input lookups (`e_in = H^T W_t^T = (WH)_t^T`) and \(H\) before output head (`\ell = W H h_t`); both fold offline into a single \(W_{\mathrm{deploy}} \leftarrow WH\) (bf16 KL `≤ 9.3e-5`).
  - **Stop-Grad Mean fails:** stripping \(G_{\mathrm{cm}}\) hurts val loss (`+0.005` nat at 9B, `+0.017` at 163M) and triggers compensating layer 11–13 SwiGLU down-proj spikes up to `|x| = 824` (`:218`).
  - **Attention sinks alone don't explain LM-head spikes (Table 2 Block A1, `:180-198`):** Sink-free KV biases on 163M Muon leave final-layer \(\mu_1 = 0.310\) intact (vs baseline `0.281`), whereas HadaSmooth drops \(\mu_1\) to `0.042` at identical val CE (`3.731`). Dual-Hadamard on 110M tied cuts \(\mu_1\) `13.6×` (`0.338 → 0.025`) while improving val CE (`2.931 → 2.925`).
- **9B MoE pretraining (134.2B tokens, 24L, MLA + 4-stream HC + Sandwich RMSNorm + SwiGLU + Muon; Tables 3–4, `:200-275`):**
  - Training overhead: **+0.10%** step time.
  - Val loss (16k): Base `2.0682`, HadaSmooth `2.0700`, HadaSmooth+Frozen-\(\gamma\) `2.0703` (paired 64-seq 95% bootstrap CIs span zero!).
  - Layer-24 top-1 share: `0.2876 → 0.0056` (**51×** offline / **54×** online; **207×** with Frozen-\(\gamma\) to `0.0017`); peak `max |x|`: `74.3 → 10.2` (`7.2` with Frozen-\(\gamma\)).
  - **Zero-overhead folded PTQ 8-task mean (%) (Table 4, `:250-275`):**
    - BF16 ref: Base `61.58`, Hada `61.28`, **Hada+Frz-\(\gamma\) `61.89`**.
    - **Residual INT8 (per-tensor):** Base `51.28` → Hada **`59.78`** → Hada+Frz-\(\gamma\) **`60.73`** (`+9.45 pp`).
    - **Linear W8A8 (per-tensor, STATIC):** Base `49.70` → Hada **`55.04`** (`+5.34 pp`).
    - **Static W8A8 + folded SmoothQuant (0 online ops, 0% latency):** Base `59.83` → Hada **`60.45`** → Hada+Frz-\(\gamma\) **`60.56`** (beats Base + 215 online Full Hadamards at `+18.7%` latency `59.73`!).
    - **Static W8A8 + 47 MLP-Down Hadamards (`+4.5%` lat):** Hada **`61.18`** (with SQ: `61.28`, matching BF16!).
    - **Linear W8A4 (per-token):** Base `47.04` → Hada **`55.54`** → Hada+Frz-\(\gamma\) **`56.25`** (`+9.21 pp`); +SQ+MLP-Down H: `59.02` vs Base `55.20`.
- **Shift invariance across boundaries (§2.3, §5, Tables 1 & 5, `:80-118, 280-325`):**
  - Unrotated causal keys (\(W_K^{\mathrm{NoPE}}, W_{UK}\)) self-cancel \(G_{\mathrm{cm}} \equiv 0\); RoPE keys/queries retain \(G_{\mathrm{cm}}\) and need QK-Norm / QK-Clip.
  - On Softmax MoE routers (3B-A0.5B), dynamic-warmup EMA centering cuts \(G_{\mathrm{cm}}\) `836×`, eliminates dead experts (`4.79% → 0.00%`), folds into static bias `b_fold = -W_r \hat{\mu}_corr`; on Sigmoid+ALF routers, EMA centering **causes 60% collapse and `|x|=688` spikes** (must NOT be applied!).

### What it means for our goals

- **Strictly dominates Park et al.'s `EmbProj`:** Replaces learned full-rank `EmbProj` (which added params and hurt 16-bit quality by `-1.5` pts at 100B/1T in `park2025-osp`) with a **fixed, zero-parameter, exact-folding Kronecker Hadamard rotation (`HadaSmooth` / `Dual-Hadamard`)** that preserves BF16 quality, costs `+0.10%` training time, and directly improves **zero-overhead static per-tensor W8A8**!
- **Crucial finding for our default from-scratch recipe:** Combining **Muon trunk + Peri-LN (or Single-Scale/Frozen-\(\gamma\) RMSNorm) + HadaSmooth/Dual-Hadamard + G1/QK-Norm** attacks **all three independent outlier sources** simultaneously (attention sinks, trunk diagonal-optimizer privileged basis, and LM-head AdamW common-mode feedback) with essentially zero inference overhead!

### What the paper does NOT show

- Very recent preprint (Dec 2026, `single-source`, no independent reproduction yet).
- Largest run is 134B tokens (9B MoE); multi-trillion-token persistence and post-SFT retention are untested.
- On standard AdamW trunks (163M), middle-layer AdamW outliers remain (HadaSmooth only removes the LM-head feedback loop).
