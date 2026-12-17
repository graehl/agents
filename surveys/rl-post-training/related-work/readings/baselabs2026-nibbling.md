**Source:** *Nibbling: Open-source post-training of Inkling 2 Small* — [original page](https://labs.baseten.co/articles/nibbling-open-source-post-training)

## 2026-12-17

- **Contributing-model:** 4-neon-high
- **Purpose:** Grounded read for `surveys/rl-post-training` (`concepts/length-and-effort-control.md`, `concepts/off-policy-stabilizers.md`, `concepts/mopd-and-on-policy-distillation.md`), auditing claims on batch size, Score Centering + TIS, length penalties, cross-effort transfer, MOPD, and environment auditing.
- **Coverage read:** Full text of `extract/baselabs2026-nibbling/articles/nibbling-open-source-post-training.md` (lines 1–757: Introduction, Data/Auditing, Infrastructure, Training/Algorithm/Three Domains/MOPD, Results, Conclusion, References, Appendix).

### Core Mechanism and Claims

- **Base model & pipeline:** Post-trains *Inkling 2 Small* (Thinking Machines Lab, 594B MoE, 48 layers with Block Attention Residuals in blocks of 6, NVFP4 layers 0–39 / MXFP8 layers 40–47, DSPARK 1.71B draft head) by training three domain-specific GRPO teachers (Software Engineering, Knowledge Work, Scientific & Visual Reasoning) on up to 400 B200 chips (modified MILES trainer + Baseten RL Rollouts/BIS + Harbor sandboxes), then merging them into a single checkpoint via **Multi-Teacher On-Policy Distillation (MOPD)** (`extract/baselabs2026-nibbling/articles/nibbling-open-source-post-training.md:132,239-241,259,661-663,690`).
- **Off-policy RL algorithm & stabilizers:**
  - Teachers trained with GRPO advantages \(A_{i,t}^{\mathrm{GRPO}} = \tilde r_i - \bar r\) using **Score Centering** (`marek2026-score-centering`, top-32 sampler log-probabilities) + **Truncated Importance Sampling (TIS)** capped at \(2\) + **Rollout Routing Replay (R3)** (storing per-layer chosen expert indices per token) (`extract/baselabs2026-nibbling/articles/nibbling-open-source-post-training.md:360-371,677`).
  - One optimizer step per batch; **no** per-sequence length normalization, KL penalty, entropy bonus, or further PPO ratio clipping (`extract/baselabs2026-nibbling/articles/nibbling-open-source-post-training.md:371`).
  - QAT keeps FP32 master weights for routed experts, quantizing on every forward pass (NVFP4 layers 0–39, MXFP8 layers 40–47) with BF16 matmuls + FP32 accumulation on backward and straight-through updates; layer-input replay verified router, experts, and combined expert outputs match inference **bit for bit**, leaving residual mismatch mostly in attention (`extract/baselabs2026-nibbling/articles/nibbling-open-source-post-training.md:257-259`).
  - Fused Score Centering kernel reduced last-stage peak VRAM from 157.5 to 112.8 GiB at 256K (`extract/baselabs2026-nibbling/articles/nibbling-open-source-post-training.md:271`).
  - Over 188 updates, mean reward rose from 0.42 to peak 0.77 at median KL 0.00256 under 1hr+ async off-policyness (`extract/baselabs2026-nibbling/articles/nibbling-open-source-post-training.md:303,319`).
- **Batch sizes (note actual values vs. ~1K target):** Targets "~1K batch size (dependent per teacher)" (`:226`) and runs a 16-node offline infra replay at 1,024 samples/batch (`:679`), but SWE actually sampled **40 PR + 8 cyber = 48 prompts \(\times\) 16 attempts = 768 rollouts/update** (`:406`), and final MOPD used **48 groups \(\times\) 8 attempts = 384 rollouts/update** (first 48 groups to finish; `:460,473`). CPU-offloaded Adam states copy 1 GiB at a time once per multi-minute batch (`:263`).
- **Length / cost penalties:**
  - Cites `cognition2026-swe2` Appendix B that optimizing average quality vs. average cost forces reward affine in cost and quality, so uses a linear penalty varying with effort (`:375`).
  - **Departs from Cognition:** rejects setting slopes from the base model's existing Pareto frontier (often non-increasing, non-convex, or noisy), instead using a smooth monotonically increasing curve (`:375`).
  - **SWE anti-hacking cost accounting:** output-only pricing caused the model to spam large file reads and slow tool calls; priced each new input token as 0.2 output tokens and each second of tool execution as 50 output tokens (`:377`).
  - **STEM thresholded linear decay:** per-environment/per-effort budget initialized at the 75th percentile of Inkling 2 Small's rewarded rollout lengths; penalizes only *correct* answers exceeding budget, decaying reward linearly to 0 at rollout limit, with manual rollout inspection for "slack" vs. "too active" dynamic adjustments (`:379`).
  - **Practical concession:** §6 concedes that a single penalty per effort level caused **excessively early stopping on hard tasks**, forcing per-environment penalties despite theoretical Pareto sub-optimality (`:560`).
- **Reasoning-effort training & partial transfer (exact domain breakdown):**
  - **SWE:** randomly assigned each attempt an effort from `low` to `xhigh` (`:406`); held-out mean output tokens dropped 41K \(\to\) 28K (67K \(\to\) 42K at `xhigh`) while mean score rose 0.64 \(\to\) 0.67 (`:406`).
  - **Knowledge Work:** trained 3 separate sub-experts (MultiChallenge, HealthBench, Structured Authoring; 5,955 total prompts) at **`medium` effort only**, merged them via MOPD scoring Inkling 2 Small rollouts across all 4 efforts (~50 updates gave most held-out gain), then ran an **additional RL pass** with graders specifically to retain accuracy while cutting length (`:214,420-424`). Teacher at `low` scored 0.67 (1.3K tokens) vs. base at `xhigh` 0.53 (5.4K); matched-effort gains +7–16 pts with 6–34% fewer tokens (`:436`).
  - **STEM (5 custom envs):** trained at **`low` and `high`** for the first 250 updates, already producing most gains on the 3 untrained efforts (`minimal` +0.21, `medium` +0.13, `xhigh` +0.17); 192 additional updates across **all 5 efforts** raised those to +0.27, +0.20, +0.20 (`:444`).
- **Final MOPD merge:** Re-initialized from base Inkling 2 Small; 3 domain teachers each scoring only their own domain's episodes; uses **only sampled-token log-prob** (not top-\(k\)), \(\beta = 0.2\), constant LR \(2 \times 10^{-6}\), **Score Centering OFF**, max lag \(k = 16\), 262K context with compaction (`:460-480`).
- **Headline held-out vs. OOD results:**
  - **Held-out (10 training envs):** At `low`, Nibbling scored 69.3 (8.0K tok) vs. Inkling 2 Small at `xhigh` 61.3 (43.4K tok). At `high`, Inkling 2 Small 62.0, teachers 74.7, Nibbling 74.0 (within ~1 pt of teachers across `low`/`high`/`xhigh`, 40% fewer output tokens than base; `:500-502`).
  - **Out-of-distribution (15 unseen benchmarks, Table 3 at `high` effort):** **Token efficiency generalized (~35–40% fewer output tokens), but accuracy gains largely vanished** (`:516,532-548`): e.g., SWE-bench Pro 60.1 (53K) \(\to\) 59.0 (34K); SWE-Atlas RF 50.0 (64K) \(\to\) 44.6 (38K); SWE-Atlas QnA 43.1 (43K) \(\to\) 40.3 (26K); HLE-Diamond 22.7 (30K) \(\to\) 21.6 (19K); ZeroBench 41.0 (18K) \(\to\) 38.2 (10K); mixed gains on Terminal-Bench 4.0 16.7 \(\to\) 18.2 (226K \(\to\) 149K), BrokenArXiv 58.8 \(\to\) 64.1 (106K \(\to\) 63K), CritPt v2 52.1 \(\to\) 54.2 (93K \(\to\) 46K), GDP.pdf v2 17.0 \(\to\) 21.0 (16K \(\to\) 11K).
- **Environment auditing & compaction:**
  - Auditing public SWE datasets kept only 1,568/13,698 (11.4%): 663/7,364 (9.0%) from SWE-rebench, 739/2,661 (27.8%) from mimo-v2-6-rl (`:132,202`). Single hack/review agents were noisy; replaced with a **3-agent debate pipeline** (fork sandbox/state after each attempt; argue reward higher, lower, or unchanged across \(n=5\) rollouts, passing \(3n\) arguments to an adjudicator; `:204-208`).
  - **Tree-of-sessions compaction:** Trigger summary at 200K while tool calls run, continue 32K more before dropping pre-trigger history, train each segment as a separate sequence carrying the episode's final reward (`:383-389`).
- **Rollout systems notes (cross-link to `training-efficiency`):**
  - R3 + top-32 logprobs = ~1 KB/token = 15 GB/min at 4,000 in-flight rollouts; mmap'd NVMe + stage-filtered streaming + async prefetch cut update time from 652s to 254s (2.6\(\times\)) (`:275,677-683`).
  - Initial `max_steps_off_policy` straggler dropping threw away **39% of generated tokens** (coding lengths ranged 727 to 2.3M tokens); mitigated with a 16-concurrency "latency lane" (227 tok/s/req at 200K prefix vs. 120 tok/s/req at 128-concurrency main lane; `:285-297`).
  - Frozen 1.71B DSPARK draft barely degraded over 286 RL updates; one-shot finetuning on earlier rollouts added 4–6% accepted tokens (+2.4% end-to-end throughput) persisting out to KL 0.037 (coding) / 0.125 (chat) (`:281,690-698`).
  - Pausing Harbor microVMs after >1s inference wait (~100 ms resume) saved ~80% CPU / 5\(\times\) packing (`:323-335`); XOR-compressed delta weight syncs were ~5 GB/update for 394 GB weights, median 23.2s transfer, <1s GPU apply (`:301-319`).

### Relevance to Survey

- Strongest open production-scale (594B MoE, 256K–1M context) corroboration of **SC + TIS + R3** under NVFP4/MXFP8 QAT and 1hr+ async lag.
- Direct empirical counter-evidence against two claims circulating on social media: (1) Nibbling did **not** train all RL at medium effort (only knowledge work; SWE trained low–xhigh and STEM trained low+high then all 5), and (2) Knowledge-work MOPD still required a post-MOPD RL length pass rather than eliminating length-penalty tuning.
- Crucially demonstrates the **efficiency-vs-accuracy OOD split**: token savings transferred cleanly across 15 unseen benchmarks while accuracy gains largely vanished, exposing data-diversity/realism limits of small curated synthetic+audited task sets.

### Limitations and What It Does Not Show

- **No algorithmic ablations:** §6 explicitly states no staleness ablation for SC+TIS (names CORO as untested) and no ablation of length-penalty design vs. Cognition SWE-2's Pareto slope or single-effort vs. multi-effort RL (`:558-560`).
- **Unexplained SC-off in MOPD:** Table 2 turns Score Centering off during MOPD (`max lag k=16`) without ablating or explaining why (compare `yu2026-opd-mismatch`).
- **Training on public benchmarks:** Used HealthBench and MultiChallenge as knowledge-work RL training environments (excluded from headline OOD metrics, `:212`).
- **Single compaction strategy:** Learned behavior may not generalize to other compaction policies (`:562`).

### Leads Worth Fetching

- CORO off-policy correction (`ampersand.humansand.ai/blog/`, `:558`).
- `cognition2026-swe2` (already fetched here) and `xiaomi2026-mimo-v2-flash` / MiMo-V2.6 (`:130,341`).
- `yu2026-opd-mismatch` (already fetched here) to explain why MOPD tolerated SC=Off at lag 16.
