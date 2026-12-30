# Static-Activation PTQ for Pretrained Models (Mobile NPU / TPU Focus)

**Status:** grounded (4 primary papers read in full; cross-linked with [rotations-and-lowrank-ptq.md](rotations-and-lowrank-ptq.md) and [qat-and-static-scaling.md](qat-and-static-scaling.md)).
**Last updated:** 2026-12-30

## Why static activation quantization is a qualitatively harder problem than dynamic

Most 2024–2025 LLM quantization papers benchmark **per-token dynamic** activation quantization (computing \(\max_c |x_{t,c}|\) at runtime for every token \(t\)) on datacenter GPUs. Mobile NPUs and edge TPUs (e.g., Qualcomm Hexagon QNN/ExecuTorch, Google Tensor LiteRT) instead prefer or require **static per-tensor** activation quantization (a single fixed scale \(s\) shared across *all* channels and *all* tokens in a layer) and penalize or disallow arbitrary online FP transforms (like online Walsh–Hadamard transforms).

Under static per-tensor quantization, **two orthogonal outlier geometries** compound:
1. **Channel-wise outliers** (persistent across all tokens in a few fixed channels) — addressed by SmoothQuant scale migration, QSM, or offline rotations (\(R_1, R_2\)).
2. **Token-wise massive activations** (scalar spikes on 1–4 sink tokens like BOS / `"\n"` / `"."`, concentrated in `down_proj`/`wo` inputs and residual streams) — **NOT fixed by orthogonal rotations!** Hadamard rotation mixes channels *within* a token, leaving the sink token's \(\ell_\infty\) norm \(\sim 461\times\) higher than normal tokens (`chen2024-prefixquant`). Under per-token dynamic scaling, only the 1–2 sink tokens get a large scale; under static per-tensor scaling, those 1–2 tokens blow up the single shared scale for *every* token in the sequence, causing catastrophic collapse:
   - SmoothQuant-O3 static W8A8 on LLaMA-3-8B: PPL `14,022` (`son2024-cushioncache`).
   - `RTN + Hadamard + Grid Search + Static` W4A4KV4 on LLaMA-3-8B: PPL `141.02` (`chen2024-prefixquant`, Table 5).
   - Dynamic-trained SpinQuant converted to static deployment on LLaMA-3.2-3B-Instruct: C4 PPL `1187.69` (`zhang2026-quantnpu`, Table 2).

## Method comparison (static deployment reality check)

| Method | Paper | Static `down_proj`/`wo`? | Online WHT (`R_3`/`R_4`)? | Calibration / opt cost | Headline static result | Mobile NPU/TPU applicability |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **CushionCache** | `son2024-cushioncache` | Yes (per-tensor via KV prefix) | No | ~12 h (greedy token search + prefix tuning) | LLaMA-3-8B static W8A8: `7.37` (vs SQ `14022`, FP16 `6.14`) | Causal decoders; superseded by PrefixQuant in speed & accuracy |
| **PrefixQuant-O2** | `chen2024-prefixquant` | **Yes** (per-tensor via 1–4 FP16 prefix sink tokens) | **Yes** (`R_3, R_4`) | **12 s** (8B) / 1 min (70B) offline detection; +2.2h optional block FT | LLaMA-3-8B static W8A8 **`6.17`** (FP16 `6.14`); static W4A4KV4 **`71.08%`** (beats dyn SpinQuant `68.23%`) | Best causal-decoder accuracy; needs WHT or ablation without `R_3/R_4`; does not trivially cover bidirectional encoders |
| **Quant.npu** | `zhang2026-quantnpu` | **Yes** (static per-tensor + top 10% `down_proj` layers INT16) | **No** (offline `R_1, R_2` only!) | ~2.5 h (512 steps, 1.7B on 4×A40) | LLaMA-3.2-3B static W8A8 **`16.42` / `0.6165`** (FP32 `16.85 / 0.6130`); W4A8 **`19.16 / 0.5827`**; **15.1% faster** than W4A16 on Hexagon SM8650 | **Directly deployable on strict integer-only mobile NPUs**; transfers cleanly to encoder-decoder blocks |
| **MergeQuant** | `wang2025-mergequant` | **No** (`down_proj`/`o_proj` fall back to per-token dynamic!) | Optional (needed for top W4A4) | PTQ + LoRA compensation | LLaMA-3-8B W4A4 `7.92 / 68.51%` (partial static) | Useful **QSM** (folding per-channel scales into RMSNorm) + fixed-dim channel splitting for `q/k/v` & `up/gate`, but does **not** solve static `down_proj`/`wo` |

## Practical synthesis & diagnostic fork

When converting an already-pretrained model to static INT8 (or W4A8/W4A4) on a mobile NPU/TPU:

1. **Diagnose the outlier geometry of the offending layers (`wo` / `down_proj`, `o_proj`, residual) first:**
   - **Token-localized massive activations (1–4 sink tokens dominate per-tensor max):** In causal decoders, **PrefixQuant** (`chen2024-prefixquant`) isolates those 1–4 tokens into a static FP16 KV prefix in seconds, cutting `down_proj` max/median `461 → 2.4` and making static per-tensor W8A8 nearly lossless (`+0.01–0.03` PPL). For bidirectional encoders, verify whether outliers concentrate on BOS/EOS/punctuation (token-localized) vs. across all tokens (channel-localized) before attempting prefix isolation.
   - **Unrotated heavy-tailed `down_proj` / `wo` on strict zero-online-WHT NPUs:** Follow **Quant.npu** (`zhang2026-quantnpu`): fold offline `R_1, R_2` rotations, jointly optimize `R_1, R_2` + static scales **only on rotated linear inputs and weights** (mean-based init for rotated 4-bit, Max–Min for unrotated 8/16-bit), keep heavy-tailed unrotated outputs/KV/SiLU out of gradient scale optimization (calibrating them statically in Stage 2 so rounding-vs-clipping local minima do not destabilize training), and promote only the **top ~10% most sensitive `down_proj` layers** to 16-bit (or absorb their outliers into a tiny low-rank BF16 branch via SVDQuant — see [rotations-and-lowrank-ptq.md](rotations-and-lowrank-ptq.md)).
   - **Channel-localized structured outliers after RMSNorm (`q/k/v`, `up/gate`):** **MergeQuant**'s QSM (`wang2025-mergequant`) shows per-channel static scales can be folded losslessly into preceding FP16 RMSNorm weights (\(\gamma_k / s_k\)), with strong-channel splitting + Hessian neighbor pruning preserving hardware-friendly matrix dimensions.
2. **Never trust dynamic-PTQ scores as a proxy for static deployment:** Both `chen2024-prefixquant` and `zhang2026-quantnpu` independently prove that methods winning under per-token dynamic evaluation (QuaRot, SpinQuant, SmoothQuant) can suffer 10×–1000× PPL blowups the moment static per-tensor scales are enforced.

## Key papers

- `son2024-cushioncache` — [reading note](../related-work/readings/son2024-cushioncache.md)
- `chen2024-prefixquant` — [reading note](../related-work/readings/chen2024-prefixquant.md)
- `zhang2026-quantnpu` — [reading note](../related-work/readings/zhang2026-quantnpu.md)
- `wang2025-mergequant` — [reading note](../related-work/readings/wang2025-mergequant.md)
