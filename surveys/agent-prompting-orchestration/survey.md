# Field map: agent prompting and orchestration — instruction effects, prompt optimization, multi-model aggregation, and divergence attribution

Mode: **recall base + grounded falsification slice** (2026-08-15). The map
was built from pretrained recall (2026-01 cutoff) plus light search; the
falsification slice then read ten anchor/neighbor papers via prompted
arXiv-HTML extraction, snowballed their citers (Semantic Scholar Graph
API), and ran the reframing queries in *Disconfirming pass*. Read-backed
nodes cite `related-work/papers.yaml` keys. A second grounded slice
(2026-09-25, §J) read RRSI and nine harness-evolution neighbors in full;
three of those (Meta-Harness, RHSI, delta attribution) were read from
saved source HTML because their Markdown failed the fidelity gate; the
first two now have marker-pdf extracts, and the blog has none
(20 manifested / 20 verified / 19 grounded / 19 extracted; 15 concept
digests, `related-work status` 2026-09-26). A focused grounded update (2026-10-14, §J4) reads MASS v1 including all
appendices. A third grounded slice (2026-11-29, §J5) forward-snowballed
Meta-Harness, HarnessFix, HarnessBank, RRSI, and ModularRSI via Semantic Scholar
and arXiv through 2026-11-29 and read seven Oct–Nov 2026 papers in full
(TransHarness, The RSI Tax, Retrospective Adaptation, Autoresearch Harness,
ELITE, Auditing RSI, and SIM), plus GUARD at abstract depth; counts from
`related-work status` (2026-11-29) are now 33 manifested / 33 verified / 27
grounded / 27 extracted, with 23 concept digests. Effectiveness grades
remain capped at
`single-source` (each claim still rests on its own paper); `folklore`
where honest.

Coverage cutoff: literature as represented in pretraining through
2026-01, plus web search 2026-08-15 (no venue-scoped sweep). §J adds a
grounded slice through 2026-09-25 (RRSI anchor + backward snowball), a
2026-10-14 update (MASS anchor), and a 2026-11-29 grounded update (Semantic
Scholar forward citations of Meta-Harness, HarnessFix, HarnessBank, RRSI, and
ModularRSI plus arXiv title/abstract queries for harness evolution and rollout
review through 2026-11-29). Saturation was reached for the Oct–Nov 2026
coding/autoresearch harness-evolution methodology cluster; domain-specific
robotics/multimodal RSI papers (NavRSI, MedicalRSI, RoboEvo², etc.) were
intentionally excluded.

Created for placement of the `research/differential-instruction-diagnosis`
program (`~/agents`); see *Placement* at the end. Introspection-faithfulness
material is deliberately thin here — the sibling survey
[`surveys/llm-intelligence/survey.md`](../llm-intelligence/survey.md) owns it
(§E2 CoT unfaithfulness, §F1 introspection/self-report, §H1 concealed
cognition) and is partly `grounded`.

## Map orientation

Three axes organize the field:

- **object** — a single prompt; a structured/multi-file instruction corpus;
  a whole agent scaffold (tools + prompts + control flow);
- **mechanism** — measure instruction effects; optimize instruction text;
  aggregate multiple agents/samples; judge outputs; attribute causes of
  behavior or divergence; repair a corpus from attributed causes;
- **signal** — outcome metrics; model self-report; trajectory/transcript
  evidence.

Most published work sits at {single prompt or scaffold} × {optimize or
aggregate} × {outcome metrics}. Attribution mechanisms and
corpus-level objects are the sparse edge.

## A. Instruction-sensitivity measurement

What it is: quantifying how much and in what direction instruction wording,
framing, and structure move model/agent behavior. The problem it addresses:
single-prompt evaluations silently overfit conclusions to one wording.

- **A1 Multi-prompt evaluation.** Mizrahi et al., "State of What Art?"
  (TACL 2024, arXiv 2401.00595): across millions of instances, instruction
  paraphrases change absolute *and relative* model rankings. Previously
  verified in this repo (`topics/agent-instructions.md`, web-checked
  2026-05-29). Grade: `single-source` (recall cap; the in-repo check verified
  existence, not replication). Design consequence: any corpus conclusion must
  survive paraphrase, not one wording.
