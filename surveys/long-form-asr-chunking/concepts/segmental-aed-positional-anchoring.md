# Segmental AED decoding and cross-attention positional anchoring

[G] Grounded primary source (`single-source`, Apple, Interspeech 2026):

- Swietojanski et al., *Segmental Attention Decoding With Long Form Acoustic Encodings*, Interspeech 2026 (arXiv Dec 2025).
  [HTML](https://arxiv.org/html/2512.14652v1) · [PDF](https://arxiv.org/pdf/2512.14652v1) ·
  [extract](../related-work/extract/swietojanski2026-segmental/html/2512.14652v1.md) ·
  [reading](../related-work/readings/swietojanski2026-segmental.md).

## Why continuous stitched encodings break standard AED decoders

Cross-attention in an attention-based encoder–decoder (AED) is permutation-invariant with respect to encoder frame order unless positional information survives into the encoder keys/values. Short-form AED models appear to work without explicit cross-attention positional encodings because they implicitly anchor decoding start and stop on **segment-boundary truncation cues** (start-of-utterance / end-of-utterance encoder edge states). When the same decoder is fed continuous **Long-Form Encodings (LFE)**—whether from a long-context streaming encoder or from overlapping encoder stitching—those edge truncation cues vanish, causing catastrophic repetition loops and missing EOS emissions.

## swietojanski2026-segmental

Diagnoses and repairs LFE decoding on an AED model trained on short-form encodings (SFE baseline: 5.1% AD / 4.7% CAT WER; `benchmark-reported`, `single-source`, Table 1):

| Configuration | AD WER (%) | CAT WER (%) | Mechanism |
|---|---:|---:|---|
| SFE baseline (short-form segments) | 5.1 | 4.7 | Separate short encodings |
| LFE (naive continuous encoding) | 295.0 | — | Permutation collapse: repetitions + no EOS |
| LFE + segment concatenation only | 295.0 | — | Still lacks boundary/position anchor |
| LFE + Expanded Acoustic Context (AC) | 40.3 | — | Partial boundary recovery |
| LFE + per-segment cross-attention PE only | 145.0 | — | Position alone without acoustic context insufficient |
| **LFE + AC + PE** | **5.0** | **4.5** | Recovers and beats SFE CAT (4.7%) |
| **LFE + AC + PE + CTC semantic seg (`_segE`)** | **4.8** | **4.3** | Hybrid: continuous encoder + CTC-segmented AED decode |

## Direct implication for encoder stitching

This result independently confirms the two-part requirement derived in `~/draft/scripts/asr_chunked_encoding.py` and `~/fusion`'s `--global-positions` Whisper rewrite:
1. **Stitched AED encodings require explicit global/segmental positional anchoring** (`PostStitchPositionLayer` or global-offset sinusoidal injection before self-attention), because resetting each window to frame 0 or center-averaging window positions leaves cross-attention without monotone timeline cues.
2. **Continuous encoder + segmented AED decode (`_segE`) is an intermediate architecture** between pure split-recognize-concat and full single-pass stitched AED: encode continuously (or via overlapping stitched windows) so acoustic context crosses pauses, then segment the decoder pass using CTC/pause boundaries so AED cross-attention never exceeds its safe length regime.
