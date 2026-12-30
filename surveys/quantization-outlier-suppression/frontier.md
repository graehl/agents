# Frontier overlay: provisional claims, void map & capstone ranking

**Mode:** grounded (overlay on [survey.md](survey.md); coverage cutoff 2026-12-30).
**Depth:** analysis only — provisional claim inbox, void map, and falsification-gated capstone ranking.

---

## Provisional claim inbox

Fresh (2025–2026), decision-relevant `provisional` / `single-source` claims from [survey.md](survey.md) not yet independently reproduced across labs:

### 1. HadaSmooth / Dual-Hadamard LM-head feedback suppression (`xu2026-incoherent-feedback`)
- **Claim & mechanism:** Fixed Kronecker Hadamard \(H\) before the LM head (+ \(H^\top\) on tied input embeddings) breaks AdamW rank-1 common-mode feedback (\(\|\mu\|_1 : 1 = \Theta(\sqrt{d})\|\mu\|_2\)) at 0 extra params, `+0.10%` step time, and **0.0% deploy cost** (`W_deploy <- WH`). On 9B MoE (134B tokens), `HadaSmooth + Frz-γ` slightly beats Base in BF16 (`61.89%` vs `61.58%`), cuts L24 top-1 share `207×`, and lifts zero-overhead static per-tensor W8A8 `+5.34 pp` (`49.70% → 55.04%`; `60.56%` w/ folded SmoothQuant).
- **Incumbent:** Standard RMSNorm \(\to\) LM head; Park et al. (`park2025-osp`) learnable `EmbProj` (which lost `-1.5` pts in 16-bit).
- **Regime:** Dense 400M–1.5B + 9B MoE (134B tokens), AdamW and Muon; single lab (Huawei), Dec 2026 preprint.
- **Omitted baselines / confounds:** Not yet tested jointly with `G1` post-SDPA gated attention or Peri-LN (uses standard Pre-LN + optional `Frz-γ`); not tested on encoder-decoder architectures or >1T token horizons.
- **Cheapest discriminating check:** Add `HadaSmooth` (`+ Frz-γ` on Output-RMSNorm) to a 300M–1B from-scratch Peri-LN + `G1` training run and compare matched BF16 + zero-overhead static per-tensor W8A8/W4A8 accuracy.
- **Revisit:** 2027-06-01.

### 2. Quant.npu fully static integer-only mobile NPU pipeline (`zhang2026-quantnpu`)
- **Claim & mechanism:** Drops all online Hadamards (`R_3, R_4`), pairs rotation/bit-width-aware static init with **two-stage selective optimization** (Stage 1 jointly optimizes offline `R_1, R_2` + static scales of linear inputs & weights only, excluding heavy-tailed unrotated outputs/KV/SiLU; Stage 2 statically calibrates the rest) + promoting top **10% most sensitive `down_proj` layers** to INT16. Achieves lossless static W8A8 (`16.42 / 0.6165` vs FP32 `16.85 / 0.6130` on LLaMA-3.2-3B-it), strong W4A8/W4A4, and `15.1%` lower SM8650 NPU latency (+20% SM8750 prefill TPS) than ExecuTorch-W4A16.
- **Incumbent:** ExecuTorch W4A16/W8A8, QuaRot, SpinQuant, MobileQuant.
- **Regime:** 1.1B–8B causal decoders on Qualcomm Hexagon SM8650/SM8750 (ExecuTorch), 512 optimization steps on WikiText-2; May 2026 preprint.
- **Omitted baselines / confounds:** Not compared head-to-head against PrefixQuant (`chen2024-prefixquant`) or selective SVDQuant low-rank BF16 branches (`li2024-svdquant`); keeps elementwise SiLU in 16-bit; untested on bidirectional encoders or LiteRT edge TPUs.
- **Cheapest discriminating check:** Run `Quant.npu`'s two-stage selective static opt (`R_1, R_2` + linear-input static scales) with **KL-Top (`k=512`)** loss on a target 1B–3B decoder or encoder-decoder, comparing top-10% `down_proj` INT16 vs. selective rank-16/32 BF16 SVDQuant.
- **Revisit:** 2027-06-01.

