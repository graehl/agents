# Looped Transformer glossary

| Term | Meaning |
| --- | --- |
| Depth recurrence | Repeated application of the same parameterized block before a token's readout. |
| Prefix feedback | A completed state at an earlier position feeds a later position, potentially at an earlier layer. |
| Loop forcing | Parallel training of prefix feedback using earlier-sweep states in place of the recursively computed prefix states used at decode time. |
| Halting hazard | Probability of exiting at a given repeat conditional on reaching it. |
| Persistent KV | Keys and values kept across decode steps for future attention. |
| KV write depth | Repeat whose state is used to construct the persistent cache entry for a token. |
| Readout depth | Repeat whose state is used to produce prediction logits. |
