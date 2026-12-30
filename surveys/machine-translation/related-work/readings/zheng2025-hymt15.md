---
key: zheng2025-hymt15
title: "HY-MT1.5 Technical Report"
authors: ["Mao Zheng", "Zheng Li", "Tao Chen", "Mingyang Song", "Di Wang"]
year: 2025
venue: arXiv (Tencent Hunyuan Technical Report)
arxiv: "2512.24092"
url: "https://arxiv.org/abs/2512.24092"
code_repo: "https://github.com/Tencent-Hunyuan/HY-MT"
weights_collection: "https://huggingface.co/tencent/HY-MT1.5-1.8B"
license: Tencent-Hunyuan-Community (check HF card; Hy-MT3 later Apache-2.0)
regime: "Decoder-only dense multilingual MT (1.8B, 7B) over 33 languages trained via MT CPT → SFT → Strong-to-Weak On-Policy Distillation (reverse KL) → Rubrics-based GRPO"
adopt_triggers:
  - "Compressing a strong 7B+ MT teacher into a fast ~1.8B on-device student via reverse-KL on-policy distillation on ~1M monolingual source prompts"
  - "Replacing single-scalar RL reward models with multi-dimensional rubric scoring (Accuracy, Fluency, Consistency, Cultural Appropriateness, Readability) under GRPO"
  - "Designing minimal prompt templates for terminology, context-aware disambiguation, and inline XML/tag format preservation"
fails_on:
  - "PTQ Int4 (GPTQ) on dense 1.8B suffers severe degradation (−5.04 pts on FLORES XX⇔XX: 0.7840 → 0.7336), motivating QAT (2-bit SEQ / 1.25-bit Sherry in Hy-MT2) or sparse MoE capacity"
  - "Limited to 33 languages and lacks the FCPT language-family expert decomposition and 30B-A3B MoE tier introduced in Hy-MT2/Hy-MT3"
  - "Defers CPT/SFT data curation details to earlier Hunyuan-MT report (2509.05209) and provides no ablation separating SFT, OPD, and GRPO"
---

