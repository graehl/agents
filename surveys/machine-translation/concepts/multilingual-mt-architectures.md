# Multilingual MT Architectures & Training Pipelines: Encoder–Decoder (`MADLAD-400`) vs. Decoder-Only Dense/MoE (`Hy-MT`)

> Synthesis grounded on `kudugunta2023-madlad400`, `zheng2025-hymt15`, `zheng2026-hymt2`, and `zheng2026-hymt3`.

## 1. Structural Comparison

| Dimension | `MADLAD-400 MT-3B` (`2309.04662`) | `Hy-MT1.5` (`2512.24092`) | `Hy-MT2` (`2605.22064`) | `Hy-MT3` (`2611.27673`) |
|---|---|---|---|---|
| **Architecture** | T5 dense Enc–Dec (`32L+32L`, `d=1024`, `d_ff=8192`, 16h) | Dense decoder-only (`1.8B`, `7B`) | Dense (`1.8B`, `7B`) + **Sparse MoE (`30B-A3B`)** | Dense (`1.8B`, `7B`) + **Sparse MoE (`30B-A3B`)** |
| **Language coverage** | 450+ langs (419 audited mono + 156/20,742 multiway LPs) | 33 langs (+ Mandarin–minority) | 33 langs (+ Mandarin–minority) | **102 langs** (+64 low-resource) |
| **Tokenizer** | 256k shared SentencePiece (`99.9995%` coverage, ~262M embed params) | Hunyuan LLM BPE tokenizer | Hunyuan LLM BPE tokenizer | Hunyuan LLM BPE tokenizer |
| **Pretraining / Mid-training** | From-scratch 50% MT + 50% MASS, UniMax `N=10`, `max_len=256`, 1M steps | General Hunyuan base → MT CPT → SFT | General Hy base → **~1T-token MT Mid-training** (mono + parallel + domain + IF) | Expanded 102L pipeline (training details deferred to Hy-MT2) |
| **Post-training** | None in paper (only optional 10k-step BT mix) | Strong-to-weak **reverse-KL OPD** (`7B → 1.8B`, 1M mono) + **5-dim Rubric GRPO** | **FCPT**: per-family **RG-OPD** (Chimera Teacher, **forward KL**) → per-family **5-dim MQM GRPO** (+ length penalty) → unified **Cross-family OPD** (**reverse KL** + Hy Instruct) | Error-typed optimization paired with **TransRubric** (`−74%` omissions, `−43%` mistranslations, `−40%` IF errors vs. Hy-MT2) |
| **Conditioning / Constraints** | Single source prefix `<2xx>` (stock); extensible via decoder `tgt_lang_cond`, inline terminology/style CPT | Prompt templates: terminology, context, `<sn>` format tags | Multilingual instruction prompts: terminology, style, personalization, delimiters, JSON/CSV, redaction | Full IFMTBench (`86.66` on `30B-A3B`) + OCR-noisy MT (`VISTA-Bench`) |
| **Quantization behavior** | Dense `d=1024` 32-dec-layer bandwidth-bound; W8A32/Q4 friendly on CPU with enc-heavy pruning + `cross_ffn` draft head | `1.8B` FP8 lossless; **GPTQ Int4 drops `−5.04` pts** on FLORES `XX⇔XX` | `1.8B` 2-bit SEQ QAT & 1.25-bit **Sherry** (`440 MB`, `1.5×` A15); **IFMTBench drops `−5.9` to `−8.0` pts under Q4_K_M** on dense 1.8B/7B | **`30B-A3B` MoE within `≤0.4` pts at Q8/FP8/Q4_K_M** and `IQ2` still beats `7B BF16` on 6/7 suites; `1.8B` still drops `−2.55..−3.25` pts |
| **License** | Apache-2.0 (models) | Hunyuan Community | Hunyuan Community | **Apache-2.0** |

## 2. Five Mechanistic Principles Extracted from the Literature

