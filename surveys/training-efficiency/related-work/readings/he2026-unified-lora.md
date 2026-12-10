**Source:** *A Unified Study of LoRA Variants: Taxonomy, Review, Codebase, and Empirical Evaluation* — [PDF](https://arxiv.org/pdf/2601.22708v1) · [arXiv](https://arxiv.org/abs/2601.22708v1)

## 2026-12-10 — opus (medium)

**Purpose:** decide when DoRA is actually better than plain LoRA for fine-tuning, how, and at what tuning cost.

**Read:** `extract/he2026-unified-lora/html/2601.22708v1.md:14-17` (abstract),
`:636-648` (DoRA review), `:1355-1401` (empirical setup, overhead, sensitivity,
NLG sweep, conclusion), `:1568-1577` (related evaluations), `:1620-1760`
(appendix C: overhead table, GLUE/IC sweep text, variant hyperparameters,
high-rank sweep), and the DoRA/LoRA/RsLoRA/LoRA+/PiSSA rows of Tables III–XXII
(`:1723-2034`, `:2040-3831`, `:3909-6093`, `:6159-6605`), parsed from the HTML
tables. Section II review text was skipped except the DoRA entry.

### Claims and evidence

- Setup: 20 variants in one codebase; RoBERTa-Base on GLUE (NLU), Llama-3.1-8B-Base
  on MetaMathQA→GSM8K and CodeFeedback→HumanEval (NLG, 100k training samples
  each), CLIP-ViT-B/16 on seven image datasets (IC) (:1357-1359, :1385-1387).
  Every method uses r=8, alpha=16, no dropout, AdamW, cosine schedule, **one fixed
  seed** (:1361). Only the learning rate is swept per method: 8 LRs 1e-6..1e-3 for
  NLG (:1387), 7 LRs 1e-6..5e-3 for GLUE (:1658), 10 LRs 1e-6..5e-3 for IC (:1682).
  HumanEval is averaged over eight evaluation runs (:1387).
- LR is the dominant hyperparameter; optima are "narrow and non-overlapping" across
  methods; batch size 16–64 and dropout matter little (:1355, :1373, :1377, :1381).
- Headline: with per-method LR tuning, vanilla LoRA "consistently matches or
  surpasses" most variants (:16, :1395-1397); fixed-config comparisons in prior work
  likely underestimate LoRA (:1397).
- **DoRA vs LoRA, best LR per method (single seed, r=8):**

  | Task (model) | LoRA best | DoRA best | Source |
  |---|---|---|---|
  | GSM8K (Llama-3.1-8B) | 75.51 @5e-4 | 74.53 @5e-4 | :6173-6182, :6257-6266 |
  | HumanEval (Llama-3.1-8B) | 48.17 @5e-4 | 47.18 @5e-4 | :6398-6407, :6482-6491 |
  | GLUE avg (RoBERTa-Base) | 79.66 @1e-4 | 79.24 @1e-4 | :2857-2868, :2957-2968 |
  | IC avg, 7 sets (CLIP-ViT-B/16) | 90.75 @5e-4 | 90.78 @5e-4 | :5273-5282, :5357-5366 |

  For comparison at best LR: RsLoRA 74.68 GSM8K @2e-4 (:6267-6276), LoRA+ 75.59 @1e-4
  (:6277-6286), PiSSA 72.86 @1e-4 (:6309-6318); GLUE RsLoRA 79.29 @5e-5 (:2702-2713),
  PiSSA 78.24 @5e-5 (:2752-2763), LoRA+ 78.39 @1e-5 (:2447-2458).
- DoRA tracks LoRA closely at **every** LR, not just the best. GSM8K at 1e-6: 54.69 vs
  52.84; 1e-5: 64.67 vs 64.37; 2e-4: 74.15 vs 72.86 (:6173-6182, :6257-6266). GLUE
  1e-5: 69.84 vs 69.76 (:2323-2334, :2423-2434). IC 1e-5: 75.61 vs 75.11
  (:4148-4157, :4232-4241).
- DoRA is somewhat more robust at the high-LR edge on GLUE: at 5e-4, 78.15 vs 68.65,
  where LoRA's QQP collapsed to 0.00 (:3124-3135, :3224-3235); at 1e-3, 48.22 vs 43.60
  (:3391-3402, :3491-3502). Single seed, so one divergence drives this.
- Text claim (appendix C2): weight decomposition in DoRA "significantly impede[s]
  convergence at small learning rates" and such methods "require learning rates
  about 10 to 1000 times larger than those used by LoRA" (:1676). **The paper's own
  DoRA rows do not support this for DoRA** (rows above: DoRA ≥ LoRA at 1e-6 and 1e-5
  on GSM8K, GLUE and IC, and same optimum LR). The claim appears to fit HiRA,
  DeLoRA and AdaLoRA (e.g. DeLoRA GSM8K 30.86 @1e-6, :6287-6296) and to have been
  over-generalised to DoRA.
- No extra DoRA hyperparameter in their setup (:1713).
- Overhead (Llama-3.1-8B, one H200, BF16, seq 1024, batch 1, no checkpointing):
  LoRA 4h42m / 30,067 MB; DoRA 9h19m / 52,847 MB (+75% memory, ~2x time), from
  materialising the low-rank product in the forward pass. With activation
  checkpointing: LoRA 6h22m / 20,873 MB, DoRA 12h17m / 21,729 MB (:1365, :1628,
  :1632-1637). Trainable params 20.97M vs 22.35M (:1635-1636).
- High rank (r=128) was tested only for LoRA, LoRA-GA, RsLoRA, MELoRA, LoRAMoE, not
  DoRA (:1719). LoRA alpha=256 reaches 76.57 GSM8K @1e-4; alpha=16 reaches 76.12 only
  at 5e-4, i.e. LR compensates for small alpha (:1721, :1785-1834).

### What it means for DoRA vs LoRA

1. Under per-method LR sweeps, DoRA is never meaningfully better than LoRA: −0.98
   GSM8K, −0.99 HumanEval, −0.42 GLUE, +0.03 IC at each method's best LR. No seeds or
   CIs, so these sub-1-point gaps cannot be called significant either way.
2. Protocol: shared r, alpha, batch, schedule; per-method LR sweep only. Ranking does
   not flip with tuning for DoRA because DoRA and LoRA share the same optimum LR
   (5e-4 NLG, 1e-4 GLUE, 5e-4 IC). Sensitivity: both drop ~20 GSM8K points from
   best to 1e-6; DoRA is slightly flatter toward high LR on GLUE.
3. No extra hyperparameter and no different LR range in the data (contrary to the
   :1676 prose). Cost: ~2x wall time and +75% peak memory without checkpointing.
4. No regime found in which the decomposition helps; mild benefit only at
   suboptimal small LRs (≤ +1.9 GSM8K at 1e-6) and robustness at too-large LR.
5. No small-data, domain-adaptation or MT experiments; data-volume ablation was
   100k–395k samples (:1373) and DoRA is not named there.

### What the paper does not show

- Single seed throughout (:1361); no confidence intervals.
- Rank fixed at 8 for DoRA; alpha not swept for DoRA; DoRA's magnitude vector gets
  the same LR as the adapters (no separate magnitude LR tested).
- Independent of DoRA's authors (LoRAFactory reimplementation, :1306-1316); no
  parity check against the official DoRA/PEFT implementation is reported.
- Reports best test score over 10 GLUE epochs (:1658), which is test-set selection.
- Data-quality flags: text says LoRA reached 75.51 "at 1e-4" (:1393) but Table XXI
  places 75.51 at 5e-4 and 73.16 at 1e-4 (:6173-6182). The IC AVG column at 1e-6
  (LoRA 54.22) does not equal the mean of its seven per-task values (my arithmetic
  ≈60.4) (:3923-3932); treat IC averages with caution.

### Leads

- Biderman et al., "LoRA learns less and forgets less," arXiv:2405.09673 (:1503).
- Schulman / Thinking Machines Lab, "LoRA without regret," 2025 blog (:1509).
- Kalajdzievski, "A rank stabilization scaling factor for fine-tuning with LoRA,"
  arXiv:2312.03732 (:1469).
- Liu et al., "DoRA: Weight-decomposed low-rank adaptation," ICML 2024 (:1471).
- Zhang and Pilanci, "Riemannian preconditioned LoRA," arXiv:2402.02347 (:1470).
- Shuttleworth et al., "LoRA vs full fine-tuning: an illusion of equivalence,"
  arXiv:2410.21228 (:1504).
