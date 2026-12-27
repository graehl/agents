**Source:** *ShinkaEvolve: Towards Open-Ended And Sample-Efficient Program Evolution* — [PDF](https://arxiv.org/pdf/2509.19349) · [arXiv](https://arxiv.org/abs/2509.19349)

- 2026-12-27 (Contributing-model: 4-neon): Grounded read of `extract/lange2025-shinkaevolve/html/2509.19349.md` for multi-try work organization survey.

---

## Layer 0 — Triage Card

- **Provenance:** Robert Tjarko Lange, Yuki Imajuku, Edoardo Cetin (Sakana AI), 2025, arXiv preprint (`arXiv:2509.19349`), open-source Apache 2.0 ([github.com/SakanaAI/ShinkaEvolve](https://github.com/SakanaAI/ShinkaEvolve)).
- **Delta over baseline:** Open-source evolutionary code-discovery framework targeting **order-of-magnitude higher sample efficiency** than AlphaEvolve/OpenEvolve/LLM4AD via three explicit mechanisms: (1) performance-plus-novelty **weighted parent sampling**, (2) **code-embedding novelty rejection sampling** (\(\eta = 0.95\)) with optional LLM-as-novelty-judge, and (3) **UCB1 bandit LLM ensemble selection** weighted by exponentiated positive relative improvement, plus a periodic **meta-scratchpad** (`extract/lange2025-shinkaevolve/html/2509.19349.md:9, 44-103`).
- **Strongest supported claim, regime & failure boundary:** Beats AlphaEvolve's \(n=26\) unit-square circle packing SOTA in only **150 samples** (vs. thousands for AlphaEvolve), reaching **2.635983** (with \(10^{-6}\) slack; **2.6359828** exact after \(10^{-8}\) radius shrinkage, vs. AlphaEvolve's 2.635); evolves a 7-call AIME 2024 scaffold in **75 generations** that transfers to AIME 2025 and stronger LLMs; improves ALE-Agent C++ solutions on ALE-Bench LITE by **+2.3%** in **50 generations** (taking `ahc039` from 5th/2880 to 2nd/3140 on AtCoder); and discovers a novel MoE load-balancing loss in **20–30 generations** that transfers from a 556M/2.1B-token proxy to a 2.7B/29.4B-token MoE (`md:112-195, 459-473, 1046-1118`). *Failure boundary:* requires well-defined numerical objectives and manual evaluator setup (`md:230`); fixed hyperparameters across domains (`md:230`); when seeded with strong solutions (ALE-Bench), tends to stay algorithmically close to initialization ("potential of overfitting to the initialization solution", `md:154, 164`); async proposal queues introduce "off-archiveness" bias toward faster LLMs (`md:331`).
- **Adopt-when trigger:** Expensive-to-evaluate discovery or optimization problems (tens to a few hundred evaluations budget—e.g., ML training losses, multi-run agent scaffolds, heuristic optimization) where every evaluation counts and near-duplicate LLM proposals must be filtered out before execution.

---

## Layer 1 — Operational Spec

### 1. Fitness-Gated Artifact-Only Communication (`extract/lange2025-shinkaevolve/html/2509.19349.md:42-103`)
- **Archive-mediated state, no peer chat:** Like AlphaEvolve, workers do not chat directly. Each mutation step reads a **fixed-size island archive** storing evaluated programs, scalar fitness \(r_i\), "public" metrics (visible to the LLM), "private" metrics (held out), and structured textual execution feedback (`md:54, 86, 405-417`).
- **Hierarchical context construction:** Uniformly samples an island ID, then draws one primary parent program plus inspiration exemplars from top-\(K\) performers and random archive members (`md:54`, e.g., 4 archive + 2 top-\(k\) inspirations in Table 1 `md:515-520`). Periodic migration diffuses programs across islands while protecting each island's best performer from migrating (`md:54`).
- **Online Meta-Scratchpad (structured global memory):** Every \(T\) generations (e.g., \(T = 5\) or \(10\)), a meta-agent summarizes recent evaluated programs into individual summaries, global insights, and up to 5 actionable implementation recommendations appended to subsequent mutation prompts (`md:94-103`, Tables 1–5). This adds a low-bandwidth, fitness-grounded synthesis channel without free-form multi-agent conversation.
- **Sequential vs. async queue tradeoff:** Default implementation generates proposals **sequentially** against all completed archive jobs before enqueuing evaluation (`md:329`). A fully asynchronous proposal+evaluation queue raised throughput but introduced **"off-archiveness"** (proposals generated without seeing in-flight results) and biased evaluation slots toward faster-to-query LLMs (`md:331`).

### 2. Mutation Operators & Diversity / Novelty Mechanisms (`md:56-83`)
- **Balanced parent selection (`md:56-63`):** Contrasts rank power-law \(p_i \propto r_i^{-\alpha}\) with **weighted performance-novelty sampling**:
  \[
  w_i = \sigma\!\bigl(\lambda (F(P_i) - \alpha_0)\bigr) \cdot \frac{1}{1 + N(P_i)}, \qquad p_i = \frac{w_i}{\sum_j w_j},
  \]
  where \(\alpha_0 = \operatorname{median}(\{F(P_j)\})\), \(\lambda\) controls selection pressure (10.0 across all 4 benchmarks), and \(N(P_i)\) is the program's offspring count (penalizing over-exploited parents).
- **Three mutation operators (`md:66-76`):** (1) `SEARCH`/`REPLACE` diffs, (2) full rewrites of `EVOLVE-BLOCK-START`/`END` regions, and (3) **crossover** combining the parent with an additional sampled archive program (e.g., probabilities `[0.45, 0.45, 0.1]` on Circle Packing, `[0.6, 0.3, 0.1]` on AIME/ALE-Bench). Invalid patches trigger Reflexion-style resampling with parser error feedback (up to 3–10 attempts) (`md:78`, Tables 1–5).
- **Two-stage novelty rejection sampling (`md:80-83`):** Before spending evaluation compute, ShinkaEvolve embeds the mutable code block (using `text-embedding-3-small`) and computes maximum cosine similarity against the island subpopulation. If similarity exceeds \(\eta = 0.95\), proposals are rejected (or gated by an optional LLM-as-novelty-judge at temperature 0.0 to check whether the edit is meaningfully different).

### 3. Bandit-Based LLM Ensemble Selection (`md:92`)
- **Non-stationary UCB1 bandit:** Dynamically adapts model sampling probabilities across a multi-provider pool (e.g., `claude-sonnet-4`, `o4-mini`, `gpt-4.1`, `gpt-4.1-mini`, `gpt-4.1-nano`, `gemini-2.5-pro`, `gpt-5`) as the archive matures.
- **Breakthrough-seeking reward shaping:** Updates each LLM arm not on raw fitness \(r_i\), but on normalized exponentiated positive improvement over the baseline \(r_i^b = \max(r_{\text{parent}}, r_{\text{init}})\):
  \[
  r_i^u = \exp\!\bigl(\max(r_i - r_i^b,\, 0)\bigr) - 1,
  \]
  which accounts for archive non-stationarity and explicitly favors bold, high-upside mutations over safe incremental tweaks (`md:92`).

### 4. Sample Efficiency & Benchmark Results (`md:104-195, 455-1188`)
- **Circle Packing (\(n=26\) in unit square, `md:106-125, 455-595`):**
  - Achieves new SOTA in **150 generations** (archive 40, 2 islands, `migration_rate=0.0`, max 5 parallel jobs): **2.635983099** under OpenEvolve's \(10^{-6}\)-slack verifier \(\to\) **2.635982839** exact after shrinking each radius by \(10^{-8}\) (beating AlphaEvolve's 2.635). Direct evolution under AlphaEvolve's exact verifier reached **2.635977709** using more samples—showing that **relaxed surrogate verification + exact post-processing** boosts sample efficiency (`md:459-473`).
  - Discovered algorithm combines golden-angle spiral initialization, hybrid SLSQP + simulated annealing with reheating, and 70% local / 30% global ring-rotation perturbations (`md:124, 1423`).
- **AIME 2024 Agent Scaffolds (`md:126-145, 596-726`):**
  - **75 generations**, max 10 LLM calls/problem on `gpt-4.1-nano` (3 eval runs over 30 problems/candidate); note UCB1 disabled (`LLM dynamic selection: null`, Table 2 `md:684`).
  - Discovers a Pareto-optimal **7-call** 3-stage scaffold: 3 distinct expert personas (temp 0.7) \(\to\) 3 independent skeptical peer reviews (temp 0.1) \(\to\) 1 editor-in-chief synthesis (temp 0.0) + majority-vote fallback (`md:144`). Generalizes better to unseen AIME 2025 than AIME 2023 and transfers to `gpt-4.1-mini`, `gpt-4.1`, and `o4-mini` (`md:134`).
- **ALE-Bench LITE (`md:146-165, 727-849`):**
  - **50 generations** in C++ seeded from ALE-Agent's best solutions across 10 AtCoder heuristic contests (note novelty rejection disabled: `Embedding model: None`, Table 3 `md:789-793`).
  - Average **+2.3%** improvement over ALE-Agent; `ahc039` improves from **5th (2880)** to **2nd (3140)** on the AtCoder leaderboard (`md:154, 164`). Public-to-private generalization check: taking the max private score among top-5 public candidates only moves the average from **1923.5 to 1927.0** (little public-set overfitting, `md:731`).
- **MoE Load Balancing Loss (`md:166-195, 850-1188`):**
  - Evolved on a 556M MoE (64 experts, top-8, 82M active params, 2.10B FineWeb tokens, \(r = -(L_{\text{CE}} + L_{\text{imb}})\)) over **30 iterations** in prose (`md:174, 1046`; **20 generations** in Table 5 `md:1117-1118`—minor reporting discrepancy).
  - Discovers an entropy-scaled minimum-usage floor regularizer (\(\tau = 0.064/N_E\)) added to global-batch LBL (`md:184-194`). Transfers to a **2.7B** MoE (404M active, 29.36B tokens) across \(\lambda \in \{0.001, 0.01, 0.1\}\), improving both perplexity and 7-benchmark downstream accuracy (`md:174, 1046-1097`).

### 5. Ablations (`md:196-221`, Figure 9, on Circle Packing)
- **Parent selection (`md:204-209`):** **Weighted sampling** outperforms both **Hill Climbing** (strong initial rise, plateaus early in local optima) and **Best-of-\(N\) / random search** (ignores evolutionary history, poorest convergence).
- **LLM ensembling (`md:210-215`):** **Bandit-based UCB1 ensemble** outperforms both a **Fixed uniform ensemble** and a **Single LLM** (`GPT-5-nano`). (Caption notes bandit "slightly improves" over fixed uniform; prose says "significantly outperforms".)
- **Novelty rejection sampling (`md:216-221`):** **Code-embedding rejection sampling** (\(\eta = 0.95\)) **strongly outperforms No Rejection Sampling**. Adding an **LLM-as-novelty-judge** yields only **marginal** extra gain over embedding similarity alone, indicating cheap embedding filtering captures most of the sample-efficiency benefit.
- *Missing ablations:* Meta-scratchpad, island migration, and crossover vs. diff/full-rewrite are not individually ablated in Section 5.

### 6. Limitations & Methodological Caveats (`md:154, 164, 228-239, 331`)
- **Initialization anchoring:** On ALE-Bench, evolved solutions remained algorithmically close to ALE-Agent's strong initial code, indicating risk of local-basin lock-in around a strong seed (`md:154, 164`).
- **Inconsistent component activation across benchmarks:** Not all three headline mechanisms are active everywhere—Circle Packing sets `migration_rate=0.0`, AIME disables UCB1 (`null`), and ALE-Bench disables code-embedding novelty rejection (`None`) (Tables 1–3).
- **Evaluator & hyperparameter rigidity:** Requires manual objective/evaluator design, numerical fitness signals, and fixed domain-specific exploration-exploitation hyperparameters (`md:230`); API costs remain a practical barrier (`md:238`).
- **Figure-only ablation numbers:** Section 5 plots ablation curves (Figure 9) without reporting exact numeric endpoint tables, seed counts, or error bars in the text.
