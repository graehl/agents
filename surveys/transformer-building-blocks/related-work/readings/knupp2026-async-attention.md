**Source:** *Async Attention* — [PDF](https://arxiv.org/pdf/2612.13771) · [arXiv](https://arxiv.org/abs/2612.13771)

2026-12-12 · Fable 5.2 · Read the method, architecture, training, results,
Tables 1–3 and 7, and the layer-sensitivity and attention-pattern analyses to
decide what a one-token delay of attention output costs a decoder and what
it buys at decode time.

Selected layers add the attention output one token late:
\(\hat h_t = x_t + y_{t-1}\), where \(y_{t-1}\) is ordinary causal attention
issued by \(q_{t-1}\) over \(K_{\le t-1}\). Softmax, mask and parameters are
unchanged, and no predictor is added. The model is a 50-layer, 11.9B-parameter
MoE. Every fifth layer attends globally without positional encoding; the
other 40 use a 512-token sliding window with RoPE. Layers 10, 20, 30 and 40
are async. In the sparse variants those four layers use top-64 token
selection plus a dense prefix and 512-token suffix, and every other layer is
sliding-window, so all long-range reads are one token stale. Async models
branch from the baseline at 3.19T tokens and train 168B pretraining, 80B
mid-training and 18.5B SFT tokens with the shift.
[Extract, lines 79–100, 181–203, 746–831](../extract/knupp2026-async-attention/html/2612.13771.md)

Category averages move by \(+0.4\), \(-1.3\), \(-0.8\) and \(+0.2\) points
(knowledge, commonsense, math and code, long context) for dense attention,
which the paper summarizes with the sparse pairs as \(-0.3\) on average.
Single benchmarks move by up to 4 points in both directions (GSM8K 80.4 to
76.4, ARC-Challenge 53.8 to 56.2). The sparse GPU and CPU columns are the
same model and agree exactly outside long context. Three long-context tasks
fall in every pair: BABILong two-fact (85.0 to 80.7, 89.3 to 83.6, 83.6 to
77.9), BABILong three-fact (82.9 to 75.7, 82.1 to 76.4, 79.3 to 72.9) and
Banking77 in-context classification (96.2 to 90.0, 97.5 to 91.3 twice). At
1M tokens RULER holds for dense attention (86.8 both) and falls from 83.8
to 72.5 with HNSW on CPU.
[Extract, lines 209–369, 1162–1759](../extract/knupp2026-async-attention/html/2612.13771.md)

Attention latency is the model's decode-step latency with and without the
four layers, divided by four. It falls 1.9–4.9 times for dense and 3.3–7.5
times for exact top-\(k\) on GPU. For HNSW on CPU the async figure is the
12.5 µs timer resolution, so 52–124 times is 656–1552 µs divided by that
floor. Per-token model latency moves from 4.9 to 4.7 ms at 128k and 22.5 to
18.8 ms at 10M (dense), 8.9 to 6.2 ms at 10M (sparse GPU), and 11.2 to 4.9
ms at 10M (CPU against blocking CPU). Model GPU memory at 10M is 132.5 GB
dense, 68.4 GB sparse on GPU and 25.5 GB with the cache on the host, which
then holds 39.3 GB. All of it is batch size 1 on one B200 and two EPYC
9575F.
[Extract, lines 384–601, 615](../extract/knupp2026-async-attention/html/2612.13771.md)

Converting layer 35 of the trained standard model without retraining drops
long-context accuracy from 84.2 to 44.8; every other layer loses at most
3.0. Trained async heads attend to the needle token two positions ahead
where standard heads attend one ahead, mostly in layer 40. The authors note
that \(h\) hops through async layers take \(h\) decode steps.
[Extract, lines 625–629](../extract/knupp2026-async-attention/html/2612.13771.md)

For this survey the paper establishes that a one-token delay on four
long-range layers can be trained into a standard checkpoint at a cost its
benchmarks mostly cannot resolve, and that the measurable loss concentrates
in multi-fact chaining. The memory reduction belongs to CPU-side sparse
retrieval, which the blocking variant shares; the delay contributes the
hidden 0.66–1.55 ms per layer.

The paper reports no seeds or intervals, no accuracy for any compared
method, no end-to-end comparison with draft-and-verify decoding, no CPU
cost per concurrent sequence beyond batch size 4, and no test of more than
four async layers or of layer 35 after training.
[Extract, lines 39, 611](../extract/knupp2026-async-attention/html/2612.13771.md)

Leads: Attention-Level Speculation (Cai et al., ICML 2025), AsyncTLS
([arXiv 2604.07815](https://arxiv.org/abs/2604.07815)), HGCA
([arXiv 2507.03153](https://arxiv.org/abs/2507.03153)), FastDecode
([arXiv 2403.11421](https://arxiv.org/abs/2403.11421)), RetroInfer and NOSA.
