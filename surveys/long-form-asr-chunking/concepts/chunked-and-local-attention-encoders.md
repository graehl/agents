# Chunked and local-attention encoders for monotonic decoders

[G] Two grounded primary sources from independent groups (NVIDIA, Ho Chi Minh City University of Science), both evaluating Conformer-family encoders with CTC/RNN-T decoders on Earnings-21/22 and TED-LIUM3:

- Koluguri et al., *Investigating End-to-End ASR Architectures for Long Form Audio Transcription*, IEEE ICASSP 2024.
  [HTML](https://arxiv.org/html/2309.09950v2) · [PDF](https://arxiv.org/pdf/2309.09950v2) ·
  [extract](../related-work/extract/koluguri2024-longform/html/2309.09950v2.md) ·
  [reading](../related-work/readings/koluguri2024-longform.md).
- Le et al., *ChunkFormer: Masked Chunking Conformer For Long-Form Speech Transcription*, IEEE ICASSP 2025.
  [HTML](https://arxiv.org/html/2502.14673v1) · [PDF](https://arxiv.org/pdf/2502.14673v1) ·
  [extract](../related-work/extract/le2025-chunkformer/html/2502.14673v1.md) ·
  [reading](../related-work/readings/le2025-chunkformer.md).

## Bounded-context encoders scale seamlessly when paired with frame-level decoders

When the decoder is frame-synchronous (CTC) or bounded-lookback monotonic (RNN-T/TDT), replacing global quadratic self-attention with local or chunked encoder context removes OOM limits (reaching 8–16 h on a single GPU) without triggering AED-style repetition loops. These papers also expose two critical engineering constraints for chunked encoder training: training chunks must be shorter than training utterances so chunk boundaries are actually exercised, and BatchNorm breaks variable-length chunked batching unless replaced (LayerNorm) or stat-preserved.

## koluguri2024-longform

Evaluates QuartzNet, ContextNet, Conformer, and FastConformer (8× subsampling) on single-pass long-form audio (`benchmark-reported`, `single-source`):
- **Memory limit:** Full-attention Conformer OOMs at 12 min on a 48 GB A6000; FastConformer with **Limited Context Attention (LCA, ±128 frames ≈ ±10 s)** and **1 global token (GT)** processes up to **467 min** (~8 h).
- **Accuracy:** Fine-tuning FastConformer with LCA+GT drops RNN-T WER on Earnings-22 from **24.67% → 19.49%** and on CORAAL from **37.35% → 28.75%** (CTC: 24.24% → 22.37% and 37.79% → 35.23%).
- **CTC vs. RNN-T robustness and speed:** RNN-T is **10× slower** than CTC at 30 s and **43× slower** at 100 min. On TED-LIUM3 short-form (mean 8.15 s) vs. long-form, CTC loses less accuracy when shifting to long audio (+0.63/+0.64 WER on FastConformer vs. +1.46/+1.01 for RNN-T) and outperforms RNN-T before FT+LCA+GT.

## le2025-chunkformer

Proposes **ChunkFormer**, a 110M Conformer trained with masked chunk-wise attention/convolution (`[l_att, c, r]` frames) and LayerNorm in place of BatchNorm, decoded with **Overlapping Chunk Transformation (OCT)** and cumulative relative right context \(r_{\text{rel}} = r + \max(c, r)(N - 1)\) (`benchmark-reported`, `single-source`):
- **Scale & efficiency:** Processes up to **980 min** (16+ h) on an 80 GB GPU (`[128, 64, 128]`) vs. 15 min for Conformer and 675 min for FastConformer `[128, 1, 128]`. Masked batching on a mixed 1 s–1 h batch cuts full-model memory from 73.4 GB (FastConformer) / 34.5 GB (naive ChunkFormer) to **19.6 GB**, latency from 2.4 s / 2.7 s to **0.8 s**, and FLOPs from 64.3 T / 65.2 T to **19.3 T**.
- **Accuracy & training-chunk trap:** On LibriSpeech-trained checkpoints evaluated zero-shot on long audio, `[128, 64, 128]` reaches **21.32%** (TED-LIUM3), **31.73%** (Earnings-21), and **48.56%** (Earnings-22), beating Conformer 20 s buffered (54.91% on Earnings-22). Crucially, larger chunks (`[128, 256, 128]`, ~20 s) perform slightly *worse* (48.68% Earnings-22, 32.04% Earnings-21) because utterances shorter than 20 s fit in a single chunk and revert to full-context training, never learning chunk-boundary behavior.
