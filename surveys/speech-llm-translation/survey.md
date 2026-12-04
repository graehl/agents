# Direct ASR/speech encoder → LLM speech-to-text translation

**Mode: grounded.** All 15 papers in [papers.yaml](related-work/papers.yaml) were fetched with `related-work` (13 arXiv HTML at 1.000 fidelity, 2 PDF marker with vector figures) and read; per-paper notes with line citations live in [related-work/readings/](related-work/readings/), concept analyses in [concepts/](concepts/), terms in [GLOSSARY.md](GLOSSARY.md), and provisional claims / void analysis in [frontier.md](frontier.md).

**Coverage cutoff: 2026-12-02.** Search scope: OpenAlex title resolution and bidirectional citation snowballing (`cited_by_count:desc` and `publication_date:desc`) from 7 anchors (`gaido2024-sfm-llm-st`, `wu2023-speechllama`, `wang2023-blsp`, `huang2023-industrial`, `chu2024-qwen2audio`, `tang2024-salmonn`, `papi2026-hearing`), supplemented by targeted web search for 2025–2026 IWSLT findings, CoT-vs-direct scaling, modality-gap diagnostics, and open-weight SpeechLLMs (`phi4mini`, `voxtral`, `mcat`, `legoslm`). Forward snowballing saturated on architectural connector ablations and CoT-vs-direct studies; simultaneous/streaming SpeechLLM ST and speech-to-speech (S2ST) are explicitly out of scope.

**Adjacent surveys (do not duplicate):**
- Evaluation of ST output with text MT metrics → [speech-translation-evaluation](../speech-translation-evaluation/survey.md)
- On-device ≤300M shared speech encoders (segmentation, LID, prosody, lattice/N-best handoff) → `~/draft/research/speech-recognition/surveys/shared-encoder-speech-understanding/survey.md`
- Text source encoders bolted onto decoder-LLM translators → `~/draft/research/llm-translation-tuning/surveys/llm-source-encoders/survey.md`

Grades follow `~/agents/field-map.md`: `reproduced`, `externally-evaluated`, `benchmark-reported`, `single-source`, `contested`, `failed-replication`, `folklore`.

## Map at a glance

```
raw audio ──► SFM encoder (Whisper / SeamlessM4T / Canary / USM / mHuBERT)
                 │
                 ├──► Length + Modality Adapter (12.5 Hz Conv/MLP, WLQ-former, CTC/CIF, or 1 Hz Q-Former)
                 ├──► CTC-Posterior × LLM Embedding Table (LegoSLM: s_t = E · o_t)
                 └──► Discrete Speech Units (mHuBERT k-means DSUs)
                 │
                 ▼  (PSMix: prepend / append / interleave with prompt)
             LLM Decoder (frozen + LoRA | Mixture-of-LoRAs | full FT / early-integrated omni)
                 │
                 ├──► Direct ST:   audio ──► target text          (0.5× tokens; scales cleanly on large data)
                 └──► CoT / SRT:   audio ──► ASR <sep> target     (stronger in low/med data; ~98% of attribution on text unless DUAL/NOISY)
```

## Cascade versus integrated SpeechLLM

Concept page: [concepts/cascade-vs-speechllm.md](concepts/cascade-vs-speechllm.md).

**Mechanism.** Compares standalone Speech Foundation Models (Whisper, SeamlessM4T, Canary, OWSM), SFM+LLM cascades (1-best transcript → text LLM), and integrated SpeechLLMs (encoder+bridge→LLM or early-integrated omni models). **Nearest confusable alternative:** tight cascade / N-best or lattice reranking (passes multiple text hypotheses rather than continuous or soft-posterior states). **Regime of evidence:** 2B–30B open-weight systems across 13–70 languages (`papi2026-hearing`, `huang2023-industrial`, `du2026-mcat`); no controlled comparison covers ≤300M on-device models.

