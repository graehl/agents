# Supervised audio segmentation and per-model length regimes

[G] Two grounded primary sources (independent groups; Lee et al. directly reproduces and extends Tsiamas et al. on MuST-C with both ST and ASR evaluation):

- Tsiamas et al., *SHAS: Approaching optimal Segmentation for End-to-End Speech Translation*, Interspeech 2022.
  [HTML](https://arxiv.org/html/2202.04774v3) · [PDF](https://arxiv.org/pdf/2202.04774v3) ·
  [extract](../related-work/extract/tsiamas2022-shas/html/2202.04774v3.md) ·
  [reading](../related-work/readings/tsiamas2022-shas.md).
- Lee et al., *Lightweight Audio Segmentation for Long-form Speech Translation*, Interspeech 2024.
  [HTML](https://arxiv.org/html/2406.10549v1) · [PDF](https://arxiv.org/pdf/2406.10549v1) ·
  [extract](../related-work/extract/lee2024-lightweight/html/2406.10549v1.md) ·
  [reading](../related-work/readings/lee2024-lightweight.md).

## Core finding: split-length ceiling is a per-model hyperparameter

Supervised boundary detectors (SHAS, Lee 2024) close most of the gap between heuristic pause splitting and manual sentence boundaries in speech translation. Crucially for ASR, Lee et al. show that **the maximum segment length `maxlen` must be matched to the downstream recognizer**: an overly generous `maxlen` causes severe AED deletion spikes even with high-quality semantic splitters—and a properly tuned `maxlen` can beat oracle human sentence segmentation.

## tsiamas2022-shas

Trains a Transformer frame classifier on the frozen 14th layer of wav2vec 2.0 / XLS-R 300M (208.5M parameters at inference) to predict inclusion-in-segment probabilities, evaluated via two-offset overlapping 20 s windows averaged per frame (`benchmark-reported`, `reproduced` by Lee 2024 on MuST-C).

Decoding uses **Probabilistic Divide-and-Conquer (`pDAC`)**: recursively split any span longer than `max` at \(\arg\min(p)\) whenever \(\min(p) < \text{thr}\) (subject to `min`). Across five MuST-C / mTEDx pairs, percentage of manual-segmentation BLEU retained:

| Segmenter | % of Manual BLEU |
|---|---:|
| WebRTC VAD | 81.3% |
| Fixed-length | 85.3% |
| DAC (longest-silence) | 89.2% |
| SHAS `pDAC` (monolingual) | 95.7% |
| SHAS `pDAC` (multilingual) | 96.3% |

A streaming online variant (`pSTRM`) is within 0.1 BLEU of offline `pDAC` on MuST-C en-de (25.57 vs. 25.67), showing that global offline pause ranking adds almost nothing over bounded online lookahead.

## lee2024-lightweight

Replaces SHAS's 208.5M XLS-R backbone with a **27.3M Conformer-M** pre-trained on ASR-with-punctuation CTC, run over 20 s windows with 2 s overlap (averaging overlap frame probabilities), thresholding \(p > 0.5\) and recursively splitting segments \(> \text{maxlen}\) at \(\arg\min(p)\) (`benchmark-reported`, `single-source`).

Key ASR and ST findings on MuST-C En-De / En-Ja:
- **Per-model `maxlen` sensitivity:** Fairseq-ST peaks at `maxlen = 20 s`, whereas SeamlessM4T-v2 peaks at `maxlen = 10 s`. Applying SHAS with `maxlen = 20 s` to SeamlessM4T-v2 spikes En-De ASR WER from **14.70% to 23.61%** (+8.91 points) and costs ~1.5 BLEU in ST.
- **Beating oracle segmentation on AED ASR:** At tuned `maxlen = 10 s`, SeamlessM4T-v2 ASR WER beats oracle manual sentence boundaries (**12.85% vs. 14.58%** on En-De; **12.45% vs. 12.91%** on En-Ja; `maxlen = 8 s` reaches **12.35% / 11.70%**) because oracle sentences include long utterances that trigger AED deletions.
- **Cost vs. heuristics:** Even at 27.3M parameters, a learned Conformer segmenter requires a dedicated neural pre-pass and ASR+punctuation training data; neither SHAS nor Lee et al. tests whether a zero-parameter acoustic pause heuristic tuned to the same per-model `maxlen` closes most of the ASR gap.
