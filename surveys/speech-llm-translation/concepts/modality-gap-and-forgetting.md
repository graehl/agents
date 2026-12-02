# Modality gap, behavior alignment, and text-capability forgetting

**Sources:**
- Wang et al. (2023), *BLSP: Bootstrapping Language-Speech Pre-training via Behavior Alignment of Continuation Writing* — [HTML](https://arxiv.org/html/2309.00916) · [PDF](https://arxiv.org/pdf/2309.00916) · [reading](../related-work/readings/wang2023-blsp.md)
- Cuervo et al. (ICLR 2026), *Closing the Gap Between Text and Speech Understanding in LLMs* — [HTML](https://arxiv.org/html/2510.13632) · [PDF](https://arxiv.org/pdf/2510.13632) · [reading](../related-work/readings/cuervo2026-closing-gap.md)
- Abouelenin et al. (2025), *Phi-4-Mini Technical Report: Compact yet Powerful Multimodal Language Models via Mixture-of-LoRAs* — [HTML](https://arxiv.org/html/2503.01743) · [PDF](https://arxiv.org/pdf/2503.01743) · [reading](../related-work/readings/abouelenin2025-phi4mini.md)
- Liu et al. (2025), *Voxtral* — [HTML](https://arxiv.org/html/2507.13264) · [PDF](https://arxiv.org/pdf/2507.13264) · [reading](../related-work/readings/liu2025-voxtral.md)

## Why naive ASR adapter pretraining fails (`wang2023-blsp`, `liu2025-voxtral`)

Training a speech-to-LLM adapter purely on ASR (next-token prediction of transcripts) causes catastrophic **instruction collapse**:
- **`wang2023-blsp` (`reproduced` in mechanism by `liu2025-voxtral`):** On frozen Whisper-small + Alpaca-Llama-2-7B, pure ASR adapter training achieves strong WER (3.7 / 4.5% on LibriSpeech / TED-LIUM 3) but **0.0 BLEU** on MUST-C / CoVoST-2 ST and **0.0%** on SLU/QA. Final-layer prompt hidden states across 4 task instructions collapse to **0.991–0.997 cosine similarity**, while paired speech–text cosine stays at **0.106–0.328**.
- **`liu2025-voxtral`:** Independently confirms that 100% `<repeat>` (ASR) pretraining yields ~0% spoken QA, whereas 100% `<next>` (continuation) yields ~60% ASR WER; a 50/50 mix matches single-objective peaks on both.

## Behavior alignment & cross-modal KL distillation (`wang2023-blsp`, `cuervo2026-closing-gap`)

Rather than mapping speech to transcripts via NLL, align the LLM's *output distribution* on speech to its own output distribution on the corresponding text:

- **Continuation writing (`wang2023-blsp`, `single-source`):** Using 8.8M ASR utterances, generate text continuations from the frozen LLM and train the adapter so speech elicits the same continuation. This restores speech–text cosine to **0.785–0.900** and yields emergent zero-shot ST (**12.3 / 12.7 BLEU** on MUST-C / CoVoST-2). Adding 10% repetition (`BLSP+RP`) cuts WER (10.4→6.4 LS; 23.1→8.1 TED-LIUM 3) and beats a data-matched `CTC+LLM` cascade on zero-shot ST (**14.9 vs 13.3** MUST-C; **13.8 vs 13.2** CoVoST-2), though still trailing `Whisper+LLM` (16.6 / 16.9). As initialization for supervised MUST-C ST, BLSP beats ASR pretraining in 8/8 directions on COMET (+0.99 avg).
- **Cross-modal KL distillation + active TTS selection (`cuervo2026-closing-gap`, SALAD, `single-source`):**
  - Across 6 spoken understanding benchmarks (Qwen2.5-3B + frozen Mimi codec + 122M causal adapter), **cross-modal KL misalignment** uniquely predicts spoken accuracy (LOOCV \(R^2 = 0.750\), partial \(R^2\mid\text{forgetting} = 0.563\)), while **KL forgetting** uniquely predicts text accuracy (LOOCV \(R^2 = 0.744\)).
  - **Negative result on NLL:** Standard NLL (\(\alpha = 0\)) causes broad-domain misalignment to *worsen* with more training tokens, even on domain-matched synthetic FineWeb-Edu speech. Pure KL distillation (\(\alpha = 1\)) follows a clean power law \(M = E + B D^{-\beta}\), dropping the irreducible floor \(E\) from 0.32 (\(\alpha = 0.25\)) to **0.13** on natural speech and **0.04** on FineWeb-Edu.
  - With 141.6k h public speech + only **1% actively selected synthetic TTS**, **SALAD-3B** reaches **72.0% avg** (4.6 pp text–speech gap vs Qwen2-Audio-7B's 17.8 pp) and **SALAD-7B** reaches **75.4%** (within 1.3 pp of Qwen2.5-Omni-7B at >10× less speech data), with **−0.5 / −0.9 pp text forgetting** (vs +2.2 to +13.6 pp in baselines).

## Structural zero-forgetting: Mixture-of-LoRAs (`abouelenin2025-phi4mini`)

An orthogonal solution to text forgetting is **keeping the base LLM weights completely frozen** and routing audio inputs through a dedicated modality LoRA (`LoRA_A`, rank 320, 460M params on Phi-4-Mini 3.8B). Text-only inference bypasses `LoRA_A`, guaranteeing **zero text regression by construction** while achieving #1 OpenASR (6.14% WER) and strong CoVoST-2 ST (40.76 X→En / 38.73 En→X with CoT). *Limitation:* spoken knowledge (spoken MMMLU 38.50%) still trails native omni models (Gemini-2.0-Flash 72.31%) by >30 pp, showing that LoRA isolation protects text without automatically closing deep cross-modal reasoning gaps.

## Design decision it changes

Never pretrain a speech-to-LLM adapter on ASR NLL alone if you want instruction following or zero-shot ST. Combine **cross-modal KL / behavior alignment** with ASR/repetition data (50/50 or 9:1) to prevent instruction collapse, and use **modality-isolated LoRAs** when zero degradation on text-only tasks is a hard product requirement.