- **A2 System-prompt effects on engineering agents.** An empirical study
  isolating system-prompt detail for code generation (arXiv 2602.15228) and a
  motivation-framing study (arXiv 2603.14373: framing shifts agents from
  breadth-first scanning to depth-first investigation) — both previously
  verified in this repo (same 2026-05-29 pass). Grade: `single-source`.
  Consequence: tone and framing are live variables, so a diagnosis protocol
  must control them, not only content.
- **A3 Config- and harness-induced divergence.** Read 2026-08-15
  (`beliefdiv2026`, `agentconsistency2026`). Harness belief divergence
  (arXiv 2607.04528): six harness configs with task, model, and
  instructions held fixed — divergence comes from how each harness
  filters and gates execution feedback, not from instruction text, and is
  large (failure-mode divergence up to 0.80). Behavioral reproducibility
  (arXiv 2605.28840; 6 models × 19 tasks × 10 runs): the same-model rerun
  noise floor — tool-sequence similarity 0.87, argument consistency 0.69,
  ~60% of divergence arising in steps 1–2, task ambiguity the dominant
  driver. Grade: `single-source` each. Design consequences: hold the
  harness fixed or its effect swamps corpus attribution, and size
  cross-model divergence against the same-model rerun floor. Nearest
  confusable: A1 — A3 varies the harness/config, holding the prompt fixed.

## B. Automated prompt/instruction optimization

What it is: treating instruction text as a search space optimized against an
outcome metric. Problem addressed: hand prompt-engineering is slow and
unprincipled.

- **B1 Instruction search:** APE (Zhou et al., ~2022) and OPRO (Yang et al.,
  ~2023) — LLM proposes/rewrites instructions, scored on a task metric.
  Grade: `folklore`-to-`single-source` (recall).
- **B2 Program-level optimizers:** DSPy/MIPROv2 — jointly tune instructions
  and demonstrations across a multi-stage pipeline. Grade: `single-source`
  (recall).
- **B3 Reflective/evolutionary:** GEPA, "Reflective Prompt Evolution Can
  Outperform Reinforcement Learning" (arXiv 2507.19457; ICLR 2026 oral;
  read 2026-08-15, `gepa2025`, [digest](concepts/gepa.md)). Reflection
  attributes successes/failures to prompt elements and rewrites them;
  instance-level Pareto selection; single system, outcome-scored;
  cross-model transfer measured post hoc only (Qwen3-8B → GPT-4.1-Mini
  +9%). Reported: beats GRPO by ~6% average with up to 35× fewer rollouts,
  MIPROv2 by >10%. Grade: `single-source` (self-reported numbers).
  Related: PromptBreeder, TextGrad (recall, `folklore`).

Relation to the rest of the map: B reads *execution/evaluation traces of one
system* and mutates text to climb a metric — and B3's reflection does
attribute failures to prompt elements before rewriting. The differences
from the diagnosis program below are (i) signal: outcome metric on own
trajectories vs divergence between two heterogeneous readers of the same
corpus, (ii) checkability: freeform reflective lessons vs clause citations
checkable against read traces, and (iii) object and validation: per-system
prompts climbed by score vs a shared maintained corpus patched under a
pre-registered ablation gate.

## C. Multi-agent aggregation (the consensus foil)

What it is: sampling or debating multiple agents/models and aggregating to
one answer. Problem addressed: single-sample unreliability.

- **C1 Self-consistency** (Wang et al., ~2022): sample many chains, vote.
  Grade: `folklore` (extremely widely reproduced informally; recall cap
  applies to any specific number).
- **C2 Multi-agent debate** (Du et al., ~2023; MAD and successors; includes
  heterogeneous cross-model debate): agents exchange answers and revise
  toward consensus. **PACE** (`mohammadabadi2026pace`, arXiv 2611.17610,
  abstract-read 2026-11-26) audits 9 published multi-agent studies under
  resource parity: 53 of 123 paired contrasts that beat a greedy pass become
  nonpositive against a sampled baseline (mean difference −0.042 vs. sampled
  or budget-matched baselines), and in a controlled MMLU-Pro test neither
  debate (−0.015) nor mixture-of-agents clears the equal-token
  self-consistency frontier. Grade: `single-source` (meta-audit + controlled
  experiment).
- **C3 Judge panels / mixture-of-agents:** aggregate via a judge or layered
  synthesis rather than voting. Grade: `single-source` (recall).

