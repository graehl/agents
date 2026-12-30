---
key: zheng2026-hymt2
title: "Hy-MT2: A Family of Fast, Efficient and Powerful Multilingual Translation Models in the Wild"
authors: ["Mao Zheng", "Zheng Li", "Tao Chen", "Bo Lv", "Mingrui Sun", "Mingyang Song", "Jinlong Song", "Hong Huang", "Decheng Wu", "Hai Wang", "Yifan Song", "Yanfeng Chen", "Guanwei Zhang", "et al."]
year: 2026
venue: arXiv (Tencent Hunyuan Technical Report)
arxiv: "2605.22064"
url: "https://arxiv.org/abs/2605.22064"
code_repo: "https://github.com/Tencent-Hunyuan/Hy-MT2"
weights_collection: "https://huggingface.co/collections/tencent/hy-mt2"
license: Tencent-Hunyuan-Community (check HF card; Hy-MT3 later Apache-2.0)
regime: "Decoder-only dense (1.8B, 7B) and sparse MoE (30B-A3B) fast-thinking multilingual MT across 33 languages with Family-Centric Post-training (FCPT) and 1.25–8 bit quantization"
adopt_triggers:
  - "Designing a multi-stage multilingual MT post-training recipe: MT mid-training → language-family experts (RG-OPD + MQM GRPO) → reverse-KL Cross-family OPD back into one unified student"
  - "Building a Chimera multi-reference teacher for on-policy distillation without training a separate huge MT-only teacher"
  - "Extreme sub-4-bit MT quantization via confidence-weighted forward+backward KL QAT (2-bit SEQ or 1.25-bit Sherry 3:4 sparse ternary)"
fails_on:
  - "Coverage limited to 33 languages (later expanded to 102 in Hy-MT3) and Multi-IF late-turn general instruction following (66.66 turn 3 on 30B-A3B vs. 75.29 Gemma4-26B-A4B)"
  - "Extreme 2-bit QAT on 1.8B loses 10.37 pts on IFMTBench (69.36 → 58.99) and 3.41 pts on WildMTBench; 1.25-bit Sherry quality table is omitted from Table 5 (only size 440 MB and 1.5× A15 speedup are stated)"
  - "No ablation isolating RG-OPD vs. Family-specific GRPO vs. Cross-family OPD, nor language-family partition boundaries"
---

