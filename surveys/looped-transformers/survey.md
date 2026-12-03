# Looped Transformers for language modeling

Extra inference passes can improve predictions on a model that already fits in
GPU memory. The practical condition is that each pass reuses or overwrites
memory at a fixed context length and batch size. Sharing weights satisfies the
parameter part of that condition. Caching a different set of keys and values
at each recurrent depth still grows the cache with every pass.

Grounded, selective coverage through 2026-11-30. OpenAlex forward citations,
arXiv and web searches, and primary-paper references extend the anchor set
of Universal Transformers, Feedback Transformer, and Huginn. Numerical
results are single-source unless stated otherwise.

## Where the recurrence lives

**Within a token.** A shared block of \(k\) layers runs \(n\) times before the
model emits logits. Parameters stay fixed while serial compute grows with
\(kn\). Universal Transformers introduced shared depth recurrence with
per-position adaptive computation time. Huginn trained a decoder across a
heavy-tailed distribution of loop counts and backpropagated through the final
eight steps. Its math and code scores benefited from deeper unrolls than some
commonsense tasks. On a fixed-training-FLOP sweep at 140M and 370M parameters,
Parcae obtained lower validation loss by allocating more of the budget to
recurrence and fewer tokens within its own model family.
[Depth recurrence](concepts/depth.md) · [Universal Transformers](https://arxiv.org/abs/1807.03819) · [Huginn](https://arxiv.org/html/2502.05171) · [Parcae, §5.2](https://arxiv.org/html/2604.12946#S5.SS2)

**Inside attention.** Fixed-Point Self-Attention holds the layer's values
fixed and recomputes queries and keys from each new attention output. The
MLP runs once. At 7M parameters, moving the loop from the whole block into
attention raised ARC-AGI-2 accuracy from 6.2% to 9.8% under the same training
budget and test-time FLOP ceiling. On GLUE the advantage over a full-block
loop with matched halting was smaller, 88.4 versus 87.8 at about 48 GFLOPs.
[Loop placement](concepts/depth.md#mathur2026-fpsa) · [Tables 4–5](https://arxiv.org/html/2611.40535v1#S4.SS4)

**Across tokens.** An autoregressive decoder may read any already-computed
activation allowed by causality. In a vanilla stack, cross-token attention takes its inputs from the
previous layer's states, so cross-token hops consume depth. Letting a
shallow layer at token \(t\) read deep states from tokens \(j<t\) lets
one path traverse a full stack repeatedly as
the sequence grows. Feedback Transformer already used this connection.
MoLT-KV restarts the current token from its embedding and restricts cross-loop
reads to completed states from the strict prefix. Same-token depth attention
can still read states computed within the current pass. MoLT-R retains
same-token cross-loop feedback and requires a pass per loop.
[Cross-token feedback](concepts/cross-token.md) · [Feedback Transformer](https://arxiv.org/pdf/2002.09402) · [MoLT, §3](https://arxiv.org/pdf/2611.34923#page=5)

For MoLT-KV, write the update schematically as \(z_t=F_\theta(x_t,z_{<t})\).
A parallel sweep supplies \(z_{<t}\) from the preceding sweep, a Jacobi-style
iteration on a strictly triangular dependency graph. The earliest position
stabilizes first and the finalized region grows by at least one position per
sweep. Decoding in token order evaluates the stabilized recurrence directly.
This argument uses causal ordering. Runge–Kutta integration and Newton's
square-root iteration offer no additional explanation for the finite
stabilization. Two training sweeps expose the feedback pass to first-pass
states. At inference it reads its own recursively generated states. Whether
that change preserves prediction quality is empirical.
[MoLT, Appendix B](https://arxiv.org/pdf/2611.34923#page=28)

## Adaptive stopping

PonderNet implements stochastic \(kn\) depth if one step is a \(k\)-layer
block. After repeat \(i\), a gate predicts the conditional stop probability
\(p_i\). The probability of exiting at \(i\) is
\(p_i\prod_{j<i}(1-p_j)\). A fixed probability gives geometric depth before
the cap. A learned probability lets the depth depend on the trajectory.
Training sums the probability-weighted losses over exits and regularizes the
exit distribution toward a geometric prior. At inference PonderNet samples
the stop. Ouro learns stop probabilities and uses a deterministic cumulative
threshold in its Q-exit evaluation. Huginn samples depth during training and
can stop inference when successive predictive distributions have low KL.
[Stopping policies](concepts/stopping.md) · [PonderNet](https://arxiv.org/pdf/2107.05407) · [Ouro](https://arxiv.org/html/2510.25741v1) · [Huginn, §6](https://arxiv.org/html/2502.05171#S6)

When a gate concentrates early, deeper exits receive little direct
supervision and have less chance to become useful. Popescu et al. found that fixed-prior supervision
followed by a post-hoc exit rule often matched or beat joint halting on
controlled tasks. On pretrained Ouro, simple exit criteria were competitive
with its learned gate at some budgets. A decoder has a second training
problem. A token's state can suffice for predicting the next token while
still leaving room to improve the KV read by later tokens. Early logit
selection saves recurrent compute only if the serving path also skips work
that would produce the deeper cache. AdaPonderLM explicitly defines which KV
later tokens read after an early exit and reports about 10% less inference
compute in its Pythia experiments.
[Halting and trajectory readouts](https://arxiv.org/html/2607.20519v1) · [AdaPonderLM](https://arxiv.org/html/2603.01914v2) · [MELT, Appendix E.2](https://arxiv.org/pdf/2605.07721)

## KV cache and GPU memory

Persistent KV bytes, peak GPU allocation, and request capacity answer
different questions. A fixed cache can coexist with a larger prefill
workspace or more temporary allocations. Serving capacity also depends on the
weights, runtime, and batching policy.

| Architecture | Cache rule | Reported result |
| --- | --- | --- |
| Huginn | Overwrite a fixed number of recurrent KV slots in a ring. | A preliminary four-slot test scored 5.86 on MT-Bench. Uncompressed 32- and 64-iteration runs scored 5.66 and 5.69. The differences were statistically insignificant. [Table 6](https://arxiv.org/html/2502.05171#S6) |
| LooM | Write global KV once, and write each recurrent reader layer's local KV on its first visit. | On one 204M checkpoint, 6 to 21 decoder calls changed test CE from 3.1941 to 3.0307 and batch-one decode from 56.52 to 112.54 ms/token at the same persistent KV. [Table 3](https://arxiv.org/pdf/2611.06835#page=8) |
| KV Replay | Train selected rounds to write KV for later rounds to reuse. | In a 406M six-round experiment, replay stride three cut analytical KV from 576 to 192 KiB/token with similar WikiText perplexity. Its reported peak allocation delta on eight-shot GSM8K still exceeded the vanilla comparator's. [Tables 2 and 4](https://arxiv.org/pdf/2611.19446#page=8) |
| MELT | Retain one persistent KV bank and learn updates to loop state. | On one H100 with a 200-token prompt and 32K generation, MELT-1.6B used 9.23 GB peak at 8.5 tok/s. Ouro-1.4B-Thinking used 26.58 GB at 13.5 tok/s, and Qwen3-1.7B used 6.74 GB at 41.6 tok/s. This comparison is across different models. [Tables 3 and 10](https://arxiv.org/pdf/2605.07721#page=7) |
| Looped CED | Loop the KV writer and share its last-round KV across rounds. | On 4×GB200 with dummy weights, an eight-round 552B serving setup fit 38 preallocated 128K requests, equal to the unlooped setup and versus seven for emulated per-round CED KV. Quality was evaluated separately on smaller trained models. [§6 and Appendix B](https://arxiv.org/html/2611.13378v1#S6) |

MoLT's hybrid schedule restores vanilla-size persistent KV at equal layer
count and width. The paper also ablated a smaller cache. In its 6+6 U-MoLT
stack, sharing the six decoder banks as one implies about 42% less
persistent KV if encoder storage and widths are held fixed. Among rows
compatible with single-traversal decode, sharing raises fixed-loop validation
CE by about 0.010–0.015. The paper reports the hybrid decode measurements
separately, with per-layer decoder caches. A larger model sweep against
cross-layer sharing or fewer KV heads at matched total GPU memory would test
where the design helps. [Cache designs](concepts/cache.md) · [MoLT, Table 2 and Appendix B.3](https://arxiv.org/pdf/2611.34923#page=12) · [Layer-Condensed KV Cache](https://aclanthology.org/2024.acl-long.602/)

## MoLT training and decoding costs

- At 700M, U-MoLT reached the 400B-token OLMo3 baseline's validation CE at
  232.8B tokens and used 2.01 times the training FLOPs per token. That is about
  17% more training FLOPs at the crossing in the reported schedules. The
  larger quality tables use fixed final-loop predictions. Hybrid latency
  parity and continuation CE agreement come from roughly 113M models, with
  CE tested on 7,168 teacher-forced targets. [MoLT, §§4.3–4.4 and Table 11](https://arxiv.org/pdf/2611.34923#page=15)

## Limits on the benefit of extra depth

- LooM's random-depth checkpoint at six calls had worse CE than the separate
  six-call single-pass model, 3.1941 versus 3.0506. At 21 calls the
  random-depth checkpoint surpassed it. The flexibility bought by training
  across depths can have a cost at the smallest budget. [LooM, Tables 2–3](https://arxiv.org/pdf/2611.06835#page=6)
- LooM reports a benefit from extra decoder reads of fixed memory. Looped CED
  reports stronger long-context gains from looping the KV writer in its own
  architecture. The papers vary the architecture, supervision, and workloads, so
  the relative value of refining current-token state and refining memory
  remains conditional. [LooM](https://arxiv.org/pdf/2611.06835) · [Looped CED, §§3–5](https://arxiv.org/html/2611.13378v1#S3)

- Loop Behind directly varies current-token depth and prefix KV depth. On
  Dory-4B, deeper prefix KV with a shallow current pass recovered 6.8 of
  the 7.2 percentage points gained by two native loops across 12 tasks.
  A second current-token loop with shallow prefix KV recovered 0.8 points.
  The pattern also held in Huginn. In Ouro-1.4B Base, the analogous
  deep-KV/shallow-readout intervention performed worse than the shallow
  baseline, consistent with the authors' measurements of cross-loop key
  drift. On Dory, the authors used a shallow readout and batched extra KV
  refinement with later tokens. Their two-loop schedule scored 47.2% versus
  native two-loop decoding's 47.7%, with single-loop KV size and 1.038 times
  single-loop decode latency at batch 32 and 8K context.
  [Loop Behind, Tables 1, 3 and 4](https://xijiegong.com/blog/loop-behind/)

## Comparing models at a fixed GPU memory budget

For a memory-constrained deployment, compare quality at a fixed hardware
budget, context length, batch size, and precision. Report prefill peak and
time-to-first-token alongside decode peak, persistent KV, and decode latency
or throughput. Sweep the static number of repeats first. A learned gate earns
its complexity if it beats fixed and confidence-based exits at the same
realized cost. The deepest token in a synchronously batched decode step
can determine step latency even when average compute falls.
[Continuous Depth Batching](https://arxiv.org/abs/2608.09444)

The direct test of whether it pays to keep refining memory after selecting
logits is to vary the exit used for prediction and the exit used to write KV
independently. Measure continuation loss by distance from each modified
memory write, plus sampled-task quality and peak GPU allocation. The comparison should include a static policy that runs the same number of
extra passes entirely before readout. [Open comparisons](frontier.md)
