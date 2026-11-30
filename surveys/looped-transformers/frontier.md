# Open comparisons

This is a focused overlay on the [field map](survey.md). The evidence is
author-reported. Revisit these comparisons when checkpoint-level cost sweeps
become available.

## More inference compute within a fixed GPU budget

LooM holds persistent KV fixed within a checkpoint. MELT reports lower
peak memory across different checkpoints. Looped CED holds request capacity
fixed in a serving emulation. A matched quality–latency curve at measured
peak GPU memory would connect these results to the choice of model for a
specific deployment. Compare the medium- and high-depth variants to
an untied model sized to the same memory ceiling, along with a tuned
cross-layer KV sharing baseline. Check both a memory-bound batch and a
compute-bound batch.

## Separate stopping decisions for logits and memory

Loop Behind directly tested decoupled depths with mixed results across
three models. AdaPonderLM defines what remains readable when an exit halts
and reuses that KV. The proposed comparison is a learned readout rule paired
with a separately budgeted KV writer. Compare it with fixed budgets, a
post-hoc exit rule, and a shared gate. Use matched realized work and include
later continuation loss in the evaluation. A gain from delaying readout
without changing the cache, or a gain from deeper KV after readout has
already stabilized, would distinguish the mechanisms.

Prior art checked through 2026-11-30 includes searches for stochastic
halting, per-token early exit with cache reuse, and recurrent depth with
one persistent KV bank, as well as MoLT's cited work and the Loop Behind
intervention. This comparison is a proposed test. The search did not
establish novelty.
