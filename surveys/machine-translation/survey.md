# Field map: open-weights multilingual machine translation architectures & training pipelines

**Mode:** grounded (fetch \(\to\) full-text Markdown \(\to\) citation-verified).
**Coverage cutoff:** 2026-12-30.
**Manifest:** 4 primary anchor papers in [related-work/papers.yaml](related-work/papers.yaml), all 4 fetched and read from committed full-text extracts (`related-work/extract/<key>/`) with committed per-paper reading notes (`related-work/readings/<key>.md`), 1 architecture synthesis page (`concepts/multilingual-mt-architectures.md`), and 1 mobile deployment/runtime case study (`concepts/mobile-mt-runtimes-and-deployments.md`, covering `Ngoroth/offline-translator-android` v1.0.0).
**Purpose:** Maintain a grounded technical model of the architectural and training-pipeline differences between dense T5 encoder–decoder MT (`MADLAD-400`) and modern dense/MoE decoder-only MT (`Hy-MT1.5`, `Hy-MT2`, `Hy-MT3`) to guide architecture changes, additions, and improvement attempts across our MT program.
**Cross-survey links:** Quantization outlier suppression, QAT (`ParetoQ` / `BitDistiller` / `QuEST`), and static mobile NPU/TPU quantization live in [`surveys/quantization-outlier-suppression/survey.md`](../quantization-outlier-suppression/survey.md); general distillation theory in [`surveys/distillation/survey.md`](../distillation/survey.md); RL post-training in [`surveys/rl-post-training/survey.md`](../rl-post-training/survey.md); speech-LLM translation in [`surveys/speech-llm-translation/survey.md`](../speech-llm-translation/survey.md).

---

## Executive map at a glance

| Paper | Arch & Scale | Langs | Core Innovation | Headline Evidence | Reading Packet |
| :--- | :--- |---:| :--- | :--- | :--- |
| **`kudugunta2023-madlad400`** (NeurIPS 2023) | Dense T5 Enc–Dec (`3B`, `7.2B`, `10.7B`; `32+32L`, `d=1024`, `d_ff=8192`) | 450+ | Manually audited 419-lang corpus (`2.8T–5.0T` tok) + 8-gram multiway bitext (`11.9B` pairs) + 50/50 MT/MASS with UniMax `N=10` | `MT-3B` beats matched `LM-8B` by `+8.0` BLEU WMT / `+7.9` FLORES; `MT-7.2B` matches `NLLB-54B` on WMT `xx2en` | [kudugunta2023-madlad400.md](related-work/readings/kudugunta2023-madlad400.md) |
| **`zheng2025-hymt15`** (arXiv Dec 2025) | Dense Decoder-only (`1.8B`, `7B`) | 33 | 4-stage pipeline: MT CPT → SFT → **Strong-to-Weak reverse-KL OPD** (`7B → 1.8B`, 1M mono) → **5-dim Rubric GRPO**; prompt-driven terminology/context/format | `1.8B` (`0.18s`/50-tok) beats `Tower-Plus-72B`, `Qwen3-32B`, and commercial APIs; GPTQ Int4 drops `−5.04` XCOMET on `XX⇔XX` | [zheng2025-hymt15.md](related-work/readings/zheng2025-hymt15.md) |
| **`zheng2026-hymt2`** (arXiv May 2026) | Dense (`1.8B`, `7B`) + **Sparse MoE (`30B-A3B`)** | 33 | **~1T-tok MT Mid-training** + **FCPT** (per-family forward-KL **RG-OPD** via **Chimera Teacher** → per-family 5-dim **MQM GRPO** + length penalty → unified reverse-KL **Cross-family OPD**) + **2-bit SEQ / 1.25-bit Sherry** KL-QAT | `7B` jumps `80.98 → 86.89` FLORES `XX⇔XX`; `30B-A3B` hits `87.47` (`98.6%` Gemini 3.1 Pro T) & `84.34` WMT25 GEMBA; `Q4_K_M` loses `−5.9..−8.0` pts on IFMTBench | [zheng2026-hymt2.md](related-work/readings/zheng2026-hymt2.md) |
| **`zheng2026-hymt3`** (arXiv Nov 2026) | Dense (`1.8B`, `7B`) + **Sparse MoE (`30B-A3B`)**, **Apache-2.0** | **102** | +64 low-resource langs; error-typed optimization cutting WildMTBench omissions `−74%`, mistranslations `−43%`, IF errors `−40%`; open **TransRubric** judge (`0.832` WMT26 Corr) | `30B-A3B` (`<1 TFLOP/sample`, non-thinking) beats non-thinking flagships on General/Wild/IFMTBench; `Q4_K_M`/`Q8`/`FP8` within `≤0.4` pts (`IQ2` beats `7B BF16` on 6/7 suites) | [zheng2026-hymt3.md](related-work/readings/zheng2026-hymt3.md) |

