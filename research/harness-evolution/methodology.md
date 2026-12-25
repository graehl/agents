# Harness and Instruction Evolution Methodology & Boot Triage Plan

Grounded on the 2026-11-29 field survey update in
[`surveys/agent-prompting-orchestration/survey.md`](../../surveys/agent-prompting-orchestration/survey.md#j-recursive-harness-evolution-and-its-generalization-gap)
(§J5). This document defines the starting methodology for
`research/harness-evolution/` — chosen to be **immediately usable and
likely-to-improve** without the prohibitive verification cost of earlier
hypothetical sketches — and applies it directly to the 24 KB / 32 KB boot
segmentation problem (`gaps/boot-triage-and-truncation.md`).

## 1. Why the Oct–Nov 2026 methodology supersedes earlier sketches

Prior sketches in [`topics/instruction-ablation.md`](../../topics/instruction-ablation.md)
and [`topics/instruction-ablation.sketches.md`](../../topics/instruction-ablation.sketches.md)
assumed an **evaluate-and-select** outer loop (running 300–500 paired
SWE-bench Verified rollouts per candidate or co-evolving a simulated user
against a sealed benchmark). The Oct–Nov 2026 literature shows why that design
is the wrong starting point:

| Failure mode in older sketches | Grounded 2026 finding | Replacement mechanism |
|---|---|---|
| Live candidate re-execution inside the inner loop | Candidate verification is **74.8–93.6% of RSI Tax**; Meta-Harness/EvoSkill/RRSI burn **109–393% RSI Tax** while a 2,048-token bounded note (**SRN**, <0.4% tax) matches or beats them (`zhang2026rsitax`). | **Archived-trace replay gating** (`xia2026transharness`) + **evaluation-free Explore-then-Integrate** (`ren2026elite`). |
| Incident-driven rule accretion / unconditional promotion | `/retro` generates prior-driven lint bloat; 4/7 informative adaptations had zero effect and incomplete rules *added* work on 4/5 unrelated control tasks (`treude2026retro`). Always-on skill promotion loses to **usage-based deletion** (`tam2026autoresearchharness`). | **Bounded boot budget** + **subsequent-use pruning** + **control-task overhead checks**. |
| Rigid prescriptive checklists in always-on boot | On strong baselines ($p_0 \uparrow$), $\Delta = (1-p_0)r - p_0 q$ shrinks allowable regressions sharply. Removing learned triggers costs −3.8 pp; replacing *diagnostic reassessment* with rigid prescribed fixes costs **−10.9 pp** (`xia2026transharness`). | **Execution-context-triggered read-when relocation** + **evidence-grounded reassessment phrasing**. |
| Unrecorded rationale across model/domain shifts | Harness-only continuation misattributes inherited gates and regresses; keeping **SIM** (root-cause-grouped rationale + predicted vs observed outcomes) wins 9/10 paired continuations (+2.36 pp, $p=0.003$) (`yu2026sim`). | **SIM-structured `.evidence.md` entries** with pre-registered predictions and explicit retirement conditions. |
| Conflating product edits with improver-process claims | 73% of RSI studies run once; only 4/26 improver claimants run same-start swap tests; coupled LLM judges inflate held-out scores (`chen2026auditingrsi`). | **Claim-indexed auditing (C1–C5)**: treat routine edits as C1 product hypotheses; require same-start swap tests for C4 process claims. |

## 2. Starting evolution loop (stats + agent rollout review + ratchets)

We combine three lightweight loops matched to verification cost:

### Loop A — Passive rollout telemetry + archived-trace replay (cheap stats)

Before running any live ablation, mine existing local session logs (`~/ya`,
`~/draft`, `~/fusion`, `~/agents`, extending `tool-surprises` /
`intervention-needles`) to compute per-rule / per-route telemetry:

1. **Subsequent-use rate ($1 - r_{\mathrm{no\text{-}use}}$):** How often was a
   boot rule, `Activity routes` target, or skill actually read/invoked across
   the last $N$ sessions? Any non-safety item with 0 uses across a rolling
   window is a **Tier-2 prune/demote candidate** (`tam2026autoresearchharness`,
   `zhang2026rsitax`).
2. **Replay selectivity ($G(\mathbf{n}) = \mathbb{I}[n_\pm/N < 0.9]\mathbb{I}[n_- \ge n_+]$):**
   When proposing a new triggered rule from a contrastive rollout pair
   $(\tau^+, \tau^-)$ (e.g., a session that succeeded vs one that wasted
   turns or required user correction), replay its trigger predicate over
   archived session histories. Reject triggers that fire on $\ge 90\%$ of
   sessions (always-on bloat) or fire more often on clean successes than on
   interventions/failures (`xia2026transharness`).
3. **Three-step transfer check** (from `treude2026retro`): for any retained
   change, track *(a) problem encountered*, *(b) rule/topic consulted*, and
   *(c) targeted behavior changed* — plus overhead on unrelated control
   sessions.

### Loop B — Evaluation-free Explore-then-Integrate for expensive-to-verify work

For **instruction architecture, ML research harnesses (`~/draft`), UI
conventions (`~/ya`), and neglected field-expert practices** (where live
downstream scoring is too costly or noisy for inner-loop search):

1. **Propose $K$ focused hypotheses** ($K=3\text{–}5$ in practice) from the
   same parent state, each naming: capability objective, concrete limitation
   (or neglected field-expert practice), mechanism, and deterministic
   completion criteria (`ren2026elite`).
2. **Implement independently** in isolated branches/patches against the same
   parent; filter with a **deterministic structural/operational gate**
   $G_{\mathrm{exp}}$ (e.g., `build-boot --check`, `related-work audit`,
   `verify.toml`, static dependency-graph checks, link/schema checks).
3. **Compatibility-aware mechanism integration**: inspect valid alternatives
   along *complementary / redundant / conflicting / overly complex /
   incomplete*, reimplement the compatible subset cleanly, and pass a stricter
   smoke gate $G_{\mathrm{acc}}$.
4. **Land as durable docs + deterministic ratchet**: every adopted practice
   either enters a triggered `topics/` guide or becomes an executable check
   (`Growing Harness` principle: move recurring control out of prompt context
   into low-cost code).

### Loop C — SIM-structured memory & selective C1 confirmation

Record every non-trivial harness/instruction change in a root-cause-grouped
memory entry (extending `.evidence.md`):
- **Root-cause hypothesis / practice adopted** ($c_i$)
- **Modification + rationale** ($a_{ij}$)
- **Pre-registered predicted effect + control-task risk** ($o_{ij}^{\mathrm{pred}}$)
- **Observed outcome + model/harness/domain provenance** ($o_{ij}^{\mathrm{obs}}, p_{ij}$)

Reserve live paired rollouts (C1) for high-leverage or contested decisions
(e.g., verifying that a <24 KB single-file boot does not regress trigger
compliance on Neon, Opus, and Astra), never as an inner-loop search grader.

## 3. Concrete example: neglected field-expert practices as ratchets

To keep evolution from collapsing into micro-refactoring, Loop B explicitly
targets structural practices that frontier models rarely enforce unprompted:

- **Source-code architecture / dependency-DAG analysis (`~/ya`, `~/agents`,
  `~/fusion`):** static import/call-graph checks verifying whether module or
  functional dependencies are **lower-triangular (acyclic)**, flagging
  cross-layer cycles and god-modules as a deterministic ratchet rather than a
  vague prose rule.
- **ML experiment hygiene (`~/draft`):** context-folded individually
  addressable run digests (`tam2026autoresearchharness`) + hardware
  FLOPs/bandwidth roofline checks before launching long training runs.
- **UI verification (`~/ya`):** deterministic layout/contrast/overflow DOM
  assertions complementing rendered viewport captures so common regressions
  are caught without human visual review.
- **External-repo discipline (`~/fusion`):** diff-only formatting and
  upstream-delta minimization checks gated before commit/PR.

## 4. Boot triage plan for the 24 KB / 32 KB limit (`agy` / `codex`)

### Current measured footprint (2026-11-29)

- `AGENTS.global.md`: **57,916 B** (1,069 lines across 60 H1/H2 sections)
- `AGENTS.user.md`: **7,605 B** (150 lines)
- Compiled `AGENTS.boot.agy.md` (+ `.part-2`, `.part-3`): **69,337 B**
  (3 segments under `agy`'s 24,000 B per-file cap)
- Compiled `AGENTS.boot.codex.md` (+ `.part-2..4`): **79,915 B**
  (4 segments under 24,000 B; Codex native single-file cap is 32 KiB)
  - Correction 2026-12-25: that cap bounds project files, not the global boot,
    which is one file again since `66c42945`.

### Expected-value triage & relocation targets

Target: drive compiled `AGENTS.boot.agy.md` and `AGENTS.boot.codex.md` **below
22 KB single-file** (eliminating segmentation entirely) while keeping
compaction-protected reliability high.

| Tier | Target budget | What stays / moves | Expected savings |
|---|---|---|---|
| **Tier 0: Unconditional core** (stays in boot) | **≤18–20 KB total** (global + user + slim harness) | Catastrophe-prevention invariants (discard ban, untracked authored files, big-effect gate + no-attrib, never reach `/`, outbound identity, edit-mechanism discipline); core shared-workdir peer check (`agentctl`); proactive local commits + `Contributing-model:`; project-entry reads; compact `AGENTS.user.md` core (authority over code, disposition/register, active projects); **compact 2-level category router** (~1.5–2 KB). | — |
| **Tier 1: Triggered read-when relocation** (move to domain routers / topic docs, keep 1-line trigger) | ~35–40 KB relocated | (1) Collapse `## Activity routes` (**8,531 B**, 60+ flat routes) into 6–7 domain-router pointers (`RESEARCH.md`, `RUNS.md`, `WRITING.md`, `CODE.md`, `UI.md`, `OPS.md`, `GLOSSARY.agents.md`) → saves ~6.5 KB immediately. (2) Deduplicate boot prose that repeats `Activity routes` (`UI design/optical`, `Perf`, `Language tooling`, `Plan grilling`, `Explanation style`, `PDF reading`, `Future-run entries`, `Standalone bug-report intake`, `Schema-announced workflows`, `Multiple-use helper tools`) → saves ~4.5 KB. (3) Relocate conditional procedures to their owning topics with 1-line triggers: `First-run maintainer document discovery`, `Project topics` / `PROGRAM.md` rules, `Commit messages` / `Amends` / `Topic trailers`, `Retained prototypes`, `Backward compatibility`, `Vendoring`, `Feature validation`, `Automatic review of kept code`, `Adjacent gaps`, `Agreement & disagreement quality`, `Speech-recognition noise`, `Unversioned model names`, `Command output`, `Delegation`, `Optional supplements` prose, `Authority & instruction files` details → saves ~24–28 KB. | **~35–39 KB** |
| **Tier 2: Usage-pruned / model-scoped** | ~5–8 KB cut or scoped | (1) Remove/demote rules with zero observed trigger rate over recent session logs or that Neon/Opus/Astra already follow by default (per `tam2026autoresearchharness` deletion > promotion). (2) Keep model-specific workarounds strictly in `AGENTS.<model>.md` (loaded only for that model; `codex` currently inlines `anthropic`, `sol`, `astra`, `neon` supplements simultaneously). (3) Rephrase surviving rules as *diagnostic reassessment* rather than rigid checklists (`xia2026transharness` +10.9 pp ablation). | **~5–8 KB** |

### First concrete execution slices (ordered by EV / cost)

1. **Slice 1 (Zero-risk structural telemetry):** Run a read-only pass over
   recent local session transcripts to measure actual read/trigger rates of
   every `Activity routes` target and boot section (gives real subsequent-use
   stats before cutting anything).
2. **Slice 2 (Deduplication + 2-level router):** Replace the 8.5 KB flat
   `## Activity routes` + duplicated prose stubs with a ~2 KB domain-router
   index, and stop inlining irrelevant foreign-model supplements in
   `AGENTS.boot.codex.md` (immediately cuts ~15–20 KB with zero policy loss).
3. **Slice 3 (Conditional procedure relocation):** Relocate the ~20 KB of
   rarely-triggered procedural prose into their owning `topics/` docs behind
   crisp 1-line execution-context triggers, recording each move in
   `topics/agent-instructions.evidence.md` with SIM-style predicted trigger
   behavior.
4. **Slice 4 (C1 trigger-compliance verification):** Run a small paired
   trigger-firing check on Neon, Opus, and Astra verifying that relocated
   Tier-1 topics are actually read when their trigger arises (both fresh and
   post-compaction), closing `gaps/boot-triage-and-truncation.md`.
