**Source:** *Towards a Science of Scaling Agent Systems* — [PDF](https://arxiv.org/pdf/2512.08296) · [arXiv](https://arxiv.org/abs/2512.08296)

- 2026-12-27 (Contributing-model: 4-neon): Grounded read of `extract/kim2025-scaling-agent-systems/html/2512.08296.md` for multi-try work organization survey.

---

## Layer 0 — Triage Card

- **Provenance:** Yubin Kim, Ken Gu, Chanwoo Park, Chunjong Park, Samuel Schmidgall, A. Ali Heydari, Yao Yan, Zhihan Zhang, Yuchen Zhuang, Yun Liu, Mark Malhotra, Paul Pu Liang, Hae Won Park, Yuzhe Yang, Xuhai Xu, Yilun Du, Shwetak Patel, Tim Althoff, Daniel McDuff, Xin Liu (Google Research, Google DeepMind, MIT). arXiv:2512.08296 (Dec 2025; revised extract includes 2026 updates).
- **Delta over baseline:** First controlled, token-budget-matched empirical scaling study across \(N = 260\) configurations spanning 5 canonical topologies (Single-Agent System [SAS] + 4 Multi-Agent System [MAS] topologies: Independent, Centralized, Decentralized, Hybrid), 6 agentic benchmarks, and 3 LLM families (OpenAI GPT-5 series, Google Gemini 2.0/2.5, Anthropic Claude Sonnet 3.7/4/4.5), replacing "more agents is all you need" heuristics with a 20-parameter predictive scaling regression.
- **Strongest supported claim, regime, and failure boundary:**
  - *Strongest claim:* **Capability saturation (baseline paradox)** is the single most robust effect across both cluster-robust inference (\(p = 0.004\)) and Holm-Bonferroni correction (\(p_{\text{Holm}} = 0.018\)): once single-agent baseline performance exceeds \(P_{\text{SA}}^{*} \approx 45\%\), adding multi-agent coordination yields diminishing or negative returns (\(\hat{\beta}_{P_{\text{SA}} \times \log(1+n_a)} = -0.236\), naive \(p = 0.004\), cluster-robust \(p = 0.105\); 94% match rate across 16 SWE-bench/Terminal-Bench cells, \(p < 0.001\)).
  - *Regime & spread:* Overall mean MAS delta over SAS across all 6 benchmarks is \(-0.3\%\) (95% CI: \([-58.7\%, +77.2\%]\), \(\sigma = 37.5\%\)), spanning \(+80.8\%\) on parallel-decomposable Finance Agent (Centralized) to \(-70.0\%\) on sequential-constraint PlanCraft (Independent). The fitted model achieves cross-validated \(R^2_{\text{CV}} = 0.373\) (Intelligence Index) / \(0.413\) (task-grounded Agentic Capability Index [ACI]) and selects the optimal architecture on **87%** of held-out configurations.
  - *Failure boundaries:* (1) Strictly sequential tasks (PlanCraft) degrade universally under every MAS topology (\(-39.1\%\) to \(-70.0\%\)); (2) tool-heavy tasks (\(T = 16\) in WorkBench) suffer efficiency penalties (\(\hat{\beta}_{E_c \times T} = -0.096\), \(p_{\text{Holm}} = 0.026\), though cluster-robust \(p = 0.205\)); (3) out-of-sample extrapolation to frontier models (GPT-5.2, Gemini-3.0 Pro/Flash, Index = 75) systematically over-predicts Hybrid (\(+37.0\%\) error) and SAS (MAE = \(0.138\) vs. MAS MAE = \(0.061\)); (4) SWE-bench Verified and Terminal-Bench use only \(n = 20\) instances per cell (bootstrap 95% CIs \(\pm 20\) pp).
- **Adopt-when trigger:** Deploy MAS only when \(P_{\text{SA}} < 45\%\) AND the task naturally decomposes into parallel information streams with low sequential interdependence (\(D \lesssim 0.40\)). Use **Centralized** when verification/synthesis is critical (Finance Agent: \(+80.8\%\), \(A_e^{\text{trace}} = 4.4\times\)); use **Decentralized** for high-entropy parallel exploration or tool-heavy tasks where peer redundancy helps (BrowseComp-Plus: \(+9.2\%\), WorkBench: \(+5.6\%\)); stay with **SAS** on sequential planning or when \(P_{\text{SA}} \ge 45\%\). Avoid **Independent** (synthesis-only, no verification) and **Hybrid** (515% overhead).

---

## Layer 1 — Operational Spec

### 1. Canonical Topologies & Asymptotic Complexity (`extract/kim2025-scaling-agent-systems/html/2512.08296.md:94-137, 182-220, 1094-1097`)
All configurations match total reasoning-token budgets (mean \(\mu = 4{,}800\) tokens/trial, `md:553, 572`) and identical tool APIs/prompts (`md:169-175, 1116-1118`):
- **SAS:** 1 agent, max 10 iterations, \(O(k)\) LLM calls, 0 communication overhead, \(O(k)\) memory. Maximizes context integration (unified memory stream).
- **Independent MAS:** 3 agents + `synthesis_only` aggregator (concatenation without cross-validation or voting), \(O(nk) + O(1)\) calls, overhead \(O = 58\%\), message density \(c = 0.00\). Isolates pure parallelism without verification.
- **Centralized MAS:** 1 orchestrator + 3 sub-agents, up to \(r = 5\) orchestration rounds (3 iters/agent/round), \(O(rnk) + O(r)\) calls, overhead \(O = 285\%\), \(c = 0.39\). Introduces a hierarchical verification bottleneck.
- **Decentralized MAS:** 3 agents, \(d = 3\) all-to-all sequential debate rounds (3 iters/round), \(O(dnk) + O(1)\) calls, overhead \(O = 263\%\), \(c = 0.41\). Peer consensus without hierarchy.
- **Hybrid MAS:** Orchestrator + lateral peer communication phases, \(O(rnk) + O(r) + O(p)\) calls, overhead \(O = 515\%\), \(c = 0.24\).

### 2. Communication Topology Overhead & Parallel vs. Sequential Scaling (`md:553-603, 635, 643-650`)
Empirical coordination constants across \(N = 260\) configurations (Table 5, `md:553-567`):

| Metric | SAS | Independent | Decentralized | Centralized | Hybrid |
|---|---:|---:|---:|---:|---:|
| Success Rate (\(S\)) | 0.466 | 0.370 | 0.477 | 0.463 | 0.452 |
| Reasoning Turns (\(T\)) | \(7.2 \pm 2.1\) | \(11.4 \pm 3.2\) | \(26.1 \pm 7.5\) | \(27.7 \pm 8.1\) | \(44.3 \pm 12.4\) |
| Overhead (\(O\%\)) | 0 | 58 | 263 | 285 | 515 |
| Message Density (\(c\)) | 0.00 | 0.00 | 0.41 | 0.39 | 0.24 |
| Redundancy (\(R\)) | 0.00 | \(0.48 \pm 0.09\) | \(0.50 \pm 0.06\) | \(0.41 \pm 0.06\) | \(0.46 \pm 0.04\) |
| Efficiency (\(E_c\)) | 0.466 | 0.234 | 0.132 | 0.120 | 0.074 |
| Trace Error Amp (\(A_e^{\text{trace}}\)) | 1.0 | 17.2 | 7.8 | 4.4 | 5.1 |
| Success / 1K Tokens | 67.7 | 42.4 | 23.9 | 21.5 | 13.6 |

- **Super-linear turn scaling (`md:574-587`):** Total turns grow as \(T = 2.72 \times (n + 0.5)^{1.724}\) (\(R^2 = 0.974\), 95% CI on exponent \([1.685, 1.763]\), \(p < 0.001\)). Extrapolating predicts \(\approx 69\) turns at \(n = 6\) and \(\approx 157\) turns at \(n = 10\) (\(9.5\times\)–\(21.8\times\) SAS). Under fixed token budgets, per-agent reasoning capacity becomes prohibitively thin beyond **3–4 agents** (`md:586, 645`).
- **Agent-count scaling curves (`md:635`):** Sweeping \(n_a \in \{1, 3, 5, 7, 9\}\) shows model-dependent peaks: Gemini-2.0 Flash peaks at 7 agents before degrading, while stronger Gemini-2.5 Pro peaks earlier (diminishing returns beyond 5 agents in Centralized, earlier in Decentralized).
- **Logarithmic message-density saturation (`md:588-603`):** Among communicating MAS (\(c > 0\)), \(S = 0.73 + 0.28 \ln(c)\) (\(R^2 = 0.68\), \(p < 0.001\)), plateauing around \(c^* \approx 0.39\) messages/turn (Centralized/Decentralized). Pushing overhead past 400% (Hybrid: 515% vs. Centralized: 285%) yields \(-2.4\%\) relative (\(-1.1\) pp, \(p = 0.542\), non-significant) while dropping token efficiency \(5.0\times\) below SAS (13.6 vs. 67.7 successes/1K tokens, `md:649`).
- **Three operational overhead regimes (`md:630`):** Under-coordination (\(O < 100\%\): \(\Delta S \approx +2\text{--}4\%\)); Optimal band (\(200\% < O < 300\%\): Centralized/Decentralized, \(E_c \approx 0.16\)); Over-coordination (\(O > 400\%\): Hybrid, \(E_c \approx 0.11\), protocol failure modes dominate).

### 3. When Communication Helps vs. Hurts (`md:273-322, 604-642, 1013-1049`)
- **Benchmark-by-benchmark deltas vs. SAS (`md:235, 273-305, 1199-1341`):**
  - *Finance Agent* (\(T = 5\), \(D = 0.407\), SAS \(0.349\)): **Centralized \(+80.8\%\)** (\(0.631\)), Decentralized \(+74.5\%\) (\(0.609\)), Hybrid \(+73.1\%\) (\(0.604\)). Parallelizable sub-streams (news, SEC filings, operational impact) + numerical synthesis. Information gain \(\Delta \mathcal{I}\) correlates strongly with MAS-SAS gap (\(r = 0.71\), \(p < 0.001\); successes mean \(1.4\) bits vs. failures \(0.4\) bits, `md:639`).
  - *BrowseComp-Plus* (\(D = 0.839\), SAS \(0.318\)): **Decentralized \(+9.2\%\)** (\(0.347\)), Centralized \(+0.2\%\), Independent \(-35\%\). High-entropy search space benefits from peer exploration, but world ambiguity keeps \(\Delta \mathcal{I}\) non-significant (`md:641`).
  - *WorkBench* (\(T = 16\), \(D = 0.000\), SAS \(0.629\)): **Decentralized \(+5.6\%\)** (\(0.664\)), Centralized/Hybrid \(-1.2\%\). High baseline + 16-tool complexity leave tiny margin; Hybrid collapses on tool-heavy tasks.
  - *Terminal-Bench* (\(T = 2\), \(D = 0.414\), SAS \(0.344\), \(n = 20\)): Independent \(+1.7\%\) (\(0.350\)), Centralized \(-19.2\%\) (\(0.278\)). Low tool count limits orchestration value.
  - *SWE-bench Verified* (\(T = 7\), \(D = 0.255\), SAS \(0.522\), \(n = 20\)): Universal slight degradation — Hybrid \(-2.1\%\), Centralized \(-3.1\%\), Decentralized \(-5.4\%\), Independent \(-14.9\%\). High SAS baselines (\(>45\%\)) trigger capability saturation (`md:301`).
  - *PlanCraft* (\(T = 4\), \(D = 0.419\), SAS \(0.568\)): **Universal collapse** — Hybrid \(-39.1\%\), Decentralized \(-41.5\%\), Centralized \(-50.3\%\), Independent \(-70.0\%\). Strictly sequential crafting dependencies cause artificial subtask splitting that wastes token budget on redundant coordination messages (\(\Delta \mathcal{I}\) vs. gain: \(r = 0.18\), \(p = 0.22\), `md:277-287, 310`).
- **Decomposability beats raw complexity (`md:310`):** Finance Agent (\(D = 0.407\), \(+80.8\%\)) and PlanCraft (\(D = 0.419\), \(-70.0\%\)) have nearly identical domain complexity \(D\), proving **sequential interdependence** (not complexity alone) governs whether communication helps or hurts.
- **Diversity-redundancy trade-off (`md:375-388, 608`):** Redundancy \(R\) has a small positive interaction with team size (\(\hat{\beta}_{R \times n_a} = 0.024\), \(p = 0.034\)), but excessive overlap (\(R > 0.50\)) correlates negatively with success (\(r = -0.136\), \(p = 0.004\)); optimum sits near \(R \approx 0.41\) (Centralized median). Successful runs show higher shared-token entropy (\(\approx 1.8\) bits, \(p < 0.001\)) and lower contradictory assertion mass (median \(2.3\%\) vs. \(8.1\%\) in failures).

### 4. Verification & Error Amplification Bottlenecks (`md:137, 365, 604-631`)
- **Verification bottleneck controls error cascade:** Without verification, **Independent MAS** amplifies trace-level errors \(17.2\times\) (95% CI: \([14.3, 20.1]\)) and increases factual errors by \(+4.6\%\). Adding verification cuts trace-level error amplification to \(7.8\times\) (Decentralized), \(5.1\times\) (Hybrid), and **\(4.4\times\) (Centralized, 95% CI: \([3.8, 5.0]\))** (`md:565, 606, 630`), yielding \(22.7\%\) average factual error absorption (95% CI: \([20.1\%, 25.3\%]\), peaking at \(31.4\%\) on Finance Agent).
- **Error taxonomy by topology (`md:616-628`):**
  - *Logical Contradiction* (SAS \(12.3\text{--}18.7\%\)): Centralized \(9.1\%\) (\(-36.4\%\)), Decentralized \(11.5\%\), Independent \(16.8\%\).
  - *Numerical Drift* (SAS \(20.9\text{--}24.1\%\)): Centralized/Decentralized \(18.3\%\) (\(-24\%\)), Independent \(23.2\%\), Hybrid amplifies to \(26.4\%\).
  - *Context Omission* (SAS \(15.8\text{--}25.2\%\)): Centralized \(8.3\%\) (\(-66.8\%\)), Decentralized \(11.2\%\), Independent \(24.1\%\).
  - *Coordination Failure* (MAS-only): Independent \(0\%\), Centralized \(1.8\%\), Decentralized \(3.2\%\), **Hybrid \(12.4\%\)** (protocol complexity breaks down).
- **Heterogeneous capability mixing (`md:614, 679, 1152-1169`):** On BrowseComp-Plus (13 mixed configs), Centralized heterogeneous teams uniformly underperform homogeneous strong baselines (mean \(-12.6\) pp; high-capability sub-agents beat high-capability orchestrators across all 3 families), while Decentralized mixed teams achieve marginal \(+2.0\) pp gains (mostly from the stronger constituent model). Mixing does **not** bypass capability saturation.

### 5. Baselines, Robustness & Limitations (`md:655-691, 866-1012, 1170-1198`)
- **Statistical robustness (`md:659-674, 1178-1198`):** Under naive OLS (\(N = 260\)), key predictors are significant, but clustering at the dataset level (\(G = 6\), CR1, \(t_5\)) inflates SEs up to \(2.9\times\): only `single_agent_baseline` (\(p = 0.004\)) and `error_x_baseline` (\(p = 0.030\)) survive cluster-robust inference at \(\alpha = 0.05\); `efficiency_x_tools` (\(p = 0.205\)) and `baseline_x_agents` (\(p = 0.105\)) become directional. Under Holm-Bonferroni on naive \(p\)-values (19 hypotheses), `log_tools` (\(p < 0.001\)), `single_agent_baseline` (\(p = 0.018\)), and `efficiency_x_tools` (\(p = 0.026\)) survive.
- **Capability metric & cross-vendor caveat (`md:667-670, 985-1011`):** Intelligence Index correlates only moderately with ACI (\(r = 0.45\)). Three held-out models sharing Index = 75 show divergent SAS scores (GPT-5.2 \(0.45\), Gemini-3.0 Pro \(0.36\), Gemini-3.0 Flash \(0.34\)) yet converge to similar best MAS (\(0.48\text{--}0.50\)).
- **Key limitations (`md:675-691`):** Fixed natural-language token serialization (no latent communication); frozen prompts not tuned per architecture/family; only 6 benchmarks with \(n = 20\) on SWE-bench/Terminal-Bench; LODO cross-domain absolute prediction is weak even though within-domain architecture selection hits 87%.
