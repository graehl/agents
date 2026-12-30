# Open Frontier: Machine Translation Architecture & Training Hypotheses

> Maintained alongside [survey.md](survey.md) and [concepts/multilingual-mt-architectures.md](concepts/multilingual-mt-architectures.md) to prioritize architecture changes, additions, and improvement experiments.

## 1. Unsettled Questions (Gaps in the Grounded Literature)

1. **Modern-supervised encoder–decoder vs. decoder-only at matched active FLOPs & weight budget:**
   - `Hy-MT1.5/2/3` never benchmark against a modern frontier-distilled encoder–decoder (nor `MADLAD-400` or `NLLB-200`). Conversely, `MADLAD-400` only compared against an 8B UL2 causal LM without modern MT mid-training, OPD, or RL.
   - *Active local test:* Our `AIP-2948` head-to-head evaluation (`Hy-MT3-1.8B / 7B / 30B-A3B` vs. our CPT/distilled `MADLAD M69` across clean FLORES, terminology/style, and noisy ASR-input MT on `MetricX-24` + `chrF++` + latency/RAM) directly measures this missing cell.
2. **How much of `Hy-MT2`'s gain comes from `FCPT` (language-family isolation) vs. `RG-OPD` (Chimera Teacher) vs. `MQM GRPO`?**
   - `zheng2026-hymt2` publishes no stage-by-stage ablation, nor any comparison of FCPT vs. flat all-language OPD+GRPO at equal compute.
3. **What is the actual quality curve of 1.25-bit `Sherry` (3:4 sparse ternary) on multilingual MT & constraints?**
   - `zheng2026-hymt2` reports `440 MB` and `1.5×` Apple A15 speedup for `Hy-MT2-1.8B` 1.25-bit Sherry, but omits the 1.25-bit accuracy row from Table 5 (where 2-bit already drops `−10.37` pts on `IFMTBench`).
4. **Noisy / ASR-transcript MT robustness:**
   - `Hy-MT3` evaluates OCR-to-MT (`VISTA-Bench`), showing `30B-A3B` (`45.73`) still trails `GPT-6.1-Sol (T)` (`51.97`). Neither `Hy-MT` nor `MADLAD-400` systematically studies **ASR-error-matched** MT robustness (phonetic homophones, missing punctuation, disfluencies, code-switched/unsegmented output).

## 2. Candidate Architecture Changes & Additions (Ranked)

| Priority | Lever | Target Regime | Expected Gain / Mechanism | Main Risk / Check |
|---:|---|---|---|---|
| **P1** | **On-policy reverse-KL distillation + error-typed rubric GRPO** on `MADLAD` (or enc-heavy student) | Both edge & server | Eliminates exposure bias, cuts omissions/terminology drops (`Hy-MT2/3`'s biggest win) without changing inference graph | Need fast verifier/judge + length penalty (`Hy-MT2` Eq. 2) to prevent brevity/verbosity hacking |
| **P2** | **Language-family-expert → unified reverse-KL `FCPT`** for low-resource / non-Latin expansion | 69–102+ langs | Reduces gradient interference between high-resource Latin and low-resource non-Latin scripts (`lo, si, ar, bn, sr, ru`) | Extra branch management cost; verify against flat balanced OPD on 2 families first |
| **P3** | **Sparse FFN MoE upcycling** of encoder–decoder (`MADLAD` `d_ff=8192` → routed experts) | Server / desktop (`8–16 GB` quantized) | Keeps active compute low while expanding total multilingual capacity and gaining `30B-A3B`-class `Q4_K_M` resilience (`≤0.4` pt drop) | Higher RAM footprint (unsuitable for `<3 GB` mobile); check router balance on rare languages |
| **P4** | **Distillation-based sub-4-bit QAT** (2-bit SEQ or 1.25-bit Sherry 3:4 ternary + confidence-weighted FKL+RKL) | Mobile CPU / Pixel 11 (`<1–1.5 GB`) | Compresses dense `1.8–2.7B` models `2–4×` beyond INT4 with SIMD-friendly unpacking | `IFMTBench` / terminology fragility (`Hy-MT2` Table 5); always gate on constraint + rare-lang suites |
| **P5** | **TransRubric-style error-typed evaluation** alongside `MetricX-24` | Evaluation & data curation | Separates omissions, mistranslations, terminology drops, and style/format failures that scalar `MetricX-24`/`XCOMET` conflate | Judge cost & model-family bias; validate correlation against human / `MetricX-24` on our pairs |

## 3. Next Papers to Fetch (Expansion Queue)

When deepening this survey beyond the `Hy-MT` + `MADLAD-400` anchor set, fetch and ground:
- `zheng2025-hunyuan-mt` (`arXiv:2509.05209`) — underlying CPT/SFT data curation & early Hunyuan-MT recipe referenced by `HY-MT1.5`.
- `li2026-index-translate` (`arXiv:2609.40181`) — `Index-Translate-2B` (strongest ASRLIKE screen score in `Ngoroth`'s 4-way mobile comparison, `3/20` serious flags vs. `Hy-MT2-1.8B` `7/20`).
- `huang2026-sherry` (`arXiv:2601.07892`) — 1.25-bit 3:4 sparse ternary quantization + SIMD kernels used in `Hy-MT2`.
- `bogoychev2020-bergamot` / Mozilla Translations (`github.com/mozilla/translations`) — `int8shiftAll` + lexical shortlist tiny encoder–decoder architecture (`~170×` faster than 1.8B LLMs on CPU, `15–60 ms`).
- `rei2025-towerplus` (`arXiv:2506.17080`) & `cheng2025-seed-x` (`arXiv:2507.13618`) — competing open-weights decoder-only MT families (`7B–72B`).
- `costajussa2022-nllb` (`arXiv:2207.04672`) — 200-lang sparse-MoE encoder–decoder (`NLLB-54B`) baseline for encoder–decoder MoE architecture design.
- `agarwal2024-gkd` (`arXiv:2306.13649`) & `gu2025-minillm` (`arXiv:2306.08543`) — primary on-policy & reverse-KL distillation ablations cited by `HY-MT1.5`.