---

## Core Architectural Synthesis

Full breakdown: [concepts/multilingual-mt-architectures.md](concepts/multilingual-mt-architectures.md).

1. **Encoder–decoder (`MADLAD`) vs. Decoder-only (`Hy-MT`) is not a one-way obsolescence — it is a footprint-regime split:**
   - At **edge / mobile RAM (`<3 GB` weights)**, `MADLAD`'s bidirectional source encoding + cross-attention retains a strong parameter/FLOP efficiency edge (proven directly in `kudugunta2023-madlad400`, where `MT-3B` beat `LM-8B` by `+8` BLEU on identical data), especially once paired with asymmetric encoder-heavy pruning, decoder-side `tgt_lang_cond`, and frozen-backbone `cross_ffn` speculative draft heads. Its historical quality deficit vs. `Hy-MT` came primarily from **stock 2023 pretraining (`max_len=256`, sentence-level MT+MASS, no post-training)** rather than the encoder–decoder inductive bias itself.
   - At **server / high-RAM budgets (`8–16 GB` quantized)**, **sparse MoE (`30B-A3B`)** wins cleanly: active per-token compute stays at ~3B (`<1 TFLOP/sample` non-thinking), 30B total parameters relieve 102-language capacity crowding, and 4-bit/2-bit quantization stays nearly lossless (`≤0.4` pts at `Q4_K_M`; `IQ2` beats dense `7B BF16` on 6/7 suites).
2. **The training-pipeline delta (`Hy-MT1.5 → Hy-MT2 → Hy-MT3`) is the biggest transferable lever for our MADLAD line:**
   - **On-policy distillation with KL-direction switching:** Forward KL (`RG-OPD`) from a multi-reference **Chimera Teacher** before RL (mass-covering) → **reverse KL** (`Cross-family OPD` / strong-to-weak OPD) when consolidating into a smaller or unified student (mode-seeking).
   - **Family-Centric Post-training (`FCPT`):** Isolating language families during OPD + GRPO curbs cross-family interference before distilling back into one unified model.
   - **Error-typed rubric rewards (`MQM` / `TransRubric`) + rule pre-filters + length penalty:** Holistic metrics hid `21.2%` omissions and `56.0%` mistranslations in `Hy-MT2`; explicit error typing drove `Hy-MT3`'s `−74%` omission and `−43%` mistranslation drops.
3. **Quantization traps for MT deployment:**
   - **Constraint following collapses first:** `Hy-MT2-7B Q4_K_M` loses only `−0.16` pts on FLORES `XX⇔XX` yet drops **`−8.03` pts on `IFMTBench`** (`−5.89` on `1.8B`). Always gate quantized MT models on terminology/style/formatting adherence, never FLORES alone.
   - **Sub-4-bit on dense `<2B` requires distillation-based QAT:** Naive GPTQ Int4 drops `HY-MT1.5-1.8B` by `−5.04` pts; `Hy-MT2` recovers compact mobile deployment via **2-bit SEQ** and **1.25-bit Sherry (3:4 sparse ternary)** trained with token-confidence-weighted forward+backward KL self-distillation.

---

## Navigation

- **Glossary:** [GLOSSARY.md](GLOSSARY.md)
- **Architecture & Pipeline Synthesis:** [concepts/multilingual-mt-architectures.md](concepts/multilingual-mt-architectures.md)
- **Mobile Runtimes & Deployments (`Ngoroth/offline-translator-android`, Bergamot/Marian, `llama.cpp`):** [concepts/mobile-mt-runtimes-and-deployments.md](concepts/mobile-mt-runtimes-and-deployments.md)
- **Open Hypotheses & Next Experiments:** [frontier.md](frontier.md)
- **Paper Manifest & Readings:** [related-work/papers.yaml](related-work/papers.yaml) · [related-work/readings/](related-work/readings/)
