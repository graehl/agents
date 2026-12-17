**Source:** *Introducing SWE-2: Pushing the Pareto Frontier* — [original page](https://cognition.ai/blog/swe-2)

## 2026-12-17

- **Contributing-model:** 4-neon-high
- **Purpose:** Grounded read for `surveys/rl-post-training` (`concepts/length-and-effort-control.md`, `concepts/rl-scaling-and-objectives.md`), checking the formal Pareto cost-penalty derivation (Appendix B), length-weighted reward baseline (Appendix C), and joint multi-effort RL recipe.
- **Coverage read:** Full text of `extract/cognition2026-swe2/blog/swe-2.md` (lines 1–425: headline results, model behavior, Pareto cost penalty, length-weighted baseline, rollout numerics, data/verifier flywheel, trustworthiness evals, Appendices A–C).

### Core Mechanism and Claims

- **Scale & headline results:** Post-trains **Kimi K3** (2.8T-parameter MoE, already heavily RL-trained for agentic coding) into **SWE-2** in a single joint RL run covering all reasoning-effort levels (`medium`, `high`, `max`) (`extract/cognition2026-swe2/blog/swe-2.md:54,84,185`). Reports +4.5 to +5.8 pts over Kimi K3 across coding benchmarks: FrontierCode 1.1 Main 44.2% \(\to\) 50.0% (within 0.9 pts of Fable 5.1 at 64% lower cost), DeepSWE 1.1 68.5% \(\to\) 73.0%, Terminal-Bench 2.1 88.3% \(\to\) 92.8%, Terminal-Bench 4.0 21.5% \(\to\) 27.3% (`:52,90-95`). Compared to SWE-1.7 on FrontierCode 1.1 Main, SWE-2 `medium` scores higher with 58% fewer turns (53 vs. 127 steps; median 18 vs. 48 steps to first edit) and 81% lower cost (`:118,126-140,156`).
- **Joint multi-effort RL via Pareto-tangent linear cost penalties (Appendix B):**
  - Contrasts explicitly with Kimi K3's multi-expert-per-(domain, effort) + MOPD consolidation + problem/step-specific token budgets (`:183`).
  - Uses \(R = S - \lambda_e C\), where \(S \in \{0,1\}\) is task success, \(C\) is rollout cost (blending inference USD and wall time), and \(\lambda_e\) is set to the **local tangent slope \(m\) of the base model's cost–performance Pareto frontier** at effort \(e\) (`:195-197,215-219`).
  - **Formal proof (Appendix B, Jensen's functional equation):** Requiring \(\mathbb{E}[h(C,S)] = f(\mathbb{E}[C,S])\) (i.e., expected reward depends only on average cost and solve rate, independent of the rollout distribution, even over all 2-point distributions) forces \(h\) to satisfy \(t h(x) + (1-t) h(y) = h(tx+(1-t)y)\), uniquely forcing affine reward \(R = S - \lambda C\) up to shift and scale (`:361-381`).
  - **Slope-matching condition:** Along the frontier \(\Delta s \approx m \Delta c\), so \(\Delta J \approx (m - \lambda_e)\Delta c\); setting \(\lambda_e = m\) makes iso-reward lines tangent to the frontier so reward increases cannot be gamed by merely sliding a high-effort policy down to a cheaper, lower-accuracy medium-effort point (`:211-219`).
- **Length-weighted optimal reward baseline (Appendix C):**
  - Follows Greensmith et al. (2004) and Hao et al. (2025, `arXiv:2505.23585`): the minimum-variance baseline for policy gradient \(\widehat g = \frac{1}{n}\sum_i (R_i - b)\nabla_\theta \log \pi_\theta(y_i \mid x)\) is
    \[
    b^\star = \frac{\mathbb{E}\left[R_i \|\nabla_\theta \log \pi_\theta(y_i \mid x)\|^2\right]}{\mathbb{E}\left[\|\nabla_\theta \log \pi_\theta(y_i \mid x)\|^2\right]}
    \]
    (`:235-239,385-395`).
  - Using 1K Kimi K3 rollouts, shows \(\|\nabla_\theta \log \pi_\theta(y_i \mid x)\|^2\) correlates strongly with trainable rollout length \(L_i\), giving the zero-extra-backward proxy \(\widehat b = \frac{\sum_{i=1}^n R_i L_i}{\sum_{i=1}^n L_i}\) (`:241-251`).
  - Even though SWE-2 trains off-policy (where \(b^\star\) is only an approximation), ablations show \(\widehat b\) substantially lowers inference–training KL divergence and stabilizes RL vs. the unweighted group mean baseline (`:253-267`).
- **Rollout serving & numerics:**
  - Prefill delayer batching nearby prefills raised TPM/GPU and TPS/req by 10–20% (`:284`).
  - DSpark speculative decoding degraded over RL wall time as the policy drifted; retrained with SpecForge (+15% accept length) and added **online draft-model co-training** during RL (`:286-292`).
  - NVFP4/FP8 kernels + QAT + unified FP8 MLA (replacing SWE-1.7's NoPE-FP8 / RoPE-BF16 split) yielded lower inference–training KL than SWE-1.7 on a ~3\(\times\) larger model (`:294-296`).
- **Data flywheel:** Tripled RL environments, added multi-instruction overlays, and used prior SWE-2 checkpoints to surface and patch verifier false positives/negatives (`:300-306`).

### Relevance to Survey

- Supplies the **cleanest theoretical anchor for linear cost penalties** (Jensen's functional equation in Appendix B) and the **canonical single-run joint multi-effort RL baseline** against both Nibbling's smooth-curve + per-environment penalties and Kimi K3 / Nibbling's multi-expert + MOPD consolidation.
- Introduces the **length-weighted group baseline** \(\widehat b = \sum R_i L_i / \sum L_i\) as a low-cost variance/KL-reduction lever distinct from both Dr. GRPO's length-unbiased normalization and Score Centering.
- Note an empirical warning in Appendix C (`:397`): over-spending effort can invert accuracy even on closed frontier models (Fable 5.1 Max 50.3% at $12.83 < Medium 50.9% at $3.28 on FrontierCode 1.1 Main).

### Limitations and What It Does Not Show

- **Proprietary recipe & omitted algorithmic details:** Does not disclose the exact off-policy RL objective (IS/clipping/SC), batch size, learning rate, or exact \(\lambda_e\) numerical schedules; plots lack y-axis tick numbers in several figures (`:253-267`).
- **No controlled head-to-head against MOPD or smooth-curve penalties:** Contrasts narratively with Kimi K3's MOPD (`:183`) without an iso-compute comparison; `baselabs2026-nibbling` directly challenges the base-Pareto-tangent assumption when the base frontier is noisy/non-convex, and `liu2026-controllable-tradeoffs` challenges linear reward combinations in general.
- **Harness asymmetry in Table 1:** Evaluates models on their native harnesses (Claude Code, Codex, Grok Build, Devin CLI for open weights) and reports best effort per model (`:357`), so cross-family comparisons include harness differences.

### Leads Worth Fetching

- Hao et al. (2025), *"On-Policy RL with Optimal Reward Baseline"* (`arXiv:2505.23585`, `:348`) for formal derivation and ablations of optimal/length-weighted baselines.
- Kimi K3 (`arXiv:2607.24653`, `:345`) for its multi-(domain, effort) expert + MOPD recipe.
