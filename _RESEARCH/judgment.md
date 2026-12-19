# Research judgment and experimental diagnosis

> Guidance and rationale for hypothesis communication, ambitious probes, strong cheap baselines, causal attribution, tie diagnosis, and closure tests.

Read this packet before selecting or ordering ML training/evaluation
experiments, judging an elaborate arm without a tuned cheap
baseline, attributing a surprising change after multiple differences, promoting
changes during hill-climbing, reading
a tie on a revision built for stated reasons, or parking a substantial weak
or surprising experiment line. `RESEARCH.md` is the router and wins on
conflict.

## Practice

Research communication stance applies throughout this packet's work. Read the
named experiment-order, baseline, attribution, promotion, tie, closure, or option-audit section for that
decision; Tie diagnostics supplements Reading a tie on a motivated revision.

### Research communication stance

When the user states an unrun hypothesis baldly, record it as a hypothesis
(“we expect X”); do not waste a reply restating that it needs testing. Push back
promptly when evidence makes it probably wrong.

Truth outranks momentum: null results, falsification, and “does not work” are
successful outcomes. Use positive affect only when evidence supports it.
Prefer ambitious probes that resolve live uncertainty or distinguish competing
hypotheses over redundant confirmation of well-established expectations.


### Experiment order for model development

Optimize useful model quality and time to the next informative result together,
including the engineering of training and evaluation code. Before choosing the
next run, identify the upstream bottleneck and the cheapest credible measure
that can choose the next improvement. Prefer improving data, supervision,
objective and training recipe with a fixed inexpensive development evaluation
before repeatedly paying for beam search, LM fusion, ensembles or other late
inference options. When an inference gain is plausibly additive, that is a
reason to defer its repeated cost, not proof of additivity or a reason to skip
its eventual matched test on the improved model.

Use a representative small development set, cheap decode, or a validated proxy
to screen training changes; periodically check that its ranking transfers to
the task metric and required slices. Loss alone is not a quality verdict, and
a proxy never overrides a program's selection or stopping contract. Reserve
expensive end-to-end evaluation for milestones and plausible winners. An early
inference experiment is justified when it resolves a dependency, diagnoses the
bottleneck, or directly tests the requested product; record that reason and
bound the probe. Do not require exhaustive upstream tuning first.

Accumulate reusable, verified training and evaluation building blocks and a
program recipe recording what helped, where, and at what cost. Start each new
task from applicable established components, then add uncertain techniques in
an expedient, measured order with matched controls; do not enable every known
technique at once or reimplement resolved infrastructure per language/model.
Record the baseline, enabled components, changed factor, selection measure,
cost and resulting decision through `RUNS.md`. Before expanding to languages,
domains or models, establish that the implementation is ready to repeat under
`_RUNS/resources.md` § ML execution readiness. Expansion may test transfer;
one language's gain does not establish it for the others.

### Build the strongest cheap baseline early

Build and tune the strongest cheap/simple baseline before judging an elaborate
arm. A cheap method that wins is a result; a strong baseline also diagnoses
what the elaborate method must fix. Judge each arm independently rather than
giving a recurring cross-arm story extra triage weight.

### Attributing a surprising change across multiple differences

When several changes precede a surprising result, run one-at-a-time or
baseline-progression ablations when cheap. If controls are expensive, a
single-dominant-cause hypothesis is only a first-probe prior and requires
approximately separable, skewed effects. Distrust it under interaction,
saturation, comparable effects/many changes, sign cancellation, or
slice-dependent regimes.

Aim the first leave-one-out/add-one control at the suspected dominant cause,
then use the residual. A large or sign-flipped residual warns against
attributing the result without further controls. Distinguish the main harmful component from
the net of helpful and harmful effects; an unrun interaction remains
uncertainty, not evidence. For two binary factors, the model is
`delta = delta_A + delta_B + delta_AB`: baseline plus the full departure
cannot identify the separate effects, even when the truth is additive.

### Component checks before hill-climbing promotion

A winning bundle can hide a harmful component. Select the bundle on its
measured merits. Before generalizing about individual ingredients, seek
matched controls that could change a decision. For two changes, the two
single-change runs can separate effects from interaction. Reuse existing
evidence and match parent, draws, data, budget and scoring where possible.
Weigh the remaining uncertainty against the cost and value of the next
experiment. If controls would cost more than the answer is worth, keep
the attribution open.

### Reading a tie on a motivated revision

Use the declared objective, including cost and complexity, to choose among
near ties. For a specific prediction, identify the slice, its expected
weight and the improvement worth detecting before seeing results. If a
diagnosis could change the choice, inspect the intermediate artifact first,
then check that slice and its complement. Evaluate selective routing
end-to-end only if the key is available at inference time. Treat newly
discovered slices as exploratory and confirm separately.

### Research-line closure

For a substantial failure or surprise, apply `_RESEARCH/evidence.md`
§ Read the failure before reporting it. Distinguish a broken path, a weak
recipe and a well-powered negative. Consider a tuned cheap baseline or a
same-budget null when it would distinguish plausible explanations. Record
what the tested conditions rule out and what could justify reopening.
A better recipe or new evidence can warrant another attempt within scope.
Respect explicit stops and budgets even when the result is inconclusive.

### Post-run option audit

When logs suggest a mishap, inefficiency, anomaly, or suboptimal behavior,
search current `--help` for symptom terms and nearby concepts. Read neighboring
option descriptions; prefer unwrapped help when available. Name any relevant
option and the smallest follow-up that distinguishes a tool limit from an
unexamined configuration. An outright bug is not required to trigger the audit.

### Tie diagnostics

For a fixed weighted mean with slice weight `m`, the observed difference
is `m * delta_slice + (1 - m) * delta_rest`. A small slice can hide a useful
gain in aggregate noise. A nonsignificant aggregate does not set the left
side to zero. Estimate both effects and their uncertainty directly. For
nonadditive metrics such as pooled F1, recompute from underlying counts.

Check the intermediate artifact against an independent reference. For
example, a selector trained on the incumbent's predictions may omit the
very cases the revision targets. Inspect missing coverage as well as the
quality of retained examples. Apply the same scrutiny whoever proposed
the revision.
