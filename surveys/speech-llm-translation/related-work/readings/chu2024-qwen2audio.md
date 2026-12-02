**Source:** *Qwen2-Audio Technical Report* — [PDF](https://arxiv.org/pdf/2407.10759) · [arXiv](https://arxiv.org/abs/2407.10759)

## 2026-12-02 — 4-neon (medium)

**Purpose:** Examine an open-weight 8.2B end-to-end Whisper-encoder → LLM multimodal audio model (full-parameter pretraining + SFT + DPO, 25 Hz audio frame rate) as a reference point for direct S2TT performance, architecture, and prompt simplification.

**Read:** Full paper — Abstract, Introduction, Methodology, Experiments (Tables 1–2), Cases, Conclusion (`extract/chu2024-qwen2audio/html/2407.10759.md:1-474`), plus Figure 3 (`extract/chu2024-qwen2audio/html/figures/059f9f3521b4c1454141778a4782fd16c76040b86da0ca95e6995f698d0e7312.png`) and References (`extract/chu2024-qwen2audio/html/2407.10759.md:479-520`).

### Claims and evidence

- **Architecture and frame rate:** Combines a Whisper-large-v3-initialized audio encoder with a Qwen-7B LLM backbone (8.2B total parameters), both trainable (`\theta` and `\phi`) (`extract/chu2024-qwen2audio/html/2407.10759.md:42-49`). Audio is resampled to 16 kHz, converted to a 128-channel mel-spectrogram (25 ms window, 10 ms hop), and downsampled via a stride-2 pooling layer so each encoder output frame covers ~40 ms (25 Hz) (`extract/chu2024-qwen2audio/html/2407.10759.md:49`).
- **Training recipe and scale:** Three stages — pre-training, SFT (jointly training Audio Analysis and Voice Chat modes without mode-switching system prompts), and DPO (`extract/chu2024-qwen2audio/html/2407.10759.md:33,51-92`). Replaces Qwen-Audio's complex hierarchical task tags with natural language prompts in pre-training (`extract/chu2024-qwen2audio/html/2407.10759.md:9,21,53`). Pre-training data totals ~520k hours: 370k h speech, 10k h sound, 140k h music (Figure 3, `extract/chu2024-qwen2audio/html/2407.10759.md:57-59`).
- **Direct S2TT on CoVoST2 (7 directions, SacreBLEU, no task-specific fine-tuning):** Outperforms prior open Speech-LLMs across all 7 reported directions (`extract/chu2024-qwen2audio/html/2407.10759.md:297-338,433`):
  - `en-de`: **29.9** vs. Qwen-Audio 25.1, SALMONN 18.6, BLSP 14.1 (`extract/chu2024-qwen2audio/html/2407.10759.md:307-321`).
  - `de-en`: **35.2** vs. Qwen-Audio 33.9, SpeechLLaMA 27.1 (`extract/chu2024-qwen2audio/html/2407.10759.md:311-321`).
  - `en-zh`: **45.2** vs. Qwen-Audio 41.5, SALMONN 33.1 (`extract/chu2024-qwen2audio/html/2407.10759.md:307-321`).
  - `zh-en`: **24.4** vs. Qwen-Audio 15.7 (+8.7 BLEU), SpeechLLaMA 12.3 (`extract/chu2024-qwen2audio/html/2407.10759.md:311-321`).
  - `es-en / fr-en / it-en`: **40.0 / 38.5 / 36.3** vs. Qwen-Audio 39.7 / 38.5 / 36.0 and SpeechLLaMA 27.9 / 25.2 / 25.9 (`extract/chu2024-qwen2audio/html/2407.10759.md:330-338`). Note that `fr-en` is tied with Qwen-Audio and `es-en`/`it-en` gains are only +0.3 BLEU.
- **ASR results (WER ↓):**
  - LibriSpeech (`dev-clean | dev-other | test-clean | test-other`): **1.3 | 3.4 | 1.6 | 3.6** vs. Qwen-Audio 1.8 | 4.0 | 2.0 | 4.2, SpeechVerse - | - | 2.1 | 4.4, SALMONN - | - | 2.1 | 4.9 (`extract/chu2024-qwen2audio/html/2407.10759.md:226-247`).
  - Common Voice 15 (`en | zh | yue | fr`): **8.6 | 6.9 | 5.9 | 9.6** vs. Whisper-large-v3 9.3 | 12.8 | 10.9 | 10.8 — **important confound:** explicitly *not* zero-shot for Qwen2-Audio, whereas Whisper-large-v3 is zero-shot (`extract/chu2024-qwen2audio/html/2407.10759.md:202,256-261,433`).
  - FLEURS-zh (zero-shot for both): **7.5** vs. Whisper-large-v3 7.7 (`extract/chu2024-qwen2audio/html/2407.10759.md:202,270-275,433`).
  - Aishell2 (`Mic | iOS | Android`): **3.0 | 3.0 | 2.9** vs. Qwen-Audio 3.3 | 3.1 | 3.3 and Paraformer-large - | **2.9** | - (`extract/chu2024-qwen2audio/html/2407.10759.md:284-295`).
- **Audio understanding & chat:**
  - MELD SER (ACC ↑): 0.553, slightly **below** Qwen-Audio's 0.557 (negative/regression result, though above WavLM-large 0.542) (`extract/chu2024-qwen2audio/html/2407.10759.md:340-350`).
  - VocalSound VSC (ACC ↑): **0.9392** vs. Qwen-Audio 0.9289 (`extract/chu2024-qwen2audio/html/2407.10759.md:352-365`).
  - AIR-Bench Chat (`Speech | Sound | Music | Mixed-Audio`, GPT-4 0–10): **7.18 | 6.99 | 6.79 | 6.77** vs. Qwen-Audio 6.47 | 6.95 | 5.52 | 6.08 and Gemini-1.5-pro 6.97 | 5.49 | 5.06 | 5.27 — **evaluation caveat:** Gemini-1.5-pro refused ~1/5 of samples for safety reasons, reducing its evaluated sample count (`extract/chu2024-qwen2audio/html/2407.10759.md:406-426,435`).

### What it means for our survey

- Establishes a widely cited mid-2024 open-weight baseline for direct Whisper-large-v3 → pooling (25 Hz) → 7B LLM S2TT using natural-language prompts instead of hierarchical task tags.
- Demonstrates that scaling pretraining speech data (~370k h) plus upgrading the encoder to Whisper-large-v3 produces large jumps on `zh-en` (+8.7 BLEU) and `en-de` (+4.8 BLEU) over Qwen-Audio, while Romance-to-English (`es/fr/it-en`) saturates near Qwen-Audio (0 to +0.3 BLEU).
- Uses a relatively dense 25 Hz representation (750 tokens per 30 s clip), which later systems (Voxtral at 12.5 Hz, MCAT at 1 Hz / 30 tokens) target as a major inference bottleneck.

### What it does not show

- **No cascaded ASR+MT or dedicated E2E S2TT baselines** (e.g., Whisper+LLM, SeamlessM4T, or even Whisper-large-v3 X→En) are compared on CoVoST2; comparisons are restricted to older Speech-LLMs (SALMONN, SpeechLLaMA, BLSP, Qwen-Audio).
- **No ablations at all:** zero quantitative isolation of natural-language prompts vs. hierarchical tags, encoder freezing vs. unfreezing, pooling rate, SFT vs. DPO, or pretraining data mix.
- **No text-only retention evaluation:** despite full-parameter LLM training (`\theta`), catastrophic forgetting on text benchmarks (MT, MMLU, etc.) is never measured.
- **Narrow S2TT scope:** only 7 high-resource English-centric CoVoST2 directions, BLEU only (no COMET/chrF), no many-to-many or low-resource directions, and no CoT vs. direct decoding comparison.
- **Sparse training details:** exact S2TT data volume, hyperparameters, compute, and adapter architecture details beyond "pooling layer with stride 2" are omitted.

### Leads worth fetching

- `chu2023-qwenaudio` (Chu et al., 2023, arXiv:2311.07919) — predecessor with hierarchical tags; useful only if the survey traces the Qwen-Audio → Qwen2-Audio prompt transition.
- `tang2024-salmonn` (Tang et al., ICLR 2024, arXiv:2310.13289) — dual-encoder + Q-Former Speech-LLM baseline cited across Qwen2-Audio and MCAT.
- `das2024-speechverse` (Das et al., 2024, arXiv:2405.08295) — multitask audio-LLM baseline.
