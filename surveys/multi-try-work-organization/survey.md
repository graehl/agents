# Field map: multi-try hard-problem work organization schemes (serial, parallel, and communicating)

**Mode:** grounded (fetch \(\to\) full-text Markdown \(\to\) citation-verified).
**Coverage cutoff:** 2026-12-27.
**Manifest:** 12 sources in [related-work/papers.yaml](related-work/papers.yaml) — 11 full-text reads (`10` HTML extracts + `1` marker-PDF extract) and `1` abstract-depth read (`zhang2025-stop-overvaluing-mad`, arXiv HTML body omitted), all with committed per-paper reading notes (`related-work/readings/<key>.md`) and 5 concept pages (`concepts/*.md`).
**Seed & search scope:** Seeded from Paradigm's *Swarm Scaling Laws* (`robinson2026-swarm-scaling-laws`, Dec 18, 2026), expanded across 2024–2026 arXiv/venue literature on repeated sampling, optimal parallel-vs-serial test-time compute, population aggregation/distillation, evolutionary program archives, multi-agent scaling laws, and disconfirming debate/MAS failure studies.
**Cross-survey links:** General prompt/harness evolution lives in [`../agent-prompting-orchestration/survey.md`](../agent-prompting-orchestration/survey.md); fixed-context harness efficiency lives in [`../agent-harness-efficiency/survey.md`](../agent-harness-efficiency/survey.md).

---

## Bottom line: when communication beats parallel tries (and when it loses)

The evidence across 12 studies converges on a sharp architectural rule: **communication beats independent parallel tries (`Fleets` / Best-of-\(N\)) *if and only if* the communication channel is gated by verified artifacts, fitness scores, or bounded synthesis boundaries—never unverified free-form chat.**

1. **Free-form peer chat / Multi-Agent Debate (MAD) is usually a negative-ROI spend.** Unverified multi-round dialogue suffers from sycophantic `correct -> incorrect` flips (degrading accuracy vs. zero-debate majority voting in **21/30** cells at \(\ge 3\times\) turns, `wynn2025-talk-isnt-cheap`), homogeneous clone echo (`zhang2025-stop-overvaluing-mad`), super-linear turn overhead (\(T = 2.72(n+0.5)^{1.724}\), message saturation at **0.39 msgs/turn**, `kim2025-scaling-agent-systems`), and **41%–87%** task failure across open-source chatty MAS frameworks (`cemri2025-mast`).
2. **Independent parallel tries (`Fleets`) beat chatty swarms on easy/medium problems, but stall on hard problems.** Coverage scales log-linearly (\(c \approx \exp(a k^b)\)), yet without an automatic verifier, selection plateaus near \(k \approx 100\) (`brown2024-large-language-monkeys`), and independent draws cannot compound partial breakthroughs across tries (`robinson2026-swarm-scaling-laws`, `lange2025-shinkaevolve`).
3. **Pure continuous serial runs (`Solos`) fail by lock-in and tooling entrenchment.** Across 1,027 continuous transcripts, solo agents produced **0** major architectural breakthroughs after the first $20 ($6,490 spent afterward); leaving old parameter-sweep scripts in the workspace dropped fresh-agent breakthroughs from **27.8% to 0%** (`robinson2026-swarm-scaling-laws`). Even unverified serial revision regresses **~38%** of correct answers on the next step (`snell2024-test-time-compute`).
4. **What wins depends on whether a cheap, objective evaluator exists:**
   - **Cheap scalar/programmatic verifier exists (kernels, algorithm discovery, optimization):** Use **fitness-gated, artifact-only communication** — either **stateless relay swarms** (`nanoclimb`, wiping context/tooling when stuck and sharing only the best artifact, `robinson2026-swarm-scaling-laws`) or **diversity-preserving evolutionary archives** (`AlphaEvolve`, `ShinkaEvolve`: MAP-Elites / novelty-weighted parent sampling + code-embedding rejection + bandit LLM ensembles, `novikov2025-alphaevolve`, `lange2025-shinkaevolve`). Every "message" is a fitness-judgable unit of work.
   - **Expensive, noisy, or absent verifier (SWE-bench, deep research, open-ended math/ARC):** Use **structured parallel \(\to\) serial population aggregation** — `RSA` (iterative \(K\)-subset cross-pollination of \(N\) chains, `venkatraman2025-rsa`), `PDR+RTV` (pairwise tournament over structured rollout summaries \(\to\) fresh-container next round, `kim2026-pdr-rtv`), or `AggAgent` (mounting parallel logs as a searchable tool environment rather than lossy flat summaries, `lee2026-aggagent`).

