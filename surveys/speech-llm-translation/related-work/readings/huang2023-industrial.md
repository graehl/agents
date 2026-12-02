**Source:** *Speech Translation with Large Language Models: An Industrial Practice* — [PDF](https://arxiv.org/pdf/2312.13585) · [arXiv](https://arxiv.org/abs/2312.13585)

## 2026-12-02 — 4-neon (medium)

**Purpose:** Early industrial-scale proof-of-concept for continuous Whisper-encoder → decoder-only LLM speech translation (LLM-ST) introducing CoT transcription-then-translation instruction tuning, long-form timestamped decoding, and direct vs. CoT vs. self-cascade ablations.

**Read:** Full paper — Abstract & §1 Introduction (`extract/huang2023-industrial/html/2312.13585.md:7-25`), §2 Method (`:28-235`), §3 Experiments, Tables 2–9 & Ablations (`:237-828`), §4–§5 Conclusion & Limitations (`:829-845`), References (`:848-884`).

### Claims and evidence

- **Architecture & training recipe (`extract/huang2023-industrial/html/2312.13585.md:40-68`, `:74-223`):** Pairs an **unfrozen** Whisper-Large-v2 encoder (32 layers, 1280 width, 20 heads; 30 s padding restriction removed) with a 13B GPT-3-style decoder-only LLM pre-trained on ~450B En/Zh tokens (`:42-48`). Instruction-tuned on 7 task families: MT (130M Zh-En pairs), ASR (~120k h En, 10k h Zh, 5k h code-switched), ST (10k h GigaST En→Zh + 10k h WeNetSpeech-derived pseudo Zh→En + real CoVoST-2/MuST-C), Pronunciation (IPA/Pinyin), ITN & smoothing, Translation Explanation (thousands of annotated proper-noun/terminology examples), and 20 ms-quantized timestamped ASR/ST, plus CoT chains (`[SpeechRepr] -> {transcription} {translation}`) and in-context training with preceding $N$ text sentences (`:50-68`, `:219-223`).
- **En→Zh ST — CoT beats both direct and self-cascade (Table 2, `:266-363`):** Averaged across 5 test sets (GigaST, MuST-C v2, in-house News/Talk/Video), `LLM-ST` (CoT) scores **36.4 BLEU / 86.2 COMET**, beating:
  - `LLM-ST (- CoT)` (direct): **34.4 / 85.8** (+2.0 BLEU / +0.4 COMET for CoT; largest gain on noisy Video: 32.9→39.8 BLEU, 84.6→85.7 COMET) (`:337-351`).
  - `LLM-ST (ASR + MT)` (same-model self-cascade): **35.6 / 85.3** (+0.8 BLEU / +0.9 COMET for CoT; notably direct `- CoT` also beats self-cascade on COMET: 85.8 vs 85.3) (`:353-359`).
  - External cascades & E2E baselines: `Whisper + GPT3.5` (30.9 / 85.4), `Whisper + Google Trans` (34.2 / 85.0), commercial `ST product` (34.8 / 83.8), `XSTNet 800M` (34.2 / 82.4), `SeamlessM4T` (24.3 / 79.2) (`:289-335`).
- **Zh→En ST — much larger CoT and self-cascade gaps (Table 3, `:365-472`):** Averaged across 4 test sets (CoVoST-2, in-house News/Talk/Live), `LLM-ST` (CoT) scores **34.1 BLEU / 84.2 COMET**, vs.:
  - `LLM-ST (- CoT)` (direct): **28.2 / 83.5** (+5.9 BLEU / +0.7 COMET; extreme BLEU gap on CoVoST-2: 17.8→37.6 BLEU, yet only 82.7→83.7 COMET) (`:449-461`).
  - `LLM-ST (ASR + MT)` (self-cascade): **22.9 / 82.3** (+11.2 BLEU / +1.9 COMET) (`:463-468`).
  - External baselines: `ST product` (31.7 / 82.6), `Whisper + GPT3.5` (23.7 / 82.2), `Whisper + Google Trans` (29.6 / 81.9), `AudioPaLM-2 8B` (25.5 BLEU on CoVoST-2), `Whisper ST` (20.0 / 75.3), `SeamlessM4T` (19.5 / 77.5) (`:386-447`).
- **ASR parity/superiority (Tables 4–5, `:474-583`):** En WER avg **7.89%** vs. `ASR Product` 8.15%, `Whisper` 10.20%, `SeamlessM4T` 15.68% (`:492-526`). Zh CER avg **10.44%** vs. `ASR Product` 11.10%, `Whisper` 13.10%, `SeamlessM4T` 15.33% (`:549-579`).
- **Long-form En→Zh ST & context ablation (Tables 6–8, `:591-658`):** On ~2 min segments (Long Talk $n=46$, Long Video $n=35$) using 30 s timestamp-anchored sliding windows (`:225-235`), `LLM-ST` scores **33.1 / 86.3** (Long Talk) and **37.6 / 82.8** (Long Video) vs. `ST product` 33.5 / 84.2 and 41.0 / 81.8, and wins human evaluation **4.06 vs. 3.84** (Long Talk) and **4.02 vs. 3.87** (Long Video) (`:591-598`, `:641-646`). Dropping preceding text context (`w/o context`) lowers COMET by **−1.1** (86.3→85.2) on Long Talk and **−2.1** (82.8→80.7) on Long Video (`:595-596`, `:658`). Timestamp VAD F1 (evaluated against ST Product VAD as pseudo-GT) is **96.17%** / **86.52%** vs. Whisper's 95.36% / 80.71% (`:600-635`, `:650`).
- **Qualitative case analysis (Table 9, `:664-828`):** Illustrates 7 En→Zh examples where LLM-ST outperforms the commercial cascade on rising-intonation questions, alarmed tone ("help help" → 救命 vs. 帮助), lexical context disambiguation, En-Zh code-switching (aided by IPA/Pinyin tasks), and proper nouns/entities (aided by translation explanations).

### What it means for our survey

- Establishes the canonical **CoT prediction** paradigm (`[SpeechRepr] -> transcript -> translation`) inside a single continuous-encoder + decoder-only LLM, directly motivating later comparisons (`hu2025-cot-st`, `pareras2026-revisiting-direct`, `romerodiaz2026-listening`).
- Shows that on a 13B LLM with an unfrozen Whisper-Large-v2 encoder and ~10k h/direction of pseudo-ST, CoT beats both direct prompting and same-model self-cascade — though the COMET gap between CoT and direct (+0.4 En→Zh, +0.7 Zh→En) is much smaller than the BLEU gap (+2.0 / +5.9), hinting that much of CoT's BLEU gain is lexical/surface alignment rather than semantic quality.
- Demonstrates practical viability of unifying VAD/timestamps, ITN, ASR, MT, and document context in one decoder-only LLM for long-form video translation.

### What it does not show

- **No architectural detail on the speech-to-LLM projector/adapter** (downsampling rate, MLP vs. Q-Former, etc. are omitted).
- **Missing ablations & data-reporting inconsistency:** §3.3 claims to ablate 4 components (`:654`), but only CoT and context are reported — no ablations for pronunciation (IPA/Pinyin), ITN, translation explanations, or real vs. pseudo-ST data (acknowledged in §5, `:835`). Speech-hour totals also conflict between §2.2 (~135k h ASR + 20k h pseudo-ST, `:52-54`) and §3.2 ("approximately 52k hours of speech trained", `:587`).
- **Uncontrolled external comparisons:** Bilingual En↔Zh specialist compared against multilingual systems (`SeamlessM4T`, `Whisper`, `AudioPaLM-2`) and closed commercial products with mismatched training data and parameter counts (`:587`, `:835`).
- **No systematic prosody/speech-awareness test:** Prosody claims rely on 2 cherry-picked qualitative examples (Cases 1–2, `:667-707`, `:813-815`); later controlled work (`romerodiaz2026-listening`) challenges how much CoT actually attends to audio.

### Leads worth fetching

- **Tsunoo et al. (2023)**, *Decoder-only architecture for speech recognition with CTC prompts and text data augmentation* (arXiv:2309.08876) — early CTC-prompted decoder-only speech LLM, directly relevant to the modality-adapter / CTC-compression thread (`ma2025-legoslm`).
- **Fathullah et al. (2024)**, *Prompting large language models with speech recognition abilities* (ICASSP 2024, arXiv:2307.11795) — foundational continuous-encoder → decoder-only LLM baseline.
- **Ye et al. (2023)**, *GigaST: A 10,000-hour pseudo speech translation corpus* (Interspeech 2023) — key pseudo-ST scaling corpus.
