# DoRA versus plain LoRA: when the decomposition pays

Grounded reading of seven fetched papers, listed with their reading notes
under [Sources](#sources). Search cutoff: 10 December 2026. Scope: forward
citations of the DoRA paper in OpenAlex and arXiv queries for independent
comparisons of DoRA with LoRA; Semantic Scholar was rate-limited. One
user project's own runs are included as in-house evidence and are marked
as such. See the [field map](../survey.md#adapter-variants-dora-against-tuned-lora).

## Verdict

DoRA's published advantage over LoRA does not survive a per-method
learning-rate sweep. Two independent studies that tune each method
separately find the two within about a point of each other, with the sign
varying by task. DoRA adds no hyperparameter and peaks at about the same
learning rate as LoRA. What it does add is training cost at large-model
scale and, in current PEFT, restrictions on unmerged serving. Plain LoRA
with a tuned learning rate is the sound default; DoRA is worth one run
only at low rank or when the learning rate cannot be swept.

## What DoRA is

[DoRA](https://arxiv.org/html/2402.09353v6) rewrites each adapted weight
as a per-column magnitude vector times a unit-norm direction matrix. The
direction is the frozen weight plus an ordinary low-rank update; the
magnitude vector is trained directly. After training the product merges
into the weight exactly as a LoRA delta does, so inference cost is
unchanged. The added parameters are one scalar per column, about 0.01%
more than LoRA at the same rank
([reading](../related-work/readings/liu2024-dora.md)).

The nearest alternatives it is confused with are rsLoRA and LoRA+, which
change only the scale or the learning rate of LoRA's two factors, and
initialization variants such as PiSSA and MiLoRA. All of them, DoRA
included, were introduced as gains over a LoRA baseline run at one
configuration.

## The original claim and its baseline

The DoRA authors report these gains over LoRA on the eight-task
commonsense-reasoning average: LLaMA-7B 74.7 to 78.4, LLaMA-13B 80.5 to
81.5, LLaMA2-7B 77.6 to 79.7 and LLaMA3-8B 80.8 to 85.2. Vision-language
gains are 0.7 to 1.9 points and MT-Bench gains 0.3 to 0.4.

The comparison favors DoRA in three ways
([reading](../related-work/readings/liu2024-dora.md)):

- LoRA's numbers were taken from an earlier paper or run with that
  paper's recipe, while DoRA kept the rank and had its learning rate
  adjusted. LoRA's learning rate is not stated.
- No seeds or variance are reported.
- The rank-robustness table has LoRA at 39.5 (rank 4) and 40.7 (rank 8)
  against DoRA's 61.9 and 77.9, with LoRA's HellaSwag at 11.8 and 17.6.
  Scores that low indicate LoRA failed to train at the fixed recipe, not
  that rank 4 lacks capacity.

DoRA's own settings are learning rates of 1e-4 to 3e-4 with alpha twice
the rank, dropout 0.05, batch 16 and three epochs. The paper names no
magnitude-specific setting.

## Independent comparisons with tuned baselines

**Lee et al., "Learning Rate Matters"**
([reading](../related-work/readings/lee2026-lr-matters.md)) sweeps
learning rate, batch size and rank for ten LoRA methods. Once learning
rate is tuned, all methods peak within 1 to 2%. DoRA minus LoRA at each
method's best setting, computed by our reader from the paper's tables:

| Model and task | Rank 8 | Rank 32 | Rank 128 |
|---|---|---|---|
| Qwen3-0.6B, math | +0.02 | | −0.15 |
| Llama-2-7B, math | +0.68 | +0.54 | +0.50 |
| Llama-2-7B, code | −2.30 | −0.25 | +0.75 |

Gemma-3-1B math is +0.50 and IFEval is −0.78. The Llama rows are single
seed. DoRA's one repeatable edge is at low rank: about one point at rank
8 on Gemma. The paper uses alpha equal to the rank and no dropout, which
differs from DoRA's published recipe.

**He et al., "A Unified Study of LoRA Variants"**
([reading](../related-work/readings/he2026-unified-lora.md)) reimplements
the variants at rank 8 with a per-method learning-rate sweep and one
seed. At each method's best rate LoRA and DoRA score 75.51 and 74.53 on
GSM8K, 48.17 and 47.18 on HumanEval, 79.66 and 79.24 on the GLUE average,
and 90.75 and 90.78 on the image-classification average. Both methods
peak at the same learning rate on every benchmark.

**Subedi et al.**
([reading](../related-work/readings/subedi2026-direction.md)) include
DoRA as a baseline for few-shot classification on BERT-base with 16 to
256 labelled examples, rank 8, three seeds and one shared learning rate.
Six-task means differ by at most 0.005, inside one standard deviation;
DoRA wins 10 of 30 settings. The small-data, small-model, low-rank regime
is where a benefit was most expected, and none appeared. The paper's
"direction" is the initial subspace of LoRA's input factor, not DoRA's
decomposition.

**FinLoRA** ([reading](../related-work/readings/wang2025-finlora.md))
fine-tunes Llama 3.1 8B in 8-bit on financial tasks at one learning rate,
1e-4, for every method. DoRA averages 69.53 against LoRA's 74.74. It
loses heavily on the large classification sets (NWGI 19.57 against 54.16)
and wins on small exam sets (CPA REG 90.10 against 80.20). With one
untuned learning rate and no seeds, this shows that DoRA is not a safe
drop-in at LoRA's settings; it does not show that tuned DoRA is worse.

## Does DoRA need an extra hyperparameter?

No, in the form the paper defines and PEFT implements. The magnitude
vector shares the optimizer's learning rate, and both independent sweeps
find DoRA's best rate in the same range as LoRA's.

Two sources say otherwise, and neither tested it. FinLoRA's authors
attribute DoRA's deficit to an under-trained magnitude vector and propose
giving it a separate, higher learning rate; that would be a new
hyperparameter. He et al. write in an appendix that DoRA needs rates 10
to 1,000 times LoRA's, but their own tables show DoRA at or above LoRA at
the lowest rates and peaking at the same one.

What the sweeps do show is a different failure shape. In Lee et al.'s
tables DoRA degrades less when the learning rate is too low (Qwen3-0.6B,
rank 128, 2e-6: 36.84 against 21.48) and in some cells collapses one step
earlier when it is too high (Llama-2-7B, rank 8, batch 16, 2e-3: 1.59
against 27.71). He et al. see the opposite at the high end on GLUE, where
a LoRA run collapsed and DoRA's did not. A method that tolerates a
too-low rate will look better in any paper that inherits one conservative
learning rate, which is how most LoRA variants were first evaluated.

## What LoRA itself needs tuned

The tuning burden sits with the shared settings, not with DoRA.

- **Learning rate** dominates. Lee et al. find it explains most of the
  reported gaps between variants.
- **Batch size** alone moves accuracy by more than ten points, and the
  best learning rate first rises and then falls as batch size grows
  ([reading](../related-work/readings/lee2026-batch-size.md)). The two Lee
  papers disagree on whether learning rate simply scales up with batch.
- **Rank couples to learning rate through alpha.** With the common
  initialization and a constant alpha-to-rank ratio, the best learning
  rate falls as the inverse square root of rank; other scalings make it
  rank-independent
  ([reading](../related-work/readings/chen2026-lr-scaling.md)). A rank
  sweep at one learning rate, as in DoRA's rank-robustness table, is
  therefore off-optimum for LoRA at most ranks. That paper tests plain
  LoRA only.

## Cost

Merged inference is free. Training cost depends on scale and
implementation: He et al. measure 9h19m and 52.8 GB for DoRA against
4h42m and 30.1 GB for LoRA on Llama-3.1-8B, with memory roughly equal
(21.7 against 20.9 GB) under activation checkpointing; FinLoRA measures
7% more time at the same scale and Subedi et al. 0.2% on BERT-base. The
DoRA paper compares its memory only with and without its own gradient
detach, never against LoRA.

## In-house evidence (machine-translation domain adaptation)

These are one project's runs, not a controlled comparison: DoRA's
learning rate was tried at one or two points per setting, and most runs
sit in a regime where every adapter loses to the unadapted model. Source:
`~/draft/research/conditioned-diversity/conditioned-diversity.md`.
Scores are MetricX-24, lower is better.

- **Qwen3.5-2B, English to Chinese, 1,000 dev items**
  (`:1130-1168`): DoRA at 5e-5 scores 1.8173 and at 2e-5 scores 1.7657,
  against base 1.6077 and the best rsLoRA run 1.6445 (5e-5). Plain LoRA
  at 5e-5 scores 1.8178, the same as DoRA. DoRA is no better than LoRA
  and worse than rsLoRA here.
- **Qwen3.5-4B, same task** (`:1271-1288`): DoRA alone 1.4527 and LoRA
  alone 1.4553, both slightly worse than base 1.4090. Averaging each
  adapter's token probabilities with the base model's gives 1.3170 for
  DoRA and 1.3075 for LoRA, both significantly better than base. The two
  adapters are interchangeable in that use.
- **Gemma-4 E2B, Chinese to English, 100 items** (`:820-826`): DoRA rank
  32 scores 3.131 and rsLoRA rank 64 scores 4.583, both on attention
  projections only and both far better than a pathological base. Rank and
  learning rate differ between the two, so this is not attributable to
  DoRA.
- **Operational limits found** (`:364-373`, `:1165`, `:1308-1311`): PEFT
  needed a local guard against a zero column norm before DoRA would
  train; PEFT rejects per-row adapter selection in a batch when any
  selected adapter uses DoRA, so unmerged DoRA cannot share a batch with
  other adapters or base rows; and the 4-bit and unsloth paths do not
  support it.

The project's own guidance to use about twice LoRA's learning rate for
DoRA (`~/draft/topics/runtime-entrypoints/lora-training.md:57-61`) is not
supported by the sweeps above, which place both optima in the same range.

## What is not established

- No fetched paper tests DoRA on machine translation or on customer-style
  domain adaptation. The in-house runs are the only evidence and are not
  tuned comparisons.
- A separate learning rate for the magnitude vector is proposed but
  unmeasured.
- Whether DoRA's low-rank edge of about one point holds across seeds at
  7B scale and above.
- Forgetting of the base model's general ability, which matters for an
  overlay on a general translation model, is not measured for DoRA
  against LoRA in any source here.

Leads not yet fetched: Zhang et al., *The Primacy of Magnitude in Low-Rank
Adaptation* (arXiv:2507.06558); Biderman et al., *LoRA Learns Less and
Forgets Less* (arXiv:2405.09673).

## Sources

| Key | Paper | Reading | Who ran the DoRA comparison |
|---|---|---|---|
| `liu2024-dora` | [DoRA](https://arxiv.org/html/2402.09353v6) | [note](../related-work/readings/liu2024-dora.md) | method authors |
| `lee2026-lr-matters` | [Learning Rate Matters](https://arxiv.org/html/2602.04998v2) | [note](../related-work/readings/lee2026-lr-matters.md) | independent, per-method sweep |
| `he2026-unified-lora` | [A Unified Study of LoRA Variants](https://arxiv.org/html/2601.22708v1) | [note](../related-work/readings/he2026-unified-lora.md) | independent, per-method sweep |
| `subedi2026-direction` | [arXiv:2611.23428](https://arxiv.org/html/2611.23428v1) | [note](../related-work/readings/subedi2026-direction.md) | independent, shared learning rate |
| `wang2025-finlora` | [FinLoRA](https://arxiv.org/html/2505.19819v1) | [note](../related-work/readings/wang2025-finlora.md) | independent, shared learning rate |
| `lee2026-batch-size` | [arXiv:2602.09492](https://arxiv.org/html/2602.09492v2) | [note](../related-work/readings/lee2026-batch-size.md) | no DoRA runs |
| `chen2026-lr-scaling` | [arXiv:2602.06204](https://arxiv.org/pdf/2602.06204v1) | [note](../related-work/readings/chen2026-lr-scaling.md) | no DoRA runs |
