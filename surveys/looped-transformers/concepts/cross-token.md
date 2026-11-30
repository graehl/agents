# Feedback across token positions

## fan2020-feedback

Feedback Transformer lets shallow layers read earlier tokens' high-level
states using a learned layer mixture. This is the core causal edge shared
with MoLT-KV. Exact token-order execution can reuse cached states.
[Feedback Transformer](https://arxiv.org/pdf/2002.09402)

## zhu2026-molt

Strict-prefix feedback removes the same-position cross-loop edge. In
MoLT-KV, one sequential decode pass evaluates the stabilized recurrence.
A finite two-loop parallel evaluation uses a different prefix and can give
different predictions. U-MoLT builds memory in an encoder and uses
cross-attention for readout, so the omitted intermediate readouts cannot
affect future encoder states. This omission has a separate exactness
argument from the empirical two-loop-to-hybrid schedule switch.
[MoLT, §§3–4 and Appendix B](https://arxiv.org/pdf/2611.34923)

## gong2026-loop-behind

Loop Behind intervenes on current-token depth and historical KV depth
independently. Deep prefix KV accounts for most of the two-loop gain in
Dory and for most of the 8-to-16 loop gain in Huginn. Ouro's early queries
react poorly to later-round keys. This bounds the case for inference-only
reuse and motivates learning a cache interface during training.
[Loop Behind, §§3–5](https://xijiegong.com/blog/loop-behind/)
