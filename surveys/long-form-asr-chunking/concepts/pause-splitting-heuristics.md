# Pause-based splitting heuristics and VAD cut-and-merge

[G] Two grounded primary sources (independent groups, distinct tasks and recognizers; no direct replication across the same corpus/model):

- Gaido et al., *Beyond Voice Activity Detection: Hybrid Audio Segmentation for Direct Speech Translation*, ICNLSP 2021.
  [HTML](https://arxiv.org/html/2104.11710v2) · [PDF](https://arxiv.org/pdf/2104.11710v2) ·
  [extract](../related-work/extract/gaido2021-hybrid/html/2104.11710v2.md) ·
  [reading](../related-work/readings/gaido2021-hybrid.md).
- Bain et al., *WhisperX: Time-Accurate Speech Transcription of Long-Form Audio*, Interspeech 2023.
  [HTML](https://arxiv.org/html/2303.00747v2) · [PDF](https://arxiv.org/pdf/2303.00747v2) ·
  [extract](../related-work/extract/bain2023-whisperx/html/2303.00747v2.md) ·
  [reading](../related-work/readings/bain2023-whisperx.md).

## Why naive VAD fails: length bounds matter more than raw silence detection

Pure Voice Activity Detection (WebRTC VAD) consistently underperforms even blind fixed-length cuts in sequence-to-sequence speech translation (`gaido2021-hybrid`, `tsiamas2022-shas`) because it splits on every brief pause, yielding ~3–4.5 s fragments that strip syntactic and acoustic context. Length-controlled pause heuristics fix this by combining a lower/target duration constraint with an upper bound (`MAX_LEN` / \(\tau\)), searching for quietest frames only when approaching the model's safe length limit.

## gaido2021-hybrid

Evaluates four non-learned segmentation baselines on direct speech translation (MuST-C and Europarl, `benchmark-reported`, `single-source`):

| Method | MuST-C en-de BLEU | Europarl en-de BLEU | Mechanism |
|---|---:|---:|---|
| WebRTC VAD | 21.87 | 18.51 | Split on every VAD silence (~3–4.5 s chunks) |
| SRPOL / DAC (Potapczyk 2020) | 22.26 | 20.49 | Offline recursive split on longest silence \(< \text{max\_len}\) |
| Fixed-length (20 s) | 23.86 | 23.27 | Blind cut every 20 s |
| Hybrid STRM (`[17, 20]` s) | 24.39 | 23.78 | Longest VAD pause in `[MIN_LEN, MAX_LEN]`, else forced cut at `MAX_LEN` |

Adding an eager split rule on pauses \(> 550\text{ ms}\) before `MIN_LEN` shrank average segment length to ~8 s, hurting MuST-C en-de (23.17 BLEU) while helping Europarl en-it (24.15 vs. 22.86 BLEU). Takeaway: eager splitting on medium pauses trades cross-clause context for fewer forced cuts, and the optimum is corpus- and model-dependent.

## bain2023-whisperx

Introduces **VAD Cut & Merge** for batched Whisper inference (`benchmark-reported`, `single-source`):
1. Run neural VAD (pyannote) to detect speech-active intervals.
2. **Min-cut:** split any continuous active interval exceeding `max_dur` at \(\arg\min(\text{vad\_score})\) within \([\text{max\_dur}/2, \text{max\_dur}]\).
3. **Greedy merge:** concatenate adjacent VAD segments up to \(\tau = 30\text{ s}\) so Whisper receives near-full windows without spanning long non-speech stretches.

Results on long-form ASR with Whisper large-v2 (batch=32):
- **11.8× speedup** over sequential Whisper while *improving* WER on TED-LIUM (9.70% vs. 10.52%) and Kincaid46 (11.8% vs. 12.5%).
- Lower insertion error rate (6.7% vs. 7.7% on TED-LIUM; 2.2% vs. 3.2% on Kincaid46) and fewer repeated 5-gram duplicates (189 vs. 221; 75 vs. 131).
- **Failure of unsegmented batching:** batched sliding-window Whisper without VAD pre-segmentation collapses to **78.78% WER** at batch=32.

## Placement of our local splitting heuristics

Three project heuristics in `~/draft` sit directly adjacent to Gaido STRM and WhisperX Cut & Merge but diverge on two operational axes—**forced mid-speech cuts** and **unvoiced edge retention**:

- `si/concat-segment-v1/segment.py` (energy-RMS baseline): 20 ms RMS threshold \(\max(0.05 \cdot p_{95}, 10^{-4})\), \(\ge 0.3\text{ s}\) unvoiced midpoints, greedy longest cut \(\le \text{MAX\_S}\), fallback to quietest frame in \([\tfrac{2}{3}\text{MAX\_S}, \text{MAX\_S}]\). Closest structurally to WhisperX `min-cut` + Gaido STRM, except zero-parameter (RMS, no neural VAD) and preserves unvoiced edges rather than stripping silence.
- `gaps/sketches/pause-hunting-segmenter.md` (**no-forced-cut `[W_min, W_max]` pause hunting**): sets `[W_min, W_max]` jointly from training and inference (encoder and decoder length capability, device cost, and hard split+concat vs stitched encoding; loosened from the earlier 20--30 s rule on 2026-12-06) and extends *past* the target to the next confident pause (\(\ge 0.3\text{ s}\), threshold to sweep) up to \(W_{\max}\), leaving the remainder whole rather than forcing a cut mid-word; cuts at pause midpoints without trimming silence or inserting padding (separate from the measured Albanian VAD `--vad-lead/trail-context=0.2` rule). Neither Gaido STRM (hard cut at `MAX_LEN`) nor WhisperX (`min-cut` inside `[max/2, max]`) implements soft-target overshoot with no forced cut up to a second ceiling.
- `scripts/asr_chunked_encoding.py` (**two-limit overlapping window scheduler**): uses \((W_{\text{pref}}, W_{\max})\) for overlapping encoder stitching—clips \(\le W_{\max}\) stay unsplit, longer clips snap interior window edges independently toward quiet audio within \(\pm\text{slack}\) up to \(W_{\max}\), with zero inserted padding between windows (center-weighted stitching suppresses edge effects directly).
