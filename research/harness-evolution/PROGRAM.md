# Program Harness and Instruction Evolution

Develop and operate an evidence-backed, low-overhead methodology for evolving
agent harnesses, global/project instruction corpora, and project-organization
conventions so frontier models improve long-term engineering and research
outcomes without paying prohibitive verification taxes or accumulating prompt
bloat (2026-11-29).

The program starts from the grounded field survey in
[`surveys/agent-prompting-orchestration/survey.md`](../../surveys/agent-prompting-orchestration/survey.md#j-recursive-harness-evolution-and-its-generalization-gap)
(§J5, 2026-11-29) rather than unvalidated evaluate-and-select sketches, and
gathers operational experience going forward. Its immediate motivating target is
bringing compiled `agy` and `codex` boots well below their 24 KB / 32 KB
single-file limits (`gaps/boot-triage-and-truncation.md`) through
expected-value triage and selective, execution-context-triggered read-when
relocation.

## Scope and representative domains

Evolution spans four recurring work regimes, which serve as the program's
concrete testbeds and documentation targets (2026-11-29):

1. **Interactive web/session applications (`~/ya`-type apps):** full-stack
   TypeScript/web UI, live watchers, transport and context-injection plumbing,
   and rendered-capture visual verification.
2. **Empirical ML and systems research (`~/draft`-type research):** training
   and kernel experiments, long-horizon autoresearch loops, context folding and
   skill pruning, and GPU/spot resource discipline.
3. **External-repository contributions (`~/fusion`-type forks, e.g.
   `sherpa-onnx-fusion` tracking `k2-fsa/sherpa-onnx`):** foreign maintainer
   conventions, diff-scoped formatting, upstream mergeability, and additive
   read discovery without imposing local layouts.
4. **Agent instructions and project organization (`~/agents`):** compiled boot
   budgets, triggered topic routing, skills, program/glossary/topic layouts,
   and cross-model/cross-harness supplements.

## Evolution ambition beyond incremental refactoring

The scope explicitly permits model judgment to guide the adoption of
**neglected field-expert practices** aimed at long-term-success improvement,
not merely incremental efficiency refactoring or reactive bug patching
(2026-11-29). Representative examples include static source-code analysis
(e.g., verifying whether functional or module dependency graphs are
lower-triangular / acyclic, detecting layering and seam violations), domain
architectural invariants, and reusable verification tooling. Workflows that
produce **usable global documentation** (`topics/`, `surveys/`, field guides)
and **deterministic improvement ratchets** (structural checks, replay gates,
boot-size budgets, non-regression buffers) are first-class outputs.

## Core challenge: expensive-to-verify domains

Instruction revision, ML training/research, and UI design/verification share a
structural bottleneck: live downstream evaluation is slow, noisy, and consumes
75–94% of naive self-improvement cost (`rsi-tax`). The program therefore
separates cheap inner-loop screening from selective empirical confirmation:

- **Archived-trace replay and subsequent-use gating** (`transharness`,
  `rsi-tax`, `autoresearch-harness`, `retro-adaptation`) over live candidate
  re-execution.
- **Evaluation-free Explore-then-Integrate with deterministic structural/smoke
  ratchets** (`elite`) when adopting structural practices or revising
  expensive-to-verify harnesses.
- **Root-cause-grouped Self-Improvement Memory** (`sim`, realized through
  `.evidence.md` ledgers with pre-registered predicted vs observed outcomes)
  so inherited rules can be revised or retired cleanly across model and domain
  shifts.
- **Claim-indexed auditing** (`auditing-rsi` C1–C5) to keep product edits,
  repeatability, and improver-process claims distinct.

## Boundaries and sibling programs

- [`research/agent-learning`](../agent-learning/PROGRAM.md) owns episodic
  memory, session retrieval, and monthly monitoring of external agent-learning
  products.
- [`research/differential-instruction-diagnosis`](../differential-instruction-diagnosis/PROGRAM.md)
  owns cross-model divergence attribution on identical tasks under a shared
  corpus.
- This program owns the operational harness/instruction evolution loop, boot
  triage and triggered-read relocation, adoption of field-expert practices as
  durable docs and ratchets, and empirical rollout-review methodology. It does
  not authorize unbudgeted large benchmark sweeps or silent rewrites of
  project-local rules.

See [`methodology.md`](methodology.md) for the current rollout-review + stats
method and the 24 KB / 32 KB boot-triage plan, and [`GLOSSARY.md`](GLOSSARY.md)
for program terms.
