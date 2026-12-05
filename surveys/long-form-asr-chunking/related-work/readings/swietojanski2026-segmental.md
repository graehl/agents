**Source:** *Segmental Attention Decoding With Long Form Acoustic Encodings* — [PDF](https://arxiv.org/pdf/2512.14652v1) · [arXiv](https://arxiv.org/abs/2512.14652v1)

# swietojanski2026-segmental

2026-12-05, 4-neon-high. Purpose: check recent (2025–2026) work on feeding continuous long-form / stitched acoustic encodings into an AED cross-attention decoder and whether positional anchoring is required. Read: lines 1–260 (abstract, problem diagnosis, method, Table 1).

**Claims.** Diagnoses why an AED model trained on short-form encodings (SFE, 5.1% AD / 4.7% CAT WER) catastrophically fails when given continuous long-form acoustic encodings (LFE), spiking to 295% WER via repetition loops and missing EOS: cross-attention is permutation-invariant over encoder frames, so short-form AED implicitly anchors order using segment-start/end truncation cues that vanish inside continuous LFE ([extract](../extract/swietojanski2026-segmental/html/2512.14652v1.md):45-144). Concatenating short segments alone remains at 295% WER; adding Expanded Acoustic Context (AC) alone drops WER to 40.3%; adding per-segment cross-attention positional encodings (PE) alone reaches 145% WER; combining AC + PE recovers full accuracy at 5.0% AD / 4.5% CAT WER (beating SFE's 4.7% CAT), and adding CTC-driven semantic segmentation (`_segE`) reaches 4.8% AD / 4.3% CAT ([extract](../extract/swietojanski2026-segmental/html/2512.14652v1.md):129-200).

**Means for us.** Independent Apple (Interspeech 2026) confirmation of our exact theoretical diagnosis in the encoder-stitching paper: stitching encoder frames without explicit post-stitch / cross-attention positional anchoring leaves an AED decoder blind to global order inside long encodings, and combining global/segmental cross-attention PE (`PostStitchPositionLayer` / `--global-positions`) with acoustic boundary context is necessary for AED to match or beat split-recognize-concat. Also introduces CTC-guided semantic segmentation of LFE as a hybrid between pure stitching and silence-splitting.

**Not shown.** Zero-shot / frozen-encoder stitching without retraining the AED decoder; non-English or low-resource regimes; latency vs. WhisperX-style batched split-and-concat.

**Leads worth fetching.** None required for this pass; anchor reference for our AED positional reconstitution section.
