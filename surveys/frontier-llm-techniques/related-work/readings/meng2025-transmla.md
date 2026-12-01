**Source:** *TransMLA: Multi-Head Latent Attention Is All You Need* — [PDF](https://arxiv.org/pdf/2502.07864) · [arXiv](https://arxiv.org/abs/2502.07864)

## 2026-12-01

- **Contributing-model:** 4-neon
- **Purpose:** Ground the MLA expressivity proof (GQA \(\subset\) MLA) and post-training GQA/MHA-to-MLA conversion methods for `surveys/frontier-llm-techniques/`.
- **Coverage read:** Full main text (Abstract, Sections 1–6, Table 1, Figures 1–5), Appendix A (Expressive Power Proof, Proposition 1), Appendix E (Fine-tuning settings, Tables 2–3), and Appendix F (vLLM Benchmark, Table 4) (`extract/meng2025-transmla/html/2502.07864.md:1-668,670-825,1186-1375`).

### Claims and verified numbers

- **Expressivity hierarchy proof (Proposition 1, Appendix A, `extract/meng2025-transmla/html/2502.07864.md:678-819`):**
  - At equal KV-cache size (\(2gd\) elements/token/layer) and equal query head count \(h\), the core projection expressiveness satisfies \(\text{GQA} < \text{MLA}_{\text{Factorized}} < \text{MQA}\) (`:680,692`).
  - **GQA \(\subset\) \(\text{MLA}_{\text{Factorized}}\):** Setting \(r_{kv}=2gd\), \(W^{DKV} = [W^K; W^V]\), and block-identity selector matrices for \(W^{UK}_i, W^{UV}_i\) exactly reproduces any GQA layer (`:715-727`). Because general MLA learns dense \(W^{UK}, W^{UV}\) rather than sparse selectors, it produces \(h\) distinct key/value projections instead of \(g\) replicated ones (`:778`).
  - **\(\text{MLA}_{\text{Factorized}} < \text{MQA}\):** Absorbing \(W^{UK}_i\) into \(W^Q_i\) and \(W^{UV}_i\) into \(W^O\) rewrites \(\text{MLA}_{\text{Factorized}}\) as an MQA layer over a shared \(2gd\)-dim key/value vector \(\mathbf{c}_j^{KV}\) (`:729-770`). The bilinear interaction matrix \(\mathbf{x}_t^\top M_i \mathbf{x}_j\) has rank at most \(d\) in \(\text{MLA}_{\text{Factorized}}\) vs. at most \(2gd\) in unconstrained MQA of head dim \(2gd\) (`:782-786`).
  - **Decoupled RoPE extension (Appendix A.3):** Full MLA decomposes the logit into content \((\mathbf{q}_{t,i}^C)^\top \mathbf{k}_{j,i}^C\) (\(\text{MLA}_{\text{Factorized}}\)) plus positional \((\mathbf{q}_{t,i}^R)^\top \mathbf{k}_j^R\) (MQA), both at least as expressive as GQA (`:788-818`).
- **TransMLA conversion pipeline (Section 4, `extract/meng2025-transmla/html/2502.07864.md:155-246`):**
  1. **Head merging (`:169-186`):** Concatenate all \(g\) KV heads into one \(2gd\)-dim latent with block-identity \(W^{UK}_i, W^{UV}_i\).
  2. **RoRoPE + FreqFold (`:188-228`):** Proves that applying the same orthogonal matrix \(\mathbf{U}_l \in \mathbb{R}^{g\times g}\) to both real \((2l-1)\) and imaginary \((2l)\) components of the \(l\)-th RoPE frequency across all heads leaves RoPE inner products strictly invariant (`:213-223`). Running activation-based PCA per frequency concentrates positional energy into the first head (`RoRoPE`), and grouping adjacent similar-frequency pairs (`4D FreqFold`) concentrates it further before dropping RoPE on the remaining heads (`:225-228,543-561`). On LLaMA-3-8B WikiText-2 at 90% RoPE removal, `RoRoPE + 4D-FreqFold` keeps log-PPL \(\approx 2\) vs. MHA2MLA's \(\approx 6\) (`:561`).
  3. **Balanced KV (BKV) joint PCA (`:229-245,563-583`):** Because \(\|K_{\text{NoPE}}\|_2 \gg \|V\|_2\), naive joint PCA loses value information; rescaling \(W^{DK}_{\text{NoPE}}\) by \(1/\alpha\) and \(W^{UK}\) by \(\alpha = \mathbb{E}[\|W^{DK}_{\text{NoPE}}\mathbf{x}\|_2]/\mathbb{E}[\|W^{DV}\mathbf{x}\|_2]\) is output-invariant and improves joint low-rank PCA (`:233-245`).
- **Benchmark recovery vs. MHA2MLA (Table 1, 6-benchmark average: MMLU, ARC, PIQA, HellaSwag, OBQA, WinoGrande; `extract/meng2025-transmla/html/2502.07864.md:253-537`):**
  - **SmolLM-1.7B** (orig Avg `55.90`, `:269-278`):
    - Training-free (`0` tokens) at `-68.75%` / `-81.25%` / `-87.50%` KV mem: TransMLA `51.95` / `47.73` / `44.12` (`:339-368`) vs. MHA2MLA `40.97` / `37.14` / `34.01` (`:280-307`).
    - Post-finetuning: TransMLA beats MHA2MLA-6B with much less data — `55.24` (300M tokens, `-68.75%`), `54.78` (700M, `-81.25%`), `54.01` (1B, `-87.50%`) (`:370-398`) vs. MHA2MLA's `54.76` / `54.65` / `53.61` at 6B tokens (`:309-337`).
  - **LLaMA-2-7B** (orig Avg `59.85`, `:400-409`):
    - Training-free (`0` tokens): at `-68.75%` KV mem, TransMLA drops only `1.65` pts (`58.20`) vs. MHA2MLA's `21.95`-pt drop (`37.90`, paper text says `21.85%` at `:41`) (`:411-420,472-481`). At `-87.50%` / `-92.97%`, TransMLA gets `51.19` / `43.26` (`:483-499`).
    - Post-finetuning: TransMLA reaches `59.82` (500M tokens, `-68.75%`), `59.36` (3B, `-87.50%`), and `58.68` (6B, `-92.97%`, vs. `59.85` orig) (`:501-529`); MHA2MLA reaches `59.51` / `59.61` / `58.96` at 6B tokens (`-68.75%` / `-81.25%` / `-87.50%`, `:442-470`).
- **vLLM inference throughput (LLaMA-2-7B converted at `-92.97%` KV cache, DeepSeek-compatible Absorb path; Section 5.4, Appendix F Table 4, `extract/meng2025-transmla/html/2502.07864.md:585-611,1272-1370`):**
  - 165.2 TFLOPS / 24GB GPU: at 8K context (4K in + 4K out, 100 reqs), `832.69` vs. `85.80` tok/s (`9.70×` in Table 4, `:1337-1342`; up to `10.6×` reported in Figure 5/text, `:9,591`); at 16K context, LLaMA-2-7B OOMs while TransMLA sustains `414.41` tok/s (`:1349,1354`).
  - 312 TFLOPS / 40GB GPU: at 8K, `1118.18` vs. `218.51` tok/s (`5.12×`); at 32K, `243.81` vs. `38.32` tok/s (`6.36×`) (`:1338-1367`).
  - 320 TFLOPS / 64GB GPU: at 8K, `870.15` vs. `216.66` tok/s (`4.02×`); at 32K, `278.09` vs. `55.69` tok/s (`4.99×`) (`:1339-1368`).

### What it means for frontier LLM architecture design

- **Theoretical justification for MLA over GQA:** Proposition 1 formalizes why MLA outperforms GQA at equal KV-cache size: GQA is a sparse, block-identity-constrained special case of MLA, whereas MLA uses dense up-projections to synthesize \(h\) distinct head subspaces from the same latent cache.
- **Migration path without from-scratch pretraining:** Organizations with GQA/MHA checkpoints can convert to DeepSeek-compatible MLA (supporting vLLM/SGLang Absorb kernels) with 0.5B–6B recovery tokens instead of trillions, provided RoPE is concentrated via RoRoPE + FreqFold and K/V norms are balanced before joint PCA.

### What the paper does NOT show

- **Main benchmarks and speedups test MHA, not GQA:** Both Table 1 models (SmolLM-1.7B and LLaMA-2-7B) and the vLLM benchmark (LLaMA-2-7B) are **MHA** models (`32` KV heads), despite the abstract/intro framing of "10.6x speedup compared to the original GQA models" (`:41`; Section 5.4 at `:589` correctly says "relative to the original MHA model"). The only GQA model tested is LLaMA-3-8B, and only on WikiText-2 perplexity/norm plots (Figures 3–4, `:543-583`) — no GQA downstream benchmark recovery or GQA-vs-TransMLA serving speedup is shown.
- **Expressivity proof caveats (Appendix A, `:682,818`):** Proposition 1 omits query compression (\(W^{DQ}, W^{UQ}\)) used in full DeepSeek MLA, ignores RoPE in the core inequality, and holds KV cache constant while allowing MLA **more parameters** (\(W^{UK}, W^{UV}\)) than GQA.
- **No long-context quality evaluation after conversion:** Despite claiming 16K–32K serving speedups (`:1278-1370`), no long-context retrieval/RULER/NIAH evaluation is run to verify whether dropping RoPE from 31/32 heads (via RoRoPE + FreqFold) preserves long-context positional precision.
- **Table 1 / prose minor discrepancy:** Abstract/intro cite `21.85%` drop for MHA2MLA on LLaMA-2-7B (`:41`), whereas Table 1 gives `59.85 - 37.90 = 21.95` (`:403,414`). Table 4 at 8K on 24GB gives `832.69 / 85.80 = 9.70×` (`:1337-1342`) vs. `10.6×` in Figure 5/abstract (`:9,591`), likely reflecting the Full-rank vs. Low-rank Q variants plotted in Figure 5.

### Leads worth fetching

- **Ji et al. (2025)**, *MHA2MLA: Towards Economical Inference: Enabling DeepSeek's Multi-Head Latent Attention in Any Transformer-based LLMs* (arXiv:2502.14837) — concurrent conversion baseline (`:51,643`).
- **Zadouri et al. (2025)**, *Hardware-Efficient Attention for Fast Decoding* (arXiv:2505.21487) — Grouped Latent Attention (GLA) (`:47,644`).
- **Zhang et al. (2025)**, *Tensor Product Attention Is All You Need* (arXiv:2501.06425) — alternative dynamic low-rank KV factorization (`:47,645`).
