# Repeating a shared block within a token

## dehghani2018-universal

The Universal Transformer applies a shared transformation across depths.
Adaptive computation time allows different positions to finish at different
depths. This establishes the architectural idea in an encoder–decoder
setting, with algorithmic, language-understanding, and translation tests.
[Universal Transformers](https://arxiv.org/pdf/1807.03819)

## geiping2025-huginn

Huginn puts recurrence between an input stack and a readout stack. It samples
the unroll length during training and truncates the backward pass to eight
steps. This teaches a range of latent budgets. At inference, successive-logit
KL is an optional stopping signal. The same-data fixed-depth twin in Table 4
controls tokens and recipe, with training computation varying across arms.
[Huginn, §§3, 5–6](https://arxiv.org/html/2502.05171)

## prairie2026-parcae

Parcae introduces a parameterization for the reinjection of the block state to
stabilize recurrence. Its fixed-training-FLOP sweep varies recurrence and
tokens within the same architecture at 140M and 370M. It is evidence about
budget allocation within that family. [Parcae, §5.2](https://arxiv.org/html/2604.12946#S5.SS2)

## mathur2026-fpsa

FPSA spends each extra pass revising which tokens read which fixed values.
The first query and key projections see the layer input. Subsequent passes
project from the attention state. The authors report a benefit from this
choice on four puzzle tasks under a shared compute ceiling. Their follow-up
retains a position-specific input at every pass, which changes the fixed
points available to the model. [Reading and derivation](../related-work/readings/mathur2026-fpsa.md) · [Extract](../related-work/extract/mathur2026-fpsa/mathur2026-fpsa.md)
