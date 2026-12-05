# Chunked text-joining vs. sequential decoding in Whisper-class AED

[G] Grounded primary source (contrasted directly with `bain2023-whisperx` in [pause-splitting-heuristics.md](pause-splitting-heuristics.md)):

- Gandhi, von Platen & Rush, *Distil-Whisper: Robust Knowledge Distillation via Large-Scale Pseudo Labelling*, arXiv 2023.
  [HTML](https://arxiv.org/html/2311.00430v1) · [PDF](https://arxiv.org/pdf/2311.00430v1) ·
  [extract](../related-work/extract/gandhi2023-distilwhisper/html/2311.00430v1.md) ·
  [reading](../related-work/readings/gandhi2023-distilwhisper.md).

## Blind overlapping chunks trade WER for batching speed; silence-aware pre-splitting recovers both

Whisper's fixed 30 s encoder window forces long-form inference into one of three regimes:
1. **Sequential timestamp-seeking** (OpenAI default): decodes 30 s, shifts to the last predicted timestamp, optionally conditions on previous text—slow (batch=1 per file) and prone to error propagation / repetition loops.
2. **Blind overlapping chunks + text LCS joining** (Patry 2022, evaluated in `gandhi2023-distilwhisper`): splits audio into fixed strided 30 s chunks, decodes in parallel batches, and stitches output tokens via longest common subsequence.
3. **Silence-aware pre-segmentation + independent batch decode** (`bain2023-whisperx` VAD Cut & Merge): avoids mid-word cuts and long silence windows before batching.

## gandhi2023-distilwhisper

Evaluates sequential vs. Patry overlapping-chunk decoding across four OOD long-form benchmarks (Table 7, batch=16, `benchmark-reported`, `single-source`):

| Model | Algorithm | Rel. Speedup | Avg. OOD WER |
|---|---|---:|---:|
| `whisper-large-v2` | Sequential | 1.0× | **10.4%** |
| `whisper-large-v2` | Chunked (blind overlap + LCS) | 9.9× | 11.7% (+1.3) |
| `distil-large-v2` | Chunked (blind overlap + LCS) | 57.5× | 11.6% (+1.2) |

Table 8 quantifies long-form hallucinations across the same four sets: `whisper-large-v2` emits **23,792** repeated 5-gram duplicates (3.3% IER); `distil-large-v2` reduces this to **18,503** (1.3× fewer, 2.1% IER) while raising substitution errors slightly (5.3% vs. 3.9% SER). By contrast, encoder-only CTC (`wav2vec2-large-960h`) produces only **7,971** repeated 5-gram duplicates despite much higher overall WER (28.3%), confirming that repetition hallucination is specifically an autoregressive Seq2Seq AED failure mode.

## Contrast with silence-aware splitting (`bain2023-whisperx`)

Where blind fixed-stride chunking costs +1.3 WER on `whisper-large-v2` (and unsegmented sliding-window batching collapses to 78.78% WER in WhisperX Table 3), WhisperX's VAD Cut & Merge achieves an **11.8× speedup** while *beating* sequential Whisper on both TED-LIUM (9.70% vs. 10.52%) and Kincaid46 (11.8% vs. 12.5%) and lowering 5-gram repetitions. The divergence shows that boundary quality—not batching itself—drives the accuracy gap in chunked AED decoding.