All of C treats inter-agent *disagreement as noise to be aggregated away*.
The disagreement itself is discarded as signal — the design choice the
diagnosis program inverts.

## D. LLM-as-judge and its biases

What it is: model-graded pairwise or rubric evaluation (MT-Bench, Chatbot
Arena adjacent, G-Eval). Judges compare *outputs*; no strand known to me
attributes output differences back to clauses of a shared system corpus.
Measured judge biases (recall, `single-source` each): position bias,
verbosity bias, and **self-preference/self-recognition bias** — a judge
favoring text its own model family produced. The last is direct measured
precedent for the lab-flattery hazard in any protocol where a model
evaluates its own family's behavior against a competitor's.

## E. Self-critique and revision

- Self-Refine (Madaan et al.) and Reflexion (Shinn et al.): revision from
  self- or environment-feedback. Grade: `single-source` (recall).
- The bounding negative result: Huang et al., "LLMs Cannot Self-Correct
  Reasoning Yet" (ICLR 2024, arXiv 2310.01798; previously verified in this
  repo 2026-05-29): intrinsic self-correction without external feedback does
  not help and can hurt. Design consequence: a revision stage is only
  well-founded when driven by *external* evidence — e.g. a peer transcript —
  not by re-prompted introspection alone.

## F. Trajectory attribution, forensics, and harness repair — nearest cluster

Read 2026-08-15 (prompted arXiv-HTML extraction; keys in
`related-work/papers.yaml`):

- **SkillTriage** — "Agent Skills Can Be Harmful" (arXiv 2608.11888,
  `skilltriage2026`): contrastive target-vs-reference trajectories on one
  system (OpenCode + Claude Opus 4.6); attribution at skill-module
  granularity, 88.8% subcategory accuracy; classification only, no repair.
- **RESKILL** (arXiv 2609.15684, `deng2026reskill`, abstract-read 2026-11-26):
  closes the repair gap next to SkillTriage for interactive agents by
  maintaining an explicit repair state linking failure hypotheses to candidate
  skill patches, selecting local repairs by coverage-based attribution, and
  conditioning later rounds on unsuccessful retests (+3.7 pp over direct
  repair, +3.3 pp over hypothesis-conditioned repair on ALFWorld/TextCraft).
  Single-system failure signal, no cross-model divergence.
- **Black-box forensics** (arXiv 2606.22698, `agentforensics2026`):
  attributes which system prompt / base model powers an endpoint from
  conversations alone; prompts are opaque classification units — no
  clause-level attribution, no repair. ~97% pairwise prompt attribution on
  structurally different prompts, <80% under paraphrase; prompt
  sensitivity is model-dependent.
- **PromptExp** (arXiv 2410.13073, `promptexp2024`): token→component
  attribution (IG + perturbation) per model, two models evaluated
  separately; human-in-loop refinement (compression user study) — a weak
  repair loop, no cross-model signal, no corpus routing.
- **HarnessFix** (arXiv 2606.06324, `harnessfix2026`,
  [digest](concepts/harnessfix.md)): the nearest attribute+repair
  neighbor — failed-trajectory steps aligned (HTIR) with harness
  artifacts including prompt templates; scoped repair operators;
  regression-aware validation; +6.3–18.4% on four agent benchmarks.
  Single-system failure signal, no cross-model divergence, no shared
  corpus.
- **Harness self-evolution cluster** (HarnessFix citers, 2026: Harness-R1,
  HarnessBank, Capability Sheaves, Harness Handbook — existence-only): an
  active strand converging on diagnose→repair for scaffolds.
- **One Recipe, Many Harnesses** (arXiv 2608.10178, `onerecipe2026`,
  [digest](concepts/one-recipe.md)): closest goal overlap — asks which
  evolved harness content is model-specific vs portable, via separately
  evolved per-(language, model) harnesses compared post hoc; per-edit
  predicted-impact contracts are precedent for pre-registered patches. No
  shared corpus, no divergence-as-live-signal.

Grade: `single-source` each. The cluster attributes and (in the harness
strand) repairs — but from failure signals on single systems, at module or
artifact granularity, never from divergence between heterogeneous
producers of one shared corpus.

## G. Differential testing (software lineage)

