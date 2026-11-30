# Cache storage across repeated blocks

## yang2026-loom

LooM writes the global memory before the repeated decoder work and assigns
one local-cache write to each reader layer's first visit. Repeated readers
can operate at a larger depth without allocating another persistent bank.
Table 3 tests several budgets from one checkpoint at batch one.
[LooM, §§2–4](https://arxiv.org/pdf/2611.06835)

## leng2026-looped-ced

Looped CED places recurrence in the encoder, where more passes can refine
the memory itself. Stochastic training depth and last-round cache sharing
support a fixed number of serving KV banks. The large deployment experiment
uses a serving cost model with emulated cache pools, and the quality tests
use small trained models. [Looped CED, §§3–6 and Appendix B](https://arxiv.org/html/2611.13378v1)

## licakova2026-kv-replay

KV Replay trains the decoder to write on selected iterations and replay
their states on other iterations. Stride changes both the storage budget
and which state later iterations see. The reported analytical storage
savings and the measured peak-allocation deltas use different units and
baselines. [KV Replay, Tables 2 and 4](https://arxiv.org/pdf/2611.19446)

## vendrell2026-melt

MELT trains latent updates with one persistent KV plane. Its long decode
comparison reports GPU allocation and throughput across several models.
The smaller allocation than Ouro comes with lower single-request
throughput in that setup. [MELT, Tables 3 and 10](https://arxiv.org/pdf/2605.07721)

## zhu2026-molt

U-MoLT shares the encoder source across decoder layers while the default
configuration independently projects and caches KV for each reader.
A shared projection cuts those banks. Its fixed-loop CE penalty is small
in the 113M ablation. Decode quality, memory, and throughput for that
shared configuration remain separate empirical quantities.
[MoLT, Table 2 and Appendix B.3](https://arxiv.org/pdf/2611.34923)
