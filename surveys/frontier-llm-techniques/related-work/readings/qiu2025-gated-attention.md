**Source:** *Gated Attention for Large Language Models: Non-linearity, Sparsity, and Attention-Sink-Free* — [PDF](https://arxiv.org/pdf/2505.06708) · [arXiv](https://arxiv.org/abs/2505.06708)

## 2026-12-01

- **Contributing-model:** 4-neon
- **Purpose:** Ground the gated-attention concept page for the frontier LLM techniques survey (`surveys/frontier-llm-techniques/`).
- **Coverage read:** Full paper (`extract/qiu2025-gated-attention/html/2505.06708.md:1-891`, including Abstract, Sections 1–6, Tables 1–6, Limitations, and Appendix A.1–A.5).

### Claims and verified numbers

- **Mechanism & exact placement:** Applies a query-dependent, head-specific, multiplicative sigmoid gate directly after Scaled Dot-Product Attention (SDPA) output (`G1`, before \(W_O\)): \(Y' = Y \odot \sigma(XW_\theta)\), where \(X\) is the pre-norm hidden state (`extract/qiu2025-gated-attention/html/2505.06708.md:103-113`). Wall-time latency overhead is reported as \(<2\%\) (`extract/qiu2025-gated-attention/html/2505.06708.md:121`).
- **MoE 15A2B ablation (400B tokens, GQA \(q=32, k=4, d_k=128\), 128 experts top-8, LR \(2\times 10^{-3}\), bsz 1024; Table 1, `extract/qiu2025-gated-attention/html/2505.06708.md:121,127-304,312`):**
  - Baseline (0M added): Avg PPL `6.026`, HellaSwag `73.07`, MMLU `58.79`, GSM8k `52.92`, C-Eval `60.26` (`:145-153`).
  - Parameter-matched / parameter-expanding baselines: \(k=8\) (+50M) PPL `5.979`, MMLU `59.78` (`:155-163`); \(q=48\) (+201M) PPL `5.953`, MMLU `58.45` (`:165-173`); +4 experts (+400M) PPL `5.964`, MMLU `58.84`, C-Eval `63.19` (`:175-183`).
  - **SDPA Elementwise `G1` (sigmoid, +201M):** PPL `5.761` (\(-0.265\)), HellaSwag `74.64`, MMLU `60.82` (\(+2.03\)), GSM8k `55.27` (\(+2.35\)), C-Eval `62.20` (`:187-195`).
  - **SDPA Headwise `G1` (sigmoid, +1.6M):** PPL `5.792`, HellaSwag `74.50`, MMLU `60.05`, GSM8k `54.44`, C-Eval `62.61` (`:239-247`) — retains most of the gain for \(<0.01\%\) extra parameters.
  - **Other positions (elementwise sigmoid):** `G2` after \(V\) (+25M) PPL `5.820`, MMLU `59.17`, GSM8k `53.97` in Tables 1 & 3 (`:197-205,508`) [note: Table 4 lists `51.33` at `:568`]; `G3` after \(K\) (+25M) PPL `6.016`; `G4` after \(Q\) (+201M) PPL `5.981`; `G5` after \(W_O\) (+100M) PPL `6.017` (`:207-235`).
  - **Head-shared, additive, and activation ablations at `G1`:** Head-shared sigmoid (+201M) degrades to PPL `5.801`, MMLU `60.06`, GSM8k `53.15` (`:261-269`); Additive SiLU (+201M) PPL `5.821`, MMLU `60.06`, GSM8k `53.30` (`:283-291`); Multiplicative SiLU (+201M) PPL `5.822`, MMLU `60.49`, GSM8k `54.59` (`:295-303`).
- **Dense 1.7B parameter-matched scaling & LR stability (FFN width reduced to hold parameter count constant; Table 2, `extract/qiu2025-gated-attention/html/2505.06708.md:320-490`):**
  - 28L, 400B tokens, bsz 1024, LR \(4\times 10^{-3}\): Baseline PPL `7.499`, MMLU `50.21`, HumanEval `28.66` vs. SDPA Elementwise `G1` PPL `7.404`, MMLU `51.15`, HumanEval `29.27` (`:340-358`).
  - 28L, **3.5T tokens**, bsz 2048, LR \(4.5\times 10^{-3}\): Baseline PPL `6.180`, HumanEval `34.15`, MMLU `59.10`, GSM8k `69.07` vs. SDPA Elementwise `G1` PPL `6.130`, HumanEval `37.80`, MMLU `59.61`, GSM8k `70.20` (`:360-380`), with nearly eliminated loss spikes (`:29,490`).
  - 48L, 400B tokens, bsz 1024: at LR \(8\times 10^{-3}\), Baseline collapses to PPL `9.195` (MMLU `44.28`); Baseline + Sandwich Norm recovers to PPL `7.407` (MMLU `52.07`, matching baseline at LR \(4\times 10^{-3}\)'s `7.421`); SDPA Elementwise `G1` at LR \(8\times 10^{-3}\) achieves PPL `7.325`, MMLU `54.47`, GSM8k `36.62` (vs. `32.98` baseline at LR \(4\times 10^{-3}\)) (`:382-443`).
  - 48L, 1T tokens, bsz 4096: Baseline diverges at LR \(8\times 10^{-3}\); at LR \(5.3\times 10^{-3}\) Baseline gets PPL `7.363`, MMLU `54.44`, GSM8k `32.22` vs. SDPA Elementwise `G1` PPL `7.101`, MMLU `55.70`, GSM8k `36.69`; at LR \(8\times 10^{-3}\), `G1` reaches PPL `7.078`, MMLU `56.47`, GSM8k `39.73` (`:445-485`).
- **Two mechanistic factors (Sections 4.1–4.3, Tables 3–4, `extract/qiu2025-gated-attention/html/2505.06708.md:498-611`):**
  1. **Non-linearity between \(W_V\) and \(W_O\):** Because \(W_V^k W_O^k\) collapses into a single low-rank linear map (\(d_k < d_{\text{model}}\), compounded by GQA sharing \(W_V\)), inserting any non-linearity at `G1` or `G2` helps: per-head RMSNorm at `G1` (0 extra params) drops PPL from `6.026` to `5.847` (`:506-510,516-546`); bare SiLU at `G1` drops PPL to `5.975` (`:511`); removing SiLU from additive gating degrades PPL from `5.821` to `5.882` (`:509,512,548`). `G5` after \(W_O\) does not break \(W_V^k W_O^k\) and gives negligible gain (`6.017`, `:546`).
  2. **Query-dependent, head-specific sparsity & attention-sink elimination:** Mean gating scores are `0.116` for SDPA Elementwise `G1` and `0.172` for SDPA Headwise `G1` (`:565-566`). First-token attention share (`F-Attn`) drops from `46.7%` (Baseline, layer-21 peak `83%`) to `4.8%` (`G1` Elementwise, layer-21 `4%`) and `7.3%` (`G1` Headwise); mean max hidden-state activation (`M-Act`) drops from `1053` to `94` (`G1` Elementwise) and `98` (`G1` Headwise) (`:95,564-566`). Restricting sparsity via \(\text{NS-sigmoid}(x)=0.5+0.5\sigma(x)\) (`Gate Score 0.653`) restores both massive activations (`M-Act 892`) and attention sinks (`F-Attn 0.451`) and degrades PPL to `5.900` (`:570,592-602`). Value gating `G2` reduces `M-Act` (`125`) but leaves attention sinks (`F-Attn 0.297`), showing massive activations are not necessary for attention sinks (`:568,608`).
- **Long-context extrapolation (RULER, 3.5T-token 1.7B dense extended to 32k via 80B tokens + RoPE base \(10\text{k}\to 1\text{M}\), then training-free YaRN to 128k; Table 5, `extract/qiu2025-gated-attention/html/2505.06708.md:614-665`):**
  - Within 32k (pre-YaRN): `G1` edges out Baseline (`90.56` vs. `88.89` at 4k; `79.77` vs. `79.50` at 32k).
  - After YaRN to 128k: Baseline collapses at 32k (`37.94`, \(-41.56\)), 64k (`37.51`), 128k (`31.65`); `G1` retains `72.88` (\(-6.89\)) at 32k, `66.60` at 64k (\(+29.09\)), and `58.82` at 128k (\(+27.17\)) (`:646-660`).
- **Switch Head confound check (Appendix A.1, Table 6, `extract/qiu2025-gated-attention/html/2505.06708.md:754-773`):** `Switch v, 1top1` (single expert = `G2` headwise sigmoid gate) achieves PPL `5.808` and MMLU `59.32`, outperforming multi-expert `Switch kv, 8top8` (`5.847`, `59.17`) and `Switch v, 8top2` (`5.870`, `59.10`), showing much of SwitchHead's reported gain comes from sigmoid gating itself.

### What it means for frontier LLM architecture design

- **Low-cost default upgrade to GQA/softmax attention:** Headwise sigmoid `G1` adds only \(n_{\text{heads}} \cdot d_{\text{model}}\) parameters per layer (~1.6M on a 15B MoE) and \(<2\%\) wall-time overhead while delivering lower PPL, cleaner loss curves, higher safe learning rates, and far better YaRN long-context extrapolation. Elementwise `G1` adds more parameters (~201M on 15A2B) for a further small PPL/benchmark lift.
- **Architectural attribution hygiene:** Any attention architecture that bundles an output gate (e.g., SwitchHead, NSA, Forgetting Transformer, RetNet, Gated DeltaNet) should be ablated against a `G1`-gated standard softmax baseline to separate gating gains from routing/sparsity/recurrence gains.
- **Decouples stability from sandwich norm:** Unlike sandwich norm (which prevented divergence at LR \(8\times 10^{-3}\) without improving quality over LR \(4\times 10^{-3}\)), `G1` turns higher LR into real downstream gains, though Appendix A.5 (`:891`) notes that naive residual clipping fails at LR \(8\times 10^{-3}\), so activation magnitude alone does not explain stability.

### What the paper does NOT show

- **No frontier-scale (>15B total / >2.5B active) validation:** Largest models are 15B MoE (2.54B active, 400B tokens) and 1.7B dense (up to 3.5T tokens). Whether the PPL/MMLU gains and sink-free property persist at 70B–600B scale is untested here.
- **No direct comparison against QK-Norm or modern sink-mitigation baselines:** Table 2 compares against sandwich norm (`:405`), not QK-Norm (standard in Qwen3 / Gemma 2–3), softmax-off-by-one, or Softpick (`:677`) under the same compute budget.
- **No interaction with MLA or FlashAttention kernel fusion:** All experiments use GQA (`:121`); interaction with MLA's absorbed inference path (where `G1` sits between \(W^{UV}\) and \(W^O\) or before \(W^{UV}\)) is unexamined.
- **RULER extrapolation tested only with training-free YaRN on 1.7B dense:** No post-YaRN fine-tuning comparison and no long-context evaluation on the 15B MoE.
- **Minor internal table inconsistencies:** Table 1/Table 3 list `v Elementwise G2` GSM8k as `53.97` (`:204,508`) while Table 4 lists `51.33` (`:568`); Table 1 lists `v Headwise G2` as `+0.2M` params (`:252`) while Table 6 lists equivalent `Switch v, 1top1` as `+3M` (`:769`).

### Leads worth fetching

- **Bondarenko et al. (2023)**, *Quantizable Transformers: Removing Outliers by Helping Attention Heads Do Nothing* (NeurIPS 2023) — closest prior work on softmax gating removing attention sinks/outliers (`:673,690`).
- **Lin et al. (2025)**, *Forgetting Transformer: Softmax Attention with a Forget Gate* (arXiv:2503.02130) — concurrent output-gated softmax attention (`:673,716`).
- **Zuhri et al. (2025)**, *Softpick: No Attention Sink, No Massive Activations with Rectified Softmax* (arXiv:2504.20966) — competing sink-free attention baseline (`:677,748`).
- **Gu et al. (2024)**, *When Attention Sink Emerges in Language Models: An Empirical View* (arXiv:2410.10781) — mechanistic baseline for attention-sink emergence (`:677,708`).