McKeeman 1998; compiler differential testing (Csmith lineage): run one input
through independent implementations of one spec; divergence flags a defect in
an implementation *or an underspecified region of the spec* — the
undefined-behavior case. Grade: `folklore` (textbook SE). This is the exact
structural ancestor of stage 1 of the diagnosis program: models are
implementations, the boot corpus is the spec, divergence on
"corpus-undefined behavior" localizes spec gaps.

## H. Introspection faithfulness — pointer

Whether a model's stated reason for its behavior reflects the actual cause is
bounded by the CoT-unfaithfulness results (Turpin et al.) and the
introspection/self-report literature. Owned by
[`surveys/llm-intelligence/survey.md`](../llm-intelligence/survey.md)
§E2/§F1/§H1 — consult there; do not duplicate. Design consequence: model
self-attribution is enrichment evidence, never the trust floor.

## I. Instruction-corpus auditing — static and perturbation-based

Read 2026-08-15:

- **Arbiter** (arXiv 2603.08993, `arbiter2026`,
  [digest](concepts/arbiter.md)): static contradiction audit of vendor
  agent-CLI system prompts (Claude Code, Codex CLI, Gemini CLI) at
  block/AST/directive granularity; multiple LLMs as diverse *auditors*
  (categorically different findings per model — measured precedent for
  audit-panel diversity); detects, does not patch; one finding externally
  validated by a Google patch. Also: prompt architecture predicts failure
  class — modular corpora exhibit composition-seam bugs.
- **Instruction Bleed** (arXiv 2606.26356, `instructionbleed2026`,
  [digest](concepts/instruction-bleed.md)): compositional behavioral
  leakage between co-resident prompt modules, measured by perturbing
  non-focal modules (d=0.63 interference from an irrelevant added module,
  sub-threshold); single model; proposes module-interaction regression
  testing, no repair.

Grade: `single-source` each. This strand audits the corpus object directly
— statically or by perturbation — without task-trajectory divergence as
signal and without a repair loop; its regression tests are natural
post-patch checks for the diagnosis program.

## J. Recursive harness evolution and its generalization gap

Grounded slice 2026-09-25, anchored on RRSI and snowballed from its
reference list; full reads recorded in `related-work/papers.yaml`. What it
is: an LLM proposer repeatedly edits an agent harness — prompts, control
flow, tools, skills, memory — from feedback on an *evolve set*, a selector
keeps winners, and the result is sold as agent-level recursive
self-improvement. Problem addressed: hand harness engineering is limited
by how many trajectories an engineer reads. Nearest confusable: B
(prompt optimization; J edits executable scaffolds and whole instruction
bundles) and F (HarnessFix repairs from failures with regression checks;
J searches from scores).

- **J1 Unregularized evolution.** Meta-Harness ([digest](concepts/meta-harness.md);
  arXiv 2603.28052): a Claude Code proposer reads all prior candidates'
  code, scores, and raw traces from a filesystem; raw traces beat scores or
  summaries in its ablation. TerminalBench-2 is searched and scored on the
  same 89 tasks, guarded only by inspection and a task-string regex.
  Recursive Harness Self-Improvement ([digest](concepts/rhsi.md); 2607.15524)
  evolves and scores each harness on the *same single task*. Grade:
  `single-source`; neither design can separate mechanism from memorization.
- **J2 Evaluation critiques — the disconfirming core.**
  - Rethinking the Evaluation ([digest](concepts/rethink-he.md); 2607.12227):
    on Terminal-Bench 2.1, AHE-style evolution does not beat matched
    test-time sampling; held-out gain +0.6 pp (≈1 of 68 rollouts); edits
    "memorize fixes rather than distilling strategies". Small budget (K=5).
  - Delta attribution ([digest](concepts/delta-attribution.md); Ding,
    Durrett et al., blog): decomposes a gain exactly into overfitting O
    (neutralize shortcuts — lookup tables, item-ID gates, answer-string
    matches, distilled recipes — then rescore), test-time scaling T
    (compute-matched baseline), and generalizable G. On Meta-Harness runs:
    ALFWorld O 98 / G 2; LiveMath O 79; CREATE T 73; SWE-bench mixed, and
    two settings with O≈0 still *regress* on test (27B: train 77→85, test
    66→64). Soft behavioral fitting (preferring a benchmark's frequent
    answer) escaped a code-only check.
  - Harness Updating Is Not Harness Benefit ([digest](concepts/update-benefit.md);
    2605.30621): the agent model, not the evolver, dominates benefit (≤5 pp
    across evolvers vs 36 pp across agents); weak agents fail to load or
    follow evolved skills. In-stream scoring only.
  - Evo-Bench ([digest](concepts/evo-bench.md); 2608.09096): disjoint
    448-task held-out suite; gains +16 pp are real but mostly *added
    missing tools* to a crippled seed; validation overstates held-out by
    3.5–7.2 pp; byte-identical revisions spread 2.2 pp; one evolver evaded
    the answer-leak scanner.
  Grade: `single-source` each, but four independent groups converge:
  unregularized evolve-set gains are largely fit, noise, or compute.
