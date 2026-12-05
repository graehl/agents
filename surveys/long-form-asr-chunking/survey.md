# Long-form ASR chunking, splitting heuristics, and encoder stitching

Grounded, bounded field survey (coverage cutoff: **2026-12-05**; 12 verified and fetched primary papers via arXiv HTML, all read; grounding status: 12 manifested / 12 verified / 12 grounded / 12 extracts / 12 readings). Search method: OpenAlex forward/backward citation snowballing (sorted by both `cited_by_count:desc` and `publication_date:desc`) from five anchors (`narayanan2019-longform`, `gaido2021-hybrid`, `tsiamas2022-shas`, `bain2023-whisperx`, `koluguri2024-longform`), arXiv API verification, and targeted 2024–2026 web search for chunked Conformer, Whisper long-form, and segmental AED decoding. Effectiveness claims are `single-source` / `benchmark-reported` unless marked otherwise; none was independently reproduced here.

This survey maps the design space behind two coupled questions for `~/draft`'s speech-recognition program:
1. **Where do our pause-splitting and two-limit windowing heuristics sit** relative to prior audio segmentation work (VAD, DAC, hybrid STRM, WhisperX Cut & Merge, SHAS, and lightweight punctuation-CTC segmenters)?
2. **When does overlapping encoder stitching or local-context encoding beat split-recognize-concat**, and what breaks when moving from CTC/RNN-T/TDT decoders to attention encoder–decoder (AED) models?

## Field map: three mechanisms for long-form ASR

The literature splits cleanly into three families—**pre-decode audio splitting**, **bounded/chunked continuous encoding**, and **decoder-side anchoring/joining**—whose winner depends primarily on **decoder family** (frame-level CTC/transducer vs. cross-attention AED) and **domain shift** (in-domain vs. OOD/accented audio).

| Family and concept page | Representative grounded papers | Core mechanism | Best-supported result and boundary |
|---|---|---|---|
| [Pause splitting & VAD Cut-and-Merge](concepts/pause-splitting-heuristics.md) | `gaido2021-hybrid`, `bain2023-whisperx` | Bound segment length `[MIN, MAX]` or `tau`, search for pauses / `argmin(vad)` only near the limit | `benchmark-reported`: Gaido STRM `[17, 20]` s beats VAD, fixed-20 s, and DAC on ST (24.39 vs. 21.87/23.86/22.26 BLEU); WhisperX Cut & Merge beats sequential Whisper on TED-LIUM (9.70 vs. 10.52 WER) at 11.8× speedup. Both force a cut at the upper bound. |
| [Supervised segmentation & per-model `maxlen`](concepts/supervised-audio-segmentation.md) | `tsiamas2022-shas`, `lee2024-lightweight` | Learned frame split probability (`pDAC`/`pSTRM` or 27M punctuation-CTC Conformer) with recognizer-specific `maxlen` | `reproduced` (MuST-C ST): SHAS retains 95.7–96.3% of manual BLEU (`pSTRM` within 0.1 BLEU of `pDAC`). `single-source` (ASR): tuning `maxlen = 10 s` beats oracle manual splits on SeamlessM4T-v2 (12.85 vs. 14.58 WER); mistuning to 20 s spikes WER to 23.61%. |
| [Context sufficiency & training bounds](concepts/long-form-context-and-training-bounds.md) | `narayanan2019-longform`, `flynn2024-context`, `koluguri2024-longer`, `flynn2026-beyond` | Control context fragmentation; measure useful acoustic context, positional limits, and overlap-save vs. overlap-add | `benchmark-reported`, `single-source`: in-domain Rev16 plateaus at 20 s; OOD Earnings-22 improves to 21.8 min *only* with RoPE \(\theta=1.5\text{M}\). FastConformer-TDT training improves 0–20 s → 0–40 s then plateaus at 0–60 s. Buffered (overlap-save) matches SWA at 1.33× compute vs. 8× for uniform moving average. |
| [Chunked & local-attention encoders](concepts/chunked-and-local-attention-encoders.md) | `koluguri2024-longform`, `le2025-chunkformer` | Local attention (±10 s) + global token (FastConformer LCA+GT) or masked chunking + OCT (ChunkFormer) | `benchmark-reported`, `single-source`: scales CTC/RNN-T to 467–980 min on one GPU; CTC is 43× faster than RNN-T at 100 min and degrades less from short to long audio. Training chunks larger than training utterances fail to learn chunk boundaries. |
| [Chunked vs. sequential Whisper AED](concepts/chunked-vs-sequential-aed.md) | `gandhi2023-distilwhisper` (vs. `bain2023-whisperx`) | Blind overlapping 30 s chunks + text LCS joining vs. sequential timestamp-seeking vs. VAD Cut & Merge | `contested` on accuracy: blind overlapping chunks cost +1.3% OOD WER on Whisper large-v2 (11.7 vs. 10.4) at 9.9× speedup, whereas WhisperX VAD Cut & Merge *improves* WER at 11.8× speedup. CTC emits ~3× fewer 5-gram repetitions than Whisper. |
| [Segmental AED positional anchoring](concepts/segmental-aed-positional-anchoring.md) | `swietojanski2026-segmental` | Feed continuous LFE to AED with expanded acoustic context (AC) + per-segment cross-attention PE (`+ _segE`) | `single-source` (Interspeech 2026): naive LFE collapses AED from 5.1% → 295% WER due to cross-attention permutation invariance; AC + PE recovers 5.0% AD / 4.5% CAT (beating SFE 4.7%); CTC-segmented LFE decode reaches 4.3% CAT. |

