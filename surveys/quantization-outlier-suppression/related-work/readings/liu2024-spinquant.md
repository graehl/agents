**Source:** *SpinQuant: LLM Quantization with Learned Rotations* — [PDF](https://arxiv.org/pdf/2405.16406) · [arXiv](https://arxiv.org/abs/2405.16406)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Ground learned Stiefel-manifold offline rotations (`R_1, R_2`), quantify the `no_had` vs `had` gap, and record its failure boundary when deployed under static per-tensor ranges (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Main paper §§2–4.3 (`extract/liu2024-spinquant/html/2405.16406.md:65-860`, Tables 1–4, Figs. 3–5).

### Layer 0 — Triage card

- **Provenance:** Liu, Zhao, Fedorov, Soran, Choudhary, Krishnamoorthi, Chandra, Tian, Blankevoort (Meta / Qualcomm), May 2024, ICLR 2025 (arXiv:2405.16406).
- **Delta over baseline:** Discovers that random orthogonal/Hadamard rotations (`QuaRot`) have huge accuracy variance on W4A4 (up to **13 pts** across 100 random orthogonal draws, **6 pts** across random Hadamards on LLaMA-2-7B). Replaces random offline rotations \(R_1\) (residual, \(D \times D\)) and \(R_2\) (per-layer head-wise \(V/O\), \(D_{\mathrm{head}} \times D_{\mathrm{head}}\)) with **Cayley SGD optimization on the Stiefel manifold** (keeping all weights frozen — `0.26%` extra params during opt, `0%` after offline folding; `100` iters on `800` WikiText-2 samples, `13–30 min` for 1B–8B, `3.5h` for 70B), optionally keeping online Hadamards \(R_3, R_4\) (`SpinQuant_had`) or dropping them (`SpinQuant_no_had`).
- **Evidence ceiling & failure boundary:** `replicated` widely across LLaMA-2 (7B–70B), LLaMA-3 (1B/3B/8B/70B), Mistral-7B. **Two critical deployment findings for mobile NPUs:** (1) **`SpinQuant_no_had` (offline `R_1, R_2` ONLY, zero online rotations)** already closes dynamic **W4A8KV8** within `0.1–2.5 pts` of FP16 (`68.6` vs `69.6` on LLaMA-3-8B, `65.8` vs `66.9` on LLaMA-2-7B), **but collapses at W4A4 without `R_4`** (`51.9` vs `69.6` on LLaMA-3-8B because `down_proj` stays unrotated!); (2) **Trained under dynamic per-token activation quantization** — directly deploying SpinQuant's learned `R_1, R_2` with static per-tensor activation scales collapses LLaMA-3.2-3B-Instruct C4 PPL to **`1187.69`** (`zhang2026-quantnpu` Table 2) unless rotations and static scales are jointly optimized under static constraints (`Quant.npu`).
- **Adopt-when trigger:** Use Cayley-learned offline `R_1, R_2` for **W4A8/W8A8** with zero runtime overhead — **but for static-activation NPUs, jointly optimize `R_1, R_2` with static scales (`Quant.npu`) rather than optimizing under dynamic quantization first**.

### Claims and verified numbers

- **Random rotation variance (§2.2, Fig. 4, `extract/liu2024-spinquant/html/2405.16406.md:80-84`):** Across 100 random trials on W4A4 LLaMA-2-7B, random FP orthogonal rotations span **13 points** and random Hadamard rotations still span **6 points**; Cayley SGD converges cleanly above the best of 100 random seeds with minimal seed variance.
- **Cayley SGD cost & invariance (§3.2, §4.1, `:106-153`):** Freezes all pretrained weights \(W\); optimizes \(R_1, R_2\) on the Stiefel manifold (`0.26%` param size, folded offline with zero inference cost) for 100 steps on 800 WikiText-2 samples (`13 / 18 / 30 min` for LLaMA-3 1B / 3B / 8B; `3.5h` for LLaMA-2-70B), followed by GPTQ weight quantization.
- **Dynamic `SpinQuant_no_had` (zero online ops) vs. `SpinQuant_had` (online `R_3, R_4`) (Table 1, `:156-695`):**
  - **W4A8KV8 (8-task 0-shot Avg / WikiText-2 PPL):**
    - LLaMA-2-7B (FP16 `66.9 / 5.5`): `no_had` **`65.8 / 5.8`**, `had` `65.8 / 5.7` (zero loss from dropping online Hadamards!).
    - LLaMA-2-13B (FP16 `68.3 / 5.0`): `no_had` **`68.1 / 5.1`**, `had` `68.2 / 5.1`.
    - LLaMA-2-70B (FP16 `72.9 / 3.3`): `no_had` `72.2 / 3.7`, `had` `72.7 / 3.5`.
    - LLaMA-3-8B (FP16 `69.6 / 6.1`): `no_had` **`68.6 / 6.7`**, `had` `68.8 / 6.5` (vs SmoothQuant `60.9 / 10.7`, GPTQ `64.6 / 7.2`, LLM-QAT `66.9 / 7.6`).
    - LLaMA-3.2-3B (FP16 `63.9 / 10.7`): `no_had` `61.8 / 11.7`, `had` `63.2 / 11.2`.
  - **W4A4KV16 (showing where unrotated `down_proj` breaks without `R_4`):**
    - LLaMA-2-7B: `no_had` `57.0 / 9.2` vs `had` `64.1 / 5.9`.
    - LLaMA-3-8B: `no_had` `51.9 / 18.6` vs `had` `65.8 / 7.1`.
    - LLaMA-3.2-3B: `no_had` `52.9 / 22.4` vs `had` `61.0 / 11.1`.

### What it means for our goals

- **Clean proof of what offline-only rotations can and cannot solve:** Offline-folded `R_1, R_2` suffice for **8-bit activations** (under dynamic scaling, `no_had` essentially matches `had` across all models), whereas **4-bit activations** (and **static** 8-bit `down_proj` on outlier-heavy models) still choke on unrotated `down_proj` (`wo`) inputs — explaining exactly why `Quant.npu` pairs learned `R_1, R_2` with static-scale co-optimization and top-10% `down_proj` INT16 promotion.

### What the paper does NOT show

- Does **not** evaluate static per-tensor activation quantization or joint optimization of static scales alongside `R_1, R_2`.
- Leaves online `R_3, R_4` as fixed Hadamards rather than optimizing or eliminating them for 4-bit activations.
