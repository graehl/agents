# Gated Attention (Post-SDPA Sigmoid Gating)

> **Grounding:** Grounded (fetch+read of primary full-text extract).  
> **Primary source:** [Qiu et al. (2025)](https://arxiv.org/html/2505.06708) ([PDF](https://arxiv.org/pdf/2505.06708)) · Reading note: [`qiu2025-gated-attention.md`](../related-work/readings/qiu2025-gated-attention.md)

## Mechanism

Standard multi-head (or grouped-query) softmax attention applies two consecutive linear projections to each token's value representation—\(W_V^k\) and the \(k\)-th head slice \(W_O^k\) of the output projection—which collapse algebraically into a single low-rank linear map \(W_V^k W_O^k\) of rank at most \(d_k < d_{\text{model}}\). **Post-SDPA Gated Attention (`G1`)** inserts a query-dependent, head-specific, multiplicative sigmoid gate directly after Scaled Dot-Product Attention (SDPA) and before \(W_O\):

\[
Y' = Y \odot \sigma(X W_\theta), \qquad O = Y' W_O
\]

where \(Y = \operatorname{Concat}(\text{head}_1, \dots, \text{head}_q) \in \mathbb{R}^{n \times q d_k}\) is the concatenated SDPA output, \(X \in \mathbb{R}^{n \times d_{\text{model}}}\) is the pre-norm hidden state of the current (query) token, and \(\sigma(\cdot)\) is the logistic sigmoid.

### Design axes

- **Placement (`G1` vs. `G2`–`G5`):** Only gates placed *between* \(W_V\) and \(W_O\)—after SDPA (`G1`) or after the value projection (`G2`)—break the low-rank \(W_V^k W_O^k\) bottleneck. Gating after \(K\) (`G3`), \(Q\) (`G4`), or \(W_O\) (`G5`) yields negligible PPL gains. `G1` beats `G2` because its gate score is **query-dependent** (computed from \(X_i\)) rather than key/value-dependent (computed from \(X_j\)), allowing each query token to filter irrelevant retrieved context.
- **Granularity (Elementwise vs. Headwise) and Head-Specificity:**
  - *Elementwise `G1`* outputs a gate tensor of shape \(n \times q \times d_k\) (\(q d_k d_{\text{model}}\) extra params/layer, e.g. `+201M` on a 15A2B MoE).
  - *Headwise `G1`* outputs one scalar per head of shape \(n \times q\) (\(q d_{\text{model}}\) extra params/layer, e.g. `+1.6M` on 15A2B, \(<0.01\%\) total params) and retains ~88% of the PPL reduction and most downstream gains.
  - *Head-shared `G1`* (averaging gate scores across heads to shape \(n \times d_k\)) underperforms even scalar headwise `G1`, confirming that **head-specific** modulation is load-bearing.
- **Activation & composition:** Multiplicative sigmoid outperforms multiplicative SiLU, additive SiLU, and non-sparse \(\text{NS-sigmoid}(x) = 0.5 + 0.5\sigma(x)\), because standard sigmoid produces strongly sparse scores (mean `0.116` elementwise, `0.172` headwise) concentrated near `0`.

## Graded Effectiveness Claims

| Claim | Grade | Baseline, Benchmark & Regime |
|---|---|---|
| Post-SDPA sigmoid gating (`G1`) reduces language-modeling PPL and improves downstream benchmarks over parameter-matched GQA | `single-source` | vs. GQA (\(q=32, k=4\)) and parameter-expanded baselines (\(+k\), \(+q\), \(+4\) experts) on 15A2B MoE (400B tokens): Elementwise `G1` (`+201M`) drops PPL `6.026 → 5.761` (\(-0.265\)), MMLU `58.79 → 60.82` (\(+2.03\)), GSM8k `52.92 → 55.27` (\(+2.35\)); Headwise `G1` (`+1.6M`) reaches PPL `5.792`, MMLU `60.05`, GSM8k `54.44`. Wall-time overhead \(<2\%\). |
| `G1` persists at 3.5T-token scale on dense models (parameter-matched via narrower FFN) | `single-source` | vs. 28L 1.7B dense GQA trained on 3.5T tokens (bsz 2048, LR \(4.5\times 10^{-3}\)): PPL `6.180 → 6.130`, HumanEval `34.15 → 37.80`, MMLU `59.10 → 59.61`, GSM8k `69.07 → 70.20`, with nearly eliminated loss spikes. |
| `G1` stabilizes deep/high-LR/large-batch training and converts higher LR into quality gains | `single-source` | Elementwise `G1` vs. 48L 1.7B dense GQA and Sandwich Norm: at LR \(8\times 10^{-3}\) (bsz 1024, 400B tokens), baseline collapses (PPL `9.195`); Sandwich Norm stabilizes without beating LR \(4\times 10^{-3}\) (`7.407` vs. `7.421`); `G1` reaches PPL `7.325`, MMLU `54.47`, GSM8k `36.62` (vs. `32.98`). At bsz 4096 (1T tokens), baseline diverges at LR \(8\times 10^{-3}\) while `G1` achieves PPL `7.078`, MMLU `56.47`, GSM8k `39.73`. |
| Query-dependent, head-specific sparse `G1` eliminates attention sinks and massive activations | `single-source` (corroborated in encoder models by Bondarenko et al. 2023) | On 15A2B MoE test set: first-token attention share (`F-Attn`) drops `46.7% → 4.8%` (elementwise) and `7.3%` (headwise); peak layer-21 sink drops `83% → 4%`; mean max activation (`M-Act`) drops `1053 → 94` / `98`. Non-sparse `NS-sigmoid` restores both (`F-Attn 45.1%`, `M-Act 892`). |
| Eliminating attention sinks via `G1` improves training-free YaRN long-context extrapolation | `single-source` | 3.5T-token 1.7B dense extended to 32k (80B tokens, RoPE base 1M) then training-free YaRN to 128k on RULER: at 32k/64k/128k, baseline scores `37.94 / 37.51 / 31.65` vs. elementwise `G1` `72.88 / 66.60 / 58.82` (\(+27\) to \(+35\) pts). |

## Nearest Alternatives & Baseline Sensitivity

- **Per-head GroupNorm / RMSNorm after SDPA** (RetNet, Differential Transformer): Breaks \(W_V^k W_O^k\) non-linearity with ~0 parameters and captures ~68% of `G1`'s PPL gain (`6.026 → 5.847` vs. `5.761`), but does not supply query-dependent sparse filtering.
- **Sandwich Norm / QK-Norm:** Sandwich norm matches `G1`'s divergence prevention at LR \(8\times 10^{-3}\) on 48L 1.7B dense, but yields negligible quality gain over lower LR (`7.407` vs. `7.421`). Direct comparison against QK-Norm is missing.
- **Alternative sink-free mechanisms** (Softmax-off-by-one, Sigmoid attention, Softpick): Address softmax's sum-to-one constraint directly rather than via a post-SDPA gate; head-to-head comparisons at multi-trillion-token scale are not yet available.
- **Attribution confound in gated architectures:** Qiu et al. show that reducing SwitchHead to a single expert (`Switch v, 1top1`, equivalent to `G2` headwise sigmoid) outperforms multi-expert SwitchHead (`5.808` vs. `5.847` PPL), indicating that architectures combining routing/sparsity with output gates (SwitchHead, NSA, MoSA) must ablate against `G1`-gated standard attention.

## Negative / Caveated Findings

- **Gating at `G3` (\(K\)), `G4` (\(Q\)), or `G5` (post-\(W_O\)) is largely ineffective:** Adds 25M–201M parameters for \(\le 0.045\) PPL reduction and inconsistent or negative GSM8k deltas.
- **Massive activations are not necessary for attention sinks:** Value gating (`G2`) slashes `M-Act` (`1053 → 125`) yet leaves substantial first-token attention sinks (`F-Attn 29.7%`).
- **Residual clipping does not replicate `G1`'s LR stability:** Clipping attention/FFN outputs to `(-100, 100)` or `(-300, 300)` still diverges at LR \(8\times 10^{-3}\), showing that bounding residual magnitude alone is insufficient.
- **Open scope limits:** Unverified above 15B total / 2.5B active parameters, untested with MLA or QK-Norm, and RULER gains are shown only for training-free YaRN on 1.7B dense (within the native 32k training window, `G1` beats baseline by only `+0.27` to `+1.67` pts).
- **Post-hoc CPT grafting onto converged checkpoints fails naively:** Adding near-identity `G1` (\(b_\theta = +3.5\)) during short/medium continued pretraining does not spontaneously dislodge pretrained attention sinks (cross-entropy actively pushes \(b_\theta\) upward toward identity while sitting in the flat sigmoid tail \(\sigma'(3.5) \approx 0.028\); unregularized high `gate_lr` blows up `W_theta`; and even regularized L1 sparsity that reaches mean gate `0.20` can be absorbed by `W_O`/residual rescaling without clearing softmax sink mass or non-attention PTQ outliers).

## Adoption & Architecture Guidance

- **Where `G1` pays off most:**
  - **From-scratch pretraining** (co-adapts before attention sinks form; avoids the converged-basin trap of post-hoc CPT).
  - **Deep stacks, aggressive GQA, and MoE** — where \(W_V^k W_O^k\) rank sharing is tightest and deep-PreNorm training instability binds.
  - **Long-context / RoPE-YaRN extrapolation** — sink removal is the primary driver of the `31.65 → 58.82` 128k RULER lift, measured with elementwise `G1`.
  - **Activation-quantized inference (`W8A8` / `W4A8`)** — the ~10× `M-Act` reduction directly targets activation outliers (less relevant when per-channel weight-only `int8` is already lossless).
  - **Causal / autoregressive decoders** benefit most from sink elimination; bidirectional encoders still gain the \(W_V^k W_O^k\) nonlinearity and BOS/silence-frame sink relief.
- **Capacity vs. optimization cost:** At fixed parameter count (narrowed FFN), from-scratch elementwise `G1` scored better in the one 1.7B dense run at 3.5T tokens (PPL `6.180 → 6.130`, HumanEval `34.15 → 37.80`, MMLU `59.10 → 59.61`, GSM8k `69.07 → 70.20`) and **reduces optimization effort** (nearly eliminates loss spikes and converts 2× higher LR / larger batch sizes into better final quality, for `<2%` step-time overhead).
<!-- Settled (2026-12-05): the architecture comparisons below stand without
     fetched sources. Declined twice; do not raise their sourcing in review or
     open a gap for them. -->
- **Architectural relatives (do not conflate with `G1`):**
  - *Literal `G1`:* `Qwen3.5` (`Qwen3_5Attention`, doubled `q_proj` split into `(Q, gate)` with post-SDPA `sigmoid(gate)`).
  - *Partial nonlinearity without sparse query gating:* `Gemma 4` (`v_norm` = parameterless RMSNorm on \(V\), pre-SDPA; retains strong attention sinks); `Zipformer` (`NonlinAttention` branch \(O = (y \odot A(\tanh(s) \odot v)) W_O\), linear query gate \(y\) rather than sparse sigmoid); `Conformer` / `FastConformer` / `w2v-BERT` (GLU gating is in the conv module, not attention).

---

## qiu2025-gated-attention

- **Sources:** [arXiv HTML](https://arxiv.org/html/2505.06708) · [PDF](https://arxiv.org/pdf/2505.06708) · Reading note: [`../related-work/readings/qiu2025-gated-attention.md`](../related-work/readings/qiu2025-gated-attention.md)
- **Summary:** Systematic study by the Qwen team comparing 30+ attention-gating variants across 15A2B MoE (400B tokens) and 1.7B dense (up to 3.5T tokens) models. Establishes that a query-dependent, head-specific multiplicative sigmoid gate after SDPA (`G1`) is the dominant variant, acting through two separable mechanisms: (1) breaking the low-rank \(W_V^k W_O^k\) linear composition, and (2) introducing strong head-specific sparsity (mean gate score `0.116`–`0.172`) that eliminates first-token attention sinks (`46.7% → 4.8%`) and massive activations (`1053 → 94`). Demonstrates higher safe learning rates (`8e-3` on 48L 1.7B dense where baseline diverges) and large training-free YaRN extrapolation gains on RULER (`58.82` vs. `31.65` at 128k).