### 3. Cross-layer error amplification reverses Muon's PTQ advantage (`vlassis2025-beyond-outliers`)
- **Claim & mechanism:** At matched BF16 loss across 6 optimizers (`AdamW`, `Muon`, `PSGD`, `Scion`, `Shampoo`, `SOAP`), **Muon is worst on row-wise W4A4 RTN PTQ** (`47.75%` vs Shampoo `63.88%` / AdamW `62.51%`) despite lowest MMR, because linear gain \(G_\ell\) drives cross-layer error amplification \(A_\ell\); under 4-bit QuEST QAT, Muon (`67.08%`) edges AdamW (`66.82%`).
- **Incumbent:** Assumption that low kurtosis/MMR implies good PTQ (`park2025-osp`).
- **Regime:** 50M–1.5B OLMo2 + `ReLU²` + tied embeddings; row-wise RTN PTQ & QuEST QAT; ICLR 2026 (`single-source`).
- **Omitted baselines / confounds:** Tested row-wise dynamic RTN W4A4, **not** static per-tensor W8A8/W4A8 or Peri-LN + `SSNorm` + `HadaSmooth` architectures, and used `ReLU²` (not SwiGLU).
- **Cheapest discriminating check:** Evaluate matched `AdamW` vs. `Muon` vs. `SOAP` checkpoints *with* `Peri-LN + SSNorm + HadaSmooth` directly on **static per-tensor W8A8 and W4A8** (with and without `Quant.npu` calibration).
- **Revisit:** 2027-06-01.

### 4. Frozen-weight static activation scale QAT (`mao2025-sasq`)
- **Claim & mechanism:** Training only static per-channel activation scales with frozen weights learns outlier clamping (`Table 3`).
- **Regime & caveats:** Dec 2025 preprint; **hard CE on WikiText-103 overfits PPL while dropping zero-shot QA `1.0–2.7 pp`**, and pure static inference collapses on MATH-500 (`3.0%` vs `81.2%`), forcing dynamic decode. Treat as a cautionary result rather than a standalone recipe until re-tested with KL-Top distillation + static per-tensor constraints.
- **Revisit:** 2027-06-01.

---

## Void map

**Axes:** *Technique / Mechanism* \(\times\) *Validation Regime* (Controlled From-Scratch vs. Incumbent | Static Per-Tensor NPU/TPU | Bidirectional Encoder / Encoder-Decoder | Cross-Technique Composition).

| Mechanism | Controlled From-Scratch vs. Incumbent | Static Per-Tensor Mobile NPU / TPU | Bidirectional Encoder / Enc-Dec (MT / ASR) | Cross-Technique Composition |
| :--- | :--- | :--- | :--- | :--- |
| **Peri-LN + SSNorm + QK-Norm** | `filled` separately (`kim2025-peri-ln`, `park2025-osp`, `gemma2025-gemma3`) | `untried` end-to-end static INT8/INT4 ablation | `untried` (decoder-only benchmarks) | `untried` full stack `Peri-LN + SSNorm + G1 + HadaSmooth` |
| **Post-SDPA `G1` Gating** | `filled` (`qiu2025-gated-attention`) | `untried` static per-tensor W8A8/W4A8 benchmark | `partial` (encoder sink removal in `bondarenko2023-quantizable`, not `G1` MT/ASR) | `untried` with `HadaSmooth` & `Muon` |
| **HadaSmooth (`xu2026-incoherent-feedback`)** | `filled` 9B MoE (`xu2026-incoherent-feedback`) | `filled` static W8A8 simulated (`+5.34 pp`); `untried` on NPU compiler | `untried` (tied enc-dec / CTC / transducer heads) | `untried` with `Peri-LN + G1` |
| **Muon / SOAP / Shampoo** | `filled` BF16 + dyn RTN/QAT (`vlassis2025-beyond-outliers`, `he2024-outlier-features`) | `untried` matched static per-tensor W8A8/W4A8 across optimizers | `untried` | `untried` whether `Peri-LN + HadaSmooth` eliminates Muon's \(A_\ell\) PTQ penalty |
| **PrefixQuant (`chen2024-prefixquant`)** | N/A (PTQ) | `filled` GPU static sim w/ online WHT; `untried` **without `R_3, R_4`** on mobile NPU | `untried` (KV-prefix assumes causal mask; vision registers exist e.g. 2510.04547) | `untried`: **PrefixQuant + Quant.npu** (zero online WHT) |
| **Quant.npu (`zhang2026-quantnpu`)** | N/A (PTQ) | `filled` Hexagon SM8650/8750 (`zhang2026-quantnpu`) | `untried` | `untried`: **Quant.npu + PrefixQuant** or **+ KL-Top** or **+ SVDQuant `down_proj`** |
| **SVDQuant (`li2024-svdquant`)** | N/A (PTQ) | `untried` selective static-INT8 `down_proj`/`wo` on LLM/MT mobile TPU/NPU | `untried` | `untried`: **Quant.npu (`R_1, R_2`) + selective SVDQuant BF16 branch on worst `wo` layers** |

---

## Falsification-gated capstone ranking

