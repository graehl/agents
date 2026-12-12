# Output timing: consuming an activation after it was computed

Each section records what one paper establishes about delaying or
predicting a sublayer's output, as read for the
[output-timing region](../survey.md#output-timing-a-sublayers-output-can-join-the-stream-after-its-inputs-were-read)
of the map.

## knupp2026-async-attention

The residual update at four global-attention layers becomes
\(\hat h_t = x_t + y_{t-1}\). The attention call is unchanged; its output
arrives one token late. The shift is trained into a standard checkpoint
over 267B further tokens. The delay removes the current token's influence
on the long-range read that feeds the next prediction, and the 40
synchronous sliding-window layers keep local information current. Trained
heads compensate by attending one position further ahead. Measured loss
concentrates in two- and three-fact chaining, 4 to 7 points, and in one
in-context classification task.

The speed claim has three layers. Per shifted layer, attention latency
falls 1.9 to 4.9 times dense and to the timer floor with host-side
retrieval. Per token, the model gains 4% to 20% dense and up to 2.3 times
against blocking host retrieval. GPU memory at 10M context falls from
132.5 to 25.5 GB, a property of host-side sparse retrieval that the
blocking variant shares.
[Async Attention (HTML)](https://arxiv.org/html/2612.13771) · [PDF](https://arxiv.org/pdf/2612.13771) · [Reading](../related-work/readings/knupp2026-async-attention.md) · [Extract](../related-work/extract/knupp2026-async-attention/html/2612.13771.md)

## cutler2025-stagformer

Two half-stacks run in the same step. The upper one starts from the raw
embedding of the current token and reads the lower one's final states for
earlier tokens through added cross-attention. Trained from scratch, it
exceeds a 36-layer baseline of similar size while spending 1.5 times the
layer FLOPs. Three and four stacks fall well below two, and narrowing the
cross-attention window to 128 tokens removes most of the benefit. The
latency result is simulated.
[StagFormer (HTML)](https://arxiv.org/html/2501.15665) · [PDF](https://arxiv.org/pdf/2501.15665) · [Reading](../related-work/readings/cutler2025-stagformer.md) · [Extract](../related-work/extract/cutler2025-stagformer/html/2501.15665.md)

## zhang2025-ladder-residual

Each module reads the residual stream from two modules back at the same
token, \(x_i = \mathrm{AllReduce}(h_i(x_{i-2})) + x_{i-1}\), so
tensor-parallel communication overlaps the next module's computation. No
parameters are added. From scratch it costs about one average point at
1.2B and 3.5B parameters. A pretrained 8B model recovers from converting
its upper 16 layers within 3B tokens, in a comparison whose baseline was
not fine-tuned. The speedup requires several GPUs.
[Ladder Residual (HTML)](https://arxiv.org/html/2501.06589) · [PDF](https://arxiv.org/pdf/2501.06589) · [Reading](../related-work/readings/zhang2025-ladder-residual.md) · [Extract](../related-work/extract/zhang2025-ladder-residual/html/2501.06589.md)

## fu2026-sparda

A trained forecaster on a frozen sparse-pretrained model chooses the next
layer's key blocks one layer early so they can be prefetched from host
memory. The layer attends with its true query. Quality matches the sparse
backbone and trails the dense model by 2.5 average points. At batch size 4
the variant without prefetch is slightly faster, so the benefit of
look-ahead appears only at larger batches. GPU memory grows with context.
[SparDA (HTML)](https://arxiv.org/html/2606.04511) · [PDF](https://arxiv.org/pdf/2606.04511) · [Reading](../related-work/readings/fu2026-sparda.md) · [Extract](../related-work/extract/fu2026-sparda/html/2606.04511.md)

## zhang2026-scoutattention

The next layer's query is predicted from the current layer's input with
the next layer's query weights, with no training, and the CPU starts
attention over the selected blocks that are off the GPU. Predicted and
true queries have cosine similarity 0.93 to 0.97. The CPU's share is 8.2%
of the block budget on average, so most attention still runs on the GPU
with the true query. Accuracy and speed are measured on different models.
[ScoutAttention (HTML)](https://arxiv.org/html/2603.27138) · [PDF](https://arxiv.org/pdf/2603.27138) · [Reading](../related-work/readings/zhang2026-scoutattention.md) · [Extract](../related-work/extract/zhang2026-scoutattention/html/2603.27138.md)

## leviathan2023-speculative-decoding

A draft model proposes \(\gamma\) tokens and the unmodified target checks
them in one parallel pass, with a rejection rule that preserves the
target's distribution exactly. Walltime falls 2.3 to 3.4 times for an 11B
target with a 77M draft at batch size 1, and total arithmetic rises. The
target's weight and KV-cache reads fall by the number of tokens accepted
per pass. It is the procedure-level alternative to every architectural
entry on this page.
[Speculative decoding (HTML)](https://arxiv.org/html/2211.17192) · [PDF](https://arxiv.org/pdf/2211.17192) · [Reading](../related-work/readings/leviathan2023-speculative-decoding.md) · [Extract](../related-work/extract/leviathan2023-speculative-decoding/html/2211.17192.md)
