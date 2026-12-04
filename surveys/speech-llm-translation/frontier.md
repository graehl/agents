# Frontier: direct ASR/speech encoder → LLM speech-to-text translation

**Mode: grounded. Depth: analysis only** (provisional claims, void map, falsification checks, and capstone ranking; no research proposal drafted unless requested). Built on [survey.md](survey.md) (coverage cutoff `2026-12-02`).

## Provisional claim inbox

Fresh 2025–2026 `single-source` or `contested` claims that directly affect live architectural decisions:

### 1. Direct ST scales better than CoT (`ASR → ST`) under heavy pseudo-ST (`pareras2026-revisiting-direct`)
- **Claim & mechanism:** Scaling pseudo-ST from 0% to 100% (~30.1k repeated h), CoT peaks at 20% and degrades ASR WER by +7.4–13%, while Direct ST scales monotonically; the authors state, without measuring it, that Direct needs roughly half the computational resources of CoT.
- **Incumbent & improvement:** vs. CoT (`ASR <sep> ST`); Direct narrows the gap from ~7 XCOMET-XL to near-parity on `ca→x` (8,875 h), though `Direct_aug100` still trails `CoT_aug20` on average.
- **Regime:** Frozen mHuBERT-25Hz 500-centroid DSUs + `salamandraTA-7B-Instruct`, 6 European languages, FLEURS.
- **Author control & confounds:** Authors control training/eval; uses **discrete speech units (DSUs)** rather than continuous Whisper/Seamless/Conformer encoders, and repeats pseudo-ST epochs rather than scaling unique speech hours.
- **Independent check:** None yet.
- **Decision relevance:** Determines whether to invest in Direct vs. CoT / DUAL-CoT for a scaled SpeechLLM ST pipeline.
- **Cheapest discriminating check:** Compare Direct vs. CoT vs. DUAL-CoT at 1k / 10k / 50k unique pseudo-ST hours using a continuous 12.5 Hz encoder (Whisper or SeamlessM4T) + 2–8B LLM.
- **Revisit (unscheduled reminder):** 2027-06-01 (after ICASSP/ACL 2027 continuous-encoder scaling studies).

### 2. Standard CoT SpeechLLMs put ~2% of attribution on speech (`romerodiaz2026-listening`)
- **Claim & mechanism:** Value Zeroing shows `BASE-CoT` assigns only 2.28% attribution to speech during translation and drops ≈ −45 XCOMET-XL under 30% fluent transcript corruption; `NOISY-CoT` (25% corrupted transcripts, ASR loss masked) raises attribution 2.24× and cuts the drop to ≈ −15.
- **Regime:** Same DSU + `salamandraTA-7B-Instruct` stack, En→6 European langs, FLEURS + CONTRAPROST.
- **Confounds:** DSU-only (continuous acoustic encoders carry richer prosody/phonetics than 500-centroid mHuBERT DSUs); synthetic transcript corruption.
- **Independent check:** None yet.
- **Decision relevance:** Governs whether CoT training needs `NOISY`/`DUAL` regularization to get actual acoustic error recovery.
- **Cheapest discriminating check:** Run transcript-perturbation sensitivity (inject 10–30% fluent ASR errors into the CoT prefix via teacher forcing) on a continuous-encoder CoT model (Phi-4-Multimodal or MCAT).
- **Revisit (unscheduled reminder):** 2027-06-01.

### 3. Pure cross-modal KL distillation + 1% active TTS closes the text–speech gap (`cuervo2026-closing-gap`, SALAD)
- **Claim & mechanism:** NLL worsens broad-domain misalignment with scale; pure KL distillation (\(\alpha=1\)) scales as a power law and reaches within 1.3 pp of Qwen2.5-Omni-7B at >10× less speech data with −0.9 pp text forgetting.
- **Regime:** Qwen2.5-3B/7B + frozen causal Mimi codec + 122M causal adapter; evaluated on 6 English spoken understanding/QA benchmarks (not ST).
- **Confounds:** Evaluated on spoken QA/knowledge, **not speech translation**; uses a codec frontend rather than an ASR/ST encoder.
- **Independent check:** None yet.
- **Decision relevance:** Candidate pretraining objective to align an ASR encoder to an MT-strong LLM without losing text MT quality or needing huge paired ST corpora.
- **Cheapest discriminating check:** Compare NLL vs. pure-KL distillation on a frozen Whisper/Conformer + Gemma/Qwen MT-LLM on 5k h multilingual ASR, measuring zero-shot ST and text-MT forgetting.
- **Revisit (unscheduled reminder):** 2027-06-01.

