# Cascade versus SpeechLLM direct translation

**Sources:**
- Papi et al. (TACL 2026), *Hearing to Translate: The Effectiveness of Speech Modality Integration into LLMs* — [PDF](https://arxiv.org/pdf/2512.16378) · [arXiv](https://arxiv.org/abs/2512.16378) · [reading](../related-work/readings/papi2026-hearing.md)
- Du et al. (IEEE TASLP 2026), *MCAT: Scaling Many-to-Many Speech-to-Text Translation with MLLMs to 70 Languages* — [HTML](https://arxiv.org/html/2512.01512) · [PDF](https://arxiv.org/pdf/2512.01512) · [reading](../related-work/readings/du2026-mcat.md)
- Huang et al. (2023), *Speech Translation with Large Language Models: An Industrial Practice* — [HTML](https://arxiv.org/html/2312.13585) · [PDF](https://arxiv.org/pdf/2312.13585) · [reading](../related-work/readings/huang2023-industrial.md)

## Mechanism and distinction

Three regimes compete for speech-to-text translation (ST):
1. **Standalone Speech Foundation Models (SFMs)** (Whisper, SeamlessM4T, Canary, OWSM) — end-to-end encoder–decoder models trained directly on speech, without a general LLM.
2. **SFM + LLM cascades** — an ASR model emits a 1-best text transcript; an independent text LLM translates it.
3. **Integrated SpeechLLMs** — a speech encoder connects directly to an LLM decoder (either post-hoc via adapter/LoRA or via early multimodal pretraining).

The key causal question is whether the persistent lead of cascades comes from the **discrete transcript bottleneck** or from **stronger LLM backbones and text MT training data**.

## papi2026-hearing

Papi et al. evaluate 22 open systems (<32B: 6 SpeechLLMs, 4 SFMs, 12 SFM+LLM cascades) across 16 benchmarks, 13 language pairs, and 9 real-world phenomena.

- **Overall reliability favors cascades, but early-integrated SpeechLLMs match them (`benchmark-reported`):** Cascades remain the most reliable overall across conditions, and post-hoc adapter SpeechLLMs (DeSTA2: 65.2/59.4, Phi-4-Multimodal: 61.0/66.0, Qwen2-Audio: 77.9/74.1 on CoVoST2 \(\text{xCOMET}_S^{\text{QE}}\)) lag badly. However, early-integrated SpeechLLMs — **Voxtral-Small** (94.7/91.8 FLEURS) and **Qwen3-Omni** (94.4/93.5) — match or beat strong cascades (Canary+Aya 93.6/–, Whisper+Aya 93.2/92.6) and match Gemini-2.5-Flash (94.3/93.3; named-entity accuracy 74.5% vs 65.8%).
- **Matched-backbone control favors integration (`single-source`):** Fixing the LLM to Qwen3-30B-A3B (Table 7), **Qwen3-Omni beats all 4 Qwen3 cascades** on FLEURS (94.4/93.5 vs best cascade 93.1/92.1), CoVoST2 x→en (85.2 vs 84.8), EuroParl-ST en→x (91.8 vs 91.7), and WMT (66.3 vs 65.0), trailing only Seamless+Qwen3 on CoVoST2 en→x (87.7 vs 88.3) and Canary+Qwen3 on EuroParl-ST x→en (87.4 vs 87.9). Much of the headline cascade advantage is therefore LLM/data quality rather than the pipeline interface.
- **Phenomenon-dependent split (`benchmark-reported`):**
  - *SpeechLLMs win* on **noise** (NoisyFLEURS babble \(\Delta_{\text{noise}}\): Qwen3-Omni 36.5/47.3, Voxtral 38.0/45.7 vs Whisper+Aya 51.3/53.1) and **code-switching** (Voxtral 79.1/91.9).
  - *Cascades win or tie* on **emotional speech** (Whisper+Aya 87.4/78.1) and **long-form audio** (DeSTA2/Qwen2-Audio collapse at \(\Delta_{\text{length}}\) 91.7–94.2; Voxtral stays at 0.3–0.5 only via chunk reconcatenation).
  - *Component attribution:* accent robustness tracks the **encoder**; named-entity accuracy and gender bias track the **LLM** (WinoST \(\Delta F_1\): Tower+ cascades −3.1 to −4.2 vs Gemma3 cascades 25.2–26.5 and Phi-4-Multimodal 65.8).
- **Human evaluation & error profile (`single-source`):** Canary+Aya (81.66) > Voxtral (80.41) > Seamless (78.33). Voxtral produces ~2× the omissions of the cascade (6.5% vs 3.8%), while both LLM paradigms double overtranslation relative to standalone SFMs (7.7–8.9% vs 4.2%).
- **Compute cost:** Aya cascades and Qwen3-Omni require 27–34× the latency and 6–14× the VRAM of standalone SFMs.

## huang2023-industrial and du2026-mcat

- **Matched self-cascade (`huang2023-industrial`, `single-source`):** Using the same 13B LLM + Whisper-large-v2 encoder on En↔Zh, integrated `LLM-ST` (CoT) beats its own `ASR + MT` self-cascade by +0.8 BLEU / +0.9 COMET on En→Zh (36.4/86.2 vs 35.6/85.3) and +11.2 BLEU / +1.9 COMET on Zh→En (34.1/84.2 vs 22.9/82.3).
- **Metric divergence against cascades (`du2026-mcat`, `single-source`):** On FLEURS 9×69, MCAT-Large-27B beats Whisper-large-v3 + NLLB-200-3.3B on COMET (81.5 vs 80.5) **but loses on spBLEU** (20.1 vs 21.0, losing on 8/9 source languages), and no matched `Whisper + Gemma3-27B` cascade is tested.

## Design decision it changes

Do not adopt a post-hoc adapter SpeechLLM expecting it to beat a strong SFM + MT-LLM cascade on clean offline speech; only early-integrated SpeechLLMs (or matched-backbone integrated models) close that gap, and their clearest wins are noisy and code-switched audio. Always evaluate with both neural metrics and human/omission checks, and control the LLM backbone when comparing paradigms.
