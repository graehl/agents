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

The FPSA-R authors report that spending 1.5 times the baseline prefill FLOPs
beat compute-matched chain-of-thought self-consistency on Gemma 3 12B and
Mistral Small 4, at 1/2.2 of the latency and baseline KV size. The available
source for these figures is the author's reply relayed on 2026-12-03.
For a serving comparison, check the per-task accuracy, prompt and generation
lengths, sample count, parallelism across samples, and peak memory alongside
persistent KV. [Follow-up and small-model controls](related-work/readings/mathur2026-fpsa.md#author-replies-relayed-2026-12-03)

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

## Frontier-scale looped MoE report (xAI / Grok 4.8, Dec 2026)

Executive posts from `@elonmusk` (Dec 22–25, 2026) report selecting a **1.8T
looped** model (`xGift`) for Grok 4.8 over a **1.7T unlooped** run (`xCookie`)
and starting a **3.6T looped (\(k=2\))** run (`xMas`, ~130T tokens,
\(\sim 2.5 \times 10^{26}\) BF16 FLOPs, implying ~160B active params/pass MoE)
intended as a teacher / RL evaluator. The posts claim looping value scales
non-linearly with model size ("massive CE wins") while noting that **\(k > 2\)
ladder experiments do not yet show confidence**. No architecture, KV-cache
rule, or FLOP/data-matched control is disclosed; full transcription, power/MFU
checks, and revisit criteria are tracked in
[`../frontier-llm-techniques/frontier.md`](../frontier-llm-techniques/frontier.md)
(Provisional claim #6). Revisit after Grok 4.8 beta release (2027-02-01).
