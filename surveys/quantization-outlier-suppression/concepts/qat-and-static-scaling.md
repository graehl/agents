# QAT, Scheduling & Static-Scale Optimization

**Status:** grounded (4 primary papers read in full + cross-links to `zhang2026-quantnpu`, `hu2025-ostquant`, `vlassis2025-beyond-outliers`).
**Last updated:** 2026-12-30

## When PTQ is not enough — and how modern QAT avoids destroying pretrained models

When PTQ (even with offline rotations or prefix isolation) leaves an unacceptable accuracy gap — especially for sub-8-bit weights, strict static per-tensor activations on outlier-heavy checkpoints, or models whose `down_proj`/`wo` activations cannot be rotated online — Quantization-Aware Training (QAT) adapts weights and/or quantization scales directly. Across 2025–2026 evidence, five concrete rules govern QAT:

| Mechanism / Paper | Target | Core finding | Key caveat / boundary |
| :--- | :--- | :--- | :--- |
| **ParetoQ** (`liu2025-paretoq`) | Weight QAT (`1–4`-bit, FP acts) | **~90% FP pretraining + ~10% QAT** strictly beats QAT-from-scratch at every bit-width; `3–4`-bit saturates in ~10B tokens (`LSQ`, `wd=0`, 10–20% L1 weight shift), `1–2`-bit needs ~30B (`SEQ` symmetric zero-free grid); 2-bit beats 4-bit on size & CPU speed Pareto frontier | **Weight-only** (activations stay FP16/BF16); does not test activation QAT or KL loss |
| **Gemma 3 QAT** (`gemma2025-gemma3`) | Production W4 / SFP8 + KV8 QAT | **~5,000 steps of self-distillation KD-QAT** (matching non-quantized checkpoint's sampled logit probabilities on matched pretrain+post-train data) adapts 1B–27B checkpoints cleanly | Tech report `2503.19786` gives recipe & memory footprints, no paired PTQ-vs-QAT table; targets weights+KV, not static per-tensor A8 |
| **QuEST** (`panferov2025-quest`) | W+A QAT from scratch (`1–4`-bit) | Hadamard Gaussian fitting + **Trust Gradient Estimation** (masking STE gradients on entries with error \(> \alpha^*/(2^b-1)\)) moves overtrained W+A QAT Pareto frontier to **INT4 W4A4** (`eff(4)=0.70`, beating FP4); **trust mask works even without Hadamard** (§4.6) | Full QuEST uses online WHT (~30% overhead on `down_proj`) + dynamic RMS scaling; tested up to 1.6B only |
| **SASQ** (`mao2025-sasq`) | Frozen-weight static-scale QAT (W8A8) | Optimizing **only** static activation scales (weights frozen) learns outlier clamping (`clamp` drives the entire effect, Table 3) | **Hard CE on WikiText-103 overfits PPL while losing `1.0–2.7 pp` zero-shot QA**, and pure static SASQ collapses on open-ended math (`MATH-500 3.0%` vs `81.2%`), forcing dynamic decode! |
| **Quant.npu** (`zhang2026-quantnpu`) & **OSTQuant** (`hu2025-ostquant`) | Joint rotation + static scale / KL-Top opt | (1) Never optimize static scales via backprop on **unrotated heavy-tailed tensors** (rounding-vs-clipping local minima destabilize opt — use two-stage selective opt, `zhang2026-quantnpu`); (2) Use **KL-Top (`k=1000`)** against FP logits instead of hard CE on small calibration sets (`+2.2–2.8 pp` ARC, `hu2025-ostquant`) | Still requires selective high-bit (`10%` of `down_proj` → INT16) or low-rank BF16 branch when online WHT is disallowed |

## Actionable QAT synthesis for static-INT8 / W4A8 mobile deployment

1. **Never QAT from scratch when full-precision pretraining is affordable:** `liu2025-paretoq` proves ~90% FP pretraining (using an outlier-free architecture from [from-scratch-outlier-suppression.md](from-scratch-outlier-suppression.md)) followed by a short QAT stage strictly dominates from-scratch QAT.
2. **Always anchor QAT with logit self-distillation (`KL-Top` / sampled-logit KD), not hard CE on a small corpus:** Both `hu2025-ostquant` Table 1 and `mao2025-sasq` Table 1 show hard CE on WikiText overfits perplexity while degrading downstream zero-shot accuracy by `1–3 pp`. Self-distillation against the frozen BF16 checkpoint's top-\(k\) logits (`k=256–1000`, `gemma2025-gemma3` / `hu2025-ostquant`) on a matched task mixture prevents capability drift and works in as few as `~5,000` steps.
3. **Why naive outlier-penalty CPT hurts BF16 while true KD-QAT succeeds:** Penalizing activation norms directly on an already-converged checkpoint fights the model's pretrained sink/residual basin without telling weights which directions quantization actually destroys. By contrast, fake-quantized **KD-QAT** (with `wd=0` per `liu2025-paretoq`, LSQ scale gradients or QuEST trust-masked STE gradients `panferov2025-quest`, and selective exclusion or high-bit promotion of unrotated heavy-tailed `down_proj` scales per `zhang2026-quantnpu`) adapts weights *only* where quantization error actually shifts teacher logits.
4. **Optimizer interaction under QAT (`vlassis2025-beyond-outliers`):** Unlike RTN PTQ (where Muon suffers severe cross-layer error amplification), under 4-bit QuEST QAT, **Muon** (`67.08%`) slightly edges **AdamW** (`66.82%`) in absolute accuracy at 1.5B, while **Shampoo** achieves the smallest BF16→QAT drop (`-1.20` vs Muon `-2.11`).

## Key papers

- `liu2025-paretoq` — [reading note](../related-work/readings/liu2025-paretoq.md)
- `panferov2025-quest` — [reading note](../related-work/readings/panferov2025-quest.md)
- `mao2025-sasq` — [reading note](../related-work/readings/mao2025-sasq.md)
- `gemma2025-gemma3` — [reading note](../related-work/readings/gemma2025-gemma3.md)
- Cross-referenced: `zhang2026-quantnpu`, `hu2025-ostquant`, `vlassis2025-beyond-outliers`.
