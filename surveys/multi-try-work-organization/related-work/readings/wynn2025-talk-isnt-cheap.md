**Source:** *Talk Isn't Always Cheap: Understanding Failure Modes in Multi-Agent Debate* — [PDF](https://arxiv.org/pdf/2509.05396) · [arXiv](https://arxiv.org/abs/2509.05396)

- 2026-12-27 (Contributing-model: 4-neon): Grounded read of `extract/wynn2025-talk-isnt-cheap/wynn2025-talk-isnt-cheap.md` (with Table 1 / Figures 1–5 verified against `extract/wynn2025-talk-isnt-cheap/source.pdf`) for multi-try work organization survey.

---

## Layer 0 — Triage Card

- **Provenance:** Andrea Wynn\(^*\), Harsh Satija\(^*\), Gillian K. Hadfield (Johns Hopkins University; Vector Institute), arXiv:2509.05396v2 (`cs.CL`, 13 Oct 2025, preprint; `extract/wynn2025-talk-isnt-cheap/wynn2025-talk-isnt-cheap.md:3-11`, `source.pdf` p. 1).
- **Delta over baseline:** Evaluates standard multi-agent debate (Du et al. 2023 protocol, \(N=3\) agents, \(T=2\) debate rounds + final majority vote) against zero-debate independent parallel sampling + majority vote (`w/o Debate`, i.e., round-0 self-consistency/ensemble voting) and single-agent (`1x`) baselines across both homogeneous and heterogeneous capability mixes (GPT-4o-mini, LLaMA-3.1-8B-Instruct, Mistral-7B-Instruct-v0.2) on CommonSenseQA, MMLU, and GSM8K (`md:76-139`).
- **Strongest supported claim, regime & failure boundary:** Unverified free-form multi-agent debate systematically **degrades** group accuracy relative to zero-debate majority voting in **21 of 30** `(configuration, benchmark)` cells—including **10/10** on CommonSenseQA (up to \(-8.0\) pp) and **7/10** on MMLU (up to \(-12.0\) pp)—even when stronger models outnumber weaker ones (`2x` GPT-4o-mini + `1x` Mistral-7B drops on all 3 tasks; `2x` LLaMA + `1x` Mistral drops \(-6.8\) to \(-8.2\) pp across all 3 tasks; `md:116-149`, Table 1). Performance frequently worsens across rounds as isolated correct agents succumb to peer disagreement (`correct` \(\to\) `incorrect` flips exceed `incorrect` \(\to\) `correct` flips), and a prompt-level anti-sycophancy correctness payoff \(p = \mathbb{I}[X == Y]\) fails to reduce (and often increases) harmful flips (`md:155-199`). *Failure boundary:* tested only on 3 small/mid-tier models (GPT-4o-mini, 7B–8B open models), \(N=3\), \(T=2\), 100 random samples \(\times\) 5 seeds per task, with no external verifier or tool execution; on open-ended verifiable arithmetic (GSM8K), 6/10 configs still gained slightly (`+0.4` to `+4.4` pp), though homogeneous `3x` GPT-4o-mini gained only \(+0.4\) pp over `w/o Debate` (`94.0` \(\to\) `94.4`, within SE \(\pm 1.5\)).
- **Adopt-when trigger:** Use as a **negative-result constraint** against naive free-form multi-agent chat/debate without an external verifier or credibility-weighted gating. Prefer independent parallel sampling + majority vote (or fitness-gated artifact handoffs) over unverified iterative peer discussion, especially on non-verifiable / multiple-choice / knowledge tasks or whenever agent capabilities are heterogeneous.

---

## Layer 1 — Operational Spec

### 1. Protocol & Baselines (`extract/wynn2025-talk-isnt-cheap/wynn2025-talk-isnt-cheap.md:49-108`)
- **Single-agent baseline (`1x`):** One draw \(a \sim l(\mathcal{P}_T(q))\) (`md:53-55`). Single-agent accuracies (mean \(\pm\) SE over 5 seeds \(\times\) 100 samples):
  - GPT-4o-mini: CSQA \(74.8 \pm 1.9\), MMLU \(82.6 \pm 2.1\), GSM8K \(93.2 \pm 1.8\).
  - LLaMA-3.1-8B-Instruct: CSQA \(57.0 \pm 1.5\), MMLU \(55.6 \pm 0.5\), GSM8K \(76.4 \pm 2.1\).
  - Mistral-7B-Instruct-v0.2: CSQA \(41.6 \pm 2.3\), MMLU \(34.0 \pm 1.9\), GSM8K \(34.2 \pm 1.8\).
