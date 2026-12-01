**Source:** *Attention Residuals* — [PDF](https://arxiv.org/pdf/2603.15031) · [arXiv](https://arxiv.org/abs/2603.15031)

## 2026-12-01

- **Contributing-model:** 4-neon
- **Purpose:** Grounded read for the `frontier-llm-techniques` survey (`concepts/residual-topology.md`), covering AttnRes / Block AttnRes, PreNorm dilution, system overhead, and head-to-head comparison with mHC.
- **Extract caveat & coverage read:** The committed HTML-derived extract `extract/kimi2026-attnres/html/2603.15031.md` is truncated to 3 lines (`extract/kimi2026-attnres/html/2603.15031.md:1-3`) because arXiv's LaTeXML HTML (`2603.15031.html`, "Untitled Document") failed to render the paper body. This reading note is therefore grounded directly on the full 21-page primary PDF (`https://arxiv.org/pdf/2603.15031`, arXiv:2603.15031v1, 16 Mar 2026; §§1–7, Conclusion, Appendices A–B). Citations below reference PDF page and section numbers; `kimi2026-attnres` should be re-extracted from PDF via `related-work`.

### Core Mechanism and Claims

- **Diagnosis (PreNorm dilution & time–depth duality):** Standard PreNorm residuals \(\mathbf{h}_l = \mathbf{h}_{l-1} + f_{l-1}(\mathbf{h}_{l-1}) = \mathbf{h}_1 + \sum_{i=1}^{l-1} f_i(\mathbf{h}_i)\) accumulate all layer outputs with fixed unit weights, causing hidden-state norms to grow as \(\mathcal{O}(L)\), diluting each layer's relative contribution, forcing deeper layers to learn ever-larger outputs, and preventing selective retrieval of earlier layers (PDF p. 2 §1, p. 3 §2.1). The authors cast fixed/gated residual recurrences as depth-wise RNNs / linear attention, and propose depth-wise softmax attention (PDF p. 2–3 §§1, 3; p. 14–16 §§6.1–6.2).
- **Full Attention Residuals (Full AttnRes):** Replaces fixed summation with softmax attention over all preceding layer outputs \(\mathbf{v}_0 = \mathbf{h}_1\), \(\mathbf{v}_i = f_i(\mathbf{h}_i)\) for \(1 \le i \le l-1\) (treating each Attention and MLP sub-layer as a separate layer, so \(L = 2 L_b\); PDF p. 3–4 §3.1):
  \[
  \mathbf{h}_l = \sum_{i=0}^{l-1} \alpha_{i \to l} \mathbf{v}_i, \qquad
  \alpha_{i \to l} = \frac{\phi(\mathbf{w}_l, \mathbf{k}_i)}{\sum_{j=0}^{l-1} \phi(\mathbf{w}_l, \mathbf{k}_j)}, \qquad
  \phi(\mathbf{q}, \mathbf{k}) = \exp\!\left(\mathbf{q}^\top \text{RMSNorm}(\mathbf{k})\right),
  \]
  with \(\mathbf{k}_i = \mathbf{v}_i\) and a single learned pseudo-query vector \(\mathbf{w}_l \in \mathbb{R}^d\) per layer (initialized to zero so initial weights are uniform; PDF p. 4 §3.1, p. 8 §5). RMSNorm on keys prevents large-magnitude layers from dominating softmax. Cost per token: \(\mathcal{O}(L^2 d)\) arithmetic and \(\mathcal{O}(L d)\) memory/PP-communication under checkpointing and pipeline parallelism.
- **Block Attention Residuals (Block AttnRes):** Partitions \(L\) layers into \(N\) blocks of \(S = L/N\) layers. Within block \(n\), outputs accumulate via standard summation into a block summary \(\mathbf{b}_n = \sum_{j \in \mathcal{B}_n} f_j(\mathbf{h}_j)\) (with partial sum \(\mathbf{b}_n^{i-1}\) inside the current block). Across blocks, layer \(i\) in block \(n\) attends over \([\mathbf{b}_0, \mathbf{b}_1, \dots, \mathbf{b}_{n-1}]\) (for \(i=1\)) or \([\mathbf{b}_0, \dots, \mathbf{b}_{n-1}, \mathbf{b}_n^{i-1}]\) (for \(i \ge 2\)), where \(\mathbf{b}_0 = \mathbf{h}_1\) (PDF p. 4–5 §3.2, Fig. 2). Reduces memory and PP communication from \(\mathcal{O}(L d)\) to \(\mathcal{O}(N d)\); \(N \approx 8\) recovers most of Full AttnRes's gains.
- **Structured-matrix unification (§6.2, PDF p. 14–16):** Casts all residual variants as \(\mathbf{h}_l = \sum_{i=0}^{l-1} M_{i \to l} \mathbf{v}_i\) for a depth-mixing matrix \(M \in \mathbb{R}^{L \times L}\): standard residual is all-ones lower-triangular (1-semiseparable), Highway is 1-semiseparable stick-breaking, (m)HC with \(m\) streams is \(m\)-semiseparable depth-wise linear attention (\(M_{i \to l} = \beta_i^\top A_{i+1 \to l}^\times \alpha_l\)), Full AttnRes is dense rank-\(L\) softmax attention, and Block AttnRes has effective rank between \(N\) and \(N+S\).
- **Infrastructure & overhead (§4, PDF p. 5–8, Table 1, Appendix B):**
  - **Training (cross-stage caching under interleaved PP):** Caches previously received block summaries per physical rank across \(V\) virtual stages, cutting per-transition PP communication from \(\mathcal{O}(PV)\) to \(\mathcal{O}(P)\) (a \(V\times\) reduction). End-to-end training wall-clock overhead is negligible without PP and **\(<4\%\)** under PP (PDF p. 6–7 §4.1).
  - **Inference (two-phase computation + online softmax):** Because \(\mathbf{w}_l\) is input-independent, Phase 1 batches all \(S\) inter-block queries against cached blocks \([\mathbf{b}_0, \dots, \mathbf{b}_{n-1}]\) in one matmul; Phase 2 runs sequential intra-block attention over \(\mathbf{b}_n^{i-1}\) and merges via online softmax (Algorithm 1, PDF p. 7 §4.2).
  - **Per-token per-layer residual I/O (Table 1, typical \(L=128, N=8, S=16, m=4\); PDF p. 8):** Standard residual \(3d\); **Block AttnRes \((N/S + 5)d = 5.5d\)**; Full AttnRes (two-phase) \((S+N)d = 24d\); **mHC (\(m=4\)) \((8m+2)d + 2m^2 + 4m = 34d\)** (unfused; note mHC's paper fuses post+res to save \(4m d\) in one kernel, still substantially above \(5.5d\)).
  - **End-to-end inference latency overhead:** **\(<2\%\)** on typical workloads (PDF p. 2, 8).
  - **Long-context prefill memory:** Sharding block representations along the sequence dimension across \(P\) TP ranks cuts 128K-context 8-block memory from \(15\,\text{GB}\) to \(\approx 1.9\,\text{GB}\)/device, and \(<0.3\,\text{GB}\)/device with 16K chunked prefill (PDF p. 8 §4.2).
- **Scaling laws & head-to-head vs. mHC(-lite) (Table 2, Fig. 4; PDF p. 8–9 §5.1):**
  - Five Kimi Linear MoE sizes (194M to 528M active params, 38.7B to 119.0B tokens, 8192 context, identical baseline hyperparameters).
  - Fitted curves: Baseline \(1.891 \times C^{-0.057}\), Block AttnRes (\(N=8\)) \(1.870 \times C^{-0.058}\), Full AttnRes \(1.865 \times C^{-0.057}\). At 5.6 PFLOP/s-days, Block AttnRes reaches \(1.692\) vs. Baseline \(1.714\) (**\(1.25\times\) compute equivalence**).
  - Largest scaling-law point (528M active, 119B tokens): Baseline \(1.719\), Block AttnRes \(1.693\), Full AttnRes \(1.692\), **mHC(-lite) \(1.694\)**. Across all 5 sizes, Full AttnRes beats mHC(-lite) (by \(0.002\text{--}0.010\) except 241M where mHC(-lite) is \(1.869\) vs. \(1.874\)), and Block AttnRes matches mHC(-lite) within \(0.001\text{--}0.006\) at much lower memory I/O.
- **48B/3B-active Kimi Linear pre-training on 1.4T tokens (27 blocks / 54 layers, 9 AttnRes blocks of 6 layers + embedding = 10 sources, Muon + WSD, 1T pre-train + 400B mid-train + 32K extension; Table 3, PDF p. 9–10 §5.2):**
  - Mitigates PreNorm dilution: output magnitudes stay bounded/periodic across blocks (Fig. 5b) and gradient magnitudes are far more uniform across depth (Fig. 5c).
  - Downstream benchmarks (Baseline \(\to\) Block AttnRes, Table 3):
    - **Reasoning:** GPQA-Diamond \(36.9 \to 44.4\) (\(+7.5\)), Math \(53.5 \to 57.1\) (\(+3.6\)), BBH \(76.3 \to 78.0\) (\(+1.7\)), ARC-Challenge \(64.6 \to 65.7\) (\(+1.1\)), GSM8K \(81.7 \to 82.4\), MGSM \(64.9 \to 66.1\), CMath \(84.7 \to 85.1\).
    - **Code:** HumanEval \(59.1 \to 62.2\) (\(+3.1\)), MBPP \(72.0 \to 73.9\) (\(+1.9\)).
    - **Knowledge & Chinese:** MMLU \(73.5 \to 74.6\) (\(+1.1\)), MMLU-Pro \(52.2 \to 52.2\) (\(0.0\)), TriviaQA \(69.9 \to 71.8\) (\(+1.9\)), HellaSwag \(83.2 \to 83.4\), CMMLU \(82.0 \to 82.9\), C-Eval \(79.6 \to 82.5\) (\(+2.9\)).
- **Ablations (16-block / 436M-active model; Table 4, Fig. 6, PDF p. 11–12 §5.3):**
  - Baseline \(1.766\); DenseFormer \(1.767\) (no gain from static cross-layer weights); mHC \(1.747\); Full AttnRes \(1.737\); Block AttnRes (\(S=4\)) \(1.746\); SWA (\(W=1+8\)) \(1.764\) (local window fails — distant layer access matters).
  - Input-dependent query lowers Full AttnRes further to \(1.731\) (but adds \(d \times d\) projection and breaks two-phase batching).
  - Input-independent scalar mixing degrades Full AttnRes to \(1.749\); sigmoid instead of softmax degrades to \(1.741\); removing key RMSNorm degrades Full to \(1.743\) and Block to \(1.750\); multihead (\(H=16\)) degrades Block to \(1.752\).
- **Optimal depth–width sweep (§5.4.1, Fig. 7, PDF p. 12–13):** Under fixed compute (\(6.5 \times 10^{19}\) FLOPs, 230M active params), AttnRes beats Baseline in all 25 \((d_{\text{model}}/L_b, H/L_b)\) cells by \(0.019\text{--}0.063\) and shifts the optimum deeper/narrower from \(d_{\text{model}}/L_b \approx 60\) (\(1.847\)) to \(45\) (\(1.802\)).

### Implications for Frontier LLM Architecture Design

- Block AttnRes (\(N \approx 8\)) is a near-drop-in residual replacement (\(<4\%\) PP training overhead, \(<2\%\) inference latency overhead, \(5.5d\) I/O vs. \(34d\) unfused mHC) that directly solves PreNorm magnitude growth and early-layer gradient concentration while delivering \(1.25\times\) compute-equivalent scaling gains and strong reasoning/code lifts at 48B/1.4T scale.
- Because Block AttnRes acts on depth-wise cross-layer retrieval while mHC expands the recurrent stream state, the two address different axes of the depth-mixing matrix \(M\) (high rank via cross-layer softmax vs. \(m\)-semiseparable state expansion), though Block AttnRes already matches mHC(-lite) in scaling-law loss at much lower I/O.
- Zero-initializing \(\mathbf{w}_l\) and applying RMSNorm to keys are non-negotiable for stability and accuracy.

### What the Paper Does NOT Show

- **No 48B head-to-head against mHC:** The mHC(-lite) comparison is limited to the 194M–528M active-param scaling-law suite (Table 2) and 16-block ablation (Table 4); the 48B / 1.4T-token run only compares Block AttnRes vs. standard PreNorm Baseline.
- **No hybrid AttnRes + mHC experiment:** Although §7 notes AttnRes is orthogonal to multi-stream recurrences, their combination is never tested.
- **No standard full-Transformer (non-Kimi-Linear) 48B run:** All experiments use Kimi Linear's 3:1 KDA/MLA hybrid MoE backbone with Muon; transfer to pure-MLA/GQA dense or MoE Transformers trained with AdamW is not directly shown.
- **No long-context downstream evaluation:** Despite describing a 32K context extension phase (p. 9 §5.2) and 128K prefill memory sharding (p. 8 §4.2), no RULER/LongPPL/NIAH results are reported.
- **MMLU-Pro is flat (\(52.2 \to 52.2\)):** No analysis of why MMLU-Pro did not move while GPQA-Diamond jumped \(+7.5\).
- **No post-training / RLVR results:** Only pre-trained base checkpoints are evaluated.

### Leads Worth Fetching

- `yang2026-mhc-lite` (*mHC-lite: You Don't Need 20 Sinkhorn-Knopp Iterations*, arXiv:2601.05732) — used as the mHC baseline in Table 2.
- `li2026-siamesenorm` (*SiameseNorm: Breaking the Barrier to Reconciling Pre/Post-Norm*, arXiv:2602.08064) — cited for PreNorm dilution analysis.
- `zhang2026-ddl` (*Deep Delta Learning*, arXiv:2601.00417) — delta-rule multi-stream residual recurrence.
- `chen2026-keel` (*Post-LayerNorm Is Back: Stable, ExpressivE, and Deep*, arXiv:2601.19895) — competing PostNorm-based depth scaling.
- `pagliardini2024-denseformer` (*DenseFormer*, arXiv:2402.02622) — static cross-layer baseline that showed no gain in Table 4.
