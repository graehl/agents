**Source:** *Conditional Memory via Scalable Lookup: A New Axis of Sparsity for Large Language Models* — [PDF](https://arxiv.org/pdf/2601.07372) · [arXiv](https://arxiv.org/abs/2601.07372)

## 2026-12-01

- **Contributing-model:** 4-neon
- **Purpose:** Grounded read for the `frontier-llm-techniques` survey (`concepts/conditional-memory.md`), assessing Engram's conditional-memory primitive, MoE-vs-Engram sparsity allocation law, effective-depth and long-context mechanisms, and host-DRAM offloading efficiency.
- **Coverage read:** Full text of `extract/cheng2026-engram/html/2601.07372.md` (lines 1–1192: Abstract, §§1–8, Appendices A–C).

### Core Mechanism and Claims

- **Motivation (conditional memory vs. conditional computation):** MoE scales capacity via conditional computation, but Transformers still waste early sequential layers reconstructing static, local, stereotyped patterns (multi-token named entities, idioms, formulaic phrases; Table 3 cites PatchScopes showing 6 layers needed to resolve "Diana, Princess of Wales"; `extract/cheng2026-engram/html/2601.07372.md:25,662-674`). Engram introduces **conditional memory** via \(\mathcal{O}(1)\) hashed \(N\)-gram lookups.
- **Architecture (§2, `extract/cheng2026-engram/html/2601.07372.md:41-134`):**
  1. **Tokenizer compression (§2.2):** Pre-computed surjective map \(\mathcal{P}: V \to V'\) collapsing raw token IDs by NFKC normalization, lowercasing, whitespace/diacritic folding (e.g., `Apple` and `␣apple`). Reduces DeepSeek-V3's 128k (129,280) vocabulary by **23.43%** (`extract/cheng2026-engram/html/2601.07372.md:53,1180-1192`).
  2. **Multi-head hashing (§2.2):** For suffix \(N\)-grams \(g_{t,n} = (x'_{t-n+1}, \dots, x'_t)\) with \(n \in \{2, \dots, N\}\) (default \(N=3\)), \(K\) distinct multiplicative-XOR hash heads (default \(K=8\)) index prime-sized embedding tables \(\mathbf{E}_{n,k}\) of size \(M_{n,k}\) and concatenate all retrieved vectors into \(\mathbf{e}_t \in \mathbb{R}^{d_{\text{mem}}}\) (default \(d_{\text{mem}}=1280\); Eqs. 1–2, `extract/cheng2026-engram/html/2601.07372.md:57-73,516`).
  3. **Context-aware gating + depthwise causal conv (§2.3):** Uses the current hidden state \(\mathbf{h}_t\) as Query and \(\mathbf{k}_t = \mathbf{W}_K \mathbf{e}_t\), \(\mathbf{v}_t = \mathbf{W}_V \mathbf{e}_t\) as Key/Value with RMSNorm on Q and K (`extract/cheng2026-engram/html/2601.07372.md:79-99`):
     \[
     \alpha_t = \sigma\!\left(\frac{\text{RMSNorm}(\mathbf{h}_t)^\top \text{RMSNorm}(\mathbf{k}_t)}{\sqrt{d}}\right), \qquad \tilde{\mathbf{v}}_t = \alpha_t \cdot \mathbf{v}_t.
     \]
     Followed by a zero-initialized depthwise causal Conv1D (kernel \(w=4\), dilation \(\delta = N\)) with RMSNorm and SiLU residual: \(\mathbf{Y} = \text{SiLU}(\text{Conv1D}(\text{RMSNorm}(\tilde{\mathbf{V}}))) + \tilde{\mathbf{V}}\), added residually before Attention + MoE at selected layers (default layers 2 and 15 in the 30-layer backbone; `extract/cheng2026-engram/html/2601.07372.md:101-111,516`).
  4. **Multi-branch (mHC) integration (§2.4):** Shares one embedding table and one \(\mathbf{W}_V\) across all \(M=4\) mHC branches, while using \(M\) branch-specific \(\mathbf{W}_K^{(m)}\) projections fused into a single dense FP8 matmul (`extract/cheng2026-engram/html/2601.07372.md:123-133`).
- **Sparsity Allocation U-shaped scaling law (§3.1, Fig. 3 left, `extract/cheng2026-engram/html/2601.07372.md:160-210`):**
  - Fixing \(P_{\text{tot}}\) and \(P_{\text{act}}\) (\(P_{\text{tot}}/P_{\text{act}} \approx 10\)) at \(C = 2\times 10^{20}\) FLOPs (5.7B/568M) and \(C = 6\times 10^{20}\) FLOPs (9.9B/993M), varying MoE share \(\rho = P_{\text{MoE}}^{(\text{sparse})}/P_{\text{sparse}}\) produces a consistent U-shaped validation-loss curve.
  - Pure MoE (\(\rho=100\%\)) is suboptimal; the optimum is stable at **\(\rho \approx 75\%\text{--}80\%\)** (20–25% of inactive parameters allocated to Engram). At \(C = 6\times 10^{20}\) FLOPs, validation loss drops from \(1.7248\) (\(\rho=100\%\)) to \(1.7109\) (\(\rho \approx 80\%\), \(\Delta = 0.0139\)). Even \(\rho \approx 40\%\) matches pure MoE.
- **Infinite-memory scaling (§3.2, Fig. 3 right, `extract/cheng2026-engram/html/2601.07372.md:213-223`):**
  - On a fixed 3B/568M-active MoE backbone (100B tokens), sweeping Engram slots \(M\) from \(2.58\times 10^5\) to \(1.0\times 10^7\) (up to \(\approx 13\text{B}\) extra params) yields a strict log-linear power-law reduction in validation loss, scaling significantly better per parameter than OverEncoding.
- **27B / 40B pre-training results (§4, Table 1, Appendix A Table 5, `extract/cheng2026-engram/html/2601.07372.md:227-538,1012-1170`):**
  - 30-layer MLA + mHC (\(M=4\)) backbone, 3.8B active params (w/o token embed), 262B tokens, Muon for backbone + Adam (\(5\times\) LR, 0 weight decay) for Engram embeddings.
  - Engram-27B reallocates 72 \(\to\) 55 routed experts to a 5.7B Engram table (\(\rho=74.3\%\)), strictly iso-parameter (26.7B) and iso-FLOPs with MoE-27B. Engram-40B expands Engram to 18.5B (39.5B total).
  - **Language modeling:** Pile loss \(1.960 \to 1.950\) (Engram-27B) \(\to 1.942\) (Engram-40B); Validation loss \(1.634 \to 1.622 \to 1.610\).
  - **Engram-27B vs. MoE-27B (Table 1; note Abstract/Intro cite MMLU \(+3.4\), which is MMLU-Redux \(60.6 \to 64.0\), while MMLU is \(57.4 \to 60.4\), \(+3.0\) as stated in §4.2):**
    - Knowledge: MMLU \(57.4 \to 60.4\) (\(+3.0\)), MMLU-Redux \(60.6 \to 64.0\) (\(+3.4\)), MMLU-Pro \(28.3 \to 30.1\) (\(+1.8\)), CMMLU \(57.9 \to 61.9\) (\(+4.0\)), C-Eval \(58.0 \to 62.7\) (\(+4.7\)), AGIEval \(38.6 \to 41.8\) (\(+3.2\)), TriviaQA \(48.8 \to 50.7\) (\(+1.9\)), PopQA \(19.2 \to 19.4\) (\(+0.2\)), CCPM \(79.6 \to 87.1\) (\(+7.5\)).
    - Reasoning & RC: BBH \(50.9 \to 55.9\) (\(+5.0\)), ARC-Challenge \(70.1 \to 73.8\) (\(+3.7\)), DROP \(55.7 \to 59.0\) (\(+3.3\)), RACE-High \(75.4 \to 78.2\) (\(+2.8\)), C3 \(60.1 \to 63.6\) (\(+3.5\)), PIQA \(71.9 \to 73.5\), HellaSwag \(71.8 \to 72.7\), WinoGrande \(67.6 \to 67.8\).
    - Code & Math: HumanEval \(37.8 \to 40.8\) (\(+3.0\)), MBPP \(46.6 \to 48.2\) (\(+1.6\)), CruxEval-i \(30.7 \to 32.2\), CruxEval-o \(34.1 \to 35.0\), GSM8K \(58.4 \to 60.6\) (\(+2.2\)), MGSM \(46.8 \to 49.4\) (\(+2.6\)), MATH \(28.3 \to 30.7\) (\(+2.4\)).
  - **Engram-40B:** Improves further on most tasks (e.g., AGIEval \(45.9\), ARC-C \(76.4\), BBH \(57.5\), GSM8K \(62.6\), MGSM \(52.4\), CruxEval-i \(36.2\)), but dips below Engram-27B on C3 (\(61.8\)), HumanEval (\(38.4\)), MBPP (\(46.2\)), and MATH (\(30.6\)), which authors attribute to under-training at 262B tokens (`extract/cheng2026-engram/html/2601.07372.md:448-501,538`).
- **Long-context gains (§5, Table 2, `extract/cheng2026-engram/html/2601.07372.md:540-655`):**
  - After 32K YaRN context extension (30B tokens), under **iso-pretraining-loss** (Engram-27B at 46k steps vs. MoE-27B at 50k steps, both loss 1.63): LongPPL improves across all 4 domains (Book \(4.38 \to 4.19\), L-CoT \(14.16 \to 13.59\)) and RULER jumps on Multi-Query NIAH (\(84.2 \to 97.0\)), Variable Tracking (\(77.0 \to 87.2\)), FWE (\(73.0 \to 98.6\)), QA (\(34.5 \to 37.5\)). At iso-FLOPs (50k), VT reaches \(89.0\), MV \(96.5\), QA \(40.5\), CWE \(5.9\) vs. \(4.5\). Even at 82% pre-training compute (41k), Engram matches LongPPL and beats MoE on RULER.
- **Mechanistic & ablation findings (§6, `extract/cheng2026-engram/html/2601.07372.md:677-764`):**
  - **Effective depth (§6.1, Fig. 4):** LogitLens shows lower early-layer KL divergence to the final distribution; linear CKA on Few-NERD named entities shows an upward off-diagonal shift where Engram-27B layer 5 aligns with MoE-27B \(\approx\) layer 12 (`extract/cheng2026-engram/html/2601.07372.md:719`).
  - **Placement & component ablations (§6.2, Fig. 5; 12-layer 3B MoE, 100B tokens):** Baseline val loss \(1.808\); single-layer injection peaks at Layer 2 (\(1.770\)) vs. Layer 1 or deeper; splitting 1.6B across Layers 2 and 6 reaches \(1.768\). Largest regressions come from removing multi-branch (mHC) fusion, context-aware gating, or tokenizer compression; removing Conv1D has marginal effect; adding 4-grams slightly hurts under fixed 1.6B budget (`extract/cheng2026-engram/html/2601.07372.md:731-751`).
  - **Inference-time suppression sensitivity (§6.3, Fig. 6):** Zeroing Engram at inference collapses factual knowledge to 29–44% retained (TriviaQA 29%), while reading comprehension retains 81–93% (C3 93%).
- **System efficiency / host-DRAM offloading (§2.5, §6.4, Table 4, `extract/cheng2026-engram/html/2601.07372.md:135-144,765-816`):**
  - Deterministic token-ID addressing allows asynchronous PCIe prefetching from host DRAM overlapped with earlier Transformer block(s).
  - On NVIDIA H800 (`nano-vLLM`, 512 sequences, length \(\text{Uniform}(100,1024)\)), offloading a **100B-parameter Engram layer** at block 2 to host DRAM drops throughput by **\(1.9\%\)** on Dense-4B (\(9031.62 \to 8858.28\) tok/s) and **\(2.8\%\)** on Dense-8B (\(6315.52 \to 6140.02\) tok/s), even without HBM Zipfian caching.

### Implications for Frontier LLM Architecture Design

- Establishes a concrete second sparsity axis (**conditional memory**) alongside MoE (**conditional computation**), with a quantitative allocation rule (\(\approx 20\text{--}25\%\) of sparse parameters to lookup memory) that improves not just factual recall but reasoning, code/math, and long-context retrieval by increasing effective depth and freeing attention capacity.
- Deterministic input-only addressing breaks the HBM capacity wall for inference: 100B+ static memory tables can live in host DRAM (or tiered HBM/DRAM/NVMe via Zipfian caching) with \(<3\%\) throughput loss—unlike MoE experts, which depend on runtime hidden states and cannot be prefetched ahead of routing.
- Architectural synergy with mHC is load-bearing: branch-specific gating on a 4-stream mHC backbone is one of the top three ablation contributors.

### What the Paper Does NOT Show

- **Training system overhead is unmeasured:** While training uses All-to-All sharded embedding lookups across GPUs (§2.5), no training throughput, All-to-All bandwidth cost, or wall-clock overhead vs. MoE-27B is reported.
- **Inference offloading benchmark omits MoE & long-context/low-batch decode:** Table 4 benchmarks a *dense* 4B/8B backbone at 512-sequence batch size (length 100–1024) on H800; it does not measure single-request / low-batch latency-sensitive decode, PCIe contention on multi-GPU MoE+EP servers, or actual Zipfian multi-tier (HBM/DRAM/NVMe) hit rates.
- **Confound with mHC backbone:** All main experiments run on an mHC (\(M=4\)) backbone, and §6.2 shows removing multi-branch Engram fusion causes one of the largest regressions; standalone gains on a standard single-stream Transformer are not reported at 27B scale.
- **No comparison to parametric memory networks at 27B:** UltraMem / UltraMemV2 / PEER / Memory+ are cited in §7, but only OverEncoding is benchmarked (at 3B in §3.2).
- **Scale & token budget limits:** 27B/40B runs train on only 262B tokens (leaving Engram-40B under-trained and slightly regressing on HumanEval/MBPP/C3/MATH); behavior at multi-trillion-token frontier scales and post-training/RLVR is untested.
- **Minor internal number mismatch:** Abstract and §1 report MMLU \(+3.4\) (`extract/cheng2026-engram/html/2601.07372.md:17,29`), whereas Table 1 shows MMLU \(57.4 \to 60.4\) (\(+3.0\), matching §4.2) and MMLU-Redux \(60.6 \to 64.0\) (\(+3.4\)).

### Leads Worth Fetching

- `huang2025-overencoding` (*Over-Tokenized Transformer*, ICML 2025) — direct N-gram embedding baseline compared in §3.2.
- `huang2025-ultramemv2` (*UltraMemV2*, arXiv:2508.18756) and `berges2025-memoryplus` (*Memory Layers at Scale*, ICML 2025) — competing dynamic-key parametric memory networks.
- `yu2025-scone` (*SCONE*) and `sadhukhan2026-stem` (*STEM*) — concurrent embedding/lookup scaling methods cited in §7.
- `csordas2025-depth` (*Do Language Models Use Their Depth Efficiently?*, arXiv:2505.13898) — mechanistic context for effective depth and early-layer convergence.
