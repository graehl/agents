**Source:** *LegoSLM: Connecting LLM with Speech Encoder using CTC Posteriors* — [PDF](https://arxiv.org/pdf/2505.11352) · [arXiv](https://arxiv.org/abs/2505.11352)

## 2026-12-02 — 4-neon (medium)

**Purpose:** Evaluates a vocabulary-space CTC-posterior bridge (`s_t = E · o_t`) as a modular alternative to continuous speech-prompt projectors and cascaded N-best ASR error correction (AEC) for both ASR and ST.  
**Read:** Abstract, §1–§7, Appendix A.2 (`extract/ma2025-legoslm/html/2505.11352.md:1-530,653-658`).

### Claims and evidence
- **Method** (`:43-156`, `:161`, `:655`): Fine-tune a 300M USM encoder with CTC loss over the LLM's 256K vocabulary (+ `<blk>`). Freeze USM-CTC, compute frame-level pseudo-speech embeddings as the CTC-posterior-weighted sum of the LLM's input embedding matrix ($\mathbf{s}_t = \mathbf{E}\cdot\mathbf{o}_t$), concatenate with text prompt embeddings, and full-finetune Gemma 2B (`pt_f32` for ASR, `it_f32` for AST). Variant **LegoSLM\*** downscales the `<blk>` logit by $\log(10^4)$ before softmax (`:108-114`).
- **Speech translation (CoVoST 2, Table 6 `:477-488`, BLEU on fr→en / de→en / en→de)**:
  - Oracle (reference ASR transcript → fine-tuned Gemma 2B): **36.5 / 30.1 / 31.8**.
  - Continuous Speech Prompts (linear projector, no frame stacking): SP (U+P+G) collapses to **11.3 / 9.8 / 15.7**; SP (P+G) to **9.7 / 7.5 / 13.4**—attributed to limited ST training data making continuous cross-modal alignment fail (`:473`, case examples in Table 8 `:505-518`).
  - Cascaded AEC (1-best → 10-best): improves from **18.7 / 16.7 / 18.6** ($n=1$) to **21.5 / 18.7 / 20.3** ($n=10$).
  - **LegoSLM\*** achieves **25.8 / 21.1 / 21.1** (+4.3 / +2.4 / +0.8 BLEU over 10-best AEC; +14.5 / +11.3 / +5.4 over SP U+P+G; plain LegoSLM without blank downscaling gets 23.8 / 18.9 / 20.3).
- **Zero-shot modularity (swapping encoders without retraining Gemma)**:
  - **en→de AST** (Table 7 `:490-501`, swapping `multi` USM-CTC for `mls-en` / `public` / `lbs` USM-CTC): SP collapses to **2.8–4.0 BLEU**; LegoSLM (with optimal softmax temperature $\tau$) achieves **20.9 / 22.4 / 18.7**, matching or edging 10-best AEC (**20.9 / 22.3 / 18.4**).
  - **MLS_en ASR** (Table 3 `:324-389`): SP collapses to **165–219% WER**; LegoSLM achieves **6.7 / 7.2 / 8.1 WER** (32–37% WERR over standalone USM-CTC 9.5 / 10.7 / 12.8). Notably, `<blk>` downscaling (`LegoSLM*`) hurts cross-domain transfer from `lbs` (8.8 vs 8.1 WER, `:389`).
- **ASR performance (in-domain matched encoder)** (Tables 1–2 `:185-316`):
  - MLS en-us (`MLS_en` / `LBS_other` WER): USM-CTC 8.9 / 6.8 → SP (U+P+G) 5.2 / 4.8, SP (P+G) 5.5 / 5.2, AEC ($n=10$) 7.8 / 5.7, LegoSLM 6.1 / 5.5, **LegoSLM\*** **5.6 / 5.2** (37% WERR on `MLS_en`, matching frozen-encoder SP P+G).
  - 8-language MLS (`multi`, Table 2): USM-CTC avg 17.8 WER → SP (P+G) 8.8 (50% WERR), **LegoSLM\*** **9.1** (49% WERR), AEC ($n=10$) 13.8 (22% WERR). Gap to SP widens on lower-resource languages (Polish 104h: 12.7 vs 11.7 WER, `:316`).
- **Efficiency, mismatched vocabularies, and decode-time AM/LM control**:
  - **Top-$K$ sparsification** (Table 4 `:413-456`): Keeping top-$K=100$ CTC logits (`LegoTopS*`) matches full 256K softmax (5.6 / 5.3 vs 5.6 / 5.2 WER), $K=10$ is close (5.8 / 5.5), while $K=1$ (greedy CTC) degrades sharply to 7.0 / 6.6. Softmax weighting beats a learned projection over concatenated top-$K$ embeddings (`LegoTopP*`, 6.0 / 7.5 at $K=10$).
  - **Mismatched vocabulary** (Table 5 `:460-469`): A 16K-vocab USM-CTC bridged to 256K-vocab Gemma via a randomly initialized 12M-param embedding table matches matched-vocab LegoSLM* (5.6 / 5.2 WER), though this re-introduces a learned mapping table.
  - **AM/LM spectrum control** (§5.3, `:391-408`): Softmax temperature $\tau$ on CTC logits trades off encoder vs LLM trust at decode time without retraining ($\tau=1.1$ optimal when LLM is stronger than encoder; $\tau\approx 0.6$ optimal when encoder is stronger).

### What it means for our survey
- **Distinct third interface family ("posterior-weighted embedding bridge")** sitting cleanly between continuous speech prompts and discrete-text cascades: preserves lattice/uncertainty information (beating 10-best AEC by +0.8 to +4.3 BLEU without beam-search overhead) while preserving **zero-shot encoder swappability** and **low-data ST sample efficiency** (where continuous linear speech prompts collapsed to 7.5–15.7 BLEU).
- **Direct practical lever for ASR-encoder → LLM MT**: Projecting via ASR CTC posteriors into the LLM's own embedding space acts as an implicit lexical alignment prior, drastically lowering the ST data needed to align speech to an LLM—and gives a decode-time knob ($\tau$) for domain shift.

### What it does not show
- **Weak continuous-prompt baseline for ST**: The SP baseline used only a single linear layer with **no frame stacking** and **no ASR pre-alignment stage** (`:169`, `:473`)—modern SpeechLLMs pre-align on large ASR data before ST (cf. `verdini2025-connect`, `abouelenin2025-phi4mini`), so SP's 7.5–15.7 BLEU collapse reflects unaligned low-data ST rather than the ceiling of continuous adapters.
- **Modest absolute ST quality & narrow scope**: Evaluated only on 3 CoVoST 2 pairs in BLEU (no COMET/MetricX), with Gemma 2B full-finetuned (no LoRA, no larger LLMs, no text-forgetting check, `:526`), and LegoSLM* (21.1–25.8 BLEU) still trails the Oracle text ceiling by 9–11 BLEU.
- **No length compression**: Passes every encoder frame to the LLM (`:169`), leaving long-form compute/memory costs unaddressed, and discards non-lexical acoustic/prosodic cues by bottlenecking through source-language CTC tokens.

### Leads worth fetching
- **LegoNN** (Dalmia et al., 2023, IEEE/ACM TASLP) & **Lego-Features** (Botros et al., 2023, ICASSP) — modular CTC-posterior encoder-decoder precursors (`:31`).
- **Fathullah et al. (2024)** (*Prompting large language models with speech recognition abilities*, ICASSP 2024) — minimal linear-projection speech-prompt baseline (`:39`, `:169`).