**Effectiveness:**
- **Overall reliability still favors cascades, but early-integrated SpeechLLMs match them (`benchmark-reported`):** Across 22 open systems (<32B), 16 benchmarks, and 13 language pairs, cascades remain the most reliable overall, and post-hoc adapter models (DeSTA2 65.2/59.4, Phi-4-Multimodal 61.0/66.0, Qwen2-Audio 77.9/74.1 CoVoST2 \(\text{xCOMET}_S^{\text{QE}}\)) lag substantially (`papi2026-hearing`). Early-integrated **Voxtral-Small** (94.7/91.8 FLEURS) and **Qwen3-Omni** (94.4/93.5) match or beat top cascades (Canary+Aya 93.6/–, Whisper+Aya 93.2/92.6) and Gemini-2.5-Flash (94.3/93.3).
- **Matched-backbone integration wins (`reproduced` in direction across two groups):** Fixing the LLM to Qwen3-30B-A3B, **Qwen3-Omni beats all 4 Qwen3 cascades** on FLEURS (94.4/93.5 vs best cascade 93.1/92.1), CoVoST2 x→en (85.2 vs 84.8), EuroParl-ST en→x (91.8 vs 91.7), and WMT (66.3 vs 65.0), trailing only on CoVoST2 en→x and EuroParl-ST x→en (`papi2026-hearing`, Table 7). Independently, on En↔Zh with a matched 13B LLM + Whisper-v2, integrated `LLM-ST` beats its own `ASR + MT` self-cascade by +0.9 COMET En→Zh and +1.9 COMET Zh→En (`huang2023-industrial`).
- **Phenomenon split (`benchmark-reported`):** SpeechLLMs beat cascades under **background noise** (NoisyFLEURS babble \(\Delta_{\text{noise}}\): Qwen3-Omni 36.5/47.3, Voxtral 38.0/45.7 vs Whisper+Aya 51.3/53.1) and **code-switching** (Voxtral 79.1/91.9); cascades match or beat SpeechLLMs on **emotional speech** (Whisper+Aya 87.4/78.1) and **long-form audio** (where non-chunked SpeechLLMs collapse at \(\Delta_{\text{length}}\) 91.7–94.2). Accent robustness tracks the encoder; named-entity accuracy and gender bias track the LLM (`papi2026-hearing`).
- **Human evaluation & error profile (`single-source`):** Canary+Aya (81.66) > Voxtral (80.41) > Seamless (78.33). Voxtral shows ~2× the omissions of the cascade (6.5% vs 3.8%), while both LLM paradigms double overtranslation vs standalone SFMs (7.7–8.9% vs 4.2%) (`papi2026-hearing`).

**Design decision it changes.** Use a cascade when clean offline quality, modularity, or tail-language adaptation is primary and you cannot pretrain an early-integrated SpeechLLM. Choose an integrated SpeechLLM when noisy/code-switched audio or matched-backbone latency/simplification matters, and audit omission rates explicitly.

## Connecting speech encoders to LLMs

Concept page: [concepts/speech-to-llm-connectors.md](concepts/speech-to-llm-connectors.md).

**Mechanism.** Five-block pipeline: **SFM → Length Adapter (LA) → Modality Adapter (MA) → Prompt-Speech Mixer (PSMix) → LLM** (`gaido2024-sfm-llm-st`). Alternatives replace continuous hidden-state projectors with **CTC-posterior × LLM embedding-table multiplication** (\(s_t = E \cdot o_t\), `ma2025-legoslm`) or **discrete speech units** (`pareras2026-revisiting-direct`). **Regime:** 2B–27B LLMs, frozen vs LoRA/full FT, CoVoST-2 / MuST-C / FLEURS.