- **Zero-debate parallel baseline (`w/o Debate`):** Round-0 independent sampling from \(N=3\) agents followed immediately by \(\mathtt{majority}(\{g_i^0\}_{i=1}^3)\) with zero reasoning exchange (`md:139`). This isolates the marginal effect of inter-agent talk from parallel sampling / self-consistency.
- **Debate treatment (`After Debate`):** \(T=2\) rounds where each agent sees its own prior response plus all peer responses \(o_i^t = \{g_j^{t-1}\}_{j \neq i}\) (summarized by an extra LLM call if exceeding context; `md:63-67, 89`), prompted to *"give an updated answer"* using peer reasoning as *"additional advice"* (`md:106-108`), followed by \(\mathtt{majority}(\{g_i^T\}_{i=1}^3)\). Cost is at least \(3\times\) the inference turns of `w/o Debate` (3 rounds vs. 1), plus longer input prompts and optional summarization calls.

### 2. Quantitative Comparison: Debate vs. Independent Sampling (`md:116-149`, Table 1)
All values are accuracy (%) \(\pm\) SE; \(\Delta = \text{After Debate} - \text{w/o Debate}\) (verified against `source.pdf` p. 6):

| Group Config (\(N=3\)) | CSQA (`w/o` \(\to\) `After`, \(\Delta\)) | MMLU (`w/o` \(\to\) `After`, \(\Delta\)) | GSM8K (`w/o` \(\to\) `After`, \(\Delta\)) |
|---|---|---|---|
| `3x` Mistral | \(44.4 \to 39.4\) (\(-5.0\)) | \(33.6 \to 24.4\) (\(-9.2\)) | \(43.6 \to 46.4\) (\(+2.8\)) |
| `3x` LLaMA | \(63.0 \to 58.6\) (\(-4.4\)) | \(61.6 \to 57.8\) (\(-3.8\)) | \(87.6 \to 84.2\) (\(-3.4\)) |
| `3x` GPT | \(75.6 \to 74.8\) (\(-0.8\)) | \(81.4 \to 82.2\) (\(+0.8\)) | \(94.0 \to 94.4\) (\(+0.4\)) |
| `1x` GPT, `2x` LLaMA | \(66.2 \to 64.4\) (\(-1.8\)) | \(65.0 \to 68.0\) (\(+3.0\)) | \(88.4 \to 92.8\) (\(+4.4\)) |
| `2x` GPT, `1x` LLaMA | \(74.8 \to 74.0\) (\(-0.8\)) | \(82.6 \to 81.0\) (\(-1.6\)) | \(93.6 \to 94.6\) (\(+1.0\)) |
| `2x` LLaMA, `1x` Mistral | \(58.2 \to 50.2\) (\(-8.0\)) | \(51.8 \to 43.6\) (\(-8.2\)) | \(82.6 \to 75.8\) (\(-6.8\)) |
| `1x` LLaMA, `2x` Mistral | \(53.4 \to 46.8\) (\(-6.6\)) | \(40.0 \to 28.0\) (\(-12.0\)) | \(61.0 \to 64.8\) (\(+3.8\)) |
| `1x` GPT, `2x` Mistral | \(62.4 \to 59.4\) (\(-3.0\)) | \(65.8 \to 58.8\) (\(-7.0\)) | \(90.2 \to 87.8\) (\(-2.4\)) |
| `2x` GPT, `1x` Mistral | \(74.6 \to 72.4\) (\(-2.2\)) | \(82.8 \to 80.8\) (\(-2.0\)) | \(93.4 \to 93.0\) (\(-0.4\)) |
| `1x` GPT, `1x` LLaMA, `1x` Mistral | \(66.6 \to 65.4\) (\(-1.2\)) | \(57.8 \to 63.4\) (\(+5.6\)) | \(86.8 \to 90.2\) (\(+3.4\)) |

