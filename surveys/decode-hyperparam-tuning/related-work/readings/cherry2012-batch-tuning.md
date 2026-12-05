**Source:** *Batch Tuning Strategies for Statistical Machine Translation* — [PDF](https://aclanthology.org/N12-1047.pdf)

## 2026-12-05 — 4-neon

**Purpose:** Identify the empirically surviving winners among linear-model decode-weight tuners and quantify MERT instability vs margin/risk alternatives.
**Read:** Full text (`extract/cherry2012-batch-tuning/cherry2012-batch-tuning.md:1-385`).

### Claims and evidence
- Head-to-head comparison of 8 tuners (`kb-mert`, `lb-mert`, online `mira`, `kb-mira`, `lb-mira`, `pro`, `mr`, `svm`) across 3 language pairs (Fr-En, En-Fr, Zh-En), 3 feature sizes (Small=7, Medium=18, Big=1.4k–1.8k), and **5 subsampled dev sets (90% draws, §4.3)** to measure stability (`cherry2012-batch-tuning.md:198-274`).
- **Small features (7):** All tuners tie within ~0.1–0.2 BLEU on test (`kb-mert` 39.94 vs `kb-mira` 39.97 vs `mr` 39.88 on Fr-En; `kb-mert` 29.65 vs `mr` 29.55 on Zh-En; Tables 4–6).
- **Medium (18) & Big (1.5k):** `kb-mert` degrades and becomes unstable (Zh-En Medium SD = **0.42** vs `kb-mira` 0.12, `mr` 0.12, `lb-mira` 0.06; test `31.58` vs `lb-mira 32.77`, `kb-mira 32.50`, `mr 32.52`).
- **Surviving winners:**
  1. **Batch MIRA (`lb-mira` / `kb-mira`, Alg. 1):** Best overall; **hope-fear reranking** (`argmax w·h + BLEU` vs `argmax w·h - BLEU`) over accumulated k-best/lattice pools with step cap \(C = 0.01\) and weight averaging beats online MIRA and scales cleanly inside MERT's parallel batch-decode outer loop (`cherry2012-batch-tuning.md:122-166, 328`).
  2. **Minimum Risk (`mr`, §2.4):** Smooth Boltzmann expected sentence loss + L2 regularization via SGD; consistently within `0.2` BLEU of `lb-mira` without needing any oracle selection, and §5.1 Fig. 1 shows its explicit L2 penalty \(\lambda\) controls intentional-overfit feature sets much more smoothly than MIRA's step cap \(C\) (`cherry2012-batch-tuning.md:330-338`).
- **Negative result on `pro`:** Primary sampler failed to transfer cleanly across language pairs; lagged Batch MIRA and MR (`cherry2012-batch-tuning.md:207`, Tables 4–6).
