# Transformer building-block variations

A decoder block fixes a small number of choices: which cached states an
attention call may score, when a sublayer's output joins the residual stream,
how position enters, how the stream is normalized and combined, and what the
feed-forward computes. Each variation in this map changes one of those
choices. For each, the map records the resource it trades and the
information the model can no longer reach in time.

Grounded, selective coverage through 2026-12-12. The first grounded region
is output timing, opened from Async Attention. Six papers are fetched and
read, with a [reading note](related-work/readings/) for each. The anchors are
Async Attention, StagFormer, Ladder Residual and SparDA, extended by the
seed's reference list and Semantic Scholar forward citations of the last
three. The search did not reach saturation. Numerical results are
single-source and without reported variance unless stated otherwise.

## Where a block can vary

| Choice | Variations | Coverage |
| --- | --- | --- |
| Output timing | token shift, staggered stacks, stale module input, look-ahead prediction | this map |
| Key selection | dense, sliding window, top-\(k\) tokens, selected blocks | [frontier-llm-techniques §6](../frontier-llm-techniques/survey.md); the 4:1 window-to-global layout below |
| KV representation | grouped queries, latent KV, cross-layer sharing | [frontier-llm-techniques §4](../frontier-llm-techniques/survey.md); [looped-transformers cache](../looped-transformers/concepts/cache.md) |
| Attention output gate | sigmoid gate after attention; key-only attention bias | [frontier-llm-techniques §3](../frontier-llm-techniques/survey.md); [quantization-outlier-suppression §1](../quantization-outlier-suppression/survey.md) |
| Residual topology | hyper-connections, attention residuals | [frontier-llm-techniques §7](../frontier-llm-techniques/survey.md) |
| Depth reuse | looped blocks, prefix feedback | [looped-transformers](../looped-transformers/survey.md) |
| Feed-forward | expert granularity and balancing, lookup memory | [frontier-llm-techniques §§1–2, 8](../frontier-llm-techniques/survey.md) |
| Position signal | rotary, none, window-relative | not yet surveyed |
| Normalization | Peri-LN / sandwich norm, single-scale RMSNorm, QK-Norm, LM-head HadaSmooth | [quantization-outlier-suppression §§2–3](../quantization-outlier-suppression/survey.md) |
| Sublayer order | serial or parallel attention and feed-forward | not yet surveyed |

## Output timing: a sublayer's output can join the stream after its inputs were read

A standard block adds an attention output at the token and layer that issued
the query, so every layer waits for its KV read. Four families relax that
dependency. They differ in the axis of the delay, in whether the weights are
trained with it, and in which work leaves the critical path.

| Family | What is stale | Training | Work hidden | Quality against its baseline | Measured speed |
| --- | --- | --- | --- | --- | --- |
| One-token attention shift | attention output at 4 of 50 layers, by one token | continued, 267B tokens from a 3.19T-token checkpoint | KV reads; CPU retrieval | \(-0.3\) points averaged over categories | 1.04–1.20 times per token, dense, batch 1 |
| Staggered stacks | the lower half-stack's states, by one token, as read by the upper half | from scratch, about 300B tokens | the upper stack's compute, on a second device | 47.0 against 45.0 average, at 1.5 times the layer FLOPs | simulated only |
| Stale module input | each module's input, by one module of depth, same token | from scratch on 100B tokens, or 3B to convert | tensor-parallel communication | \(-1.1\) and \(-1.2\) average points at 1.2B and 3.5B | 1.29 times throughput, 70B, 8 GPUs, batch 4 |
| Look-ahead prediction | nothing in the stream; a query or block choice is guessed one layer early | none, or a 33.5M-parameter forecaster on a frozen sparse model | host-to-GPU transfers; partial CPU attention | 2.1–2.5% lower on LongBench; \(+0.2\) points against its sparse backbone | 240 against 168 tokens/s at 128K, batch 4 |

All rows are `single-source`: the authors control training and evaluation,
and none reports seeds for the comparison shown.
[Per-paper sections](concepts/output-timing.md)

### One-token attention shift

