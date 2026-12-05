**Source:** *Distil-Whisper: Robust Knowledge Distillation via Large-Scale Pseudo Labelling* — [PDF](https://arxiv.org/pdf/2311.00430v1) · [arXiv](https://arxiv.org/abs/2311.00430v1)

# gandhi2023-distilwhisper

2026-12-05, 4-neon-high. Purpose: quantify the accuracy, latency, and hallucination trade-off of Whisper's overlapping-chunk text-joining algorithm versus sequential long-form decoding. Read: lines 1–260 and 385–450 (long-form algorithm, §8.2 Table 7, §8.4 Table 8).

**Claims.** Evaluates Patry (2022) overlapping-chunk Whisper decoding (independent 30 s chunks with stride, joined in token/text space via longest common subsequence) against OpenAI's sequential 30 s timestamp-seeking algorithm across four OOD long-form test sets (Table 7): on `whisper-large-v2` at batch=16, chunked decoding gives a 9.9× speedup at a +1.3% absolute average OOD WER penalty (11.7% vs. 10.4% sequential); `distil-large-v2` chunked reaches 57.5× speedup at 11.6% WER ([extract](../extract/gandhi2023-distilwhisper/html/2311.00430v1.md):393-401). Table 8 reports hallucination metrics on the same long-form sets: `whisper-large-v2` produces 23,792 repeated 5-gram duplicates and 3.3% IER, `distil-large-v2` cuts this to 18,503 (1.3× fewer) and 2.1% IER, while CTC `wav2vec2-large-960h` has 7,971 5-gram duplicates despite much worse overall WER (28.3%) ([extract](../extract/gandhi2023-distilwhisper/html/2311.00430v1.md):419-432).

**Means for us.** Establishes the baseline cost of blind overlapping-chunk text-stitching on Whisper (+1.3% OOD WER vs. sequential, in contrast to WhisperX's VAD Cut & Merge which *improves* WER over sequential by avoiding mid-word cuts and silence-driven hallucinations). Also confirms that CTC encoders exhibit ~3× fewer repetition hallucinations than Seq2Seq AED decoders on long audio.

**Not shown.** Silence-aware pre-segmentation (WhisperX Cut & Merge) on the same four OOD sets; encoder-level feature stitching vs. text-level LCS joining.

**Leads worth fetching.** None required; paired directly with `bain2023-whisperx` in the survey.
