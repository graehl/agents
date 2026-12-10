**Source:** *Learning Rate Matters: Vanilla LoRA May Suffice for LLM Fine-tuning* — [PDF](https://arxiv.org/pdf/2602.04998v2) · [arXiv](https://arxiv.org/abs/2602.04998v2)

## 2026-12-10 — opus (medium)

**Purpose:** decide when DoRA is actually better than plain LoRA for fine-tuning, how, and at what tuning cost; here, test whether DoRA's advantage survives an independent learning-rate × batch × rank sweep of both methods.

**Read:** extract/lee2026-lr-matters/html/2602.04998v2.md:7-60 (abstract, intro, related work), :103-224 (motivation, setup, results, Hessian, conclusion, limitations), :430-533 (appendix A, B.1), :620-628 (DoRA survey row), :1136-1149 (DoRA formula), :1317-1435 (setup, α appendix, full sweep tables), :1557-1590 (heuristics), plus the reference entries at :238-395.

### Claims and evidence

- **Headline.** Nine LoRA variants plus LoRA were swept over learning rate, batch, rank and training duration on Qwen3-0.6B, Gemma-3-1B and Llama-2-7B/13B. Once learning rate is tuned, every method peaks within 1–2% (:9). On Qwen3-0.6B math (r=128, B=64), all ten methods fall within 0.84% (:36, :41).
- **Survey of 64 LoRA-variant papers.** Fewer than 30% tune learning rate, 46 use a fixed learning rate, and only one tunes learning rate, batch and rank together (:34, :40). DoRA's row marks learning rate ✗, batch ✗, rank ✓ (:624-628). The "37.2% commonsense gain" credited to DoRA (:26) is its r=8 gap: 77.9 vs 40.7 in DoRA's own Table 15.
- **Protocol (:145-147, :1323-1337).**
  - Learning rate: log grid from 1e-6 to 1e-3 (extended to 2e-2 in places), 4 points per decade.
  - Batch: {16…512}. Rank: {4…256}.
  - α=r (scale 1) for every method. The authors argue that tuning learning rate subsumes α (:1371-1380). DoRA's own default is α=2r (:1376).
  - Fixed settings: cosine schedule, 3% warmup, no dropout, all linear layers, 1 epoch, PiSSA codebase, DoRA from the PEFT library (:1333-1341).
  - Three seeds, except Llama, which is a single run (:1349).
- **Peaks from the full tables, best over the batch sizes tried** (LoRA → DoRA, optimal learning rate in brackets):

  | Setting | LoRA | DoRA | DoRA − LoRA | Source |
  |---|---|---|---|---|
  | Qwen3-0.6B math, r=8 | 49.05 (6.3e-4, B16) | 49.07 (3.6e-4, B64) | +0.02 | :1390 |
  | Qwen3-0.6B math, r=128, B64 | 49.60 (2e-4) | 49.45 (1.1e-4) | −0.15 | :1394 |
  | Gemma-3-1B math, r=128 | 20.46±0.79 (6.3e-4, B64) | 20.96±0.57 (3.6e-4, B16) | +0.50 | :141, :1402 |
  | Llama-2-7B math, r=8 | 32.94 | 33.62 (2e-3, B128) | +0.68 | :1410 |
  | Llama-2-7B math, r=32 | 34.62 | 35.16 | +0.54 | :1414 |
  | Llama-2-7B math, r=128 | 35.91 (2e-4, B16) | 36.41 (2e-4, B16) | +0.50 | :1418 |
  | Llama-2-7B code, r=8 | 36.10 (6.3e-4) | 33.80 | −2.30 | :1424 |
  | Llama-2-7B code, r=32 | 37.65 | 37.40 | −0.25 | :1428 |
  | Llama-2-7B code, r=128 | 37.55 (1.1e-4) | 38.30 (2e-4) | +0.75 | :1432 |
  | Qwen3-0.6B IFEval (instruction following), r=128 | 28.20 (6.3e-5) | 27.42 (2e-4) | −0.78 | :508-515 |

- **Ranks on Gemma (figure, :191-193).** DoRA beats LoRA "specifically in low-rank regimes, peaking at 1.1% on math and 0.95% on code at r=8." On Llama-2-13B math, DoRA's largest gain is 0.53% at r=128 (:444).
- **Gaps across all methods.** Peak-to-peak spread over all five methods: Gemma math 0.52%, Llama-7B math 0.43% and code 1.75%, Llama-13B math 1.81% (:155).
- **DoRA's optimal learning rate.** It lies in "a similar range to LoRA, typically within the same order of magnitude" (:155). On Gemma commonsense, DoRA shares a "slightly higher or comparable" range with LoRA (:436).
- **Learning rate vs batch.** Learning rate matters more than batch, and the optimal learning rate rises with batch (:159). Larger rank lowers the optimal learning rate (:1573). More data lowers it slightly, 3.1× between 5k and 395k samples (:1577).
- **Hessian explanation.** Initialization variants have a larger top Hessian eigenvalue and so need a lower learning rate: PiSSA about 10× higher curvature and 10× lower learning rate. DoRA was excluded from the Hessian study because it shares LoRA's initialization (:203).

### What it means for DoRA vs LoRA

- **Q2: gap after tuning.**
  - Before tuning, DoRA's own paper reports +1 to +4.4 points, and +37 at r=8.
  - After an independent joint learning-rate × batch sweep, the gap shrinks to −2.3 to +0.75 points.
  - On math it is consistently small and positive (+0.02 to +0.68, about one seed standard deviation on Gemma).
  - On code and IFEval it is mixed or negative.
  - The paper's verdict is parity (:215).
- **Q3: learning rate.**
  - DoRA needs no extra hyperparameter. Its best learning rate sits within about 1–2 grid points of LoRA's, sometimes lower (Gemma math 3.6e-4 vs 6.3e-4) and sometimes higher (IFEval 2e-4 vs 6.3e-5).
  - Reusing LoRA's tuned learning rate for DoRA, or the reverse, therefore costs little, but a separate short sweep is still advised.
- **Sensitivity is mixed.**
  - DoRA is much more forgiving at too-low learning rates. Qwen r=128, learning rate 2e-6: DoRA 36.84 vs LoRA 21.48 (:1394). Qwen r=8, B128, 1.1e-5: 33.37 vs 22.30 (:1390).
  - At the high end it sometimes collapses earlier. Llama-7B math r=8, B16, 2e-3: DoRA 1.59 vs LoRA 27.71 (:1410). r=128, B16, 6.3e-4: DoRA 1.28 vs LoRA 27.41 (:1418). Gemma B128, 2e-3: 12.86±10.03 vs 16.95±2.70 (:141).
  - This low-learning-rate robustness is my inference from the tables; the paper does not discuss it.
- **Q4.**
  - Low rank: the only regime where DoRA shows a repeatable edge, about 1% at r=8 on Gemma (:193), with a mixed picture on Llama (+0.68 on math, −2.30 on code).
  - Small data: no DoRA-specific result. Fig. 9 says all methods track each other from 5k to 395k samples (:480-486).
  - Generation: code and IFEval show no DoRA advantage.
  - Machine translation: not tested.

### What the paper does not show

- Independent authors (NTU/Academia Sinica/IBM), not DoRA's.
- All results are decoder-only models of 0.6B–13B.
- Fixed settings that could matter for DoRA: α=r, no dropout, cosine schedule. DoRA's own recipe used α=2r, dropout 0.05 and linear decay (:1333).
- Only 1 epoch. Llama results are single-seed. No DoRA Hessian analysis.
- No wall-clock or memory cost comparison.
- The batch sweep covers only a few combinations, which the batch-size paper criticizes (lee2026-batch-size :427).
- No machine translation, multilingual or domain-shift tasks, and no forgetting measurement, though the authors note variants may differ on forgetting (:221).

### Leads

- [8] Biderman et al. 2024, *LoRA Learns Less and Forgets Less*, arXiv:2405.09673. Joint α × learning-rate sweeps; α=2r is optimal.
- [17] Schulman & Thinking Machines Lab 2025, *LoRA Without Regret* (blog).
- [18] Yan et al. 2025, *PLoRA: efficient LoRA hyperparameter tuning*, arXiv:2508.02932.
- [59] Hayou et al. 2024, *LoRA+*, arXiv:2402.12354.
- [60] Chen, Villar & Hayou 2026, *Learning rate scaling across LoRA ranks*, arXiv:2602.06204.
- [63] Kalajdzievski 2023, *rsLoRA*, arXiv:2312.03732.
- [73] Zhang et al. 2025, *The Primacy of Magnitude in Low-Rank Adaptation*, arXiv:2507.06558. Unifies learning rate, scaling factor and initialization; directly relevant to DoRA's magnitude term.
- [74] He et al. 2026, *A Unified Study of LoRA Variants*, arXiv:2601.22708. Finds tuned LoRA matches most variants.
- [75] Lee & Lee 2026, *Beware of the Batch Size*, arXiv:2602.09492.
- [83] Zhang et al. 2025, *LoRA-One*, arXiv:2502.01235. A claimed ≈2% gain that survives a learning-rate sweep (:221).
- [165] Qin et al. 2025, *BiDoRA* (TMLR).