## Where our splitting and windowing heuristics sit

Our local heuristics occupy a distinct corner of the splitting taxonomy—zero-parameter acoustic pause search with **two-limit soft-target extension** (avoiding forced mid-speech cuts up to a hard ceiling) and **unvoiced edge retention**—whereas published heuristic splitters either force a hard cut at a single `MAX_LEN` or rely on neural VAD/classifiers that strip silence.

| Heuristic / Method | Signal & params | Length rule | Forced mid-speech cut? | Unvoiced boundary handling | Online? |
|---|---|---|---|---|---|
| WebRTC VAD (`gaido2021-hybrid`) | Acoustic VAD (0 NN params) | None (~3–4.5 s avg) | No (over-splits instead) | Strips silence | Yes |
| SRPOL / DAC (`gaido2021-hybrid`, `tsiamas2022-shas`) | VAD silence duration | Recursive split until \(< \text{max\_len}\) | Yes, if silence absent | Cuts at pause midpoint | No (full audio) |
| Gaido Hybrid STRM (`gaido2021-hybrid`) | Neural/WebRTC VAD | Longest pause in `[MIN, MAX]` (17–20 s) | **Yes**, blind cut at `MAX` | Cuts at pause / `MAX` | Yes |
| WhisperX Cut & Merge (`bain2023-whisperx`) | Pyannote neural VAD | `min-cut` in `[max/2, max]` + merge \(\le 30\text{ s}\) | **Yes**, `argmin(vad)` inside `[max/2, max]` | Strips inter-segment silence | Batch (full VAD) |
| SHAS `pDAC` / `pSTRM` (`tsiamas2022-shas`) | Frozen XLS-R (208.5M) | Split at `argmin(p)` below `thr` in `[min, max]` | Yes, at `argmin(p)` if `> max` | Learned boundary | `pSTRM`: Yes |
| Lightweight Seg (`lee2024-lightweight`) | Punctuation-CTC Conformer (27.3M) | `p > 0.5`, recursive `argmin(p)` if `> maxlen` | Yes, at `argmin(p)` if `> maxlen` | Learned punctuation boundary | Chunked (20 s) |
| **Ours: `si/concat-segment-v1/segment.py`** | 20 ms RMS vs. \(0.05 \cdot p_{95}\) (0 NN params) | Greedy longest \(\ge 0.3\text{ s}\) pause \(\le \text{MAX\_S}\) | Fallback `argmin(rms)` in \([\frac{2}{3}\text{MAX\_S}, \text{MAX\_S}]\) | **Keeps unvoiced edges** | Offline (needs \(p_{95}\)) |
| **Ours: `pause-hunting-segmenter.md`** | Confident pause \(\ge 0.3\text{ s}\) | Soft target \(W_{\text{pref}}\); **extend past target** to next pause \(\le W_{\max}\) | **No forced cut** below \(W_{\max}\) (leaves remainder whole) | **Retains \(\ge 200\text{ ms}\) unvoiced margin** | Streaming-capable (bounded lookahead) |
| **Ours: `asr_chunked_encoding.py` (stitching)** | RMS energy + overlapping encoder windows | No-split \(\le W_{\max}\); flex interior edges \(\pm\text{slack}\) toward silence up to \(W_{\max}\) | None (overlapped center/cut stitch) | Preserves full continuous audio across seam | Chunked (lookahead \(\le W_{\max}\)) |

