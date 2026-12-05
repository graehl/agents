**Source:** *WhisperX: Time-Accurate Speech Transcription of Long-Form Audio* — [PDF](https://arxiv.org/pdf/2303.00747v2) · [arXiv](https://arxiv.org/abs/2303.00747v2)

# bain2023-whisperx

2026-12-05, 4-neon-high. Purpose: evaluate VAD Cut & Merge as the canonical modern ASR silence-split + batch-recognize + concat baseline, including its accuracy/hallucination contrast against sequential and sliding-window Whisper. Read: lines 1–420 (method, Cut & Merge algorithm, Tables 1–3).

**Claims.** Applies a neural VAD (pyannote) followed by a two-step Cut & Merge heuristic: `min-cut` splits any continuous active-speech region exceeding `max_dur` at `argmin(vad_score)` inside `[max_dur/2, max_dur]`, then greedy `merge` joins adjacent VAD segments up to a maximum duration `tau = 30 s` so Whisper receives near-full windows without crossing silences unnecessarily ([extract](../extract/bain2023-whisperx/html/2303.00747v2.md):52-133). Enabling batch=32 parallel Whisper transcription yields an 11.8× speedup over sequential Whisper while *improving* WER on TED-LIUM (9.70 vs. 10.52) and Kincaid46 (11.8 vs. 12.5), cutting IER (6.7 vs. 7.7; 2.2 vs. 3.2) and 5-gram repetition duplicates (189 vs. 221; 75 vs. 131) ([extract](../extract/bain2023-whisperx/html/2303.00747v2.md):272-285,324-353). Crucially, naive batched sliding-window Whisper *without* VAD pre-segmentation collapses to 78.78% WER at batch=32 ([extract](../extract/bain2023-whisperx/html/2303.00747v2.md):330).

**Means for us.** Directly validates our core paper claim that silence-split → separate recognition → concatenation is a strong primary baseline and deployment fallback for AED models like Whisper—often beating sequential timestamp-carrying decoding by eliminating hallucination loops and boundary drift. Also pinpoints the exact algorithmic comparison to our `segment.py` and pause-hunting heuristics: WhisperX uses neural VAD + `min-cut` in `[max/2, max]` + greedy merge to `tau`, stripping inter-segment silence and forcing a cut at `max_dur`; our heuristics avoid forced mid-speech cuts via soft-target pause extension (`W_pref` → `W_max`) and retain unvoiced boundary context.

**Not shown.** Non-Whisper architectures (CTC/RNN-T/TDT); effect of trimming vs. keeping unvoiced margin padding at segment boundaries; ablation of `tau` below 30 s for shorter-regime models.

**Leads worth fetching.** Distil-Whisper (`gandhi2023-distilwhisper`, already fetched) for the contrasting overlapping-chunk text-LCS joining approach on Whisper.
