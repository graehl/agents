**Source:** *Quant.npu: Enabling Efficient Mobile NPU Inference for on-device LLMs via Fully Static Quantization* — [PDF](https://arxiv.org/pdf/2605.20295) · [arXiv](https://arxiv.org/abs/2605.20295)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Ground the most directly NPU-deployable **fully static integer-only** PTQ pipeline (zero online rotations, static per-tensor activations, per-channel weights) tested on real Qualcomm Hexagon NPUs (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Full paper + Appendices A–H (`extract/zhang2026-quantnpu/html/2605.20295.md:1-622`, §§1–6, Tables 1–12, Figs. 1–6).

### Layer 0 — Triage card

- **Provenance:** Zhang et al., May 2026 (arXiv:2605.20295); implemented on ExecuTorch for Qualcomm Hexagon SM8650 and SM8750 NPUs.
- **Delta over baseline:** Solves the failure of dynamic rotation methods (QuaRot, SpinQuant) when deployed on mobile NPUs that require **fully static integer-only** execution with **zero online rotations** (drops \(R_3, R_4\); keeps only offline-folded \(R_1, R_2\)). Introduces three tightly coupled fixes: (1) **rotation-and-bit-width-aware static scale initialization** (mean-based \(\mu \pm 3\sigma\) for Gaussian-like rotated 4-bit activations vs. Max–Min for heavy-tailed unrotated 8/16-bit activations); (2) **distribution-aware two-stage selective optimization** (Stage 1 jointly optimizes offline \(R_1, R_2\) + static scales of **linear input activations and weights only** with LSQ gradient scaling + 128-step local MSE stabilizer; Stage 2 runs plain static calibration on unrotated heavy-tailed outputs/KV/SiLU so they do not destabilize backprop); and (3) **adaptive mixed-precision** promoting only the **top 10% most sensitive `down_proj` (`wo`) inputs** (3/28 layers) to INT16 via relative quantization error.
- **Evidence ceiling & failure boundary:** `provisional` (single-source May 2026 preprint, tested on 5 models: LLaMA-3.2-3B-Instruct, Qwen2.5-3B-Instruct, SmolLM2-1.7B-Instruct, Qwen3-1.7B, LLaMA-3-8B, plus TinyLlama-1.1B vs. MobileQuant, and measured on SM8650/SM8750 NPUs). **Key limitations:** (a) still keeps elementwise nonlinearities like SiLU in 16-bit (Appendix H); (b) relies on a small calibration set (`16` WikiText-2 samples for calibration, `512` steps on WikiText-2 for optimization — ~2.5h on 4×A40 for 1.7B); (c) tested only on causal decoders (not bidirectional encoders), though the offline-folded `R_1/R_2` + two-stage static scale opt + top-10% `down_proj` INT16 recipe transfers directly to encoder-decoder FFN blocks.
- **Adopt-when trigger:** Primary reference recipe whenever deploying an already-pretrained Transformer to a **mobile NPU/TPU with strict static per-tensor activations and no online Hadamard support** (ExecuTorch/QNN/LiteRT).

### Claims and verified numbers

- **Why online rotations and dynamic-trained rotations fail on mobile NPUs (§1–§3, Appendix E–F, `extract/zhang2026-quantnpu/html/2605.20295.md:11-78, 515-535`):**
  - Online Hadamard transforms (`R_3`, `R_4` in QuaRot/SpinQuant) require floating-point transforms on mobile NPUs and incur ~2× overhead on low-bit paths; Quant.npu disables all online rotations (`R_4` off), leaving `down_proj` (`wo`) inputs unrotated and heavy-tailed.
  - Taking SpinQuant rotations optimized under dynamic activation quantization and converting them to static per-tensor deployment collapses LLaMA-3.2-3B-Instruct C4 PPL to **`1187.69`** (Avg `0.2513` vs. FP32 `22.64` / `0.4939`, Table 2, `:217-226`).
  - Appendix E (`:515-530`) explains why naive joint gradient optimization of static scales on unrotated heavy-tailed tensors fails: reducing clipping error \(E_{\mathrm{clipping}}(s)\) enlarges \(s\) and crushes the dense near-zero core into a few bins (exploding \(E_{\mathrm{rounding}}(s)\)), creating a rugged multi-modal loss landscape with many bad local minima. Excluding heavy-tailed output activations / KV / SiLU from gradient opt (Stage 1) and calibrating them statically afterward (Stage 2) eliminates this instability.
- **Component ablation on LLaMA-3.2-3B-Instruct (Table 2, `:217-226`, linear layers quantized, SiLU FP):**
  - FP32: C4 PPL `22.64`, 3-task Avg `0.4939`.
  - SpinQuant (Dynamic opt, `R` only) → static eval: PPL `1187.69`, Avg `0.2513`.
  - Static opt, `R` only: PPL `150.58`, Avg `0.2641`.
  - Static opt, joint `R` + Scale: PPL `69.65`, Avg `0.2969`.
  - + Rotation/bit-width-aware Init (`IM`, §4.2): PPL `36.42`, Avg `0.3796`.
  - + Selective two-stage opt (`Sel-Opt`, §4.3): PPL `30.89`, Avg `0.4015`.
  - + Adaptive mixed-precision on **top 10% `down_proj` inputs** (`3/28` layers → INT16): **PPL `22.09`, Avg `0.4733`** — almost matching `100%` `down_proj` INT16 (`21.56` / `0.4785`) and beating "100% INT16 `down_proj` without `IM`+`Sel-Opt`" (`31.16` / `0.3973`).
- **Full integer-only ExecuTorch accuracy (Tables 1, 7–10, `:173-176, 539-590`):**
  - **LLaMA-3.2-3B-Instruct** (FP32 `16.85` C4 / `0.6130` 6-task Avg):
    - `W8A8KV8` per-channel: ExecuTorch `17.76 / 0.6044`, QuaRot `17.06 / 0.6054`, SpinQuant `17.18 / 0.6035`, **Quant.npu `16.42 / 0.6165`** (AlpacaEval 2.0 vs FP16 LC win rate `48.82%`, raw `53.59%`, Table 11 `:592-600`).
    - `W4A8KV8` per-channel: ExecuTorch `26.39 / 0.5272`, QuaRot `30.06 / 0.4766`, SpinQuant `28.78 / 0.4623`, **Quant.npu `19.16 / 0.5827`** (`+12.04 pp` over SpinQuant; AlpacaEval LC win rate `24.76%` vs ExecuTorch `9.09%`).
    - `W4A4KV8` per-channel: ExecuTorch `6950.81 / 0.2984`, QuaRot `481.82 / 0.3046`, SpinQuant `528.97 / 0.2940`, **Quant.npu `21.76 / 0.5525`**.
  - **Qwen2.5-3B-Instruct** (FP32 `13.84 / 0.6282`, Table 7): `W8A8KV8` Quant.npu `13.82 / 0.6245`; `W4A8KV8` Quant.npu `16.02 / 0.5906` (vs ExecuTorch `28901.54 / 0.2865`, SpinQuant `20.61 / 0.5627`); `W4A4KV8` Quant.npu `17.96 / 0.5617` (vs SpinQuant `101.85 / 0.3560`).
  - **Qwen3-1.7B** (FP32 `22.64 / 0.5558`, Table 8): `W8A8KV8` Quant.npu `22.74 / 0.5390` (vs ExecuTorch `29.99 / 0.4882`, SpinQuant `28.64 / 0.5105`); `W4A8KV8` `31.68 / 0.4688` (vs SpinQuant `548.10 / 0.3489`); `W4A4KV8` `36.25 / 0.4393` (vs SpinQuant `5018.61 / 0.3112`).
  - **LLaMA-3-8B `W4A8KV8`** (FP32 `9.07` / Wino `0.7285`, Table 9): ExecuTorch `17.93 / 0.6756`, SpinQuant `22.37 / 0.6448`, **Quant.npu `11.88 / 0.7190`** (approaching per-block ExecuTorch-W4A16 `10.35 / 0.7182`).
  - **TinyLlama-1.1B `W4A8`** vs. MobileQuant (Table 10): FP32 `9.75 / 0.5087`, MobileQuant `11.95 / 0.4787`, **Quant.npu `11.43 / 0.4893`**.
- **Measured mobile NPU latency, memory, and energy (§5.2, Table 12, `:193-209, 601-618`):**
  - On Qualcomm SM8650 NPU: Quant.npu-W4A8 achieves up to **15.1% lower latency** than ExecuTorch-W4A16 with ~1% accuracy drop on LLaMA-3.2-3B-Instruct.
  - On Qualcomm SM8750 NPU (Table 12): Quant.npu-W4A8 boosts prefill TPS by ~20% across all four models (e.g., LLaMA-3.2-3B Persona-Chat `860.99 → 1033.19 TPS`, Qwen3-1.7B `1213.75 → 1456.50 TPS`), matches decode TPS, cuts peak memory by ~15–22% (LLaMA-3.2-3B `2433 → 1985 MB`, Qwen3-1.7B `1568 → 1219 MB`), and lowers per-run energy across all datasets.

### What it means for our goals

- **Direct blueprint for Tensor G6 LiteRT / Qualcomm QNN static-INT8 conversion:** Proves that **offline-folded `R_1, R_2` + static-aware joint optimization of `R` and linear-input scales + selective INT16/BF16 fallback on just the top 10% worst `down_proj` (`wo`) layers** recovers essentially FP32 quality at W8A8 (`16.42` vs `16.85` C4, `48.8%` LC win rate vs FP16) and strong W4A8/W4A4 with **zero online Hadamard overhead**.
- **Crucial failure warning for QAT/PTQ practitioners:** Do **not** blindly enable learnable static scales on unrotated heavy-tailed tensors (like `down_proj` inputs or linear outputs) during gradient-based scale/rotation optimization — the rounding-vs-clipping polarization destabilizes optimization; selectively exclude them from Stage 1 and either calibrate statically or promote the top 10% worst `down_proj` layers to 16-bit.

### What the paper does NOT show

- Does **not** test combining Quant.npu with **PrefixQuant** (prefixed outlier-token isolation) or **SVDQuant** (low-rank BF16 branch on `down_proj`), either of which could reduce or eliminate even the top-10% INT16 `down_proj` fallback.
- Does **not** evaluate encoder-decoder models (e.g., T5/MADLAD) or Google Tensor G6 LiteRT compilers.
