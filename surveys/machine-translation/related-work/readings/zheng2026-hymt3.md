---
key: zheng2026-hymt3
title: "Hy-MT3: More Accurate, Robust and Practical Multilingual Translation Models in the Wild"
authors: ["Mao Zheng", "Zheng Li", "Fangxu Liu", "Tao Chen", "Bingxin Qu", "Bo Lv", "Mingrui Sun", "Hongyu Li", "et al."]
year: 2026
venue: arXiv (Tencent Hunyuan Technical Report)
arxiv: "2611.27673"
url: "https://arxiv.org/abs/2611.27673"
code_repo: "https://github.com/Tencent-Hunyuan/Hy-MT3"
weights_collection: "https://huggingface.co/collections/tencent/hy-mt3"
license: Apache-2.0
regime: "Decoder-only dense (1.8B, 7B) and sparse MoE (30B-A3B) non-thinking multilingual MT across 102 languages"
adopt_triggers:
  - "Benchmarking or distilling from an Apache-2.0 30B-A3B MoE teacher or 1.8B/7B dense comparator across 102 languages"
  - "Evaluating rubric-based MT error typing (TransRubric) or OCR/noisy-input & terminology/placeholder preservation"
fails_on:
  - "Knowledge-intensive long-form translation (HardMTBench: 88.93 vs 92.30 Qwen3.8-Max) and complex multi-constraint instructions (IFMTBench Complex: 79.74 vs 82.84)"
  - "Aggressive quantization on the smallest 1.8B model (FP8/Q4_K_M lose up to 3.25/2.55 pts on low-resource & IFMTBench)"
  - "Training-pipeline transparency: arXiv:2611.27673 omits architecture/training ablations (defers to Hy-MT1.5 / Hy-MT2)"
---

