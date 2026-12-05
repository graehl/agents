# Long-form generalization, context sufficiency, and training-length bounds

[G] Four grounded primary sources across three independent research groups (Google, Sheffield, NVIDIA):

- Narayanan et al., *Recognizing Long-Form Speech Using Streaming End-to-End Models*, IEEE ASRU 2019.
  [HTML](https://arxiv.org/html/1910.11455v1) · [PDF](https://arxiv.org/pdf/1910.11455v1) ·
  [extract](../related-work/extract/narayanan2019-longform/html/1910.11455v1.md) ·
  [reading](../related-work/readings/narayanan2019-longform.md).
- Flynn & Ragni, *How Much Context Does My Attention-Based ASR System Need?*, Interspeech 2024.
  [HTML](https://arxiv.org/html/2310.15672v2) · [PDF](https://arxiv.org/pdf/2310.15672v2) ·
  [extract](../related-work/extract/flynn2024-context/html/2310.15672v2.md) ·
  [reading](../related-work/readings/flynn2024-context.md).
- Koluguri et al., *Longer is (Not Necessarily) Stronger: Punctuated Long-Sequence Training for Enhanced Speech Recognition and Translation*, IEEE SLT 2024.
  [HTML](https://arxiv.org/html/2409.05601v1) · [PDF](https://arxiv.org/pdf/2409.05601v1) ·
  [extract](../related-work/extract/koluguri2024-longer/html/2409.05601v1.md) ·
  [reading](../related-work/readings/koluguri2024-longer.md).
- Flynn & Ragni, *Beyond the Utterance: An Empirical Study of Very Long Context Speech Recognition*, IEEE TASLP 2026.
  [HTML](https://arxiv.org/html/2602.09044v1) · [PDF](https://arxiv.org/pdf/2602.09044v1) ·
  [extract](../related-work/extract/flynn2026-beyond/html/2602.09044v1.md) ·
  [reading](../related-work/readings/flynn2026-beyond.md).

## Why long inputs break short-trained recognizers—and how much context actually helps

Short-trained ASR models fail on long audio for two separable reasons: (1) **state/positional drift** beyond training durations causes deletion collapse, and (2) **context fragmentation** at artificial cut boundaries penalizes short windows even when distant context carries no information. Once fragmentation is removed, in-domain speech needs roughly 20–40 s of context, while out-of-domain speech benefits from multi-minute context *only* under high-base rotary encodings and sufficient depth.

## narayanan2019-longform

Establishes the baseline short-to-long-form failure mode in streaming RNN-T (`benchmark-reported`, `reproduced` conceptually across later architectures). Trained on short Search utterances (mean 6.2 s), the model suffers **49.0% WER (43.6% deletions)** on 65.6 s TTS-Audiobook and **69.1% WER** on 319 s YouTube due to recurrent state drift into blank emission. **Random State Passing (RSP)**—seeding training utterances with states carried from previous utterances—cuts TTS-Audiobook WER by 67% relative (deletions 43.6% → 6.9%) and adds a further 27% relative reduction on top of multidomain training on real call-center audio.

## koluguri2024-longer

Tests scaling punctuated multi-sentence training windows on a 1.1B FastConformer-TDT model (`benchmark-reported`, `single-source`):

| Training duration | HF Open ASR avg WER | Earnings-21 No-PnC | Earnings-21 PnC | Earnings-22 No-PnC |
|---|---:|---:|---:|---:|
| 0–20 s | 6.82 | 12.12 | 19.96 | 14.13 (baseline ref) |
| 0–40 s | **6.73** | **11.61** | **18.98** | **14.13** |
| 0–60 s | 6.81 | 11.63 | — | 14.15 |

Moving from 0–20 s to 0–40 s yields consistent gains (especially with punctuation/capitalization across sentence boundaries), but extending to 0–60 s plateaus or slightly regresses—showing that training-window expansion saturates near ~40 s on standard Conformer-TDT encoders.

## flynn2024-context and flynn2026-beyond

Controlled empirical study of Conformer-CTC models trained on 58k h Spotify Podcasts (`benchmark-reported`, `single-source` across two papers by the same group, with multi-seed statistical tests):

- **Context fragmentation confound:** Naive utterance concatenation improves WER as window length grows simply because fewer frames sit near a cut edge; controlled comparison requires fragmentation-free decoding (SWA, buffered, or dense moving average).
- **In-domain vs. OOD sufficiency:** On in-domain Rev16 (10 s baseline 15.0% WER), scaling context beyond **20 s** gives no significant gain; adding synthetic background music restores gains, mostly within 20 s. On OOD noisy/accented Earnings-22 (10 s baseline 27.7% WER), WER drops up to **21.8 min** (11.5–14.5% WERR; 12.2% in 2024), with most gain achieved by 5.5 min.
- **Positional encoding ceiling:** At 10 s, all positional encodings match. Past 80 s, RoPE \(\theta = 10\text{k}\) plateaus; only RoPE \(\theta = 1.5\text{M}\) continues improving past 328 s (3.2% WERR over sinusoidal at 1 h). Sinusoidal and NoPos encoders actually *degrade* past 1.4 min on multi-speaker TAL audio to worse than 10 s. Models \(< 90\text{M}\) parameters or very shallow (3 layers) also degrade past 5–10 min.
- **Overlap-save (buffered) beats uniform overlap-add (moving average):** On 20 s Earnings-22 models (Table I, `flynn2026-beyond`), **Buffered Window Decoding** (discard outer margins, keep central window) matches SWA's **26.2% WER** at **75% stride** (1.33× compute). **Moving Averaged Window Decoding** (uniformly averaging overlapping post-softmax predictions) degrades to **27.3%** at 75% stride and **27.7%** at 50% stride, requiring **12.5% stride** (8× compute) to reach 26.2% because edge frames with incomplete context corrupt the uniform average. This directly motivates center-cropped (`cut`) or edge-zeroed center-weighted (`center`) encoder stitching over uniform overlap averaging.
