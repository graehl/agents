**Source:** *Catalyzed Finetuning: Simulating Pretrained Models Improves Continual Learning for Post-Trained Models* — [PDF](https://arxiv.org/pdf/2612.34081) · [arXiv](https://arxiv.org/abs/2612.34081)

2026-12-23 · 6.3-Astra · Grounded read of v1 including appendices and
plots, checked against the authors' [code](https://github.com/ChenWu98/catalyzed-finetuning/tree/1d25482fd06889c0a222de9ca53cc9fc4443d256)
and [scores](https://github.com/ChenWu98/catalyzed-finetuning/blob/1d25482fd06889c0a222de9ca53cc9fc4443d256/results/main.csv).
[OpenAlex](https://openalex.org/W7253998419) listed zero citations. A title
and ID search for replication or limitations found no independent test.

## When to try it

`single-source`. With fixed demonstrations and only post-trained weights,
learn a task vector on a copy exposed to general text. This changes the
donor in base grafting. On Qwen3 1.7B and 4B thinking models the best
eligible update beats replay, KL, merging and base grafting in four
separate adaptations. Eligibility means matching one observed AIME score.
The welfare result depends on a single qualifying setting. Budget for a
donor sweep and reserve fresh evaluation data.

## Recipe

[Extract](../extract/wu2026-catalyzed/html/2612.34081.md) lines 77–113,
165–169, 348–370. P, D and F are identically indexed complete weight
tensors. P stays frozen. Use P's configuration at deployment. For 4B
base grafting the base and recipient have different RoPE bases.

```text
D = copy(P)
stream = concatenate(raw_documents, separator=end_of_text)
# FineWeb-Edu sample-10BT or DCLM-Baseline in published order
for batch in first_2288_batches(stream, sequences=32, length=4096):
    update_all(D, next_token_loss(batch), warmup_then_constant(45, donor_lr))
F = copy(D)
reset_optimizer()
for batch in task_batches:
    update_all(F, task_loss(batch), warmup_then_cosine(task_lr))
# final checkpoint only
for scale in [0.25, 0.5, 0.75, 1]:
    delta = fp32(F) - fp32(D)
    evaluate(bf16(fp32(P) + scale * delta))
    # sequential control substitutes P for D in the subtraction
    # direct SFT uses D = P before task training
    # grafting uses D = released base before task training
```

AdamW throughout, betas 0.9/0.95, decay 0.01, clip 1. Task rates
1e-5 and 3e-5, plus 5e-5 except proofs. Five epochs, 10% warmup,
batch 32 (science 16). Welfare uses one epoch, 4% warmup and raw
documents. Proof and science supervise responses including thinking.

## Reconstructing Fig. 1

For each task filter CSV rows by aime_score at least that task's reference,
then maximize task_score. All scores below are percentages. The last
column counts eligible DCLM and FineWeb-Edu rows together. Every winner
here uses FineWeb-Edu. IDs identify the winning rows.

| Task | Reference task | Best baseline | Winner | AIME reference → winner | ID | Donor LR / task LR / scale | Eligible |
|---|---:|---|---:|---|---:|---|---:|
| Proof | 16.03 | replay ≈25.9 | 31.83 | 75.42 → 77.92 | 30 | 1e-7 / 3e-5 / 0.75 | 10/16 |
| Welfare | 69.78 | replay ≈73.2 | 82.64 | 71.67 → 72.92 | 70 | 1e-3 / 1e-5 / 0.25 | 1/24 |
| Hard math | 1.30 | graft 5.12 | 7.04 | 34.79 → 41.25 | 127 | 5e-5 / 5e-5 / 0.5 | 12/24 |
| Science | 83.00 | graft 87.75 | 89.75 | 33.33 → 34.58 | 176 | 5e-5 / 5e-5 / 0.5 | 10/24 |

Replay and KL are absent from the CSV. Estimates use Fig. 3 (lines
173–181). Replay adds 4/8/16 correct self-generated OpenR1 math
solutions per batch. Forward KL uses 16, weights 0.1 or 1, over the
whole vocabulary on response prefixes. Both retain task steps and the
merge sweep (350, 366). Compute differs. Fig. 1 divides each gain over
the reference by the best eligible gain for that task when normalizing
the bars (51). The reported multiplier compares gains over reference.

- Lines 144–152, 340–346, 380–394. 4B Thinking-2507 learns from 1,682
  FineProofs traces or 39,989 welfare documents. GPT-6.1 Sol judges
  three attempts each on 60 IMO-ProofBench problems (grade divided by
  seven) or 200 scenarios (six binary criteria). Unclosed thinking earns
  zero for welfare. 1.7B learns from 1,533 AoPS traces on problems missed
  16/16 or 9,000 science traces. Test accuracy covers 111 held-out hard
  problems or 200 reviewed multiple-choice questions. Attempts are averaged.
- AIME 2025 has 30 problems. The text says eight attempts, as does
  [evaluation code](https://github.com/ChenWu98/catalyzed-finetuning/blob/1d25482fd06889c0a222de9ca53cc9fc4443d256/scripts/evaluate.py).
  Hard-math CSV rows mix eight and sixteen, with sixteen for both metrics
  in IDs 103, 127 and 130. Even the two 4B reference scores differ.
  No separate confirmation of sweep winners or uncertainty on their
  differences is reported. ID 71 changes only ID 70's scale to 0.5 and
  scores 14.39 welfare, 49.58 AIME.

## What survives the controls

- Fig. 5 (217–227, 368). Identical training, different subtraction.
  Sequential merging tops out near 27.6 on proofs at the AIME floor
  and collapses on welfare. Donor rates were chosen for transfer.
  An independently tuned sequential recipe could narrow the gap.
- Fig. 4 (183–215, 374–376). Per-tensor norm-matched noise reaches
  about 29.4 on proofs versus DCLM's 31.35. Ascent on math traces
  fares worse. MusicPile is competitive on proofs and Tülu 3 on science.
  General text wins across both. No direct measurement identifies
  restoration of a broad task prior as the mediator.
- Figs. 6–7 (239–261, 370, 396–404). Higher donor rates generally
  lower sensitivity to Gaussian perturbations on 71 math traces. Flatter
  donors help welfare and hurt proofs by frontier area. The rate grids
  in Fig. 6 overlap only at 5e-5. Fig. 7 covers more shared rates and
  bootstraps sharpness alone. Test a common donor grid with separate
  selection and confirmation before treating this as a tuning rule.