**Effectiveness:**
- **Encoder choice dominates; 7–8B LLM choice is secondary (`single-source`):** In a 2×2×5 controlled factorial (frozen SeamlessM4T vs Whisper × frozen Llama 3.1 8B vs Mistral 7B v0.3 × 5 adapters), SeamlessM4T beats Whisper in every cell (+2.44 COMET ST: 85.44 vs 83.00; −1.24 WER ASR: 7.78 vs 9.02), while Llama vs Mistral differs by <0.2 (`verdini2025-connect`).
- **No single continuous adapter dominates (`single-source`):** Winning adapter flips across SFM×LLM cells (Base linear, Conv1D, WLQ-former each win at least one cell). Uncompressed `Base` (50 Hz) ranks 1st or 2nd in 7/8 cells — proving temporal length mismatch is primarily a **compute/context** problem, not a quality barrier (`verdini2025-connect`).
- **12.5 Hz (80 ms/token) is the practical compression sweet spot (`reproduced` across architectures):** Voxtral's 4× MLP downsampling (50 → 12.5 Hz) preserves ASR and improves 3-shot QA by +1.5%, while 8× (6.25 Hz) degrades French WER by >1% (`liu2025-voxtral`). Phi-4-Multimodal independently settles on 8× Conv downsampling to 80 ms / 12.5 Hz (`abouelenin2025-phi4mini`). Aggressive 1 Hz Q-Former compression (30 tokens / 30 s) delivers 1.77×–3.37× wall-clock speedup over Qwen2.5-Omni-7B (`du2026-mcat`), at the cost of relying on single-pass SRT/CoT.
- **CTC compression is regime-dependent (`contested`):** On frozen SFMs, bolted-on CTC compression is worst in all 4 cells (down to 76.84 COMET, −6.16 vs Conv, `verdini2025-connect`). With an ASR-pretrained CTC compressor + 4-layer Transformer + LoRA, CTC frame-averaging (24.0 BLEU) beats blank-removal (22.5) and unpretrained 32× Conv (18.2), reaching 26.3 BLEU with non-causal prefix masking + rank-2 LoRA (`wu2023-speechllama`).
- **CTC-posterior embedding bridge enables zero-shot encoder swap (`single-source`):** `LegoSLM*` (frozen USM-CTC 300M posteriors × Gemma-2B embedding table, `<blk>` downscaled by \(\log 10^4\)) scores 25.8 / 21.1 / 21.1 BLEU on CoVoST-2 fr→en / de→en / en→de — beating 10-best AEC (21.5 / 18.7 / 20.3) and linear Speech Prompts (11.3 / 9.8 / 15.7), and surviving zero-shot encoder replacement (20.9 / 22.4 / 18.7 vs 2.8–4.0 for linear prompts) (`ma2025-legoslm`).

**Design decision it changes.** Spend budget on the speech encoder before searching adapter topologies. Default to a 12.5 Hz Conv/MLP projector for joint/LoRA training; use `LegoSLM` CTC-posterior projection when modular encoder replacement or decode-time AM/LM temperature tuning is needed.

## Direct versus chain-of-thought (`ASR → MT`) decoding

Concept page: [concepts/cot-vs-direct-decoding.md](concepts/cot-vs-direct-decoding.md).

**Mechanism.** Instead of decoding `audio → target` directly, single-pass CoT (`ASR <sep> ST`) generates the source transcript first inside the same forward pass, letting the LLM attend to both audio and transcript (`huang2023-industrial`, `abouelenin2025-phi4mini`, `du2026-mcat`), or feeds a first-pass ASR hypothesis into the encoder alongside audio (`hu2025-cot-st`). **Nearest confusable alternative:** an explicit two-model cascade (zero audio access during translation).

**Effectiveness:**
- **CoT beats direct ST in low-to-medium paired ST data regimes (`reproduced` across 5 groups):**
  - `huang2023-industrial` (13B En↔Zh): +2.0 BLEU / +0.4 COMET En→Zh, +5.9 BLEU / +0.7 COMET Zh→En.
  - `abouelenin2025-phi4mini` (30k h AST): +0.91 to +2.49 BLEU across all 4 CoVoST-2 and FLEURS suites.
  - `du2026-mcat` (<10 h/lang FLEURS): removing SRT/CoT drops `eng→11` COMET by −9.9 (86.6 → 76.7).
  - `hu2025-cot-st` (Canary-1B + T5, FLEURS): encoder-input CoT (32.6, 33.5 w/ LoRA) beats direct (31.1) and decoder-output CoT (31.5).
  - `pareras2026-revisiting-direct` (0% pseudo-ST baseline): CoT leads Direct by ~5 BLEU / ~7 XCOMET-XL (`x→x`: 88.0 vs 80.6).
