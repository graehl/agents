**Source:** *When Does Subspace Direction Matter for LoRA? Regime Analysis of the Magnitude Principle in Few-Shot Adaptation* — [PDF](https://arxiv.org/pdf/2611.23428v1) · [arXiv](https://arxiv.org/abs/2611.23428v1)

## 2026-12-10 — opus (medium)

**Purpose:** decide when DoRA is actually better than plain LoRA for fine-tuning, how, and at what tuning cost.

**Read:** `extract/subedi2026-direction/html/2611.23428v1.md:8-11` (abstract),
`:26-35` (related work), `:332-604` (setup, main tables, sensitivity, regime map),
`:680-684` (structural/optimization variants), `:1134-1208` (experimental details,
baseline fidelity, LR allocation), `:1389-1540` (per-task BERT tables, aggregate
ranks), `:2158-2215` (LR sweep), `:2425-2450` (compute cost), refs `:634-656`.
Theory sections B.x and most of appendix F were skipped.

**Terminology warning:** this paper's "direction" is the *initial input subspace* of
LoRA's A factor (PCA/SVD initialisers), not DoRA's per-column magnitude/direction
reparameterisation. DoRA is only one of 12 baselines here.

### Claims and evidence

- Main claim: initial-subspace direction matters when labelled data are scarce
  relative to representation dimension (large d/N) and the activation subspace is
  aligned with the task; gains shrink as N grows (:10, :599-603).
- BERT-base protocol: 6 tasks × N ∈ {16,32,64,128,256}, 3 seeds, r=8, q/v adapters,
  AdamW, 15 epochs, batch 16, **one shared base LR anchor η_A = 2e-4**, alpha=16
  unless a baseline specifies otherwise (:338-342, :1191). Best eval score over 15
  epochs reported for every method (:1191). DoRA "uses its magnitude-direction
  parameterization" with no further settings given (:1150).
- **DoRA vs LoRA, BERT-base, mean over six tasks (:369-386):**

  | N | 16 | 32 | 64 | 128 | 256 | avg rank | > LoRA |
  |---|---|---|---|---|---|---|---|
  | LoRA | .402 | .428 | .488 | .566 | .618 | 5.23 | – |
  | DoRA | .404 | .423 | .486 | .561 | .614 | 5.83 | 10/30 |

  Per task, DoRA–LoRA gaps are almost all within one seed std (3 seeds), e.g. SST-2
  N=64 .647±.018 vs .652±.014 (:1397-1398); CoLA N=64 .171±.042 vs .163±.046
  (:1415-1416); MNLI N=256 .392±.012 vs .392±.011 (:1433-1434). Largest DoRA deficit:
  AG News N=32 .446±.041 vs .466±.050 and N=64 .619±.016 vs .640±.033 (:1487-1488),
  still inside one std.
- Other baselines under the same shared anchor: LoRA+ .459/.481/.438/.425/.415, rank
  8.43, collapsing to constant predictions at N ≥ 128 (:423-431, :2010); PiSSA
  .383/.395/.426/.499/.581, rank 9.87 (:396-404). The proposed PivotLoRA
  .451/.500/.575/.606/.641, rank 1.83, beats LoRA in 29/30 (:477-485).
- LR sweep at N=64 over η_A ∈ {5e-5, 2e-4, 8e-4} (plus η_B/η_A ∈ {4,8,16,32} for LoRA+)
  on AG News, SST-2, CoLA: LoRA .522 at anchor → .622 best; LoRA+ .326 → .636;
  PiSSA .420 → .606 (:2166-2194). **DoRA is not in the sweep.** Tuning raises LoRA by
  0.10 and LoRA+ by 0.31, so the shared anchor is far from LoRA's optimum here.
- Compute (BERT-base, SST-2 N=64, one T4, 2 seeds): LoRA 69.4 s / 1,266 MB; DoRA
  69.5 s / 1,399 MB (+0.2% time, ~+10% memory) (:2437-2441).
- Decoder classification (Llama-2-7B, Llama-3.1-8B), GPT-2 summarisation and GSM8K /
  StrategyQA reasoning do not include DoRA (:499-534, :340, :345).
- Cited prior result: Lee et al. (2026) find vanilla LoRA matches many variants once
  each method's LR is tuned (:34, :684).

### What it means for DoRA vs LoRA

1. Few-shot BERT-base classification, r=8, shared LR: DoRA is indistinguishable from
   LoRA (means within ±.02, inside 3-seed std) and slightly worse on aggregate rank
   (5.83 vs 5.23; beats LoRA in only 10/30 settings).
2. Hyperparameters: one shared LR anchor for all methods in the main table; DoRA was
   not swept, so the paper cannot say whether DoRA's ranking changes under tuning.
   For LoRA itself, tuning the anchor moved the N=64 3-task mean from .522 to .622,
   showing the shared anchor is not LoRA-optimal either.
3. No DoRA-specific hyperparameter or LR range is reported. Overhead on a 110M model
   is negligible in time (+0.2%) and ~+10% peak memory.
4. DoRA's decomposition gave no benefit in the few-shot, small-model, low-rank regime
   (N = 16–256, BERT-base, r=8), which is where one might expect a reparameterisation
   to matter. The paper's "direction matters" finding concerns initialisation
   subspace, not DoRA.
5. Small data: covered (N ≤ 256) for classification only. No MT or domain-adaptation
   experiments; generation tasks (summarisation, reasoning) exclude DoRA.

### What the paper does not show

- No DoRA LR sweep, no DoRA on decoders or generation tasks, no DoRA at other ranks.
- Independent of DoRA's authors; authors of the competing PivotLoRA method, so
  baselines are not their focus. Classification implementation rescales every
  supplied A initialisation by sqrt(5/d) (:1154); whether that touches DoRA is not
  stated.
- Best-of-15-epochs selection on the evaluation split (:1191).

### Leads

- Lee, Ko, Chen, Yeh, "Learning rate matters: vanilla LoRA may suffice for LLM
  fine-tuning," NeurIPS, arXiv:2602.04998 (:634) — re-evaluates LoRA and nine variants
  over LR, batch size, rank and duration (:684).
- Zhang et al., "The primacy of magnitude in low-rank adaptation," NeurIPS 38,
  arXiv:2507.06558 (:656).
- Hayou et al., LoRA+ (2024) (:682); Paischer et al., EVA, NeurIPS 38 (:639).
