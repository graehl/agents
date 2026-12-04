# Fine-Grained Mixture-of-Experts

> **Grounding mode:** Grounded (fetched HTML extracts read in full; citation-verified).

Fine-grained MoE replaces the conventional coarse MoE design—where each expert matches a full dense FFN (\(G = d_{\text{ff}} / d_{\text{expert}} = 1\), e.g., Switch, GShard, Mixtral-8x7B)—by splitting each expert's intermediate dimension by a **granularity** factor \(G > 1\) (equivalently \(m\) in `dai2024-deepseekmoe`) and activating \(G\times\) as many experts per token so that total parameters and active FFN FLOPs remain constant.

## Mechanism & Nearest Alternatives

For expansion rate \(E = N_{\text{MoE}} / N_{\text{ff}}\) and granularity \(G = d_{\text{ff}} / d_{\text{expert}}\), each MoE layer has \(N_{\text{expert}} = G \cdot E\) small experts and routes each token to \(K \propto G\) of them. Combinatorial routing capacity grows exponentially in \(G\) at fixed \(E\) (\(\binom{GE}{GK} \le 2^{GE}\)): splitting 16 experts (top-2, \(\binom{16}{2}=120\) combinations) by \(m=4\) yields 64 experts (top-8, \(\binom{64}{8} = 4{,}426{,}165{,}368\) combinations).

Nearest architectural alternatives and co-design choices:
1. **Coarse MoE (\(G=1\), e.g., GShard, Mixtral-8x7B):** Lower routing and all-to-all dispatch overhead, but far fewer expert combinations and lower specialization (`dai2024-deepseekmoe`, `krajewski2024-fgmoe-scaling`, `muennighoff2024-olmoe`).
2. **Shared expert isolation (`dai2024-deepseekmoe` vs. `muennighoff2024-olmoe`):** Dedicating \(K_s\) always-active experts to capture common knowledge while reducing active routed experts by \(K_s\)—**contested** at fine granularity (see below).
3. **Dense Transformers (iso-FLOP or iso-total-params):** Simpler kernels and higher attention-to-FFN parameter ratio, but require \(2\times\)–\(40\times\) more training FLOPs for equivalent loss depending on compute regime (`krajewski2024-fgmoe-scaling`, `muennighoff2024-olmoe`).
4. **Routing & initialization variants:** Dropless token-choice vs. Expert Choice routing; from-scratch training vs. sparse upcycling from a dense checkpoint.

## Graded Effectiveness Claims

- **Fine-grained expert segmentation (\(G \ge 4\)) substantially outperforms coarse MoE (\(G=1\)) at iso-parameters and iso-FLOPs** — `reproduced` (independently confirmed across `dai2024-deepseekmoe`, `krajewski2024-fgmoe-scaling`, and `muennighoff2024-olmoe`):
  - `dai2024-deepseekmoe`: at 2B/100B tokens, DeepSeekMoE (1+63 experts, \(0.25\times\) FFN) beats iso-FLOP GShard 2B (16 experts, top-2) on Pile loss (\(1.808\) vs. \(1.867\)) and matches GShard\(\times 1.5\) (\(1.808\)); at 145B/245B tokens, DeepSeekMoE 145B (4+128, \(0.125\times\) FFN) beats GShard 137B on Pile (\(1.876\) vs. \(1.961\)) and MMLU (\(39.4\) vs. \(26.3\)).
  - `krajewski2024-fgmoe-scaling`: across \(>100\) C4 runs (\(129\text{M}\)–\(3.7\text{B}\) params, \(16\text{B}\)–\(130\text{B}\) tokens, Expert Choice routing), loss follows \(\mathcal{L}(N,D,G) = c + (g G^{-\gamma} + a) N^{-\alpha} + b D^{-\beta}\) (\(\gamma = 0.58\) at \(E=64\), \(\text{RMSE}=0.015\)); \(G=1\) is suboptimal at nearly all compute budgets, and compute-optimal \(G\) increases with FLOP budget (\(G=8\) at \(3\times 10^{18}\) FLOPs to \(G=32\)–\(64\) above \(10^{22}\) FLOPs).
  - `muennighoff2024-olmoe`: at 1.3B active / 6.9B total (130B tokens, dropless token choice), moving from 8 experts (top-1) to 32 (top-4) improves HellaSwag and MMLU by \(\sim 10\%\), with diminishing returns (+1–2%) from 32 (top-4) to 64 (top-8).
