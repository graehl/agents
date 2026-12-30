**Source:** *Outlier-Safe Pre-Training for Robust 4-Bit Quantization of Large Language Models* — [PDF](https://arxiv.org/pdf/2506.19697) · [arXiv](https://arxiv.org/abs/2506.19697)

## 2026-12-30

- **Contributing-model:** 4-neon
- **Purpose:** Ground Outlier-Safe Pre-Training (OSP: Muon + Single-Scale RMSNorm + EmbProj) and check its BF16 cost, component ablations, and quantization regime (`surveys/quantization-outlier-suppression/`).
- **Coverage read:** Full paper (`extract/park2025-osp/html/2506.19697.md:1-1085`, Abstract, §§1–6, Limitations, Tables 1–5, Figs. 1–11, Appendix A.1–A.4).

### Layer 0 — Triage card

- **Provenance:** Park, Lee, Yoon, Hwang, Kang (Korea Univ. / AIGEN Sciences), ACL 2025 / arXiv:2506.19697; code: `dmis-lab/Outlier-Safe-Pre-Training`.
- **Delta over baseline:** Replaces standard AdamW + per-channel RMSNorm pretraining with three coupled changes: (1) **Muon** on 2D hidden weights (keeping Adam on embeddings for speed/convergence), (2) **Single-Scale RMSNorm (`SSNorm`)** \(\gamma \cdot x / \|x\|_2\) with a single scalar \(\gamma \in \mathbb{R}\), and (3) **learnable full-rank embedding projections (`EmbProj`)** after input embedding and before unembedding (orthogonally initialized, algebraically folded into embeddings post-training).
- **Evidence ceiling & failure boundary:** `single-source` on 1.4B LLaMA up to 1T tokens (2% wall-time overhead, 33% lower memory vs. Adam on TPU-v4). **Two major caveats missed by abstract-only reads:** (1) In Appendix Table 5 (unquantized 16-bit at **1T tokens**), `Muon (OSP)` trails matched `Adam` by **-1.5 points** (`44.4` vs. `45.9` avg; GSM8K `10.5` vs `14.5`, CSQA `37.6` vs `40.6`, HS `61.3` vs `64.0`), and in Table 2 `EmbProj` alone drops 100B 16-bit avg `41.5 → 40.0` (PPL `11.4 → 12.3`) while Muon used `LR=5e-4` without Moonlight's RMS-matched scaling; (2) all quantization evals use standard QuaRot/SpinQuant-style **RTN / dynamic per-token** activation quant, NOT static per-tensor activation ranges.
- **Adopt-when trigger:** Adopt the **insight** that Muon alone (with Adam on embeddings + per-channel RMSNorm) leaves excess kurtosis at `1575` and must be paired with norm/head-boundary controls (`SSNorm` + `HadaSmooth` or `EmbProj`), **not** blind acceptance of the full OSP recipe as "zero BF16 loss" — always check BF16 parity (especially testing `Muon + SSNorm` without `EmbProj`, or replacing `EmbProj` with zero-param `HadaSmooth` from `xu2026-incoherent-feedback`).

### Claims and verified numbers

- **Optimizer overhead on TPU-v4-512 (Table 1, `extract/park2025-osp/html/2506.19697.md:142-151`):** Adam `4.07M TPS (100%)`, \(O(36LD^2)\) mem, `2m30s` JAX build; **Muon `3.99M TPS (97.9%)`**, \(O(24LD^2)\) mem (`-33%`), `3m48s`; Shampoo `3.07M (75.5%)`, \(O(\frac{338}{3}LD^2)\), `24m24s`; SOAP failed to build within `≥3h`. Applying Muon to embedding matrices adds another `6%` throughput loss (`:222`).
- **100B-token component ablation (1.4B LLaMA, 10-bench Avg & WikiText-2 PPL; Table 2, `:177-218`):**
  - `Adam` (baseline): Ex. Kurt `1818.56`, 16-16-16 `41.5 / 11.4`, W4A8 `39.7 / 21.6`, W4A4 RTN `26.5 / 1e5`.
  - `Muon† (no Adam on emb)`: Ex. Kurt `361.35`, 16-16-16 `41.0 / 11.7`, W4A8 `38.4 / 14.8`, W4A4 RTN `26.3 / 1e6` (+FFN Had `33.3 / 24.5`).
  - `Muon (Adam emb, standard RMSNorm)`: Ex. Kurt **`1575.12`** (Muon alone does NOT eliminate outliers!), 16-16-16 `41.5 / 11.4`, W4A8 `40.0 / 13.8`, W4A4 RTN `29.4 / 934.3` (+FFN Had `38.6 / 15.7`).
  - **`Muon + SSNorm` (no EmbProj):** Ex. Kurt **`66.69`**, 16-16-16 **`41.8 / 11.2`** (best 16-bit score in Table 2!), W4A8 **`41.0 / 12.4`**, W4A4 RTN `36.6 / 43.3` (+FFN Had `38.6 / 33.7`).
  - `Muon + EmbProj` (no SSNorm): Ex. Kurt `703.23`, 16-16-16 **`40.0 / 12.3`** (`-1.5` pt BF16 drop!), W4A4 RTN `31.0 / 99.7`.
  - **`Muon (OSP: SSNorm + EmbProj)`:** Ex. Kurt **`0.04`**, 16-16-16 `41.4 / 11.2`, W4A8 `40.6 / 12.2`, W4A4 RTN **`37.9 / 19.4`** (+FFN Had **`39.1 / 13.4`**), W4A4KV4 **`37.5 / 19.6`** (+FFN Had **`38.9 / 13.5`**).
- **1T-token production run (1.4B LLaMA; Tables 3 & 5, `:566-660, 818-910`):**
  - **Unquantized 16-bit (Table 5):** `Adam` **`45.9`** avg vs. `Muon (OSP)` **`44.4`** avg (`-1.5` pts: ARC `59.5→57.5`, CSQA `40.6→37.6`, GSM8K `14.5→10.5`, HS `64.0→61.3`, MMLU `39.5→38.5`, WG `56.6→55.8`).
  - **4-bit quantized (Table 3):** `Adam` collapses to `26.5` (and all 12 open-source 1.1B–1.8B models collapse to `26.2–29.3`); `Muon (OSP)` retains **`35.7`** (still an `-8.7` pt drop from its `44.4` 16-bit score under bare RTN).
- **Composability with PTQ at 1T (4-bit WikiText-2 PPL; Table 4, `:664-678`):**
  - RTN: Adam `14475.51` vs. OSP `45.92`; +FFN Had: `4794.00` vs `19.27`; +GPTQ: `3723.46` vs `14.29`; +QuaRot: `16.62` vs `14.38`; +SpinQuant: `14.94` vs `13.66`.
- **Attention sinks persist WITHOUT massive activations (§5.2, Figs. 5–6, `:684-715`):** OSP eliminates `>6σ` massive activations completely, yet threshold-filtered attention sinks on token 1 persist — implemented via broadly distributed Q/K channels and balanced logits rather than concentrated negative-infinity logits.

### What it means for our goals

- **Essential nuance for from-scratch guidance:** Muon alone is NOT outlier-free (`Ex. Kurt 1575`) because per-channel RMSNorm \(\gamma\) and Adam-updated embedding/unembedding boundaries still create a privileged basis!
- **Separating the safe wins from the risky piece:** `Muon + SSNorm` **improved** 16-bit quality at 100B (`41.8` vs `41.5`) and crushed W4A8 (`12.4` vs `21.6` PPL) while cutting kurtosis `27×` (`1818 → 66.7`); meanwhile `EmbProj` caused a `-1.5` pt 16-bit drop alone at 100B and likely contributed (alongside untuned Muon LR `5e-4` without RMS matching) to the `-1.5` pt 1T BF16 deficit in Appendix Table 5. Check `xu2026-incoherent-feedback` (**HadaSmooth**) for a zero-parameter alternative to `EmbProj`, and `vlassis2025-beyond-outliers` for whether excess kurtosis predicts actual PTQ error across optimizers!

### What the paper does NOT show

- **No static per-tensor activation quantization evaluation** (crucial gap for mobile TPUs/NPUs like Tensor G6 LiteRT / QNN).
- No SFT/post-training evaluation (cf. `li2026-muon-adamw-reversal` on Muon SFT forgetting at high TPR, and whether AdamW SFT re-introduces outliers into an OSP checkpoint).
- No ablation of `SSNorm` + `G1` gated attention or `Peri-LN`, and no scale test beyond 1.4B.
