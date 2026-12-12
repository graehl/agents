# Provisional claims and open comparisons

This is an overlay on the [field map](survey.md). Every result here is
author-reported and unreproduced.

## Provisional claim: a one-token attention shift is nearly free in quality

**Claim.** Adding attention output one token late at four global-attention
layers of a 50-layer decoder costs 0.3 points of accuracy averaged over
benchmark categories, and removes those layers' attention from the decode
critical path. [Async Attention](https://arxiv.org/html/2612.13771) ·
[Reading](related-work/readings/knupp2026-async-attention.md)

**Incumbent and improvement.** The incumbent is the same model with
synchronous attention. Per-token latency improves 4% at 128k context and
20% at 10M for dense attention, and 1.6 to 2.3 times when sparse retrieval
runs on the host CPU.

**Regime.** One 11.9B-parameter MoE, 3.5T training tokens, the shift
trained in over the last 267B. Thirteen benchmarks, long-context ones to 1M
tokens. Latency at batch size 1 on one B200 with two 64-core CPUs.

**Control and confounds.** The authors control training and evaluation.
There are no seeds or intervals, and single benchmarks move by up to 4
points in both directions. The four shifted layers exclude the one global layer
whose untrained conversion fails badly, and the paper does not say whether
that test informed the choice. The comparison
with other methods is modeled, without their accuracy. The paper links no
code.

**Independent status.** None located. The paper was nine days old at the
coverage cutoff and has no citing work.

**Relevance.** No project decision depends on it. It bears on whether a
long-context decoder should reserve layers for delayed long-range reads.

**Cheapest discriminating check.** Rerun the two- and three-fact BABILong
tasks and Banking77 with several seeds on the released pair of models, if
they are released. A stable 4 to 7 point loss there would replace the
0.3-point summary with a statement about chained retrieval.

**Revisit.** Unscheduled reminder: look for code, a venue version and
citing work after March 2027.

## Token shift against draft-and-verify with blocking host retrieval

Speculative decoding serves several tokens from one target pass, so a
blocking 0.66 to 1.55 ms host retrieval per layer is paid once per pass and
not once per token. With three accepted tokens per pass, the seed's
blocking-CPU model at 10M context, 11.2 ms per pass, would cost under 4 ms
per token before draft cost, against 4.9 ms for the shifted model. The
target would keep synchronous attention, its accuracy and its constant GPU
memory. The seed does not report this baseline, and the estimate assumes
that host search for several queries fits in the same pass time.

Prior art checked through 2026-12-12: the seed's related work and forward
citations of StagFormer, Ladder Residual and SparDA. The search did not
establish that the comparison is missing from the literature.

## Token shift inside a verification pass

A verification pass processes \(\gamma+1\) positions together. Position
\(t+1\) needs \(y_t\) at the same layer in the same pass, so only the first
position's read is off the critical path. A shift of \(n\) tokens would
need \(n > \gamma\) to keep its slack. The seed tests \(n = 1\) only and
names larger shifts as future work with an expected accuracy cost.

## Host CPU capacity per concurrent sequence

The latency results use batch size 1, and the method comparison batch size
4. Each token needs top-64 retrieval for 20 query heads at four layers.
The blocking figure shows one layer's retrieval occupying the host for
0.66 to 1.55 ms with parallel HNSW, and the shifted schedule must finish
four of them inside one 4.6 to 4.9 ms token period. The paper does not
state core utilization, so the number of sequences one host sustains before
retrieval rejoins the critical path is unknown. Host memory is 39.3 GB per
10M-token sequence.

## How many layers, and which, tolerate a shift

The seed shifts four of ten global layers and leaves the one layer that
fails without training synchronous. It reports no trained model with that
layer shifted, none with more than four shifted layers, and no sparse model
whose only global layers are synchronous. The last would separate the cost
of staleness from the cost of sparsity in the 1M-token RULER drop.

## Staleness at fixed compute

StagFormer improves on its baseline with 1.5 times the layer FLOPs, and
Ladder Residual loses about one point at equal FLOPs. A token shift adds no
FLOPs and loses 0.3 points without a variance estimate. No located paper
compares a token delay, a depth delay and a one-layer prediction on one
model with matched training.