- **Scaling inversion under heavy pseudo-ST (`single-source`):** Scaling pseudo-ST from 0% to 100% (~30.1k repeated h), both `CoT_aug` and `CoT†_aug` **peak at 20% and degrade through 100%** (+7.4% to +13% relative WER degradation), whereas `Direct_aug` scales monotonically to 100% (`pareras2026-revisiting-direct`). The authors state, without measuring it, that Direct needs roughly half the computational resources of CoT.
- **Standard CoT is nearly acoustically blind (`single-source`):** Value Zeroing across 32 layers shows `BASE-CoT` assigns only **2.28%** attribution to speech tokens during translation and drops ≈ −45 XCOMET-XL under 30% fluent transcript corruption (vs −51 for cascade). Mixing 75% Direct / 25% CoT (`DUAL`) lifts clean FLEURS to **89.02** (+2.30 over `BASE-CoT`), while 25% corrupted-transcript training (`NOISY`) raises speech attribution 2.24× (0.051), cuts corruption drop to **≈ −15**, and improves CONTRAPROST prosody (+2.23 over cascade) (`romerodiaz2026-listening`).

**Design decision it changes.** Use CoT for data efficiency, but pair it with **DUAL** or **NOISY-transcript** training if acoustic error recovery or prosody is required. Switch to **Direct ST** when abundant paired/pseudo-ST data is available and decoding cost matters (the authors claim roughly half the computational resources; neither tokens nor latency were measured).

## Modality gap, behavior alignment, and text forgetting

Concept page: [concepts/modality-gap-and-forgetting.md](concepts/modality-gap-and-forgetting.md).

**Mechanism.** Aligning continuous speech states to a text LLM without destroying either instruction-following or text-only capabilities. Approaches: continuation-writing behavior alignment (`wang2023-blsp`), cross-modal KL distillation + active TTS selection (`cuervo2026-closing-gap`), mixed `<repeat>`/`<next>` pretraining (`liu2025-voxtral`), and modality-isolated Mixture-of-LoRAs (`abouelenin2025-phi4mini`).

**Effectiveness:**
- **Pure-ASR adapter pretraining collapses non-ASR tasks (`reproduced`):** Frozen Whisper + Alpaca-Llama-2-7B trained only on ASR gets 3.7% LS WER but **0.0 BLEU** on ST and **0.0%** SLU/QA (prompt hidden states collapse to 0.991–0.997 cosine, `wang2023-blsp`). Independently reproduced in `liu2025-voxtral`: 100% `<repeat>` yields ~0% QA, 100% `<next>` yields ~60% WER; a 50/50 mix matches both peaks.
- **Behavior alignment unlocks zero-shot ST from ASR data alone (`single-source`):** `BLSP+RP` (continuation writing + 10% repetition on 8.8M ASR pairs) restores speech–text cosine to 0.785–0.900, beats a data-matched `CTC+LLM` cascade on zero-shot ST (14.9 vs 13.3 MUST-C; 13.8 vs 13.2 CoVoST-2), and improves supervised MUST-C ST init on 8/8 pairs (+0.99 COMET avg) (`wang2023-blsp`).
- **Pure KL distillation closes the modality gap where NLL fails (`single-source`):** Cross-modal KL misalignment uniquely predicts spoken accuracy (LOOCV \(R^2 = 0.750\)). Under NLL (\(\alpha=0\)), misalignment *worsens* with scale; pure KL (\(\alpha=1\)) follows a power law down to floor \(E=0.13\) (0.04 on FineWeb-Edu). With 141.6k h speech + 1% actively selected TTS, **SALAD-7B** reaches 75.4% avg (6.2 pp gap, within 1.3 pp of Qwen2.5-Omni-7B at >10× less speech data) with −0.9 pp text forgetting (`cuervo2026-closing-gap`).
- **Mixture-of-LoRAs guarantees zero text forgetting (`single-source`):** Routing audio through a dedicated rank-320 `LoRA_A` on frozen Phi-4-Mini-3.8B yields #1 OpenASR (6.14% WER) and 40.76/38.73 CoVoST-2 ST BLEU with zero text degradation by construction — though spoken MMMLU (38.50%) still trails native omni models (>72%) (`abouelenin2025-phi4mini`).