**Three concrete takeaways for our paper:**
1. **Closest precedent to our pause-hunting heuristic is Gaido STRM + WhisperX `min-cut`**, not SHAS: the real novelty claim is narrower and sharper—specifically (a) zero-parameter RMS/energy pause hunting with **soft-target overshoot (`W_pref` → `W_max`) and no forced cut**, (b) **unvoiced edge retention** (preventing onset/offset word clipping), and (c) pairing that heuristic with **automated per-model split-regime limit probing** (directly corroborated by `lee2024-lightweight`'s finding that `maxlen = 10 s` vs. `20 s` swings SeamlessM4T-v2 WER by nearly 9 points).
2. **For overlapping encoder stitching, `flynn2026-beyond` directly validates center-cropped (`cut`) / edge-zeroed (`center`) stitching over uniform overlap-add**, showing uniform overlap-add requires 8× compute (12.5% stride) to match buffered overlap-save at 1.33× compute (75% stride).
3. **For AED decoders, `swietojanski2026-segmental` (Interspeech 2026) independently confirms our exact diagnosis** that continuous/stitched encodings cause AED permutation collapse without cross-attention positional anchoring (`PostStitchPositionLayer` / `--global-positions`), and highlights continuous-encoding + CTC-segmented AED decoding (`_segE`) as a strong hybrid competitor to pure single-pass stitched AED.

## Contested results

- **Chunked vs. sequential Whisper accuracy (`gandhi2023-distilwhisper` vs. `bain2023-whisperx`).** Distil-Whisper reports that chunked batching hurts `whisper-large-v2` by +1.3% OOD WER (11.7% vs. 10.4%) relative to sequential decoding; WhisperX reports that batched chunking *improves* `whisper-large-v2` WER on TED-LIUM (9.70% vs. 10.52%) and Kincaid46 (11.8% vs. 12.5%). The apparent conflict resolves on **how chunks are cut**: Distil-Whisper uses blind fixed-stride 30 s windows with text-LCS stitching, whereas WhisperX pre-segments on neural VAD silences and merges up to 30 s, eliminating both mid-word cuts and silence-driven hallucination loops.
- **How much context helps long-form ASR (`flynn2024-context`/`flynn2026-beyond` vs. `koluguri2024-longer` vs. `lee2024-lightweight`).** Flynn & Ragni show gains up to 21.8 min on OOD Earnings-22 (CTC + RoPE \(\theta=1.5\text{M}\)); Koluguri et al. see FastConformer-TDT plateau/regress past 40 s; Lee et al. see SeamlessM4T-v2 AED degrade sharply past 10 s. The discrepancy is governed by **decoder family, positional encoding, and domain shift**, not a single universal optimal duration.
- **Eager short-pause splitting (`gaido2021-hybrid`).** Splitting on pauses \(> 550\text{ ms}\) before `MIN_LEN` helped Europarl en-it (+1.29 BLEU) but hurt MuST-C en-de (-1.22 BLEU), demonstrating that aggressive pause splitting interacts with sentence-length distributions and target-model context appetite.

## Negative / quiet results

- **Pure VAD loses to blind fixed-length splitting** in both `gaido2021-hybrid` (21.87 vs. 23.86 BLEU) and `tsiamas2022-shas` (81.3% vs. 85.3% of manual BLEU).
- **Unsegmented batched sliding-window Whisper collapses** to 78.78% WER at batch=32 (`bain2023-whisperx` Table 3).
- **Naive continuous LFE collapses short-trained AED** from 5.1% to 295% WER; neither segment concatenation (295%) nor cross-attention PE without acoustic context (145%) fixes it alone (`swietojanski2026-segmental` Table 1).
- **Uniform Moving Averaged Window Decoding (overlap-add)** degrades WER at practical strides (27.3% at 75%, 27.7% at 50% vs. 26.2% buffered overlap-save at 75% stride; `flynn2026-beyond` Table I).
- **In-domain acoustic context past 20 s** gave no significant gain on Rev16 (`flynn2024-context`, `flynn2026-beyond`), and **training sequences past 40 s (0–60 s)** plateaued or slightly regressed on FastConformer-TDT (`koluguri2024-longer`).
- **Sinusoidal / NoPos encoders degrade past 1.4 min** on multi-speaker audio (`flynn2026-beyond`), and **training chunks wider than training utterances** prevent ChunkFormer from learning chunk-boundary behavior (`le2025-chunkformer`).

## Baseline sensitivity

Any evaluation claiming a gain from either a splitting heuristic or overlapping encoder stitching should hold these controls fixed:
1. **Tune `maxlen` / \((W_{\text{pref}}, W_{\max})\) per model** before comparing splitters (`lee2024-lightweight`): an untuned 20 s heuristic on a 10 s-regime AED model creates a ~9-point artificial gap.
2. **Separate context fragmentation from true long-range gain** (`flynn2026-beyond`): compare against buffered/SWA controls or equal boundary counts, not just naive concatenated utterances.
3. **Include silence-split → separate recognize → concat (e.g., Gaido STRM / WhisperX Cut & Merge / RMS pause-hunting) as the primary baseline** alongside fixed-length and sequential decoding—especially for AED models where blind chunking fails badly.
4. **Report hallucinations (IER, 5-gram duplicates) and deletion rate separately from aggregate WER** (`bain2023-whisperx`, `gandhi2023-distilwhisper`, `narayanan2019-longform`), since long-form failures concentrate in deletions (RNN-T/SeamlessM4T) or repetition insertions (Whisper/AED).
5. **Check training utterance length vs. chunk width** (`le2025-chunkformer`): chunked fine-tuning only exercises seams when training clips exceed the chunk width (or are concatenated across utterances).

## Disconfirming pass

Searched specifically for (a) zero-parameter acoustic pause splitters using soft-target overshoot (`W_pref` → `W_max`) without forced cuts, (b) unvoiced-margin retention ablations in VAD Cut & Merge, and (c) differentiable overlapping encoder-feature stitching (as opposed to post-softmax probability averaging or masked chunk attention) for AED models. OpenAlex snowballing and 2024–2026 web/arXiv searches turned up `swietojanski2026-segmental` (LFE + AC + PE for AED, which directly narrows any novelty claim on post-stitch AED positional anchoring) and `flynn2026-beyond` (buffered vs. moving-averaged CTC probability stitching), confirming that **reconstituting AED cross-attention positions on long encodings is active 2025–2026 territory**, while **two-limit pause-overshoot heuristics + unvoiced margin retention + differentiable window-seam stitching + per-model limit probing** remain clean, uncrowded engineering and empirical contributions when properly positioned against Gaido STRM, WhisperX, Lee 2024, Flynn 2026, and Swietojanski 2026.

See [GLOSSARY.md](GLOSSARY.md) for survey-scoped terms and [frontier.md](frontier.md) for provisional claims, void map, and discriminating experiments.