### Principle 1: Why Encoder–Decoder Still Wins Parameter Efficiency at Small Budgets — and Where Decoder-Only MoE Passes It
- In `kudugunta2023-madlad400`, `MT-3B` (bidirectional encoder + cross-attention) crushed `LM-8B` (2.7× larger causal decoder on identical data) by `+8.0` BLEU on WMT and `+7.9` BLEU on FLORES. Bidirectional source encoding computes source representations once with full context; causal decoders must re-carry source context through KV cache and expend decoder layers on source comprehension.
- **Why `Hy-MT2/3` overtakes stock `MADLAD-3B` anyway:**
  1. **Trillion-token general LLM pretraining + ~1T MT mid-training** gives far richer world/domain/instruction representations than 256-token sentence-level MT+MASS pretraining.
  2. **Sparse MoE (`30B-A3B`)** breaks the dense parameter-vs.-latency trade-off: active FLOPs per generated token stay at ~3B (`<1 TFLOP/sample` non-thinking), while 30B total parameters absorb 102 languages and domain terminology without cross-language capacity crowding.
  3. **Prompt-native conditioning** handles arbitrary constraints (terminology, style, context, structured JSON/HTML) without custom token layouts.
- **Architectural implication for our line:**
  - **On mobile / CPU / tight-RAM edge (`<3 GB` total weight footprint):** An **asymmetric encoder-heavy encoder–decoder** (`MADLAD` style: deep bidirectional encoder + shallow decoder + frozen-backbone speculative `cross_ffn` draft head) remains structurally superior to a dense 1.8B causal decoder in FLOPs-per-source-token and memory bandwidth per decoded token — provided we feed it **modern frontier distillation, on-policy KL, and rubric RL** (which stock MADLAD lacked).
  - **On server / desktop / high-RAM edge (`8–16 GB` quantized):** A **sparse MoE architecture (`~3B` active, `20–30B` total)** dominates dense models on both quality and quantization resilience (`Q4_K_M` within `0.4` pts, `IQ2` beating dense `7B BF16`). For an encoder–decoder backbone, **FFN MoE upcycling** (converting MADLAD's wide `d_ff=8192` FFNs into routed experts — especially in the encoder or language-family-routed decoder FFNs) is the direct analogue.

### Principle 2: Family-Centric Decomposition + KL-Direction Switching (FCPT)
- `Hy-MT2` (§2.2) reveals a clean two-phase post-training structure that directly attacks **multilingual negative interference**:
  1. **Isolate by language family during exploration & RL** (`RG-OPD` with **forward KL** → per-family `GRPO`), so East Asian, Western European, RTL, and Indic/SE-Asian scripts do not fight each other over shared gradient updates during policy optimization.
  2. **Consolidate back into one unified student via reverse-KL on-policy distillation (`Cross-family OPD`)** initialized from the mid-trained base (not from any single biased family branch), mixing in general instruction-following supervision (`Hy Instruct`) so instruction following does not collapse.
- Notice the **deliberate KL-direction asymmetry**:
  - **Forward KL** (\(D_{\text{KL}}(\pi_T \parallel \pi_\theta)\)) in `RG-OPD` is mass-covering — it prevents premature mode collapse before RL explores.
  - **Reverse KL** (\(D_{\text{KL}}(\pi_\theta \parallel \pi_T)\)) in `HY-MT1.5` strong-to-weak OPD and `Hy-MT2` `Cross-family OPD` is mode-seeking — it concentrates a smaller/unified student's limited capacity onto the teacher's highest-probability translations rather than smearing probability mass across mutually incompatible phrasings.

### Principle 3: Chimera Multi-Reference Teachers Beat Single-Teacher Static SFT
- Rather than training a giant MT-only teacher, `Hy-MT2` (§2.2.1) builds a **Chimera Teacher** by conditioning a strong general model (`Hy3-Preview`) on **multiple candidate translations + the original dataset label** \(\mathcal{R}(x)\) and scoring the student's **on-policy** rollouts.
- **Direct fit for our pipeline:** We already maintain multi-teacher translation corpora and strong general teachers (`Gemma 4 31B`, frontier judges, MBR ensembles). Feeding candidate pools into an on-policy reference-guided distillation loop directly addresses **exposure bias** and **translationese / multi-reference averaging** that static off-policy SFT cannot fix.

### Principle 4: Error-Typed Rubric Rewards (`MQM` / `TransRubric`) + Length Penalty Beat Holistic Neural Metrics
- Holistic metrics (`COMET`, `xCOMET-XXL`) mask systematic failure modes: `Hy-MT3` shows `Hy-MT2-30B-A3B` scored high on XCOMET yet still had **21.2% omission/addition** and **56.0% mistranslation** error rates on `WildMTBench`.
- Decomposing evaluation and RL reward into **explicit error categories** (`Terminology`, `Accuracy/Completeness`, `Linguistic Conventions`, `Style`, `Instruction Following`) with **rule-based degeneration pre-filters** (repetition/mixed-lang → 0) and an explicit **length penalty** \(P_{\text{len}} = \min(0.5|L_{gt}-L_y|/L_{gt}, 0.5)\) drove `Hy-MT3`'s `−74%` omission and `−43%` mistranslation reductions.
- `TransRubric` (`0.832` WMT26 Avg Corr vs. `xCOMET-XXL` `0.681`) also suggests we should track **error-typed diagnostics** (omission, hallucination, terminology, instruction adherence) alongside `MetricX-24` and `chrF++`.

### Principle 5: Quantization Fragility Concentrates in Small Dense Models & Constraint Following
- Across all three `Hy-MT` reports, two quantization laws recur:
  1. **Total parameter headroom buffers quantization noise:** `Hy-MT3-30B-A3B` loses `≤0.4` pts at `Q4_K_M`/`Q8`/`FP8`, while dense `1.8B` loses `−2.55` to `−5.04` pts under 4-bit PTQ (`Hy-MT1.5` GPTQ Int4 `−5.04` on `XX⇔XX`; `Hy-MT3-1.8B` `Q4_K_M` `−2.55` on Low-Res).
  2. **Instruction/terminology adherence degrades ~10–50× faster than generic FLORES under 4-bit PTQ:** On `Hy-MT2-7B`, `Q4_K_M` drops FLORES `XX⇔XX` by just `−0.16` pts (`87.06 → 86.90`) while dropping `IFMTBench` by **`−8.03` pts** (`83.14 → 75.11`)!
  3. **Sub-4-bit recovery requires distillation-based QAT:** `Hy-MT2` pairs **2-bit SEQ** and **1.25-bit Sherry (3:4 sparse ternary)** with **token-confidence-weighted forward+backward KL self-distillation** from the BF16 teacher (`440 MB` for `1.8B`, `1.5×` faster than 4-bit on Apple A15). (Cross-reference: [`surveys/quantization-outlier-suppression/survey.md`](../../quantization-outlier-suppression/survey.md) for activation-outlier suppression and static NPU/TPU quantization.)

## 3. Concrete Architecture & Training Levers for Our MT Line

Ranked by evidence strength and implementation tractability for our `MADLAD` + small-MT deployment targets:

1. **Test on-policy reverse-KL distillation + error-typed rubric GRPO on our MADLAD-3B / enc-heavy student** *(highest immediate ROI, zero architecture break)*:
   - Replace/augment pure off-policy teacher SFT with student-rollout reverse-KL OPD (`~0.5–1M` diverse + noisy + terminology/style prompts) followed by a short GRPO pass using rule pre-filter + length penalty + error-typed rubric judge (targeting omissions, terminology drops, and ASR-noise misparses).
2. **Always gate quantized MT checkpoints on constraint/terminology adherence, not just FLORES** *(immediate guardrail)*:
   - `Hy-MT2` Table 5 proves `Q4` can look lossless on FLORES (`−0.16`) while losing `−8` pts on terminology/style constraints. Include terminology + style + noisy-input evals in every W8A32 / INT4 / QAT gate.
3. **Evaluate language-family-expert → unified reverse-KL distillation (`FCPT`) for our 69-lang / low-resource expansion** *(medium-term training win)*:
   - Especially where non-Latin / low-resource scripts (`lo, si, ar, bn, sr, ru, ...`) suffer gradient interference against high-resource Latin pairs during joint CPT/RL.
4. **Explore sparse FFN MoE upcycling (`MADLAD` `d_ff=8192` → routed experts) or hybrid MoE server tier** *(architecture change for server/bulk MT)*:
   - `MADLAD-3B`'s `8×` FFN ratio (`1024 → 8192`) is already FFN-heavy; upcycling encoder/decoder FFNs into sparse experts (or adopting an Apache-2.0 `30B-A3B` class teacher/server tier if deployment policy permits) decouples multilingual capacity from active decode latency and dramatically improves 4-bit/2-bit quantization tolerance.
5. **Explore distillation-based QAT (2-bit SEQ / 1.25-bit Sherry 3:4 ternary + confidence-weighted FKL+RKL) for mobile CPU/edge** *(edge compression)*:
   - Particularly relevant for Pixel 11 ARMv9.3-A (`i8mm`/SME2) and Apple-silicon / mobile RAM budgets where `W8A32` MADLAD (~2.7 GB) is RAM-heavy while naive 4-bit PTQ degrades rare languages and terminology adherence.
