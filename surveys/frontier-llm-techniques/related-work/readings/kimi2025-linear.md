**Source:** *Kimi Linear: An Expressive, Efficient Attention Architecture* — [PDF](https://arxiv.org/pdf/2510.26692) · [arXiv](https://arxiv.org/abs/2510.26692)

## 2026-12-01

- **Contributing-model:** 4-neon
- **Purpose:** Ground Kimi Delta Attention (KDA) and the 3:1 KDA+MLA(NoPE) hybrid architecture as the frontier-scale validation of hybrid linear attention, directly contrasting it with Gated DeltaNet, full MLA, and trainable sparse attention.
- **Coverage read:** `extract/kimi2025-linear/html/2510.26692.md:1-1090, 1400-1714` (full body: abstract, notation, KDA formulation & chunkwise algorithm, efficiency/DPLR comparison, architecture, synthetic tests, ablations, scaling laws, 1.4T pretrain/SFT/long-context/RL results, complexity analysis, related work, and Appendix D 5.7T results).

### Claims and Verified Numbers

- **Kimi Delta Attention (KDA):** Extends Gated DeltaNet's scalar head-wise decay to a **channel-wise diagonal forget gate** \(\operatorname{Diag}(\boldsymbol{\alpha}_t) \in [0,1]^{d_k \times d_k}\) (`extract/kimi2025-linear/html/2510.26692.md:164`):
  \[\mathbf{S}_t = \left(\mathbf{I} - \beta_t \mathbf{k}_t \mathbf{k}_t^\top\right)\operatorname{Diag}(\boldsymbol{\alpha}_t)\mathbf{S}_{t-1} + \beta_t \mathbf{k}_t \mathbf{v}_t^\top, \qquad \mathbf{o}_t = \mathbf{S}_t^\top \mathbf{q}_t.\]
  \(\boldsymbol{\alpha}_t\) is parameterized via a low-rank projection (rank \(= d_h = 128\), `:290`, `:296`); \(\mathbf{q},\mathbf{k}\) use ShortConv + Swish + L2Norm (`:288`, `:296`); output uses head-wise RMSNorm + low-rank **Sigmoid** output gate (`:301`, `:449`).
- **Specialized DPLR chunkwise kernel:** Constraining general DPLR (\(\mathbf{D} - \mathbf{a}_t \mathbf{b}_t^\top\)) via \(\mathbf{a}_t = \beta_t \mathbf{k}_t, \mathbf{b}_t = \mathbf{k}_t \odot \boldsymbol{\alpha}_t\) cuts secondary-chunking steps from 4 to 2 and eliminates 3 matmuls, yielding **~2×** kernel speedup over general DPLR up to 64k (`:267`, `:972-984`) with negligible prefill overhead vs GDN-H (`:793`).
- **3:1 KDA:MLA(NoPE) hybrid architecture:** 48B total / 3B active MoE (Moonlight backbone, 8/256 experts incl. 1 shared, dense layer 0, \(d_k=d_v=128\), `:296`, `:500`). Interleaves **3 KDA layers per 1 full MLA layer** (`:63`, `:310`) and applies **NoPE** to all MLA layers, delegating positional encoding to KDA (`:312-316`), which enables pure MQA conversion of MLA at inference and avoids RoPE/YaRN tuning (`:316`).
- **Component ablations (16H/16L, matched FLOPs, Table 1, `:408-457`):**
  - *Hybrid ratio (Train / Val PPL):* **3:1** (9.23 / **5.65**) beats 1:1 (9.29 / 5.66), 7:1 (9.23 / 5.70), 0:1 full MLA (9.45 / 5.77), and 15:1 (9.34 / 5.82).
  - *Output gate:* Sigmoid (9.23 / 5.65) > no gate (9.25 / 5.67) >> Swish gate used in GDN (9.43 / 5.81) (`:430-436`, `:449`).
  - *ShortConv:* removing it degrades PPL to 9.29 / 5.70 (`:438-440`).
- **Scaling laws (653M–1.7B active, 38.8B–128B tokens, 4K context, Muon, Table 2 & Fig. 5, `:469-494`):** **~1.16× compute efficiency** over compute-optimal tuned MLA while reusing MLA's hyperparameters unchanged (`:494`).
- **Matched 1.4T-token comparison (48B/3B-active, identical MuonClip + WSD + K2 recipe, §5.5.1):**
  - *Base short-context (Table 3, `:558-644`):* Kimi Linear beats MLA and GDN-H on 13/14 tasks — e.g., MMLU-Pro **51.0** vs GDN-H 47.9 vs MLA 47.2; MMLU 73.8 vs 72.2 vs 71.6; BBH 72.9 vs 70.6 vs 71.6; TriviaQA 71.7 vs 70.1 vs 68.9; GSM8K 83.9 vs 81.7 vs 83.7; CRUXEval-I 56.6 vs 56.0 vs 51.6; trails GDN-H on EvalPlus (60.2 vs 63.1, MLA 59.5).
  - *SFT short-context (Table 4, `:648-723`):* Leads on MMLU-Pro 67.4 (vs 65.7 MLA / 64.8 GDN-H), GPQA-Diamond 62.1 (vs 57.1 / 58.6), AIME 2025 21.3 (vs 20.6 / 21.1), HMMT 2025 12.5 (vs 11.3 / 11.3), PolyMath-en 43.6 (vs 41.3 / 41.5), LiveCodeBench v6 26.0 (vs 25.1 / 25.4); slightly behind on MATH500 (81.2 vs GDN-H 83.0), LiveBench (45.2 vs GDN-H 46.4), EvalPlus (61.0 vs MLA 62.6).
  - *Long-context at 128K (Table 5, `:725-735`):* Kimi Linear **54.5** avg > MLA **52.2** > Kimi Linear (RoPE) **51.8** > GDN-H **51.2**. Standouts: RULER **84.3** (vs 81.3 / 80.5 / 78.8), MRCR **29.6** (vs 22.6 / 23.9 / 22.0), HELMET-ICL **90.0** (vs 88.0 / 85.5), RepoQA **68.5** (vs 63.0 / 63.0). Slightly behind MLA on LongBench V2 (35.0 vs 36.1) and Frames (58.8 vs 60.5).
  - *Math RLVR (Fig. 6, `:763-767`):* Faster training-accuracy growth and higher test accuracy than MLA on MATH500 and AIME 2025.
- **5.7T released checkpoint (Appendix D, Tables 8–9, `:1503-1712`):** Achieves RULER@128k **95.4**, RULER@1M **94.8**, GPQA-Diamond 71.7, MMLU-Pro 72.7, AIME 2025 58.6, MATH500 94.6, LiveCodeBench v6 45.7 (open-source weights + FLA kernels + vLLM integration, `:18-22`).
- **Efficiency (48B, §5.6 & §6.3, `:49`, `:793`, `:1012`):**
  - **Up to 75% KV-cache reduction** (3:1 linear:MLA ratio).
  - Prefill vs MLA (batch=1): comparable at 4k–16k, **2.3×** faster at 512k, **2.9×** faster at 1M (`:793`).
  - Decode TPOT vs MLA: **2.3×** faster at 1M (batch=1, `:1012`), and **6.3×** faster (**1.84 ms vs 11.48 ms**) at 1M when reallocating saved KV memory to larger batch sizes (`:49`, `:1012`); **3.98×** acceleration at 128k RULER (`:49`).

### Implications for Frontier LLM Architecture Design

- **Channel-wise decay + Sigmoid output gate + NoPE MLA is a decisive upgrade over GDN-H:** In the matched 1.4T test, GDN-H fell *below* full MLA on 128K long-context (51.2 vs 52.2), whereas Kimi Linear beat MLA (54.5 vs 52.2), and adding RoPE to the MLA layers hurt long-context (51.8 vs 54.5) (`:727`, `:769`).
- **True KV-cache capacity reduction:** Unlike sparse attention (NSA, MoBA, DSA), which still stores the full KV cache in HBM, 3:1 KDA+MLA cuts KV memory by 75%, unlocking larger serving batches and directly accelerating decoding-heavy RL rollouts and agentic workloads (`:49`, `:1012`).
- **Linear and sparse attention are complementary:** The authors explicitly note that replacing the remaining 25% full MLA layers with sparse attention is an open hybrid direction (`:1056`).

### What the Paper Does NOT Show

- **No head-to-head comparison against trainable sparse attention:** Neither NSA, MoBA, nor DSA is benchmarked under the 48B/1.4T recipe.
- **Unmatched 5.7T comparison in Appendix D:** Kimi-Linear-48B (48B total / 3B active) is compared against Moonlight (16B total / 3B active, `:1534-1535`), so only the 1.4T results are strictly parameter-matched.
- **25% global-attention floor remains:** KV cache and attention compute still scale with \(L\) in the MLA layers (4× smaller, not \(O(1)\)); the headline 6.3× TPOT speedup depends on batch-size expansion (`:1012`), whereas batch=1 decode at 1M is 2.3×.
- **Minor long-context & code soft spots:** Trails full MLA slightly on LongBench V2 (35.0 vs 36.1) and Frames (58.8 vs 60.5) at 128K (`:727`), and on SFT EvalPlus (61.0 vs 62.6, `:720-722`).
- **No pure-KDA (1:0) 48B/1.4T run:** Authors acknowledge pure linear attention remains constrained on exact copying and extreme long-context retrieval (`:55`, `:310`, `:1060`).

### Leads Worth Fetching

- `qiu2025-gated-attention` (ref `[79]` in Kimi Linear) — Sigmoid output gating and attention-sink mitigation (`:306`, `:449`).
- `peng2025-rwkv7` (RWKV-7, ref `[71]`) and `huang2025-comba` (Comba, ref `[40]`) — general DPLR and scalar-plus-low-rank competitors.
- `minimax2025-01` (MiniMax-01, Lightning Attention hybrid) and `qwen3-next` / `falcon-h1` — alternative large-scale inter-layer hybrid designs (`:1068`, `:1072`).