**Source:** *Hy-MT3: More Accurate, Robust and Practical Multilingual Translation Models in the Wild* — [PDF](https://arxiv.org/pdf/2611.27673) · [arXiv](https://arxiv.org/abs/2611.27673) · Local extract: [`extract/zheng2026-hymt3/html/2611.27673.md`](../extract/zheng2026-hymt3/html/2611.27673.md)

**Reader:** `4-neon` (2026-12-30). **Scope read:** full text (lines 1–1638, including Tables 1–9 and Appendix A). **Purpose:** map Hy-MT3's architecture family, capabilities, quantization behavior, evaluation rubric, and evidence ceiling to guide MT architecture/improvement work against our MADLAD-400 generalist.

## Layer 0 — Triage Card

- **Delta over prior (`Hy-MT2`):** Expands coverage from 38 to **102 languages** (`+64` lower-resource languages, including `el, ro, hu, bg, sr, hr, sk, cy, ca, si, lo, ...`) across the same 3-tier decoder-only family (**1.8B dense**, **7B dense**, **30B-A3B MoE**, Apache-2.0). Cuts WildMTBench error rates sharply vs. `Hy-MT2-30B-A3B`: omissions/additions **−74%** (`21.2% → 5.5%`), mistranslations **−43%** (`56.0% → 31.8%`), instruction-following errors **−40%** (`16.5% → 9.8%`), terminology errors **−37%** (`28.3% → 17.9%`). Releases **TransRubric** (rubric-based LLM judge beating WMT26 Metric Shared Task Task-2 submissions at `0.832` Avg Corr).
- **Evidence ceiling & failure boundary:**
  - Strongest claim: `Hy-MT3-30B-A3B` (<1 TFLOP/sample, non-thinking) beats all evaluated non-thinking flagships on overall General Translation (`88.50` TransRubric / `81.87` GEMBA vs. `Qwen3.8-Max` `88.02 / 81.08`), WildMTBench (`91.30` vs. `90.94`), and IFMTBench Total (`86.66` vs. `86.49`), and beats `Gemma4-31B` across the board (`88.50` vs. `75.87` General; `91.30` vs. `84.77` WildMTBench).
  - Where it loses: knowledge-intensive `HardMTBench` (`88.93` vs. `92.30` Qwen3.8-Max), multi-constraint `IFMTBench Complex` (`79.74` vs. `82.84`), and 1.8B quantization (`Q4_K_M` / `FP8` drop up to `2.55–3.25` pts on low-resource/IFMTBench).
  - **Major report omission:** `2611.27673` reports **no architectural equations, no training data mix, and no training-method ablations** — those live in `Hy-MT1.5` (`2512.24092`) and `Hy-MT2` (`2605.22064`) plus the released HF configs.
- **Adopt-when trigger:** Evaluating `Hy-MT3-1.8B` (phone/edge comparator vs. our 2.67B MADLAD W8A32), `Hy-MT3-7B` (single-GPU server), or `Hy-MT3-30B-A3B` (potential local Apache-2.0 MT teacher — note Tencent/Chinese-origin production-placement considerations if any), or adopting `TransRubric`-style error-typed rubric evaluation/reward shaping.

## Layer 1 — Operational Spec & Evidence Matrix

### Model Family & Quantization Behavior (`extract/zheng2026-hymt3/html/2611.27673.md:1058-1155`, Table 8)

| Variant | Architecture | Active Params | Q8 Δ vs BF16 | Q4_K_M Δ vs BF16 | FP8 Δ vs BF16 | IQ2 Δ vs BF16 |
|---|---|---:|---|---|---|---|
| `Hy-MT3-1.8B` | Dense decoder-only | 1.8B | `≤ 0.6` pts (`−1.60` IFMTB) | up to `−2.55` (Low-Res) | up to `−3.25` (IFMTB) | not reported |
| `Hy-MT3-7B` | Dense decoder-only | 7B | `≤ 0.6` pts all suites | `≤ 0.6` pts all suites | `≤ 0.6` pts all suites | up to `−1.95` pts |
| `Hy-MT3-30B-A3B` | Sparse MoE decoder-only | ~3B | `≤ 0.4` pts all suites | `≤ 0.4` pts all suites | `≤ 0.4` pts all suites | up to `−2.53` pts (still beats 7B BF16 on 6/7 suites) |

**Architectural lesson for our MADLAD / small-MT line:**
- **Capacity vs. active compute separation (30B-A3B MoE):** Holding active compute at ~3B while expanding total sparse capacity to 30B beats dense 7B by `+2.38` General / `+2.21` WildMTBench / `+5.02` HardMTBench and stays nearly lossless down to 4-bit (`Q4_K_M` within `0.4` pts) and even usable at `IQ2` (`~7.5–9 GB`), whereas a dense `1.8B` model is markedly more quantization-fragile (`−2.55` to `−3.25` pts on low-resource & constraints).
- **No-thinking specialist vs. general thinking LLM:** Dedicated MT specialization recovers thinking-mode quality at `<1 TFLOP/sample` (`>30×` less inference compute than general flagships; Fig. 3, `:537-539`).

### Benchmark Matrix (`2611.27673.md` Tables 2, 3, 4, 6, 7)

All scores 0–100 (higher is better; `TransRubric / GEMBA` where paired; non-thinking unless marked `(T)`):

| Model | FLORES-33 EN⇔XX | FLORES-LowRes EN⇔XX (64L) | WMT26 | General Avg | WildMTBench (5k) | HardMTBench | IFMTBench Total | VISTA-Bench (OCR→MT) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`Hy-MT3-30B-A3B`** | **94.82** / 91.37 | 92.74 / 87.15 | 85.63 / 81.07 | **88.50 / 81.87** | **91.30** | 88.93 / 89.80 | **86.66** | **45.73** |
| **`Hy-MT3-7B`** | 93.64 / 90.66 | 90.35 / 85.36 | 81.74 / 79.82 | 86.12 / 80.39 | 89.09 | 83.91 / 86.50 | 83.66 | — |
| **`Hy-MT3-1.8B`** | 88.18 / 86.58 | 77.40 / 74.14 | 70.62 / 70.39 | 75.05 / 71.66 | 84.45 | 76.44 / 81.77 | 68.34 | — |
| `Hy-MT2-30B-A3B` | 92.06 / 90.90 | 67.75 / 67.42 | 73.03 / 75.39 | 76.75 / 75.17 | 83.62 | 81.38 / 88.84 | 83.35 | — |
| `Gemma4-31B` | 93.23 / 90.93 | 85.82 / 81.64 | 79.98 / 77.72 | 75.87 / 75.66 | 84.77 | 84.74 / 88.31 | 79.81 | — |
| `Gemma4-26B-A4B` | 92.55 / 90.48 | 81.66 / 78.14 | 76.92 / 75.96 | 70.79 / 70.90 | 85.41 | 83.01 / 87.17 | 79.29 | 45.46 |
| `Gemma4-E4B` | 88.29 / 86.82 | 68.42 / 65.72 | 65.36 / 64.98 | 59.95 / 61.63 | 82.11 | 74.23 / 81.17 | 71.43 | — |
| `Gemma4-E2B` | 84.88 / 83.56 | 59.12 / 56.38 | 58.13 / 58.28 | 52.68 / 54.39 | 76.90 | 69.27 / 76.94 | 57.48 | — |
| `Qwen3.8-Max` | 94.56 / **92.12** | **92.99 / 88.89** | **86.88** / 81.28 | 88.02 / 81.08 | 90.94 | **92.30 / 91.71** | 86.49 | — |
| `GPT-6.1-Sol (T)` | — | — | — | — | 92.50 | 93.26 / 91.98 | 88.38 | 51.97 |

### TransRubric & Error-Typed Evaluation (`2611.27673.md:56-96`, Table 1, Fig. 2)

- **WMT26 Metrics Task 2 meta-eval (8 priority dirs, reference-free):** `TransRubric` (`Gemini 3.6 Flash`) achieves **`0.744` PDP / `0.920` SPA / `0.832` Avg Corr**, ahead of direct `Gemini-3.6-Flash` (`0.736 / 0.924 / 0.830`), `GPT-5.6-Sol` (`0.828`), `chrF` (`0.746`), `COMET22` (`0.736`), and `xCOMET-XXL` (`0.681`).
- **Consistency vs. human annotators (651 ZH⇔EN pairs, 10 annotators vs. 10 TransRubric runs):** mean per-item SD `3.31` (TransRubric) vs. `15.57` (humans); pairwise agreement with expert-revised gold `59.91%` (4th of 11 raters, beating human average `54.7%`).
- **Practical takeaway:** Rubric-decomposed error typing (`completeness`, `accuracy`, `terminology`, `instruction following`) exposed the exact failure profile of `Hy-MT2` (`56.0%` mistranslation, `21.2%` omission/addition) that holistic neural metrics masked, and directly drove the `−74%` omission / `−43%` mistranslation reductions in `Hy-MT3`.

### Skeptics' Notes & Confounds

1. **Judge alignment / self-evaluation risk:** Primary scores use `TransRubric` driven by `DeepSeek-V4.1-Flash` + `Qwen3.5-397B-A17B` (both Chinese-lab LLMs); GEMBA (`GPT-OSS-120B`) is reported alongside and generally preserves the ordering (`Hy-MT3-30B-A3B` leads non-thinking average `81.87` vs. `81.47` Kimi / `81.08` Qwen3.8-Max, though `Qwen3.8-Max` leads GEMBA on FLORES-33/LowRes and `Hy-MT3`'s `Mandarin⇔Minority` +5.8 GEMBA advantage boosts its unweighted 4-benchmark average). Always verify on our own `MetricX-24 hybrid-XL-v2p6` + `chrF++` + blinded judging.
2. **Unweighted 4-benchmark average favors Chinese-minority coverage:** `General Avg` weights `Mandarin⇔Minority` (10 dirs) equally with `FLORES-33` (1,056 dirs), `FLORES-LowRes` (256 dirs), and `WMT26` (20 dirs) — explaining why `Gemma4-31B` drops to `75.87` Avg despite `93.23` on FLORES-33 EN⇔XX.
3. **No training recipe disclosed in `2611.27673`:** Architecture details, pretraining/CPT data scale, distillation, and RL stages must be read from `zheng2025-hymt15` (`2512.24092`), `zheng2026-hymt2` (`2605.22064`), and the Hugging Face model configs.
4. **No encoder–decoder comparator:** `MADLAD-400` / `NLLB-200` are absent from the benchmark tables; our `AIP-2948` evaluation fills that exact gap.
5. **Leads worth fetching:** `zheng2026-hymt2` (`2605.22064`), `zheng2025-hymt15` (`2512.24092`), `li2026-index-translate` (`2609.40181`), `rei2025-towerplus` (`2506.17080`).