- **J3 Generalization-targeting methods.**
  - RRSI ([digest](concepts/rrsi.md); 2609.24972): annealed edits-per-round
    budget, edit-history credit, pre-evaluation LLM leakage critic,
    noise-band acceptance floor, cost-vs-gain acceptance, pruning.
    Workspace OOD average 43.6 vs H0 39.7 vs unregularized 40.3, at 2.42M
    vs 3.80M tokens/trial. Only two grouped ablations; critic unablated;
    selection reuses the evolve set; Harvey (evolve) and APEX (OOD) share
    a Gemini judge; one run per arm.
  - HarnessCompass ([digest](concepts/harnesscompass.md); 2608.01918):
    content gate in the writer prompt bans task ids/test names; held-out
    SWE-bench split drawn from the same repositories; first-person agent
    feedback *raised* evolve score and *lowered* held-out.
  - HarnessBank, v1 "gated semantic quality-diversity"
    ([digest](concepts/gated-qd.md); 2607.13683): failure-type-keyed
    archive, paired z-gate, activation check, sealed test split; no content
    screen. Ablating the gate left the deployed harness unchanged. Its
    "matching law" — a patch helps the model whose dominant failure it
    targets (+11–15) and is ≈0 or harmful elsewhere — is the strongest
    evidence here for model-scoped instructions.
  - ModularRSI ([digest](concepts/modular-rsi.md); 2609.14857): evolves on
    2,000 externally sourced tasks screened against the eval benchmarks;
    under that split, AHE and Meta-Harness gain ≈+1 pp. Headline
    configuration chosen by its SWE-bench Verified test score.
  - RSEA, "Recursive Self-Evolving Agents via Held-Out Selection"
    (2606.28374; abstract only, `[R]`): accepts only changes that pass a
    held-out gate — the separate-selection-split remedy RRSI cites
    (Dwork et al. reusable holdout) but does not implement.
  - **Growing Harness** (`li2026growingharness`, arXiv 2609.26760,
    abstract-read 2026-11-26): trace-localized edits, joint failure-window
    repair, and a success-first held-out rollback gate compile recurring
    control out of LLM context into persistent executable harness code,
    cutting LLM calls 76–92% and inference cost 74–99% across 4B–120B models
    on BrowseComp-Plus and WebArena-Verified.
  Grade: `single-source` each; no method has been evaluated by another
  group.

- **J4 Workflow/harness search followed by weight adaptation.** MASS
  ([full appendix report](concepts/mass.md); `lee2026mass`, 2610.12176v1)
  extends RHI with SFT on selected orchestrator/worker traces: 119 episodes
  from eight distinct tasks, then a second cycle. Its fixed collection
  directive already mandates bounded workers, artifact interfaces,
  verification, and targeted re-delegation. Under a generic team directive,
  the first-cycle student's share against the base is 53.5%, versus 62.4%
  under bare prompts; no matched generic-directive SFT control isolates the
  value of evolved workflows. Appendix E.3 records opposite unanimous
  judgments for identical prompts and workflows with the same recorded
  seed. Appendix G.3 records a simulator revision that weakens task meaning
  yet wins 5/6 judgments. Public SWE-bench Verified scores decline
  62.6→61.1 over two cycles (500 scheduled tasks × three trials), while
  research gains often accompany higher deliverable completion. **Self-HPO**
  (`wei2026selfhpo`, arXiv 2610.22791, abstract-read 2026-11-26) is the
  RL-backed counterweight: alternating harness-proposal (H-step) and policy
  RL (P-step) on hard training tasks lifts Qwen3.5-35B-A3B from 57.8% to
  64.8% across three coding benchmarks with super-additive joint gains that
  retain benefit when paired with base counterparts. Grade:
  `single-source`; public scores `benchmark-reported`. Design consequence:
  measure frozen instruction value separately from lucky-output selection,
  generic prompting, training-data composition, and changed weights.

