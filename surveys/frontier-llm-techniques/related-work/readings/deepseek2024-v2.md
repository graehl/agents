**Source:** *DeepSeek-V2: A Strong, Economical, and Efficient Mixture-of-Experts Language Model* — [PDF](https://arxiv.org/pdf/2405.04434) · [arXiv](https://arxiv.org/abs/2405.04434)

## 2026-12-01

- **Contributing-model:** 4-neon
- **Purpose:** Ground the Multi-Head Latent Attention (MLA) concept page (formulation, weight absorption, decoupled RoPE, KV-cache reduction, and controlled ablations) for `surveys/frontier-llm-techniques/`.
- **Coverage read:** Abstract, Section 1 (Introduction), Section 2.1 (MLA), Section 3.1.2–3.1.4 (Hyper-parameters, Infrastructures, Long Context Extension), Section 3.2.3 (Training and Inference Efficiency), Section 5 (Conclusion & Limitations), Appendix B.1 (DeepSeek-V2-Lite), Appendix C (Full Formulas of MLA), and Appendix D (Ablation of Attention Mechanisms: D.1 MHA/GQA/MQA, D.2 MLA vs. MHA) (`extract/deepseek2024-v2/html/2405.04434.md:1-215,293-335,645-660,1432-1450,1686-1715,2004-2160`).

### Claims and verified numbers

- **Low-rank KV joint compression (Section 2.1.2, Appendix C, `extract/deepseek2024-v2/html/2405.04434.md:141-169,2004-2026`):**
  - Compresses keys and values jointly into a single latent vector \(\mathbf{c}_t^{KV} = W^{DKV}\mathbf{h}_t \in \mathbb{R}^{d_c}\) with \(d_c \ll n_h d_h\), recovering \(\mathbf{k}_t^C = W^{UK}\mathbf{c}_t^{KV}\) and \(\mathbf{v}_t^C = W^{UV}\mathbf{c}_t^{KV}\) (`:147-155`).
  - Also compresses queries \(\mathbf{c}_t^Q = W^{DQ}\mathbf{h}_t \in \mathbb{R}^{d_c'}\) solely to reduce training activation memory (does not shrink KV cache) (`:157-168`). Note: DeepSeek-V2-Lite (15.7B/2.4B active) omits query compression (`:1692`).
  - **Weight absorption during inference:** By associativity of matrix multiplication, \(W^{UK}\) is absorbed into \(W^{UQ}\) (or \(W^Q\)) and \(W^{UV}\) is absorbed into \(W^O\), so \(\mathbf{k}_t^C\) and \(\mathbf{v}_t^C\) need not be materialized during generation (`:155,2026`).
- **Decoupled RoPE (Section 2.1.3, `extract/deepseek2024-v2/html/2405.04434.md:170-190`):**
  - Standard RoPE breaks absorption because the position-dependent rotation matrix sits between \(W^Q\) and \(W^{UK}\) and does not commute (`:172`).
  - Solution: concatenate per-head RoPE queries \(\mathbf{q}_{t,i}^R = \operatorname{RoPE}(W^{QR}\mathbf{c}_t^Q) \in \mathbb{R}^{d_h^R}\) and a single **shared** RoPE key \(\mathbf{k}_t^R = \operatorname{RoPE}(W^{KR}\mathbf{h}_t) \in \mathbb{R}^{d_h^R}\) onto \(\mathbf{q}_{t,i}^C\) and \(\mathbf{k}_{t,i}^C\), scaling logits by \(\sqrt{d_h + d_h^R}\) (`:174-189`).
  - **Total KV cache per token:** \((d_c + d_h^R)l\) elements (`:189,200`). With DeepSeek-V2 settings (\(l=60, d=5120, n_h=128, d_h=128, d_c=512=4d_h, d_c'=1536, d_h^R=64=d_h/2\); `:202,305`), KV cache is \(\frac{9}{2}d_h l\) elements/token — equal to GQA with `2.25` groups (`:200-202`).
  - **Stability engineering:** Additional RMSNorm layers are placed after the compressed latent vectors \(\mathbf{c}_t^Q, \mathbf{c}_t^{KV}\) plus scaling factors at width bottlenecks to stabilize training (`:305`).
- **Controlled attention ablations (Appendix D, `extract/deepseek2024-v2/html/2405.04434.md:2028-2158`):**
  - **D.1 (7B dense, 1.33T tokens, param-matched via layer count; Table 8, `:2032-2083`):** MHA (6.9B) outperforms GQA-8 (6.9B) and MQA (7.1B) across all 4 benchmarks: BBH `37.0` vs. `35.6` / `33.2`; MMLU `45.2` vs. `41.2` / `37.9`; C-Eval `42.9` vs. `37.7` / `30.0`; CMMLU `43.5` vs. `38.4` / `34.6`.
  - **D.2 (MLA vs. MHA on MoE at two scales; Table 9, `:2087-2157`):**
    - *Small MoE (1.33T tokens, ~15.7–15.8B total, 2.4B vs. 2.5B active):* KV cache drops from `110.6K` to `15.6K` elements/token (`14%` of MHA). MLA beats MHA on BBH (`39.0` vs. `37.9`), MMLU (`50.0` vs. `48.7`), CMMLU (`53.4` vs. `52.3`), and trails slightly on C-Eval (`50.9` vs. `51.6`).
    - *Large MoE (420B tokens, ~247.4B vs. 250.8B total, 21.5B vs. 25.0B active):* KV cache drops from `860.2K` to `34.6K` elements/token (`4%` of MHA). MLA beats MHA on all 4 benchmarks: BBH (`50.7` vs. `46.6`), MMLU (`59.0` vs. `57.5`), C-Eval (`59.2` vs. `57.9`), CMMLU (`62.5` vs. `60.7`).
- **End-to-end system numbers (DeepSeek-V2 236B/21B active vs. DeepSeek 67B dense; `extract/deepseek2024-v2/html/2405.04434.md:14,313-328,646-655`):**
  - Pretrained on 8.1T tokens on H800 GPUs with 16-way zero-bubble PP, 8-way EP, ZeRO-1 DP, **no tensor parallelism**, and modified FlashAttention-2 (`:309-315`). Training cost drops `42.5%` (`172.8K` vs. `300.6K` H800 GPU hours per 1T tokens) (`:650`).
  - Long-context extension to 128K applies YaRN (\(s=40, \alpha=1, \beta=32\), modified \(\sqrt{t}=0.0707\ln s + 1\)) specifically to the decoupled key \(\mathbf{k}_t^R\), trained for 1000 steps at 32K (`:325-327`).
  - Serving on 8× H800 with FP8 weights + 6-bit average KV quantization achieves `93.3%` smaller KV cache, `>50K tok/s` generation throughput (`5.76×` DeepSeek 67B), and `>100K tok/s` prompt throughput (`:14,654`).

### What it means for frontier LLM architecture design

- **Breaks the MHA-vs-GQA quality–memory frontier:** MLA achieves MHA-or-better quality at an MQA/GQA-2.25 KV-cache footprint, allowing 128+ heads and 128K contexts without collapsing batch size during serving.
- **Training/serving duality:** Training runs in unabsorbed MHA-like form (compatible with FlashAttention-2 with asymmetric QK/V head dims `192` vs. `128`), while decode runs in absorbed MQA-like form against the `576`-dim cached vector \([\mathbf{c}_t^{KV}; \mathbf{k}_t^R]\).
- **Requires latent RMSNorms:** Low-rank bottlenecks perturb layer output scales, making post-compression RMSNorms (`:305`) a load-bearing part of the recipe rather than an optional detail.

### What the paper does NOT show

- **No direct controlled MLA vs. GQA ablation at equal KV-cache budget:** Appendix D.1 compares MHA/GQA/MQA on 7B dense (`:2032`), while Appendix D.2 compares MLA only against MHA on MoE (`:2087`). GQA is never placed in Table 9.
- **Headline 93.3% KV reduction and 5.76× throughput are confounded:** They compare a 236B/21B-active MoE + MLA + FP8 + 6-bit KV quantization against a 67B dense model (GQA-8) (`:14,654`); MLA's isolated serving speedup over GQA at matched model size is not reported.
- **No tensor-parallelism (TP) or kernel-level decode analysis:** DeepSeek-V2 avoids TP in training (`:313`) and does not analyze the TP weight-duplication / absorbed-matrix memory overhead or FlashMLA kernel design required when sharding MLA across GPUs.
- **Asymmetric attention head dims in training:** Decoupled RoPE yields Q/K head dim `192` vs. V head dim `128`, requiring custom FlashAttention-2 modifications (`:313`) rather than stock kernels.
- **Large MoE ablation (Table 9) is undertrained:** Only 420B tokens on a 250B MoE (`:2087`), and MLA has 3.5B fewer active parameters (`21.5B` vs. `25.0B`) yet still wins — leaving open whether MLA's quality edge over MHA comes from regularization, decoupled RoPE, or latent RMSNorms (which MHA did not have).

### Leads worth fetching

- **DeepSeek-AI (2024/2025)**, *DeepSeek-V3 Technical Report* (arXiv:2412.19437) — scaled MLA (671B/37B active, \(d=7168\)) and FP8/inference details.
- **Zadouri et al. (2025)**, *Hardware-Efficient Attention for Fast Decoding* (arXiv:2505.21487) — Grouped Latent Attention (GLA), directly addressing MLA's TP/parallelism bottlenecks.
- **FlashMLA (DeepSeek open-source kernel)** — Hopper/Blackwell kernel implementation for absorbed MLA decode.
