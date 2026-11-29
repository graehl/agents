# The RSI Tax — end-to-end token accounting for self-improving agents

Read method: full-text extract read (setup, tax decomposition, SRN, experiments, discussion), 2026-11-29 (4-neon).
Full text: [HTML](https://arxiv.org/html/2611.13524v1) ·
[PDF](https://arxiv.org/pdf/2611.13524) ·
[local extract](../related-work/extract/zhang2026rsitax/html/2611.13524.md).
arXiv 2611.13524v1 (2026-11-10). Zhang, Li, Wang.

**What it is.** Evaluates six continual-adaptation methods (Static, ReasoningBank, EvoSkill, Meta-Harness, RRSI, and a bounded-note baseline **SRN**: Simple Reflection with Notes) on streaming task sequences, scoring each task *before* its feedback enters subsequent updates (`2611.13524.md:52-86`). Defines the **RSI Tax** $N_{\mathrm{RSI}}$ (all tokens spent on Verification, Exploration, and Writing during self-improvement, regardless of whether a candidate is adopted) and tracks **subsequent-use share** $r_{\mathrm{no\text{-}use}}$ (share of RSI Tax spent on states/artifacts never used in any later task) (`:90-169`).

**Evidence and regime** (`single-source`, 2,328 method–task pairs):
- *Streams & models:* SWE-Chain-Evo (7 repository chains × 15 tasks = 105 positions) and Terminal-Bench 2.1 (89 tasks), with DeepSeek V4.1 Flash and GPT-6 Luna (`:66, 82`).
- *Headline finding:* **SRN** (a single **2,048-token** bounded note updated every 4 tasks from failed-task excerpts, zero candidate re-execution) achieves the highest observed accuracy in 3 of 4 settings and ties EvoSkill in the 4th, while saving **65.6–71.0% mean total tokens** over Meta-Harness, EvoSkill, and RRSI (`:173-197`, Abstract).
- *RSI Tax rates ($100 N_{\mathrm{RSI}} / N_{\mathrm{task}}$, Table 3, `:324-372`):*
  - Meta-Harness: **109–329%**
  - EvoSkill: **144–393%**
  - RRSI: **126–347%**
  - ReasoningBank: **4.5–7.4%** (but does not consistently beat Static)
  - SRN: **0.04–0.36%**
- *Where the tax goes (`:385-395`):* **Verification accounts for 74.8% (Meta-Harness), 78.1% (EvoSkill), and 93.6% (RRSI)** of total RSI Tax. Re-evaluating an existing skill frontier alone (497.45M tokens on DeepSeek/TB2.1) exceeded serving all 89 tasks (182.26M). Furthermore, **52.8% (Meta-Harness), 37.9% (EvoSkill), 63.6% (ReasoningBank), and 23.7% (RRSI)** of RSI Tax went into states/artifacts **never used in later tasks**.

**Limitations / what it does not show.** Single stream ordering per benchmark, two backbones, no repeated full-stream runs; subsequent-use attribution is descriptive (use does not prove accuracy gain, and non-use does not prove safe removability without controlled ablation) (`:411`). Also, on long-lived harnesses amortized over thousands of tasks (rather than 15–89 task streams), a one-time offline verification cost amortizes better than in a short stream (`:403`).

**Relevance to `~/agents` boot triage & harness evolution.** Directly exposes the trap in `topics/instruction-ablation.md`'s heavy SWE-bench candidate-re-execution design: **candidate verification is 75–94% of self-improvement cost**, and unpruned artifacts burn 24–64% of the tax without ever firing. Motivates (1) starting with a tight bounded-note / bounded-boot regime, (2) replacing repeated live re-execution with archived-trace replay (TransHarness) or deterministic structural checks (ELITE), and (3) tracking artifact subsequent-use rates as a primary pruning signal.