---

## Work organization map at a glance

| Scheme | Execution topology | Communication channel | Primary failure mode | Evidence grade (headline) | Concept page |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Solo (continuous serial)** | 1 thread, long horizon | Self-context + persistent workspace | Behavioral lock-in (0 breakthroughs after $20) & tooling entrenchment | Negative `single-source` | [artifact-relays-and-swarms.md](concepts/artifact-relays-and-swarms.md) |
| **Fleet (Best-of-\(N\) / Pass@\(k\))** | \(N\) independent parallel | None (final verifier / MV only) | Verifier plateau near \(k \approx 100\); cannot compound breakthroughs | Coverage `single-source`; beaten on hard optimization | [parallel-vs-serial-baselines.md](concepts/parallel-vs-serial-baselines.md) |
| **Difficulty-adaptive Parallel+Serial** | Mix of parallel search + serial revision | Single-thread prior attempt + PRM | ~38% revision regression without verifier; PRM hacking on easy bins | `single-source` (4\(\times\) compute cut vs. uniform BoN) | [parallel-vs-serial-baselines.md](concepts/parallel-vs-serial-baselines.md) |
| **Artifact-Only Relays & Relay Swarms** | Serial legs (or \(N\) parallel legs) with workspace wipe | Verified best artifact + target score only (zero chat) | Plasticity decay across legs (17% \(\to\) 0% by leg 25); premature convergence; fails if setup cost is huge | `single-source` (swarm-vs-relay \(p=0.31\text{--}0.46\)) | [artifact-relays-and-swarms.md](concepts/artifact-relays-and-swarms.md) |
| **Fitness-Gated Evolutionary Archive** | Async parallel proposals \(\to\) persistent DB | Scored programs/diffs in MAP-Elites / novelty archive (zero chat) | Requires programmatic evaluator; async off-archiveness bias toward fast LLMs | `single-source` (14/54 matmul SOTA; 150-sample circle packing) | [fitness-gated-evolution.md](concepts/fitness-gated-evolution.md) |
| **Population Aggregation (`RSA` / `PDR+RTV` / `AggAgent`)** | Parallel rounds \(\to\) bounded synthesis \(\to\) fresh round | \(K\)-subsets of chains, structured summaries, or searchable log tools | Bimodal polarization on bad summaries (`PDR`); evidence-interpretation errors (`AggAgent`); RL train/test shift (`RSA`) | `single-source` (+4–16 pp coding; +21.5 pp ARC-AGI-2) | [hybrid-aggregation-and-distillation.md](concepts/hybrid-aggregation-and-distillation.md) |
| **Free-Form Chat / Debate / General MAS** | Multi-round peer chat or role graphs | Natural-language messages without fitness gate | Sycophancy/conformity flips (21/30 cells hurt), super-linear overhead (263%–515%), 41%–87% MAS failure | Negative `single-source` across 4 studies | [chat-debate-and-mas-failures.md](concepts/chat-debate-and-mas-failures.md) |

---

## 1. Zero-communication & single-thread baselines

