---
name: Quantization and Activation Outliers
gloss: "From-scratch outlier-free Transformer pretraining (attention sinks, normalization, optimizers, LM-head feedback) and static-activation INT8/low-bit quantization (PTQ, reparameterization, QAT) for edge NPUs and TPUs."
aliases: [activation outliers, outlier-free pretraining, static activation quantization, static INT8, mobile NPU quantization]
survey: surveys/quantization-outlier-suppression/
updated: 2026-12-30
---

# Quantization and Activation Outliers

> From-scratch outlier-free Transformer pretraining (attention sinks, normalization, optimizers, LM-head feedback) and static-activation INT8/low-bit quantization (PTQ, reparameterization, QAT) for edge NPUs and TPUs.

**Grounded survey:** [surveys/quantization-outlier-suppression/survey.md](../surveys/quantization-outlier-suppression/survey.md) (23 primary papers fetched and read through 2026-12-30, plus [frontier overlay](../surveys/quantization-outlier-suppression/frontier.md) and 6 concept pages).

## Key distinctions tracked in this field

- **Three independent outlier root causes in pretraining:** (1) softmax no-op attention sinks (`bondarenko2023-quantizable`, `sun2024-massive-activations`, `gu2024-attention-sink`, `qiu2025-gated-attention`), (2) Pre-LN exponential residual variance growth and per-channel norm-gain amplification (`kim2025-peri-ln`, `he2024-outlier-features`, `park2025-osp`), and (3) AdamW rank-1 common-mode feedback at the LM head (`xu2026-incoherent-feedback`).
- **Kurtosis / MMR is NOT sufficient for PTQ:** Across optimizers, cross-layer error amplification \(A_\ell\) reverses single-layer outlier metrics (`vlassis2025-beyond-outliers`).
- **Static per-tensor vs. dynamic per-token activation quantization:** Dynamic GPU benchmarks (`QuaRot`, `SpinQuant`, `DuQuant`, `FlatQuant`, `OSTQuant`) do not transfer verbatim to static per-tensor mobile NPUs/TPUs without outlier-token isolation (`PrefixQuant`), zero-online-WHT selective static optimization (`Quant.npu`), low-rank BF16 outlier absorption (`SVDQuant`), or KD-anchored QAT (`gemma2025-gemma3`, `panferov2025-quest`).

## Related fields & surveys

- [Frontier LLM architectural & training techniques](../surveys/frontier-llm-techniques/survey.md) (`G1` gated attention, Muon/MuonClip, mHC, Block AttnRes, FP8)
- [Transformer building-block variations](../surveys/transformer-building-blocks/survey.md) (output timing, normalization)
- [Shared ML model development](../topics/ml-model-development.md) (actionable from-scratch & static-INT8 operational defaults)