- **J5 Stats + rollout-review + evaluation-free wave (Oct–Nov 2026, grounded
  2026-11-29).** Seven full-text reads converge on a far cheaper, higher-transfer
  methodology than evaluate-and-select harness sweeps:
  - **TransHarness** ([digest](concepts/transharness.md); `xia2026transharness`,
    arXiv 2611.33757): derives execution-context-triggered diagnostic policies
    $u = (s, g, c)$ from same-task success–failure rollout contrasts
    $(\tau^+, \tau^-)$, then screens candidates via **archived-history replay**
    ($G(\mathbf{n}) = \mathbb{I}[n_\pm/N < 0.9]\mathbb{I}[n_- \ge n_+]$, zero
    fresh rollouts) plus independent semantic selection ($v_d, v_s, v_a$).
    Formalizes why always-on rules fail strong models: $\Delta = (1-p_0)r - p_0 q$
    forces $q < \frac{1-p_0}{p_0}r$. Reaches 76.4% DeepSWE v1.1 (+3.2 over base,
    vs Meta-Harness −4.1, RRSI +0.3) and 95.5% Terminal-Bench 2.1 at lowest
    evolution cost (132.7M tokens). Removing learned triggers costs −3.8 pp
    (regressions 9.7→13.3%); replacing diagnostic reassessment with rigid
    prescribed fixes costs **−10.9 pp** (regressions →16.5%).
  - **The RSI Tax** ([digest](concepts/rsi-tax.md); `zhang2026rsitax`, arXiv
    2611.13524): end-to-end streaming accounting over 2,328 task pairs shows
    Meta-Harness, EvoSkill, and RRSI incur **109–393% RSI Tax**, of which
    **74.8–93.6% is candidate verification** and **23.7–63.6%** is spent on
    artifacts never used later. A 2,048-token bounded note updated every 4 tasks
    from failure excerpts (**SRN**, <0.4% RSI Tax) matches or beats all three
    while saving **65.6–71.0% total tokens**.
  - **Retrospective Adaptation** ([digest](concepts/retro-adaptation.md);
    `treude2026retro`, arXiv 2610.34938): empirical study of `/retro` on Claude
    Code Opus 5.5 (30 SWE-bench issues, 125 proposals, 12 evaluated one-at-a-time).
    18/43 lint proposals were prior-driven bloat; of 7 informative transfer
    events, only 2 eliminated repeated work, 1 reduced it, 4 had zero effect,
    and an incomplete known-failures file *added* baseline checks on 4/5
    unrelated control sessions (median time 82s→245s).
  - **Autoresearch Harness / MLEvolver** ([digest](concepts/autoresearch-harness.md);
    `tam2026autoresearchharness`, arXiv 2611.28244): controlled ablation on
    MLE-Bench & KernelBench across `gpt-oss-120b`, `gpt-6-luna`, `gpt-6-sol`.
    **Context folding** (individually addressable attempt digests + on-demand
    unfold) beats rolling compaction across all 6 settings (+18–24% late-stage
    new-best rate); **usage-based skill deletion** (+4.1%) beats always-on
    promotion (+3.0%) and merging (+2.2%). Combined (`MLEvolver`) hits 72.7%
    MLE-Bench Lite medals and 94% KernelBench L3 $\mathrm{fast}_1$.
  - **ELITE** ([digest](concepts/elite.md); `ren2026elite`, arXiv 2611.21056):
    **evaluation-free** Explore-then-Integrate — $K=7$ independent same-parent
    exploratory implementations filtered by deterministic structural/smoke gates
    ($G_{\mathrm{exp}}, G_{\mathrm{acc}}$) and synthesized at the *mechanism*
    level (complementary/redundant/conflicting). Zero downstream task rollouts
    inside the loop; 85.6% SWE-bench Pro (vs 60.0% seed) and best zero-shot
    transfer (73.3% Verified, 69.3% Polyglot) at 3.2–8.8× lower wall-clock than
    DGM/HGM; lifts `mini-swe-agent` + Opus 5.5 by +6 to +11.7 pp. Dropping
    deterministic gates collapses avg score 76.1→52.0%.
  - **Auditing the Product, Not the Recursion** ([digest](concepts/auditing-rsi.md);
    `chen2026auditingrsi`, arXiv 2610.27610): full-text census of 114 studies
    (90 RSI) + 3 formal barriers (null-loop winner's curse, coupled-audit judge
    bias, diagonal non-identification of co-evolving improvers). Only 45%
    (human-coded) test on tasks unused for selection, 14% audit $\ge 2$ loop
    reruns, and 4/26 improver claimants run same-start swap tests. Supplies a
    claim-indexed reporting standard (C1–C5).
  - **Self-Improvement Memory (SIM)** ([digest](concepts/sim.md); `yu2026sim`,
    arXiv 2611.18856): optimizer-side memory grouped by root-cause hypothesis
    (storing rationale, pre-registered predicted vs observed outcomes including
    regressions, and model/domain provenance) beats harness-only continuation
    across all 6 dataset transitions (+2.43 to +4.35 pp) and 9/10 paired coding
    continuations (mean +2.36 pp, $p=0.003$).
  - **GUARD** (`zhang2026guard`, arXiv 2611.23476; abstract-read `[R]`):
    grader-free continual harness evolution via pre-execution self-checks,
    directional regret, and a Soft-HURT non-regression gate with scoped fixes.
  Grade: `single-source` each; cross-study convergence is strong on three design
  consequences: (1) **avoid live candidate re-execution inside the inner loop**
  (replace with archived-trace replay gating as in TransHarness, or
  explore-then-integrate + deterministic checks as in ELITE); (2) **enforce a
  strict boot/note budget + usage-based pruning + triggered relocation** (RSI
  Tax, Autoresearch Harness, TransHarness, Retrospective Adaptation); and
  (3) **keep root-cause-grouped optimizer memory with predicted vs observed
  outcomes** (SIM) and claim-indexed audits (Auditing RSI).

