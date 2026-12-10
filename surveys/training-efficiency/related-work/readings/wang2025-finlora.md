**Source:** *FinLoRA: Benchmarking LoRA Methods for Fine-Tuning LLMs on Financial Datasets* — [PDF](https://arxiv.org/pdf/2505.19819v1) · [arXiv](https://arxiv.org/abs/2505.19819v1)

## 2026-12-10 — opus (medium)

**Purpose:** decide when DoRA is actually better than plain LoRA for fine-tuning, how, and at what tuning cost.

**Read:** `extract/wang2025-finlora/html/2505.19819v1.md:7-10` (abstract),
`:55-153` (datasets, metrics, methods, angles, setup, Angle I results),
`:164-1640` (Table 4, parsed rows), `:1643-1666` (cost), `:1667-1830` (forgetting,
federated, Angle III), `:1832-1860` (Angle IV, related work, conclusion), refs
`:1862-1916`. The extract does not contain the appendix (Appendix C with
per-task batch sizes is referenced at :134 but absent).

### Claims and evidence

- Setup: Llama 3.1 8B Instruct fine-tuned with LoRA (8-bit, r=8), QLoRA (4-bit, r=4),
  DoRA (8-bit, r=8), rsLoRA (8-bit, r=8); 9 adapters per method, one per merged task
  category; **single LR 1e-4 for all methods**, batch 2–8 by prompt length; greedy
  decoding; 4× A5000 (:134, :193-214). alpha:r is 8:1 or 4:1 (:1838). No seeds or
  repeated runs are mentioned.
- Overall average (accuracy, BERTScore F1×100): LoRA **74.74**, QLoRA 74.29, DoRA
  **69.53**, rsLoRA 73.82; base 37.05 (:1623-1638). (The text calls 74.74 vs 37.05 a
  "37.69% increase" (:140); it is a 37.69-point increase.)
- Per-dataset accuracy, LoRA vs DoRA (Table 4; first number of each fused
  accuracy/F1 cell):
  - DoRA much worse on the large general sentiment/classification sets: TFNS 88.02 vs
    59.09 (:365-436); NWGI 54.16 vs 19.57 (:437-508); NER 98.05 vs 71.59 (:509-580);
    Headline 84.66 vs 64.93 (:581-652); FPB 85.64 vs 81.93 (:217-288).
  - DoRA better on small certificate and some reporting/analysis sets: CFA L2 88.31 vs
    90.91 (:733-810); CPA REG 80.20 vs 90.10 (:889-966); FNXL 23.57 vs 33.50
    (:1041-1112); Formula Construction 77.61 vs 88.02 (:1329-1406); Formula
    Calculation 98.68 vs 98.92 (:1407-1484).
  - Roughly equal elsewhere: CFA L1 86.67 vs 87.78 (:655-732); CFA L3 70.51 vs 69.23
    (:811-888); FiQA SA 81.28 vs 78.72 (:289-364); FinanceBench BERTScore .511 vs .477
    (:1485-1542).
  - Training-set sizes: Headline 82.2k, NWGI 12.9k, NER 13.5k, TFNS 9.5k; CFA/CPA
    80–180 examples each (Table 2, :75-78).
- Authors' explanation: DoRA used the same LR for magnitude vector and direction
  matrix; differing gradient scales left the magnitude vector under-trained at the
  low LR; a separate, higher magnitude LR "may" help (:146-148). This is a
  hypothesis; no experiment with a separate magnitude LR is reported.
- Cost: LoRA 14.9 h, DoRA 15.9 h (+6.7%), rsLoRA 14.5 h, QLoRA 14.1 h on 4× A5000
  (:1647-1655, :1828). No DoRA memory figure (Table 3 lists LoRA configs only,
  :116-128).
- Forgetting: MMLU identical (0.229) for base and all adapters; GSM8K 0.011–0.016
  (:1712-1763), zero-shot no-CoT (:1838). These base scores are so low that the probe
  cannot detect forgetting.

### What it means for DoRA vs LoRA

1. Domain adaptation (finance), Llama 3.1 8B, r=8: DoRA loses 5.21 points overall
   (69.53 vs 74.74), with very large drops (up to −34.6 on NWGI) on the big
   classification sets and gains of 2.6–10.4 points on small exam and XBRL sets.
   Single runs, no seeds: noise cannot be assessed, though −20 to −35 point gaps
   are unlikely to be seed noise.
2. One shared LR (1e-4) for all methods; no sweep. So the ranking under tuning is
   unknown; the authors themselves attribute DoRA's loss to LR mismatch.
3. Authors suggest DoRA needs a separate (higher) magnitude-vector LR — an extra
   hyperparameter — but do not test it. Time overhead +6.7%.
4. Pattern in the numbers (my reading, not the authors'): DoRA underperforms on
   high-volume classification and helps on low-volume multiple-choice and
   structured-extraction tasks. Adapters were trained on merged categories, so
   per-dataset volume is confounded with task type.
5. Domain adaptation and small data: the CFA/CPA sets (80–180 training examples)
   are the only small-data evidence, and they favour DoRA or tie. No MT.

### What the paper does not show

- No LR, alpha or rank sweep; no seeds; no CIs. QLoRA differs from LoRA in both
  quantisation and rank (4-bit r=4 vs 8-bit r=8), so it is not a clean ablation.
- DoRA trained on an 8-bit quantised base; interaction of DoRA's column norm with
  8-bit weights is not discussed.
- Independent of DoRA's authors. Implementation details (library, DoRA settings) and
  Appendix C were not in the extract.

### Leads

- Kalajdzievski, "A rank stabilization scaling factor for fine-tuning with LoRA,"
  2023 (:1879).
- Liu et al., "DoRA: Weight-decomposed low-rank adaptation," ICML 2024 (:1884).
- Yang et al., "Low-rank adaptation for foundation models: a comprehensive review"
  (ref [46], :1909; title truncated in extract).
- No paper in its references directly compares DoRA and LoRA or studies LoRA LR
  sensitivity.
