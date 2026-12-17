**Source:** *Score Centering Stabilizes Off-policy Reinforcement Learning* — [PDF](https://arxiv.org/pdf/2609.20807v1) · [arXiv](https://arxiv.org/abs/2609.20807v1)

## 2026-12-17

- **Contributing-model:** 4-neon-high
- **Purpose:** Grounded read for surveys/rl-post-training (concepts/off-policy-stabilizers.md).
- **Coverage read:** `extract/marek2026-score-centering/html/2609.20807v1.md:1-480` (full text including Appendices A and B).

### Core Mechanism and Claims

- **Diagnosis: drift under training-inference mismatch (TIM) as moving-teacher distillation.**
  - Under TIM, rollouts come from sampler \(q_{\theta}\) while gradients are computed through trainer \(p_{\theta} \neq q_{\theta}\), due to separate inference/training codebases or bugs, precision differences, floating-point non-associativity under differing input shapes (autoregressive decoding vs. sequence-parallel training), MoE router disagreement, or asynchronous update staleness (`extract/marek2026-score-centering/html/2609.20807v1.md:44-52,223`).
  - Controlled online vs. offline experiment on Qwen3-1.7B on Countdown with fixed sampler weight perturbation \(\theta_{\text{sampler}} = \theta_{\text{trainer}} + \Delta\theta\) shows an exact inversion: offline training is stable *only* with \(+1/0\) rewards (while \(0/-1\) diverges due to unbounded negative log-probs), whereas online training under TIM is *least* stable with \(+1/0\) rewards and most stable with group-centered rewards (`extract/marek2026-score-centering/html/2609.20807v1.md:72-88`).
  - Decomposing the expected per-prefix policy gradient under \(q\) via the covariance identity yields Eq. (3) (`extract/marek2026-score-centering/html/2609.20807v1.md:98-106`):
    \[
    \mathbb{E}_{q}[R\,s_{y_t}] = \underbrace{\mathbb{E}_{q}[R]\,\bar{s}}_{\text{drift}} + \underbrace{\mathrm{Cov}_{q}(R, s_{y_t})}_{\text{signal}}, \qquad s_{y_t} = \nabla_{\theta}\log p_{\theta}(y_t \mid y_{<t}), \qquad \bar{s} = \mathbb{E}_{q}[s_{y_t}].
    \]
  - On-policy (\(q = p\)), \(\bar{s} = \sum_{v} p_v \nabla_{\theta}\log p_v = 0\), so drift vanishes. Off-policy (\(q \neq p\)), \(\bar{s} = -\nabla_{\theta}\mathcal{H}(q, p)\) is the negative cross-entropy gradient distilling the trainer toward the sampler (`extract/marek2026-score-centering/html/2609.20807v1.md:98-112`). Because the sampler is a biased copy of the trainer refreshed every sync, this bias compounds in a positive feedback loop rather than converging like offline distillation toward a fixed teacher (`extract/marek2026-score-centering/html/2609.20807v1.md:88,110-112,227`).
  - **Why group centering does not remove drift:** Group centering makes advantages sum to zero over rollouts of a prompt, but drift occurs at *individual prefixes* where \(\mathbb{E}_{q}[A \mid y_{<t}] \neq 0\) (promising prefixes have positive expected advantage; prefixes containing mistakes have negative expected advantage). Group centering shrinks drift relative to \(+1/0\) rewards but leaves it nonzero precisely on signal-carrying prefixes (`extract/marek2026-score-centering/html/2609.20807v1.md:114-116`).

- **Score centering (SC) and exact composition with importance sampling (SC + TIS / SC + MIS).**
  - Vanilla SC replaces \(s_{y_t}\) with the deterministically centered score \(\tilde{s}_{y_t} = s_{y_t} - \bar{s}\) (Eq. (4)), giving zero drift at every prefix (Eq. (5)) (`extract/marek2026-score-centering/html/2609.20807v1.md:118-143`):
    \[
    \mathbb{E}_{q}[R\,\tilde{s}_{y_t}] = \mathrm{Cov}_{q}(R, s_{y_t}).
    \]
    The sole difference from the on-policy gradient \(\mathrm{Cov}_{p}(R, s_{y_t})\) is that the covariance is measured under \(q\) rather than \(p\); when \(p = q\), SC is an exact no-op (`extract/marek2026-score-centering/html/2609.20807v1.md:143`). Unlike classical reward baselines or score-function control variates (which reduce variance without changing mean on-policy), SC is a deterministic bias correction that achieves the same zero-drift expected update as an exact prefix value baseline without needing a critic (`extract/marek2026-score-centering/html/2609.20807v1.md:149-151`).
  - **Composing SC with arbitrary token-level importance weights \(w_v = f(r_v)\), \(r_v = p_v / q_v\):** Practical IS methods (TIS, MIS) clip or mask large ratios to control variance, which reintroduces drift (`extract/marek2026-score-centering/html/2609.20807v1.md:66,147`). Composing SC with \(f\) subtracts the expected *weighted* score (Eq. (11)) (`extract/marek2026-score-centering/html/2609.20807v1.md:322-336`):
    \[
    R\Big(w_{y_t}\,s_{y_t} - \mathbb{E}_{q}[w_{y_t}\,s_{y_t}]\Big), \qquad \mathbb{E}_{q}[w_{y_t}\,s_{y_t}] = \sum_{v} q_v\,w_v\,s_v.
    \]
    For TIS, \(f(r) = \min(r, 2.0)\); for MIS, \(f(r) = r \cdot \mathbf{1}\{0.5 \le r \le 5.0\}\) (`extract/marek2026-score-centering/html/2609.20807v1.md:326,408-411`). For exact vanilla IS (\(f(r) = r\)), \(q_v w_v = p_v\) so the centering term vanishes identically (`extract/marek2026-score-centering/html/2609.20807v1.md:348`).

- **Top-\(k\) tail-rescaled approximation, scalar loss, and cost/accuracy.**
  - Storing full fp32 sampler log-probs for Qwen3's \(152\text{K}\) vocabulary costs \(\approx 608\text{ KB/token}\) (\(\approx 20\text{ TB}\) for \(1024 \times 32\text{K}\) batches) (`extract/marek2026-score-centering/html/2609.20807v1.md:293`).
  - Instead, log only the sampler's top-\(k\) head \(H\) (default \(k = 128\)) plus the sampled token's log-prob, and reconstruct the tail \(T = \mathcal{V} \setminus H\) by rescaling the trainer distribution (Eq. (9)) (`extract/marek2026-score-centering/html/2609.20807v1.md:155,295-306,372`):
    \[
    \hat{q}_v = \begin{cases} q_v & v \in H \\ \rho\,p_v & v \in T \end{cases}, \qquad \rho = \frac{1 - \sum_{v \in H} q_v}{1 - \sum_{v \in H} p_v}.
    \]
  - Using \(\sum_{v \in T} p_v s_v = -\sum_{v \in H} p_v s_v\) and noting \(p_v / \hat{q}_v = 1 / \rho\) is constant on \(T\), the expected weighted score collapses to an \(O(k)\) head-only sum (Eqs. (10), (12)) and scalar autograd loss (Eqs. (8), (14)) (`extract/marek2026-score-centering/html/2609.20807v1.md:159-165,308-318,338-348,350-412`):
    \[
    \mathbb{E}_{\hat{q}}[\hat{w}_{y_t}\,s_{y_t}] = \sum_{v \in H}(q_v w_v - \alpha\,p_v)\,s_v, \qquad \alpha = \rho\,f(1/\rho),
    \]
    \[
    L = -R\Big(\operatorname{sg}[w_{y_t}]\log p_{y_t} - \sum_{v \in H}\operatorname{sg}[q_v w_v - \alpha\,p_v]\log p_v\Big),
    \]
    with tail masses floored at \(\epsilon = 10^{-6}\) in the reference JAX code (`extract/marek2026-score-centering/html/2609.20807v1.md:380-406`).
  - **Cost and top-\(k\) accuracy:** On matched hardware in the authors' custom JAX sampler, \(k = 128\) finishes within \(1\%\) of baseline wall-clock time on both 0.6B and 30B (vLLM/SGLang native top-\(k\) overhead was not measured) (`extract/marek2026-score-centering/html/2609.20807v1.md:320`). Top-128 captures \(> 99.9\%\) of sampler mass on average in every setting except 30B INT8 W/A + INT4 KV, where it captures \(99.45\%\) on average and \(95.8\%\) in the worst batch; both \(k = 32\) and \(k = 128\) match full-vocabulary SC across all tested settings (Figure 5) (`extract/marek2026-score-centering/html/2609.20807v1.md:414-422`).

- **Empirical results across synthetic weight noise, quantization, staleness, and 30B MoE.**
  - Shared objective: REINFORCE with group-centered binary \(\{-1,+1\}\) rewards, plain SGD (\(\text{lr}=10^{-2}\), 1 step/batch, 8 completions/prompt), no dynamic sampling or extra bells and whistles; baselines compared on a unified grid: Naive IS, TIS/CISPO (\([0, 2.0]\) clip), MIS/IcePop (\([0.5, 5.0]\) drop), PPO (\([0.8, 1.2]\) + dual clip 3), DAPO (\([0.8, 1.28]\) + dual clip 3), GSPO (\([0.9997, 1.0004]\) + dual clip 3), TOPR (\([0, 1.0]\) clip on neg), DPPO (TV \(\le 0.2\) drop) (`extract/marek2026-score-centering/html/2609.20807v1.md:191-193,428-460`).
  - **Synthetic weight noise (Qwen3-0.6B-Instruct, Countdown, 64 prompts/batch = 512 seqs, max len 512, 3 seeds):** Collapse happens earlier as noise grows (e.g., DPPO collapses around steps 160, 80, 20; TIS is stable at smallest noise but collapses around steps 180 and 40 at the two larger scales). At the largest noise scale, *only* SC, TIS + SC, and MIS + SC train stably (`extract/marek2026-score-centering/html/2609.20807v1.md:197-207,440`).
  - **Severe quantization & staleness (Qwen3-0.6B-Instruct, Countdown, 3 seeds):** Under an INT8 sampler (weights, activations, KV cache) with bf16 trainer, SC alone and SC + TIS / SC + MIS perform best. Under severe staleness (sampler synced only every 64 steps), **SC + TIS and SC + MIS outperform vanilla SC** because SC leaves the covariance evaluated under \(q\) rather than \(p\), so TIS/MIS partially corrects the sampling distribution while SC removes the residual drift. PPO and DAPO survive 64-step staleness but collapse under quantization and weight noise (`extract/marek2026-score-centering/html/2609.20807v1.md:209-220`).
  - **30B MoE scaling (Qwen3-30B-A3B-Base on INTELLECT-2 math, 16 prompts/batch = 128 seqs, max len 1024, no router replay, 1–5 seeds):**
    - FP8 sampler (weights/activations/KV): even naive PG stays stable over 800 steps, reaching \(58\%\) training accuracy (`extract/marek2026-score-centering/html/2609.20807v1.md:22,223,465`).
    - FP8 + FP4 KV cache: naive PG collapses within 200 steps and MIS collapses late; SC (\(52\%\)) and TIS (\(51\%\)) stay stable (`extract/marek2026-score-centering/html/2609.20807v1.md:223`).
    - INT8 W/A + INT4 KV cache: SC reaches \(30\%\), TIS \(12\%\), and every other method ends below \(5\%\) (`extract/marek2026-score-centering/html/2609.20807v1.md:223`).
  - Total experimental compute: 296 runs, \(\approx 6{,}180\) H100-hours (`extract/marek2026-score-centering/html/2609.20807v1.md:467-478`).

### Relevance to Survey

- Establishes the canonical **drift vs. reweighting-error decomposition** for off-policy / TIM stabilization in LLM RL: drift is \(\mathbb{E}_{q}[R]\,\bar{s}\), an additive bias that compounds under online weight syncing and is *not* eliminated by GRPO group centering or by clipped/masked IS (`extract/marek2026-score-centering/html/2609.20807v1.md:100-116,145-147`).
- Introduces a genuinely orthogonal stabilizer family—**deterministic additive score centering**—outside the multiplicative IS clip/mask grid (Table 1), with zero hyperparameters, negligible (\(1\%\)) overhead via top-\(k\) tail rescaling, and clean algebraic composition with token-level TIS/MIS (`extract/marek2026-score-centering/html/2609.20807v1.md:68,147,229,320,342-348,448-460`).
- Reconciles conflicting prior TIM observations (e.g., FP8-RL stable with TIS vs. MAI-Thinking-1 diverging in bf16) via drift accumulation over training horizon: mild TIM takes longer to accumulate, whereas severe TIM triggers collapse in short runs (`extract/marek2026-score-centering/html/2609.20807v1.md:195`).
- Directly sets up the two follow-up axes covered by `liu2026-drift-distance` (when residual distance/reweighting error breaks SC and SC + TIS/MIS under small batches/high staleness) and `zhang2026-seq-score-centering` (why token-level SC fails on sequence-level weights like GSPO/TOPR/Seq-TIS).

### Limitations and What It Does Not Show

- **Residual covariance/reweighting mismatch under policy shift:** SC leaves \(\mathrm{Cov}_{q}(R, s_{y_t})\) instead of \(\mathrm{Cov}_{p}(R, s_{y_t})\); authors acknowledge this degrades vanilla SC under 64-step staleness where SC + TIS / SC + MIS is needed (`extract/marek2026-score-centering/html/2609.20807v1.md:143,213,233`).
- **Deliberately severe TIM on short sequences as a proxy:** Max sequence length is only \(512\) (0.6B) and \(1024\) (30B), not long-CoT \(16\text{K}\)–\(32\text{K}\) trajectories; authors note longer sequences increase TIM and that severe synthetic/quantization mismatch on short sequences is used as a proxy for long runs under mild TIM (`extract/marek2026-score-centering/html/2609.20807v1.md:195,233,440`).
- **SGD-only and large-batch regime:** All experiments use plain SGD (\(\text{lr}=10^{-2}\), 1 step/batch, 512 seqs at 0.6B and 128 seqs at 30B); AdamW/Muon interactions and small-batch high-staleness regimes are not tested (`extract/marek2026-score-centering/html/2609.20807v1.md:440`).
- **Evaluation metrics and seeds at 30B:** Figures 1, 4, and 5 report *training* accuracy rather than held-out benchmark evaluation; at 30B, only top methods got 3–5 seeds while other baselines and \(k=32\)/full SC ablations were single-seed (`extract/marek2026-score-centering/html/2609.20807v1.md:465`).
- **Inference engine top-\(k\) overhead unmeasured in vLLM/SGLang:** Wall-clock overhead (\(<1\%\)) is measured only in a custom JAX sampler, not production vLLM/SGLang pipelines (`extract/marek2026-score-centering/html/2609.20807v1.md:320`).
- **Token-level only:** Composition formula (Eq. (11)–(14)) assumes per-token weights \(w_v = f(r_v)\); it does not handle sequence-level weights such as GSPO or TOPR (`extract/marek2026-score-centering/html/2609.20807v1.md:324-348`).

### Leads Worth Fetching

- **Dong et al. (2026)** — *Probing RLVR training instability through the lens of objective-level hacking* (ICML 2026, OpenReview `KlGj06E8Wa`): cited as independently showing systematic TIM bias compounds via a positive feedback loop (`extract/marek2026-score-centering/html/2609.20807v1.md:112,240`).
- **Ye et al. (2026)** — *Adaptive layerwise perturbation: unifying off-policy corrections for LLM RL* (`arXiv:2603.19470`): learns hidden-state perturbations to reduce heavy tails of IS ratios without clipping (`extract/marek2026-score-centering/html/2609.20807v1.md:68,275`).
- **Qi et al. (2026)** — *Rethinking the trust region in LLM reinforcement learning* (`arXiv:2602.04879`, DPPO): binary total-variation masking region rather than ratio clipping (`extract/marek2026-score-centering/html/2609.20807v1.md:68,264,459`).
- **Mukherjee et al. (2026)** — *Do we need Adam? Surprisingly strong and sparse reinforcement learning with SGD in LLMs* (ICML 2026, OpenReview `z31fdV4WRu`): basis for using SGD at \(\text{lr}=10^{-2}\) across both this paper and `zhang2026-seq-score-centering` (`extract/marek2026-score-centering/html/2609.20807v1.md:258,440`).
- **Xi et al. (2026)** — *Jet-RL* (`arXiv:2601.14243`) and **Qiu et al. (2026)** — *FP8-RL* (`arXiv:2601.18150`): contrasting empirical findings on FP8 RL stability (`extract/marek2026-score-centering/html/2609.20807v1.md:195,211,265,272`).
- **Hou et al. (2026)** — *Single-rollout asynchronous optimization for agentic reinforcement learning* (`arXiv:2607.07508`): extreme long-horizon staleness in agentic coding (`extract/marek2026-score-centering/html/2609.20807v1.md:50,247`).
