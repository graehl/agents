# Chain-of-thought versus direct decoding in SpeechLLMs

**Sources:**
- Huang et al. (2023), *Speech Translation with Large Language Models: An Industrial Practice* — [HTML](https://arxiv.org/html/2312.13585) · [PDF](https://arxiv.org/pdf/2312.13585) · [reading](../related-work/readings/huang2023-industrial.md)
- Hu et al. (IEEE ICASSP 2025), *Chain-of-Thought Prompting for Speech Translation* — [HTML](https://arxiv.org/html/2409.11538) · [PDF](https://arxiv.org/pdf/2409.11538) · [reading](../related-work/readings/hu2025-cot-st.md)
- Pareras et al. (IEEE ICASSP 2026), *Revisiting Direct Speech-to-Text Translation with Speech LLMs: Better Scaling than CoT Prompting?* — [HTML](https://arxiv.org/html/2510.03093) · [PDF](https://arxiv.org/pdf/2510.03093) · [reading](../related-work/readings/pareras2026-revisiting-direct.md)
- Romero-Díaz et al. (Interspeech 2026), *Listening or Reading? Evaluating Speech Awareness in Chain-of-Thought Speech-to-Text Translation* — [PDF](https://www.isca-archive.org/interspeech_2026/romerodiaz26_interspeech.pdf) · [reading](../related-work/readings/romerodiaz2026-listening.md)
- Abouelenin et al. (2025), *Phi-4-Mini Technical Report* — [HTML](https://arxiv.org/html/2503.01743) · [PDF](https://arxiv.org/pdf/2503.01743) · [reading](../related-work/readings/abouelenin2025-phi4mini.md)

## Mechanism

A SpeechLLM can translate speech into target text in three decoding modes:
1. **Direct ST:** `audio → target translation`. Half the output tokens, no intermediate text bottleneck.
2. **Decoder-output CoT (`ASR <sep> ST`):** in one autoregressive output sequence, the LLM first generates the source transcript, then attends to both the audio and its own generated transcript to produce the translation (`huang2023-industrial`, `abouelenin2025-phi4mini`, `du2026-mcat`, `pareras2026-revisiting-direct`).
3. **Encoder-input CoT prompting:** an external/first-pass ASR hypothesis is fed alongside the audio into an encoder–decoder model (`hu2025-cot-st`, Canary-1B + Megatron-T5).

## When CoT wins — data-constrained regime (`reproduced`)

Across multiple independent groups, single-pass CoT beats direct ST when paired ST data is limited:
- **`huang2023-industrial` (13B GPT-3 + Whisper-v2, En↔Zh):** CoT beats direct by +2.0 BLEU / +0.4 COMET on En→Zh (36.4/86.2 vs 34.4/85.8) and +5.9 BLEU / +0.7 COMET on Zh→En (34.1/84.2 vs 28.2/83.5; note CoVoST-2 jumps +19.8 BLEU yet only +1.0 COMET, showing heavy n-gram/length sensitivity).
- **`abouelenin2025-phi4mini` (Phi-4-Multimodal, 30k h AST):** CoT (`ASR <sep> ST`) adds **+0.91 to +2.49 BLEU** across all 4 suites (CoVoST-2 X→En 39.33→40.76, En→X 37.82→38.73; FLEURS X→En 29.86→32.35, En→X 32.15→33.56).
- **`du2026-mcat` (MCAT-9B, <10 h/lang FLEURS):** Dropping single-pass SRT/CoT crashes FLEURS `eng→11` COMET by **−9.9 points** (86.6 → 76.7).
- **`hu2025-cot-st` (Canary-1B + Megatron-T5, FLEURS 6 pairs):** Encoder-input CoT prompting (32.6 BLEU, 33.5 with LoRA) beats both direct SALM-T5 (31.1) and decoder-output CoT (31.5, which hurt De→En 36.6→34.2).
- **`pareras2026-revisiting-direct` (0% pseudo-ST baseline, DSU + SalamandraTA-7B):** `CoT_Base` beats `Direct_Base` by ~5 BLEU / ~7 XCOMET-XL (`x→x`: 26.39 vs 21.04 BLEU, 88.0 vs 80.6 xCOMET).

## Disconfirming evidence: scaling inversion & acoustic blindness

Two 2026 studies from the same UPC/BSC group bound the CoT advantage sharply:

- **Direct scales monotonically; CoT saturates and degrades ASR (`pareras2026-revisiting-direct`, `single-source`):** Scaling pseudo-ST data from 0% to 100% (~30.1k repeated h / 384M tokens), both `CoT_aug` (masked ASR loss) and `CoT†_aug` (full loss) **peak at 20% and degrade through 100%**, accompanied by **+7.4% to +13% relative WER degradation**. `Direct_aug` keeps WER stable and **scales monotonically to 100%**, nearly catching `CoT_aug20` on the highest-resource direction (`ca→x`, 8,875 h); by the authors' unmeasured claim it also needs roughly half the computational resources of CoT.
- **Standard CoT barely listens to the audio (`romerodiaz2026-listening`, `single-source`):** Value Zeroing attribution across all 32 layers shows standard CoT (`BASE`) assigns only **2.28% (`0.0228 ± 0.0005`)** attribution to speech tokens during translation — effectively functioning as an internal cascade. Under 30% fluent transcript corruption, `BASE-CoT` collapses by **≈ −45 XCOMET-XL** (nearly matching `BASE-CASCADE` at −51).
- **Fixes that restore speech awareness (`romerodiaz2026-listening`, `single-source`):**
  - `DUAL` (75% Direct / 25% CoT multitask) raises speech attribution 1.54× (0.035) and gives the **highest clean FLEURS quality (89.02 XCOMET-XL**, +2.30 over `BASE-CoT` 86.72), but offers no prosody gain on CONTRAPROST (16.67 vs 16.62).
  - `NOISY` (25% corrupted transcripts during training with ASR loss masked) raises speech attribution 2.24× (0.051), cuts error propagation under 30% corruption to **≈ −15 XCOMET-XL** (vs −45 for `BASE-CoT`), and improves CONTRAPROST prosody to **17.65** (+2.23 over cascade).

## Design decision it changes

Use CoT (`ASR <sep> ST`) in low-to-medium paired ST data regimes, but do **not** assume it inherits end-to-end acoustic robustness: standard CoT puts only ~2% of its translation-time attribution on speech tokens and degrades under heavy pseudo-ST scaling. If you need acoustic recovery or prosody, train with **DUAL (Direct+CoT)** or **NOISY-transcript CoT**; if you have abundant paired/pseudo-ST data and latency matters, **Direct ST** scales cleaner at half the output length.
