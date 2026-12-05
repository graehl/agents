**Source:** *Recognizing Long-Form Speech Using Streaming End-to-End Models* — [PDF](https://arxiv.org/pdf/1910.11455v1) · [arXiv](https://arxiv.org/abs/1910.11455v1)

# narayanan2019-longform

2026-12-05, 4-neon-high. Purpose: establish the canonical short-to-long-form failure mechanism in end-to-end ASR (deletions / state drift on long inputs) and compare state-carry training fixes against input splitting. Read: lines 1–300 (abstract through results and tables).

**Claims.** A streaming RNN-T trained on short utterances (Search mean 6.2 s) collapses on long-form speech: 49.0% WER with 43.6% deletions on 65.6 s TTS-Audiobook and 69.1% WER on 319 s YouTube, driven by premature blank emission as recurrent states drift outside training duration ([extract](../extract/narayanan2019-longform/html/1910.11455v1.md):184-193). Random State Passing (RSP)—initializing recurrent encoder/prediction states from previous utterances' final states during training—cuts TTS-Audiobook WER by 67% relative, reducing deletions from 43.6% to 6.9% ([extract](../extract/narayanan2019-longform/html/1910.11455v1.md):13,281). Combined with multidomain training, RSP yields a further 27% relative WER reduction on real long-form call-center audio ([extract](../extract/narayanan2019-longform/html/1910.11455v1.md):13,27).

**Means for us.** Confirms that training-length mismatch causes catastrophic deletion collapse even in monotonic streaming transducers, not just AED models. Splitting long audio into short-regime segments or aligning training length/state transitions is mandatory before evaluating long-form decoders.

**Not shown.** Transformer/Conformer self-attention positional extrapolation; AED cross-attention failure; external audio segmentation baselines.

**Leads worth fetching.** Chiu et al. 2019 (*A Comparison of End-to-End Models for Long-Form Speech Recognition*, ASRU 2019) for the companion AED/MoChA/RNN-T long-form failure comparison.
