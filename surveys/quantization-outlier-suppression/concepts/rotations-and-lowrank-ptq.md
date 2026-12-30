# Rotations, Affine Transforms & Low-Rank Absorption (PTQ)

**Status:** grounded (5 primary papers read in full; cross-linked with [static-activation-ptq.md](static-activation-ptq.md)).
**Last updated:** 2026-12-30

## The core distinction: offline-folded vs. online transforms, and dynamic vs. static scales

Transform-based PTQ methods eliminate outliers by inserting an invertible pair \(G, G^{-1}\) around linear layers \(XW = (XG)(G^{-1}W)\) — or, in SVDQuant, absorbing post-smoothing weight outliers into a tiny 16-bit low-rank branch. On **datacenter GPUs with per-token dynamic activations**, these methods now push W4A4 to `<1%` accuracy loss even at 70B–671B scale (`sun2024-flatquant`). On **mobile NPUs/TPUs requiring static per-tensor activation ranges and minimal online FP ops**, however, the methods split sharply:

| Method | Paper | Transform family | Online activation ops? | Activation quant evaluated | Headline LLaMA-3-8B W4A4 (or domain) | Direct static mobile NPU viability |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **QuaRot** | `ashkboos2024-quarot` | Random Hadamard (`R_1, R_2` offline; `R_3, R_4` online) | **Yes** (`down_proj`, `o_proj`, post-RoPE Q/K) | Dynamic per-token | `8.16` Wiki / `65.79%` (GPTQ) | **Poor verbatim:** collapses under static per-tensor (`PPL 141–482`); offline `R_1, R_2` reusable |
| **SpinQuant** | `liu2024-spinquant` | Cayley-learned Stiefel `R_1, R_2` + optional online Hadamard `R_3, R_4` | Optional (`no_had` = **None**; `had` = `R_3, R_4`) | Dynamic per-token | `had`: `7.39 / 68.70%`; `no_had` W4A8: `6.7 / 68.6%` (W4A4 `18.6`) | `no_had` works at dynamic W4A8, but dynamic-trained `R` collapses when deployed statically (`1187.69` C4 in `zhang2026-quantnpu`); must co-optimize with static scales (`Quant.npu`) |
| **DuQuant** | `lin2024-duquant` | Smooth \(\Lambda\) + greedy block-diag rotation + zigzag permutation | **Yes** (online block rot + permute every layer) | Dynamic per-token | `8.06 / 67.72%` (`+LWC`, RTN) | **Low:** online rotations + permutations + dynamic per-token scaling |
| **FlatQuant** | `sun2024-flatquant` | Per-layer Kronecker invertible affine \(P_1 \otimes P_2\) + scale + post-LCT | **Yes** (5 online FP16 Kronecker ops/layer) | Dynamic per-token | **`6.98 / 71.23%`** (RTN!); LLaMA-3-70B **`79.01%`** (`-0.94 pp`) | **SOTA on GPU** (2.3× prefill via fused Triton SRAM kernel); needs custom fused Kronecker ops + static calibration on NPUs |
| **OSTQuant** | `hu2025-ostquant` | Learned orthogonal \(O\) + diagonal scaling \(\Lambda\) + **KL-Top loss** | **Yes** (QuaRot `R_3, R_4`) | Dynamic per-token asymmetric | `7.29 / 65.37%` (9-task); LLaMA-3-70B `4.01 / 71.69%` | Offline `O+\Lambda` & **KL-Top distillation loss** (`k=1000`) are directly portable to static NPU pipelines |
| **SVDQuant** | `li2024-svdquant` | Smooth \(\lambda\) + **16-bit rank-\(r\) SVD branch** \(L_1 L_2\) + quantized residual \(R\) | **Low-rank 16-bit branch** (standard MatMul + Add!) | Dynamic per-token (W8) / group-64 (W4) on DiT/UNet | FLUX.1-dev W4A4 beats NF4 W4A16 (`3.0×` faster w/ Nunchaku); PixArt-\(\Sigma\) rescues `-1.23 → +0.88` IR | **High (selective):** applied only to the 2–5 worst `down_proj`/`wo` layers (folding \(\lambda^{-1}\) into `W_up`), requires **zero custom kernels** (standard BF16 MatMul + Add) and absorbs extreme outliers cleanly |

## Four load-bearing takeaways across this cluster

1. **Offline `R_1, R_2` are free, but `down_proj` (`wo`) is always the remaining bottleneck:** `liu2024-spinquant` proves that offline-only `R_1, R_2` (`SpinQuant_no_had`) already match full online Hadamard at dynamic W4A8 (`68.6%` vs `68.8%` on LLaMA-3-8B), while collapsing at W4A4 (`51.9%` vs `65.8%`) solely because `down_proj` inputs remain unrotated. Under **static** W8A8/W4A8 on outlier-heavy models, unrotated `down_proj` is likewise the dominant failure point (`zhang2026-quantnpu`, `lin2024-duquant`).
2. **Do not apply dynamic-optimized rotations to static deployment:** Even learned rotations (`SpinQuant`) optimized under per-token dynamic scaling fail catastrophically if frozen and deployed statically (`1187.69` C4 PPL, `zhang2026-quantnpu` Table 2). Rotations must be jointly optimized with static scales (`Quant.npu`) or paired with outlier-token isolation (`PrefixQuant`).
3. **SVDQuant's low-rank 16-bit outlier absorption (`li2024-svdquant`) is a powerful rotation-free generalization of static channel splitting:** SmoothQuant alone fails on `down_proj`/`wo` because migrating a `10^4×` activation outlier into `W_down` creates unquantizable weight outliers (`lin2024-duquant` §2). SVDQuant breaks this trade-off by folding \(\lambda^{-1}\) into the preceding layer (`W_up` for SwiGLU/GeGLU `down_proj` — zero runtime cost!) so the quantized input \(\hat{X}\) is bounded for **static INT8**, while absorbing the magnified rows of \(\hat{W} = \operatorname{diag}(\lambda)W\) into a tiny rank-16/32 BF16 branch \((\hat{X} L_1) L_2\) (where BF16's 8-bit exponent preserves full relative precision on scaled-down channels) and leaving an outlier-free residual \(R = \hat{W} - L_1 L_2\) for static INT8/INT4. *Note:* This selective static-INT8 LLM/MT `wo` application is a mechanistic transfer from `li2024-svdquant`'s diffusion benchmarks and still requires direct paired verification on the target Transformer.
4. **Post-transform learnable clipping (LCT) and KL-Top distillation loss are cheap universal upgrades:** `sun2024-flatquant` Table 18 shows learnable clipping *after* transformation adds `+4.15 pp` on LLaMA-3-8B W4A4 (`67.08% → 71.23%`), and `hu2025-ostquant` Table 1 shows replacing hard CE with **KL-Top (`k=1000`)** on small calibration sets eliminates calibration-corpus overfitting (`ARC-E 69.87 → 72.69`, `ARC-C 42.41 → 44.62`).

## Key papers

- `ashkboos2024-quarot` — [reading note](../related-work/readings/ashkboos2024-quarot.md)
- `liu2024-spinquant` — [reading note](../related-work/readings/liu2024-spinquant.md)
- `lin2024-duquant` — [reading note](../related-work/readings/lin2024-duquant.md)
- `sun2024-flatquant` — [reading note](../related-work/readings/sun2024-flatquant.md)
- `hu2025-ostquant` — [reading note](../related-work/readings/hu2025-ostquant.md)
- `li2024-svdquant` — [reading note](../related-work/readings/li2024-svdquant.md)