### 4. CTC-posterior × LLM embedding projection (`ma2025-legoslm`) beats continuous linear prompts and enables zero-shot encoder swap
- **Claim & mechanism:** \(s_t = E \cdot o_t\) with `<blk>` downscaling beats 10-best AEC by +0.8–4.3 BLEU on CoVoST-2 and survives zero-shot encoder swap (20.9–22.4 vs 2.8–4.0 BLEU).
- **Regime:** Frozen USM-CTC 300M + full-finetuned Gemma-2B; CoVoST-2 (fr↔en, de↔en) and 8 MLS ASR languages.
- **Confounds:** Baseline `Speech Prompts` was an unaligned linear projector (not a 12.5 Hz MLP/WLQ-former pretrained on ASR+continuation), and full FT of Gemma-2B does not measure text forgetting; text Oracle still leads by 9–11 BLEU.
- **Independent check:** None yet.
- **Decision relevance:** High value if modular/swappable encoders (e.g., swapping domain or language ASR encoders without retraining the MT LLM) are a deployment requirement.
- **Cheapest discriminating check:** Benchmark `LegoSLM*` against a 12.5 Hz MLP/WLQ-former adapter trained with the same ASR+ST data and matched Gemma-2B budget.
- **Revisit (unscheduled reminder):** 2027-06-01.

## Void map

Natural axes of the field: **Interface / Alignment × Decoding & Training Regime × Scale / Language Regime**.

| Cell (Interface × Decoding × Regime) | Status | Evidence / Why unexplored |
|---|---|---|
| Continuous 12.5 Hz adapter × Direct ST × High-resource 7B–24B | `filled` | `chu2024-qwen2audio`, `liu2025-voxtral`, `papi2026-hearing` |
| Continuous adapter × CoT (`ASR <sep> ST`) × Low/med data 4B–27B | `filled` | `huang2023-industrial`, `abouelenin2025-phi4mini`, `du2026-mcat` |
| Frozen SFM × Continuous adapter × Controlled 7–8B ablation | `filled` | `verdini2025-connect` |
| DSU × Direct vs. CoT / DUAL / NOISY × European 7B | `filled` | `pareras2026-revisiting-direct`, `romerodiaz2026-listening` |
| CTC-posterior embedding bridge × Direct ST × 2B | `filled` | `ma2025-legoslm` |
| Pure-ASR adapter pretraining × Zero-shot ST × 7B | `tried-failed` | Collapses to 0.0 BLEU (`wang2023-blsp`, `liu2025-voxtral`) |
| NLL-only scaling × Broad-domain speech–text alignment × 3B–7B | `tried-failed` | Misalignment worsens with tokens (`cuervo2026-closing-gap`) |
| **V1:** Cross-modal KL distillation (SALAD) × Continuous ASR encoder → MT-LLM × Multilingual ST (zero-shot & low-resource) | `untried` | SALAD tested only English spoken QA with a Mimi codec; ST alignment papers still use NLL or continuation writing (BLSP). |
| **V2:** `NOISY-CoT` / `DUAL-CoT` × Continuous 12.5 Hz encoder × Noisy / code-switched / long-form ST | `untried` | `romerodiaz2026-listening` used 500-centroid DSUs on clean European speech; continuous encoders retain acoustic/prosodic cues that DSUs discard, and noisy/CS speech is where SpeechLLMs beat cascades (`papi2026-hearing`). |
| **V3:** Compact ≤1B–2B SpeechLLM (e.g., 100–300M encoder + 0.5–2B MT-LLM) × Matched-backbone cascade comparison | `untried` | `papi2026-hearing` stops at 4B–30B; `ma2025-legoslm` (2B) does not compare against a matched Gemma-2B cascade or 12.5 Hz adapter; on-device budget remains unmeasured. |
| **V4:** CTC-posterior bridge (`LegoSLM`) × Mixture-of-LoRAs + `DUAL-CoT` × Low-resource / swappable-encoder ST | `untried` | `LegoSLM` full-finetunes Gemma-2B (forgetting untested) and uses Direct ST only; combining posterior swappability with zero-forgetting LoRA + CoT has not been tested. |

### Falsification gate

