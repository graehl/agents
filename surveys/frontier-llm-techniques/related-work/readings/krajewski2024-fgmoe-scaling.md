**Source:** *Scaling Laws for Fine-Grained Mixture of Experts* — [PDF](https://arxiv.org/pdf/2402.07871) · [arXiv](https://arxiv.org/abs/2402.07871)

## 2026-12-01

- **Contributing-model:** 4-neon
- **Purpose:** Grounded reading for `concepts/fine-grained-moe.md` in the frontier LLM techniques survey.
- **Coverage read:** Full paper including Abstract, Sections 1–9, and Appendices A–F (`extract/krajewski2024-fgmoe-scaling/html/2402.07871.md:1-609`).

### Claims and Verified Numbers

- **Parameterization:** Defines **granularity** \(G = d_{\text{ff}} / d_{\text{expert}}\) (number of fine-grained experts activated per token, keeping active parameters \(N_{\text{act}}\) constant) and **expansion rate** \(E = N_{\text{MoE}} / N_{\text{ff}}\), so \(N_{\text{expert}} = G \cdot E\) (`extract/krajewski2024-fgmoe-scaling/html/2402.07871.md:114-148`). Standard MoEs (Switch, Mixtral) have \(G=1\).
- **Experimental grid:** Over 100 decoder-only Transformer runs on C4 (GPT-2 tokenizer, 0.5M-token batches, AdamW, max LR \(2\times 10^{-4}\) with cosine decay to \(2\times 10^{-5}\)), using **Expert Choice routing** (grouped by token position across 256 sequences to preserve causality) and an **extra LayerNorm before the MoE output** (noted as "crucial for the performance of models with \(G>1\)") (`extract/krajewski2024-fgmoe-scaling/html/2402.07871.md:160,421-424`).
  - Main grid fixes \(E=64\), \(N \in [129\text{M}, 3.7\text{B}]\) non-embedding params (\(64\times 3\text{M}\) to \(64\times 85\text{M}\)), \(D \in [16\text{B}, 130\text{B}]\) tokens, \(G \in \{1, 2, 4, 8, 16\}\) (`extract/krajewski2024-fgmoe-scaling/html/2402.07871.md:160,427-439`).
  - Appendix D adds a smaller \(E=16\) grid (\(D \in [8\text{B}, 66\text{B}]\)) (`extract/krajewski2024-fgmoe-scaling/html/2402.07871.md:484-498`).
- **Joint scaling law (Eq. 9 & Table 1):**
  \[
  \mathcal{L}(N, D, G) = c + \left(\frac{g}{G^{\gamma}} + a\right)\frac{1}{N^{\alpha}} + \frac{b}{D^{\beta}}
  \]
  Fitted via BFGS with Huber loss (\(\delta=0.1\)), training \(\text{RMSE}=0.015\), held-out top-20% validation \(\text{RMSE}=0.019\) (`extract/krajewski2024-fgmoe-scaling/html/2402.07871.md:238-265`):
  - **MoE (\(E=64\)):** \(a=18.1,\; \alpha=0.115,\; b=30.8,\; \beta=0.147,\; g=2.1,\; \gamma=0.58,\; c=0.47\).
  - **Dense:** \(a=16.3,\; \alpha=0.126,\; b=26.7,\; \beta=0.127,\; c=0.47\).
  - **MoE (\(E=16\), Appendix Table 8):** \(a=19.64,\; \alpha=0.124,\; b=57.07,\; \beta=0.169,\; g=1.18,\; \gamma=0.986,\; c=0.472\) (`extract/krajewski2024-fgmoe-scaling/html/2402.07871.md:503-507`).
- **Routing FLOPs model (Eq. 10 & Appendix E):** Models total training FLOPs as \(F = (12 d_{\text{model}}^2 c_f + d_{\text{model}} E G c_r) \cdot D \cdot n_{\text{blocks}}\) with \(c_f = 6\), \(c_r = 14\), and aspect ratio \(d_{\text{model}} = 64 n_{\text{blocks}}\) (`extract/krajewski2024-fgmoe-scaling/html/2402.07871.md:298-306,535-558`). Because routing cost grows linearly with \(G\), excessive \(G\) hurts wall-clock efficiency (e.g., for \(64\times 7\text{M}\) on A100, \(G=8\) beats \(G=16\) in wall-clock time; Figure 5b) (`extract/krajewski2024-fgmoe-scaling/html/2402.07871.md:271,279`).
- **Compute-optimal configurations (Table 2, \(E=64\)):** Optimal \(G\) grows monotonically with compute budget (`extract/krajewski2024-fgmoe-scaling/html/2402.07871.md:327-338`):
  - \(64\times 100\text{M}\) (\(2.95\times 10^{18}\) FLOPs): \(D=4.37\text{B}\), \(G=8\).
  - \(64\times 1\text{B}\) (\(1.93\times 10^{20}\) FLOPs): \(D=28.94\text{B}\), \(G=16\).
  - \(64\times 7\text{B}\) (\(6.46\times 10^{21}\) FLOPs): \(D=137.60\text{B}\), \(G=32\).
  - \(64\times 70\text{B}\) (\(4.16\times 10^{23}\) FLOPs): \(D=941.07\text{B}\), \(G=32\) (bootstrap 10th–90th pct: \(32\)–\(64\), Appendix Table 6).
  - \(64\times 300\text{B}\) (\(5.69\times 10^{24}\) FLOPs): \(D=2.96\text{T}\), \(G=64\).
  - \(64\times 1\text{T}\) (\(4.97\times 10^{25}\) FLOPs): \(D=7.94\text{T}\), \(G=64\).
- **MoE vs. Dense at scale (Section 1 & Section 6.3):** Contradicts Clark et al. (2022)'s claim that dense models overtake MoEs above 1T parameters, arguing Clark et al. held \(D=130\text{B}\) fixed and thus undertrained large MoEs (`extract/krajewski2024-fgmoe-scaling/html/2402.07871.md:22-26,94,341-343`). Under compute-optimal \((N, D, G)\), fine-grained MoE achieves equivalent loss to a dense Transformer with \(20\times\) more FLOPs at \(10^{20}\) FLOPs and \(>40\times\) more FLOPs above \(10^{25}\) FLOPs (`extract/krajewski2024-fgmoe-scaling/html/2402.07871.md:26,44`).
- **Extreme granularity failure mode (Section 7):** At \(G=64\) for small \(d_{\text{model}}=256, E=64\), performance degrades when routing parameters exceed active expert parameters (`extract/krajewski2024-fgmoe-scaling/html/2402.07871.md:347-349`).

### Implications for Frontier LLM Architecture Design

- Provides the quantitative scaling justification for moving away from \(G=1\) (Mixtral/Switch) toward \(G \in [4, 16+]\) as training compute scales: \(G=1\) is suboptimal at virtually all budgets.
- Shows that granularity \(G\) interacts with \(N\) (via the capacity prefactor \(g/G^\gamma + a\)) rather than \(D\), and that routing overhead sets a hardware- and width-dependent ceiling on \(G\).
- Flags a subtle architectural detail: adding LayerNorm before MoE output was "crucial" for \(G>1\) stability/quality in their Expert Choice setup (`extract/krajewski2024-fgmoe-scaling/html/2402.07871.md:423`).

### What the Paper Does NOT Show

- **Token-choice routing:** All MoE runs use **Expert Choice** routing (with position-grouped batches of 256 sequences) (`extract/krajewski2024-fgmoe-scaling/html/2402.07871.md:423`), not the dropless token-choice routing used in production causal LLMs (DeepSeekMoE, OLMoE, Mixtral). Expert Choice has different load-balance and inference properties (and `wang2024-lossfree` / `muennighoff2024-olmoe` document causality/autoregressive limitations).
- **Large extrapolation gap:** Fits are trained on \(N \le 3.7\text{B}\) total (\(N_{\text{act}} \le 85\text{M}\)) and \(G \le 16\) (`extract/krajewski2024-fgmoe-scaling/html/2402.07871.md:160,427-439`), then extrapolated 4–5 orders of magnitude in FLOPs to \(64\times 1\text{T}\) and \(G=64\).
- **Overtraining regime:** Predicts compute-optimal \((N, D, G)\) only; as `muennighoff2024-olmoe` notes (`extract/muennighoff2024-olmoe/html/2409.02060.md:655`), production MoEs are heavily overtrained (e.g., 5T tokens on 1B active) where optimal \(G\) and FLOPs savings can differ.
- **No shared experts, no downstream evals, no distributed EP cost model:** Evaluates only smoothed C4 training loss (`extract/krajewski2024-fgmoe-scaling/html/2402.07871.md:421`) and models routing cost purely via FLOPs (\(c_r=14\)) rather than all-to-all bandwidth or small-GEMM utilization (`extract/krajewski2024-fgmoe-scaling/html/2402.07871.md:359-361`).
- **Fixed expansion rate \(E\) in the joint law:** Does not unify \(E\) into \(\mathcal{L}(N, D, G, E)\) (`extract/krajewski2024-fgmoe-scaling/html/2402.07871.md:355-357`).

### Leads Worth Fetching

- Clark et al. (2022), *Unified Scaling Laws for Routed Language Models* — the fixed-\(D\) MoE scaling law directly challenged here.
- Ludziejewski et al. (2025), *Joint MoE Scaling Laws: Mixture of Experts Can Be Memory Efficient* (follow-up from the same Warsaw/IDEAS NCBR group unifying \(E\) and memory).
- `muennighoff2024-olmoe` (`arxiv.org/abs/2409.02060`) — tests granularity in token-choice overtrained MoEs and notes diminishing returns beyond 64 experts.