- **Repeated independent sampling (`brown2024-large-language-monkeys`):** Coverage scales log-linearly over 4 orders of magnitude (\(c \approx \exp(a k^b)\)), letting DeepSeek-Coder-V2-Instruct climb from 15.9% (\(k=1\)) to 56% (\(k=250\)) on SWE-bench Lite and beat single-shot GPT-4o/Sonnet at \(3.6\times\text{--}4.7\times\) lower cost at \(k=5\). *Bottleneck:* without an automatic verifier, Majority Vote and RM-weighted MV plateau around \(k \approx 100\) on MATH (40.50% \(\to\) 41.41% while oracle hits 98.44%).
- **Difficulty-conditioned allocation (`snell2024-test-time-compute`):** Matches uniform Best-of-\(N\) at **4\(\times\) less compute** on MATH by routing easy bins (1–2) to 100% sequential revision and harder bins (3–4) to an interior parallel+sequential mix or PRM beam search. *Bottleneck:* ~38% of correct answers regress on the next revision without verifier gating; bin-5 hardest tasks resist pure test-time scaling.
- **Design decision changed:** Never evaluate a communicating multi-agent scheme without a budget-matched independent Best-of-\(N\) / Self-Consistency baseline, and never run unverified sequential revision without checkpoint/verifier selection.
- **Details:** [concepts/parallel-vs-serial-baselines.md](concepts/parallel-vs-serial-baselines.md)

## 2. Artifact-only relays & relay swarms

- **Mechanism (`robinson2026-swarm-scaling-laws`):** Replaces continuous solo sessions with short-lived stateless **relays** that inherit *only* the current best artifact plus an aggressive auto-generated target score, wiping all context and workspace tooling once a reviewer LLM flags stagnation. Running \(N\) relays in parallel sharing only the best artifact forms an **artifact-only relay swarm**.
- **Graded effectiveness (`single-source`, >$75k Opus 5.5 runs on Anthropic Take-Home Challenge):** Eliminates solo lock-in (0 breakthroughs after $20 across 1,027 solo transcripts) and tooling entrenchment (0% vs. 27.8% breakthroughs when wiping old tuning scripts). A **$400 4-agent `nanoclimb` relay swarm** beat a **$3,481 128-agent vanilla Claude Code swarm**; at $80, `nanoclimb` beat Karpathy's `autoresearch` (median 907.5 vs. 956 cycles). Swarms uniformly beat independent fleets; direct chat performed worse than artifact-only handoffs (small-\(N\)).
- **Limits & topology scaling (`kim2025-scaling-agent-systems`):** Even relays exhibit **plasticity decay** (17% \(\to\) 0% breakthrough rate by leg 25) and can prematurely discard a higher-ceiling unpolished architecture. More broadly, across 260 token-matched configs, message-passing MAS averages **\(-0.3\%\)** over single agents, hurts whenever \(P_{\text{SA}}^* \gtrsim 45\%\) (\(p_{\text{Holm}}=0.018\)) or the task is strictly sequential (\(-70\%\) on PlanCraft), and incurs 263%–515% coordination overhead.
- **Design decision changed:** For bumpy optimization problems with cheap scalar evaluators, use stateless workspace-wiping relays + best-artifact sharing (`nanoclimb` pattern) rather than long solo sessions or chatty swarms; skip workspace wiping when setup cost or time-to-first-valid-solution is huge (e.g., long formal proofs).
- **Details:** [concepts/artifact-relays-and-swarms.md](concepts/artifact-relays-and-swarms.md)

## 3. Fitness-gated evolutionary archives

- **Mechanism (`novikov2025-alphaevolve`, `lange2025-shinkaevolve`):** Generalizes "share only the single best artifact" into a **diversity-preserving, fitness-scored program database** (MAP-Elites / islands). Zero inter-agent chat; agents communicate exclusively by reading sampled parent artifacts + scores and writing verified diffs. `ShinkaEvolve` adds performance+novelty weighted parent sampling, code-embedding rejection (\(\eta=0.95\)), and UCB1 bandit LLM ensembling to work in 10s–100s of samples.
- **Graded effectiveness (`single-source`):** `AlphaEvolve` beats SOTA on 14/54 matmul tensor sizes (rank-48 \(4\times 4\) complex matmul) and ~20% of >50 open math problems, plus production gains (+0.7% Borg fleet compute, +23% Gemini matmul kernels, +32% XLA FlashAttention IR). `ShinkaEvolve` beats AlphaEvolve's \(n=26\) circle packing SOTA in **150 samples** (2.635983) and beats both Hill Climbing and Best-of-\(N\) cleanly in ablations.
- **Design decision changed:** When premature convergence onto a single polished local optimum is a risk (the exact failure observed in `robinson2026-swarm-scaling-laws` Fig. 7), upgrade from single-best relay handoff to a novelty-preserving fitness archive with cheap embedding deduplication.
- **Details:** [concepts/fitness-gated-evolution.md](concepts/fitness-gated-evolution.md)

