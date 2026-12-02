**Source:** *Voxtral* — [PDF](https://arxiv.org/pdf/2507.13264) · [arXiv](https://arxiv.org/abs/2507.13264)

## 2026-12-02 — 4-neon (medium)

**Purpose:** Analyze a 2025 production-grade open-weights Whisper-encoder → MLP-adapter → LLM family (Mini 4.7B, Small 24.3B) for its empirical ablations on Whisper 30s padding, adapter downsampling rate, pretraining pattern mix (repetition vs. continuation), Online DPO, and FLEURS S2TT vs. frontier closed models.

**Read:** Full paper — Abstract, Sections 1–6 (Modeling, Methodology, Results, Analysis, Conclusion), Appendix A.1–A.4 (Tables 1–8) (`extract/liu2025-voxtral/html/2507.13264.md:1-531`), plus Figure 6 (`extract/liu2025-voxtral/html/figures/80703a47edd8e00564e9089d31db22cc4901b8d0b92abe2aae8ba243e1b24c8f.png`).

### Claims and evidence

- **Architecture and parameter breakdown:** Whisper-large-v3 audio encoder (640M, 50 Hz output, chunk-wise 30 s independent attention with reset positional encodings) → MLP downsampling adapter (4× downsampling to **12.5 Hz**, enabling up to 40 min audio in a 32K context window) → LLM decoder (`extract/liu2025-voxtral/html/2507.13264.md:53-83`):
  - **Voxtral Mini (4.7B total):** 640M encoder + 25M adapter + 400M text embeddings + 3.6B Ministral 3B decoder (`extract/liu2025-voxtral/html/2507.13264.md:75-82`).
  - **Voxtral Small (24.3B total):** 640M encoder + 52M adapter + 670M text embeddings + 22.9B Mistral Small 3.1 24B decoder (`extract/liu2025-voxtral/html/2507.13264.md:75-82`).
- **Pretraining recipe:** First pass warms up adapter only (encoder & LLM frozen; helps speech understanding, neutral for ASR) (`extract/liu2025-voxtral/html/2507.13264.md:112`). Uses a 50/50 mix of two patterns signaled by special tokens — audio-to-text repetition (`<repeat>`, `(A_n, T_n)`) and interleaved cross-modal continuation (`<next>`, `(A_1, T_2, A_3, T_4, ...)`) — plus text pretraining data to preserve text ability (`extract/liu2025-voxtral/html/2507.13264.md:94-110`).
- **Direct S2TT on FLEURS (8 European English-centric directions, BLEU ↑, Table 7):** Voxtral Small beats Whisper-large-v3, GPT-4o mini Audio, and Gemini 2.5 Flash on every tested pair (`extract/liu2025-voxtral/html/2507.13264.md:187-194,472-483`):
  - `en→de / en→es / en→fr / en→it`: Voxtral Small **47.0 / 39.9 / 57.3 / 39.9** vs. Gemini 2.5 Flash 44.6 / 36.3 / 53.9 / 37.3, GPT-4o mini Audio 44.5 / 36.5 / 52.7 / 37.3, Voxtral Mini 38.4 / 34.9 / 49.7 / 34.2 (`extract/liu2025-voxtral/html/2507.13264.md:476-482`).
  - `de→en / es→en / fr→en / it→en`: Voxtral Small **56.6 / 46.3 / 54.2 / 46.8** vs. GPT-4o mini Audio 51.8 / 41.6 / 48.2 / 41.5, Whisper-large-v3 46.1 / 34.9 / 43.0 / 35.7, Gemini 2.5 Flash 39.4 / 32.9 / 42.0 / 31.8, Voxtral Mini 49.6 / 41.1 / 48.2 / 41.4 (`extract/liu2025-voxtral/html/2507.13264.md:476-482`).
- **ASR performance (WER ↓, Tables 3–6):**
  - English Short-Form (7 datasets, e.g., LS-C / LS-O / SPGI): Voxtral Small **1.53 / 3.14 / 1.89**; Voxtral Mini Transcribe (repetition-only pretraining) **1.57 / 3.21 / 2.04**, beating GPT-4o mini Transcribe (1.92 / 4.70 / 4.51) and Gemini 2.5 Flash (2.97 / 6.15 / 4.00) (`extract/liu2025-voxtral/html/2507.13264.md:331-425`). On English Long-Form (Earnings-21/22 10m), ElevenLabs Scribe leads (7.39 / 9.16) vs. Voxtral Small (9.55 / 12.48) (`extract/liu2025-voxtral/html/2507.13264.md:383-425`).
  - Multilingual FLEURS (9 langs): Voxtral Small achieves 3.35 (en), 4.03 (fr), 3.38 (de), 2.72 (es), 7.69 (hi), 13.44 (ar); on MCV Arabic all models exceed 45% WER (Voxtral Small 61.97%, omitted from macro-avg in Fig. 3) (`extract/liu2025-voxtral/html/2507.13264.md:432-455`).
- **Key architectural and training ablations (Section 5):**
  - **30s Whisper padding (Section 5.1):** Removing 30s padding (even while fine-tuning the encoder) is neutral on FLEURS English and Llama QA, but degrades FLEURS French WER by **0.5%**; authors retain 30s padding (`extract/liu2025-voxtral/html/2507.13264.md:67,219-229`).
  - **Adapter downsampling rate (Section 5.2, 50 / 25 / 12.5 / 6.25 Hz):** 25 Hz and 12.5 Hz incur little ASR degradation, whereas **6.25 Hz incurs >1% WER penalty on FLEURS French**. On 3-shot Llama QA, **12.5 Hz outperforms 50 Hz by +1.5%** accuracy (`extract/liu2025-voxtral/html/2507.13264.md:231-241`).
  - **Pretraining pattern ratio (Section 5.3):** Repetition-only gives strong ASR but **~0% on Llama QA**; continuation-only gives strong Llama QA but **~60% WER on ASR** (even 3-shot); 50/50 matches single-pattern peaks on both (`extract/liu2025-voxtral/html/2507.13264.md:243-253`).
  - **SFT synthetic data caveat (Section 3.2):** Training audio-only inputs solely on TTS-synthesized prompts generalizes poorly to accented human speech, causing models to transcribe prompts instead of answering them; mitigated by mining real-speech questions from long-form ASR (`extract/liu2025-voxtral/html/2507.13264.md:128`).
  - **Online DPO trade-off (Section 5.4, Table 2):** Using a text-only reward model over transcripts improves internal SU benchmark LLM-Judge score for Mini (83.47% → 85.59%, Grade 3.92 → 4.08, En Short WER flat 6.77 → 6.79) and Small (86.61% → 88.31%, Grade 4.16 → 4.38), **but degrades Small's En Short WER from 6.31 to 6.50**, so Mistral kept Small SFT as the released default (`extract/liu2025-voxtral/html/2507.13264.md:255-275`).
- **Text-only retention (Section 4.4, Figure 6):** Voxtral Small matches Mistral Small 3.1 closely on MMLU 5-shot (~80.4% vs ~80.6%), Natural QA (~37.5% vs ~37.7%), and Trivia QA (~83.2% vs ~84.2%), with ~2–3 pp drops on GSM8k 8-shot (~87.6% vs ~90.8%) and Math Instruct v2 (~64.3% vs ~66.6%) (`extract/liu2025-voxtral/html/2507.13264.md:205-213` and Figure 6).

### What it means for our survey

- **Concrete frame-rate sweet spot for MLP adapters:** 4× downsampling of Whisper-large-v3 (50 Hz → **12.5 Hz**) is empirically Pareto-optimal for a simple MLP adapter — cutting decoder audio tokens 4× with negligible ASR loss and +1.5% QA gain, while 8× (6.25 Hz) breaks French ASR (>1% WER loss).
- **Whisper padding is load-bearing:** Even with an unfrozen Whisper encoder, dropping 30 s padding hurts non-English ASR (+0.5% WER on French), constraining naive variable-length batching unless addressed architecturally.
- **Pretraining objective split:** ASR-only repetition aligns speech to text but leaves semantic understanding near zero; mixing interleaved cross-modal continuation (`<next>`) + text replay preserves LLM text capabilities and unlocks speech understanding without hurting ASR.
- **Scale matters strongly for En→X S2TT:** Voxtral Small (24.3B) beats Mini (4.7B) by +5.0 to +8.6 BLEU on En→X and +5.4 to +7.0 BLEU on X→En, showing the LLM backbone capacity directly drives S2TT quality.
- **RL/DPO alignment can regress literal transcription:** Text-transcript Online DPO improves chat helpfulness but slightly regresses short-form ASR WER (+0.19 on Small).

### What it does not show

- **No cascaded ASR+MT baselines** (e.g., Voxtral-ASR + Mistral Small 3.1 text MT, or Whisper + LLM) — we cannot tell whether direct S2TT in Voxtral beats cascading its own ASR output into its own text LLM.
- **No ablations on S2TT itself:** All Section 5 ablations (padding, frame rate, pattern ratio, Online DPO) are evaluated only on FLEURS En/Fr ASR and Llama QA / SU Bench, not on FLEURS S2TT BLEU/COMET.
- **Limited translation scope:** Only 8 high-resource European English-centric pairs (`en ↔ {de, es, fr, it}`), BLEU only (no COMET/chrF), no non-English-to-non-English directions, and no comparison to SeamlessM4T or Qwen2.5/3-Omni.
- **Undisclosed data scale and S2TT data recipe:** Pretraining hours, synthetic S2TT volume (generated by Mistral Large from long-form transcripts), and whether FLEURS-style domains appear in pretraining are not reported.
- **No Mini text-only baseline** in Figure 6 (Ministral 3B is omitted, so Mini's text forgetting is unmeasured).

### Leads worth fetching

- `nguyen2025-spiritlm` (Nguyen et al., TACL 2025, *Spirit-LM: Interleaved Spoken and Written Language Model*) — foundational interleaved speech-text pretraining cited for the continuation pattern.
- `zeng2024-glm4voice` (Zeng et al., 2024, arXiv:2411.17607, *Scaling Speech-Text Pre-Training with Synthetic Interleaved Data*) — synthetic interleaved speech-text pretraining.
- `chen2024-voicebench` (Chen et al., 2024, arXiv:2410.17196, *VoiceBench*) — spoken QA benchmark suite.