Async Attention adds the attention output one token late at selected
layers: \(\hat h_t = x_t + y_{t-1}\), where \(y_{t-1}\) is ordinary causal
attention issued by \(q_{t-1}\) over \(K_{\le t-1}\). The attention call
itself is unchanged, and no predictor is added. A one-token delay gives the
call a whole token period of slack, about fifty layers in the tested model,
where look-ahead prediction gives one layer. The call can then overlap the
remaining layers, share one KV read with the next token's call, or run as
approximate retrieval on the host CPU.
[Async Attention, §3](https://arxiv.org/html/2612.13771#S3) · [Reading](related-work/readings/knupp2026-async-attention.md)

The tested layout is the prerequisite. Forty of 50 layers use a 512-token
sliding window with rotary position and stay synchronous, so the tokens
adjacent to the current one are read without delay. Ten layers attend
globally without positional encoding, and four of those are shifted. In the
dense model the other six global layers also stay synchronous. In the sparse
models only the four shifted layers have global reach, so every long-range
read there is one token stale.

`single-source`, 11.9B-parameter MoE, 3.5T training tokens, batch size 1 on
one B200. Per-token model latency improves from 4.9 to 4.7 ms at 128k
context and from 22.5 to 18.8 ms at 10M for dense attention. With exact
top-64 selection on GPU it improves from 8.9 to 6.2 ms at 10M, and with HNSW
on CPU from 11.2 to 4.9 ms against the same retrieval run blocking. Category
accuracy averages 0.3 points lower, inside swings of up to 4 points on
single benchmarks in both directions.

The design decision this changes: shift only global-reach layers of a model
that keeps a synchronous local path, and only when decode beyond about 4M
tokens of context or a host-memory KV cache is the binding constraint. Up to
1M the dense gain is at most 9% per token.

### What the shifted layer loses is the newest token's say in the long-range read

The shifted read was issued before the current token existed. Local
information is unaffected, since the window layers supply it. The loss
appears where the token just produced determines what to retrieve next.

Three observations in the seed locate it. Converting layer 35 of the trained
standard model without retraining drops long-context accuracy from 84.2 to
44.8, where any other global layer costs at most 3.0; layer 35 is not among
the shifted layers. After training, heads in shifted layers attend to the needle
token two positions ahead where standard heads attend one ahead, so the
query at \(t-1\) fetches what position \(t+1\) will need. The authors note
that \(h\) hops through shifted layers take \(h\) decode steps.

The benchmark signature is multi-fact chaining. BABILong two-fact and
three-fact accuracy falls by 4 to 7 points in the dense pair and in both
sparse pairs, and Banking77 in-context classification by 6. The
needle-in-a-haystack tasks, averaged over lengths to 1M, are unchanged
within a point for dense attention.
[Reading, accuracy paragraph](related-work/readings/knupp2026-async-attention.md)

### Staggered stacks delay half the model and add cross-attention

StagFormer gives the upper half-stack the raw embedding of the current token
and a new cross-attention over the lower half's final states for earlier
tokens only. The two halves can then run on separate devices in the same
step. It is the coarse end of this axis: eighteen layers of processing of
the newest token are withheld from the upper half, and parameters are added
to read the stale states. At 2.9B parameters it reaches a 47.0 average
against 45.0 for a 36-layer 2.8B baseline, while spending 1.5 times the
layer FLOPs, so the result does not price staleness at fixed compute. Its
latency figure is a simulation on twice the chips that ignores the transfer
between stacks.
[StagFormer](https://arxiv.org/html/2501.15665) · [Reading](related-work/readings/cutler2025-stagformer.md)

### A stale module input across depth hides communication

Ladder Residual computes \(x_i = \mathrm{AllReduce}(h_i(x_{i-2})) + x_{i-1}\).
Each attention or feed-forward module reads the stream from two modules
back, at the same token, so the tensor-parallel reduction of one module
overlaps the computation of the next. Trained from scratch on 100B tokens it
averages 58.92 against 59.98 at 1.2B parameters and 62.91 against 64.11 at
3.5B. End-to-end throughput on eight H100s at batch 4 rises 1.29 times for a
70B model. The gain exists only under tensor parallelism and shrinks with
faster interconnect.
[Ladder Residual](https://arxiv.org/html/2501.06589) · [Reading](related-work/readings/zhang2025-ladder-residual.md)

### Look-ahead prediction keeps the stream synchronous and guesses one layer early

ScoutAttention forms the next layer's query from the current layer's input,
\(Q^{i+1}_{\text{pred}} = W_Q^{i+1} X^i\), and starts CPU attention over the
blocks that are off the GPU. It needs no training. SparDA trains a
33.5M-parameter forecaster on a frozen sparse-pretrained model to choose the
next layer's blocks, and prefetches them from host memory; the layer still
attends with its true query. Neither verifies a guess. A wrong one changes
which blocks are attended, and for ScoutAttention the CPU's partial output
as well.
[ScoutAttention](https://arxiv.org/html/2603.27138) · [Reading](related-work/readings/zhang2026-scoutattention.md) · [SparDA](https://arxiv.org/html/2606.04511) · [Reading](related-work/readings/fu2026-sparda.md)

Against a token shift, prediction leaves the newest token's query in charge
of every read, and pays with one layer of slack and GPU memory that still
grows with context. SparDA keeps compressed keys, recent blocks and all of
layer 0's cache on the GPU. ScoutAttention's CPU handles 8.2% of the block
budget on average, with the GPU computing the rest in the same layer.

## Draft-and-verify decoding changes the procedure and leaves the block alone

Speculative decoding is the alternative most easily confused with a token
shift, because both spend spare parallel capacity to shorten decode. A small
model drafts \(\gamma\) tokens and the unmodified target scores all
\(\gamma+1\) prefixes in one parallel pass. The output has exactly the
target's distribution. With acceptance rate \(\alpha\) and draft cost ratio
\(c\), the expected walltime factor is

\[
\frac{1-\alpha^{\gamma+1}}{(1-\alpha)(\gamma c+1)}
\]

and total arithmetic rises. `single-source`, T5-XXL 11B with a T5-small
draft, batch size 1 on one TPU-v4: 2.3 to 3.4 times walltime.
[Speculative decoding](https://arxiv.org/html/2211.17192) · [Reading](related-work/readings/leviathan2023-speculative-decoding.md)

| | One-token attention shift | Draft-and-verify |
| --- | --- | --- |
| What changes | the model's weights, by continued training | the decode loop |
| Output | a different model | the target's exact distribution |
| What shrinks | the critical path inside one pass | serial target passes per token |
| Per-token gain reported | 1.04–1.20 times dense; up to 2.3 times against blocking CPU retrieval | 2.3–3.4 times |
| GPU memory | 132.5 to 25.5 GB at 10M context with host-side retrieval | unchanged, plus a draft model |
| Cost of a miss | accuracy | discarded target computation |

The two compete for the same slack. A verification pass already serves
several tokens from one read of the target's weights and KV cache, which is
the whole gain of the shift's batched schedule. Verification is also
sequence-parallel, the regime in which the seed states a token shift gives
no speedup. This map therefore expects the gains to compose poorly, and
expects blocking CPU retrieval under draft-and-verify to be a strong
baseline that needs no shift. Neither expectation has been measured.
[Open comparisons](frontier.md)

## Contested results

The seed places SparDA 22 times slower and 322 times heavier in GPU memory
at batch size 4. That comparison is modeled on the seed's hardware and does
not test SparDA's accuracy. SparDA's own ablation at batch 4 shows the
variant without prefetch slightly faster than the full method, 247.3 against
240.2 tokens/s, so look-ahead is not what produces its speed in that regime.
The two papers also measure different quantities, per-layer attention
latency and end-to-end throughput.

Whether staleness costs quality at fixed compute is unsettled. StagFormer
improves on its baseline with half again the compute. Ladder Residual loses
about a point from scratch. Its converted Llama-3.1-8B beats the original
after 3B tokens of fine-tuning that the original did not receive. The token
shift's 0.3-point loss has no variance estimate.

## Negative and quiet results

- A token shift applied without training at the one sensitive layer drops
  long-context accuracy from 84.2 to 44.8. Ladder Residual applied without
  training to 16 layers of Llama-3.1-8B drops the average from 56.11 to
  41.65.
- StagFormer with three or four staggered stacks averages 37.8 and 41.2
  against 47.0 for two, and a 128-token cross-attention window gives 40.1.
- With HNSW retrieval at 1M tokens, the shifted model's RULER score is 72.5
  against 83.8 for the standard one. The exact top-\(k\) pair differs by 2.4
  points at that length.
- SparDA's forecaster recalls fewer target blocks than the selector it
  replaces on all 13 RULER tasks, while task accuracy is equal or higher on
  11.
- Exact top-\(k\) attention on GPU is slower per layer than dense attention
  below 4M tokens in the seed's measurements, 95 against 45 µs at 128k.

## Baseline sensitivity

- The seed's 52 to 124 times figure is per shifted layer, measured against
  blocking CPU retrieval, and is a floor set by a 12.5 µs timer. Per token
  the same pair differs by 1.6 to 2.3 times. Against the fastest standard
  configuration at each length, the fastest shifted one is 1.09 times
  quicker at 128k and 1.8 times at 10M.
- The seed's 0.3-point average counts each sparse model's short-context
  scores twice, once per retrieval backend, and averages long-context scores
  over lengths from 16k to 1M.
- Ladder Residual's 70B speedup is 1.29 times with peer-to-peer GPU transfer
  and 1.59 times without.
- Speculative decoding's 3.4 times needs a draft under 5% of the target's
  cost and free parallel capacity; with a T5-large draft the factor is 1.4
  to 2.2.
- Every speed result above is at batch size 1 to 4.

## Coverage still open

Unread leads, by title from the seed's references and the citation index:
Attention-Level Speculation (ICML 2025);
[partially synchronized tensor parallelism](https://arxiv.org/abs/2506.19645);
[FarSkip-Collective](https://arxiv.org/abs/2511.11505);
[Parallel Track Transformers](https://arxiv.org/abs/2602.07306);
[Speculating Experts](https://arxiv.org/abs/2603.19289);
[delayed tensor parallelism](https://arxiv.org/abs/2609.13846);
[OasisKV](https://arxiv.org/abs/2608.08097);
[KVFetch](https://arxiv.org/abs/2610.08811);
[HGCA](https://arxiv.org/abs/2507.03153);
[AsyncTLS](https://arxiv.org/abs/2604.07815);
[FastDecode](https://arxiv.org/abs/2403.11421);
[Leveraging the true depth of LLMs](https://arxiv.org/abs/2502.02790);
[Parallel Loop Transformer](https://arxiv.org/abs/2510.24824); InfiniGen;
Staircase Attention.

The position, normalization and sublayer-order rows of the first table have
no grounded node.
