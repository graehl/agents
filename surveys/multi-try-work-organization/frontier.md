# Frontier overlay: provisional claims, void map, and open comparisons

**Mode:** grounded (overlay on [survey.md](survey.md); coverage cutoff 2026-12-27).
**Depth:** analysis only — provisional claim inbox, void map, and falsification-gated leads. No runs launched.

---

## Provisional claim inbox

Fresh (2025–2026), decision-relevant `single-source` claims from [survey.md](survey.md) lacking independent replication across benchmarks:

### 1. Superlinear cost scaling of artifact-only relay swarms (`robinson2026-swarm-scaling-laws`)
- **Claim & mechanism:** On sufficiently hard optimization targets, parallel artifact-only relay swarms (`nanoclimb`, wiping context and workspace tooling between legs) become both faster *and* cheaper than serial relays (4-relay swarm edging ahead past ~$350), and zero-chat artifact-only handoffs beat direct inter-agent messaging.
- **Incumbent:** Continuous solo agents, independent Best-of-\(N\) fleets, and chat-enabled agent swarms.
- **Regime:** Single primary benchmark (Anthropic Take-Home Challenge, cheap scalar cycle-count metric), Opus 5.5, >$75k total spend.
- **Omitted baselines / confounds:** Small sample size on both key contrasts (4-relay swarm vs. serial relay \(p = 0.31\text{--}0.46\), not statistically significant; chat vs. no-chat also small-\(N\)); never compared head-to-head against a diversity-preserving evolutionary archive (`ShinkaEvolve` / MAP-Elites) that directly addresses the observed plasticity decay (17% \(\to\) 0% by leg 25) and premature convergence onto polished lower-ceiling designs.
- **Independent status:** `single-source`; two Oct–Dec 2026 arXiv neighbors cited by the authors — *Fork-and-Flush* (`arXiv:2610.07447`) and *Scaling Discovery Requires Forgetting* (`arXiv:2610.20563`) — reportedly observe similar lock-in/forgetting effects (not yet fetched in this survey).
- **Cheapest discriminating check:** Matched-budget 3-arm comparison on 2+ optimization benchmarks (kernel opt + algorithmic puzzle): `nanoclimb` best-only relay swarm vs. `ShinkaEvolve`-style novelty-weighted archive relay swarm vs. chat-enabled swarm.
- **Revisit:** 2027-06-01 (after fetching `2610.07447`, `2610.20563`, and independent `nanoclimb` replications).

### 2. Fitness-gated lemma/artifact channels for high-setup-cost problems (e.g., formal proofs / multi-file engineering)
- **Claim & mechanism:** `robinson2026-swarm-scaling-laws` explicitly notes relays fail when setup cost or time-to-first-valid-solution is huge (e.g., long Lean proofs), while `novikov2025-alphaevolve` / `lange2025-shinkaevolve` assume fast scalar fitness evaluation. Requiring every shared message to be a **verified intermediate lemma, passing unit test, or buildable module** (a *lemma-gated blackboard*) could combine workspace persistence with zero-frivolous-chat discipline.
- **Incumbent:** Persistent multi-agent chat rooms (41%–87% failure in `cemri2025-mast`) or single-best full-workspace relays.
- **Regime:** Formal theorem proving (Lean/Isabelle), large-repo software engineering, or multi-stage scientific discovery where intermediate subgoals are verifiable even before the top-level metric moves.
- **Independent status:** Unvalidated design hypothesis (void in current corpus).
- **Cheapest discriminating check:** Controlled ablation on SWE-bench / Lean miniF2F comparing (a) free-form shared board, (b) verified-lemma/test-gated shared board (posts rejected unless typechecked/passing), and (c) independent fleet at matched token budget.
- **Revisit:** 2027-06-01.

### 3. Multi-round `AggAgent` inside `PDR` / `RSA` (`lee2026-aggagent` \(\times\) `kim2026-pdr-rtv` / `venkatraman2025-rsa`)
- **Claim & mechanism:** `PDR+RTV` suffers sharp bimodal polarization when flat structured summaries are all wrong (Iter-1 Pass@16 drops 85.4% \(\to\) 81.2% on Opus SWE-Bench), while `AggAgent` beats flat summary aggregation by up to +10.3 pp at 5.7% vs. 41% cost overhead—but only runs as a single final-round aggregator. Using `AggAgent` as the *between-round* distillation/selection operator inside `PDR` or `RSA` is untested.
- **Independent status:** `untried` composition.
- **Cheapest discriminating check:** Swap `PDR`'s flat summary + RTV stage for an `AggAgent` evidence-synthesis step on 100 SWE-Bench / Terminal-Bench tasks and measure both Pass@1 and Pass@16 polarization.
- **Revisit:** 2027-06-01.

---

## Void map

**Axes:** *Communication Channel* \(\times\) *Task / Verifier Regime*.

| Communication Channel | Cheap Scalar Verifier (Kernels / Math Opt) | Noisy / Expensive Verifier (SWE / Terminal) | No Objective Verifier (Deep Research / Open QA) | High Setup / Long Time-to-First-Valid (Formal Proofs) |
| :--- | :--- | :--- | :--- | :--- |
| **None (Fleet / BoN)** | `filled` (`robinson2026`, `lange2025`: beaten by relays/evolution) | `filled` (`brown2024`: scales to \(k=250\), flaky tests) | `filled` (`brown2024`: plateaus near \(k=100\)) | `filled` (`brown2024` MiniF2F) |
| **Single-Best Stateless Relay** | `filled` (`robinson2026`: strong, but plasticity decay) | `untried` (vs. `PDR+RTV`) | `untried` | `believed-harmful` (`robinson2026`: workspace wipe loses setup) |
| **Diversity-Preserving Fitness Archive** | `filled` (`novikov2025`, `lange2025`: SOTA) | `untried` (costly eval per diff) | `untried` (needs learned/tournament fitness) | `untried` (lemma-gated archive) |
| **Structured Population Aggregation (`RSA` / `PDR` / `AggAgent`)** | `untried` (vs. `nanoclimb` / `ShinkaEvolve`) | `filled` (`kim2026`: +4–16 pp, bimodal Pass@16) | `filled` (`venkatraman2025`, `lee2026`: strong wins) | `untried` |
| **Free-Form Peer Chat / MAD** | `filled` (`robinson2026`: worse than artifact-only) | `filled` (`cemri2025`, `kim2025`: 41–87% fail, high overhead) | `filled` (`wynn2025`, `zhang2025`: 21/30 hurt vs. MV) | `untried` (expected negative without proof-checker gate) |