**Design decision it changes.** Never pretrain an adapter on ASR NLL alone. Use KL distillation or continuation+repetition mixtures for alignment, and Mixture-of-LoRAs when zero text-task regression is mandatory.

## Multimodal SpeechLLMs and many-to-many scaling

Concept page: [concepts/multilingual-speech-llm-scaling.md](concepts/multilingual-speech-llm-scaling.md).

**Mechanism.** End-to-end open-weight SpeechLLMs (`chu2024-qwen2audio`, `liu2025-voxtral`, `abouelenin2025-phi4mini`) versus lightweight adapter+LoRA many-to-many scaling on MT-specialized LLMs (`du2026-mcat`).

**Effectiveness:**
- **Early-integrated open-weight models reach proprietary parity on European ST (`benchmark-reported`):** Voxtral Small (24.3B) beats GPT-4o mini Audio and Gemini 2.5 Flash on all 8 European FLEURS pairs (e.g., `en→fr` 57.3 vs 53.9, `de→en` 56.6 vs 51.8 BLEU); scaling 4.7B → 24.3B adds +5.0 to +8.6 BLEU on En→X (`liu2025-voxtral`).
- **Parameter-efficient 70-language scaling (`single-source`):** MCAT-Large-27B (frozen Whisper-v3 + 1 Hz Q-Former/MLP + Gemma3-27B LoRA, 103.9M trainable params, ~617.7 h FLEURS) reaches **81.5 COMET** averaged over FLEURS 9×69 directions and 81.3 over the 9×27 subset (the authors read this as no forgetting under 28 → 70 language expansion, but the averages cover different direction sets and no before/after score on the original directions is reported), and **86.3 COMET** on Eng→27 (beating Qwen3-Omni-30B-A3B's 85.0 via low-resource targets, `du2026-mcat`). With an MT-strong LLM (GemmaX2-9B) + SRT, dropping LLM LoRA costs only −0.1 COMET (86.6 → 86.5).

**Design decision it changes.** For >20 languages on modest paired ST budgets, attach a lightweight adapter + SRT to an MT-strong LLM rather than pretraining an omni model; budget effort on non-English source ASR quality, which remains the primary bottleneck (`du2026-mcat`).

## Contested results

- **CTC length compression:** `wu2023-speechllama` reports CTC frame-averaging beats blank-removal (+1.5 BLEU) and 32× Conv (+5.8 BLEU) when ASR-pretrained jointly with a 4-layer Transformer + LoRA; `verdini2025-connect` finds CTC compression is the *worst* adapter in all 4 frozen SFM×LLM cells (up to −6.16 COMET vs Conv). Axis of disagreement: whether the encoder/CTC module is jointly ASR-pretrained and adapted vs. bolted onto a frozen SFM.
- **CoT (`ASR <sep> ST`) vs. Direct ST:** `huang2023-industrial`, `abouelenin2025-phi4mini`, `du2026-mcat`, and `hu2025-cot-st` show consistent +0.9 to +9.9 gains from CoT; `pareras2026-revisiting-direct` shows CoT peaks at 20% pseudo-ST and degrades ASR/ST with scale while Direct scales monotonically; `romerodiaz2026-listening` shows `BASE-CoT` slightly *trails* cascade on clean FLEURS (86.72 vs 87.03) and puts only ~2% of its attribution on speech tokens. Axis: paired-ST data volume, pseudo-ST ratio, and whether DUAL/NOISY regularization is used.
- **SpeechLLM vs. Cascade on many-to-many ST:** `du2026-mcat` beats Whisper+NLLB on FLEURS 9×69 **COMET** (81.5 vs 80.5) but **loses on spBLEU** (20.1 vs 21.0, losing 8/9 sources); `papi2026-hearing` finds cascades win overall and in human eval (Canary+Aya 81.66 vs Voxtral 80.41) while matched-backbone Qwen3-Omni beats Qwen3 cascades. Axis: neural vs. n-gram metric, LLM backbone matching, and clean vs. noisy/code-switched test regime.
- **Need for LLM LoRA:** `wu2023-speechllama` (+1.5–1.6 BLEU) and `hu2025-cot-st` (+0.9 BLEU over full FT) find LoRA clearly beneficial; `du2026-mcat` finds dropping LLM LoRA costs only −0.1 COMET when the base LLM is already MT-specialized (GemmaX2-9B) and SRT/CoT is used.

## Negative / quiet results

- **Pure-ASR adapter pretraining collapses instruction following to 0%** (`wang2023-blsp`, `liu2025-voxtral`).
- **NLL training worsens cross-modal misalignment with scale** even on domain-matched synthetic speech (`cuervo2026-closing-gap`).
- **Online DPO improves spoken QA but regresses ASR WER** (6.31 → 6.50 on Voxtral Small, causing Mistral to ship SFT instead, `liu2025-voxtral`).
- **Stripping Whisper's 30 s padding hurts WER by 0.5%** even when the Whisper encoder is unfrozen (`liu2025-voxtral`).
- **Over-compressing below 12.5 Hz (to 6.25 Hz / 8×)** degrades French WER by >1% (`liu2025-voxtral`).
- **Decoder-output CoT hurts De→En on Canary+T5** (36.6 → 34.2 BLEU, `hu2025-cot-st`).
- **Long-form collapse in segment-trained SpeechLLMs:** DeSTA2 and Qwen2-Audio lose >91 \(\Delta_{\text{length}}\) points on long-form ST without chunk reconcatenation (`papi2026-hearing`).
- **Spoken-knowledge lag under LoRA isolation:** Phi-4-Multimodal achieves SOTA ASR/ST but only 38.50% spoken MMMLU vs >72% for native omni models (`abouelenin2025-phi4mini`).

## Baseline sensitivity

- **Unmatched-backbone cascade comparisons mislead in both directions:** Headline cascade wins in `papi2026-hearing` largely vanish when the LLM is fixed to Qwen3-30B-A3B; conversely, `du2026-mcat` compares a 27B Gemma3 SpeechLLM against a 3.3B NLLB cascade without testing a matched `Whisper + Gemma3-27B` cascade.
- **BLEU exaggerates CoT gains over Direct ST:** On Zh→En CoVoST-2 in `huang2023-industrial`, CoT jumps +19.8 BLEU (17.8 → 37.6) while COMET moves only +1.0 (82.7 → 83.7).
- **Non-zero-shot benchmark contamination:** `chu2024-qwen2audio` beats Whisper-large-v3 on Common Voice 15, where Common Voice is in-distribution for Qwen2-Audio and zero-shot for Whisper.
- **Oracle-ASR gap:** Even with strong Canary-1B + Megatron-T5 CoT prompting, substituting ground-truth transcripts still adds +2.7 BLEU (`hu2025-cot-st`); on `ma2025-legoslm`, text Oracle remains 9–11 BLEU above `LegoSLM*`.

## Disconfirming pass

Active searches were run specifically to refute or bound the three headline claims of the field:
1. *"SpeechLLMs eliminate cascade error propagation"* → bounded by `papi2026-hearing` (cascades still lead overall and in human eval; Voxtral has 2× omissions) and `romerodiaz2026-listening` (standard CoT SpeechLLMs assign only 2.28% attribution to speech and propagate ~88% of cascade-level corruption error).
2. *"CoT (`ASR → ST`) strictly dominates Direct ST"* → bounded by `pareras2026-revisiting-direct` (CoT peaks at 20% pseudo-ST and degrades ASR by 7.4–13%, whereas Direct scales monotonically and, by the authors' unmeasured claim, needs roughly half the computational resources) and `hu2025-cot-st` (decoder-output CoT hurt De→En).
3. *"Aggressive length compression is required to bridge the speech–text modality gap"* → refuted for quality by `verdini2025-connect` (uncompressed 50 Hz Base ranks 1st/2nd in 7/8 cells) and bounded by `liu2025-voxtral` (8× / 6.25 Hz degrades WER >1%); length compression is a compute/context optimization, not a quality prerequisite.
