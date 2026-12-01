**Source:** *OLMoE: Open Mixture-of-Experts Language Models* — [PDF](https://arxiv.org/pdf/2409.02060) · [arXiv](https://arxiv.org/abs/2409.02060)

## 2026-12-01

- **Contributing-model:** 4-neon
- **Purpose:** Grounded reading for `concepts/fine-grained-moe.md` in the frontier LLM techniques survey.
- **Coverage read:** Abstract, Sections 1–5 (full pretraining, results, ablations, and routing analysis), Appendix B (Training Configuration), Appendix F (Additional Experiments), Appendix H (Limitations) (`extract/muennighoff2024-olmoe/html/2409.02060.md:1-1140,1531-1596,2438-2620`).

### Claims and Verified Numbers

- **Architecture & pretraining (OLMoE-1B-7B, Table 1 & Appendix Table 10):** 16 layers, \(d=2048\), 16 heads, SwiGLU, RMSNorm + QK-Norm, RoPE (\(\theta=10{,}000\)), truncated normal init (\(\sigma=0.02\), \(\pm 0.06\)), every layer is a dropless MoE (`dMoE`) with **64 routed experts** (\(d_{\text{ff}}=1024\), \(8\times\) smaller than OLMo-1B's 8192), **8 activated**, **0 shared experts**, softmax token-choice routing, LBL weight \(\alpha=0.01\), router z-loss weight \(\beta=0.001\) (`extract/muennighoff2024-olmoe/html/2409.02060.md:122-133,224-245,1547-1594`). Total \(6.9\text{B}\) params, \(1.3\text{B}\) active (incl. 103M vocab), trained for \(5.133\text{T}\) tokens (5.033T cosine + 100B linear annealing to 0) on OLMoE-Mix (DCLM-Baseline + Dolma 1.7 subsets) using 256 H100s for ~10 days (`extract/muennighoff2024-olmoe/html/2409.02060.md:289-293,1543,1590-1593`).
- **Pretrained & adapted benchmark performance (Tables 4–5):**
  - Pretrained (5-shot): MMLU \(54.1\), HellaSwag \(80.0\), ARC-c \(62.1\), ARC-e \(84.2\), PIQA \(79.8\), WinoGrande \(70.2\)—best among \(\sim 1\text{B}\)-active models (e.g., DCLM-1B MMLU \(48.5\), Llama3.2-1B \(38.2\), OLMo-1B \(32.1\)) and beats Llama2-7B (\(46.2\)) and DeepSeekMoE-16B (evaluated by OLMoE at \(45.5\) MMLU) (`extract/muennighoff2024-olmoe/html/2409.02060.md:315-594`).
  - Instruct (SFT + DPO, Table 5): MMLU \(51.9\) (0-shot), GSM8K \(45.5\) (8-shot CoT), BBH \(37.0\), HumanEval \(54.8\) (Pass@10), AlpacaEval 1.0 \(84.0\%\), IFEval \(48.1\), Avg **\(57.7\)**—edges out Qwen1.5-3B-14B-Chat (\(57.3\)) and DeepSeekMoE-16B-Chat (\(57.0\)) (`extract/muennighoff2024-olmoe/html/2409.02060.md:596-625`).
- **Controlled MoE ablations (Section 4.1, ~130B tokens unless noted):**
  - **MoE vs. Dense (§4.1.1, Fig. 4):** 1.3B-active / 6.9B-total MoE reaches 1.3B dense performance in \(\sim 3\times\) fewer tokens/FLOPs, translating to \(\sim 2\times\) faster wall-clock time on 128 H100s due to throughput overhead (23,600 vs. 37,500 tok/s/GPU) (`extract/muennighoff2024-olmoe/html/2409.02060.md:633-644`).
  - **Expert granularity (§4.1.2, Fig. 5):** At iso-FLOP/iso-params (130B tokens), moving from 8 experts (top-1, 8 combinations) to 32 experts (top-4, 35,960 combinations) yields ~10% gains on HellaSwag and MMLU; moving from 32 (top-4) to 64 (top-8, \(4.43\times 10^9\) combinations) adds only 1–2%, showing diminishing returns (`extract/muennighoff2024-olmoe/html/2409.02060.md:645-656`).
  - **Shared experts (§4.1.3, Fig. 6 — directly contests DeepSeekMoE):** Compares 32 routed experts (top-4, \(\binom{32}{4}=35{,}960\) combinations) against 1 always-active shared expert + 31 routed experts (top-3, \(\binom{31}{3}=4{,}495\) combinations, eliminating 87.5% of combinations) at iso-FLOP/iso-params; **shared expert performs slightly worse** (`extract/muennighoff2024-olmoe/html/2409.02060.md:657-668`). Note: prose line 667 contains a minor slip ("a single shared and a single routed expert versus two routed experts"), whereas Figure 6 caption (line 663) and the combinatorics in line 667 confirm the actual 32-expert comparison.
  - **Expert Choice vs. Token Choice (§4.1.4, Fig. 7):** Dropless token choice (with LBL) outperforms Expert Choice on all evaluated tasks at equal tokens, though EC is ~20% faster (29,400 vs. 24,400 tok/s/device) (`extract/muennighoff2024-olmoe/html/2409.02060.md:669-680`).
  - **Sparse upcycling (§4.1.5, Fig. 8):** Upcycling an overtrained dense model (OLMo-1B trained for 2T tokens) into 8-expert top-2 MoE is caught by a from-scratch MoE at ~500B tokens (25% of dense compute, vs. 120% claimed in Komatsuzaki et al. 2022) and surpassed by ~600B tokens; adding 50% Gaussian noise (Appendix F, Fig. 28) does not beat no-noise upcycling through 700B tokens (`extract/muennighoff2024-olmoe/html/2409.02060.md:681-692,2466-2468`).
  - **Auxiliary losses (§4.1.6–4.1.7, §4.3):** LBL (\(\alpha=0.01\)) prevents dead experts and improves pretraining loss/evals; router z-loss (\(\beta=0.001\)) reduces spikes and improves quality at ~2% throughput cost (`extract/muennighoff2024-olmoe/html/2409.02060.md:693-740`). During SFT/DPO adaptation, *removing* LBL improves average score (SFT \(54.0\) vs. \(52.8\); DPO \(57.7\) vs. \(57.1\)) without destabilizing expert load (`extract/muennighoff2024-olmoe/html/2409.02060.md:823-850`).
  - **General stability settings (§4.2):** Truncated normal init prevents divergence seen at ~450B tokens with standard normal init (`extract/muennighoff2024-olmoe/html/2409.02060.md:763`); RMSNorm beats non-parametric LayerNorm (at 15% throughput cost); QK-Norm improves stability/loss (at ~10% throughput cost); AdamW \(\epsilon=10^{-8}\) beats \(10^{-5}\) (`extract/muennighoff2024-olmoe/html/2409.02060.md:781-817`).
- **Routing analysis (Section 5):**
  - **Early router saturation (§5.1, Fig. 20):** Top-8 routing reaches ~60% overlap with the final 5T-token checkpoint after just 1% of pretraining (20B tokens) and ~80% by 40%; layer 0 saturates much more slowly than deeper layers, corroborating DeepSeekMoE's observation about slow layer-1 convergence (`extract/muennighoff2024-olmoe/html/2409.02060.md:920`).
  - **Low co-activation & strong specialization (§5.2–5.4):** Experts show low within-layer co-activation and strong domain/vocabulary specialization (especially on arXiv/GitHub and predicted output tokens in deeper layers), in sharp contrast to Mixtral-8x7B's near-uniform domain routing (`extract/muennighoff2024-olmoe/html/2409.02060.md:965,1005,1136`).

### Implications for Frontier LLM Architecture Design

- Independently confirms fine-grained experts (64 experts, top-8) and dropless token-choice routing as major wins over coarse MoEs, even in extreme overtraining (5,000\(\times\) token-to-active-param ratio).
- Challenges the default assumption that shared experts are universally beneficial once granularity is already high—and shows that removing auxiliary LBL during post-training (SFT/DPO) helps because routing is already saturated.
- Shows that pretraining stability choices (truncated normal init, QK-Norm, router z-loss) can take ~450B tokens to manifest, warning against relying solely on short ablations.

### What the Paper Does NOT Show

- **Single scale & no multi-scale ablation of shared experts:** The shared-expert ablation is run only at 1B-active / 32-expert scale (~130B tokens) with standard softmax + LBL (\(\alpha=0.01\)); it does not test 64+ experts, larger scales (16B–671B), or auxiliary-loss-free/sigmoid routing where shared experts might behave differently (`extract/muennighoff2024-olmoe/html/2409.02060.md:657-668`).
- **No numerical table for Section 4.1 ablations:** Most Section 4.1 ablations (granularity, shared experts, EC vs. TC, upcycling) are presented only as W&B-linked curve plots without exact endpoint tables in the paper text.
- **Confounded cross-model comparisons:** Table 4/5 comparisons against DeepSeekMoE-16B, Llama2-7B, and Qwen1.5-MoE differ in pretraining data (5.1T DCLM-heavy English corpus vs. 2T bilingual corpus for DeepSeekMoE-16B) and adaptation mixes (`extract/muennighoff2024-olmoe/html/2409.02060.md:617,2604-2612`).
- **No hyperparameter sweeps on LBL or z-loss weights:** Fixes \(\alpha=0.01\) and \(\beta=0.001\) without tuning (`extract/muennighoff2024-olmoe/html/2409.02060.md:715,737`), and does not test auxiliary-loss-free balancing.

### Leads Worth Fetching

- Gale et al. (2022), *MegaBlocks: Efficient Sparse Training with Mixture-of-Experts* — dropless MoE (`dMoE`) formulation used by OLMoE.
- Komatsuzaki et al. (2022), *Sparse Upcycling* — original upcycling claim directly challenged by OLMoE §4.1.5.
- DeepSeek-V2 / V3 technical reports — to check whether shared experts remain beneficial at 256-expert scale with auxiliary-loss-free routing.
