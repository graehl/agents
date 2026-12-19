# Research evidence integrity

> Guidance and rationale for reproduction, evaluation scale, result sanity, data conditions, and significance claims.

Read this packet before accepting a newly ingested or materially transformed
dataset, presenting a newly wired experimental result, making a comparison or
significance claim, treating a completed run's score or stop/gate outcome as
decision evidence, or summarizing train/eval/gate conditions. `RESEARCH.md`
is the router and wins on conflict.

## Practice

Read Data goal-fit review for changed data semantics/distribution; Result-sanity
preview for a newly wired output path; Reproduce before comparing and Evaluation
scale and significance for comparisons; Read the failure before reporting it
for decision-bearing run outcomes; and Reporting eval conditions precisely for
train/eval/gate summaries. Read every matching section and follow its routes.

### Reproduce before comparing

Match the comparison to the claim. An internal choice can use the available
credible contenders. For a broad superiority claim, include the strongest
relevant variants (including task fine-tunes) under comparable data,
selection effort, scoring and budgets. If a material competitor cannot be
tested, identify the omission and narrow the claim. Keep published numbers
distinct from local reproductions. Check for leakage when the selection
metric or data also enter evaluation.

For measured comparisons state the scoring split and N, once where shared.
See `_RESEARCH/artifacts.md` § Result tables and document boundaries.

### Evaluation scale and significance

Choose coverage for the decision. A short prefix can expose a broken path
but may miss entire populations. Prefer dev for tuning. Preserve any
reserved confirmation set under its protocol. Repeated release scoring is
fine where permitted. If scores influence subsequent choices, disclose
that exposure, even on the only available split. An independent confirmation
then needs fresh evidence.

Select or ship under the actual objective and constraints. A measured lead
can inform that choice without establishing superiority. For inferential
claims, report effect size and uncertainty using a design appropriate to
the data and selection process. For example, resample paired independent
units (often speakers or documents) and recompute the metric per draw.
Keep predictions or sufficient statistics for reuse. More resamples cannot
compensate for too few independent units. Inconclusive evidence establishes
neither superiority nor equivalence.

### Data goal-fit review

At each decision boundary after a change that can alter a dataset's meaning,
labels, coverage, or distribution—and before committing substantial downstream
work—inspect a compact human-readable sample and ask whether the resulting data
could plausibly teach or evaluate the behavior required by the research goal.
Do this early enough to redirect corpus intake, extraction, labeling,
translation, augmentation, filtering, merging, or resampling, not only after
the final build.

Sample across the axes where defects could change acceptance. Cover common
cases, risky tails and relevant interactions. Report coverage and omissions.
Keep the first diagnostic sample small enough to inspect. Separate any
required exhaustive audit.

The compact table contains the strata, source/input, resulting example or
label, a rough English gloss for non-English content, and any observed concern.
Include informative failures, not only clean examples.

This review fires only when semantics or distribution may have changed. Skip
it after a demonstrably semantics-preserving step whose relevant invariants
have already been checked; determinism alone is not such proof. Treat the
sample as diagnostic evidence, not an acceptance oracle: imperfect
semi-supervised or unsupervised data is acceptable when a controlled,
non-leaky downstream comparison improves the incumbent. Otherwise fix pipeline
defects and consider additional corpus or resource intake, teacher supervision,
and filtering or reweighting before abandoning the direction. For row-wise
transforms, this complements rather than replaces the structural provenance
and alignment checks in `_RUNS/provenance.md`.

When a reference model's error rate screens a candidate source, a low error
rate can mean that model trained on the source rather than that the data is
easy or clean. Fail a source on gross mismatch against the same model's score
on a comparable public set; do not read a low score as quality evidence.

### Result-sanity preview

Before presenting a newly wired experiment, evaluator, scorer, decode, parser,
or extraction result as meaningful—even a pilot—preview the output contract:

- counts, empty/malformed output, and producer/consumer formats;
- one aligned example per new condition: input, expected target when present,
  produced output, and the exact scorer/downstream payload; and
- condition order plus row/item mapping for concatenations, joins, prompt sets,
  extractions, and multi-policy output.

Show examples when they explain a finding. Until the check
passes, numbers are provisional; fix the path and explicitly supersede
contaminated results. For no-reference outputs, use a kept-case property,
metric, or rubric plus metamorphic checks without leaking the oracle into the
generator (`topics/soft-checks.md`).


### Read the failure before reporting it

Before acting on a score or stop signal, check that it represents the
intended run. Existing validated receipts can establish routine checks.
Verify artifact identity and producer status against the run record,
and check coverage against the intended population. A successful scorer
can consume a truncated file. If attempts failed or were retried, check
for mixed, duplicated or missing outputs.

For failures, surprises or suspect coverage, diagnose before interpreting:

- Inspect raw inputs and outputs behind each material failure category.
  Follow repair counts and anomaly markers to the affected examples.
- Sweep the run log for anomaly markers — token/length-ceiling hits,
  truncation, retries, empty decodes, guard rejections, fallbacks — before
  summarizing; a hit routes to the post-run option audit in
  `_RESEARCH/judgment.md`.
- Reread the governing guidance: the frozen protocol and the artifact's full
  governing `PROGRAM.md` chain, respecting explicit self-rooted boundaries,
  for stated requirements the failing path may not implement (for example,
  sentence-segmenting data on intake).
- State the failure class in the readout: invocation error, harness/resource
  error, protocol defect (a design artifact such as an output ceiling or
  oversized chunk, or an unmet stated requirement), or genuine model-output
  failure. Only the last supports a claim about model quality. A protocol
  defect still fires a mechanical stop rule but caps what the stop proves,
  and does not by itself license respending past the frozen protocol.

Routine intermediate scores that decide nothing are exempt; the rule fires
when the number would change what happens next.

### Reporting eval conditions precisely

A run/eval/gate summary states, without branch shorthand:

- train corpus/split/N actually fit;
- epoch ceiling and checkpoint-selection/early-stop rule;
- selection corpus, exact split/N, and fixed versus derived status;
- decode/eval corpus, exact split/N, and overlap with selection;
- separate score/reference corpus when applicable;
- which protocol roles/conditions the score covers, when fewer than the
  protocol defines; and
- overlap among train, selection, and eval.

Training-split smokes are labeled correctness checks, not generalization.
Reuse saved hypotheses/per-example scores for small comparable pilots when
possible. For MT, also verify source/reference/hypothesis counts and inspect
aligned plain-text outputs.

When dev and test disagree, check exposure, sample variation and population
differences before attributing the reversal. For closure and suspected tool
limits see `_RESEARCH/judgment.md` §§ Research-line closure and Post-run
option audit.
