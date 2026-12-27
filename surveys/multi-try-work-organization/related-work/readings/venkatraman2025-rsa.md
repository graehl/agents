**Source:** *Recursive Self-Aggregation Unlocks Deep Thinking in Large Language Models* — [PDF](https://arxiv.org/pdf/2509.26626) · [arXiv](https://arxiv.org/abs/2509.26626)

- 2026-12-27 (Contributing-model: 4-neon): Grounded read of `extract/venkatraman2025-rsa/html/2509.26626.md` for multi-try work organization survey.

---

## Layer 0 — Triage Card

- **Provenance:** Siddarth Venkatraman\*, Vineet Jain\*, Sarthak Mittal\*, Vedant Shah, Johan Obando-Ceron, Yoshua Bengio, Brian Bartoldson, Bhavya Kailkhura, Guillaume Lajoie, Glen Berseth, Nikolay Malkin, Moksh Jain (Mila – Québec AI Institute, Université de Montréal, McGill University, LawZero, LLNL, University of Edinburgh), 2025, arXiv:2509.26626 (ICML-formatted preprint; code: [rsa-llm/RSA](https://github.com/rsa-llm/RSA), [rsa-llm/RSA-ARC](https://github.com/rsa-llm/RSA-ARC)).
- **Delta over baseline:** Proposes **Recursive Self-Aggregation (RSA)**, a verifier-free hybrid test-time scaling loop that maintains a population of \(N\) candidate reasoning chains and iteratively updates it for \(T\) rounds by uniformly subsampling \(K\)-sized subsets without replacement and prompting the same LLM to synthesize an improved solution (`extract/venkatraman2025-rsa/html/2509.26626.md:98-127`). Also introduces **aggregation-aware RL** (RLOO on a 50/50 mix of standard and \(K=4\) aggregation prompts) because standard RL post-training degrades test-time RSA (`md:142-168, 360-368, 555-557`).
- **Strongest supported claim, regime & failure boundary:** On Qwen3-4B-Instruct-2507 (\(N=16, K=4, T=10\), evaluated by uniform random pick from \(\mathcal{P}_T\)), RSA beats budget-matched majority voting (\(N \times T = 160\) samples), budget-matched self-verified rejection sampling, 10-step sequential self-refinement (\(K=1, N=1\)), and single-step self-aggregation (\(T=1, K=4\)) on 5 of 6 benchmarks—e.g., AIME-25 **73.18%** vs. **68.33%** (MV), **53.33%** (self-refinement), **48.23%** (rejection sampling), **43.91%** (base); HMMT-25 **47.55%** vs. **39.17%** (self-refinement) and **35.00%** (MV); LiveCodeBench-v6 **56.72%** vs. **51.40%** (self-refinement) (`md:197-294`). On ARC-AGI-2 public eval, Gemini 3 Flash + RSA (\(N=16, K=4, T=10\), using API-summarized reasoning traces) rises from **37.78%** to **59.31%**, beating Gemini 3 Deep Think at \(\sim 10\%\) of the cost (`md:193-195, 575-577`). *Failure boundaries:* (1) On multiple-choice factual recall (SuperGPQA), budget-matched majority voting (**48.2%**) beats RSA (**47.39%**) (`md:274, 294`); (2) Reasoning Gym Cognition+ARC regresses after \(T=5\) (`md:312`); (3) Pass@\(N\) acts as an empirical ceiling and drops \(6\text{--}8\%\) over steps on LiveCodeBench-v6 (`md:330-332`); (4) Scaling \(N\) too high relative to \(K\) and \(T\) slows mixing and slightly hurts Pass@1 (`md:324-332, 511-513`); (5) Standard RL hurts RSA on 4 of 5 tasks (`md:366-368`).
- **Adopt-when trigger:** Single-turn reasoning or code-synthesis tasks without a reliable external verifier where candidate chains fit \(K \in \{2,3,4\}\) in context and partial correct steps can be recombined across attempts. Do **not** rely on RSA as a drop-in for pure multiple-choice factual recall (majority vote wins) or long-horizon multi-turn trajectories that overflow context at \(K \ge 2\).

---

## Layer 1 — Operational Spec

### 1. Mechanism: Parallel-to-Serial Population Mixing (`extract/venkatraman2025-rsa/html/2509.26626.md:98-140, 461-499`)
- **State:** Population \(\mathcal{P}_t = \{\tau_1^{(t)}, \dots, \tau_N^{(t)}\}\) of \(N\) reasoning chains (default \(N=16\)), initialized by \(N\) independent samples \(\tau_i^{(1)} \sim p_\theta(\cdot \mid \mathbf{x})\) at temperature \(1.0\), \(\text{top\_p}=1.0\), \(\text{min\_p}=1.0\) (`md:104-110, 561`).
- **Subsampling & Aggregation:** For \(t = 1, \dots, T-1\) (default \(T=10\)), draw \(N\) independent subsets \(S_i^{(t)} \subseteq \mathcal{P}_t\) of size \(K\) (default \(K=4\)) uniformly without replacement, and generate \(\tau_i^{(t+1)} \sim p_\theta(\cdot \mid S_i^{(t)}, \mathbf{x})\) via a lightweight aggregation prompt (`md:111-125, 471-499`). No external verifier or explicit scoring is used; verification is implicit inside the LLM (`md:80-82`).
- **Distinction from shared-summary loops:** Unlike Madaan et al. (2025) PDR—where all next-round candidates condition on one shared summary context—RSA samples independent \(K\)-subsets per child to preserve population diversity (`md:457-459`).
- **Termination:** Uniform random sample \(\hat{\tau} \sim \mathrm{Uniform}(\mathcal{P}_T)\) in all main experiments (no final majority vote needed once the population converges, `md:127`).
- **Interface for closed-CoT models (ARC-AGI-2):** Because Gemini 3 Flash hides raw CoT, the system prompt requests a summarized reasoning trace alongside the answer; RSA aggregates those summaries (`md:195, 577`).

### 2. Quantitative Results vs. Baselines (`md:197-294, 546-553`)
Pass@1 on Qwen3-4B-Instruct-2507 (4 seeds except SuperGPQA 1 seed; MV and rejection sampling budget-matched at \(N \times T = 160\) generations; self-refinement \(N=1, K=1, T=10\); single-step self-aggregation \(K=4, T=1\)):

| Method | AIME-25 | HMMT-25 | LiveCodeBench-v6 | RG Games | RG Cog+ARC | SuperGPQA |
| --- | :---: | :---: | :---: | :---: | :---: | :---: |
| Reference (Pass@1) | 43.91 | 27.17 | 49.63 | 53.88 | 42.31 | 41.85 |
| Rejection sampling (\(160\)) | 48.23 | 32.76 | 50.90 | 56.41 | 45.11 | 46.18 |
| Self-refinement (\(K=1, T=10\)) | 53.33 | 39.17 | 51.40 | 65.50 | 49.17 | 43.5 |
| Majority voting (\(160\)) | 68.33 | 35.00 | -- | 65.15 | 46.07 | **48.2** |
| Single-step Agg (\(K=4, T=1\)) | \(56.51 \pm 3.06\) | \(36.15 \pm 1.26\) | \(51.94 \pm 0.15\) | \(65.21 \pm 0.98\) | \(48.63 \pm 0.81\) | 45.91 |
| **RSA (\(N=16, K=4, T=10\))** | **\(73.18 \pm 2.20\)** | **\(47.55 \pm 1.00\)** | **\(56.72 \pm 0.65\)** | **\(68.98 \pm 1.10\)** | **\(51.96 \pm 2.24\)** | 47.39 |

- **Cross-model generality (`md:296-298, 563-573`):** Consistent gains across Qwen3-4B-Instruct-2507, Qwen3-30B-A3B-Instruct-2507 (MoE), Qwen3-4B-Thinking-2507 (long CoT), gpt-oss-20b (medium), and NVIDIA-Nemotron-Nano-9B-v2 (hybrid SSM). Qwen3-4B + RSA matches DeepSeek-R1 and o3-mini (high) (`md:35, 298`).
- **ARC-AGI-2 (`md:35, 193-195`):** Gemini 3 Flash improves from **37.78%** to **59.31%** at \(N=16, K=4, T=10\) (Low/Med/High in Fig. 1 use \(T=2, 5, 9\)).

### 3. Hyperparameter & Diversity Dynamics (`md:300-355, 501-527`)
- **Aggregation set size \(K\):** Biggest jump is \(K=1 \to K=2\) (proving cross-trajectory recombination beats single-chain self-refinement); diminishing returns beyond \(K=3\) due to long-context attention limits (`md:314-316`).
- **Population size \(N\) vs. mixing speed:** Larger \(N\) raises baseline Pass@\(N\) (asymptotic ceiling), but shrinks the Pass@\(N - \text{Pass@1}\) gap more slowly for fixed \(K\). Scaling \(N\) to \(32\) at fixed \(K=4, T=10\) slightly drops Pass@1 on AIME-25 and RG Games because good chains fail to mix in time (`md:324-332, 511-513`).
- **Diversity trajectory (`md:503-513`):** Average ModernBERT cosine distance spikes after step \(t=2\) then decays; larger \(K\) decays diversity faster (faster mixing).
- **Compute-budget rule (`md:344-355`):** When \(T\) is large, keep \(N\) large and \(K\) small; when \(T\) is latency-capped and \(K\) is context-capped, shrink \(N\) so the pool mixes within \(T\) steps.

### 4. Aggregation-Aware RL (`md:142-168, 356-368, 555-557`)
- **Finding:** Standard RLOO (300 steps, \(\beta=0\), DeepScaleR 16k math + 6 RG tasks) *degrades* RSA relative to the base Qwen3-4B policy on 4 of 5 benchmarks due to train/test distribution shift (`md:366-368`).
- **Fix:** Mixing 50% standard prompts and 50% \(K=4\) aggregation prompts (max prompt length 33,792) during RLOO outperforms standard RL on all 5 tasks and beats the base model on 4 of 5 (outlier: AIME-25), with strong out-of-domain transfer to LiveCodeBench despite zero coding problems in RL training (`md:366-368, 557`).

### 5. Limitations (`md:294, 312, 316, 330, 368, 551, 579-581`)
- Single-step aggregation cannot scale past \(K=4\) without context degradation (`md:551`), and RSA itself assumes full reasoning chains (or summaries) fit \(K\)-at-a-time in context—untested on multi-turn tool-using agent trajectories.
- No explicit fitness/filtering mechanism; Pass@\(N\) degrades by \(6\text{--}8\%\) over steps on LiveCodeBench-v6 as correct code solutions can be lost during unweighted mixing (`md:330, 581`).
- Self-refinement baseline (\(N=1, K=1, T=10\)) uses \(10\times\) fewer total generations than RSA (\(N=16, T=10\)), whereas MV and rejection sampling are budget-matched at \(160\) (`md:286-292, 548-551`).