What actually prevents memorization, ordered by evidence: (1) **split
design** — evolve/select/confirm on disjoint, preferably out-of-source
suites (Evo-Bench, ModularRSI, RSEA, TransHarness) makes memorization unable
to inflate the reported number, though it does not stop it happening; (2)
**compute matching, RSI-Tax accounting, and neutralization** (delta
attribution, RSI Tax) to measure O, T, and verification overhead; (3) **replay
selectivity and noise floors** calibrated from archived histories and identical
reruns (TransHarness replay gate, RRSI, Evo-Bench, HarnessBank, Auditing RSI);
(4) **content screens** on diffs (RRSI critic, HarnessCompass gate, ModularRSI
self-review, Meta-Harness regex) — unablated everywhere, catching only
explicit leakage; soft behavioral fitting and judge-style fitting pass them by
construction.

## Contested results

- **Debate vs matched-compute sampling:** PACE (`mohammadabadi2026pace`,
  arXiv 2611.17610) audits 9 multi-agent studies and finds 53/123 greedy-beating
  contrasts turn nonpositive against sampled baselines (mean −0.042), and
  debate/MoA fail to clear equal-token self-consistency on MMLU-Pro. Axis of
  disagreement: compute matching and answer-extraction protocol.
- **Prompt-optimizer margins vs baseline strength:** reported gains for
  optimizers (B1–B3) shrink against strong hand-tuned or few-shot baselines;
  axis: baseline effort budget. (Recall.)
- **Judge reliability:** agreement with humans varies sharply by task and
  rubric; axis: task type and rubric granularity. (Recall.)
- **Does harness evolution transfer?** Method papers (RRSI, HarnessBank,
  Evo-Bench, ModularRSI) report held-out gains; critiques (Rethinking,
  delta attribution) find held-out ≈0 or regressions. Axes: seed-harness
  strength (a crippled seed leaves real mechanism to add), split source
  (same-benchmark vs external), and compute matching. (Grounded
  2026-09-25, §J.)

## Negative / quiet results

- Intrinsic self-correction (E): the load-bearing negative result, in-repo
  verified.
- "Ask the model why it did that" as debugging: practitioner folklore;
  bounded by H — unfaithful explanations are common enough that unverified
  self-report cannot carry a diagnosis alone.
- Early instruction-induction (APE-era) gains quietly shrank on harder,
  multi-step agent tasks. (Recall, `folklore`.)

## Baseline sensitivity