**Source:** *HY-MT1.5 Technical Report* — [PDF](https://arxiv.org/pdf/2512.24092) · [arXiv](https://arxiv.org/abs/2512.24092) · Local extract: [`extract/zheng2025-hymt15/zheng2025-hymt15.md`](../extract/zheng2025-hymt15/zheng2025-hymt15.md)

**Reader:** `4-neon` (2026-12-30). **Scope read:** full text (lines 1–349, including Tables 1–4 and Figures 1–4). **Purpose:** capture the original Strong-to-Weak On-Policy Distillation (`7B → 1.8B`) and Rubrics-based GRPO recipe that founded the Hy-MT lineage.

## Layer 0 — Triage Card

- **Delta over prior (`Hunyuan-MT-7B` / `HY-MT1.0-7B`):** Introduces a **1.8B** compact student alongside **7B** via a 4-stage pipeline: MT-oriented CPT → SFT → **Strong-to-Weak On-Policy Distillation** (`HY-MT1.5-7B → 1.8B` on ~1M monolingual samples across 33 languages using per-token **reverse KL**) → **Rubrics-based GRPO** (5 weighted dimensions: Accuracy, Fluency, Consistency, Cultural Appropriateness, Readability). Adds prompt-driven **terminology intervention**, **context-aware translation**, and **inline `<sn>` format preservation**. `HY-MT1.5-1.8B` reaches `0.7840` FLORES `XX⇔XX` XCOMET-XXL at `0.18 s` mean latency (50-tok ZH→EN), outperforming `Tower-Plus-72B` (`0.7002`), `Qwen3-32B` (`0.7433`), and commercial APIs (`Google`, `Baidu`, `iFLYTEK`, `Doubao`, `Microsoft`) in both automatic and ZH⇔EN human evaluation (`2.74` vs. `2.69` Microsoft).
- **Evidence ceiling & failure boundary:**
  - Strongest claim: Strong-to-weak on-policy reverse-KL distillation (`7B → 1.8B`) + rubric GRPO bridges most of the small-model quality gap, reaching ~90% of `Gemini 3.0 Pro` on FLORES-200 (`0.7840` vs. `0.8773`) and `0.5308` vs. `0.5505` on WMT25 XCOMET-XXL while running at `0.18 s` vs. `0.45 s` for `7B`.
  - Sharpest failure boundary: **PTQ Int4 (GPTQ) hits dense 1.8B hard** (`FLORES XX⇔XX` `0.7840 → 0.7336`, `−5.04` pts; `CometKiwi` `0.7182 → 0.6884`), whereas `W8A8C8-FP8` is essentially lossless (`0.8379` vs. `0.8361` ZH⇔XX; `0.7794` vs. `0.7840` XX⇔XX). Also omits stage-by-stage ablations and defers CPT/SFT data specs to `Hunyuan-MT` (`2509.05209`).
- **Adopt-when trigger:** Distilling a stronger MT model (or ensemble) into a compact edge/mobile student using **student-sampled trajectories (`~1M` monolingual source inputs)** with reverse KL before a final rubric-GRPO polish.

## Layer 1 — Operational Spec & Evidence Matrix

### Four-Stage Training Recipe (`extract/zheng2025-hymt15/zheng2025-hymt15.md` §2)

1. **Base & MT-oriented CPT + SFT (§2.1):** Initialized from `Hunyuan-1.8B-Pretrain` and `Hunyuan-7B-Pretrain`; CPT on multilingual monolingual + parallel corpora followed by SFT for general translation and prompt-constrained translation (terminology, context, `<sn>` tag preservation).
2. **Rubrics-based GRPO (§2.2):** Replaces holistic scalar reward with an LLM evaluator scoring 5 explicitly weighted dimensions — **Accuracy** (faithfulness, no omissions/mistranslations/hallucinations), **Fluency**, **Consistency** (terminology/style/context), **Cultural Appropriateness**, **Readability** — aggregated into the GRPO reward.
3. **Strong-to-Weak On-Policy Distillation (§2.3, for `1.8B`):** Uses fully trained `HY-MT1.5-7B` as teacher on **~1M monolingual samples** spanning all 33 languages (including minority languages/dialects). Student generates trajectories \(x \sim \pi_\theta\) and minimizes per-token **reverse KL**:
   \[
   \text{KL}(\pi_\theta \parallel \pi_{\text{teacher}}) = \mathbb{E}_{x \sim \pi_\theta}\!\left[\log \pi_\theta(x_{t+1}\mid x_{1..t}) - \log \pi_{\text{teacher}}(x_{t+1}\mid x_{1..t})\right].
   \]
   Followed by a **second RL (GRPO) pass** on the distilled `1.8B` model.
4. **Quantization (§2.4, §3.5):** Evaluates `W8A8C8-FP8` (near-lossless) and `GPTQ Int4` (significant degradation on 1.8B), motivating offset-adjusted symmetric per-channel 2-bit QAT (developed further into SEQ + Sherry in `Hy-MT2`).

### Key Quantitative Results (`2512.24092`, Tables 1, 2, 4)

| Model | FLORES `ZH⇔XX` (XCOMET / Kiwi) | FLORES `EN⇔XX` (XCOMET / Kiwi) | FLORES `XX⇔XX` (XCOMET / Kiwi) | WMT25 (XCOMET / Kiwi) | Mand.⇔Min. (XCOMET / Kiwi) | Latency (50-tok) |
|---|---|---|---|---|---|---:|
| `Gemini 3.0 Pro` | 0.8982 / 0.7882 | 0.9413 / 0.8809 | 0.8773 / 0.7530 | 0.5505 / 0.6552 | 0.5921 / 0.5274 | — |
| `Qwen3-235B-A22B` | 0.8539 / 0.7651 | 0.9029 / 0.8586 | 0.8018 / 0.7313 | 0.4375 / 0.5820 | 0.4493 / 0.4456 | — |
| `Tower-Plus-72B` | 0.7969 / 0.7182 | 0.8416 / 0.8113 | 0.7002 / 0.6553 | 0.4100 / 0.5554 | 0.3855 / 0.3540 | — |
| `Microsoft-Translator` | 0.8234 / 0.7297 | 0.8917 / 0.8546 | 0.8007 / 0.7253 | 0.3993 / 0.5994 | 0.5196 / 0.3218 | ~0.45 s |
| `HY-MT1.0-7B` | 0.8643 / 0.7913 | 0.9065 / 0.8610 | 0.7829 / 0.7210 | 0.6023 / 0.6735 | 0.6082 / 0.4162 | — |
| **`HY-MT1.5-1.8B`** | 0.8361 / 0.7655 | 0.8942 / 0.8411 | 0.7840 / 0.7182 | 0.5308 / 0.6195 | 0.5806 / 0.4084 | **0.18 s** |
| `HY-MT1.5-1.8B-FP8` | 0.8379 / 0.7659 | 0.8905 / 0.8396 | 0.7794 / 0.7156 | — | — | — |
| `HY-MT1.5-1.8B-Int4` | 0.8060 / 0.7462 | 0.8665 / 0.8234 | 0.7336 / 0.6884 | — | — | — |
| **`HY-MT1.5-7B`** | **0.8690 / 0.7924** | **0.9093 / 0.8650** | **0.8098 / 0.7336** | **0.6159 / 0.6885** | **0.6174 / 0.4455** | 0.45 s |

*Human eval (0–4 scale, ZH⇔EN avg, Table 2):* `HY-MT1.5-1.8B` **2.74** (`3.01` ZH⇒EN / `2.61` EN⇒ZH) vs. `Microsoft` `2.69`, `iFLYTEK` `2.65`, `Doubao` `2.64`, `Baidu` `2.55`, `Google` `2.34`.

### Skeptics' Notes & Confounds

1. **Missing ablations:** No table separates CPT+SFT vs. on-policy reverse-KL distillation vs. post-OPD GRPO, nor compares on-policy vs. off-policy distillation on the same 1M samples.
2. **Latency hardware unspecified:** §3.3 reports `0.18 s` (`1.8B`) and `0.45 s` (`7B`) for 50-token ZH→EN sequential translation without stating GPU/CPU hardware, batch size, or serving engine.
3. **Int4 fragility on small dense models:** The `−5.04` XCOMET-XXL drop on `HY-MT1.5-1.8B-Int4` (`0.7840 → 0.7336`) is an early confirmation of what `Hy-MT2` and `Hy-MT3` later show at scale: dense sub-2B models lose substantial multilingual capacity under PTQ 4-bit, whereas QAT or sparse MoE (`30B-A3B`) holds up far better.
4. **Leads worth fetching:** `zheng2025-hunyuan-mt` (`2509.05209`, the base CPT/SFT data recipe), `cheng2025-seed-x` (`2507.13618`), `agarwal2024-gkd` (`2306.13649`), `gu2025-minillm` (`2306.08543`).
