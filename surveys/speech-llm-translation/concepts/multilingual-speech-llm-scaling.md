# Multimodal SpeechLLMs and many-to-many multilingual scaling

**Sources:**
- Chu et al. (2024), *Qwen2-Audio Technical Report* — [HTML](https://arxiv.org/html/2407.10759) · [PDF](https://arxiv.org/pdf/2407.10759) · [reading](../related-work/readings/chu2024-qwen2audio.md)
- Liu et al. (2025), *Voxtral* — [HTML](https://arxiv.org/html/2507.13264) · [PDF](https://arxiv.org/pdf/2507.13264) · [reading](../related-work/readings/liu2025-voxtral.md)
- Du et al. (IEEE TASLP 2026), *MCAT: Scaling Many-to-Many Speech-to-Text Translation with MLLMs to 70 Languages* — [HTML](https://arxiv.org/html/2512.01512) · [PDF](https://arxiv.org/pdf/2512.01512) · [reading](../related-work/readings/du2026-mcat.md)
- Papi et al. (TACL 2026), *Hearing to Translate* — [PDF](https://arxiv.org/pdf/2512.16378) · [arXiv](https://arxiv.org/abs/2512.16378) · [reading](../related-work/readings/papi2026-hearing.md)

## Two scaling regimes for open-weight SpeechLLMs

1. **Large-scale multimodal pretraining (hundreds of thousands of hours, full-parameter or joint SFT):**
   - **Qwen2-Audio (8.2B, `chu2024-qwen2audio`):** Whisper-large-v3 + stride-2 pooling (25 Hz) + Qwen-7B, pretrained on ~520k h audio (370k h speech), then SFT + DPO. Strong CoVoST-2 S2TT in 2024 (`en-de` 29.9, `en-zh` 45.2, `zh-en` 24.4 BLEU, `benchmark-reported`), but in independent 2026 evaluation (`papi2026-hearing`) it lags newer SpeechLLMs and cascades sharply (CoVoST2 77.9/74.1 xCOMET) and collapses on long-form audio (\(\Delta_{\text{length}}\) > 91).
   - **Voxtral Mini (4.7B) & Small (24.3B, `liu2025-voxtral`):** Whisper-large-v3 + 4× MLP adapter (**12.5 Hz**, 40 min audio in 32K context) + Ministral 3B / Mistral Small 3.1 24B. Beats GPT-4o mini Audio and Gemini 2.5 Flash on all 8 European FLEURS S2TT pairs (`en→{de,es,fr,it}` 47.0/39.9/57.3/39.9; `{de,es,fr,it}→en` 56.6/46.3/54.2/46.8 BLEU, `benchmark-reported`), and matches/beats top cascades in `papi2026-hearing` (`externally-evaluated` / `reproduced` in direction). Scaling 4.7B → 24.3B adds +5.0 to +8.6 BLEU on En→X while keeping text benchmarks within ~0–3 pp of Mistral Small 3.1.
2. **Parameter-efficient many-to-many scaling to 70 languages (`du2026-mcat`):**
   - **MCAT-Small-9B / Large-27B:** Frozen Whisper-large-v3 + Q-Former/Pooling/MLP (**1 Hz**, 30 tokens per 30 s) + GemmaX2-9B / Gemma3-27B + LoRA (**89.5M / 103.9M trainable params**), trained on only ~617.7 h FLEURS S2TT (<10 h/lang) using single-pass SRT/CoT.
   - Reaches **81.5 COMET** averaged over FLEURS 9×69 directions and 81.3 over the 9×27 subset. The authors read this as no forgetting under 28 → 70 language expansion, but the two averages cover different direction sets, so gains on added directions could mask losses on the original ones; a retention claim needs a before/after score on the same 9×27 directions. Also reaches **86.3 COMET** on Eng→27 (beating Qwen3-Omni-30B-A3B's 85.0 via low-resource targets like `heb`, `mya`, while trailing Qwen3-Omni on several high-resource targets, `single-source`).
   - **Crucial ablation:** `w/o LLM LoRA` (adapter-only) loses only **−0.1 COMET** (86.6 → 86.5) when using a strong MT-pretrained LLM (GemmaX2-9B) + SRT/CoT, whereas `w/o ASR` collapses −37.5 COMET (86.6 → 49.1) and `w/o SRT` drops −9.9 COMET (86.6 → 76.7).
   - **Source-side bottleneck:** Because Whisper's non-English ASR WER/CER remains high (`cmn` 32.3, `ara` 45.2), low-resource source languages (`mya`, `amh`, `khm`) suffer sharp source-vs-target asymmetry.

## Practical engineering traps surfaced in 2025–2026

- **Whisper 30 s padding cannot simply be stripped (`liu2025-voxtral`, `single-source`):** Removing Whisper's 30-second padding degrades FLEURS French WER by **0.5%**, even when the Whisper encoder is unfrozen during training.
- **Online DPO regresses ASR (`liu2025-voxtral`, `single-source`):** Transcript-based Online DPO improves spoken understanding (86.61% → 88.31%) **but worsens English short-form ASR WER (6.31 → 6.50)**, leading Mistral to keep the SFT checkpoint as the released default for Voxtral Small.
- **Long-form collapse without chunking (`papi2026-hearing`, `benchmark-reported`):** SpeechLLMs trained on ≤30 s segments (Qwen2-Audio, DeSTA2) collapse on long-form ST (\(\Delta_{\text{length}}\) 91.7–94.2); Voxtral avoids collapse (\(\Delta_{\text{length}}\) 0.3–0.5) via explicit chunk reconcatenation.

## Design decision it changes

If targeting broad many-to-many coverage (>20 languages) with limited paired ST data, pair a multilingual encoder with an **MT-strong LLM (GemmaX2/Gemma3)** + SRT/CoT rather than training a general omni model from scratch — and expect the **source-side ASR encoder**, not the LLM, to be the binding bottleneck on low-resource source speech. Retain Whisper's 30 s padding unless retraining the encoder from scratch, and gate any preference-optimization (DPO) stage on ASR/ST regression checks.
