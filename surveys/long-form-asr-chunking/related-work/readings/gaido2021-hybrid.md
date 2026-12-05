**Source:** *Beyond Voice Activity Detection: Hybrid Audio Segmentation for Direct Speech Translation* — [PDF](https://arxiv.org/pdf/2104.11710v2) · [arXiv](https://arxiv.org/abs/2104.11710v2)

# gaido2021-hybrid

2026-12-05, 4-neon-high. Purpose: benchmark heuristic pause-based splitting methods (pure VAD, fixed-length, SRPOL/DAC, and hybrid STRM) as direct precedents for our silence-splitting heuristics. Read: lines 1–300 (full method, datasets, Tables 1–3, ablations).

**Claims.** Pure WebRTC VAD underperforms even blind fixed-length (20 s) segmentation in direct speech translation (MuST-C en-de: 21.87 vs. 23.86 BLEU; Europarl en-de: 18.51 vs. 23.27 BLEU) because VAD over-fragments speech into ~3–4.5 s chunks lacking syntactic context ([extract](../extract/gaido2021-hybrid/html/2104.11710v2.md):127,212,222). Offline SRPOL/DAC (recursive splitting on longest silence below `max_len`, Potapczyk & Przybysz 2020) reaches 22.26 BLEU on MuST-C en-de and 20.49 on Europarl en-de ([extract](../extract/gaido2021-hybrid/html/2104.11710v2.md):170,232). The proposed online Hybrid segmentation searches for the longest VAD pause inside `[MIN_LEN, MAX_LEN]` (17–20 s) and forces a cut at `MAX_LEN` if none exists; it beats VAD, fixed-20 s, and SRPOL on MuST-C en-de (24.39 BLEU) and Europarl en-de (23.78 BLEU) ([extract](../extract/gaido2021-hybrid/html/2104.11710v2.md):174-178,242-244). Adding an eager split on pauses >550 ms before `MIN_LEN` drops average segment length to ~8 s, hurting MuST-C en-de (23.17) while helping Europarl en-it (24.15 vs. 22.86) ([extract](../extract/gaido2021-hybrid/html/2104.11710v2.md):178,258).

**Means for us.** Direct precedent for bounded pause-window splitting (`[MIN_LEN, MAX_LEN]`), showing why pure VAD loses to length-bounded pause search and why overly eager short-pause cuts hurt when models prefer 15–20 s context. Key difference from our pause-hunting heuristic (`gaps/sketches/pause-hunting-segmenter.md`): Gaido forces a blind cut at `MAX_LEN` when `[17, 20]` s lacks a pause, whereas our pause-hunting rule extends past the target duration `W_pref` to the next confident pause up to a hard memory/window ceiling `W_max` and keeps unvoiced edge padding.

**Not shown.** ASR WER (evaluates ST BLEU only); energy/RMS-only pause detection vs. neural VAD; no-forced-cut extension beyond a soft target.

**Leads worth fetching.** Potapczyk & Przybysz 2020 (SRPOL IWSLT 2020 DAC algorithm) if offline recursive splitting details beyond Gaido/SHAS are needed.