### Rank 1: Selective SVDQuant low-rank BF16 branch (`down_proj`/`wo`) paired with offline `R_1, R_2` static PTQ on mobile TPUs/NPUs
- **Void & coordinates:** *SVDQuant \(\times\) Static Per-Tensor Mobile NPU/TPU & Encoder-Decoder* (`untried`).
- **Why unexplored:** `li2024-svdquant` targeted all layers of diffusion DiTs/UNets with custom fused CUDA kernels (`Nunchaku`) under dynamic group quantization, while mobile NPU work (`zhang2026-quantnpu`) resolved unrotated `down_proj` outliers by promoting whole layers to INT16. On SwiGLU/GeGLU `down_proj`, folding \(\lambda^{-1}\) offline into `W_up` and keeping a rank-16/32 BF16 branch on just the 2–5 worst `down_proj`/`wo` layers needs **zero custom kernels** (standard BF16 MatMul + Add), handles both causal decoders and bidirectional encoders, and may outperform whole-layer INT16 promotion in accuracy-per-latency.
- **Prior-art-checked:** Searched arXiv/web (2026-12-30) for `"SVDQuant" LLM static activation quantization OR "low-rank" "static" "down_proj" outlier 2025 2026 arXiv`. Found LLM toolkit ports of SVDQuant (AMD Quark / NVIDIA ModelOpt) for dynamic/microscaling FP4/INT4 on GPUs and static PTQ works like PrefixQuant, but no controlled study of selective unfused BF16 SVDQuant on `down_proj`/`wo` for strict static-INT8 mobile TPUs/NPUs or encoder-decoder models.
- **Impact:** **High** — immediately testable on any pretrained encoder-decoder or decoder checkpoint hitting static-INT8 `wo` blowup without retraining.
- **Tractability:** **High** — pure offline weight decomposition + graph rewrite (`W_up` fold + rank-16/32 BF16 residual branch) benchmarkable in hours.
- **Novelty-confidence:** **High**.

### Rank 2: Controlled full-stack from-scratch outlier-free ablation (`Peri-LN + SSNorm + G1 + HadaSmooth`) \(\times\) Optimizer (`AdamW` vs. `Muon` vs. `SOAP`) under true static per-tensor INT8/INT4
- **Void & coordinates:** *From-Scratch Stack \(\times\) Static Per-Tensor & Cross-Technique Composition* (`untried`).
- **Why unexplored:** The three outlier-suppression pillars (`kim2025-peri-ln` + `park2025-osp`, `qiu2025-gated-attention`, `xu2026-incoherent-feedback`) and the optimizer PTQ reversal (`vlassis2025-beyond-outliers`) were published independently in 2025–2026. Nobody has measured whether combining all three (a) composes additively without hurting BF16 quality, and (b) eliminates or preserves Muon's cross-layer error amplification \(A_\ell\) under static per-tensor W8A8/W4A8.
- **Prior-art-checked:** Checked citations and full texts of `park2025-osp`, `vlassis2025-beyond-outliers`, `xu2026-incoherent-feedback`, `kim2025-peri-ln`, and `qiu2025-gated-attention` (cutoff 2026-12-30). None combines all three architectural pillars or tests `vlassis2025-beyond-outliers`'s optimizer ranking under `Peri-LN + HadaSmooth` + static per-tensor quantization.
- **Impact:** **High** — settles the exact default architecture + optimizer recipe for all future from-scratch edge/mobile trainings.
- **Tractability:** **High** — clean 200M–1B controlled factorial on a single GPU/node.
- **Novelty-confidence:** **High**.

### Rank 3: Combining PrefixQuant offline sink isolation with Quant.npu's zero-online-WHT NPU pipeline (and extending sink/outlier isolation to bidirectional encoders)
- **Void & coordinates:** *PrefixQuant \(\times\) Quant.npu & Bidirectional Encoders* (`untried`).
- **Why unexplored:** `chen2024-prefixquant` kept QuaRot's online `R_3, R_4` Hadamards on GPUs and assumed a causal KV cache; `zhang2026-quantnpu` dropped online Hadamards on Hexagon NPUs without isolating sink tokens offline; bidirectional text encoders (T5/MT) lack a direct causal KV-prefix analog.
- **Prior-art-checked:** Searched arXiv/web (2026-12-30) for `"PrefixQuant" OR "attention sink" static quantization "encoder" OR "T5" OR "encoder-decoder" 2025 2026 arXiv`. Found vision-encoder register-token equivalents (arXiv:2510.04547), confirming no published zero-online-WHT `PrefixQuant + Quant.npu` fusion or bidirectional text-encoder static-INT8 study.
- **Impact:** **Medium–High** — could eliminate even Quant.npu's 10% INT16 `down_proj` fallback on causal decoders and clarify whether encoder `wo` spikes can be isolated cleanly.
- **Tractability:** **High** — 12-second offline sink detection + ExecuTorch/LiteRT static calibration ablation.
- **Novelty-confidence:** **High**.
