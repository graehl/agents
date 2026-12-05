**Source:** *SHAS: Approaching optimal Segmentation for End-to-End Speech Translation* — [PDF](https://arxiv.org/pdf/2202.04774v3) · [arXiv](https://arxiv.org/abs/2202.04774v3)

# tsiamas2022-shas

2026-12-05, 4-neon-high. Purpose: establish the supervised audio-segmentation upper bound (`pDAC` / `pSTRM`) and compare it directly against VAD, fixed-length, and DAC baselines. Read: full text (lines 1–171).

**Claims.** Trains a binary frame-level split-probability classifier on top of the frozen 14th layer of wav2vec 2.0 / XLS-R 300M (208.5M inference parameters) using manual corpus boundaries as supervision, running inference over overlapping 20 s windows (two offset passes averaged) ([extract](../extract/tsiamas2022-shas/html/2202.04774v3.md):33-60). Probabilistic Divide-and-Conquer (`pDAC`) recursively splits segments longer than `max` at `argmin(p)` above threshold `thr` (respecting `min`), retaining 95.7% (monolingual) and 96.3% (multilingual) of manual-segmentation BLEU across five MuST-C/mTEDx pairs, versus 89.2% for DAC, 85.3% for fixed-length, and 81.3% for WebRTC VAD ([extract](../extract/tsiamas2022-shas/html/2202.04774v3.md):23,105-111). A streaming variant (`pSTRM`) lags offline `pDAC` by only 0.1 BLEU on MuST-C en-de (25.57 vs. 25.67) ([extract](../extract/tsiamas2022-shas/html/2202.04774v3.md):132).

**Means for us.** Sets the high-watermark for supervised semantic/prosodic segmentation, but at ~208M extra parameters (a full XLS-R encoder before the recognizer). Also confirms two structural facts: (1) pure VAD trails even blind fixed-length cuts, and (2) online streaming pause search (`pSTRM`) recovers nearly all of offline global divide-and-conquer (`pDAC`), supporting lightweight online heuristics when `max` is tuned to the downstream recognizer.

**Not shown.** ASR WER evaluation; runtime/memory overhead on edge/phone hardware; behavior on noisy/multi-speaker audio without clean punctuation-aligned training boundaries.

**Leads worth fetching.** Lee et al. 2024 (`lee2024-lightweight`, already fetched) directly compresses SHAS by 7.6× and evaluates ASR WER across `maxlen` regimes.