**Source:** *Hy-MT2: A Family of Fast, Efficient and Powerful Multilingual Translation Models in the Wild* — [PDF](https://arxiv.org/pdf/2605.22064) · [arXiv](https://arxiv.org/abs/2605.22064) · Local extract: [`extract/zheng2026-hymt2/zheng2026-hymt2.md`](../extract/zheng2026-hymt2/zheng2026-hymt2.md)

**Reader:** `4-neon` (2026-12-30). **Scope read:** full text (lines 1–482, including Tables 1–5 and Figures 1–5). **Purpose:** extract the full training, distillation, RL, and quantization methodology behind the Hy-MT2/Hy-MT3 1.8B/7B/30B-A3B family (which `Hy-MT3` `2611.27673` omits).

## Layer 0 — Triage Card

- **Delta over prior (`Hy-MT1.5`):** Introduces the **30B-A3B MoE** tier alongside **1.8B** and **7B** dense models, replaces flat all-language post-training with **Family-Centric Post-training (FCPT)** (per-family **RG-OPD** via a multi-reference **Chimera Teacher** + per-family **MQM GRPO** → unified **Cross-family OPD** with reverse KL + general instruction teacher), adds multilingual translation instruction following (terminology, style, delimiters, structured JSON/CSV, redaction), and adds **2-bit SEQ** and **1.25-bit Sherry** (`440 MB` for 1.8B, `1.5×` faster than 4-bit on Apple A15) via confidence-weighted forward+backward KL QAT. On FLORES-200 `XX⇔XX`, `Hy-MT2-7B` jumps from `80.98` (`Hy-MT1.5-7B`) to **`86.89`** XCOMET-XXL; `30B-A3B` reaches **`87.47`** (`98.6%` of `Gemini 3.1 Pro` thinking) and leads WMT25 GEMBA (`84.34`).
- **Evidence ceiling & failure boundary:**
  - Strongest claim: decomposing post-training by language family (reducing negative cross-family interference during OPD + RL) and merging back via reverse-KL Cross-family OPD lets a 3B-active MoE (`30B-A3B`) beat non-thinking flagships (`DeepSeek-V4-Pro`, `Kimi K2.6`, `Qwen3.5-397B-A17B`, `Gemma4-31B`) on FLORES-200, WMT25, DomainMTBench, WildMTBench, and IFMTBench.
  - Missing ablations: no stage-by-stage ablation (Mid-training vs. RG-OPD vs. GRPO vs. Cross-family OPD), no family-branch taxonomy or branch count, and no quality row for 1.25-bit Sherry in Table 5.
- **Adopt-when trigger:** Designing our next multilingual MT CPT / distillation / RL pipeline (especially the **family-specific expert → unified reverse-KL student** pattern, **Chimera multi-reference teacher** from existing ensemble candidates, **MQM 5-dim + length-penalty GRPO**, and **confidence-weighted FKL+RKL QAT** for sub-4-bit on-device deployment).

## Layer 1 — Operational Spec & Evidence Matrix

### Four-Stage Training & Quantization Pipeline (`extract/zheng2026-hymt2/zheng2026-hymt2.md` §2)

1. **MT-oriented Mid-training (§2.1):** Start from general Hy-series pretrained base; continue training on **~1T tokens** combining multilingual monolingual + parallel corpora across general, domain-specific, real-world business, and instruction-following translation data. Output: unified mid-trained base.
2. **Stage 1 of FCPT — Reference-Guided On-Policy Distillation (`RG-OPD`, §2.2.1):** Partition languages into family branches (e.g., Western European, East Asian, Middle Eastern RTL) to avoid cross-family gradient interference. On each branch, build a **Chimera Teacher** (built on `Hy3-Preview`) that conditions on multiple Hy-series candidate translations plus the original dataset label \(\mathcal{R}(x)\) — avoiding training a separate giant MT-specialized teacher — and optimize the student on its own rollouts with **forward KL**:
   \[
   \mathcal{L}_{\text{RG-OPD}} = D_{\text{KL}}\!\left(\pi_T(\cdot \mid x, \mathcal{R}(x)) \parallel \pi_\theta(\cdot \mid x)\right).
   \]
3. **Stage 2 of FCPT — Family-specific RL (`GRPO`, §2.2.2):** Initialize each branch from RG-OPD and optimize with GRPO using a two-tier reward:
   - *Rule-based pre-filter:* immediate reward `0` on severe repetition or mixed-language degeneration.
   - *LLM MQM judge (5 dimensions):* Terminology, Accuracy, Linguistic Conventions, Style, Instruction Following. Starts at `100`; fatal error (wrong language / unexecuted task) → `0`; major error `−10..−20`; minor error `−2..−5`; floored at `0`.
   - *Length penalty:*
     \[
     P_{\text{len}} = \min\!\left(0.5 \times \frac{|L_{gt} - L_y|}{L_{gt}},\; 0.5\right), \quad r(x, y) = \max\!\left(0,\; \frac{S_{\text{overall}}}{100} - P_{\text{len}}\right).
     \]
4. **Stage 3 of FCPT — Cross-family On-Policy Distillation (`Cross-family OPD`, §2.2.3):** Distill all family-specific RL experts (plus `Hy Instruct` on general instruction-following data) back into a single unified student initialized from the **MT-oriented Mid-trained model** using **reverse KL** (mode-seeking):
   \[
   \mathcal{L}_{\text{Cross-OPD}} = D_{\text{KL}}\!\left(\pi_\theta(\cdot \mid x) \parallel \pi_{T_{\tau(x)}}(\cdot \mid x)\right).
   \]
   Note the deliberate KL direction switch: **forward KL** in RG-OPD (mass-covering exploration before RL) vs. **reverse KL** in Cross-family OPD (mode-seeking consolidation of specialized RL experts into one student).
5. **Quantization (§2.3):**
   - `8-bit` / `4-bit`: calibration-based PTQ.
   - `2-bit` QAT: AngelSlim **Stretched Elastic Quantization (SEQ)** (`{-1.5, -0.5, +0.5, +1.5}`; ParetoQ, Liu et al. 2026).
   - `1.25-bit` QAT: **Sherry** (Huang et al. 2026, `2601.07892`) — ternary `{-1, 0, +1}` with **3:4 fine-grained sparsity** (exactly 1 zero + 3 signs per 4-weight block, packed into 5 bits = `1.25` bpw, SIMD-aligned; `440 MB` for 1.8B, `1.5×` speedup over 4-bit on Apple A15).
   - Sub-4-bit QAT loss: standard LM loss + **token-confidence-weighted forward + backward KL self-distillation** from the high-precision teacher (BitDistiller-inspired, Du et al. 2024).

### Key Quantitative Results (`2605.22064`, Tables 2–5)

| Model | FLORES `XX⇔XX` (XCOMET / Kiwi / GEMBA) | WMT25 (XCOMET / Kiwi / GEMBA) | DomainMT Avg (XCOMET / GEMBA) | WildMTBench (XCOMET / GEMBA) | IFMTBench Total |
|---|---|---|---|---|---:|
| `Hy-MT1.5-1.8B` | 78.40 / 71.82 / 75.12 | 53.08 / 61.95 / 63.58 | 93.52 / 88.82 | 87.41 / 80.84 | — |
| `Hy-MT2-1.8B` | 79.77 / 73.41 / 78.64 | 50.30 / 64.59 / 70.36 | 93.41 / 91.08 | 87.43 / 86.04 | 69.36 |
| `Hy-MT1.5-7B` | 80.98 / 73.36 / 78.30 | 61.59 / 68.85 / 75.91 | 94.82 / 92.04 | 90.21 / 87.13 | — |
| `Hy-MT2-7B` | 86.89 / 76.03 / 87.23 | **63.86 / 71.21** / 82.24 | 94.92 / 92.79 | **90.28** / 88.93 | 83.14 |
| **`Hy-MT2-30B-A3B`** | **87.47 / 76.34 / 88.79** | 62.89 / 71.08 / **84.34** | **95.04 / 93.73** | 89.87 / **89.25** | **84.69** |
| `Gemma4-31B` (non-T) | 86.84 / 76.16 / 88.67 | 52.49 / 65.66 / 75.75 | 93.65 / 93.34 | 86.35 / 86.55 | — |
| `Gemma4-26B-A4B` (non-T) | 85.60 / 76.58 / 87.97 | 49.62 / 64.22 / 74.36 | 93.39 / 93.01 | 86.26 / 86.69 | 79.22 |
| `Gemini 3.1 Pro` (T) | 88.74 / 77.60 / 90.97 | 57.58 / 69.06 / 82.23 | 94.50 / 94.64 | 86.62 / 88.96 | 89.08 |

**Quantization sensitivity (Table 5, avg scores):**
- `1.8B`: BF16→FP8 loses `0.58` FLORES `XX⇔XX` / `2.30` IFMTBench; BF16→Q4_K_M loses `2.02` FLORES `XX⇔XX` / `5.89` IFMTBench; BF16→2-bit QAT loses `2.90` FLORES `XX⇔XX` / `3.41` WildMTBench / `10.37` IFMTBench.
- `7B`: FP8 and Q4_K_M stay within `≤ 0.16` pts on FLORES/Domain/WildMTBench (`−8.03` on IFMTBench for Q4_K_M).
- `30B-A3B`: FP8 stays within `≤ 0.12` pts on FLORES `XX⇔XX` (`88.13 → 88.01`) and `−1.22` on IFMTBench.

### Skeptics' Notes & Confounds

1. **Missing 1.25-bit quality numbers:** The abstract and §2.3 highlight `440 MB` / `1.5×` A15 speedup for 1.25-bit Sherry on `Hy-MT2-1.8B`, but Table 5 stops at 2-bit (`1.25-bit` accuracy is omitted).
2. **Instruction-following degrades fastest under quantization:** Across both `1.8B` and `7B`, `Q4_K_M` barely moves FLORES/DomainMTBench (`−0.16` on 7B) yet drops `IFMTBench` by `5.89` (`1.8B`) to `8.03` (`7B`) points — critical warning when evaluating quantized models on terminology/style/formatting adherence!
3. **Why FCPT beats flat training is unproven in isolation:** The paper never compares FCPT against flat-multilingual RG-OPD + GRPO on the same compute budget; the hypothesized mechanism (reduced negative cross-family interference) is plausible and mirrors language-cluster adapters, but unablated here.
4. **Leads worth fetching:** `huang2026-sherry` (`2601.07892`, 1.25-bit 3:4 ternary quantization), `angelslim2026` (`2602.21233`), `du2024-bitdistiller` (confidence-weighted FKL+RKL QAT).
