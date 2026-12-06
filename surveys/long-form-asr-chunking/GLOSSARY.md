# Glossary: long-form-asr-chunking

Survey-scoped vocabulary governing `~/agents/surveys/long-form-asr-chunking/`.

| Term | Definition | Primary source(s) |
|---|---|---|
| **Buffered Window Decoding (overlap-save)** | Encode overlapping fixed-width windows \(w_b\), keep only predictions from the central region \(w_w\), discard outer margins, and stride by \(w_w\). | `flynn2026-beyond` |
| **Context fragmentation** | Accuracy degradation near segment edges caused by truncated left/right acoustic context; creates a confound when comparing short vs. long concatenated windows without boundary controls. | `flynn2024-context`, `flynn2026-beyond` |
| **DAC (Divide-and-Conquer segmentation)** | Offline recursive splitting on the longest detected silence until every segment is shorter than `max_len` (SRPOL, Potapczyk & Przybysz 2020). | `gaido2021-hybrid`, `tsiamas2022-shas` |
| **Hybrid STRM** | Online pause-bounded heuristic searching for the longest VAD silence inside `[MIN_LEN, MAX_LEN]` and forcing a cut at `MAX_LEN` when none occurs. | `gaido2021-hybrid` |
| **LCA + GT (Limited Context Attention + Global Token)** | Local sliding self-attention (e.g., ±128 frames ≈ ±10 s) paired with 1+ global attention tokens enabling multi-hour single-pass Conformer encoding. | `koluguri2024-longform` |
| **LFE / SFE (Long-Form / Short-Form Encodings)** | Continuous encoder representations spanning a full long recording (LFE) versus isolated short-utterance encodings with start/end truncation cues (SFE). | `swietojanski2026-segmental` |
| **Moving Averaged Window Decoding (overlap-add)** | Slide overlapping windows across audio and uniformly average post-softmax frame probabilities across overlapping windows; vulnerable to edge pollution at practical strides. | `flynn2026-beyond` |
| **OCT (Overlapping Chunk Transformation)** | ChunkFormer's chunk-wise decoding using cached left context and cumulative relative right context \(r_{\text{rel}} = r + \max(c, r)(N - 1)\). | `le2025-chunkformer` |
| **Pause hunting (no-forced-cut)** | Heuristic using a model-chosen `[W_min, W_max]` bracket (selected jointly for training/inference and encoder/decoder length capability) that extends past the target to the next confident pause (\(\ge 0.3\text{ s}\), threshold to sweep) up to \(W_{\max}\), leaving remainders whole and cutting at pause midpoints without trimming silence or inserting padding. | `~/draft` (`gaps/sketches/pause-hunting-segmenter.md`, `_PROGRAM/deployment.md`) |
| **`pDAC` / `pSTRM`** | Probabilistic Divide-and-Conquer (offline) and Streaming (`pSTRM`) splitters applying a neural frame-boundary classifier (SHAS) to cut at \(\arg\min(p)\) below threshold `thr`. | `tsiamas2022-shas` |
| **RSP (Random State Passing)** | Initializing RNN-T recurrent states from previous utterances' final states during training to prevent blank-emission deletion collapse on long audio. | `narayanan2019-longform` |
| **Two-limit window flex (`W_pref`, `W_max`)** | Windowing schedule that leaves clips \(\le W_{\max}\) unsplit and snaps interior overlapping-window boundaries independently toward quiet audio within \(\pm\text{slack}\) up to \(W_{\max}\). | `~/draft` (`scripts/asr_chunked_encoding.py`) |
| **VAD Cut & Merge** | WhisperX pre-segmentation: split neural-VAD speech spans \(> \text{max\_dur}\) at \(\arg\min(\text{vad})\) in `[max_dur/2, max_dur]`, then greedily merge adjacent VAD segments up to \(\tau = 30\text{ s}\). | `bain2023-whisperx` |