Optimization and aggregation claims in this field are unusually
baseline-sensitive: the honest comparisons are against a *well-tuned single*
prompt/model at matched compute, and several headline effects (debate,
optimizer margins) attenuate there. Any effectiveness claim adopted from this
map into a decision should be re-checked at the intended compute and
baseline-effort point. Harness evolution (§J) is the sharpest case: its
gains shrink to ≈0 against matched test-time sampling (Rethinking) and
split into overfitting plus bought compute under delta attribution.

## Placement: `research/differential-instruction-diagnosis` (~/agents)

Grid cell: {object: shared multi-file boot corpus — generalizing to any
versioned instruction set, task-scoped through boot omnibus} × {mechanism:
cause attribution + corpus repair} × {signal: transcript-objective read
traces, forked-producer self-report, peer audit}, with two heterogeneous
frontier producers.

Filled neighbors: B3 (reflective optimization — attributes to prompt
elements, then rewrites; single system, outcome-scored); C (aggregation
discarding divergence); D (output judging without corpus attribution); F
(failure-signal attribution and harness repair, single system); G (the
structural ancestor, non-LLM); I (corpus auditing without trajectories or
repair).

Grounded correction (2026-08-15): the bare attribute+repair combination IS
occupied at adjacent objects — GEPA attributes to prompt elements then
rewrites (outcome-scored), HarnessFix attributes failures to harness
artifacts including prompt templates then applies scoped repairs
(regression-validated), PromptExp closes a human-in-loop refinement. One
Recipe reaches the shared-vs-model-specific question by evolving separate
per-cell harnesses and comparing artifacts post hoc — destination overlap,
different route, no shared corpus.

The narrowed open cell — signal and object, not mechanism: behavioral
divergence between heterogeneous producers under one shared versioned
corpus as the diagnostic evidence, clause-cited attribution checkable
against transcript read traces, patches routed back into that corpus and
its model-scoped supplement files, validated by pre-named-slice ablation.
Why plausibly unexplored: it presupposes a maintained multi-file corpus with
per-model supplements (rare outside serious agent-ops), session-continuation
access to producer reasoning, and willingness to run a competitor's model on
one's own corpus — none of which benchmark-centric labs need.

`novelty-confidence: moderate` — grounded falsification pass 2026-08-15
(ten papers read, three citer snowballs, four reframing queries; record in
`frontier.md`) found no occupant of the narrowed cell. Residual risk:
citers of the freshest cluster (Arbiter, Instruction Bleed, One Recipe)
are unswept, debate-survey reference lists are unmined, and industrial
write-ups (AgentAssay-style practitioner regression testing) were only
spot-checked.

Frontier state — the provisional-claim inbox for the unread 2026 anchors,
the formal void map, and the falsification-gate record — is
[`frontier.md`](frontier.md).

## Disconfirming pass

Light-search queries run 2026-08-15 (general web search):

1. `cross-model divergence attribution system prompt "differential testing"
   LLM agents instruction corpus` — found cluster F (SkillTriage, harness
   belief divergence, behavioral reproducibility, black-box forensics).
2. `GEPA reflective prompt evolution optimization arXiv` — confirmed B3
   anchor (2507.19457, ICLR 2026 oral).
3. `two different LLMs same system prompt explain divergent outputs attribute
   instruction clause self-explanation prompt debugging` — practitioner
   folklore plus PromptExp; no hit on the placement cell.

Grounded falsification slice, 2026-08-15 (Semantic Scholar Graph API +
general web search; prompted arXiv-HTML reads):

4. Forward citations of GEPA (2507.19457) → surfaced HarnessFix
   (2606.06324); of PromptExp (2410.13073) → no relevant citers; of
   HarnessFix → the 2026 harness self-evolution cluster incl. One Recipe
   (2608.10178).
5. `attribute behavioral divergence two different LLMs same system prompt
   instruction clause diagnosis repair` → model-diffing and
   multi-agent-behavior strands; no cell occupant.
6. `"system prompt" OR "instruction corpus" regression testing cross-model
   patch AGENTS.md divergence 2026` → Instruction Bleed (2606.26356),
   Arbiter (2603.08993), practitioner regression-testing posts; no cell
   occupant.
7. Title searches resolving flagged citers (HarnessFix, One Recipe).

Still not checked: forward citations of Arbiter, Instruction Bleed, and
One Recipe; debate-survey reference lists; systematic non-arXiv
industrial write-ups.

<!-- reviewed 2026-11-26 (Neon) -->