## 4. Hybrid parallel + serial aggregation & distillation (verifier-scarce regimes)

- **Mechanism:** When no cheap scalar evaluator exists (or full trajectories blow up context), structure communication at bounded aggregation checkpoints:
  - **Population cross-pollination (`venkatraman2025-rsa`):** `RSA` iteratively synthesizes new candidates from \(K\)-subsets of a population of \(N\) chains over \(T\) rounds.
  - **Distill + pairwise tournament (`kim2026-pdr-rtv`):** `PDR+RTV` summarizes each rollout into a structured card, selects top \(K\) via pairwise tournament voting (\(G=2\)), and runs fresh-container next-round rollouts.
  - **Searchable trajectory environment (`lee2026-aggagent`):** `AggAgent` exposes \(K\) parallel logs via search/segment tools rather than lossy flat summaries.
- **Graded effectiveness (`single-source`):** `RSA` beats 160-sample MV and 10-step self-refinement on 5/6 benchmarks (AIME-25 73.18% vs. 68.33% MV; ARC-AGI-2 37.78% \(\to\) 59.31% on Gemini 3 Flash at ~10% Deep Think cost). `PDR+RTV` lifts frontier SWE-Bench Verified by +4.35–8.39 pp and Terminal-Bench v2.0 by +7.32–16.20 pp while halving Iter-1 steps. `AggAgent` beats solution-only, summary, and RAG aggregation across all 6 long-horizon benchmarks (+13.3–17.9 pp over Pass@1; +10.3 pp over `SolAgg` on deep research) at only **5.7%** cost overhead vs. **41%** for lossy summary aggregation.
- **Key caveats:** Standard RL degrades test-time `RSA` (requiring aggregation-aware RL); `PDR` suffers sharp bimodal polarization (0/4 passing summaries kills Iter-1 Pass@16); `AggAgent`'s remaining errors are mostly evidence interpretation (58%–68%).
- **Design decision changed:** In open-ended coding/research without exact scalar verifiers, never dump raw logs or run free-form peer chat—use `PDR+RTV` for multi-round coding refinement (guarding against all-bad summary sets) and `AggAgent` for final synthesis over long-horizon research trajectories.
- **Details:** [concepts/hybrid-aggregation-and-distillation.md](concepts/hybrid-aggregation-and-distillation.md)

## 5. Free-form chat, Multi-Agent Debate & MAS failures

- **Mechanism & disconfirming evidence:** Across `wynn2025-talk-isnt-cheap` (30 configs, 21/30 degraded vs. zero-debate MV, isolated correct agents flipping 17%–31%, payoff prompts ineffective), `zhang2025-stop-overvaluing-mad` (5 MAD methods \(\times\) 9 benchmarks failing vs. CoT/SC unless heterogeneous models are used), and `cemri2025-mast` (1,642 traces across 7 frameworks, 41%–87% failure rates across design/misalignment/verification), unverified peer chat consistently underperforms simpler baselines.
- **Design decision changed:** Prohibit unverified, open-ended inter-agent chat by default. Require either (a) a fitness/verifier gate on every shared artifact or lemma, (b) a bounded aggregation interface (`RSA` / `PDR` / `AggAgent`), or (c) heterogeneous model ensembles with strict verification when debate is unavoidable.
- **Details:** [concepts/chat-debate-and-mas-failures.md](concepts/chat-debate-and-mas-failures.md)
