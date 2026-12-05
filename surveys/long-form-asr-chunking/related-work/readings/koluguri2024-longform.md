**Source:** *Investigating End-to-End ASR Architectures for Long Form Audio Transcription* — [PDF](https://arxiv.org/pdf/2309.09950v2) · [arXiv](https://arxiv.org/abs/2309.09950v2)

# koluguri2024-longform

2026-12-05, 4-neon-high. Purpose: compare encoder local attention vs. full attention and CTC vs. RNN-T decoders on single-pass long-form audio (accuracy, max duration, RTF, short-to-long WER drift). Read: lines 1–375 (full text and Tables 1–5).

**Claims.** Standard full-attention Conformer OOMs at 12 min on a 48 GB A6000 GPU, whereas FastConformer (8× subsampling) with Limited Context Attention (LCA, ±128 frames ≈ ±10 s) plus one global attention token (GT) transcribes up to 467 min (~8 h) in a single pass ([extract](../extract/koluguri2024-longform/html/2309.09950v2.md):155). Fine-tuning FastConformer with LCA+GT drops long-form RNN-T WER from 24.67% to 19.49% on Earnings-22 and from 37.35% to 28.75% on CORAAL ([extract](../extract/koluguri2024-longform/html/2309.09950v2.md):195-197,272-292). Comparing decoders, RNN-T is 10× slower than CTC at 30 s and 43× slower at 100 min ([extract](../extract/koluguri2024-longform/html/2309.09950v2.md):217-223). On TED-LIUM3 short-form (mean 8.15 s) vs. long-form, CTC exhibits smaller long-form WER degradation (+0.10 on QuartzNet2; +0.63/+0.64 on FastConformer) than RNN-T (+0.81; +1.46/+1.01), and beats RNN-T prior to FT+LCA+GT ([extract](../extract/koluguri2024-longform/html/2309.09950v2.md):298-360).

**Means for us.** Directly supports our hypothesis that frame-level monotonic decoders (CTC, and bounded-lookback transducers) scale cleanly to long stitched/local-context encodings where autoregressive AED decoders fail, and shows ±10 s local encoder context + minimal global context suffices for multi-hour audio.

**Not shown.** AED cross-attention decoders; external silence-splitting + concat baselines compared against single-pass LCA+GT; overlapping-window encoder stitching without modifying attention kernels.

**Leads worth fetching.** ChunkFormer (`le2025-chunkformer`, already fetched) extends FastConformer-style limited context to masked chunking up to 980 min.