- **V1 `prior-art-checked:`** Searched OpenAlex + web for `"KL distillation" "speech translation" LLM`, `SALAD "speech translation"`, `"cross-modal distillation" "SpeechLLM" translation 2025 2026`. Found BLSP-KD (continuation/KD on ASR/QA) and `cuervo2026-closing-gap` (SALAD on spoken QA, no ST), plus older encoder–decoder CTC/KD ST papers (pre-LLM). No controlled study applies SALAD's pure-KL + active-TTS recipe to continuous-encoder multilingual SpeechLLM ST.
- **V2 `prior-art-checked:`** Searched OpenAlex citers of `romerodiaz2026-listening` (1 citer) and `pareras2026-revisiting-direct` (3 citers), plus `"NOISY-CoT" OR "speech awareness" "chain-of-thought" "speech translation" Whisper OR Conformer`. Found no continuous-encoder replication or noisy/code-switched evaluation of `NOISY-CoT` / `DUAL-CoT`.
- **V3 `prior-art-checked:`** Checked `papi2026-hearing` (smallest SpeechLLM is Phi-4-Multimodal 5.6B / Voxtral Mini 4.7B), `ma2025-legoslm` (2B, no matched cascade), and `~/draft/research/speech-recognition/surveys/shared-encoder-speech-understanding/concepts/cascade-vs-direct-st.md` (explicitly notes no ≤300M comparison exists). Searched `"compact" OR "on-device" "SpeechLLM" "speech translation" cascade 2025 2026`; no controlled ≤2B matched-backbone SpeechLLM vs. cascade benchmark located.
- **V4 `prior-art-checked:`** Checked OpenAlex citers of `ma2025-legoslm` (12 citers) and searched `"LegoSLM" LoRA OR CoT OR "mixture of LoRAs"`. No follow-up combining CTC-posterior embedding projection with modality-isolated LoRA or CoT found.

## Capstone ranking

1. **V1 — Pure cross-modal KL distillation (SALAD-style) for continuous ASR-encoder → MT-LLM alignment**
   - **Coordinates:** Continuous 12.5 Hz SFM + KL distillation × Direct/CoT ST × Multilingual / low-resource.
   - **Impact (High):** Directly attacks the central bottleneck of post-hoc SpeechLLMs (the 20–30 point gap between post-hoc adapters and early-integrated models in `papi2026-hearing`, plus NLL's failure to scale in `cuervo2026-closing-gap`) without requiring 500k h of paired ST data.
   - **Tractability (High):** Needs only an existing multilingual ASR encoder (Whisper/SeamlessM4T/Canary), an MT-strong LLM (Gemma/Qwen), public ASR corpora, and a small active-TTS slice — runnable on a single multi-GPU node.
   - **Novelty-confidence (Medium-High):** SALAD is fresh (ICLR 2026) and English-QA-only; BLSP-KD is the nearest neighbor, so novelty depends on testing pure-KL (\(\alpha=1\)) + active selection specifically on multilingual ST and measuring text-MT forgetting.

2. **V2 — `NOISY-CoT` / `DUAL-CoT` with continuous 12.5 Hz encoders on noisy and code-switched ST**
   - **Coordinates:** Continuous 12.5 Hz SFM × `NOISY-CoT` / `DUAL-CoT` × Noisy, code-switched, and prosody-sensitive ST.
   - **Impact (High):** Resolves the central contradiction of CoT ST: CoT is the dominant data-efficient recipe (`phi4mini`, `mcat`, `huang2023`), yet puts only ~2% of its attribution on speech (`romerodiaz2026-listening`). Making CoT actually listen on continuous encoders could combine CoT's data efficiency with Direct SpeechLLMs' noise/code-switching edge (`papi2026-hearing`).
   - **Tractability (High):** Pure training-objective/data-mixing change on top of any existing continuous SpeechLLM recipe; cheap perturbation diagnostics (teacher-forced corrupted transcripts) give immediate signal.
   - **Novelty-confidence (High):** `romerodiaz2026-listening` is Interspeech 2026 with 1 citation and DSU-only experiments.

3. **V3 — Matched-backbone SpeechLLM vs. cascade benchmark in the compact (≤2B) regime**
   - **Coordinates:** Continuous 12.5 Hz + LegoSLM × Direct / CoT × Compact ≤2B (edge/phone) regime.
   - **Impact (Medium-High):** Directly informs on-device and low-cost deployment where 24–30B SpeechLLMs (`Voxtral-Small`, `Qwen3-Omni`, `MCAT-27B`) are unusable and current evidence stops at 4.7B+.
   - **Tractability (High):** Small models (0.5–2B LLMs + ≤300M encoders) are fast to train and evaluate on FLEURS / CoVoST-2 / NoisyFLEURS.
   - **Novelty-confidence (High):** Explicitly unmeasured in `papi2026-hearing` and `shared-encoder-speech-understanding`.

4. **V4 — Swappable CTC-posterior bridge (`LegoSLM`) with Mixture-of-LoRAs**
   - **Coordinates:** CTC-posterior embedding projection × Mixture-of-LoRAs × Modular multilingual ST.
   - **Impact (Medium):** Valuable for production systems that swap language/domain ASR encoders without retraining the MT LLM or regressing text tasks, though capped by the 9–11 BLEU gap to text Oracle if CTC posteriors bottleneck acoustic nuance.
   - **Tractability (High):** Lightweight adapter/LoRA setup on a CTC-capable encoder + 2–4B LLM.
   - **Novelty-confidence (High):** No located follow-up combines `ma2025-legoslm` with `abouelenin2025-phi4mini`'s Mixture-of-LoRAs.