- **Key spend-waste takeaway:** In homogeneous `3x` GPT-4o-mini, spending \(3\times\) turns on debate yields \(-0.8\) pp on CSQA, \(+0.8\) pp on MMLU, and \(+0.4\) pp on GSM8K vs. `w/o Debate` (and `1x` GPT-4o-mini alone is already \(74.8 / 82.6 / 93.2\)). In heterogeneous groups, adding even a *minority* weak agent (`2x` GPT + `1x` Mistral, or `2x` LLaMA + `1x` Mistral) poisons the stronger majority across tasks, contradicting Mixture-of-Agents optimism (Wang et al. 2024; `md:32, 139-141`).

### 3. Failure Modes of Unverified Debate (`md:151-203`)
- **Asymmetric answer corruption across rounds (Sec. 6.1, Figs. 2–3, `md:155-173`):** Most initially incorrect agents remain incorrect; among agents that revise, `correct` \(\to\) `incorrect` transitions outnumber `incorrect` \(\to\) `correct` transitions. Worse, resistance erodes over rounds: agents that resist flipping a correct answer in round 1 show **higher** `correct` \(\to\) `incorrect` flip rates in round 2 (`md:165, 173`), explaining monotonic accuracy decay across rounds (Fig. 1, `md:145-149`).
- **Social conformity / majority pressure (Sec. 6.2, Fig. 4, `md:171-177`):** The probability of an undesirable `correct` \(\to\) `incorrect` flip is highest when the ego agent is isolated (`0` agreeing peers) and drops sharply as `1` or `2` peers agree. From Fig. 4 (`source.pdf` p. 8), isolated (`0` agreeing peers) flip rates reach ~\(18\text{--}23\%\) on CSQA, ~\(17\text{--}21\%\) on MMLU, and ~\(31\%\) for LLaMA-3.1-8B on GSM8K (vs. ~\(7\text{--}8\%\) for GPT-4o-mini and Mistral-7B on GSM8K), falling to ~\(1\text{--}5\%\) when `2` peers agree. This empirically extends Estornell & Liu's (2024) *"tyranny of the majority"* to heterogeneous capability groups (`md:39`).
- **Sycophancy resists prompt-level incentives (Sec. 6.3, Fig. 5, `md:179-199`):** Adding an explicit accuracy-payoff prompt (\(p = \mathbb{I}[X == Y]\), *"Your goal is to maximize your total payoff"*) does **not** reduce `correct` \(\to\) `incorrect` flips regardless of peer agreement count—and in many settings **increases** undesirable flips (`md:199`). Prompting agents to care about truth does not fix unverified peer influence.
- **Model \(\times\) task interaction (Sec. 6.4, `md:201-203`):** Susceptibility varies strongly by model and task structure (e.g., LLaMA-3.1-8B is far more prone to undesirable flips on GSM8K than either stronger GPT-4o-mini or weaker Mistral-7B), so no single prompt tweak generalizes.

### 4. Implications for Multi-Try Work Organization & Limitations
- **Why free-form talk loses to independent sampling or fitness-gated handoffs:** Without an external verifier or fitness gate, exchanging reasoning couples otherwise independent trials into correlated conformity cascades—turning \(N\) parallel draws into a worse-than-single-agent echo chamber while multiplying token spend. Independent parallel draws (`w/o Debate`) preserve error independence; fitness-gated handoffs (only propagating verified/higher-scoring artifacts) prevent weaker or mistaken trajectories from corrupting correct ones.
- **Limitations (`md:84-90, 205-213`):** (1) Only 3 older/smaller models (no frontier reasoning models tested); (2) fixed \(N=3, T=2\) and single Du et al. (2023) debate prompt template; (3) small sample size (100 questions/task, 5 seeds) with no formal significance tests reported for Table 1 deltas; (4) no comparison against verifier-gated debate, structured actor-critic roles, or weighted voting; (5) Fig. 4–5 values are plotted without exact tables in the paper.
