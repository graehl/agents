# Transformer building-block glossary

| Term | Meaning |
| --- | --- |
| Output timing | The token and layer at which a sublayer's output is added to the residual stream, as distinct from where its inputs were read. |
| Token shift | Adding a sublayer's output \(n\) tokens after the position that issued it, at the same layer. |
| Layer shift | Adding a sublayer's output \(m\) layers later at the same token. |
| Critical path | The chain of operations a decode step must finish in order before the next token can be emitted. |
| Latency hiding | Moving work off the critical path so that it overlaps other work; total compute is unchanged or higher. |
| Attention latency | In `knupp2026-async-attention`, the decode-step latency of the model with and without its four converted layers, divided by four. |
| Key selection | Which cached keys an attention call scores: all (dense), a window, the top \(k\), or selected blocks. |
| Stale read | An attention output computed from an earlier token's query or an earlier layer's state than the position that consumes it. |
| Look-ahead predictor | A component that guesses a later layer's query or selected keys so that retrieval can start early. |
| Draft-and-verify | Decoding in which a cheap process proposes several tokens and the target model checks them in one parallel pass. |