- **Compute-optimal fine-grained MoE remains more FLOP-efficient than dense Transformers at all compute budgets (widening gap with scale)** — `single-source` (scaling-law extrapolation in `krajewski2024-fgmoe-scaling`; partially corroborated at finite overtrained scale by `muennighoff2024-olmoe` and `dai2024-deepseekmoe`): `krajewski2024-fgmoe-scaling` predicts \(20\times\) FLOP savings at \(10^{20}\) FLOPs rising to \(>40\times\) above \(10^{25}\) FLOPs (rebutting Clark et al. 2022's fixed-\(D\) crossover). In a controlled 130B-token overtrained run, `muennighoff2024-olmoe` measures \(\sim 3\times\) token/FLOP savings and \(\sim 2\times\) wall-clock speedup on 128 H100s (1.3B active / 6.9B total MoE vs. 1.3B dense).
- **Shared expert isolation improves fine-grained MoE quality** — `contested` (`dai2024-deepseekmoe` vs. `muennighoff2024-olmoe`; detailed below).
- **Dropless token-choice routing beats Expert Choice on causal LM benchmarks at equal tokens** — `single-source` (quality) / `reproduced` (EC throughput advantage & causal-LM drawbacks): `muennighoff2024-olmoe` finds dropless TC beats EC on all evaluated benchmarks at equal tokens while EC is \(\sim 20\%\) faster (29,400 vs. 24,400 tok/s/device).
- **Sparse upcycling from an overtrained dense model loses its advantage quickly** — `contested` (`muennighoff2024-olmoe` vs. Komatsuzaki et al. 2022): upcycling OLMo-1B (2T tokens) is caught by a from-scratch MoE at 500B tokens (25% of dense compute, vs. 120% in Komatsuzaki et al.) and surpassed by 600B tokens.

## Contested Results: The Shared-Expert Disagreement

Whether isolating always-active **shared experts** helps once experts are already fine-grained is directly **contested** between `dai2024-deepseekmoe` and `muennighoff2024-olmoe`:

- **What `dai2024-deepseekmoe` actually ablated:** In Section 4.4 (Figure 3), DeepSeekMoE tests isolating 1 shared expert *only on top of coarse GShard* (16 experts, top-2 \(\to\) 1 shared + 15 routed, top-1) and sees broad benchmark gains. It then increases granularity *while keeping the shared expert* (32 = 1+31, 64 = 1+63). At 64 experts, it varies the shared count across 1, 2, and 4 shared experts (Pile loss \(1.808\), \(1.806\), \(1.811\))—**it never runs a 0-shared-expert baseline at 32 or 64 fine-grained experts**. Its inference ablation (disabling the trained shared expert jumps Pile loss \(1.808 \to 2.414\)) shows post-hoc reliance, not that training from scratch without a shared expert would underperform.
- **What `muennighoff2024-olmoe` ablated:** In Section 4.1.3 (Figure 6), OLMoE directly tests **0 shared** (32 routed, top-4, \(\binom{32}{4}=35{,}960\) combinations) against **1 shared + 31 routed** (top-3, \(\binom{31}{3}=4{,}495\) combinations) at iso-parameters and iso-FLOPs (~130B tokens, softmax + LBL \(\alpha=0.01\)), and finds that **shared experts perform slightly worse**. OLMoE attributes this to eliminating \(87.5\%\) of possible expert combinations, counteracting any redundancy reduction.
- **Unresolved axes:** The two ablations differ in granularity (16 vs. 32 experts), routing/load-balancing interaction (LBL \(\alpha=0.01\) forces uniform routed usage; auxiliary-loss-free sigmoid routing at \(E=256\) as in DeepSeek-V3 is untested in OLMoE), and scale (2B/100B vs. 7B/130B). Consequently, shared-expert isolation at high granularity (\(E \ge 32\)) has **no controlled positive ablation** in either paper, though it remains widely used in production (DeepSeek-V2/V3, Qwen-MoE) partly for systems overlap (hiding all-to-all communication behind shared-expert compute).

## Negative Results & Baseline Sensitivity

- **Diminishing returns & extreme-granularity degradation:** `muennighoff2024-olmoe` sees only +1–2% downstream gains moving from 32 (top-4) to 64 (top-8) experts in an overtrained 1B-active model, declining to follow `krajewski2024-fgmoe-scaling`'s compute-optimal prediction of 256 experts (\(G=32\)). `krajewski2024-fgmoe-scaling` documents both wall-clock crossover (\(G=8\) beats \(G=16\) in wall-clock time on A100 for \(64\times 7\text{M}\) due to routing overhead) and outright loss degradation at extreme \(G=64\) when routing parameters exceed active expert parameters (\(d_{\text{model}}=256, E=64\)).
- **Attention-capacity bottleneck on multiple-choice tasks:** `dai2024-deepseekmoe` finds that DeepSeekMoE 16B (2.8B active, 0.5B attention params) and 145B match iso-data dense 7B/67B models on language modeling and knowledge QA (TriviaQA, NQ) at 40% / 28.5% FLOPs, yet consistently **lag on multiple-choice tasks** (MMLU \(45.0\) vs. \(48.2\) at 16B; \(39.4\) vs. \(45.1\) at 145B; C-Eval/CMMLU similar), attributing the gap to smaller attention capacity.
- **First-layer routing pathology (convergent finding):** `dai2024-deepseekmoe` keeps layer 1 dense in 16B/145B because layer-1 load balance converges slowly; `muennighoff2024-olmoe` independently observes that layer 0 has markedly slower router saturation than deeper layers.
- **Stability sensitivity:** `krajewski2024-fgmoe-scaling` finds an extra LayerNorm before MoE output is crucial for \(G>1\); `muennighoff2024-olmoe` finds standard normal init diverges only around 450B tokens (fixed by truncated normal init, RMSNorm, QK-Norm, and router z-loss), and that *removing* LBL during SFT/DPO improves adapted average score (\(54.0\) vs. \(52.8\) SFT; \(57.7\) vs. \(57.1\) DPO).

---

## Per-Paper Digests

### dai2024-deepseekmoe

- **Primary source:** [HTML](https://arxiv.org/html/2401.06066) · [PDF](https://arxiv.org/pdf/2401.06066)
- **Reading note:** [`../related-work/readings/dai2024-deepseekmoe.md`](../related-work/readings/dai2024-deepseekmoe.md)

Proposes fine-grained expert segmentation (\(mN\) experts, \(mK\) activated) and shared expert isolation (\(K_s\) always-active experts). Validates across 2B (100B tokens), 16.4B/2.8B active (2T tokens), and a preliminary 144.6B/22.2B active run (245B tokens): DeepSeekMoE 2B matches GShard\(\times 1.5\) and approaches Dense\(\times 16\) on Pile loss (\(1.808\) vs. \(1.808 / 1.806\)); DeepSeekMoE 16B matches DeepSeek 7B Dense on most tasks at \(40.5\%\) of FLOPs (\(74.4\text{T}\) vs. \(183.5\text{T}\) per 4K tokens) while lagging on MMLU/C-Eval/CMMLU due to lower attention capacity; DeepSeekMoE 145B strongly beats GShard 137B and approaches DeepSeek 67B at \(28.5\%\) FLOPs. Does not ablate 0 shared experts at 32/64-expert granularity.

### krajewski2024-fgmoe-scaling

- **Primary source:** [HTML](https://arxiv.org/html/2402.07871) · [PDF](https://arxiv.org/pdf/2402.07871)
- **Reading note:** [`../related-work/readings/krajewski2024-fgmoe-scaling.md`](../related-work/readings/krajewski2024-fgmoe-scaling.md)

Establishes a joint Chinchilla-style scaling law \(\mathcal{L}(N,D,G) = c + (g G^{-\gamma} + a) N^{-\alpha} + b D^{-\beta}\) over \(>100\) Expert-Choice MoE runs on C4 (\(E=64\), \(129\text{M}\)–\(3.7\text{B}\) params, \(16\text{B}\)–\(130\text{B}\) tokens, \(G \in [1, 16]\); plus an \(E=16\) appendix grid). Incorporating routing FLOPs (\(c_r = 14\)), derives compute-optimal \((N, D, G)\) showing \(G=1\) is suboptimal at nearly all budgets, optimal \(G\) increases with compute (\(8 \to 64\)), and MoEs maintain a widening \(20\times\)–\(>40\times\) FLOP advantage over dense models at all scales. Caveats: uses Expert Choice routing (not token choice), extrapolates 4–5 orders of magnitude in FLOPs, assumes compute-optimal rather than overtrained \(D\), and models routing cost via FLOPs rather than distributed communication.

### muennighoff2024-olmoe

- **Primary source:** [HTML](https://arxiv.org/html/2409.02060) · [PDF](https://arxiv.org/pdf/2409.02060)
- **Reading note:** [`../related-work/readings/muennighoff2024-olmoe.md`](../related-work/readings/muennighoff2024-olmoe.md)

Trains and fully open-sources OLMoE-1B-7B (6.9B total / 1.3B active, 64 experts, top-8, **0 shared experts**, dropless token-choice routing, RMSNorm + QK-Norm, LBL \(\alpha=0.01\), router z-loss \(\beta=0.001\)) on 5.133T tokens, achieving 54.1 5-shot MMLU pretrained and 57.7 avg after SFT+DPO. Controlled ablations confirm fine-grained experts (+10% MMLU/HellaSwag from 8 to 32 experts; diminishing +1–2% at 64), dropless TC over EC, and \(\sim 3\times\) FLOP / \(\sim 2\times\) wall-clock speedup over dense 1.3B, while **contesting** shared experts (slightly worse at 32 experts due to losing 87.5% of routing combinations) and sparse upcycling (caught at 500B tokens). Routing analysis reveals early saturation (~60% by 1% of pretraining, except slow layer 0), low co-activation, and strong domain/vocabulary specialization compared to Mixtral-8x7B.
