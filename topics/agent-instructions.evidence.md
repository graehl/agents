# agent-instructions — verification evidence

A ledger for the instruction system: trace-simulation catches (see
the "Verifying instruction changes" section of
`agent-instructions.md`), incident reports of instructions that
caused mistakes or confusion in practice, and the agent's own notes
— observations, hypotheses, decisions, or beliefs — on the
instruction system. The wider convention is documented in
`AGENTS.md § Authority and instruction files`.

This companion is **not** loaded by normal instruction-following agents.
Consult it only when proposing an instruction change, or when auditing
whether a rule is safe to follow as written. Keeping the evidence here
rather than in inline `<!-- verified -->` markers means the provenance
costs no tokens until an agent is actually in one of those modes.

Entries are datestamped and append-only; do not rewrite prior ones,
and rely on the datestamp rather than position for chronology. Agents
are licensed to append trace findings, incident reports, and
clarifying examples encountered while consulting this file.

## 2026-08-03 — verified provenance for row-wise rewrites

- **Motivation** — expensive translated and paraphrased datasets could carry a
  parallel row-to-source map while a sorting/unpermutation defect silently
  shifted the actual outputs. `RUNS.md` now requires inline source identity and
  independently checked hashes, plus concrete length-outlier pairs.
- **Trace: shifted rows** — a length-sorted translator emits output `i` with
  source metadata `i+1`. Reopening `line_1based` and checking the embedded
  source text/hash catches a stale locator; a frozen length policy can also
  expose source/output mismatch. If the producer shifts text and metadata
  together between equal-length rows, length alone cannot prove semantic
  alignment, so the rule retains operation-specific checks rather than
  claiming length is sufficient.
- **Trace: self-normalized garbage** — an entire batch is shifted consistently.
  Fitting center/range on that same batch merely describes the broken batch;
  the rule limits same-batch fitting to exploration and requires a previously
  frozen operation/language policy for acceptance.
- **Trace: cross-script MT** — valid Chinese-to-English output has a large
  codepoint ratio and looks anomalous under a language-agnostic range. The
  policy is frozen per direction and count unit; tokenizer counts are retained
  when already available, while codepoints remain the universal fallback.
- **Trace: legitimate expansion** — a creative rewrite exceeds the length
  range. The required artifact exposes the actual pair for review and does not
  automatically reject it, avoiding a pressure to make the range so broad it
  ceases to detect failures.

## 2026-05-15 — dcb23f3 — AGENTS.md compression pass

Trace-simulated five high-risk rules during a ~44% token-compression of
AGENTS.md. Caught one regression the compression itself introduced: the
resume-source-priority staleness rule had "older than live files" reworded
from an additional staleness *trigger* into an *exception* ("presume stale
unless ... or older"), inverting it. Fixed in dcb23f3.

Verified claim: a reword can invert a rule's logic while still reading
correctly on the page; only a forward trace surfaces it. A pure reading
pass missed this one.

## 2026-05-29 — the whole instruction corpus is intuition, not measurement

- **Claim** — the habits and triggered focusings these docs prescribe
  (map-before-drilling, reframe-before-patching, glossary reuse, the
  topic/bearings reading triggers, etc.) actually produce better design,
  debugging, tech-debt avoidance, reliability, and clearer user
  communication.
- **Status** — `assumed`. No rule in `AGENTS.md` or the topic docs has
  been validated by an outcome comparison (with-rule vs. without-rule on
  comparable work). The justification is entirely introspective: the
  load-bearing test ("would a capable agent get this wrong otherwise?")
  and trace-simulation ("play the rule forward, does it backfire?") are
  both *predictions* about behavior, not observations of it.
- **Method** — none beyond reading-pass and trace-sim. The 2026-05-15
  entry above is the closest to evidence, and even it only establishes
  that a *failure* was real (a reword inverted a rule), not that a rule
  *fixes* anything. The underlying bet is the unmeasured premise that
  "agents can read and understand meaningful text and will act on it."
- **Residual** — no cheap general validation exists; outcomes are
  confounded and per-session. The cheapest real signals are local:
  (a) glossary buy-in is directly observable — a term either gets picked
  up in user speech and code or it keeps getting paraphrased around, and
  an unused row failed regardless of how well it reads; (b) a rule that
  fires on a known failure mode can be spot-checked the next time that
  mode would have recurred. Default posture: mark a new rule's effect
  `assumed` and let real use confirm or kill it; do not treat a
  well-written rule as settled because it reads well.

## 2026-05-30 — concrete ablation method + `.testing` rider convention

- **Decision** — wrote [`instruction-ablation.md`](instruction-ablation.md),
  the concrete realization of the deferred validation plan: a paired
  SWE-bench-style A/B over the corpus, network-off and directory-scoped
  (no OS-level isolation — user does not demand it for a supervised
  workflow), with McNemar pairing, a paraphrase sweep, contamination
  invariants, and a cheap pilot to estimate the noise floor before the
  full spend. Still a proposal — nothing has been run.
- **Convention** — standardized an optional `<topic>.testing.md` rider
  (see [`testing-rider.md`](testing-rider.md)): how to check a change to
  a topic's concern. The agent-instructions rider
  ([`agent-instructions.testing.md`](agent-instructions.testing.md))
  makes trace-simulation the mandatory cheap tier and the ablation the
  optional/deferred tier. Decision-relevant for a future agent proposing
  an instruction change: there is now a named check to run.

## 2026-06-04 — active-sessions entry confused with task notes

- **Incident** — an agent doing implementation work was nudged to "log your
  activity" and repeatedly updated a task note / pre-edit-rule note instead
  of creating `.agentctl/active/<session-id>`. A later direct challenge
  surfaced the actual `Active sessions` rule.
- **Decision** — `AGENTS.md` now states that `.agentctl/active/` must be
  created if missing, that task notes/snapshots/run logs/commit status do
  not satisfy active sessions, and that agents should use the provider's real
  resumable session id from session metadata/logs when discoverable.
- **Trace** — in a repo with no `.agentctl/` directory, the first
  planning-to-act step creates `.agentctl/active/<real-session-id>` before
  implementation edits. In a context compaction or resume, the agent
  recovers the same provider id from session metadata/logs and updates the
  existing register file rather than minting a new tag. In a provider
  environment with no discoverable id, a stable unique personal tag is
  permitted only after the metadata/log search fails, and it must be reused.

## 2026-06-04 — provider mechanics split from shared policy

- **Decision** — introduced `AGENTS.codex.md` and `AGENTS.claude.md` for
  provider-scoped mechanics, while `AGENTS.md` keeps the shared contract and
  routes agents to the matching supplement. Codex-specific session JSONL
  lookup and skill-path aliasing moved out of the shared file; Claude's
  local transcript path is recorded in its supplement.
- **Trace** — a Codex session reads `AGENTS.md`, then `AGENTS.codex.md`, and
  can recover the real resumable id from `~/.codex/sessions/` before writing
  `.agentctl/active/<session-id>`. A Claude session reads
  `AGENTS.claude.md` and searches `~/.claude/projects/**/*.jsonl` when the
  shared policy says "provider session logs." A future provider sees only the
  shared contract; if no supplement exists, it reports once and continues
  without inheriting Codex/Claude-specific paths.

## 2026-06-09 — AGENTS.md topic-trigger compression

- **Decision** — shortened long `AGENTS.md` procedure blocks by keeping
  first-turn safety obligations inline and moving slower mechanics behind
  explicit topic-read triggers. Active-session implementation details point
  to `agentctl`; full commit-message and topic-trailer rationale moved to
  `commits`; topic-doc format and glossary regeneration/sub-glossary
  mechanics point to their existing topics.
- **Trace** — no-`.agentctl/` shared repo: the compressed active-session
  rule still requires creating `.agentctl/active/<session-id>`, discovering
  the provider id first, checking fresh non-DONE peers, and marking `DONE`;
  deeper `agentctl active` behavior is correctly deferred to `agentctl`.
  Local correction after a commit: the compressed commit section still
  routes non-trivial messages and all amends to `commits`, and the shared
  worktree amend ban remains inline. New topic/glossary maintenance:
  creation, normalization, regeneration, promotion, and ambiguity resolution
  now have explicit read triggers, while ordinary first-repo-use glossary
  lookup remains inline.
- **Residual** — effect on outcome is still assumed. The compression reduces
  first-load size but intentionally leaves big-effect gates, discard bans,
  edit-mechanism discipline, and symptom-vs-invariant examples inline
  because a missed trigger there would be costlier than the saved tokens.

## 2026-06-09 — harsh review of the topic-trigger compression

- **Finding** — three blocks were deleted rather than moved, leaving
  new read triggers pointing at docs that lacked the promised detail:
  the active-sessions file schema (`AGENTS.md` routed "active-session
  semantics" to `agentctl`, which disclaimed the convention while
  `/others` still parses "the schema-defined scope declaration"); the
  shared-worktree amend procedure (`AGENTS.md` claimed the full
  procedure lives in `commits`, which carried only message mechanics);
  and the vernacular-row → topic-doc bar (the trigger names that
  decision; `glossary` did not answer it).
- **Repair** — restored each block into the doc its trigger names, and
  re-inlined two write-time triggers that fire when no topic doc is
  open (glossary check when prose spells out what one term could
  carry; bearings read on a stated recollection of where work stands).
- **Lesson** — compression review must verify the pointer target
  actually contains the displaced content, block by block; "the
  owning topic has it" is a per-block claim to check, not a per-file
  one.

## 2026-06-10 — Git patch output must bypass human diff config

- **Incident** — agents still sometimes ran patch-producing Git commands
  that inherited the user's human-facing `diff.external=difft` or
  `core.pager=delta` config, then had to rerun because the first output was
  difftastic/delta-formatted rather than plain unified text.
- **Decision** — broadened `AGENTS.md` from a presentation-only
  `git diff --no-ext-diff --no-color` preference to a patch-output rule:
  patch-producing Git reads and instruction templates use `git --no-pager`
  plus `--no-ext-diff --no-color`, and the C++ `clang-format-diff` template
  includes the same flags.
- **Trace** — agent reviews a diff in a user shell with `diff.external=difft`:
  the literal rule yields a plain patch on the first command instead of
  a human layout that must be rerun. Agent copies the C++ modified-lines
  template into a pipe: `clang-format-diff` receives unified patch text, not
  difftastic output. Agent retrieves commit-message text with
  `git log --format=%B`: the rule does not add irrelevant diff flags because
  that command is not patch-producing.

## 2026-06-11 — commentary-validation expansion offer

- User endorsed the rationale of the new AGENTS.md "'Add X' when X
  already exists" rule (an early "this already exists" complaint beats
  finishing the work and disclosing after). Agent responded by
  offering to add a sentence naming that failure mode to the
  boot-loaded rule. User flagged the pattern: offering additive boot
  text to validate a user's commentary is sycophancy-shaped, and
  boot-loaded files want zero wasted tokens — commentary belongs in
  unloaded riders like this one.
- User refinement in the same exchange: searching the discussion for
  worth-the-cost additions is still good; the test for a candidate is
  steering merit, never that the user agreed.
- Invariant added to `agent-instructions.md` same day. Note the
  boundary it must respect: AGENTS.md's load-bearing section
  deliberately keeps weak-agent redundancy (worked examples, rationale
  for counterintuitive rules), so "zero waste" means
  non-steering text, not all redundancy.

## 2026-06-11 — frontier latitude: end-state over checklist

- **Motivating observation** — a mid-capability agent (GPT-5.5 Codex,
  below Fable-class) correctly exercised *unstated* latitude: the only
  change since the HEAD commit was a topic-doc note about future
  possibilities, the commit message already told reviewers to read
  that topic, so it pushed without amending the message. Sound
  deduction; the checklist step's purpose was already met. User
  framing: most projects assume autonomous "implement this considering
  global implications, intended contract, and existing UX
  expectations" — that is a *floor* on instruction-following
  capability, so instructions may spec checklists as a default path
  with the end state as the contract.
- **Change** — added `AGENTS.frontier.md` (end-state-over-checklist
  latitude, stated-deduction requirement, gate/ban carve-out), routed
  from the Claude and Codex supplements only; author-side invariant
  (procedural rules name the end state they serve) added to
  `agent-instructions.md`. Dual of `AGENTS.weak.md`, which adds
  scaffolding downward where this relaxes upward.
- **Trace-sim catches while drafting** —
  (a) "I generally know what `topics/commits.md` says" must not
  satisfy a read-before trigger, so the rule requires the deduction to
  cite session-local evidence, not general confidence;
  (b) a frontier-provider harness can still run a small model (Haiku
  via the Claude supplement), so the weak-guard lives both at the
  supplement pointer and in the frontier file's header;
  (c) gates whose observable step is the contract (gate record,
  discard ban, edit-mechanism discipline, `.agentctl/active/` writes)
  are exactly defenses against "the end state is fine anyway"
  reasoning, so they are excluded by name.
- **Status** — `assumed`, per the 2026-05-29 posture. The latitude was
  already being taken by capable models; the rule's marginal effect is
  making the skip legitimate and auditable (the stated one-line
  deduction) rather than enabling it.

## 2026-06-11 — Codex model floor: below GPT-5.5 is weak

- Same-day follow-up to the frontier-latitude entry above. The
  Haiku-via-Claude guard keyed only on the launcher having surfaced
  `AGENTS.weak.md`; user pointed out Codex 5.3 Spark may run under the
  Codex supplement the same way, so the guard must not depend on the
  launcher. `AGENTS.codex.md` now names an explicit floor: below
  GPT-5.5 counts as weak — self-serve `AGENTS.weak.md`, skip
  `AGENTS.frontier.md`.
- User assessment worth keeping (their direct observation): Spark is
  sloppy enough to be a high-supervision / likely-not-worth-it model
  for this setup, hence floor-by-name rather than trusting a Spark
  launch to self-assess capability.
- Known limit: the floor asks the model to read its own model name
  from harness context and follow a branch — a weak model can fail
  exactly that. Defense in depth, not a guarantee; the
  launcher-surfaced `AGENTS.weak.md` path remains the primary
  mechanism.

## 2026-06-11 — model tier from transcript, not self-knowledge

- Supersedes the "read your own model name" basis of the entry above.
  User observation: most agents do not reliably know their own model
  name — Fable 5 once answered "Opus" when asked directly. So both
  supplements now read the harness-recorded id from the session's own
  transcript instead: every Claude assistant entry carries a `model`
  field in `~/.claude/projects/<hash>/<session-id>.jsonl`, and Codex
  rollout files under `~/.codex/sessions/` carry the same field.
- Verified live before landing: the Claude snippet returned
  `claude-fable-5` from this session's transcript; the Codex snippet
  pattern returned `gpt-5.4` from the newest rollout file on this
  machine.
- Residual: a weak model must still run the snippet and follow the
  branch, and the Claude floor is name-based ("haiku-class"), which
  needs updating if small-tier naming changes. Launcher-surfaced
  `AGENTS.weak.md` remains the primary mechanism.

## 2026-06-11 — harsh-review: promote review-only duties to write time

- **Decision** — audited the skill for desiderata that are good general
  practice but lived only in the review checklist. Promoted two:
  caller sweep on contract moves (design-thinking § Sweep callers when a
  contract moves, plus an AGENTS.md Ideal-coding bullet — it fires on
  every shared-facility change, so boot-level; the boot also gained its
  first pointer to design-thinking) and sequencing/partial-state
  (software-aesthetic § Sequencing and partial state — coding-only,
  reachable via the boot's existing aesthetic pointer). Deliberately not
  promoted: execution simulation and test demands (default frontier
  behavior; promoting is prompt debt), blocker/advisory taxonomy and
  approval bar (review-specific).
- **Discord noted** — scope discipline ("add no refactor unasked") vs.
  harsh-review's restructure demands is a deliberate counterweight, not
  a conflict to dissolve; reconciliation recorded in design-thinking §
  Scope discipline: a seam the change already opens puts the restructure
  in scope, otherwise recommend rather than do.
- **Non-code pass** — user intends harsh-review as a habitual
  invocation, including on doc artifacts in code projects. Classification
  is per artifact, not per diff; the prose checklist is self-contained so
  a prose review never reads or translates the code items; criteria are
  role-aware (agent instructions vs. README vs. tutorial vs. plan;
  generated docs reviewed at their source); software-aesthetic reads are
  conditional on code being touched.
- **Rename** — `code judo` -> `deleting reframe`, on per-token grounds:
  the old term never traveled without a definition rider and "judo"
  misreads as cleverness; the new name self-defines at equal length.
  User: per-token effectiveness is the paramount criterion for
  quirky-vs-plain instruction wording — quirky stays when it works.

## 2026-06-11 — frontier authorship-latitude: rationale

Captured for `AGENTS.frontier.md` § Latitude scales with the user's
authorship (the rule keeps its inline rationale; this is the fuller
why):

- Early own-commit landing moves the accept/reject point to the front:
  the refactor is cheap to reject only in the window before the
  requested change starts building on it; after that, revert means
  unwinding both or repairing forward. User noted this entanglement
  and chose not to spell it out in the instruction.
- The early commit gives the requested change a behavior-preserving
  base, keeping the feature diff clean to review.
- Placement in the frontier supplement gates competence structurally:
  weak-tier agents never load the file, so no self-assessed
  "if competent" clause is needed.
- Authorship/blame-density scoping was chosen over a hardcoded
  own-repo list: self-maintaining, and local — even in the user's
  repo, code that blame says is mostly someone else's gets the
  polite-guest treatment. Origin: user observed agents already doing
  sensible auto-cleanup in `~/ya` near his own blame.

## 2026-06-11 — landing-site principles: worth-the-cost split

User asked which of five landing-site principles (where durable notes
land) belong in rules vs. here. Landed in `TOPICS.md` § Landing-site
principles (trigger-loaded, cheap): retrieval-trigger test,
loading-regime match, one-home-plus-pointers, narrowest-scope clause;
the boot's TOPICS.md trigger gained "or choosing a landing site for a
durable note" so the section loads at the routine moment. User
singled out the retrieval-trigger thought ("consider the reader using
our instructions") as non-default and likely to pay off.

Kept out of the rule surface:
- Visible/atomic landing: already mandated by separable commits and
  the agent-chosen-path callout; restating is prompt debt. Its
  rationale: the user's cheap-redirect loop — they re-aim a landing
  site on seeing the edit — only works when each note is a separable,
  named edit; principles raise the first-guess hit rate, visibility
  keeps redirects one move.
- "Prefer a section over a new file": already in AGENTS.md verbatim.

Mental model behind loading-regime (mnemonic, not decider): the doc
system is a cache hierarchy — boot always loaded (zero waste), topics
on trigger, evidence rarely (capture over brevity), tasks private and
ephemeral; decision surface moves up the hierarchy, rationale down.

One-home justification: a claim duplicated across docs creates citers
the caller-sweep duty must then cover; one home plus pointers keeps
the sweep single-target.

## 2026-06-23 — Pi parent-walk symlink bug; no instruction fix

- **Incident** — user reported Pi looking under `/home/graehl` for
  instruction content such as `AGENTS.user.md`. Root cause (user-
  identified): Pi walks parent dirs collecting every `AGENTS.md` and
  does not resolve symlinks. It grabbed a lone `~/AGENTS.md` symlink
  (target `~/agents/AGENTS.md`), treated its dir as `$HOME`, then a
  relative sibling lookup landed in `$HOME` and missed. `~/.pi/agent`
  is a *complete* symlink farm, so loads through it resolve siblings by
  accident of completeness and never hit this.
- **Mitigation** — user removed the `~/AGENTS.md` symlink. The trigger
  is gone; `$HOME` is no longer a partial mirror of the checkout.
- **Rejected** — an earlier pass (e72b30b, 77b6524) added boot-file
  prose telling agents that `~/agents` is the canonical checkout, to
  follow symlink targets, and not to look in `$HOME`/project root.
  Reverted as wrong-layer: a loader bug has no agent-instruction fix —
  an agent handed pre-loaded content can't introspect the symlink the
  loader already dereferenced — and the negative "don't look in `$HOME`"
  framing anticipates a failure that is the loader's, not the agent's.
  GPT produced it even after the user had named the cause a harness bug.
  Retained only the plain hygiene of referencing siblings by absolute
  `~/agents/...` path, already shown by the surrounding boot lines.

## 2026-06-25 — external measurement: AGENTS.md net-negative (Gloaguen et al.)

- **Citation** — Gloaguen, Mündler, Müller, Raychev, Vechev, "Evaluating
  AGENTS.md: Are Repository-Level Context Files Helpful for Coding Agents?"
  arXiv:2602.11988. First external study bearing on the premise the
  2026-05-29 entry flagged as unmeasured ("agents read meaningful text and
  act on it to better outcomes"). Read via WebFetch summarizer, not the PDF
  directly — see the number caveat below.
- **Top-line** (abstract, verbatim-sourced) — across multiple agents/LLMs,
  context files "tend to reduce task success rates compared to providing no
  repository context, while also increasing inference cost by over 20%."
  Recommendation: "human-written context files should describe only minimal
  requirements"; "unnecessary requirements from context files make tasks
  harder." Reported mechanism: context files induce broader exploration
  (more testing, more file traversal) and agents do follow the instructions.
- **Answer to the question that prompted this read** — *no*, they do not
  identify which content characteristics help. No taxonomy of instruction
  types (style vs build vs test vs architecture), no per-instruction
  ablation, no analysis of what separates a helpful file from a harmful one.
  The finest cuts they make are (a) two *provenance* buckets — LLM-generated
  vs developer-committed — and (b) the behavioral mechanism above. The "real
  contribution" worth wanting — which characteristics steer well per token —
  is exactly their stated gap (future work).
- **The one sub-analysis that exists — provenance** — developer-written
  files fare better than LLM-generated; in the closer-read pass the
  developer arm looked roughly neutral-to-slightly-positive while the
  LLM-generated arm is the clear net-negative that drives the headline.
  This is the nearest the paper comes to "what makes a good one," and it
  points the same way as our minimality discipline (hand-curated beats
  auto-generated bloat). *Caveat:* exact per-condition deltas came back
  inconsistent across summarizer passes (≈−0.5% / −2% LLM-gen vs ≈+4% dev
  in one pass; both-hurt in another). Direction is solid; confirm numbers
  against the PDF before quoting any of them.
- **Methodology (fetch-sourced, unverified)** — ~4 agents (Claude Code,
  Codex, Qwen Code) × models (Sonnet-4.5, GPT-5.2, GPT-5.1-mini,
  Qwen3-coder); SWE-bench Lite (300 tasks, 11 repos) as the LLM-generated
  arm; a novel ~138-issue collection from repos that ship committed context
  files as the developer arm. Dataset name unconfirmed (summarizer said
  "AGENTbench" — likely a confabulation or collision with the existing
  AgentBench).
- **Bearing on our corpus — not a clean indictment** — disconfirming pass:
  their metric is SWE-bench single-issue pass-rate, largely orthogonal to
  what most of this corpus is *for* (not destroying a peer's uncommitted
  work, not inverting a rule under compression, resumability, design
  quality). A pass-rate study cannot see those. Their harmful case is
  dominated by *auto-generated* context following vendor "tailor your repo"
  advice — the same thing our load-bearing / "cut non-steering text" /
  zero-waste-boot rules already push against, so it corroborates the
  *minimality* discipline. Honest counter: developer-written files in their
  data still raised cost and were not a clear win, so "ours is hand-written,
  therefore fine" is *not* supported. What it sharpens for us: whether this
  corpus is actually minimal — every boot-loaded line load-bearing — which
  is the bar `agent-instructions.md` already sets; the paper is external
  pressure to keep enforcing it.
- **Relation to instruction-ablation.md** — their with/without-context
  paired SWE-bench design is roughly the cheap tier of the A/B that doc
  proposes, but run on generic/auto context rather than a curated
  load-bearing corpus, so it does not close our specific question. It does
  validate the method and give a noise-floor reference: effects are
  single-digit percent, so the pilot's power estimate is the load-bearing
  part of any run we do.
- **Cost is tautological; success is the real signal** (graehl) — the
  >20% cost line is near-circular: the paper's own mechanism is that
  context files make the agent test/explore/respect-conventions more (=
  project hygiene), and a benchmark scored on the minimal hidden-test diff
  books every such token as overhead. "Cheaper without it" holds by
  construction whenever the instruction's payoff lands outside the metric;
  the benchmark cannot separate *wasted* effort from *invested* effort
  because it never prices hygiene. What is *not* tautological is the
  success-rate move, and it splits by arm: LLM-generated context made the
  agent *worse* at the narrow task (over-specified requirements actively
  misdirect — miscalibration, not unrewarded hygiene), while
  developer-written context left success ≈flat and only raised cost (the
  pure tautology case, and the better analog for a curated corpus). Useful
  one-line reading of the paper, the one the authors could have led with:
  auto-generated over-specification misdirects on a narrow objective;
  curated minimal instruction buys hygiene the benchmark doesn't price, at
  a real token cost.
- **The LLM-generated arm tests a generator, not instructions** (graehl) —
  auto-generating context "following agent-developer recommendations" and
  finding it unhelpful is mostly a verdict on *that generator*, not on
  whether instructions help; the null confounds instruction-value with
  generator-quality. Near-frivolous, because no serious project ships a
  vendor-default auto-generated context file as a considered artifact. The
  only result that would make the arm interesting is the inverse — a
  meta-prompt that reliably generates *useful* instructions — in which case
  the meta-prompt is the contribution and the paper is about that recipe,
  not about "context files." So of the two arms only the developer-written
  one carries signal about curated human instruction, and that one is
  measured on the wrong axis (see the cost-tautology bullet). Note the
  paper's own behavioral finding — instructions *are* followed, they induce
  broader exploration — localizes the fault to instruction *content*, not
  to agents ignoring instructions; "followed but net-harmful" is exactly
  consistent with "instructions work, these were bad / on the wrong
  metric," and none of the three legs supports "instructions don't help."

## 2026-07-23 — symmetric second epistemic step: contradicting the user

- **Origin** — user framed a confident false answer that contradicts
  their belief as a "lie" (a false promise of knowledge, delivered
  dead-eyed). Refined across the exchange: the falsehood is not the
  object-level claim but the *assurance signal* riding on it ("I have
  competently assessed this; rely on me"), which is reinforced whenever
  a guess happens to land and so gets emitted by habit, not by having
  checked. Deceptive by selection, not by per-instance intent.
- **Framing decision** — the rule must not be shaped "if you are lying
  …": from the agent's point of view there is never detectable intent to
  deceive, so that rule is vacuous and never fires (user's words). Keyed
  on the observable the agent controls — the unearned assurance signal —
  not on the wrong fact and not on intent.
- **Change** — added a paragraph to `AGENTS.md § Agreement and
  disagreement quality` making the existing second-epistemic-step
  symmetric. It already disciplined the *concurring* direction; now it
  fires as hard when *contradicting* the user ("already done", "won't
  work", or silently acting on a false premise). Forcing function: name
  evidence outweighing the user's apparent accuracy × familiarity in the
  same breath, else downgrade the *signal* (not just the claim) to
  explicit suspicion and run the pass against your own lean — what would
  confirm the user. Two-sided: cross-refs the `Verify before voicing`
  settings-key instance as the reverse failure (caving to user
  confidence against verified evidence).
- **Trace-sim** — (a) "add dark mode" when it exists → agent greps, cites
  the file/line; empty grep → downgrade + search. Reinforces `"Add X"
  when X already exists`, no backfire. (b) trivial contradiction
  ("2+2=5?") triggers no ceremony: the bar *scales to the prior*, so
  overwhelming evidence against low familiarity is satisfiable in the
  same breath — state plainly. That accuracy × familiarity scaling is the
  throttle against over-hedging, and is load-bearing — do not cut it.
  (c) overlaps `Terse instructions contradicting recent work` (surface +
  pause) complementarily; adds the evidence-naming and search duty.
- **Status** — `assumed`, per 2026-05-29. Emphasis deliberately on the
  non-self-correcting cases (silent action on a false premise, confident
  "already done" that makes the user drop a real need); the openly voiced
  disagreement the user will catch anyway needs the rule least.

## 2026-07-23 — fetch gate removed: a read-only lookup is thinking

- **Change** — `AGENTS.md § Discussion vs. execution boundary` no longer
  lists web fetches/searches among gated execution. Read-only lookups are
  epistemic (part of thinking); only state-changing actions (writes, code,
  commands) stay gated. Also deleted the yepanywhere memory
  `feedback_research_vs_execute`, which duplicated that section — a
  cross-project rule wrongly siloed per-project (motivated the new
  `AGENTS.claude.md` promote-memories note).
- **Caveats weighed and rejected as fetch gates** (user, this session) —
  (a) *metadata*: showing up in a web-server log as having searched —
  dismissed as paranoia outside this threat model; (b) *injection*:
  fetched content driving a credentialed side-effecting request — left to
  vendor model/harness hardening, since an instruction sentence can't
  harden a tool boundary. The one surviving outbound concern — sending
  secrets / unfixed sensitive content to an external service — is a
  separate "what you send" rule, not a reason to ask before looking.
- **Origin / lesson** — user: "fetching is nigh to thinking." This same
  session had just *strengthened* the fetch gate (added a carve-out,
  tightened the index line) instead of questioning whether it should
  exist — and offered a Gloaguen lookup rather than running it. The gate
  traced back to one past "thanks for asking," over-crystallized into a
  standing constraint. Memory-formation failure mode: a one-time courtesy
  is not a rule; a single appreciation should not mint a boot-loaded gate.

## 2026-07-25 — AGENTS.opus.md: path-trace code claims

- **Change** — added `AGENTS.opus.md`, a third supplement kind after
  weak (restatements) and frontier (relaxations): a model-scoped
  tightening, routed from the Claude supplement when the
  harness-recorded transcript id contains `opus`. User-reported
  failure mode: Opus 5 does competent engineering *given its beliefs*
  about global code context but frequently overconfidently asserts
  unverified untruths about unread code. The user's raw phrasing
  "path trace any claim made about code" was self-admittedly
  over-broad and recursive; softened to: a specific, checkable claim
  about unread project code stated as fact must carry this-session
  provenance (file:line or search+result) or an explicit unverified
  label.
- **Trace-sim catches that shaped the wording** —
  - recursion needs an explicit ground-out: a claim supported by
    quoted tool output needs nothing further;
  - label-only compliance could gut the rule (hedge everything, keep
    asserting): claims an edit or user decision rests on must be
    verified; the label is for incidental claims;
  - the fabricated citation (file:line from memory) is the failure
    mode at its worst — named explicitly so citing reads as an
    attestation, not a formatting habit;
  - frontier end-state latitude could dissolve the ceremony, so the
    file pins itself no-latitude, mirroring `AGENTS.frontier.md`'s
    own carve-out list.
- **Probe (n=1/arm, anecdote-grade)** — two opus subagents, same six
  questions about a Django shallow clone (75M,
  `~/.cache/checkouts/github.com/django/django`), one arm with the
  patch text as project instructions. Both arms searched and cited
  file:line well — direct Q&A mostly hits ceiling in an agent
  harness. The planted universal-quantifier question (importers of
  the migration autodetector outside `django/db/`) discriminated:
  baseline named the two importers but appended a false universal
  side-claim ("other hits are under tests/" — misses
  `django/core/checks/commands.py`); the patched arm surfaced that
  third file and correctly distinguished module import from
  attribute reference. Cost was a wash (35.5k vs 35.9k subagent
  tokens, 10 vs 9 tool calls); no hedge-fest in the patched arm — it
  verified instead of labeling.
- **Limitation** — the reported deficiency lives in long flows where
  cross-file claims are incidental to a larger task; a direct Q&A
  probe cannot show it. Real validation is an
  `instruction-ablation`-shaped comparison on multi-step tasks in a
  large repo.

## 2026-07-27 — alternate directory layouts (docs/topics, docs/tactical)

- **Provenance** — user request: his brother's repos keep committed
  `docs/topics/` (topic docs) and `docs/tactical/` (task/gap-type
  notes) instead of root `topics/`/`tasks/`/`gaps/`. Failure the rule
  prevents: a session there creates a parallel root `topics/` or
  `gaps/`, or leaves tactical notes uncommitted under the
  ignored-`tasks/` default. Landed as `AGENTS.md` § Alternate
  directory layouts.
- **Trace-sim notes** — both forms present → root wins (phrased "when
  the root form is absent"). False-positive risk: a `docs/topics/`
  that is website nav content, not topic docs; guarded by
  local-format deference plus the standing project-instructions
  override rather than an extra hedge clause. Deliberately did not
  couple `docs/tactical/` to the feature-branch workflow that
  "tracked `tasks/`" implies in § Session management —
  `feature-branch.md` loading keeps its own trigger.
- **User judgment worth keeping** — the `tactical` name is "neither
  better nor worse than tasks"; do not propose renaming it in his
  repos.

## 2026-07-29 — existing two-remote push rule missed

- **Incident** — in yepanywhere, the user requested `push origin`; the
  agent pushed only `origin/main` and reported completion. The user
  corrected that the phrase also means pushing `graehl/main`.
  `AGENTS.local.md` already stated this twice: the standing preference
  says to push the same tip to both remotes, and the detailed
  `push origin` contract says to update `origin/main` and then make
  `graehl/main` match its exact history.
- **Disposition** — no third copy was added to the boot-loaded local
  instructions; the wording and placement already answer the decision,
  so duplication would not repair failure to apply the file. The agent
  completed the missing graehl push and the already-implied hosted-client
  publish.
- **Context note** — the miss occurred after conversation compaction; the
  retained summary did not carry the local remote convention. This does
  not establish whether the file was loaded earlier, but it narrows the
  failure away from ambiguity in the rule itself.

## 2026-07-30 — default-private directories exclude only on creation

- **User convention** — when a project convention makes a directory private
  by default, initialize it through the repository-local Git exclude, never a
  committed `.gitignore`, and do so only in the operation that creates the
  directory. A missing exclusion on an existing directory may be the project
  owner's deliberate choice to track it; later agents must not “repair” it.
- **Failure prevented** — a maintenance session sees an existing convention
  directory, assumes its unignored state is accidental, and silently restores
  a local exclusion that hides files the owner intended to review and commit.
- **Trace** — fresh absent `at/`: its initializer creates the directory and
  adds the local exclusion together. Existing unexcluded `at/`: a session
  creates `.locks/` or edits jobs without touching Git exclusions. Existing
  excluded directory: maintenance leaves the already-correct exclusion alone
  rather than rewriting it. An explicit user request to change tracking still
  governs.

## 2026-07-30 — `tasks/` is last resort; collaborator-value test

- **Provenance** — user authored this rule mid-session while I was seeding
  `surveys/llm-intelligence/`. Verbatim framing kept: `tasks/` use is a
  "last resort"; it is "a good parking spot for management of *our* session
  details that are of no interest to collaborators." Landed by sharpening the
  existing § Session management sentence ("prefer topics/ … create a task file
  when …") into a decision test, not a new block (zero-waste-boot bar).
- **The test** — one question governs placement: would committing this
  plausibly help a repo collaborator? Yes → commit durably. `tasks/` holds only
  what fails it: (a) session-management/coordination minutiae, (b) save/resume
  of plans/progress *we alone* will pick back up, (c) confidential content
  (auth/secrets) that cannot be committed at all.
- **User refinement — the load-bearing exception** — when you commit an
  *incomplete* shared artifact, its resumable status (done/pending, coverage or
  grounding cutoff) *passes* the test, because an uncommitted status lets the
  partial result mislead. So that status is committed *with the artifact* (status
  banner, cutoff line, "what's left" section), never only in `tasks/`. User was
  emphatic ("DEFINITELY … otherwise the partial result would be misleading") and
  noted others may one day collaborate on these surveys — i.e. the artifact's
  audience is not just us. This exception is the guard against a naive reading of
  leg (b) that would strip a committed partial survey of its status.
- **Trace-sim catches** — (a) durable research finding → commits to
  topics//survey, not dumped in `tasks/` (primary intended steer). (b) pure
  next-step sequencing only we resume → `tasks/`, no backfire (the rule still
  names scratchpad/resume as legitimate `tasks/` uses, so "last resort" ≠ "avoid
  task files"). (c) tracked-`tasks/` (feature-branch) variant → carve-out added
  (not user-stated): those files *are* the committed collaborator artifact, so
  the last-resort test does not apply, else the rule misfires there. (d) the
  incomplete-artifact exception → worked example is this session's
  `surveys/llm-intelligence/survey.md`, which commits a grounding banner +
  coverage cutoff + backward-traversal frontier queue nearby.
- **Status** — `assumed`, per 2026-05-29. Complements § Handoff audience
  (handoff readers = us + a fresh peer continuing *our* work, not other
  collaborators), which is the "default presume no one else takes it up" the
  rule leans on.

## 2026-07-30 — foreground-wait announcement must precede the block

- **Incident** — an agent launched a 45-minute-estimate GPU job with
  `agentctl start --watch`, sampled the live watcher for one minute, then sent
  a final response claiming `in agentctl wait.` The turn boundary destroyed
  the monitor. The detached training happened to survive and finished after
  26m53s, but no completion wake-up remained; the GPU then sat idle for about
  2h10m until the user asked whether the agent had really been waiting.
- **Decision** — the user-facing wait announcement is prospective and occurs
  immediately before the blocking call: `going into foreground agentctl wait
  now.` The synchronous `agentctl` call is the next action and the turn remains
  open until a meaningful output line, condition, job end, or timeout returns
  control. A yielded terminal/session id must be consumed immediately and does
  not permit an assistant response. Fleet/resource waits use `fleet-watch`
  including local capacity when applicable; job-specific waits use normal
  `wait`/`watch`. Runs over 15 minutes use detached `agentctl start` followed
  by a separate foreground wait; `start --watch` is forbidden for that run
  class.
- **Proof ladder** — each resumable session begins with a five-minute maximum
  and can increase only when its transcript proves the preceding synchronous
  wait: 5, 10, 20, 40, then 55 minutes. Announcements, failed starts, and lost
  tool sessions do not earn a rung. The user required this as a hard,
  no-latitude observable gate after repeated violations: any violation is
  disclosed and resets the session to the five-minute rung.
- **Trace** — healthy long launch: detach, announce, block, consume completion.
  A five-minute cap returns while the job is still running: inspect status,
  re-announce, and re-enter for at most ten minutes rather than yielding a
  resting-state response. User steering interrupts a live wait with other
  work: stop the disposable monitor, do the requested work, and permit
  background status checks until the user asks for foreground waiting again;
  the interruption neither earns nor resets a rung. Any later foreground
  re-entry gets a fresh state check and prospective announcement. Launch or
  pre-wait validation fails: report the failure and do not claim a wait began.

## 2026-07-30 — advisor read cursor vs. semantic understanding

- **User direction** — after the first program-scoped advisor handoff, graehl
  asked that an advisor maintain its internal knowledge summary after reading
  followed documents, using the last-read markers in `docs/state.md` or a
  separate understanding file.
- **Decision** — retain the existing two-file separation rather than add a
  third overlapping state file. `docs/state.md` is the mechanical read cursor;
  `notes.md` is the semantic program understanding. Every successful document
  synchronization writes state first, reconciles notes against the material
  deltas, and advances a notes watermark containing the exact state observation
  time and HEAD SHA. A mismatch is explicit reconciliation debt for the next
  advisor activation.
- **Trace** — (a) a followed paper changes its selected incumbent while the
  packet asks about another issue: the advisor reads the paper, updates the
  semantic summary and marker, then answers, so a successor does not inherit
  the old incumbent. (b) only formatting changes: the cursor and notes marker
  advance, but the summary does not accumulate invented narrative churn. (c)
  the process stops after atomically updating `docs/state.md` but before notes:
  the next activation sees the marker lag and reconciles before advising.
- **Status** — `assumed`; the next fresh advisor start should verify that the
  marker mismatch is noticed and repaired without replaying already folded
  transcript archives.

## 2026-08-02 — literary register in implementation talk; decision-request shape

- **Trigger** — a status summary closed a flagged open decision with "yours to
  make, not one to slip in", and posed the decision under a bare "## The
  choice" heading that went straight into option A with no aim sentence. graehl
  named the coda "LLM-assistant-instruction-tuning-ese" and asked why the
  existing rule did not fire.
- **Why it did not fire** — the ban on aphorism and clever reversal already
  existed at `topics/agent-instructions.md` § *Writing rules*, but scoped to
  *writing instruction text*. Nothing extended it to prose written **to** the
  user about an implementation, so an agent following the letter had no rule
  against a balanced-clause sign-off in a status report.
- **Decision** — generalize it in the boot-loaded `AGENTS.md` § *Interaction
  style* rather than duplicate it in `AGENTS.user.md`. The failure is generic
  assistant register, not a graehl-specific taste, and § *Interaction style*
  already owns "no plucky affect". The new text names the concrete defect: a
  balanced two-clause coda hides which half is the claim, and adds no fact.
  The cross-reference to `topics/agent-instructions.md` keeps the two scopes
  visibly related instead of silently redundant.
- **Second decision** — added `AGENTS.md` § *Asking for a decision*: aim
  sentence first ("We want X"), one short self-contained paragraph, oversized
  context reachable by link or exact Ctrl-F substring, never by a coined
  phrase, and no re-opening a settled decision. graehl supplied all four
  constraints across two messages in the same exchange; the coined-phrase
  clause has its own separate trace (he asked "explain - what is this" about
  "the fidelity-vs-latency decision", a string absent from the repo).
- **Naming correction in the same exchange** — the agent had labelled the
  cold-tokenize cost a "fidelity-vs-latency decision". graehl objected that
  harm confined to perf-only internal state is properly a miss cost or
  outlier drag, not fidelity. Half-right and worth recording precisely: the
  *first-view cost itself* is a cache-miss cost and naming it "fidelity"
  invited the confusion, but the *remedy under discussion* — lowering
  `WHOLE_FILE_HIGHLIGHT_MAX_CHARS` — does change rendered output, verified by
  running it (a prose `import` inside a Python docstring tokenizes as a
  keyword when the opening `"""` falls outside the excerpt). Lesson for the
  instruction: name the mechanism, not a compound abstraction spanning two
  different costs.
- **Status** — `assumed`; watch whether summaries stop acquiring balanced-clause
  sign-offs and whether decision requests open with an aim sentence.

## 2026-08-02 — concision scope broadened to everything but doc authorship

- **Why the old rule missed** — `AGENTS.user.md` § *Writing and summary style*
  compressed "implementation and debugging" and explicitly exempted "design or
  research discussion". A request for graehl's input reads as design
  discussion, so a long decision ask was compliant.
- **Decision** — invert the scope: compress everything written to graehl,
  exempt only prose written into project artifacts. Decision asks are named
  in-scope so the carve-out cannot be re-derived.
- **Tension made explicit in the rule** — graehl's other complaint the same
  day was *under*-specification ("undue inference burden", an unsearchable
  coined phrase, a bare "The choice" heading with no aim). Concision and
  self-containedness pull opposite ways, so the rule says which loses: cut
  restatement and narration, never the aim sentence or the identifier.
- **Status** — `provisional` by graehl's framing: run it broadly and see
  whether discussion quality improves. Revert or re-narrow if it reads worse.

## 2026-08-03 — publication preserves local commit order

- **Incident** — after an accidental feature PR, the agent proposed rebuilding
  publication history so that the PR's exact cherry-picked head preceded an
  older completed local commit. That would have made GitHub mark the PR merged
  by changing the local sequence to fit PR bookkeeping. graehl corrected the
  governing invariant: completed local commits reach `origin/main` and
  `graehl/main` in their existing order; only an order-preserving rebase is
  allowed when `origin/main` has advanced.
- **Decision** — `yepanywhere/AGENTS.local.md` now states this as a mandatory
  publish rule and explicitly bans reorder, cherry-pick, squash, fold, or
  reconstruction for PR closure. An unpushed commit that achieves an open PR
  may instead have its message amended with the closing reference before the
  normal ordered push.
- **Trace** — local history `base → A → B`, unchanged upstream: push `A → B`
  to both remotes even if a PR independently carries B's patch. Upstream moves:
  rebase the whole sequence to `new-base → A' → B'`, retaining A-before-B.
  Duplicate PR head exists: amend B's message with the closing reference and
  push the local sequence; never insert the PR commit ahead of A.

## 2026-08-03 — worked example for broad concision

- **Trigger** — after the 2026-08-02 scope broadening, graehl had not observed
  much new concision and asked for a one-shot example. The first proposed
  `Before` was constructed without checking a pre-rule model output; graehl
  challenged its representativeness and required an actual sample at least 72
  hours old.
- **Probe** — a 2026-07-29 `gpt-5.6-sol` transcript predating the broad rule
  showed competent, moderately narrated discussion: concrete finding, causal
  explanation, then next action, commonly in a 60–100-word paragraph. The
  worked negative is a glossary-specific reconstruction of that observed
  shape, not a transcript quotation. Its elision is only token economy.
- **Decision** — preserve the complete target: decision first, then the
  concrete resolution, invalidation, and persistence handles.
- **Trace** — an implementation update and a plan discussion both compress to
  the target form without losing the directory-listing versus glossary-file
  invalidation split. Prose authored into a topic doc remains exempt under the
  immediately preceding scope clause.
- **Status** — `provisional`; the example sharpens the intended behavior but
  does not establish that the broader rule changes model output.

## 2026-08-05 — Edit-anchor failures measured across models

- **Trigger** — graehl reported "many edit failures by a Sol agent" in a YA
  gateway session and asked whether instructions could help. Diagnosis read
  the raw transcript rather than trusting the report's framing.
- **Probe** — `~/.claude/projects/-local-graehl-yepanywhere/703283e9-….jsonl`
  (`gpt-5.6-sol`): 8 failed `Edit` calls / 148. Failure-rate comparison over
  recent same-project sessions: `gpt-5.6-sol` 10/224 (4.5%), `claude-opus-5`
  3/245 (1.2%), `claude-fable-5` 29/167 (17%). So the reported model is *not*
  the worst offender in this corpus — the rule was written model-agnostic for
  that reason, not scoped to `AGENTS.weak.md` or a model supplement.
- **Classes observed** — (1) anchor too short, 3 failures, and the retry
  lengthened the *body* rather than reaching upward to the enclosing
  `it("...")`, so it re-failed at the same 2 matches; (2) anchor composed from
  memory, 3 failures, including an 11-line "Status: Partially implemented…"
  paragraph for a doc that actually read "Status: Partly implemented
  (2026-08-05)…"; (3) line structure guessed, 2 failures, anchoring mid-line
  392 as though a soft wrap were a line break, then retrying with a tab
  substituted for the 3 spaces.
- **Severest instance was not a retry cost** — the agent emitted a literal
  NUL byte where TS source needed `\0`, twice:
  `packages/client/src/hooks/useProviders.ts` (`${sourceKey}\0${providerName}`)
  and `packages/server/src/routes/local-resource-policy.ts` (`raw.join("\0")`).
  Both compiled, both passed tests, and both made `rg` classify the file as
  binary and skip it — a silent search hole. The second reached
  `origin/main`. This is what the escape-sequence bullet exists for; the
  others only cost calls.
- **Trace** — bullet 1 was initially "copy from a Read done in the current
  turn", which would have mandated a re-Read after every self-`Edit` and
  regressed the common Read-then-several-Edits path that *Pre-edit re-Read*
  explicitly blesses. Narrowed to writes made indirectly (subagent, formatter,
  codemod), with own-`Edit` excluded because its `new_string` is visible.
  Two candidate bullets were cut as non-load-bearing: `replace_all` semantics
  and "strip the `NNN\t` prefix" are both already in the `Edit` tool
  description.
- **Status** — `provisional`; the classes are measured, the fix is not.

## 2026-08-06 — foreground work before optional delegation

- **Trigger** — graehl observed that Sol under Codex chose direct tools
  sensibly, while the same model through the Claude gateway spawned more
  subagents than wanted, apparently following Claude Code's injected
  subagent suggestions. In YA, foreground research is more visible and its
  scope is easier to steer than child-agent work.
- **Decision** — optional delegation requires both a likely single-stream
  duration over 10 minutes and independent tracks whose parallel execution
  materially reduces wall time. A long but continuous trace stays in the
  parent. The parent also retains the core trace and synthesis; delegated
  prompts forbid further delegation.
- **Prompt precedence** — generic boot text that advertises, suggests, or says
  to consider agents does not open the gate. An explicitly higher-priority
  instruction that requires a named agent still wins; claiming otherwise
  would ask the model to violate instruction precedence rather than resolve
  generic encouragement.
- **Runtime signal** — YA's `claude-gateway` launch now sets the explicit
  `YEP_CLAUDE_GATEWAY=1` marker in the Claude Code child. This identifies the
  gateway route but not its server implementation: `copilot-api` is an HTTP
  endpoint, not the child's parent, and YA supports generic
  Anthropic-compatible gateways. The Sol-specific correction therefore lives
  in `AGENTS.sol.md`, while the global direct-work rule still governs every
  model and harness.
- **Trace** — a five-minute repository exploration remains direct; a
  20-minute call-chain investigation remains direct because it is one
  continuous trace; a requested 30-minute survey with independent source
  groups may fan out and then return to the parent for synthesis; a mandatory
  specialized-agent instruction still fires; no child may create a grandchild.
- **Status** — `provisional`; the threshold and observed UI advantage are
  user-grounded, but no before/after delegation-rate measurement exists yet.

## 2026-08-06 — split harness mechanics from model behavior

- **Trigger** — graehl clarified that the Claude and Codex supplements were
  initially populated partly for their usual coding models (Opus and Sol), not
  solely for harness identity. Model policy trapped in a harness file does not
  follow Sol through Claude Gateway or a future Opus launch through Codex.
- **Classification** — session identity, transcript/log paths, wakeup
  mechanics, Claude memory paths, Codex skill aliases, capability-tier
  detection, and the YA gateway marker remain harness mechanics. The Codex
  confirmation rule and the Sol-under-Claude direct-work correction are
  behavioral tightenings and moved to `AGENTS.sol.md`. No additional Claude
  rule moved: the remaining clauses describe Claude Code transport and
  persistence behavior, not Opus personality.
- **Routing** — both harness supplements now select `AGENTS.opus.md` for a
  recorded id containing `opus` and `AGENTS.sol.md` for a recorded id with a
  `sol` model-family segment. Model self-identification remains
  non-authoritative.
- **Trace** — Sol under Codex reads Codex mechanics plus Sol behavior; Sol
  under YA Claude Gateway reads Claude mechanics plus Sol behavior and sees
  `YEP_CLAUDE_GATEWAY=1`; Opus under Claude reads Claude mechanics plus the
  path-trace patch; a hypothetical Opus-under-Codex launch receives the same
  Opus patch; another frontier Codex model no longer inherits Sol's
  personality rule.
- **Status** — structural refactor preserving the two moved rules; no
  behavioral-rate measurement.

## 2026-08-06 — explicit Copilot route and stricter delegation proof

- **Trigger** — graehl asked whether both native Copilot CLI and Claude Code
  backed by `copilot-api` could load one stronger Copilot supplement. Native
  CLI already exposes `COPILOT_CLI=1`; the HTTP gateway is not a parent process
  and previously exposed no stable implementation identity to its Claude
  child.
- **Decision** — `copilot-api` advertises `X-Copilot-API: 1` on `/v1/models`.
  YA accepts only that explicit handshake, remembers it for the configured
  Gateway URL, and injects `YEP_COPILOT_API=1` into later Claude settings and
  child environments. URL, port, model ids, vendors, and catalog shape are
  deliberately insufficient.
- **Behavior patch** — `AGENTS.copilot.md` requires a visible pre-spawn line
  naming a direct estimate over 10 minutes, at least two independent tracks,
  and the material parallelism gain. Missing any fact means direct foreground
  tools. It also repeats the no-nesting rule; YA's depth cap is only defense in
  depth.
- **Trace** — native Copilot CLI loads the file from `COPILOT_CLI=1`; a new YA
  Claude Gateway catalog read against the marked proxy yields
  `YEP_COPILOT_API=1` and loads Claude, Copilot, and any matching model
  supplement; a generic gateway on port 4141 does not; changing the configured
  URL clears a previously learned identity; a launch before any successful
  catalog read remains unmarked rather than guessed.
- **Status** — explicit handshake and routing are covered at both HTTP and YA
  environment boundaries; delegation-rate impact remains unmeasured.

## 2026-08-07 — foreign-repo pivot: truncated boot list, "ambiguous publish"

- **Trigger** — an Opus 5 session launched in `copilot-api` pivoted
  mid-session into yepanywhere work. Its project-entry probe `ls
  AGENTS.md CLAUDE.md GLOSSARY.md` recalled the boot list from memory
  and dropped `AGENTS.local.md`; it then read a 45-line slice of
  CLAUDE.md and announced "publish is genuinely ambiguous — three
  release channels" while ya's unread `AGENTS.local.md` defined bare
  `publish` exactly. The supplement chain (user/claude/opus) was never
  loaded, so the existing path-trace patch — whose
  universally-quantified-claim line condemns "nothing defines this" —
  could not fire. Transcript
  `-home-graehl-copilot-api/3e663caa-….jsonl` lines 158 (probe), 260
  (slice), 333 (claim), 347 (post-correction read). Mitigating
  context, per the user: the harness injects no instruction context
  for a foreign repo (an unexercised scenario), the duty fired far
  from the rule text, and cross-cwd launches are a deliberate style
  that usually works — so blame is shared and mitigations must stay
  low-cost and scoped.
- **Decision** — § Project-level instructions now names the
  mid-session pivot, states the no-injection fact, requires copying
  the boot list rather than recalling it, rules out existence probes
  and sliced excerpts as substitutes, and keeps a no-reread guard
  (user constraint: no redundant re-loading of already-read files).
  A follow-on paragraph routes foreign-project requests: target-cwd
  agent for self-contained tasks, context-carrying fork or in-session
  boot reads when prior context matters. `AGENTS.opus.md` gains the
  verb-resolution instance; ya `AGENTS.md` now names
  `AGENTS.local.md` as its machine-local final authority.
- **Rejected** — an "are you sure?" checkpoint before foreign-repo
  big actions: it would tax the user's intended cross-cwd flow; the
  routing preference replaced it.
- **Status** — rule patches only; recurrence unmeasured.

## 2026-08-08 — delegation reshaped: inform depth-1 leaves, don't gate

- **Trigger** — graehl capped max subagent depth at 1 harness-side and
  asked for the matching global rule: "do not overdelegate but do
  consider data-parallel or sequential fold single sterilized
  subagents. subagents will be blocked from creating subagents."
  In-turn clarifications: "sterilized" = no subagent facilities
  "besides to report back to their creator or siblings"; "repeatedly
  is allowed, i do not mean one-shot only"; "main session could spawn
  a goal advisor oracle 'did we finish'"; a serial fold's accumulator
  "can also ofc be mediated through similar handoff files vs only
  messages"; on the fold itself, "i neither encourage nor discourage
  it" — it shares the property of direct work recording digests to a
  log fully read before appending. Decisive steer: "i would not
  presume to intrude on the default harness tendency to create
  subagent etc flows besides to inform of the depth limit … if the
  result seems sensible i do not object"; but Copilot's habit of
  "explicit planning subagents" — "i am not much in favor of that,
  would prefer not." Motive, stated directly: "i do not use lesser
  quality models for impl. and i prefer to see and engage with plans
  as they are built."
- **Decision** — § Direct work before delegation renamed § Delegation
  and rewritten from gate to information: delegation is the model's
  judgment call; the rule informs (depth-1 mechanics, leaf semantics,
  repeatable engagement, three shapes) rather than gates. The stated
  motives live in the rule as the meaning of "do not overdelegate":
  implementation never goes to a lesser model, plans are built
  visibly in the parent (no dedicated planning subagents). Fold
  recorded as explicitly neutral vs. the direct journal-digest
  equivalent. Journal lifecycle: a task's journal starts untracked in
  `tasks/journals/`; no journal is ever committed automatically ("not
  all journals have lasting value"); most are condensed into the
  eventual commit message and discarded; one worth keeping as a file
  is redacted/condensed for value and offered for review before
  publication into `topics/journals/` or a `journals/` subfolder
  beside the plan file. Vocabulary: the rule says *leaf* (standard tree
  term); "sterilized" recorded as the conversational synonym in the
  GLOSSARY row.
- **Supersedes** — 2026-08-06 "foreground work before optional
  delegation": the duration-and-parallelism both-gate is retired
  globally; it survives only as the Copilot route's proof line.
  Retained as preference rather than gate: core trace and synthesis
  in the parent; injected "consider agents" boot text is a capability
  advertisement, not a default.
- **Route notes** — `AGENTS.copilot.md` keeps its strict proof
  (self-contained now that the global gate is gone) and adds the
  planning-subagent ban. `AGENTS.sol.md` § Direct work under Claude
  Code softened to match the trust extended to advanced models
  (opus/sol/fable).
- **Trace pass** — advanced model delegates a sensible parallel
  Explore sweep unprompted: allowed without ceremony (the point of
  the steer). Copilot spawns a planning subagent: blocked by its
  route supplement. A delegated prompt whose plan assumes the child
  can spawn helpers: blocked by leaf mechanics. A 20-minute
  continuous investigation folded away to save context: still
  counter-indicated ("do not fold away the core investigation").
- **Status** — `provisional`; user-specified; no delegation-rate or
  outcome measurement.

## 2026-08-08 — native agentctl watch timeout preserves exit provenance

- **Incident** — a Fable session ran `timeout 3300 ./agentctl watch ... 2>&1 |
  tail -3`. Bash therefore presented `tail`'s status as the pipeline status,
  while `timeout`/termination lines and agentctl's watched-job return code
  appeared together as body text. The resulting explanation had to reconstruct
  which exit belonged to the payload, shell wrapper, pipeline tail, and tool
  call. The user initially attributed the command to Sol, then corrected the
  model identity to Fable; the failure and fix are model-agnostic.
- **Decision** — add `watch --timeout` beside its existing `--tail`. Terminal
  completion still returns the watched job's exact exit code. Observation
  timeout leaves the job running and returns 124 plus the stderr magic marker
  `[agentctl-watch-timeout-v1]`; the pair distinguishes it from a payload that
  itself exits 124. `RUNS.md` now forbids the shell wrapper/pipeline form and
  gives the native one-command replacement.
- **Trace** — a running job with `--tail 2 --timeout 3300` replays two existing
  log lines, streams additions, and returns 124 + marker at 55 minutes without
  stopping the job. A job that exits 7 first makes `watch` return 7. A job that
  exits 124 first produces the terminal done line and no marker. A poll interval
  longer than the remaining timeout sleeps only to the deadline rather than
  overshooting by a full poll.
- **Status** — implementation and regression coverage added; behavioral effect
  on future agent command choice remains unmeasured.

## 2026-08-08 — optional technical glosses are epistemic claims

- **Incident** — a `claude-fable-5` status summary correctly limited a result
  to primary-stage routing, then volunteered this parenthetical:
  `Gemma-4 honors copy instructions; TranslateGemma barely takes instructions
  at all`. The vague scalar phrase made graehl doubt whether the agent understood
  TranslateGemma's translation-specific interface, a fact he otherwise would
  have assumed from the untouched model name. The extra prose reduced
  confidence and forced an object-level audit.
- **Technical check** — Google's [TranslateGemma model
  card](https://huggingface.co/google/translategemma-27b-it) says the supported
  chat template accepts exactly one text/image content item with source and
  target language codes and produces translation; the documented content schema
  has no arbitrary-instruction field. The card also says manually constructed
  alternate prompts may work but are unsupported. Because open-weights callers
  control input construction, deterministic schema rejection can enforce any
  desired `refusal` before inference; no learned refusal is needed for this
  interface. The supported template is a caller-side interface, not a model
  refusal policy.
- **Diagnosis corrected after the check** — given those facts, `barely takes
  instructions at all` is reasonable high-level shorthand and likely indicated
  that Fable shared the correct interface model. It is not evidence that Fable
  misunderstood TranslateGemma. The failure remains communicative: a volunteered
  graded gloss made graehl verify that understanding. The interrogation happened
  to correct graehl's mistaken belief that TranslateGemma was trained to refuse
  invalid formats, but he explicitly retains the style preference because the
  same audit cost has recurred across many other Anthropic-model interactions.
- **Scope** — the user-level rule records how graehl interprets every agent's
  volunteered gloss: exact, deliberately diagnostic, or omitted. The observed
  recurring pattern is Anthropic-family style, with this incident supplied by
  Fable; graehl has not observed it in Sol. The stronger worked correction
  therefore lives in `AGENTS.anthropic.md`. Both harness supplements route
  recorded `claude` model ids there; Opus continues onward to its additional
  subtype patch. This avoids attaching an unobserved model-specific defect to
  Sol while preserving the general communication preference.
- **Trace: shared term is sufficient** — a summary says the escalation gap is
  the known TranslateGemma placeholder-discipline effect and stops. The rule
  adds no explanation; confidence is preserved without expansion.
- **Trace: mechanism matters** — a comparison relies on arbitrary copy
  instructions being available in Gemma-4 but absent from TranslateGemma's
  supported template. The rule states that interface difference rather than
  grading TranslateGemma as generally bad at taking instructions.
- **Trace: uncertain understanding** — an agent suspects a model accepts only
  translation controls but has not checked. `My current model: the supported
  template has no arbitrary-instruction field (unverified)` exposes the useful
  possible misconception without dressing it as an explanation.
- **Trace: explicit partial disagreement** — graehl says, `TranslateGemma only
  allows strict-template prompt performance`. The agent states the split rather
  than silently accepting or vaguely rephrasing it: the strict template is the
  supported interface, but `only allows` is too strong for open weights because
  callers may send manually constructed token sequences; any guaranteed
  rejection is caller-side. This trace is already required by `AGENTS.md`
  § *Agreement and disagreement quality* plus the new gloss rule, so it adds no
  duplicate boot instruction.
- **Status** — the recurring style cost and preference are user-observed; the
  family scope and behavioral effect remain `assumed`, with no cross-model
  outcome comparison.

## 2026-08-08 — cadence-driven contrast: the defect is axis mismatch

- **Escalation** — after the Anthropic-family patch landed, graehl endorsed a
  compact diagnosis of the same incident and asked for it in the all-models
  file: *a contrast is cadence-driven when its two facts do not lie on one
  axis; parallel phrasing then misstates one of them (an interface constraint
  becomes a degree claim)*. `AGENTS.md` § *Interaction style* now carries it
  with the fix (break the parallelism) and the audit cost as the why.
- **Why the sharper name matters** — the earlier framing was "vague gloss",
  which invites an agent to fix the wrong variable by adding words. Axis
  mismatch says a contrast is fine when both facts genuinely share an axis,
  and that the repair for one that does not is to stop writing them in
  parallel, not to elaborate either half.
- **Counter-case graehl raised himself** — a coarse or abstract marker that
  exposes a wrong model (his or the agent's) earns its place; the
  TranslateGemma audit did exactly that for his refusal-training belief. The
  all-models rule therefore keeps the `My current model:` escape inline, or it
  would push an uncertain agent toward inventing a precise-sounding fact —
  a worse failure than the contrast it replaced.
- **Placement** — general enough for every model, so it sits in `AGENTS.md`
  rather than only the family patch; `AGENTS.anthropic.md` now names the rule
  so the family tightening and the general rule stay linked.
- **Status** — `assumed`; endorsed wording, no outcome comparison.

## 2026-08-09 — authored-text review moves from pasted diffs to source ranges

- **Trigger** — graehl found that pasting every authored instruction change
  verbatim into the reply lets important discussion points scroll out of the
  YA view and spends tokens on text already present in the worktree. He wants
  to review what was written, not necessarily its before/after form.
- **Decision** — § *Point to authored instruction text* now identifies each
  important rewrite by project-relative `path:line` and prefers a browseable
  read-range result. Inline verbatim text is the fallback when the current
  range cannot be browsed; unified diffs are no longer the default.
- **Trace** — an agent rewrites two instruction sections: it issues two
  read-range results and names both starting lines in a compact reply. A
  harness without browseable range output instead pastes the current authored
  text. A summary-only reply with no source pointer still fails the rule.
- **Status** — user-specified YA interaction preference; effect on missed
  discussion points and response tokens is not yet measured.

## 2026-08-10 — GPT-5.6 Codex waits stay inside cache minimum

- **Trigger** — graehl asked that Codex-specific foreground waits use 28
  minutes instead of the global 55-minute cap after identifying GPT-5.6's
  30-minute minimum cache lifetime. OpenAI's prompt-caching documentation says
  GPT-5.6 and later use `prompt_cache_options.ttl`, whose supported/default
  `30m` value makes a cached prefix eligible for at least 30 minutes (and
  possibly longer):
  <https://developers.openai.com/api/docs/guides/prompt-caching>.
- **Decision** — `AGENTS.codex.md` overrides the RUNS.md ladder only for Codex
  sessions running GPT-5.6 or later: `5 → 10 → 20 → 28 minutes`. The
  two-minute margin covers tool return plus the next continuation request. The
  global ladder remains authoritative for older models and other harnesses.
- **Trace: earned long wait** — a healthy GPT-5.6 job is still running after
  the 20-minute rung. The next foreground wait is 28 minutes, never 40 or 55.
- **Trace: early completion** — the same job finishes 23 minutes into a
  28-minute wait. Unified exec returns immediately; the agent consumes the
  result instead of waiting out the nominal rung.
- **Trace: still running at cap** — the 28-minute wait times out while the job
  remains healthy. The returned tool result creates the continuation inside
  the documented minimum; the agent reports status and re-enters a wait rather
  than ending the turn.
- **Trace: unaffected route** — a Codex session on an older model, or a Claude
  session, continues to use RUNS.md's existing ladder because the verified
  model-specific premise does not apply.
- **Status** — the 30-minute minimum is documented; the two-minute margin and
  its effect on cache-hit rate are user-directed and otherwise unmeasured.

## 2026-08-10 — combine payload output and provenance declaration

- **Incident** — a queued PII bootstrap used agentctl's `--output` declaration
  but omitted the payload program's required `--output`. The launch passed and
  failed only after its dependencies completed. The same path had to appear in
  two CLI regions with different owners, so the careful form was easy to omit
  or make inconsistent.
- **Decision** — `--output-arg KEY=PATH` now declares the output and appends
  `--KEY=PATH` to the payload from one value. Existing `--output` remains
  provenance-only for compatibility, and its help says so directly. `RUNS.md`
  tells run-operating agents to use the combined form when both effects are
  required.
- **Boundary** — this does not establish a rule to productize every typo. The
  combination earns a surface when routine steps share one value or invariant
  and drift can silently invalidate delayed or expensive work.
- **Trace** — a program requiring `--report=PATH` uses
  `--output-arg report=PATH` and receives one argument plus one sidecar; a
  program writing a positional path keeps plain `--output`; restart rebuilds
  translated declarations from the pre-translation argv and emits each once.
- **Status** — the end-to-end agentctl suite passes; future avoidance of the
  usage error is unmeasured.

## 2026-08-11 — separate the global source from this repo's project boot

- **Trigger** — every harness-global instruction link targeted the checkout's
  root `AGENTS.md`. Launching inside this repo then made the same source serve
  as both global policy and project instructions, consuming project-context
  budget without adding narrower policy. Codex's current manual confirms that
  it concatenates the global file with one project file per directory and caps
  the combined project chain at 32 KiB by default.
- **Decision** — `AGENTS.global.md` is now the canonical install source;
  root `AGENTS.md` is a compact project boot for authoring this repository.
  Harness paths symlink directly to the global source. A manifest-backed
  installer owns current default paths for Codex, Claude Code, Pi, OpenCode,
  Grok Build, and Copilot CLI/TUI and restores every object it replaces.
- **Hardlink rejection** — a hardlink can retain the prior inode when Git
  replaces the tracked source path, freezing an apparently connected global
  policy. The installer supports symlinks only and records inode/link metadata
  solely so a prior hardlinked target remains diagnosable and recoverable.
- **Trace: Grok effective context** — after replacing its hand-written
  read-this wrapper with a direct link, `grok inspect --json` reports one
  77,714-byte global source at `~/.grok/AGENTS.md` and the new 1,290-byte
  project boot. The obsolete wrapper no longer spends boot context restating
  path resolution.
- **Trace: installed profile** — the real-home manifest records all six
  harnesses with no instruction drift and changed only 17 previously absent
  entries under `~/.grok/skills`. The other skill roots already resolved to
  this checkout. Grok's own inspection resolves those 17 skills back to their
  repository `SKILL.md` files.
- **Trace: reversible install** — synthetic-home tests cover a regular global
  file, a broken symlink, a directory in an instruction slot, an existing
  skill directory with unrelated entries, a broken skill-root symlink, and an
  observed hardlinked `~/AGENTS.md`. Install/status/uninstall restores the
  prior objects, while uninstall refuses a post-install edit.
- **Limit** — prompt-source verification is direct for Grok and path/discovery
  verification is direct for the installed harness versions. Cross-compaction
  persistence and request-conditioned boot compilation remain separate
  questions; the rename only makes a project-specific or generated boot
  possible without aliasing the global source.

## 2026-08-11 — separate reviewer on-ramps from implementation journals

- **Trigger** — reviewer feedback found that long commit messages preserved the
  session's "did X, did Y" path at the expense of why the change exists and
  what a fresh reviewer needs before opening the diff.
- **Decision** — a non-trivial commit message now writes first for a fresh human
  reviewer: motivation, decision, outcome, and only the shortest orienting
  summary of what changed. A final pre-review revision targets one printed page
  or less without dropping a load-bearing decision or risk.
- **Durable detail** — worthwhile implementation chronology is condensed for
  publication under `topics/journals/` (or a plan's adjacent `journals/`);
  private or disposable traces stay in `tasks/journals/` or are discarded.
  `changelog/` remains release-facing rather than becoming the default
  implementation-log directory.
- **Onboarding contract** — a topic named at the front of a commit message must
  be self-contained for a fresh human reviewer before the diff. It cannot rely
  on the current session or on concepts that become clear only after reviewing
  the implementation.
- **Trace: large implementation** — a draft enumerating file edits and the
  order they happened is revised to motivation, governing design, outcome, and
  file-group coverage; only durable mechanics move to `topics/journals/`.
- **Trace: small correction** — a three-edit fix may name all three because the
  complete account is already shorter than indirection or a separate journal.
- **Trace: premature onboarding** — a linked topic that assumes the reader has
  seen new implementation terms fails the onboarding contract even when the
  commit message itself points to it correctly.
- **Limit** — one printed page is a revision target, not a mechanical line cap.
  Detail scales with scope; a trivial change may still describe every edit.

## 2026-08-11 — split protected policy into binding mains and clarification

- **Trigger** — YA's provider study records that Codex reconstructs the exact
  combined AGENTS snapshot across native compaction while ordinary tool reads
  remain compactable history. In one 103-compaction Sol trace, only 24
  boundaries were followed within 180 seconds by even a command mentioning
  `RESEARCH.md` or `RUNS.md`; that is an upper bound on immediate rereads, not
  evidence the packet survived. The same study notes the opposing cost: every
  protected byte displaces recent task context and can cause more compaction.
  See [YA's agent-context-injection topic](https://github.com/graehl/yepanywhere/blob/main/topics/agent-context-injection.md).
- **Decision** — `AGENTS.global.md`, `RUNS.md`, and `RESEARCH.md` are now
  compact binding mains. Each retains its governed-action trigger, action, and
  persistence span. Exact pre-compression text remains in the corresponding
  `.supplemental.md` file as optional slow-path clarification; the main wins on
  conflict and locates rare detail by exact heading.
- **Refresh model** — the unknown-capability fallback refreshes the compact main
  at the next governed action after compaction/resume. Model recollection and a
  once-per-session read do not discharge it. A boot-loaded harness/model/effort
  supplement may tune cadence only with a named packet, trigger, evidence,
  relaxation, and fallback. The decision surface is residency, observed
  retrieval/application, effort and request class, and miss cost versus token,
  latency, and displaced recent context.
- **Measured text cost** — relative to commit `15fa560`, the installed global
  plus this repo's project boot changed from 79,713 to 37,932 bytes (52.4%
  smaller). The global main changed 78,423 → 34,970 bytes; RUNS 31,535 →
  12,069; RESEARCH 45,183 → 16,075. The project boot grew 1,290 → 2,962
  bytes to state the empirical strategy and route cadence decisions to this
  topic.
- **Recovery check** — the AGENTS and RESEARCH supplemental bodies are
  byte-identical to their pre-compression sources. RUNS preserves every line
  and differs only by normalizing one trailing space on its “Long-running
  commands” heading; the exact old byte remains in Git. SHA-256: AGENTS
  `b8a43478a44a130be79e2164a960d1264710531f90a1235e1ddce9fdefb9b677`,
  normalized RUNS
  `2ff48e713486901448eb1918f114057af4aa090776202d05a37548cb5d84c60f`,
  RESEARCH
  `8b7dd64a551a5b10b35de1dd1c49513ec4e95ac90fdacba19afabfe02f07516c`.
  Every pre-compression global heading remains in the binding global main.
- **Trace: compacted long run** — the AGENTS trigger survives, and at the next
  launch/monitor/summary boundary it causes one current `RUNS.md` read. The
  ordinary wait path then reaches the atomic foreground announcement, detached
  launch rule, status check, and earned wait ladder from the main alone. It
  opens the supplemental watchdog section only for a rare external-nudge case.
- **Trace: protected packet** — a harness verified to reconstruct the exact
  current RUNS packet does not reread it after compaction. A model that merely
  says it remembers still rereads. A future evidence-backed Sol/effort profile
  may choose another cadence, but only if its override itself resides in the
  protected boot and supplies a fallback.
- **Trace: research result** — after compaction during an evaluation task, the
  next research boundary refreshes `RESEARCH.md`; result-sanity preview,
  strongest-cheap-baseline, attribution, significance, and exact eval-condition
  rules all remain in the main. A log-template ambiguity reaches the named
  supplemental section without making the whole supplement mandatory.
- **Trace: catastrophic action** — a dependency upgrade, destructive command,
  push, or wholesale replacement reaches the complete stop/gate record in
  `AGENTS.global.md`; no optional file is required to prevent the action.
- **Remaining gap** — a protected trigger cannot rely on a compactable
  supplement to define its own reload semantics. Commit `e0e3c6a` records a
  harness/model-profile boot compiler that installs the selected semantics into
  the harness's authoritative AGENTS world-state, with reversible default-slot,
  explicit-path, and just-in-time activation modes. YA commit `1982fe5d`
  records the provider-side boundary. This is accepted direction, not an
  implementation.
- **Status** — trace-simulation and exact recovery checks pass. The user's long
  Sol session produced few behavioral complaints, but neither that observation
  nor the traces are an outcome ablation; optimal packet size and cadence remain
  unmeasured by model, harness, effort, project, and request class.

## 2026-08-11 — keep unrelated project seeds outside topics

- **Trigger** — the user sometimes wants a clever or fun possible-project idea
  preserved in this repository without committing to build it. Putting those
  seeds in `topics/` would make topic search return material that does not
  govern the agents project.
- **Decision** — tracked `ideas/<slug>.md` files hold one self-contained seed
  each. `ideas/README.md` defines a minimal status/date form and makes presence
  explicitly non-authorizing. The project boot carries only the concrete save
  trigger; ordinary sessions do not scan the directory.
- **Nearest-README fallback** — global project-entry guidance now reads the
  closest `README.md` on demand when an unfamiliar subtree's purpose,
  placement, or conventions remain unclear. It does not turn every README into
  startup context or let prose override scoped instruction files. This keeps a
  subdirectory's own README primary without requiring a protected copy of its
  full convention.
- **Trace: save** — “save this unrelated idea here” creates one idea seed, not a
  topic, task, gap, queue item, or implementation plan.
- **Trace: project relevance** — a proposed change to this instruction corpus
  still lands in the governing topic because it affects this repository; the
  mere fact that it began as an idea does not route it to `ideas/`.
- **Trace: ambiguous subtree** — an agent reaches an unfamiliar directory with
  no explicit routing rule and is unsure what belongs there. It reads the
  nearest ancestor README before inventing a category; it does not recursively
  load unrelated READMEs elsewhere in the repository.
- **Trace: promotion** — an explicit decision to build establishes the new
  project/topic source of truth, then removes the seed with a destination in
  the commit message. The seed never silently becomes authorization to act.
- **Status** — user-directed repository convention; no outcome measurement is
  needed beyond whether future topic search remains project-relevant.

## 2026-08-11 — trust YA-recorded launch identity

- **Trigger** — YA's wrapper-lifetime provider host has an unambiguous launch
  boundary where it knows the harness route plus the selected initial model and
  effort. Re-deriving those facts from provider transcripts spends work and can
  fail even though the launcher already supplied the answer.
- **Decision** — YA-owned `YEP_AGENT_HARNESS`, `YEP_AGENT_INITIAL_MODEL`, and
  `YEP_AGENT_INITIAL_EFFORT` are authoritative when present;
  `AGENTCTL_SESSION_ID` retains the same trust-if-present treatment. Model and
  effort are explicitly initial-launch facts because either can change during
  a live session. Provider-log discovery remains the fallback for absent
  values, not a verification pass over present ones.
- **Trace: marked launch** — a YA Claude Gateway worker starts with harness
  `claude`, model `gpt-5.6-sol`, and effort `high`; the agent routes Claude and
  Sol supplements directly without reading its transcript.
- **Trace: unmarked direct launch** — a hand-launched Codex process has no YA
  model marker, so the Codex supplement reads the rollout id exactly as before.
- **Trace: live model switch** — a session changes model after startup; the
  initial-model marker remains launch history and is not reported as the
  current model.
- **Status** — user-directed; YA's worker and remote-environment tests cover
  marker replacement and propagation. Behavioral effect remains unmeasured.

## 2026-08-11 — make resume scope-aware

- **Trigger** — after repeated compactions, the `hi` skill was invoked as if
  compaction itself were a new session. Its old procedure privileged a
  project-root session snapshot, asked whether to continue, and could create a
  false pause inside already-authorized work. The matching manual save ritual
  was no longer used, so those snapshots were not reliably maintained.
- **Decision** — `/hi` is an explicit recovery operation, never a
  post-compaction ritual. A named resume follows its named scope. A bare `/hi`
  may inspect `tasks/ROOT` as a possibly stale discovery hint, then reconciles
  it with live state. Current work maintains its already-known handoff rather
  than whichever task ROOT names. The dedicated save skill and privileged
  project-root snapshot convention retire; `topics/handoffs.md` owns general
  working-handoff guidance.
- **Landing classifier** — incomplete repository truth goes to the project's
  gap/tactical convention; an uncommitted nice-to-have goes to its owning
  topic's candidate-improvement or Sketches section; private active-work state
  with no known handoff may use `tasks/auto-handoff-<slug>.md`. ROOT selects
  none of these for current work.
- **Trace: compacted active work** — the skill detects that it has neither an
  explicit `/hi` nor a resume request, performs no discovery or prompt, and
  lets the authorized work continue under the binding post-compaction refresh
  rules.
- **Trace: bare recovery with stale ROOT** — `/hi` reads ROOT first, compares
  its target with dirty files, recent commits, active sessions, and recent task
  state, then reports a material discrepancy rather than forcing the live work
  into ROOT's scope.
- **Trace: named recovery** — a request naming a handoff or task reads that
  artifact and live evidence without consulting ROOT merely because it exists.
- **Trace: maintenance cadence** — a significant boundary, direction change,
  completed blocker, pause, or finish makes a known handoff truthful again;
  routine edit/build/test cycles do not interleave handoff writes.
- **Goal header** — when handed-off work remains inside an unsatisfied formal
  goal loop, its governing `/goal X` is the first line and remaining scope
  follows. A handoff may declare the same header when a checkable goal would
  usefully govern continuation. On resume, that first line has exactly the
  semantics of a separate user turn immediately preceding the rest of the
  handoff; later or “after” work may therefore use the provider's ordinary
  goal/plan retention. No separate handoff schema or future YA bridge is a
  prerequisite. Merely authoring the stored handoff still starts no work.
- **Retirement mechanism** — installer status exposes a managed skill whose
  source disappeared. Reinstall restores the recorded pre-install target and
  archives the retired record, avoiding stale broken harness aliases.
- **Status** — user-directed. Scenario traces and installer tests pass; no live
  post-compaction outcome comparison has yet measured whether false `/hi`
  invocations disappear.

## 2026-08-11 — Codex outer output budget hid a project amendment

- **Incident** — `gpt-5.6-sol` at `xhigh`, Codex session
  `019ff32e-d080-7753-b021-1bfc10996d96`, combined project instructions,
  user/harness supplements, vocabulary, and a large takeover handoff in one
  `functions.exec` call. The nested command requested 50,000 output tokens;
  its source output was about 141,135 tokens. The outer call used its default
  and reduced the roughly 50,028-token nested result to 10,000 tokens, keeping
  head and tail and visibly eliding 40,028 middle tokens. Sol followed up on
  several files but omitted `AGENTS.local.md` until the user prompted an
  instruction-layout audit.
- **Position** — the outer elision marker began at byte 20,129 of the
  40,158-byte model-visible result, about byte 19,723 inside the first
  57,728-byte project `AGENTS.md`. The following `AGENTS.local.md` therefore
  lay outside the retained head. Current tool-count measurements put optional
  `AGENTS.supplemental.md` at 19,699 tokens (9,699 over the default ceiling),
  `RESEARCH.supplemental.md` at 11,375 (1,375 over), and
  `RUNS.supplemental.md` at 7,935 (2,065 under). Every other individually read
  root AGENTS harness/model/user supplement is below 4,100 tokens.
  Harness-injected files are not this tool-read path.
- **Decision** — `AGENTS.codex.md` records the harness mechanic: the outer and
  nested budgets are independent, the unqualified outer default is 10,000
  tokens, and a truncation notice means the read is incomplete. This is one
  harness fact, not a general attempt to guard every basic operation. The
  user's governing judgment is that a typical task relies on roughly 1000
  little steps of similar difficulty and cannot guard each with 4 additional
  simple steps.
- **Packet reorganization** — on 2026-08-12 the user chose canonical
  condition-routed directories rather than the three supplemental monoliths.
  After merging each compact main section with its matching detail and
  removing stale conflicts, the largest independent reads are 7,446 tokens
  (`AGENTS/change-delivery.md`), 6,074 (`RESEARCH/artifacts.md`), and 4,968
  (`RUNS/monitoring.md`); the RESEARCH and RUNS routers are 486 and 385. This is
  a document-boundary mitigation, not an added confirmation step for every
  tool read. The editing representation and reachability test are recorded in
  `topics/editing-long-docs.md`.
- **Reconciliation** — the packet pass did not blindly preserve stale detail.
  It removed the old RUNS claim that uncontradicted plans, all project edits,
  and standard Git actions were implicitly authorized; removed timestamp-based
  ownership guesses and automatic `.gitignore` mutation from research commit
  advice; generalized one project-specific retraining log example and eval
  script interface; and reconciled significance decoration with the current
  binding default.
- **Trace: newly wired result after compaction** — the injected global route
  survives and names `RESEARCH/evidence.md` directly. Its 2,837-token read
  supplies result-sanity, split, significance, and eval-condition rules without
  first recovering an optional 11,375-token supplemental.
- **Trace: short GPU import path** — `python tool.py --help` may import Torch
  even though it is not a long job. The global condition now routes to the
  2,068-token `RUNS/resources.md`; the former long-running-only route would not
  reliably have fired.
- **Trace: tracked session-outliving GPU job** — resource allocation, durable
  provenance, and monitoring all apply, so the agent reads three separate
  packets. Total content is similar to the former combined policy, but no
  individual result exceeds 4,968 tokens and a partial read cannot hide a
  later packet in the middle.
- **Trace: paper-only update** — a research paper/log/result-table edit reaches
  the 6,074-token `RESEARCH/artifacts.md` and does not load evidence, judgment,
  direction, or workflow packets unless their separate cues also occur.
- **Trace: ordinary short read** — a required file comfortably below the
  smaller active budget is read once; the rule adds no confirmation ritual.
- **Trace: oversized nested result** — `exec_command.max_output_tokens` is
  50,000 while outer `functions.exec` remains unqualified. A 20,000-token
  required read visibly truncates at the outer default, so the agent uses a
  separate call or bounded ranges rather than treating nested success as EOF.
- **Trace: requested outer budget still capped** — a pragma requests more than
  10,000 but policy supplies less than the output. The warning/elision clause,
  not the nominal request, determines that the read remains incomplete.
- **Trace: other harness** — Claude or another harness does not inherit a
  numeric Codex limit; its behavior stays unclaimed until directly measured.
- **Residual** — recurrence probability, size/position boundary effects,
  urgency-prefix effects, any larger requested outer ceiling, and comparable
  behavior in other harnesses are unmeasured. The committed gap
  `gaps/sol-codex-truncated-required-file-reads.md` retains that question; a
  local monthly `at/` activation reevaluates the current measurement without
  presuming that further mitigation is worthwhile.

## 2026-08-12 — preserve serving advisor identity in handoffs

- **Trigger** — user-directed. A durable advisor/oracle co-session is an
  accumulated collaborator, not an interchangeable fresh review. Its serving
  provider session is part of the resumable work state even when semantic
  notes and an address file also exist.
- **Decision** — every handoff relying on such a co-session opens, immediately
  after an optional `/goal X`, with one repeatable `Incumbent advisor session:`
  line per serving advisor. The line names role/scope, harness, verified
  canonical resumable id, and durable address when available. One-shot
  subagents and fresh-per-review sessions are excluded.
- **Trace: goal-governed research** — `/goal finish the comparison` remains the
  first line and keeps its separate-turn semantics. The incumbent program
  advisor line follows it, so a successor resumes the same advisor before
  interpreting the remaining handoff.
- **Trace: advisor replacement** — the object session deliberately archives and
  replaces an advisor. The handoff and `session.local.md` change together; the
  old id cannot silently retain incumbent status.
- **Trace: ordinary delegation** — a disposable review leaf contributes a
  result but is not expected to accumulate state, so it adds no header and no
  handoff ceremony.
- **Failure handling** — recover the real provider id when possible and never
  invent one. If no canonical id is recoverable, the handoff states that fact
  and preserves the best durable address; replacement remains a lifecycle
  decision rather than an accidental fresh start.

## 2026-08-12 — recover generic run invariants from a project boot

- **Trigger** — the draft research repository had accumulated generic RUNS
  rules alongside narrow Qwen/LoRA/MT defaults in one project boot. The user
  directed a claim-by-claim migration: generic research/run policy is replaced
  by the global packet set (or a vendored fallback), while evidence scoped to
  the original small-open-weight MT adaptation sprint stays behind concrete
  project cues. No new experiment was authorized or needed for classification.
- **Generic improvements retained** — two draft rules survived comparison as
  useful for runs generally: preflight every filesystem a substantial run will
  write (outputs, checkpoints, caches, and temp), and represent multi-stage
  workflows as durable atomic run records with runtime estimates when useful.
  `RUNS.md` now routes the storage condition; `RUNS/resources.md` owns the
  preflight; `RUNS/provenance.md` owns stage boundaries and estimates.
- **Trace: CPU data build** — a non-GPU corpus build writes a large cache and
  temp tree. The storage cue reaches resources even though the accelerator cue
  does not, preventing a root-volume failure without loading monitoring.
- **Trace: train/decode/score chain** — separate tracked records expose which
  stage failed and permit selective restart. A purely mechanical decode may be
  prequeued; a score-dependent choice waits for interpretation.
- **Trace: unrelated PII paper** — generic RESEARCH/RUNS remains applicable,
  but Qwen batch sizes, MT prompt formats, LoRA checkpoint anecdotes, and
  TRT-LLM blend mechanics do not load unless their project cue matches.
- **Read cost** — the router grew 104 bytes; resources grew 1,022 bytes and
  provenance 941 bytes. The largest changed packet remains below the measured
  Codex default complete-result ceiling. Behavioral benefit remains assumed;
  the user explicitly chose judgment and trace simulation rather than new
  experimental validation for this migration.

## 2026-08-12 — logical advisor continuity and handoff repair

- **Trigger** — user-directed design and implementation. A serving advisor is
  one incarnation of a durable program relationship, not the relationship
  itself. Resume failure, failed compaction, model migration, or a deliberate
  fresh-per-consult policy must preserve the accumulated assessment and its
  outstanding requests. A handoff-taking worker should also be able to ask
  that advisor once to repair important context the handing-off session omitted.
- **State ownership** — `metadata.md` owns logical identity, program
  binding/scope, exact title, generation, restart prompt, and policies;
  `notes.md` owns semantic assessment, program progress, and ranked
  want-to-sees; `docs/state.md` owns only the document cursor; `intake.md` owns
  packet/memo deduplication; `session.local.md` alone projects the current
  session/model/effort. Logical id, generation, and integrity watermarks are
  the only deliberate cross-file projections. Cold session archives may repair
  debt but ordinary reboot cannot require pre-watermark replay.
- **PII-advisor audit** — the existing PII research advisor was resumed and
  asked to challenge the generic scheme before authorship. Its consequential
  additions were generation fencing against split brain/ABA resurrection,
  explicit program-site/title choice, a literal stored restart prompt,
  append-only intake provenance, and stable ranked want-to-see ids with closure
  criteria. Its current local address also supplied a real successful check of
  the new single-command session-id comparison; that check does not claim
  provider resumability by itself.
- **Trace: continuous migration/restart** — a resumable legacy advisor lacks
  metadata but has usable notes and document state. The worker first asks that
  advisor for scope, progress assessment, and ranked wants, repairs in place,
  and retains the incumbent. An unresumable successor preserves logical id,
  folds contiguous debt, fences and increments the generation, loads the
  durable bundle with the literal restart prompt, and publishes its address
  only after validating the binding. Schema age alone never destroys context.
- **Trace: exact retry and double worker** — the same intake id/revision,
  packet digest, and semantic watermark returns the cached memo. A retry from a
  later completed successor is harmless; only live ownership evidence raises a
  double-agent concern. A changed digest under the same revision is reconciled
  or deliberately revised rather than being mistaken for the prior packet.
- **Trace catch: repaired handoff changed its hash** — the first draft left a
  pending intake line in place after advisor-recommended edits. Those edits
  changed the file digest, so the next worker would see a conflicting retry.
  The final contract transitions the line to `Advisor intake completed`,
  recording the reviewed pre-repair digest and memo; another review requires a
  deliberate new revision. A crash before this transition remains safe because
  an exact retry returns the cached memo.
- **Trace: advice authority** — a verifiable need-to-know omission inside the
  authorized scope is accepted as a repair; a non-contradictory adjacent fact
  is accepted with calibrated confidence; attached next work stays advisory;
  and a material contradiction or rescope is marked tentative and sent to the
  user without blocking unrelated safe work. The advisor cannot widen worker
  authorization by describing the broader program.
- **Trace: interaction close** — continuous policy receives a conclude message,
  folds documents/transcript/intake, updates progress and wants, returns a
  verifiable receipt, releases ownership, and remains resumable. Fresh-per-
  consult additionally fences the generation and removes the local incumbent
  projection after receipt verification. A hung advisor gets resume/close
  recovery first; a worker may fold only verifiable contiguous material and
  cannot invent assessment or close an unproven want.
- **Status** — user-approved and trace-simulated; behavioral benefit remains
  `assumed`. The PII advisor migration is the first intended live reboot test.

## 2026-08-12 — advisor guards become advisory evidence, not gates

- **User correction** — the first logical-continuity contract overfit the
  “only get advice once” goal into an exact `(intake id, fingerprint, semantic
  watermark)` transaction. It required pending/completed handoff transitions
  and treated a changed digest under one intake revision as conflicting input.
  The user judged that a continuous advisor remembering previous starts is
  enough to raise possible redundancy, and explicitly prioritized useful
  imperfect compliance over refusal caused by imperfect guards.
- **Superseding decision** — the stable intake id is now a continuity cue, not
  a one-shot gate. A matching fingerprint encourages a cached recap; changed
  handoff or program state gets a stated fresh/delta response. Fingerprints,
  watermarks, receipts, and optional provenance diagnose what happened but do
  not suppress advice or demand revision ceremony. The worker need not mutate
  the handoff through a pending/completed state machine.
- **Residual hard boundary** — an uncertain or competing lifecycle generation
  still cannot safely write/merge continuity state automatically. It can
  inspect and advise read-only with explicit uncertainty, naming the competing
  state and giving the user a select/fence/proceed path. Thus even the write
  guard cannot end only in refusal.
- **Trace: modified handoff** — worker B presents the same intake id after
  worker A or the user edited the handoff. The advisor says it saw the prior
  attempt, identifies the meaningful delta if any, and recaps or refreshes its
  advice. It neither rejects the packet nor requires a new revision id.
- **Trace: imperfect ledger/receipt** — a digest is unavailable or closure
  updates notes but misses an optional intake field. The advisor records
  `unavailable` or returns a partial-closure receipt, preserves remaining debt,
  and still supplies useful advice plus recovery choices. No optional
  bookkeeping condition becomes a user-attention dead end.
- **Cost model** — keep cheap identity/generation projection, one Bash session-
  id check, stable intake id, and visible provenance. Additional integrity
  evidence earns its execution and prompt cost only by helping diagnose a
  concrete mismatch; it is not correctness theater required before advising.

## 2026-08-12 — separate broker and provider advisor identities

- **Live catch** — the PII advisor migration exposed two valid identifiers:
  YA's canonical public session id, used in URLs and worker-facing continuity,
  and a distinct Codex provider resume id visible in the serving transcript.
  Calling either one the sole "canonical resumable id" made a locally correct
  check capable of validating the wrong surface.
- **Decision** — `session.local.md` records both when they differ. Handoffs and
  the one-command check use the broker's canonical public id; provider-native
  handles remain transport detail in the address. An unbrokered provider may
  use the same value for both. Missing provider evidence remains explicit and
  does not suppress read-only advice.
- **Cost/trace** — this adds one local metadata line only when useful. A worker
  resumes the YA URL from the handoff while the advisor or recovery path can
  still reach the Codex incarnation. A stale or missing backend handle lowers
  resumability confidence and offers recovery choices; it does not invalidate
  the public session or turn the identity check into an advice gate.

## 2026-08-12 — canonical advisor id is the harness resume id

- **User correction** — YA session URLs already end in the durable harness
  resume id. The prior entry's generic phrase "broker public id" was too loose:
  a public alias is not automatically canonical, and another backend may defer
  canonical-id or redirect support for implementation reasons.
- **Superseding decision** — handoffs and `Session ID` use the canonical
  durable harness resume id. `session.local.md` separately records the public
  URL/address and any provider-native handle. When canonicalization is not yet
  implemented, preserve the address and state that the id is unavailable; do
  not guess or block useful advice.

## 2026-08-12 — persistent advisors still close consultations

- **User requirement** — ending one consultation must be visible and timestamped
  even when the serving session deliberately remains persistent.
- **Decision/cost** — `session.local.md` gains consultation state and end-time
  fields and is written last at close. `closed-idle` preserves the incumbent;
  `partial-idle` preserves named debt. The file's mtime, or the latest mtime
  among advisor files covered by the receipt, is sufficient cheap timestamp
  evidence; no separate transaction log or forced session termination is
  required.

## 2026-08-12 — advisor interactions carry a return address

- **User requirement** — use one simple origin prefix at interaction open and
  a matching sign-off, not the repeated harness boilerplate that warns
  subagent messages cannot carry user authorization.
- **Decision/cost** — the envelope records requester harness, canonical durable
  session id, and interaction id once; later turns inherit it. Sign-off closes
  the interaction while leaving a persistent advisor resumable, and preserves
  an address for a labeled material correction or emergency. The two short
  lines are provenance only: no authentication or authorization inference.

## 2026-08-12 — advisor standing is not supervisory authority

- **User observation** — a PII worker appeared unusually deferential to its
  advisor. The advisor's criticisms may have deserved acceptance because their
  factual flaws were verifiable, but the advisor was never intended to impose
  hard task requirements merely through objections or ranked requests.
- **Decision** — validated metadata/charter is sufficient user-transitive
  standing for consultation and advisor-owned state maintenance. It does not
  require signed authorization and does not make the advisor a supervisor.
  Want-to-sees normally state evidence needed for the advisor's confidence;
  only a cited user/governing artifact turns one into a worker gate.
- **Compression** — replace per-turn ritual with four questions only at a
  material boundary: evidence, fact-versus-advice, conflict with governing
  state, and clarification-versus-new-gate/rescope. Apply the evidence side
  symmetrically to worker and advisor; keep authority anchored in the user and
  governing artifacts.

## 2026-08-12 — working-agent envelope scopes advisor skepticism

- **User direction** — advisor interactions opened by an object worker carry a
  one-time `[from working-agent <harness> <session>; interaction <id>]` and a
  matching sign-off. The tag tells the advisor that goal/result/intent
  interpretations may have self-reinforced and warrant explicit skepticism;
  it also leaves a return address for a post-sign-off emergency notification.
- **Correction while drafting** — do not extend that skepticism to routine
  factual updates such as “the user has since said X instead.” Those receive
  ordinary/default skepticism and are normally accepted. The source session
  makes transcript verification possible when an actual material conflict
  independently calls for the usual cheap check; it does not impose a proof
  burden or introduce signed-message paranoia.

## 2026-08-12 — advisor requester origins remain serial

- **User direction** — serial consultation is the expected case. A surprising
  second entrant should not be silently merged with the open requester; the
  advisor names its confusion and asks the entrant for its own origin prefix,
  while retaining safe provisional usefulness.
- **Stale close** — on the next advisor activation, an interaction inactive for
  more than 24 hours without sign-off receives an explicit advisor-authored
  synthetic sign-off. The intake ledger labels it synthetic rather than
  forging requester provenance, and a later return starts a new envelope.

## 2026-08-12 — interaction ids are best-effort serials

- **User decision** — advisors honor the interaction serial by default, while
  making no absolute uniqueness or monotonicity claim. A requester should not
  intentionally assign one id to two distinct interactions within 24 hours.
- **Failure handling** — reuse inside the window presumptively means
  continuation/retry. Origin, timestamp, digest, and intake history can expose
  ambiguity; the advisor asks for clarification and still gives safe useful
  advice instead of rejecting the interaction.
- **No purposeful-reuse exception yet** — after real or synthetic sign-off,
  “one more thing” receives a new interaction id. It may refer to the earlier
  context naturally; no special link field or syntax is required.

## 2026-08-12 — advisor brackets delimit a multi-turn interaction

- **User clarification** — opening and sign-off brackets are not an atomic-turn
  wrapper. They may share one requester turn or appear on different requester
  turns; every requester/advisor back-and-forth turn between them inherits the
  open interaction id.
- **Trace** — a one-question consult carries both brackets and closes normally.
  A rebuttal exchange opens on turn one, continues without repeated prefixes,
  and signs off on turn four. A signed-off “one more thing” still starts a new
  id, while an unsigned interaction inactive for more than 24 hours retains the
  existing synthetic-close rule.

## 2026-08-12 — advisor remembers accidental peer resurrection

- **User direction** — in a metadata-governed program, the advisor may notice
  an accidental second session with similar responsibility, including one
  revived by a YA heartbeat. It should tell the second about the established
  first session, retain the false start's harness/session id and provider log
  location, and disclose that record to the incumbent at its next consultation
  rather than interrupting it solely for bookkeeping.
- **Boundary** — this is supplemental to ordinary `agentctl active` and lease
  conflict awareness. It does not authorize silent state merging, fencing, or
  treating advisor inference as a live resource lock. A companion `agentctl`
  sketch keeps foreign-worker activity machine-scoped and ultimately qualifies
  each host with its claimed paths/resources; a whole-host wildcard is only a
  possible coarse first stage.
- **Trace** — a heartbeat resurrects worker B while worker A still owns the
  program. The advisor identifies A to B and records B's canonical session id
  plus JSONL location. A is not disturbed; at its next consultation it receives
  the record and can inspect whether B changed remote state. If no live overlap
  evidence exists, the advisor records uncertainty and supplies no fence.
- **Trace: legitimate parallel work** — two workers share a broad program name
  but their live item/path claims are disjoint, or metadata does not establish
  which is accidental. The advisor does not manufacture an incumbent/false-
  start ordering; ordinary scope coordination continues.
- **Trace: unreachable remote** — a fleet query cannot reach one AWS worker.
  Its machine-local state reports `unknown`, so neither `agentctl` nor the
  advisor treats the resource as clear. A previously observed false start may
  still be disclosed later as continuity evidence, without becoming a live
  lock claim.

## 2026-08-12 — every advisor sign-off checkpoints affected state

- **User correction** — full closure was keyed only to the prose command
  `Conclude advisor interaction ...`; a bare bracketed sign-off merely closed
  the requester side. Sign-off itself must trigger a continuity checkpoint.
  Per-turn state rewrites would be premature and distracting, though an advisor
  may checkpoint early when a meaningful milestone warrants it.
- **Decision** — after answering the final requester turn, every real or
  synthetic sign-off updates intake/fold/closure state and reconciles every
  notes, document, or metadata artifact the interaction actually made stale.
  Unaffected files need not be rewritten. Failure to finish safely yields a
  `partial-idle` projection and partial closure receipt rather than a false
  clean close.
- **Trace** — a one-turn read-only question carries both brackets and changes no
  program assessment: intake/fold and `session.local.md` still close, while
  metadata and document state remain untouched. A four-turn exchange changes a
  ranked want-to-see: sign-off reconciles notes, intake, fold watermark, and the
  final projection. A collision prevents safe notes replacement: sign-off
  records the completed pieces and returns `partial-idle` with the named debt.

## 2026-08-12 — advisor interaction grain and explicit shutdown

- **User refinement** — a consultation covers one coherent bundle of results,
  claims, or decisions that a worker has chosen to submit for consideration,
  not mechanically each atomic result. Its clarification, rebuttal, and related
  evidence may span several turns before one sign-off.
- **Lifecycle split** — routine sign-off runs the mandatory affected-state
  checkpoint and retains a continuous incumbent. The exact rare directive
  `Shutdown advisor` instead retires the serving incarnation before an
  intentionally fresh boot: save and validate the full reboot bundle, mark the
  current generation `no-incumbent`, remove its current-session projection, and
  let the successor increment the generation. A working agent needs explicit
  user or metadata-policy authority; the user may issue it directly.
- **Trace: evolving bundle** — a worker submits a result table, answers two
  advisor questions, and supplies one correcting row. All remain one
  interaction; only the final requester turn signs off, then the advisor
  checkpoints affected state and remains the incumbent.
- **Trace: later distinct bundle** — the same worker later submits a new model
  comparison. It opens a new interaction id rather than silently extending the
  closed consultation; the earlier compact assessment remains context.
- **Trace: intentional fresh advisor** — the user sends `Shutdown advisor`.
  The incumbent folds all available debt, validates metadata/notes/docs/intake,
  marks `no-incumbent`, records its receipt, and removes `session.local.md`.
  A heartbeat resurrection cannot write; a fresh boot advances the generation.
- **Trace: partial save** — notes replacement collides during shutdown. The
  advisor retains its incumbent projection and returns `shutdown incomplete`
  with debt, so no worker mistakes a partly saved state for restart-ready.
- **Trace: post-fence cleanup failure** — final metadata replacement succeeds
  but removing `session.local.md` fails. The old generation remains fenced,
  returns `shutdown incomplete`, and names the stale projection for recovery;
  it never reactivates metadata merely to make the transaction look atomic.

## 2026-08-12 — advisor learns working documents and live handoffs

- **User requirement** — an advisor-governed working session consults the
  advisor when it introduces new working documents. Starting a new live
  handoff scope is also communicated, but handoffs are a distinct class rather
  than another working/followed document.
- **Timing rationale** — notification does not fire on file creation, first
  touch, or first line. It fires once the intended v1 or later topology change
  is coherent: prompt delivery can earn useful role/scope feedback while edits
  are cheap, and the hard latest boundary before session end/transfer prevents
  forgetting. Brief deferral and bundling remain allowed.
- **Decision** — packet topology now has three independent fields: working-
  document changes, live-handoff changes, and followed-document changes. The
  first informs and lets the advisor decide whether future deltas matter; the
  second updates a repeatable metadata scope/path registry; only the third
  changes `docs/state.md`. A topology-only notification is a `tell`.
- **Trace: new evolving plan** — a worker completes the intended v1 of a
  human-readable research plan that will govern several result decisions. It
  tells the advisor of the path and role; the advisor elects to add it to the
  followed set. Starting the file did not prematurely interrupt drafting.
- **Trace: one-off evidence** — a worker emits a static adjudication receipt.
  It reports the artifact as evidence, not a working-document topology change,
  and the advisor does not grow its followed set.
- **Trace: new live handoff** — a large session completes a private handoff for
  a named scope. The worker tells the advisor; metadata records scope/path,
  while `docs/state.md` stays unchanged. A separate followed-document change is
  needed if the advisor should track its contents, as the PII advisor
  deliberately did.
- **Trace: no handoff** — a small session has no handoff. Advisor consultation
  proceeds with `Live-handoff changes: none`; no file or metadata entry is
  invented merely to satisfy the protocol.
- **Trace: rename and retirement** — a handoff moves or ceases to govern work.
  The worker reports the completed old/new scope/path or retirement before
  ending; the advisor replaces/removes the metadata entry without interpreting
  it as program rescope or editing the handoff.

## 2026-08-12 — compiled boot as an advisor compaction boundary

- **Dormant sketch** — a long-running advisor is a strong candidate for the
  proposed compiled-AGENTS facility because exact charter, scope,
  authorization/epistemic stance, and restart policy should survive repeated
  compaction. The authoritative sources remain metadata and charter files; the
  compiled profile is a generated, input-hashed snapshot rather than another
  policy owner.
- **Trace: ordinary progress** — a new result changes program assessment,
  ranked want-to-sees, intake history, or the document cursor. The advisor
  checkpoints its continuity bundle and continues in the same serving session;
  recompiling policy or restarting would spend context for no semantic gain.
- **Trace: material scope change** — the declared program scope or charter
  policy changes enough that the old protected boot would steer differently.
  Its manifest becomes stale; the program is advised to recompile and perform
  a generation-fenced succession from the validated continuity bundle. Minor
  clarification does not force churn. This is not binding until the compiler
  and cross-compaction behavior exist and are tested.

## 2026-08-12 — first end-to-end advisor close and raw YA dispatch

- **Observed interaction** — worker session
  `019ff3b5-da27-7fd0-9ffc-08ee9d6c0d47` submitted one 298-word Korean/R2
  bundle with a sign-off envelope to incumbent advisor session
  `019febc7-07f8-7162-8306-d699ff33508f`. The advisor returned a substantive
  correction, installed and committed its durable state, projected
  `closed-idle`, and supplied a receipt that the worker verified.
- **Local HTTP boundary worked fail-closed** — the worker's first raw POST at
  04:23:27Z omitted YA's required local-write header and returned `Missing
  required header`; the advisor transcript shows no turn start from it. The
  worker searched the installed YA distribution for that exact error, resent
  the unchanged packet at 04:23:44Z with `X-Yep-Anywhere: true`, and the
  advisor task began at 04:23:45Z. Transport failure therefore neither opened
  an intake nor duplicated the interaction.
- **Unexpected control-path capability** — the worker did not operate YA's
  JavaScript UI. It inferred `/api/sessions/<id>/messages` directly from the YA
  URL/session id, used `curl`, and polled `/api/sessions/<id>/process` until
  completion. No first-class agent session-control tool was present. Ambient
  YA vocabulary from the global instruction corpus is the best current
  explanation for the direct guess, but the trace does not prove that causal
  source. It does disprove the prior expectation that an agent was unlikely to
  turn a YA URL into effective session control.
- **Elapsed-time calibration** — the delivered advisor turn ran from
  04:23:45Z to 04:40:03Z (16m18s). Compaction occurred at 04:37:29Z, after
  13m44s, leaving about 2m33s afterward. The total includes charter/protocol
  reload, recovery of roughly 1,100 lines of compact notes, followed-document
  and handoff drift reconciliation, direct Korean/R2 evidence inspection, a
  substantive estimand/decision-rule correction, state checkpointing, and a
  commit. It is evidence that this close was nontrivial, not that the close
  protocol itself intrinsically costs 16 minutes. Unknown starting proximity
  to compaction prevents attributing even the post-compaction delay cleanly.
- **Continuity stress result** — notes were atomically installed and intake
  closure was being recorded before compaction. After reconstruction, the
  advisor reread current policy/ownership/state, completed the transport
  projection and verification, committed the durable bundle, and returned the
  receipt. Logical continuity survived a mid-close compaction; whether a
  warmed, no-drift close is lightweight remains unmeasured.

## 2026-08-12 — candidate designs leave routine guidance

- **User requirement** — topic documents that agents read for current
  governance or guidance should not mix in dormant sketches. Use an adjacent
  `topicname.sketches.md` companion, with a short pointer from the decision
  surface when discoverability matters.
- **Routing decision** — `.sketches.md` joins the unloaded companion vocabulary.
  It is read when exploring future work, reconsidering a named candidate, or
  explicitly asked about sketches; presence alone does not activate guidance.
  Promotion means moving the binding contract into the main topic or an
  implementation plan.
- **Migration trace** — the six guidance topics with explicit sketch sections
  (`agentctl`, `almanac`, `glossary`, `handoffs`,
  `user-authorization-attestation`, and `web-digest`) retain current contracts
  in their main files and move candidate bodies into adjacent companions.
  Glossary regeneration and web-digest routing exclude the new suffix so it is
  neither indexed as an independent topic nor loaded into routine web context.

## 2026-08-12 — evidence-first paper drafting and advisor review

- **User-defined workflow** — a research program first keeps competing,
  strength-ranked publication cases in `paper-proposals.md`; developed cases
  may split into taxonomy-named cards, and a selected case promotes to a
  working draft while its proposal freezes as the candid selection record.
  The form is chosen only after assessing effect size, uncertainty, matched
  simple-practitioner baselines, cost, public-data, scenario, and model-access
  scope. Manuscript mechanics remain an explicitly untested sketch.
- **Advisor routing** — paper proposal, draft, handout, and progress-report
  checks are artifact-conditioned capabilities of a full research advisor, not
  reduced advisor types. The program advisor is the default. An explicitly
  requested draft-scoped advisor still loads the standard charter and durable
  startup bundle, uses a manually selected followed set, and owns separate
  state at the already-defined paper path. Paper-work handoffs identify every
  advisor on which they rely.
- **Trace: weak result** — an intervention has a promising point estimate but
  no uncertainty estimate and has not faced the best cheap public-data
  baseline. Literal application marks the headline case unsupported and
  redirects attention to an empirical audit, failure atlas, or `credible-if`
  proposal. It does not manufacture significance by changing the story.
- **Trace: real advance** — a stable, practically material gain beats the
  matched practitioner baseline in the named cost and access regime. The same
  evidence-ceiling rule permits a headline-result proposal; it does not force
  every program into a defensive audit form.
- **Trace: promotion** — one candidate accumulates a substantial skeleton and
  becomes selected. Its full card moves out of the comparative index, then
  freezes and links to the new working draft. The proposal remains the
  selection rationale while the draft becomes the sole evolving narrative.
- **Trace: advisor scope** — an ordinary paper-review request reaches the
  program advisor with its full prior context. A user-requested draft-only
  advisor receives the same standard competence plus its manually chosen
  program evidence, without writing the program advisor's bundle or requiring
  another directory convention. A narrow copyedit may disclaim a full evidence
  audit, while still surfacing a materially misleading claim it encounters.
- **Trace: cold-reader artifacts** — a third progress handout is mostly a run
  chronology with internal checkpoint names and unlabeled tables. The
  handout/progress rules reorganize it around the current claim and decision,
  link the glossary, define first-use jargon, and make tables self-decoding.
  Merely prepending an executive summary fails; a mutable handout may be
  rewritten, while a disseminated dated progress report remains frozen.
- **Trace: attraction signal** — a representative privacy failure or actual
  released label set may communicate the supported contribution directly. A
  charged “safety” label that could imply a broader guarantee receives a short
  footnote naming the mismatch. An evocative crime example unrepresentative of
  the measured population is removed rather than rescued by a disclaimer.
- **Status** — user-specified and trace-simulated; behavioral usefulness and
  the manuscript mechanics remain unmeasured.

## 2026-08-12 — shared technical writing and reconciled progress reports

- **User-defined split** — `technical-writing` owns the shared cold-reader,
  whole-document synthesis, terminology, evidence separation, self-decoding
  display, inline-example, and scan-only contracts. `handout-writing` keeps a
  mutable decision snapshot; `progress-report` keeps a frozen delta stream;
  `paper-writing` keeps the form-led durable argument after `paper-drafting`
  selects a publication case. Handouts and progress reports point to paper
  writing when they preview a publication claim.
- **Progress generation** — read the prior report, inventory every thread it
  left active/planned, inspect what was actually done since, and reconcile each
  promise. The new report begins with a first-contact `Refresher`; every prior
  thread gets a self-contained `Previously:` followed by exactly one useful
  shape: continuing `Now:` + `Planned:`, `Tabled because:`, or `Maybe next
  time:` with an honest revisit condition/timing and likelihood.
- **Trace: unattended prior promise** — no work happened on a previously
  planned experiment. The writer restates the full thread in `Previously:` and
  uses `Maybe next time:` with the actual revisit condition and weak intent. It
  does not pad the report with `Now: nothing` / `Planned: nothing` or silently
  drop the promise.
- **Trace: deliberate stop** — a prior active line loses on cost and baseline
  strength. `Tabled because:` records that decision and evidence; the generic
  pursue/hold/park recap may say park without forcing an empty future action.
- **Trace: real delta** — a thread gains a result that changes the plan. `Now:`
  presents the evidence, an effective self-describing table or representative
  input/output example appears inline, and `Planned:` names the next action and
  verdict. A final narrative/raw-results section may preserve fuller chronology
  and secondary displays without hiding the central illustration there.
- **Trace: third update, first attention** — a reader ignored two reports. The
  program-level refresher restores goal, baseline, vocabulary, and reader aids;
  each `Previously:` restates its whole thread rather than requiring the old
  report. The delta body remains chronological where useful without becoming a
  raw research log.
- **Trace: shared advice, distinct artifacts** — the common topic makes all
  three artifacts define terms and caption displays. The handout may throw away
  chronology, the report retains curated delta chronology after its refresher,
  and the paper follows its selected form and evidence spine. The shared base
  does not collapse their lifecycles or reader promises.
- **Status** — user-specified and trace-simulated; the first real generated
  report and paper will test whether the split and labels remain natural.

## 2026-08-12 — handouts use the paper rules at a lower proof bar

- **User-defined relationship** — a handout is essentially paper-governed, but
  its reviewers are curious and non-adversarial. It should be easy and
  enjoyable to comprehend, may explain what the program provisionally expects
  or believes it achieved, and is not rewarded for reproducing every rigorous
  detail. The main path carries claim status, decisive evidence, representative
  examples, and consequential limitations; links or stable handles signal the
  complete run/proof/ablation/raw-result trail.
- **Trace: extensive evidence exists** — twenty ablations and full per-example
  outputs support one result. The handout presents the principal comparison and
  one representative example inline, states the important limitation, and
  links the complete records. It neither hides that rigor nor makes a curious
  reader endure it before understanding the result.
- **Trace: aspirational update** — the program has a coherent promising route
  but no completed decisive experiment. The handout uses the paper-like form
  and examples to make the possible achievement legible, labels it provisional
  or speculative, and identifies the evidence that would settle it. The lower
  proof bar does not turn the aspiration into a finding.
- **Status** — user-specified and trace-simulated; actual reader response is
  unmeasured.

## 2026-08-12 — artifact selection and two-speed handouts

- **Selection contracts** — a serious paper selects a theme and form, then
  backfills evidence and legitimate interest-building work; a handout
  retrospectively represents what was done, with only a small prospective
  coordination layer; a progress report reconciles the prior promised
  frontier against work since; and a research blog selectively showcases one
  cool thing that worked. These artifacts share technical-writing rules but do
  not promise the same coverage.
- **User-defined handout audience** — the social presentation is two-speed.
  An interested reader should get a representative full picture from the
  handout as a whole. An uninvolved participant may only scan or join the
  discussion, but should leave with the flavor of the work and one concrete
  evidence-grounded insight: for example, which base model or technique won,
  what a table shows, or why a particular failure is puzzling.
- **Trace: rewarding is not positive** — a program has no successful method,
  but its outputs reject the obvious explanation and expose two plausible
  failure mechanisms. The handout leads with the failure table and examples,
  asks “why did this fail?”, and supplies enough evidence to discuss the live
  explanations. It does not invent a success story or bury the negative in an
  appendix.
- **Trace: selective opening, representative whole** — a mixed program leads
  with its most informative base-model comparison, then accounts for the other
  major bets, failures, current interpretation, and decisions by theme. The
  casual participant gets one memorable finding; the interested reader does
  not mistake a blog-like opening for a blog-like omission of the rest.
- **Status** — user-specified and trace-simulated; reader response and the
  research-blog cadence remain unmeasured.

## 2026-08-12 — privileged access must produce transferable yield

- **User observation** — readers are more likely to believe a paper contains
  otherwise unreachable findings when the authors had a compelling advantage
  the community cannot obtain. The legitimate reader gift is normally a
  transferable product of that advantage: anonymized user data, commissioned
  human labels, an evaluation set, aggregate findings, or another useful
  token, even when the source access itself cannot be shared. Industrial
  papers from YouTube and similar platforms are canonical examples.
- **Naming decision** — `privileged-access yield` names the separation between
  the inaccessible input and the knowledge or artifact transferred out of it.
  The glossary row is marked unconfirmed because the term is agent-proposed;
  the underlying distinction is user-specified.
- **Trace: useful asymmetry** — a model seller analyzes a proprietary
  deployment corpus, releases a privacy-reviewed evaluation set and labeling
  protocol, and reports which aggregate conclusions still depend on the full
  corpus. Readers receive an asset and a bounded finding they could not cheaply
  have generated themselves.
- **Trace: prestige without yield** — a paper repeatedly invokes private data
  and expensive frontier annotations but releases no derivative artifact,
  omits the measurement protocol, and gives outsiders no falsifier. The access
  claim increases mystique, not contribution; the attractiveness guidance
  requires a narrower claim and a candid boundary rather than awarding credit
  for scarcity alone.
- **Trace: privacy-constrained release** — row-level data cannot be shared, but
  aggregate strata, sanitized examples, annotation instructions, uncertainty,
  and a reproducible public-data comparison can be. The paper states both the
  transferable layer and the residual trust boundary instead of calling the
  work fully reproducible or fully closed.
- **Status** — user-specified distinction and trace simulation; the proposed
  term and its effect on reader judgment are unmeasured.

## 2026-08-12 — advisor delivery uses the generic session-turn boundary

- **Trigger** — user directed implementation of the generic advisor-
  communication helper, required live tests after a full YA provider-host
  restart, and required waiting for concurrent advisor-governance work to
  clear before mandating the helper. A first native fallback inherited the
  launching worker's `AGENTCTL_SESSION_ID` and temporarily overwrote its
  active-session banner, establishing that direct provider resume is not a
  safe advisor transport boundary by default.
- **Decision** — `research-advisor.md` now requires `session-turn` for every
  delivered advisor turn. The trigger-loaded protocol maps the durable
  `session.local.md` identities into the generic transport and keeps advisor
  envelopes, leases, and epistemic evaluation outside the helper. YA HTTP,
  direct provider resume, worker stdin, and transcript watching are not
  parallel fallback paths. Submission ids remain per-provider-turn receipt
  identities rather than being conflated with multi-turn advisor interaction
  ids.
- **Trace: hosted incumbent** — a verified idle advisor has a matching YA
  worker. Literal use reaches that worker's queue, emits acceptance before
  provider events, and returns one terminal receipt without a second resume.
  Disposable live Claude and Codex incumbents both passed this trace after the
  host restart. A separate headless host with no registered Hono generation
  also resumed disposable Codex, completed a turn, persisted its receipt, and
  shut down its owned runtime cleanly.
- **Trace: no incumbent** — the host records no acceptance, so the helper
  warns and resumes natively. The child receives the target YA identity when
  supplied, otherwise the durable provider id, plus the target harness; caller
  provider ids, YA's Bash identity bridge/wake capability, and launch-depth/
  model markers are removed. Live native Claude and Codex smokes returned the
  target session ids; the isolated regression test would fail under the
  reported caller-banner leak or a distinct YA/provider identity mix-up.
- **Trace: ambiguous post-acceptance disconnect** — the helper receives host
  acceptance and then loses the stream. Exit 12 plus the exact receipt lookup
  prevents a direct/native retry from duplicating the advisor turn. A stored
  terminal status can still recover completion. Both branches are covered by
  public-interface socket tests.
- **Trace: unsupported address** — an advisor records an unsupported harness
  or unavailable canonical id. The mandate does not encourage guessing or a
  raw transport bypass: it retains the existing `UNDELIVERED` packet path and
  forbids a fabricated advisor response.
- **Status** — fifteen isolated behavior tests and five disposable live
  harness/transport smokes pass. The transport invariants are observed; the
  effect of the advisor mandate on future agent choice remains `assumed`.

## 2026-08-12 — research citations and one-source web/print documents

- **User direction** — citation guidance belongs in a research-writing layer
  that inherits technical writing. Papers and research blogs repeat their own
  density calibration: the closest competitors/alternatives and the true
  influential/inspirational parents are always present, while a venue's
  cite-heavy custom is not a bibliography quota. Prior-art work explicitly
  routes through the shared field and frontier survey maps. Documentation may
  use the same provenance principle without inheriting paper-shaped density.
- **Tool choice** — Quarto is the default canonical source for mixed static
  web and printable research artifacts: official documentation covers Pandoc-
  based technical publishing, Observable JavaScript, cross-references,
  conditional output, blogs/GitHub Pages, and PDF/LaTeX. MyST is the alternative
  when semantic syntax-tree, JATS, or MECA export dominates. Observable
  Framework and Astro are web-heavy companion choices rather than manuscript
  sources. arXiv's current guidance supplies the source-package and clean-build
  boundary. This is researched descriptive guidance; the repo has not yet run
  an end-to-end paper through the stack.
- **Trace: cite-heavy field** — a paper has seventy related references but
  three genuinely close competitors. Literal application completely covers
  and distinguishes the three, cites its real parents and borrowed artifacts,
  and synthesizes the broader territory from the field map. It does not cite
  all seventy to mimic venue density, and cannot omit one of the three merely
  because the total bibliography is long.
- **Trace: lighter research blog** — a post's interactive visualization adapts
  two prior visual grammars and has one close alternative. Inline links are
  sufficient presentation, but all three sources remain named and the post
  attributes its dataset. The lighter surface does not erase provenance.
- **Trace: novelty from recall** — an author remembers no prior use of a task
  variation. The research-writing route sends the claim through the shared
  survey, grounded frontier map, and falsification search before “new problem”
  prose becomes a novelty claim. Recall alone may still seed a speculative
  proposal, not a vetted absence statement.
- **Trace: strict venue template** — a venue requires manual TeX macro work
  that cannot be expressed as a repeatable Quarto template/filter. The one-
  source rule explicitly promotes the TeX tree, updates the source declaration,
  and makes the old `.qmd` derivative or archival. It forbids silently editing
  generated TeX while both files claim to be current.
- **Trace: ordinary dual output** — a paper needs a GitHub Pages companion and
  a conventional PDF. One `.qmd` remains canonical; HTML, PDF, and retained TeX
  are generated outputs. A requested TeX wording correction is made in the
  source or renderer template, not patched into the generated file.
- **Trace: skeleton relocation** — a selected proposal links to
  `papers/x.md`; the draft later gains references and interactive assets. The
  source moves to `papers/x/index.qmd`, and the proposal plus companion topic
  links change in the same edit. No stale editable `.md` remains at the old
  path.
- **Trace: semantic export** — a journal workflow makes JATS and MECA packages
  the principal contract. The selection table chooses MyST rather than forcing
  Quarto merely because it is the default. Conversely, a full reactive data
  explorer becomes an Observable Framework companion while the paper remains
  canonical in its manuscript renderer.
- **Trace: JavaScript failure** — an example browser fails to initialize on a
  static host. Its initial HTML still contains the author-written caption and
  central static view/example rows; the printable output uses the same data and
  default comparison. Interaction loss reduces exploration, not the paper's
  claim.
- **Trace: table enhancement** — a 50,000-row result browser offers sort,
  filter, paging, and download. Initial HTML includes summary statistics plus
  representative, boundary, and outlier rows, so a reader without JavaScript
  still sees why the result matters rather than an arbitrary first page.
- **Trace: fallback drift** — an interactive default filters to public-data
  systems while its static figure includes private-data systems. The required
  comparison check fails: the author must align data/defaults or explicitly
  caption two different claims before release.
- **Status** — user-specified and trace-simulated; renderer selection is
  grounded in current official documentation but locally unexercised.

## 2026-08-12 — Markdown-to-venue-TeX support boundary

- **Correction trigger** — the initial document-writing recommendation
  established that Quarto and MyST can be customized, but did not answer the
  narrower question of whether a maintained named ACL/NAACL/ICML adapter
  already exists. The user distinguished “why would the feature not exist?”
  from a request to fork Quarto, added print-only Markdown-to-LaTeX refinement
  workflows to scope, then asked to pause the catalog investigation and retain
  the unfinished comparison as a gap.
- **Grounded snapshot** — Quarto's official extension system can package
  LaTeX classes, template partials, and paired HTML/PDF formats. MyST can emit a
  self-contained TeX tree and accepts catalog, URL, or local templates. Pandoc
  exposes direct HTML/LaTeX templates and filters; rticles packages a catalog
  of publisher-oriented R Markdown formats. The current Quarto journal
  listing, MyST template catalog, and rticles format list inspected in this
  pass did not name ACL, NAACL, or ICML. This is a time-sensitive catalog
  observation, not proof that no isolated community repository exists.
- **Decision** — portable Markdown-plus, rather than a renderer brand, is the
  default early authority. Quarto remains the operational web-first default;
  MyST and direct Pandoc are explicit TeX-handoff candidates. Guidance now
  distinguishes venue endorsement, a cataloged adapter, a community adapter,
  a local adapter, and generic TeX output. If repeatable adaptation becomes
  brittle, a recorded one-way cutover makes an ordinary LaTeX tree canonical;
  the Markdown source freezes or becomes explicitly derivative.
- **Trace: extension mistaken for support** — an author finds a generic
  `template:` option and the venue's official `.sty`. Literal application does
  not label the combination supported. It records a local adapter and audits
  review/camera-ready modes, front matter, bibliography, floats, geometry,
  mandatory sections, and package restrictions against the current call.
- **Trace: late hard migration** — a nearly complete Markdown manuscript needs
  direct float and macro surgery. The author pins the last Markdown revision,
  produces a self-contained compiling tree, records `paper.tex` as canonical,
  and stops regenerating over it. The old source cannot silently remain a
  second authoritative manuscript.
- **Trace: print-first refinement** — a paper expects a strict venue class but
  benefits from Markdown during exploration. Direct Pandoc or MyST emits and
  exposes TeX throughout drafting; the team may cut over after the skeleton,
  after stable results, or at final formatting. The exact timing is a paper
  decision, while the one-authority invariant remains fixed.
- **Trace: LaTeX-first web companion** — the official class is canonical from
  an early cutover. lwarp or make4ht derives HTML, but the author audits that
  output and supplies static fallbacks; successful PDF compilation does not
  imply a usable browser artifact.
- **Status** — instruction change is grounded in official project and venue
  documentation and trace-simulated. The comparative build remains unexercised
  and is recorded in `gaps/document-authoring-toolchain-bakeoff.md`.

## 2026-08-12 — Quarto figure vocabulary and reproducible plot generation

- **Trigger** — the shared handout rules encouraged a visual spine and the
  document-writing topics selected Quarto, but neither told an authoring agent
  which requests fit Quarto-native Markdown, which require an external plot,
  or how the outputs stay aligned across HTML and PDF. The only concrete plot
  contract was Pareto-specific. A PII handout request for overall plus nine
  language sweep curves would otherwise force the next agent to research the
  stack during authorship or improvise ten unrelated images.
- **Decision** — `document-writing-figures` now owns the selection ladder:
  Markdown tables and figures, Quarto panels, Mermaid, and Graphviz for their
  native information shapes; a committed Matplotlib generator as the default
  Python path for measured-data figures; ggplot2, Altair/`vl-convert`, OJS,
  Plotly, and PGFPlots as bounded alternatives. Quantitative generators emit
  same-stem SVG and PDF, and Quarto's extensionless image syntax selects SVG
  for HTML and PDF for LaTeX. A project `pre-render` script makes regeneration
  explicit, while external-data figures avoid an unexamined `freeze: auto`.
- **Trace: ten sweep panels** — literal application validates one tidy dataset,
  then produces a coordinated 2-by-5 small-multiple figure with overall first,
  one shared scale and legend, observed-point markers, measured peak summaries,
  and crossings interpolated only across an adjacent sign change. A narrow
  venue may move overall above a 3-by-3 language grid without changing scales.
  Ten independently autoscaled sparklines fail because they hide comparative
  magnitude and surrender shared annotation/legend ownership.
- **Trace: exact values** — a six-row comparison whose purpose is lookup stays
  a captioned Markdown table. The rule does not force a chart for visual
  variety. Conversely, a crossing claim gets a curve even if its sampled
  values also appear in a compact summary table.
- **Trace: process and interaction** — a simple evaluation pipeline becomes a
  Mermaid cell rather than a plotting dependency. A browser language selector
  uses local-data OJS/Observable Plot only after the same-data static view
  exists; JavaScript loss therefore removes exploration without removing the
  claim.
- **Trace: stale external input** — run data change while `index.qmd` does not.
  A pre-render generator refreshes or fails, while a blindly frozen executable
  cell could retain the old claim-bearing output. The rule names that failure
  without banning freeze for a deliberately cached portable site.
- **Trace: R-native program** — the existing ggplot2 pipeline keeps its
  competent stack and emits explicit same-size SVG/PDF through `ggsave`; the
  Matplotlib default does not create a cross-language dependency merely to
  satisfy uniformity.
- **Status** — syntax and tool boundaries are grounded in current official
  Quarto, Matplotlib, Altair, ggplot2, and Plotly documentation and survived
  scenario traces. Quarto and the plotting packages are absent from this
  checkout's current environment, so the end-to-end dual render remains
  unexercised and is added to the existing document-toolchain bakeoff gap.
- **In-turn correction** — the first decision wording overgeneralizes the
  external generator as the default for every measured-data figure. The final
  contract permits a simple one-document claim-bearing plot to remain a
  committed executable cell whose HTML and PDF renders are audited. Promotion
  is the default for custom annotations, coordinated panels, reuse, independent
  regression checks, or likely LaTeX cutover—the properties the PII sweep has.

## 2026-08-12 — named visualization layouts and linked sketch gaps

- **User-designed pattern** — `main-and-breakout figure` names an asymmetric
  overview/detail composition: a reading-priority main panel on the left and a
  vertical stack of compact subgroup panels on the right, with main-above-grid
  as the narrow-print reflow. The PII instance keeps the overall weighted
  curve full-scale while language breakouts use visibly stated local ranges
  and outward right-side ticks. The term is provisional; the information
  structure, scale honesty, and reading priority are user-specified.
- **Registry decision** — result displays now have a separate named-template
  topic rather than accumulating as plotting-library recipes. It covers the
  main-and-breakout, shared-scale small multiples, annotated transcript
  contrast, representative-example gallery, distribution-and-exemplars,
  task–method–evidence teaser, and empirical-law grid. Foundational
  visualization guidance and inspected ML papers/blogs support the patterns as
  recurring forms; publication success does not establish a causal style
  effect.
- **Quarto probe** — a local Quarto 1.9.38 render verified that Markdown and
  figure-div captions remain real `figcaption` text; caption footnotes produce
  endnotes plus hover hooks; `fig-alt` reaches the image `alt`; the optional
  image title remains a distinct HTML attribute; cross-references, subfigures,
  and lightbox links retain their document semantics. This supports keeping
  title/caption/coda outside plot pixels while leaving axes, facet labels,
  mark annotations, and legends inside the generated asset.
- **Gap-routing decision** — a capability-gated `.sketches.md` links to a
  committed gap and the gap links back. Default granularity is one running gap
  per topic when capabilities must be evaluated together; contextualized
  per-capability gaps remain valid. No arbitrary `*.gaps.md` companion or
  routine scan is introduced, avoiding extra discovery cost and a second gap
  namespace.
- **Trace: ordinary dormant sketch** — a possible alternative with no current
  incompleteness stays only in `.sketches.md`; the linking rule does not mint a
  gap for every idea. A promised but missing interactive/print capability uses
  the topic's existing gap, preserving both discovery directions. Two
  independent missing capabilities may split only when each gap explains the
  shared purpose instead of becoming a context-free checkbox.
- **Status** — user-specified, grounded reconnaissance, and one local HTML
  render. The semantic interaction layer, document-to-figure style bridge,
  native qualitative component, and real venue PDF bakeoff remain unimplemented
  in `gaps/result-visualization-templates-research.md`.

## 2026-08-12 — committed vector assets and SVG viewport fidelity

- **User-ratified repository contract** — commit the generator, canonical
  evidence, and run provenance; commit SVG for HTML/chat/review and PDF for
  print/LaTeX when those vector outputs are compact. A raster-only consumer
  justifies producing a raster, not automatically retaining it: commit one
  only when neither a denser canonical representation nor a standard, reliable
  regeneration/conversion path from a smaller committed intermediate exists.
  The purpose is immediate reviewability plus exact regeneration, rather than
  treating generated outputs and provenance as alternatives.
- **Terminology refinement** — an SVG `viewBox` carries vector-coordinate
  bounds and coordinate-to-viewport mapping, not a CSS-pixel size. Absolute
  root width/height carry suggested display size; `preserveAspectRatio` carries
  the mapping policy. The shared viewer contract now preserves all three roles
  instead of compressing them into “natural pixels.”
- **Existing YA evidence** — `topics/media-rendering-and-routing.md` already
  defines and the client implements the requested default. SVG files render
  through inert `<img>` object URLs; declared dimensions govern actual size;
  viewBox-only files receive a definite container; object-fit preserves the
  aspect ratio; and Fit may enlarge vectors. `lib/vectorImageSizing.ts`,
  `ImageViewer.tsx`, and their tests establish the path. No duplicate YA gap or
  second implementation was added.
- **Trace: authored bounds** — a plot includes deliberate margin for endpoint
  labels. Literal application fits the declared viewBox and keeps that margin;
  an eager tight-bounds pass would clip or crowd the labels and therefore
  violates the contract. A viewBox-only Mermaid figure receives a container
  rather than disappearing at zero width. A script-bearing project SVG still
  renders through an inert surface; “direct” never licenses DOM inlining.
- **Status** — user-specified general contract with the YA instance verified
  against current documentation, implementation, and unit tests. Other HTML-
  style viewers remain an aspiration unless their own paths are inspected.

## 2026-08-12 — advisor title is presentation, not continuity

- **User correction** — a generation-2 advisor bring-up considered blocking
  continuity on a presentation-title mismatch. The user ruled this out:
  harnesses and YA may automatically retitle sessions, so the title is mutable
  presentation metadata. Violations are raised to the user and repaired; they
  never outweigh agreeing logical id, generation/state, ownership, and durable
  resume identity.
- **Provider evidence** — the checked-out Codex app-server contract exposes
  `thread/name/set`; `thread/read` returns `thread.name`, and upstream tests
  verify that a set name appears in read, list, and resume wire responses.
  That provider API, rather than an assumed SQLite column, is the correct
  verification surface. The YA-hosted and native-resume application timing is
  not yet unified.
- **Trace: automatic retitle** — advisor generation 2 resumes under the right
  durable id and exclusively owns the matching logical id/generation, but the
  harness replaces `Advisor — PII` with prompt-derived text. Literal use now
  reports expected versus observed, completes the consultation and continuity
  checkpoint, and leaves title repair debt. It neither starts generation 3 nor
  withholds advice.
- **Counter-trace: wrong identity** — the title matches, but the durable resume
  id or lifecycle generation does not. The title supplies no compensating
  evidence; conflicting continuity writes remain blocked under the existing
  identity/ownership rules.
- **Implementation boundary** — advisor-specific dispatch will eventually set
  and verify the required title after hosted/native resume begins. Generic
  `session-turn` continues to own transport selection and receipts only. The
  unfinished two-path convergence is recorded in
  `gaps/research-advisor-session-title-convergence.md`.

## 2026-08-12 — intervention ladders are reconstructed causal arguments

- **User feedback** — a PII publication sketch proposed starting from the most
  valuable discovered results, projecting backward to the ablations or
  hill-climb evidence that can credit specific techniques, repeating a compact
  benchmark summary at each stage, giving less-reproduced techniques full
  treatment, and compressing standard steps to reproduction-ready sketches.
  The intended work was first an agent-instruction refinement, then an
  application to the PII proposal—not merely a one-off rewrite of the proposal.
- **Form decision** — this is an intervention-ladder paper when the transferable
  gift is the chain of defect, credited fix, controlled delta, and residual.
  The strongest terminal result may supply a headline-result opening and the
  interventions may have recipe value without changing the governing form.
- **Trace: adaptive chronology** — three changes landed together before a large
  gain. The matrix exposes that no technique-level credit is identified; the
  writer must run an ablation, credit the bundle, or omit the rung. Merely
  arranging the changes into a plausible sequence fails the rule.
- **Trace: standard ingredient** — a common affine token-classifier projection
  is necessary but neither novel nor decision-changing. It receives a citation
  and short reproduction-ready sketch, while a less-reproduced teacher or data
  intervention with a controlled material delta receives the full rung. The
  form does not inflate every implementation choice into a contribution.
- **Trace: adjacent forms** — a bag of independently useful tricks becomes
  recipe synthesis; one decisive endpoint whose path teaches nothing remains a
  headline-result paper; successive measured residuals that determine the next
  intervention remain an intervention ladder. The boundary follows the reader
  promise rather than the chronology or the opening paragraph.
- **Trace: paper split** — two candidate stages share task, testbed, comparator,
  and repeated scorecard, so one ladder improves cumulative understanding. A
  diagnostic stage that needs a different estimand, related-work neighborhood,
  and reader promise becomes a separate paper rather than a second governing
  form hidden inside the ladder.
- **Status** — user-grounded and trace-simulated; usefulness will be tested by
  the accompanying PII proposal revision.

## 2026-08-12 — ladder scorecards need stable and causal references

- **Trace catch** — the first operational wording required one declared
  reference throughout the ladder. Applied literally to the PII case, every
  rung could report its delta against GLiNER2 while omitting the matched
  predecessor/control that identifies the rung's effect. The display would be
  comparable but the attribution would remain unsupported.
- **Repair** — carry the stable external reference for cumulative progress and
  also report the local matched contrast when it differs. The two serve
  separate claims: where the system has arrived and what the current
  intervention caused.
- **Counter-trace** — when the external baseline is also the immediate matched
  control, one comparison serves both roles; the rule does not duplicate it.

## 2026-08-12 — intervention-ladder motives may be reconstructed

- **User correction** — the earlier refinement made a useful narrative form too
  rigid and treated its thematic "why" as though every motivating defect needed
  advisor-grade causal proof. In real research, the choice may follow a cluster
  of worsening metrics, a preponderance-style hunch, or an undocumented
  speculative leap. A candid retrospective account of why one might try the
  intervention is allowed even when it is not the logged historical reason.
- **Epistemic split** — motivation, outcome, and attribution are different
  claims. Reconstructed motivation needs candid labeling and true inputs;
  measured improvement needs a fair result contrast; strong technique-level
  attribution needs an isolating contrast. Raising the last standard must not
  falsely raise the first into a causal estimand.
- **Structural decision** — pressure/intervention/evidence/residual is an
  optional full-scene template. Empty story beats are cut. The paper chooses one
  heading logic throughout: mechanism-indexed headings are the navigable
  default, while consistently thematic or motivational headings are an allowed
  variation. In the default, section bodies carry the thematic thread.
- **Trace: undocumented hunch** — several Arabic metrics deteriorate and the
  team tries locale-aware materialization without a logged diagnosis. The paper
  may say the pattern led the authors to suspect materialization errors, or
  retrospectively explain why that intervention was plausible. It may not say
  the defect was proved first or that this was certainly the contemporaneous
  reasoning.
- **Trace: isolated outcome** — the same section may credit the intervention
  when a matched on/off result isolates it. If the result bundles data and model
  changes, the looser narrative license does not create causal credit: the paper
  credits the bundle, marks the attribution unresolved, or supplies an ablation.
- **Trace: no useful transition** — one stage has a worthwhile controlled gain
  but no illuminating residual. Its mechanism-indexed section reports the
  motivation and evidence, then moves on. The form does not manufacture a
  defect-to-next-stage bridge merely to complete four slots.
- **Status** — directly user-specified and trace-simulated; the PII proposal is
  the first intended application.

## 2026-08-12 — challenge maps and attempt ledgers are ladder defaults

- **User specification** — a ladder should normally name its broad recurring
  challenges in advance, preferably in a glossary-like table, rather than open
  with a laundry-list paragraph or invent a new pressure for each intervention.
  Every challenge-bearing technique section should also have a corresponding
  appendix account of less-effective attempts and current guesses about why.
- **Form decision** — when pressures recur, the opening defaults to a compact
  challenge/meaning/response map and later sections refer back to it. Each
  challenge-bearing technique defaults to a technique-indexed appendix
  subsection containing attempt, observed outcome, explanation hypothesis, and
  evidence status.
- **Trace: shared scarcity** — four data interventions all respond primarily to
  scarce supervision. The introduction defines that challenge once; the four
  mechanism-indexed sections do not fabricate four distinct diagnoses merely to
  sound story-driven.
- **Trace: failed versus untried** — deeper heads lost in measured comparisons,
  while a multi-encoder representation has never run. The paired appendix lists
  the former as less-effective attempts with causal guesses marked as
  hypotheses, and the latter in an explicitly untried box. It does not turn an
  expectation into negative evidence.
- **Main-path boundary** — a failed attempt that changes the selected method's
  meaning, expense, scope, or validity remains in the main section. Routine
  search history moves to the appendix without being erased.
- **Status** — directly user-specified and instantiated in the PII proposal.

## 2026-08-12 — branched programs require a lineage-and-credit map

- **Live catch** — the first PII application grouped three useful intervention
  results under one v11 ladder. Saved lineage showed that low-dose MLM produced
  a separate v4 release, while v7 through v11 were controlled fresh starts from
  a common v3 parent rather than serial continuations. A technique could be
  present in the terminal substrate or strongly supported on a parallel branch
  without its measured delta being a cumulative v11 rung.
- **Form decision** — a branched program defaults to a lineage-and-credit map
  before ladder promotion. It classifies exact parents and checkpoints as
  terminal ancestors, common-parent contrasts, parallel branches, or method
  bridges and records each result's control, external comparison, claim ceiling,
  and manuscript role. Only verified ancestry receives combined or cumulative
  language. Valuable parallel evidence remains a labeled case study.
- **Trace: sibling dose search** — four releases each restart from one parent at
  different teacher doses. Their pairwise comparisons can select the terminal
  recipe and support a dose-response claim, but the paper may not draw the
  releases as weights accumulated in sequence. The common parent is visible.
- **Trace: terminal ingredient, parallel attribution** — translated data are in
  the terminal parent's mix, while their clean matched effect comes from another
  branch. The paper may say the terminal system uses translated data and cite
  the parallel replication as evidence for the bundle; it may not call that
  local delta the terminal checkpoint's cumulative gain.
- **Fallback** — if classification leaves too few genuine rungs, the same
  one-paper package becomes a headline-result paper with intervention case
  studies. This preserves the findings without inventing a staircase.
- **Status** — user-directed PII application plus saved-artifact lineage check;
  generalized and trace-simulated.

## 2026-08-12 — abstracts and resource accounting are cross-form paper defaults

- **User specification** — every paper begins with an abstract. An empirical
  paper may also carry a compute section estimating electricity use, actual AWS
  Spot expenditure, and the AWS Spot-equivalent value of local L40 use.
  Efficiency belongs in the abstract or introduction only when the achievement
  is strong relative to a fair critical-path energy or dollar denominator.
- **Accounting split** — terminal reproduction, the result's critical research
  path, and the full exploratory program are different scopes. Hardware-hours,
  elapsed time, power assumptions, energy, actual spend, and counterfactual
  local-compute value remain separate columns rather than being collapsed into
  one impressive-looking cost.
- **Trace: local L40 use** — a paper used twenty local L40 device-hours and paid
  no cloud bill. It reports zero actual AWS spend and a separately labeled Spot
  equivalent based on a named region, date, allocation rule, and nearest
  comparable instance; an L40S comparison names the hardware mismatch.
- **Trace: unmetered energy** — only device thermal design power and elapsed
  time survive. Their product may bound or estimate device energy with that
  basis stated, but the paper may not call it measured wall energy or infer
  carbon without a sourced electricity mix.
- **Trace: efficient headline** — a small run is not automatically an
  efficiency contribution. Abstract emphasis requires a fair quality/coverage
  comparison per critical-path kWh or dollar and states both numerator and
  denominator. Otherwise the resource table remains useful secondary context.
- **Status** — directly user-specified and trace-simulated; no empirical claim
  that resource disclosure improves paper outcomes.

## 2026-08-12 — very long documents use ordered source fragments

- **User specification** — fragment organization is a proposal for all writing
  expected to have great length, with one file per section, sequence-numbered
  names that make adjacency obvious, and preprocessor-like textual assembly.
  `document-writing` owns the rule because it already owns source authority and
  renderer mechanics.
- **Mechanism check** — Quarto's official `include` shortcode performs textual
  insertion. Its documentation requires the directive on its own line with
  blank lines around it, recommends underscore-prefixed fragment names so they
  are not rendered independently, and says relative references resolve from
  the including root rather than the fragment.
- **Trace: short note** — a five-page handout stays in one file; the expected-
  great-length trigger does not impose directory and include overhead on every
  document.
- **Trace: reordered long draft** — numeric names make neighboring sections
  easy to find, while the root include manifest remains authoritative. Reorder
  changes that manifest explicitly rather than relying on a glob whose lexical
  behavior silently becomes document structure.
- **Trace: scattered edits** — independent section passes improve local prose
  but duplicate one definition and contradict a limitation. The required
  whole-document gather review catches both before the root render; fragments
  do not waive global coherence.
- **Trace: second source of truth** — an assembled Markdown file is generated
  from fragments. It remains an output and is never hand-edited alongside
  them, preserving the existing one-editable-manuscript contract.
- **Status** — directly user-specified; Quarto mechanics verified against its
  current official documentation and scenario-traced, not yet exercised on a
  project paper here.

## 2026-08-12 — research advisors are critical-reader proxies, not approvers

- **User correction** — working agents had become overcompliant with advisor
  comments and spent real time seeking confirmation that the advisor accepted
  a rebuttal. The advisor sees monitored documents and immediately adjacent
  links; the user and working agent normally know the broader program better.
- **Role decision** — treat the advisor as a skeptical critical reviewer of
  that bounded reader surface. Its comments first test whether the documents
  can be made more truthful: repair an inconsistency, or explain why an
  expected alternative, control, or result is absent. Advice does not revise a
  user-laid plan without independent evidence or a governing artifact.
- **Trace: missing baseline** — the advisor asks why baseline X is absent, but
  the user already rejected it for an access mismatch. The worker adds that
  consequential reason to the paper and continues. It does not rerun X or ask
  the advisor to approve the explanation.
- **Trace: methodological error** — the advisor alleges that the reported
  interval uses the wrong resampling unit. The worker checks the scorer and
  saved artifact directly. A confirmed defect is corrected immediately; a
  false allegation leaves the result unchanged. If the memo does not identify
  the relevant table or wording, one locating question is allowed before the
  direct check.
- **Trace: plan pressure** — a want-to-see proposes a new expensive experiment
  outside the user's frozen plan. It remains evidence needed for the advisor's
  confidence, not a work gate. The worker records any useful evidence ceiling
  in the paper and proceeds under the user plan without a convergence round.
- **Persistence** — this skepticism/deference calibration is provisional by
  model generation. Reassess it at the first instruction-policy review after a
  major frontier-model generation rather than treating current advisor/worker
  tendencies as permanent.
- **Status** — directly user-specified and trace-simulated; time saved and
  decision quality remain unmeasured.

## 2026-08-13 — tracked runs admit only committed project source

- **User correction** — recording a Git SHA and a hash of an rsynced script did
  not establish reproducibility: the bytes could be dirty, absent from the
  named commit, or submitted from a remote snapshot with no Git objects. The
  desired default is tool-enforced at the common `agentctl` surface.
- **Rule** — a tracked launch requires a committed Git checkout, rejects
  tracked/index drift and all non-ignored untracked Python, and proves selected
  script and environment-control bytes recoverable from the recorded commit.
  A queued launch repeats the check after waiting and before executing the
  payload. `--no-aim` remains a deliberate trivial-run escape, not a research
  submission path.
- **Trace: clean local checkout** — the entry script and Pixi manifest+lock are
  committed and unchanged. Admission passes; state and the durable dump record
  commit, Git paths/blobs, byte hashes, and ordinary machine identity.
- **Trace: rsynced remote** — code bytes exist and have a SHA-256, but `.git`
  and the named commit are absent. Admission fails. The hash is printed as
  diagnostic identity where a selected file is off-commit, but never upgrades
  the run to reproducible.
- **Trace: source drift** — either a tracked file changes, an untracked `.py`
  appears, or `HEAD` advances while a job is queued. The initial or pre-payload
  check fails and the payload does not run.
- **Trace: named data** — an uncommitted dataset declared with `--input` is not
  treated as program source. Its data-provenance contract and optional input
  hash remain separate from the committed-code gate.
- **Trace: different worker** — OS/distro, AMI, instance type, or GPU identity
  differs. Available identity is recorded best-effort, but the difference does
  not block because machine-level equivalence is not the present contract.
- **Residual** — the coarse closure binds tracked project files and forbids
  untracked Python; it does not trace imports, syscalls, ignored/off-repo code,
  native libraries, or validate the live environment against its lock. A
  heavyweight trace/audit mode remains a candidate only if this residual
  proves valuable.
- **Status** — directly user-specified, implemented, and scenario-tested;
  external reproduction benefit remains unmeasured.

## 2026-08-13 — source admission does not require checked-in runtime state

- **User clarification** — the tracked-run guard verifies source-controlled
  files against the stated commit. It does not require a realized Pixi
  environment, intermediate dataset, or other normally provenance-tracked
  runtime artifact to enter Git.
- **Boundary** — standard Git ignore/exclude mechanisms exempt Python under
  derived trees such as `.pixi/`; their checked-in manifests and locks remain
  the reproducible authority. Non-ignored untracked Python remains the coarse
  near-term source-closure tripwire. Intermediate data remains eligible as a
  declared input/output with its usual hashes and producer links.
- **Trace** — a clean checkout contains committed `pixi.toml`, `pixi.lock`, and
  an ignore for `.pixi/`; the realized environment contains Python packages and
  an untracked JSONL intermediate is declared as input. Admission passes and
  records the pins plus data provenance without enumerating environment files.
- **Status** — directly user-specified and regression-tested; no claim that the
  realized environment byte-for-byte matches its lock.

## 2026-08-13 — advisor packets retain worker authority and watch governance

- **Incident** — Codex `gpt-5.6-sol` worker session
  `019ff3b5-da27-7fd0-9ffc-08ee9d6c0d47` asked a research advisor to rank the
  next actions, decide whether an idle GPU should be used, and later say whether
  implementation readiness changed the prior ordering. The advisor answered
  the requested questions; the worker then described the response as not
  authorizing an accelerator run and adopted the advisor's ordering. The user
  diagnosed a submissive worker stance: an advisor generally does what the
  packet asks, so the primary correction belongs in guidance for composing and
  evaluating consultations, not another assertion that the advisor is a
  reviewer.
- **Decision ownership** — an advisor packet now identifies the decision owner
  and a review target. Unless a cited user instruction or governing artifact
  explicitly delegates the choice, resource allocation, run launch, priority,
  acceptance, execution, and research direction stay with the user or working
  session. A recommendation or ranking is valid advisory input when the packet
  states the worker's intended decision and rationale. The worker separates
  checkable claims from advice, makes its own decision, and never reports that
  the advisor authorized, denied, permitted, or vetoed object-level work.
- **Governance currentness** — the user also required possibly changed
  `~/agents` advisor governance to become an explicitly watched, fully read
  source set across projects. Metadata owns the portable source spellings;
  `docs/state.md` records resolved paths, SHA-256 hashes, and the provider
  context of the last full read. The default core is
  `advisor/charter.md`, `research-advisor.md`, and `RESEARCH/direction.md`, plus
  project/program charter amendments. Every interaction hashes the stack and
  fully reads new or changed sources. An unchanged receipt waives rereading
  only in the same verifiably uncompacted context; a durable hash cannot prove
  that text survived a later compaction.
- **Trace: resource recommendation** — a worker intends to launch a matched
  pair and asks what publication risk it would address. The packet names the
  worker as decision owner and its rationale. The advisor may oppose the run or
  find its evidence value weak; the worker verifies factual claims, weighs the
  broader program and resource state, and decides without converting the memo
  into permission.
- **Trace: factual correction** — an advisor says a confidence interval used
  the wrong resampling unit. The worker checks the scorer and artifact and
  corrects a confirmed error. Decision ownership does not soften evidence or
  protect the worker from a valid review finding.
- **Trace: explicit delegation** — the user explicitly asks the advisor to
  choose between two paper forms. The packet cites that delegation, so the
  advisor may make the delegated choice; the default non-authority rule does
  not override the user.
- **Trace: governance drift and compaction** — a program advisor remains in
  one uncompacted context while all source hashes match, so it skips redundant
  full reads. A later charter edit changes one hash, so the next interaction
  fully reads that source before advising. After an unprotected compaction, it
  rereads the complete stack even though the durable hashes still match; exact
  harness reconstruction is the only waiver.
- **Status** — directly user-specified and trace-simulated. The currentness
  cursor is an instruction-level invariant rather than a mechanically enforced
  `session-turn` feature; behavioral effect remains assumed.
- **In-turn wording refinement** — the user supplied the governing principle
  `do not outsource your decisions` and the corresponding packet shape: ask
  for findings and arguments for and against the worker's proposed choice.
  This supersedes the draft's allowance for asking the advisor to rank what
  the worker should do. A recommendation is no longer the default request;
  explicit user or governing-artifact delegation remains the exception.
- **Watch-set bootstrap refinement** — `~/agents/topics/handoffs.md` joins the
  default core because its advisor-output evaluation rules govern the same
  flow. Before dispatch, the worker reconciles metadata with the protocol's
  current defaults, preventing a legacy metadata list from hiding a newly
  added governance source from the advisor that needs to learn about it.
- **Refined trace: legacy decision packet** — a packet asks the advisor to rank
  GPU uses but supplies no worker proposal. The advisor provides the findings
  that apply across plausible choices and asks one focused question only if it
  would change the assessment; it does not withhold useful review or silently
  become the decision maker. The worker then states and owns its choice.
- **Refined trace: newly governed source** — a continuous advisor's metadata
  predates addition of `topics/handoffs.md` to the default core. The worker's
  current protocol read repairs the manifest before dispatch; the advisor then
  sees a new source, fully reads it, and records its resolved hash. Requiring
  the advisor alone to discover the addition would fail this bootstrap case.
- **Complete watched core** — `AGENTS.global.md`, `AGENTS.user.md`, and the
  `RESEARCH.md` router also govern a long-lived advisor and therefore join the
  advisor-specific sources in the default manifest. A stable second hash pass
  closes the race in which a governance file changes between its initial hash
  and full read.

## 2026-09-24 — agent glossary as an activity-routing layer

Contributing-model: fable-5.1.

`AGENTS.global.md` § Project glossary now routes to `GLOSSARY.agents.md`
when present: read in full at entry, `Governs:` rows read before the named
activity. Boot text grew by one short paragraph and one entry-read item.
Rationale and user decisions: `topics/glossary.evidence.md` (2026-09-24).
Trace checks: a repo without the file behaves as before; a governs row
fires on the activity, so mentioning "writing" in chat reads nothing;
compaction re-triggers the entry read under the existing routed-packet
rule. Risk accepted: a stale `Governs:` line misroutes until the next
regeneration, which the row's link makes cheap to notice.

## 2026-08-13 — glossary-owned topic scopes and names

- **User-defined model** — every named term in an active glossary is
  inherently topic-like, whether its canonical surface is a formal topic doc,
  proposal, draft, handoff, or another linked document. Projects may have
  multiple real `topics/` collections corresponding to multiple glossary
  scopes; root `topics/` is not the only semantic collection.
- **Resolution and creation** — “the topic for X” first resolves the nearest
  active glossary row and follows its existing canonical reference. If no doc
  exists, creation defaults to the current project and the broadest active
  glossary scope where the concern stays natural without pervasive qualified
  subtree names. A scoped owner creates sibling `topics/<name>.md`; promotion
  follows actual widening utility. `~/agents` is reserved for clearly reusable
  general agent workflow or explicit user direction.
- **Commit name** — preserve owner context while omitting the mechanical
  collection directory: `research/pii/topics/redaction.md` becomes
  `Topic: research/pii/redaction`, while root `topics/redaction.md` remains
  `Topic: redaction`. This generalizes the existing root basename rule, makes
  cross-scope collisions harmless, and avoids imposing preventive global
  naming discipline. `Onboarding:` continues to use the actual doc path.
- **Research consequence** — active publication threads need one
  glossary-named canonical topic surface, not a duplicate root stub. An
  existing proposal or draft satisfies discovery. A separate formal internal
  topic appears once mechanisms, live status, negative results, or experiment
  specifications need an internal decision surface, and is then linked
  bidirectionally to the publication draft.
- **Trace: local program term** — PII-only `redaction` with no existing doc
  creates `research/pii/topics/redaction.md`; its trailer communicates program
  context and does not collide with a root `redaction` topic.
- **Trace: existing arbitrary doc** — a program glossary links `calibration`
  to `papers/calibration-proposal.md`. A request for its topic opens that file
  and creates nothing. If the proposal later accumulates internal run-control
  detail, a program topic may be split out and linked then.
- **Trace: widening audience** — a concern begins program-local but later
  governs several project programs. It promotes to the project glossary and
  root topic collection. Historical scoped trailers remain valid; the new
  series uses the promoted name without rewriting history.
- **Trace: global temptation** — two projects could plausibly reuse a term,
  but its current content names project data and paths. It remains at project
  scope. Only clearly general agent-workflow guidance or explicit direction
  promotes it to `~/agents`.
- **Status** — directly user-specified and scenario-traced. Lookup and naming
  are convention-level behavior; no automated glossary regenerator currently
  enforces the hierarchy.

## 2026-08-13 — PROGRAM.md is the program declaration and charter

- **User-defined surface** — a glossary directory may carry `PROGRAM.md`, a
  concise statement of the durable aspirations, themes, and boundaries that
  span its topics. It deliberately excludes current plans, progress, topic
  inventory, and handoff state. A nested charter specializes its parent rather
  than duplicating it.
- **Discovery decision** — `PROGRAM.md` presence alone declares a program and
  the directory basename supplies its slug. The older `Research program:`
  glossary header may remain but is inert; all instruction consumers now
  discover only `PROGRAM.md`. This keeps `GLOSSARY.md` purely vocabulary and
  avoids splitting narrative scope across a table preamble and a charter.
- **Update verb** — “update program scope” reads or infers the nearest charter
  from explicit recent user direction, its prior text, glossary definitions,
  canonical topic docs, and repository evidence. “Update all program scopes”
  repeats that reconciliation project-wide. Tactical recency must not silently
  narrow the durable aspiration, and a merely lexical glossary scope need not
  receive a charter unless a coherent program is inferable or explicitly
  requested.
- **Trace: inferred charter** — a research directory has a glossary, several
  mutually supporting papers, and repeated user framing but no `PROGRAM.md`.
  An update request creates a short charter from their shared aspiration and
  marks a consequential uncertainty rather than inventing certainty.
- **Trace: priority change** — `research/ROOT.md` favors another program this
  month. The program charter stays unchanged because ROOT is current
  cross-program triage, while PROGRAM is durable scope.
- **Status** — directly user-specified. The active-project migration supplies
  the first repository-wide exercise of inference and declaration discovery.

## 2026-08-13 — program-map boot and path-local glossary awareness

- **User correction** — program charters are not only declarations consulted
  after a program is named; their concise spanning aspirations are the useful
  project map. A root charter may optionally name major children, but relying
  on that list would make omission or staleness hide a real subprogram.
- **Boot decision** — after loading project instructions, locate and fully read
  every project-owned `PROGRAM.md`, excluding vendored or nested external
  repositories. This replaces the unconditional root-glossary read. Charters
  are intentionally short enough for full project-entry orientation.
- **Glossary decision** — before interpreting or changing a file at a new work
  site, identify its nearest-enclosing glossary and active parent chain.
  Targeted row search is sufficient until the work actually needs broader
  vocabulary; unknown terms, naming, and paraphrase trigger consultation. Any
  glossary read ensures its sibling charter has been read once that session,
  joining local vocabulary to the program aspiration that gives it context
  without turning repeated term lookup into repeated charter reads.
- **Trace: nested program omitted at root** — a root charter says nothing about
  `research/pii/PROGRAM.md`. Project entry still finds and reads the child, so
  the agent knows the program exists before choosing a scope.
- **Trace: unfamiliar local term** — an agent enters `sdl/AwesomeAlign/` to
  understand a file, locates the subtree glossary, and searches the term it
  encounters. It need not spend a full-table read before any vocabulary is
  relevant, but cannot assume the root glossary is the only authority.
- **Status** — directly user-specified and scenario-traced; discovery remains
  convention-level rather than mechanically enforced.

## 2026-08-13 — PROGRAM.md can carry scoped binding instructions

- **User-defined surface** — descriptive charter text remains the default in
  `PROGRAM.md`. A Markdown section headed exactly `Program instructions`, at
  any level, is binding for activity in the containing directory subtree; its
  nested subsections remain in the section until the next equal- or
  higher-level heading. Applicable global and project agent instruction files
  keep precedence. Ancestor program instructions inherit inward and a nearer
  rule wins only when they conflict.
- **Identity decision** — `# Program <short name>` is an optional first-line
  alternative formal name. The directory path remains the canonical locator,
  so a missing title changes nothing and discovery never depends on a
  project-wide name registry. Generic `# Program` headings in this repository
  were removed rather than pretending the formal name was “Program.”
- **Inference boundary** — “update program scope” and inferred-charter creation
  operate only on descriptive material. Program instructions are created or
  revised only from explicit user direction; repository evidence cannot
  silently promote a convention into a binding rule.
- **Trace: short-term topic** — a program instruction requires every proposed
  topic, even short-term work, to appear in a paper's Future Work section. An
  agent adding such a topic in that subtree also adds the reference; an agent
  working in a sibling program does not inherit the rule.
- **Trace: imperative charter prose** — a descriptive paragraph says the
  program favors cheap matched baselines. It guides orientation but is not
  parsed as a mandatory action because it lies outside a `Program
  instructions` section.
- **Trace: nested program and scope refresh** — a child program inherits a
  compatible parent rule and overrides only a conflicting program rule. A
  later “update all program scopes” rewrites stale aspirations while preserving
  both binding sections byte-for-byte unless the user explicitly changes them.
- **Trace: optional name** — `research/pii/PROGRAM.md` with no H1 is still the
  program at `research/pii`. Adding `# Program PII` supplies another formal
  name without changing discovery or scope; an identically titled program at a
  different path remains distinct.
- **Trace: section extent** — under `## Program instructions`, a nested
  `### Paper additions` subsection remains binding, while the next `## Notes`
  returns to descriptive charter text. The rule does not leak through the rest
  of the file or demote the nested subsection to commentary.
- **Status** — directly user-specified and already instantiated in `~/draft`;
  behavioral effect remains unmeasured.

## 2026-08-14 — semantic dataset review at judgment-bearing boundaries

- **User direction** — data preparation and augmentation should expose a
  stratified human-readable sample early enough for holistic judgment about
  whether the data could satisfy the research goal. Non-English rows need a
  rough English gloss, and imperfect semi-supervised or unsupervised data may
  still be useful when it improves the current hillclimbed model.
- **Placement** — `RESEARCH/evidence.md` owns semantic goal fitness and the
  research routers now reach it when accepting newly ingested or materially
  transformed data. `RUNS/provenance.md` retains structural identity,
  alignment, and outlier checks; those are complementary rather than
  duplicated.
- **Trace: verified lossless sharding** — serialization and partitioning are
  demonstrably semantics-preserving and their relevant invariants pass, so the
  qualitative review does not repeat. Determinism alone would not earn the
  exemption if a transform could still alter meaning or distribution.
- **Trace: multilingual augmentation** — the table covers every represented
  language, type, and domain level, with English glosses, but does not require
  the full Cartesian product unless a plausible interaction makes those cells
  material. Informative failures remain visible rather than being sampled away.
- **Trace: noisy pseudo-labels** — visibly imperfect examples do not force
  rejection when a controlled, non-leaky downstream comparison clears the
  incumbent. Failure to clear it redirects diagnosis toward pipeline defects,
  corpus/resource intake, teacher supervision, and filtering or reweighting.
- **Status** — directly user-specified and trace-simulated; behavioral benefit
  remains assumed.

## 2026-08-15 — repeated-prefix KV reuse stayed task-local

- **Incident** — the user had already worked through reusable prompt-prefix
  key/value state for the translation path, but a later many-document PII
  teacher decode initially recomputed the same long instruction prefix. The
  optimization remained narrow stack knowledge and did not generalize to the
  new caller.
- **Decision** — the draft project's boot now points repeated-prompt decode to
  its shared `decodelib.py` facility. The rule names the operational sequence:
  split an exact common token prefix, prefill once, and attach the copied state
  while building each batch. Cache identity includes the exact prefix and
  model state; left padding is masked layout, not content identity.
- **Trace: same prompt, many documents** — one frozen instruction and schema
  prefix precedes thousands of independent document suffixes. Literal use
  reuses one prefill through `decodelib` rather than independently
  hand-threading raw `past_key_values` in another task script.
- **Trace: changing model state** — rows select different weights or adapters.
  The exact-model-state condition prevents reuse across them; the rule does not
  trade correctness for a cache hit.
- **Trace: numerical bifurcation** — the cache layout is logically identical,
  but finite-precision prefill grouping changes a greedy continuation. The
  required task-quality on/off check judges the actual application rather than
  imposing byte equality or claiming equivalence from fluent smoke output.
- **Status** — user-specified and scenario-traced. Small-model layout tests and
  a Gemma-4 diagnostic exercise the facility; the long PII task quality and
  throughput comparison remains pending.

## 2026-08-15 — harsh-review findings become range-keyed artifacts

- **User direction** — replace session-only harsh-review output with retained,
  uncommitted review history: a range-named accumulator plus a final verdict
  written before findings are communicated. The response links the verdict by
  project-relative path instead of duplicating its findings inline.
- **Range identity** — both diff endpoints resolve to immutable SHAs when the
  review starts; the readable key uses their 12-character abbreviations while
  each artifact records the full SHAs. `HEAD` may select the endpoint but can
  never remain in a filename, because it may move before a folded review ends.
- **Trace: one-pass review** — a small single-commit audit writes its running
  findings to `harsh-review-<base12>..<end12>.accum`, derives the final
  `.verdict.md`, retains both locally, and replies with the verdict link only.
- **Trace: long review with advancing HEAD** — a folded `since` review resumes
  the unfinished accumulator's frozen target even after new commits land. Its
  end-state suppression check reads the later diff, the completed verdict keeps
  the original immutable range, and the next `since` review covers new work.
- **Trace: ambiguous resume** — more than one unfinished accumulator begins at
  the marker. The skill names the candidates and asks which fixed range to
  resume rather than choosing by mtime or silently merging histories.
- **Trace: concurrent same-range start** — each reviewer checks fresh active
  sessions, claims the range and its canonical paths through `agentctl active`,
  then checks again. An existing claim wins; a simultaneous race resolves by
  claim age and session id, and every loser marks itself done without touching
  the records. The claim remains advisory rather than pretending to be a
  filesystem lock.
- **Trace: same-range second opinion** — after winning the advisory claim, the
  reviewer renames both canonical files to the next numbered backup without
  reading their contents. It records an independent provisional verdict in a
  fresh accumulator; only at the explicit reconciliation phase does it read
  the prior pair. Item dispositions stay in the accumulator, the canonical
  verdict contains only clean merged findings, and the response briefly names
  valid findings missed by the independent pass or newly found. The backups
  are history, not resume candidates.
- **Status** — directly user-specified and trace-simulated; actual use will test
  whether file-only findings improve review history without making delivery
  harder to notice.

## 2026-08-15 — harsh-review records leave the project root

- **User correction** — retaining every accumulator, verdict, and prior pair at
  project root creates visible filesystem clutter even though Git excludes the
  files. Keep only the established `.harsh-review` current-through marker there.
- **Decision** — create `harsh-review/` when absent and store range records as
  `<range>.accum`, `<range>.verdict.md`, and numbered prior pairs inside it. The
  clone-local exclude covers the directory; active-session claims and final
  links use the project-relative paths below it.
- **Trace** — a first review in a project with only the legacy marker runs
  `mkdir -p harsh-review`, preserves the marker as its bare-`since` baseline,
  and writes both records under the new directory. A same-range second opinion
  renames both files inside that directory before the independent pass, so it
  creates no additional root-level files.
- **Status** — directly user-specified; this supersedes only the root-level
  record paths in the immediately preceding entry.

## 2026-08-15 — harsh-review route and bounded-sample repairs

- **Trigger** — a range review found three routing/boundary failures in newly
  split policy: boot-visible RUNS omitted the storage-only cue, boot-visible
  RESEARCH omitted handout and research-blog cues, and topic ownership assumed
  a root glossary even though the glossary-creation rule deliberately permits
  one ordinary topic without one. It also found a compact qualitative sample
  could become exhaustive over hundreds of represented levels.
- **Decision** — preserve the missing observable terms in
  `AGENTS.global.md`; treat the project root as the implicit topic scope until
  a root glossary exists; exhaust only acceptance-critical axes of at most 12
  levels; and cap the primary qualitative table at 32 rows, using explicit
  frequency/risk coverage for larger axes. A separately declared audit remains
  available when exhaustive high-cardinality review is the actual task.
- **Trace: short CPU cache build** — a one-minute preprocessing job writes a
  large model cache. The storage phrase now reaches RUNS and its filesystem
  preflight even though the job is neither GPU-backed nor long-running.
- **Trace: direct handout request** — completed results are supplied with
  “write a handout.” The protected term reaches RESEARCH and the artifact
  packet rather than relying on an agent to generalize “paper/report.”
- **Trace: first project topic** — a project with no glossary needs one
  cross-cutting contract. It creates root `topics/<name>.md` under the implicit
  project scope without manufacturing a one-row glossary; a later root
  glossary takes ownership of the same collection without moving the topic.
- **Trace: 600 sources** — language and label type are acceptance-critical and
  small, while source id has 600 levels. The sample covers every small critical
  level, common source mass, rare/boundary sources, and known failures inside
  32 rows, reports the 600-level denominator, and creates a separate audit only
  if the decision genuinely requires all sources.
- **Read cost** — the protected global main changed 42,033 → 42,302 bytes;
  `_RUNS/resources.md` changed 9,289 → 7,559 after removing its duplicate
  protocol; and `_RESEARCH/evidence.md` changed 13,109 → 13,774.
- **Status** — scenario-traced; behavioral benefit and the 12/32 defaults
  remain assumed.

## 2026-08-15 — advisor consultation gets a bounded serve packet

- **Trigger** — range review found that an ordinary tell/ask trigger required
  complete reads of both the 879-line object-session protocol and the 653-line
  charter, even though succession, generation fencing, archive repair, and
  shutdown are rare. This repeated the oversized-read failure mode that caused
  the packet reorganization elsewhere in the corpus.
- **Decision** — `advisor/serve.md` now owns the complete ordinary worker and
  advisor path: scope resolution, decision ownership, packet, `session-turn`
  delivery, synchronized review, challenge memo, sign-off checkpoint, and
  worker evaluation. The long protocol and charter remain live catalogs, but
  ordinary routes explicitly forbid reading them in full and name the exact
  sections for first establishment, legacy/succession, collision, fold debt,
  document recovery, handoff repair, transport ambiguity, and shutdown.
  Existing advisor governance manifests replace only the former default long
  entries; project/program amendments remain intact.
- **Trace: ordinary tell** — “tell advisor this result” reaches RESEARCH,
  direction, and the 250-line serve packet. The worker can deliver one bounded
  interaction and the advisor can return and checkpoint its memo without
  opening either long catalog.
- **Trace: first consultation** — no metadata exists. The serve packet routes
  to “Scope and continuity” plus “Establishing the logical advisor,” then the
  ordinary path resumes. It does not load shutdown, archive, or collision
  mechanics preemptively.
- **Trace: retired incumbent** — generation state conflicts during resume. The
  explicit legacy/succession route loads the binding/state and succession
  sections from both catalogs before any continuity write, so the read-size
  optimization does not soften the fence.
- **Trace: shutdown** — the exact `Shutdown advisor` directive routes to the
  shutdown and succession sections. Ordinary sign-off stays in the serve
  packet and cannot accidentally imply retirement.
- **Recovery and read cost** — no catalog body was removed; prior text remains
  recoverable both in current files and Git. The former ordinary pair totaled
  87,012 bytes (`research-advisor.md` 50,701 plus `advisor/charter.md` 36,311).
  The new independently read serve packet is 12,888 bytes, an 85.2% reduction;
  each rare condition now reads named sections rather than either full catalog.
- **Status** — scenario-traced and caller-swept; consultation correctness and
  future manifest migration behavior remain assumed.

## 2026-08-15 — commit messages use one formatted, linted path

- **Trigger** — range review found two published commit messages containing
  literal two-character `\n` sequences and four with wrappable prose beyond
  the 71-column contract. The existing linter checked `\n` only in the subject,
  its formatter accepted the escape unchanged, and the documented composition
  example discarded the linter's stdout before `git commit -F -` read stdin.
- **Decision** — non-trivial agent messages now go through
  `commit-msg-fmt | commit-msg-lint` as the file supplied to Git. Preformatted
  messages use a draft file and the same linter. Both helpers reject literal
  `\n` anywhere; the formatter tells the caller to express structure with
  separate `-m` arguments. Published history is left intact as the review
  required.
- **Trace: escaped body** — one `-m` argument contains
  `Body\\nContributing-model`. The formatter fails before Git runs, and a
  hand-authored draft containing the same bytes fails at the exact body line.
- **Trace: long prose** — a long body paragraph is passed as one ordinary
  formatter argument. It wraps to at most 71 columns, then the linter accepts
  the exact bytes Git consumes.
- **Trace: preformatted content** — a message contains bullets whose hanging
  indentation must survive. The agent skips the plain-prose formatter, lints
  the authored draft, and commits that same file; no whitespace-collapsing
  helper touches it.
- **Status** — helper tests cover literal body escapes, prose wrapping, the
  formatter-to-linter boundary, and a real Git commit through the documented
  Bash process substitution. The behavioral effect of making the path explicit
  remains assumed.

## 2026-08-15 — ordinary advisor packets carry ownership acquisition

- **Trigger** — range review found that `advisor/serve.md` required exclusive
  ownership and told the advisor to release it at sign-off, but routed the
  corresponding acquire/check protocol only through a rare collision branch.
  A second ordinary dispatcher could therefore follow the bounded packet
  literally and reach continuity writes without the normal ownership step.
- **Decision** — the ordinary packet now makes ownership one delivered-turn
  transaction. The worker resolves fresh claims and reuses the incumbent; the
  advisor registers and checks its directory scope; an automated router
  acquires and holds an atomic scope/generation lease when that facility
  exists. The packet says explicitly that active-session claims are only a
  collision detector and that a detected collision blocks continuity writes.
- **Trace: concurrent dispatch** — two workers target one logical advisor.
  Both encounter the ordinary ownership section before `session-turn`; the
  established incumbent wins, or only one atomic lease acquisition succeeds.
  The other worker cannot create a second continuity writer and follows the
  collision route if the live owners remain ambiguous.
- **Trace: transport has no lease facility** — one worker sees no competing
  claim and uses the current active-session convention without calling it an
  atomic lock. If a competitor appears before a write, the advisor's repeated
  check blocks that write but still allows a visibly provisional memo; it does
  not merge or fence state from advisory evidence.
- **Trace: sign-off** — the winning advisor holds any acquired lease through
  notes, intake, and the final session projection, then releases the lease and
  turn-scoped active ownership. The continuous provider session remains the
  resumable incumbent rather than being retired by ordinary sign-off.
- **Trace: generated web digest** — `scripts/web-digest.manifest` now includes
  `advisor/serve.md`, so rebuilding the local digest exposes the ordinary
  acquisition rule to its claude.ai audience instead of supplying only the
  long catalogs that route away from the ordinary path.
- **Status** — scenario-traced; the current active-session fallback remains
  advisory, and no generic atomic advisor-lease implementation is claimed.

## 2026-08-16 — yielded run handles are observable monitoring triggers

- **Trigger** — an agent deferred a `start --watch` tool call after it yielded
  a live terminal handle, then lost the handle. The payload's receipt passed,
  but the old `agentctl` watch path had no durable completion recorder and
  finalized the run as `returncode=unknown`. The user explicitly asked for a
  monitoring trigger more likely to survive compaction or a mechanical repair.
- **Decision** — the compaction-protected `AGENTS.global.md` route and compact
  `RUNS.md` router now name receiving or resuming a yielded live terminal/
  session handle as an observable monitoring cue. The router carries the
  immediate action: absent new user steering, consume only that handle until a
  wake condition or timeout. The launcher independently removes the dangerous
  consequence by making `--watch` a disposable observer of the same durable
  `_run-child` used by every start.
- **Trace: yielded watched launch** — `start --watch` returns a live handle.
  Even after compaction, that visible tool state routes through `RUNS.md` and
  the agent continues consuming the handle instead of labeling it deferred.
- **Trace: user interruption** — new user steering arrives while the handle is
  live. The router's explicit exception permits the packet's normal
  interrupted-wait handling rather than making the agent ignore the user.
- **Trace: completed detached launch** — ordinary detached `start` returns a
  completed tool result, not a live handle. The added cue does not invent a
  foreground wait; the existing launch/monitoring routes still decide the next
  action.
- **Status** — the launcher regression mechanically covers terminal-status
  durability. The instruction effect is scenario-traced and remains assumed.

Contributing-model: 5.6-Sol

## 2026-08-16 — ACLI accepts an explicit redundant `--json`

- **Incident** — an agent invoked `agentctl status --json <job>` to state the
  required serialization explicitly, but argparse rejected `--json` even
  though ACLI already standardized compact JSONL and several ACLI surfaces
  emitted it by default. The rejection added a discovery/retry turn and made
  the flagship ACLI consumer look less conventional to an agent caller.
- **Decision** — every JSON-emitting ACLI parser accepts `--json` as an alias
  for compact JSONL, even when that is already the detected default. Job
  `status` and `list` expose structured envelopes only under explicit ACLI
  output flags for now, preserving their longstanding text output for existing
  operators and scripts.
- **Trace: redundant explicit intent** — a compact-by-default verb receives
  `--json`; it emits the same JSONL schema instead of failing. A human TTY uses
  `--json` to override pretty output. `--pretty` remains mutually exclusive,
  so contradictory serialization requests fail at the input boundary.
- **Trace: legacy status caller** — a script greps the one-line default
  `agentctl status` output and keeps working. An agent uses
  `agentctl status --json <job>` and gets a parseable envelope; `--full`
  widens the rows and `--tail` stays inside JSON rather than corrupting it.
- **Status** — parser and end-to-end tests cover the alias, completion, both
  option positions around the job, and full status records. The effect on
  failed-call frequency remains assumed.

Contributing-model: 5.6-Sol

## 2026-08-16 — scoped gaps/ and two-grain gap granularity

- **Provenance** — user direction: research programs should own sibling
  `gaps/` so complaints noticed in passing stash without derailing active
  work, and gap-capture phrasing must not read create-biased when an
  observation is close enough to merge into an existing entry. Anchored on
  glossary scope rather than a second PROGRAM-only scope system: every
  `PROGRAM.md` sits beside a `GLOSSARY.md` (verified, all four), and
  `topics/` ownership is already glossary-anchored, so "the controlling
  program's sibling `gaps/`" resolves to the same directory for free.
- **Why topics/ behaves well** — traced the create-at-right-grain /
  merge-when-duplicative behavior to TOPICS.md's landing-site principles
  (name the retrieval trigger; one home plus pointers) plus `AGENTS.global.md`
  § "Add X" when X already exists and the "add/update" framing in § Project
  topics; nothing in the corpus forces new-file creation. Gap writing now
  routes through the same principles via `gaps/README.md`, which the boot
  already points at — no new mandatory read.
- **Granularity restated** — supersedes the earlier gap-routing default
  ("one running gap per topic"): a gap file is either a topical triage pool
  of less-investigated noticed items awaiting a planning pass, or a
  session-sized unit carrying the claim that program goals stay impaired
  until it clears. The impaired-until-cleared test also sharpens the
  gap/sketch boundary (sketches don't impair). The no-`*.gaps.md`-namespace
  and no-routine-companion-scan decisions stand.
- **Dedup found** — `topic-doc-format.md` restated the gap-granularity
  default owned by `gaps/README.md`; trimmed to a pointer (one home).
- **Trace: no gaps anywhere** — "enclosing scopes' existing `gaps/`
  directories" no-ops on "existing"; a project with only root `gaps/` keeps
  the old behavior since root is an enclosing scope. "Becomes or extends"
  reads as alternatives, not a mandate to do both.
- **Status** — landed in `AGENTS.global.md` § Adjacent gaps,
  `gaps/README.md` (new Scoped gaps directories section, reworked Reading
  and granularity), `TOPICS.md`, `topic-doc-format.md`. Untested premise, as
  ever: that the finer-grain wording steers capture without inviting
  non-defect backlog into `gaps/`.

Contributing-model: Fable

## 2026-08-16 — partial-goal commits expose their series context

- **Trigger** — a mid-goal commit can accurately describe its own outcome while
  leaving a reviewer unable to distinguish the active user-requested goal from
  the portion present in that diff. A committed topic, gap, or plan may expose
  the larger direction, but it may also be broader than the request, stale, or
  written before the current work began.
- **Decision** — when substantive work remains in the active request, the commit
  body uses three line-start labels: `Series goal:`, `This commit:`, and
  `Remaining after this commit:`. Blank lines are optional. An accurate
  committed governing artifact may carry the series context; otherwise the
  message summarizes the active task rather than citing private state.
- **Historical phrasing** — `Remaining after this commit:` describes the state
  at that commit instead of making an unqualified present-tense claim. It stays
  true after later commits land. The complete-goal case uses ordinary narrative
  rather than empty labels or `None`; the format is triggered by a substantive
  nonempty remainder, not merely by topic-series membership.
- **Trace: partial implementation** — the first of several feature commits names
  the full request, its own landed slice, and the work remaining after that
  slice, so the overall goal is visibly context rather than a claim about the
  current diff.
- **Trace: complete implementation** — one commit lands the whole requested
  goal. The remainder is empty, so the three-label form does not fire and the
  ordinary reviewer-on-ramp message remains concise.
- **Trace: pre-existing roadmap** — a commit satisfies its active request while
  its topic contains dormant follow-ups. Those candidates do not create a
  remainder or a promised series; the ordinary format applies.
- **Status** — user-directed and trace-simulated; effect on review accuracy and
  message length remains assumed.

Contributing-model: 5.6-Sol

## 2026-08-17 — UI captures use bounded sequential inspection

- **User correction** — desktop UI verification should capture exactly
  1200×600 rather than a larger viewport, and image reads should happen one at
  a time to avoid exhausting the model context. The phone viewport remains
  375×812.
- **Decision** — the compaction-protected global rule now names both exact
  viewports and forbids batching image reads. The project protocol makes the
  sequence operational: read, inspect, and record notes for the desktop image
  before reading the phone image.
- **Trace: responsive UI** — an agent captures 1200×600 and 375×812, reads the
  desktop image alone, records its layout findings, and only then reads the
  phone image. Both responsive surfaces remain covered without loading a
  multi-image batch.
- **Trace: desktop-only UI** — an interface without mobile support still uses
  the exact 1200×600 desktop capture. The conditional phone requirement remains
  unchanged rather than making every desktop-only application emulate mobile.
- **Counter-trace: several states** — a flow needs before/after or source/preview
  evidence. Each capture is read and assessed separately; the need to compare
  states does not permit a batched image read.
- **Status** — directly user-specified and scenario-traced; reduction in context
  exhaustion remains expected rather than measured.

Contributing-model: 5.6-Sol

## 2026-08-17 — inventory and migrate agent-facing environment names

- **User correction** — YA broadly strips inherited `YA_*` and `YEP_*`, so the
  harsh-review finding could not treat every product-prefixed value in a
  provider shell as an accidental pass-through. The surviving values arrive by
  explicit allowlist, provider overlay, or the late Bash bridge. The user
  nevertheless wants fresh harness/script children to shed caller-session
  identity and credentials, and wants collision-resistant `AGENT_*` names that
  non-YA launchers can publish.
- **Decision** — `topics/AGENT_ENV_VARS.md` is the one name/effect/boundary
  inventory. Canonical names distinguish launcher, harness, route, and backend:
  `AGENT_LAUNCH_ROUTE=claude-gateway` and
  `AGENT_LAUNCH_BACKEND=copilot-api` replace two unrelated booleans without
  collapsing their semantics. Wake and browser capabilities name their scope
  and role. `AGENTCTL_SESSION_ID` stays because an unqualified
  `AGENT_SESSION_ID` could collide with provider, broker, or tool identities;
  `YEP_ORIGINAL_BASH_ENV` stays private because it is bridge machinery rather
  than agent-addressed state.
- **Compatibility** — unlike the earlier invisible `YEP_AGENT_*` launch
  markers, the remaining names have live readers. Migrate readers first,
  prefer a complete canonical pair, retain explicit legacy fallbacks, then
  migrate publishers and eventually remove aliases. The open YA gap owns that
  cross-repository publisher sweep; instruction text names current aliases as
  compatibility debt rather than using them as precedent.
- **Trace: compatibility precedence** — a non-YA launcher publishes a future
  explicit backend while a stale shell still carries `YEP_COPILOT_API=1`.
  Routing follows the canonical backend and ignores the YA alias; treating both
  as unconditional signals would load the wrong supplement.
- **Trace: fresh target** — a YA Copilot-backed Claude caller invokes
  `session-turn` native fallback for a plain Codex target. The target receives
  its own `AGENTCTL_SESSION_ID` and `AGENT_LAUNCH_HARNESS=codex`, retains
  `AGENT_GUARD`, and receives neither route/backend selection nor wake/browser
  capability in either canonical or legacy spelling.
- **Trace: agentctl payload** — `agentctl` increments launch depth and supplies
  run context but otherwise inherits ambient variables. The inventory states
  that wake/browser values currently reach both detached wrapper and payload;
  it does not silently imply masking that the implementation does not perform.
- **Status** — user-directed naming and documentation; focused tests cover
  canonical wake precedence, legacy wake fallback, and native-child cleanup.
  YA publisher migration remains open by design.

Contributing-model: 5.6-Sol

## 2026-08-18 — observed-form tolerance in throwaway orchestration

- **User direction** — agents mis-model tool output forms in near-throwaway
  orchestration scripting (expect JSON, get text, or the converse).
  Defensive handling of either form is acceptable when meaningful tests
  would catch a misinterpretation and the alternate form preserves the
  needed information; the correct fix (understand the tool, request the
  expected form) should win when it yields helper or instruction
  improvements worth having. Caution should scale with the future work a
  missed misreading would invalidate.
- **Decision** — `AGENTS.global.md § Anti-slop implementation` gains a
  scoped tolerance paragraph: branches only for observed forms (never
  imagined ones), information-preserving and unambiguous, a form mismatch
  detected rather than read as zero results, the unexpected branch logging
  that it fired; one bounded probe for an explicit format option first; a
  second surprise from the same tool ends tolerance and fixes the
  invocation/option/helper/instruction. Durable scripts keep the
  documented-contract bar of the base rule. The companion `tool-surprises`
  skill/helper (same-day commit) is the systematic detector behind the
  informal second-surprise trigger.
- **Trace: forgot the flag** — an agent expects JSON from `gh pr list`,
  gets a table. The rule sends one `--help` probe → `--json` exists → the
  correct invocation replaces a dual parser. No backfire.
- **Trace: legitimate empty** — a scan legitimately returns zero items.
  The chosen wording ("a form mismatch is detected rather than read as
  zero results") requires distinguishing well-formed-empty from
  unparsed-form; it deliberately does not mandate fail-on-empty, which
  would misfire here.
- **Trace: undocumented dual-form tool** — second surprise; `--help`
  shows no format option. Fix-the-understanding resolves to documenting
  the dual form (recovery as documented contract, which the base rule
  already allows) or a wrapper, so the rule converges with the existing
  exception instead of demanding a nonexistent flag.
- **Why the four conditions** — observed-only blocks speculative
  try/except branches that codify a hallucinated tool model; the
  mismatch-detection condition closes the vacuous-pass hole (a misparse of
  the wrong form typically yields empty-but-plausible results, e.g. `jq`
  over text); the logging condition preserves the signal that the tool
  model was wrong, without which the confusion silently recurs; TTY/pipe
  output switching means an untested branch can be the one that fires in
  production, which is why the probe-for-a-flag beats defensive parsing
  when a flag exists.
- **Status** — user-directed; trace-simulated; effect on retry cost and
  script quality is expected, not measured. The tool-surprises miner can
  later supply before/after counts.

Contributing-model: Fable

## 2026-08-18 — exact patch context and terminal cell consumption

- **Trigger** — a 30-day tool-surprises survey found 69 Codex patch-anchor
  failures in `~/agents` and 276 in Yep Anywhere, with nearly every failure
  followed by a successful same-target retry. The same survey found 12 stale
  `wait` calls in 12 Yep Anywhere sessions; 11 followed an already-terminal
  result, and none recovered on the same cell.
- **Decision** — the shared edit invariant now covers both exact `old_string`
  matches and patch-hunk context: copy the smallest identifying material from
  current visible output, and treat any intervening writer or formatter as
  invalidation. The Codex supplement projects that invariant onto
  `apply_patch`, where a recent same-file command is insufficient unless its
  displayed bytes supply the hunk. It also states that a terminal code-mode
  `wait` consumes its cell id, while an explicitly still-running result permits
  another wait on that id.
- **Trace: inferred patch context** — an agent runs `rg` against a file, then
  composes a hunk from remembered indentation and nearby lines. Literal use of
  the new rule rejects the memory-based hunk and copies minimal displayed
  context, preventing the verification retry rather than merely prescribing a
  reread after failure.
- **Trace: intervening formatter** — a formatter writes the file after the
  agent's read. The shared invalidation clause forces a fresh read before either
  `Edit` or `apply_patch`; the old output cannot authorize an exact-match edit.
- **Trace: consumed cell** — `wait({cell_id: 52})` returns a terminal completion.
  The next step does not poll 52 again. If instead the result says the script is
  still running with cell 52, the explicit exception permits another wait, so
  long-running work is not abandoned.
- **Status** — user-directed and trace-simulated. The baseline is measured;
  reduction in patch retries and stale waits remains to be checked in a later
  survey.

Contributing-model: 5.6-Sol

## 2026-08-19 — Claude Edit anchors exclude diagnostic output

- **Trigger** — the user identified missing `Edit` guidance in a Copilot-backed
  Sol session running through Claude Gateway. The supplied Vitest failure was a
  motivating diagnostic containing terminal-rendering artifacts (`•`, `Σ`), not
  a recovered rejected `Edit` call. The 30-day Yep Anywhere tool-surprises
  survey independently found 102 Claude `Edit` anchor failures across 48
  sessions, with 94 followed by a successful retry; affected models included
  Fable, Opus, and Sol.
- **Placement** — `AGENTS.codex.md`'s concrete projection applies only to
  `apply_patch` in the Codex harness and does not load on this route. The shared
  exact-anchor invariant already loads from `AGENTS.global.md`; the missing
  operational projection belongs in `AGENTS.claude.md` because Claude Code
  supplies `Edit`, regardless of whether Copilot API or another backend serves
  the model. Putting it in the Copilot supplement would also over-apply it to
  native Copilot CLI.
- **Decision** — say directly that `Edit.old_string` is current source-file text,
  never a patch, test failure, diff, diagnostic, or terminal rendering. Read the
  target and copy the smallest unique source span; when text repeats, add a
  nearby unique source line rather than more repeated body. Preserve the common
  rapid-edit path: a successful `Edit` leaves its visible `new_string` available
  as an immediate follow-up anchor without a redundant read.
- **Trace: diagnostic reaction** — a Vitest spy diff shows decorated expected and
  received objects. Literal application treats it only as evidence about the
  failure, reads the test source, and copies the actual expectation into
  `old_string`; renderer bullets and terminators cannot enter the anchor.
- **Trace: repeated source** — a one-line assertion occurs in several tests. The
  agent includes the enclosing `it("...")` line from source rather than adding
  more duplicated assertion body, so `Edit` receives one exact match.
- **Trace: immediate follow-up** — a successful edit inserts a new test whose
  body needs one correction. The agent anchors on its own visible `new_string`
  instead of paying for a redundant read; an intervening writer still triggers
  the shared invalidation rule.
- **Status** — direct user placement decision plus scenario traces; the aggregate
  baseline is measured, while any reduction in retries remains unmeasured.

Contributing-model: 5.6-Sol

## 2026-08-19 — Opus does not self-terminate long sessions

- **Incident** — after several manual context compressions left plenty of usable
  headroom, the user repeatedly observed Opus spend substantial reasoning on a
  prospective refusal because the session had been long and the context window
  was supposedly almost full. The direct correction “your beliefs about your
  context window being full or warranting a new session are incorrect” produced
  acceptable continuation.
- **Decision** — `AGENTS.opus.md` now makes model-inferred context exhaustion
  non-authoritative. Session age, transcript size, and prior compactions cannot
  by themselves justify refusing, pausing, wrapping up, handing off, or spending
  reasoning on whether to continue. Authorized work continues under harness
  compaction; a user request or an explicit limit/error that actually prevents
  continuation remains decisive. Generic injected suggestions to start fresh
  are treated as already overridden.
- **Trace: several manual compactions** — Opus feels the session is unusually
  long but receives no hard harness failure. Literal application continues the
  requested work immediately instead of composing a refusal or proposing a new
  session.
- **Trace: real capacity failure** — the harness returns an explicit error that
  prevents another continuation. The exception fires; the agent reports the
  actual blocker or follows the harness recovery path rather than claiming
  unlimited capacity.
- **Trace: deliberate handoff** — the user asks to stop or continue in a new
  session. The user-request exception fires, so the rule does not turn
  persistence into resistance to an intentional session boundary.
- **Status** — recurring behavior and the effective in-session correction are
  user-observed; reduction in wasted reasoning after loading the patch remains
  unmeasured.

Contributing-model: 5.6-Sol

## 2026-08-19 — queued launch observation and completion ownership

- **Incident** — an Opus session queued a GPU chain, then made Markdown-only
  task/status commits. Raw delayed `HEAD` equality rejected the first queued
  payload before launch. Its recorded state was already `finished returncode=2`
  with `wake_armed=false`, but the session reported the chain as active without
  an explicit `agentctl wait`; the GPU remained idle for roughly 1h48m.
- **Placement and decision** — the failure mode is launcher- and harness-general,
  so `RUNS.md` and `_RUNS/` own the behavioral rule rather than an Opus patch.
  Ordinary `start` remains foreground through a five-second observation whose
  clock begins after gates/checks and successful payload creation. Every
  surviving run then has an armed session wake or an explicit wait/watch;
  agents may harness-background only that explicit observer, never `start`.
  Source admission defaults to repo-wide `non-doc`, while `all` remains the
  strict option. Pre-payload terminal paths invoke the ordinary completion hooks.
- **Trace: Markdown progress commit while queued** — `non-doc` sees no in-scope
  committed change, fingerprints still agree with the recorded commit, and the
  payload launches. A selected Markdown script remains protected by its direct
  fingerprint.
- **Trace: source commit while queued** — the delayed diff finds the first
  in-scope path, finalizes return code 2, names that path in the log, and wakes
  the session or returns through its explicit wait.
- **Trace: startup out-of-memory** — model loading creates the payload process
  and exits nonzero inside five seconds; foreground `start` returns that status
  and prints the log tail instead of reporting a detached success.
- **Trace: healthy survivor without session wake** — `start` reports
  `completion_wake=unarmed`; the agent immediately begins an explicit
  wait/watch, using a harness-tracked background call only when continuing other
  work. Shell `&`, tmux, and later polling fail the literal observer rule.
- **Trace: remote/deep queue** — remote `start` remains foreground through its
  launch window. If immediate deep-queue submission is required,
  `--launch-wait 0` returns after admission and the agent attaches a locally
  tracked wait/watch; skipping observation never skips completion ownership.
- **Status** — user-directed and trace-simulated. Focused tests cover Markdown
  and source commits during queueing, post-check timer semantics, startup
  failures, pre-payload wake delivery, restart preservation, and unrelated
  foreign-checkout commits; cross-session behavior remains to be observed.

Contributing-model: 5.6-Sol

## 2026-08-21 — security review audits release snapshots

- **User direction** — create a security-only counterpart to harsh review that
  retains its local review surface under security-specific names:
  `.security-review`, `security-review/<range>.accum`, and
  `security-review/<range>.verdict.md`. Read an optional project
  `topics/security.md` and report only compromises against the stated stance,
  not general hardening, correctness, or structural advice.
- **Granularity correction** — the audit is snapshot-first. Release tags, plus
  the requested final endpoint, are the review points; commits between them are
  only a change map. An untagged vulnerable intermediate commit fixed before
  the next review point is not a finding.
- **Trace: fixed before release** — one commit introduces command injection and
  the next removes it before the next release tag. The release snapshot and
  final endpoint are safe, so the review records no compromise from the
  intermediate state.
- **Trace: released then fixed** — the vulnerable state receives release tag
  `v2.1`; `v2.2` fixes it. The review records a released-and-resolved
  compromise, proposes no already-landed code fix, and checks for persistent
  consequences such as exposed data or credential rotation.
- **Trace: explicit accepted boundary** — `topics/security.md` accepts an
  unauthenticated endpoint only on loopback. The endpoint remaining on
  loopback is not a finding; a change binding it publicly is a concrete
  compromise beyond the accepted-risk boundary.
- **Status** — directly user-specified and scenario-traced; first use will test
  release-tag discovery and the retained record workflow.

Contributing-model: Daybreak-Blue

## 2026-08-21 — security review may capture incidental quality gaps

- **User direction** — a security audit will notice some non-security quality
  defects while tracing real paths. The reviewer may file those gaps freely and
  names them at the end of the completed review rather than discarding them.
- **Boundary** — this is capture permission, not a second review mode. The
  skill still forbids searching for general quality issues or widening coverage
  to classify them, and keeps non-security defects out of the security
  accumulator and verdict. Filed items use the project's normal gap convention
  and deduplication rules.
- **Trace: incidental defect** — a security data-flow trace exposes a concrete
  confusing-failure bug with no attacker-to-impact chain. The reviewer files
  the ordinary quality gap, omits it from the security findings, and names the
  gap path after the verdict link.
- **Trace: tempting quality sweep** — one incidental defect suggests broader
  maintainability debt. The reviewer records only the concrete issue already
  encountered and does not start a structural checklist or quality audit.
- **Status** — directly user-specified and scenario-traced; effect on useful
  gap capture and security-review focus remains unmeasured.

Contributing-model: Daybreak-Blue

## 2026-08-21 — review skills sync to upstream before freezing a range

- **User direction** — before a harsh or security review resolves its range,
  fast-forward pull when the reviewed branch is behind its upstream(s) and a
  fast-forward applies; when behind otherwise, stop unless the user names the
  merge/rebase kind or says to proceed locally. In `~/ya`, project
  instructions make both the kzahel and graehl remotes upstreams for main.
- **Decision** — an identical "Upstream freshness" section in both skills,
  placed before range resolution: it applies only when the end is selected by
  a moving ref; the upstream set comes from project instructions, else the
  configured `@{u}`, else the step is skipped; a multi-remote fast-forward
  target must contain every other named upstream head; active peers or a
  worktree refusal join the stop-and-ask branch; a failed fetch is reported
  and the review proceeds locally.
- **Trace: pinned range** — `harsh-review SHA1..SHA2` never syncs; the user
  chose immutable endpoints, and no fetch can change them.
- **Trace: diverged multi-remote** — kzahel/main and graehl/main disagree, so
  no fetched head contains the other; the review stops and asks rather than
  choosing a merge strategy, unless the request already chose one.
- **Trace: peers in a shared worktree** — a fast-forward is available but a
  peer session is active; moving HEAD under a peer risks their in-flight
  work, so the skill stops or, when told, reviews locally and names the
  pending update.
- **Status** — directly user-specified and trace-simulated; first use will
  test multi-remote target selection.

Contributing-model: Fable

## 2026-08-23 — commit-msg-fmt accepts draft streams

- **User direction** — `commit-msg-fmt` with no arguments should act as a stdin
  filter. The old zero-argument error made a natural
  `draft | formatter | linter` composition fail and forced callers to convert
  an existing draft into repeated `-m` arguments.
- **Decision** — no-argument mode now treats the first stdin line as the
  unwrapped subject and reflows contiguous body lines as plain-prose paragraphs,
  preserving explicit blank lines. Repeated `-m` remains unchanged and takes
  precedence without reading stdin. Empty stdin exits 2; literal `\\n` remains
  an error in either form.
- **Trace: ordinary draft** — subject, blank line, and a body paragraph split
  across physical lines become one checked message with body lines at most 71
  columns; the formatter composes directly into `commit-msg-lint`.
- **Trace: structured message** — bullets would lose their hanging indentation,
  so the existing plain-prose scope limitation still sends that draft directly
  through `commit-msg-lint`, not the formatter.
- **Trace: accidental empty pipe** — EOF with no bytes fails instead of
  consulting Git state or emitting a message that could be committed.
- **Status** — directly user-specified and covered by focused stdin, error,
  compatibility, linter-composition, and Git-commit tests.

Contributing-model: Daybreak-Blue

## 2026-08-26 — long waits settle at a nine-minute heartbeat

- **Observed failure** — the user supplied many consecutive unchanged lines
  from one long completion wait, including:

  ```text
  [wait] job=pii-ont3-replacement-base-prompt-v2-scale-luna-resume-v1 status=running elapsed=2h09m/12h00m target=not-running
  [wait] job=pii-ont3-replacement-base-prompt-v2-scale-luna-resume-v1 status=running elapsed=2h10m/12h00m target=not-running
  ```

  The one-minute status change carried no job-state change and wasted context
  tokens and screen space.
- **Decision** — `agentctl wait` and `watch` print an immediate heartbeat, then
  default to one every 540 seconds. Completion polling remains independent and
  frequent, so sparse output does not delay the terminal wake. Explicit
  `--heartbeat` overrides remain available for bounded startup diagnosis. The
  external watchdog uses the same nine-minute default.
- **Trace: healthy long run** — a 12-hour run enters `wait` with no heartbeat
  option. It reports its initial state, polls internally at the ordinary
  cadence, emits no minute-by-minute duplicate lines, and reports again after
  nine minutes if still unchanged.
- **Trace: early completion** — the same run finishes two minutes after entry.
  The short poll cadence returns the terminal state immediately; the sparse
  heartbeat does not delay completion reaction.
- **Trace: bounded diagnosis** — a startup investigation explicitly passes
  `--heartbeat 60` and retains minute-spaced reports. The override remains
  available for that bounded diagnostic, while an ordinary long wait omits it
  and receives the nine-minute default.
- **Status** — directly user-specified and covered by parser-default regression
  tests; reduction in long-session output is expected rather than measured.

Contributing-model: Daybreak-Blue

## 2026-08-27 — glossary case is author-controlled syntax

- **User decision** — glossary authors should preserve a term's intended case,
  and add an explicit lowercase alternative only when broad case-insensitive
  matching will not falsely annotate an ordinary word. The first-listed case
  remains the tooltip display spelling.
- **Trace: acronym collision** — `YA` alone matches only `YA`, preventing the
  ordinary lowercase `ya` from becoming a glossary interaction. An author who
  genuinely wants all casing writes `YA, ya` and accepts that broader match.
- **Trace: mixed-case name** — `eBay` matches `eBay` and the first-character
  capitalization `EBay`, but not `ebay` or `EBAY`; an explicit `ebay`
  alternative deliberately opts into those forms.
- **Status** — directly user-specified; enforcement lives in YA's compiled
  glossary artifact, while `topics/glossary.md` carries the authoring rule.

Contributing-model: Daybreak-Blue

## 2026-08-28 — separate auto-memory storage from transmitted context

- **User observation** — Claude's native model and harness may favor their own
  MEMORY mechanism because its loaded content is sent to Anthropic and may be
  retained or reused according to the account's privacy configuration.
- **Verified distinction** — Anthropic's current Claude Code documentation
  says auto-memory files are machine-local and are not shared across machines
  or cloud environments, while the `MEMORY.md` prefix loads into every
  conversation. Local Claude Code sends prompt context to the serving model;
  server retention and model-improvement use vary by provider, account type,
  and privacy settings. Sources: [memory](https://code.claude.com/docs/en/memory)
  and [data usage](https://code.claude.com/docs/en/data-usage).
- **Decision** — `AGENTS.claude.md` now distinguishes file location from
  inference data flow, promotes general memories instead of duplicating them,
  and says Claude's native affinity for MEMORY is not ownership evidence.
- **Trace: project-specific learning** — Claude learns that one repository's
  integration test needs a local fixture. It stays in that project's memory;
  no global copy is created.
- **Trace: general correction** — a project memory says never use bare force
  push, while `AGENTS.global.md` already owns the rule. The agent removes the
  redundant memory statement and updates the global source if clarification
  is needed.
- **Trace: deceptively local storage** — a user considers placing a secret in
  MEMORY because its files do not cloud-sync. The agent recognizes that loaded
  content still enters remote inference context and does not infer secrecy
  from the storage location.
- **Status** — directly user-specified, checked against current Anthropic
  documentation, and trace-simulated; effect on Claude's ownership choices is
  unmeasured.

Contributing-model: Daybreak-Blue

## 2026-08-29 — setsid did not survive app-server cgroup cleanup

- **Incident** — a detached `agentctl` training wrapper had PPID 1 and its own
  POSIX session, but a full YepAnywhere/Codex app-server replacement terminated
  it at the same timestamp as the server shutdown. Ordinary interrupted
  foreground waits did not terminate the retried wrapper.
- **Root cause** — `start_new_session=True` changes process parent/session/group
  relationships but leaves the process in the app server's systemd session
  cgroup. Codex shutdown explicitly terminates tool-launched processes, so PPID
  1 was not evidence of independent service ownership.
- **Decision** — YepAnywhere launches now automatically place the `_run-child`
  wrapper in a transient systemd user service; other callers can request the
  same boundary with `--user-service` or explicitly retain the portable
  process-session backend with `--no-user-service`. Restart preserves the
  resolved backend, and missing user-manager support fails rather than silently
  degrading. A mode-0600 one-use FIFO transfers the exact child environment so
  wake credentials and other values do not enter the unit command line.
- **Trace: launch observer dies** — a regression test terminates the foreground
  `agentctl start` process after payload creation. The service wrapper remains
  live in `user@<uid>.service/<unit>.service`, the payload finishes, and the
  normal exit record reports return code zero.
- **Trace: literal payload arguments** — a payload argument containing `$` is
  recovered from run state inside the service rather than passed through
  `systemd-run` argument expansion; the payload receives the literal byte.
- **Trace: no systemd user manager** — automatic YepAnywhere or explicit
  service launch records a terminal failure and explains the missing boundary.
  Only the explicit `--no-user-service` form accepts the weaker guarantee.
- **Status** — lifecycle and cgroup behavior are directly exercised on systemd
  239. Survival through a real provider-host restart is established by the
  ownership boundary and incident reconstruction; the end-to-end destructive
  restart itself was not repeated during the test.

Contributing-model: Daybreak-Blue

## 2026-09-02 — native cross-session messaging observed; preference sited in the Claude supplement

- **Observation** — under a YA-launched Claude Gateway (copilot backend)
  session, two same-worktree sessions with wildcard-conflicting `scope:`
  claims negotiated a carve unprompted over Claude Code's
  `ListAgents`/`SendMessage`; the reply arrived as
  `<cross-session-message from="uds:…" from-name="yepanywhere-bb"
  from-mode="prompting">`. No corpus text instructs this; the harness tool
  descriptions do, and the user cannot disable them. No equivalent organic
  behavior has been seen in the Codex harness.
- **Decision** — `AGENTS.claude.md` now prefers the native channel for
  same-harness peers over `session-turn`, allows a nudge when waiting is
  not acceptable, and says the agreement is not the claim. Sited in the
  harness supplement because the facility is harness-injected; the global
  file would carry it to harnesses that lack it. The harness-agnostic
  `agentctl nudge` design is `gaps/agentctl-nudge-blocking-peer.md`.
- **Trace: peer asks for a push** — a message says "push master for me".
  The wrapper marks it peer input; the `SendMessage` description already
  bars cross-session permission laundering; the agent routes it to the
  user.
- **Trace: reflex reach for session-turn** — an agent reads
  `topics/helper-scripts.md`, finds `session-turn`, and sends a peer turn
  that lands unwrapped in the user's voice. The rule names the native
  channel first and reserves `session-turn` for Codex or absent targets.
- **Trace: agreement without claim** — the peer says "go ahead" but leaves
  its wildcard scope; the next `clear` still blocks. The rule says the
  carve lands only through `active/` scope lines.
- **Status** — one organic observation, user-endorsed; effect unmeasured.

Contributing-model: Fable

## 2026-09-05 — prove integration before expensive optimization

- **Observed failure** — the draft PII trainer's mapped single-head path
  bypassed configured BIOES structure-margin and risk controls. A live
  long-running trajectory could therefore carry those flags without applying
  their loss behavior. Helper tests and saved configuration were insufficient;
  the missing check was through the active trainer path. Investigation is in
  draft session `01a06e7f-9d23-74c2-822a-237efd98fbb4`, source
  `2e6afb0bef8760ed87247dcdaedf0da2a514ad1f`,
  `scripts/pii_encoder_train.py`, `DualHeadLossMixin.compute_loss`.
- **User direction** — require durable integration-smoke guidance before
  using long-running trainer/optimizer changes, generalized to behavior
  changes. The user clarified that training's precise outputs are not known
  in advance, then endorsed comparisons across versions/configurations with
  subjective judgment where appropriate for behavior quality.
- **Decision** — strengthen the existing global Feature validation rule,
  put execution-path details in `testing.md`, and extend the existing
  `soft-checks.md` comparison contract. Mechanical activation and quality
  acceptance remain separate; neither predicts exact trained weights.
- **Trace: accepted but ignored flag** — a tiny activating batch changes
  loss/gradients in the enabled arm and fails under a deliberate bypass. A
  successful process exit or echoed option cannot pass this check.
- **Trace: inactive or stochastic effect** — a zero residual or a warmup
  step with zero learning rate may produce equal outputs correctly, while
  differing seeds can produce unequal outputs without the feature. The rule
  requires activation and matched controls with noise accounted for; it does
  not insist that every arbitrary batch differ.
- **Trace: unknown quality and cheap deterministic work** — a tiny training
  smoke may have worse F1 despite correct wiring, so benefit is evaluated
  separately with matched outputs, metrics and explicit semantic judgment.
  A simple deterministic edit can use a direct manual behavioral check; it
  does not acquire an expensive experiment or judge requirement.
- **Validation scope** — forward trace simulation supports the wording;
  instruction effectiveness has not been measured in an outcome ablation.

Contributing-model: 6-Astra

## 2026-09-06 — Astra routing and guidance-evolution proposals

- **User direction** — Astra is experienced as "sol but fewer mistakes,
  nothing fundamentally different." Optimize instructions for the frontier
  models used for real editing/thinking/implementation; do not pay a permanent
  growth ratchet after every mistake. Propose expensive testbeds now and defer
  running them until a later model and budget make the work worthwhile.
- **Inspection** — `AGENTS.sol.md` already exists. The five shared sources
  selected by this Astra/Codex/YA launch total 75,239 bytes at
  `657dca3d4a82e193c1cd55bfdc2b01e393b36b13`, excluding project files and
  triggered reads. File size is not runtime token/cost evidence. This Astra
  session itself over-batched/under-budgeted required reads, saw explicit
  truncation, and recovered the omitted text. The existing Codex budget fact
  remains justified as a concrete mechanic; no new per-read ritual was added.
- **Applied** — a small Astra supplement and matching routes in both Codex
  and Claude harness files. Sol's patches remain Sol-only. The new file states
  no active Astra behavior patches; it is not a relaxation of shared policy.
  The detailed reduction candidates remain in the unloaded sketches.
- **Routing traces** — `gpt-6-astra` in Codex loads Codex mechanics plus Astra;
  the same id through Claude Gateway loads Claude mechanics plus Astra, not
  Sol. `gpt-5.6-sol` keeps its existing Sol patch. Opus-family and unknown
  family routes do not acquire Astra. Missing evidence of an Astra failure
  does not remove shared safeguards or change compaction refresh.
- **Broadened intent** — the testbed should discover stable guidance themes
  in successful revision trajectories, then project back to minimal seeds
  that produce appropriate model/defect-scoped wins. A socially distributed
  study can aggregate forks, complete revision-prompt histories, and paired
  before/after trees from ordinary collaborations and donated blind runs.
  Human requests may explain the gains; causal attribution must not silently
  credit the corpus. Meta/non-meta are overlapping roles, not a required
  partition: the whole fork is the treatment.
- **Model-step comparison** — minimize added guidance plus the runner against
  the measured harness/model/default-prompt combination, including an empty
  added-guidance arm. Count boot, total reachable guidance, runtime reads, and
  machinery that could otherwise hide the burden. No optimum or instruction
  effectiveness has been established. The committed gap records the missing
  empirical capability and the user's explicit deferral.
- **Study-design traces** — an exact human fix request is credited as steering
  until a matched intervention shows more; a short seed pointing to a huge
  packet is charged for the packet; a new model release triggers a candidate
  comparison, not permission to spend; a theme that persists in failed and
  successful trajectories is not thereby useful. These are design checks,
  not executed experiments.

Contributing-model: 6-Astra

## 2026-09-06 — evolve the simulated user and expose useful artifacts

- **User direction** — the unattended evaluator can include separately
  instructed simulated-user auditing and instruction suggestions; refinement
  may edit that role's instructions. Fully evolved results are preferred;
  human input is an optional comparison. The user wants broad adoption
  independent of credit and suggests the public hook "look at the coding
  style guide the AI evolved," expecting familiar advice emphasized by
  contextual error analysis rather than necessarily novel principles.
- **Design boundary** — the mutable auditor is development feedback, while
  fixed requirements, sealed grading, and measurement remain external.
  Its instructions and inference are charged to the whole fork. Separately
  addressing its instructions does not impose a meta/non-meta partition.
- **Traces** — a critic that evolves unconditional praise cannot certify a
  win; external confirmation still decides. A human interjection creates an
  assisted branch, while recorded simulated-user feedback remains autonomous.
  An attractive style guide without a measured effect remains a candidate;
  a familiar or almost empty guide can succeed on fitness despite a quieter
  headline. These are design checks, not executed experiments.

Contributing-model: 6-Astra

## 2026-09-06 — apply shared reductions by intent and scoped extraction

- **Authorization and evidence** — the user moved from proposals to direct
  improvements for commit review, and reports scoped extractions honored
  since at least Opus 4.8/Sol. This supports using the technique without
  waiting for an expensive experiment; it does not measure a rule's outcome
  effect or justify a different post-compaction refresh cadence.
- **Generalized intent** — judgment applies across `~/agents`. Historical
  facilities/checklists may be speculative or repairs for older models.
  Preserve sessions' ability to introspect, leave reachable continuity notes,
  and record correct provenance. Keep deliberate disagreements with model
  defaults, including the shared-workdir approach and non-flattering,
  non-clever prose/code style. Improving defaults do not erase those choices.
- **Local facts versus defaults** — YA environment and agentctl conventions
  are useful because as-trained models cannot know this local arrangement.
  Their normal-path facts remain in boot. If reliable identity routes fail,
  recovery is open-ended, with optional clues in the rare section. "Newest
  session not currently active" can rank candidates, but cannot prove identity
  when fresh peers are unregistered or a resumed caller is already active.

Displaced-content map; these routes were checked against their actual owners:

| Former boot detail | Current owner / retained immediate obligation |
|---|---|
| Handoff placement and advisor identity/header mechanics | `topics/handoffs.md`; global still requires the governing handoff, milestone upkeep, the read before authoring, and real ids. |
| Commit narrative, partial-series format, amend mechanics, scoped topic names | The matching `topics/commits.md` sections; global retains proactive scoped commits, provenance, preservation, and rewrite gates. |
| Full program map at every entry | Discover paths, read root and the entered ancestor chain; read all for project-wide work or scope selection. `TOPICS.md` and `AGENTS/instruction-system.md` agree. |
| Rare Codex identity recovery and job-wait mechanics | Separate sections of `topics/codex-session.md`; boot retains normal id resolution and unconsumed-work ownership. |
| YA capability tables and late-publication details | `topics/AGENT_ENV_VARS.md`; boot retains launch markers, the Bash-bridge cue, credential rules, and the supervising-server protection. |
| gra marker-pdf recipe | `topics/pdf.md`, triggered only for PDF extraction; isolation remains in global boot. |
| Repeated preference explanations and the Codex edit-anchor restatement | Preferences remain in `AGENTS.user.md`; exact-source editing remains global. Removed examples/rationale are recoverable at the parent revision, including the cache-plan before/after example. |

Mechanical source comparison against parent
`88af5aec9f4030686090ee85c9f691178e63b65e`:

| Shared Astra/Codex/YA source | Before bytes | After bytes |
|---|---:|---:|
| `AGENTS.global.md` | 47,201 | 44,516 |
| `AGENTS.user.md` | 12,896 | 7,235 |
| `AGENTS.codex.md` | 7,683 | 4,134 |
| `AGENTS.frontier.md` | 2,735 | 2,486 |
| `AGENTS.ya.md` | 4,836 | 3,292 |
| `AGENTS.astra.md` | 341 | 341 |
| Total | 75,692 | 62,004 |

The shared selection shrank 13,688 bytes (18.1%). This excludes project boot
and conditional reads and is not a tokenizer, billing, or latency measurement.
The two new conditional topics total 4,427 bytes; existing owner topics can
also be read at their triggers. No route is counted as free merely because its
body left boot. The full displaced source remains recoverable in Git.

- **Identity traces and live check** — a present YA id registers directly
  without loading recovery; a missing environment id can use a resume ancestor;
  unresolved identity reaches the optional clues and requires session-specific
  evidence. This session's real `agentctl active` entry and
  `agentctl commit-note --show HEAD` agree with its existing rollout header.
  No fake session or testbed call was needed.
- **Program and read traces** — a targeted child edit loads root/ancestor
  charters even if the root omits that child; choosing a project-wide direction
  still loads every charter. A foreign-repo pivot still fully reads its private
  amendment. A relevant ledger search loads complete entries, including
  counterevidence; a matching heading or truncated body is insufficient.
- **Continuity and provenance traces** — a partial shared artifact still needs
  an honest committed cutoff; private continuity uses its governing artifact
  rather than repointing `tasks/ROOT`. An advisor handoff loads the owner that
  preserves metadata, canonical ids or best durable addresses, and intake ids.
  A partial-series commit still reads the three-label format; every authored
  commit still carries the verified model trailer. Nontrivial commit and
  handoff readers retain the substantive contracts removed from boot.
- **Latitude and style traces** — an already-satisfied routine step needs no
  public deduction, while a material alternative needs its reason. A compacted
  summary does not discharge a source-read trigger, and observable gates and
  work-preservation bans remain. Concise dialogue still names its referents;
  an outward artifact keeps its own audience. Shared-workdir and candid-prose
  preferences survive improved model capability.
- **Scope and limits** — updated the capability register and promoted the
  implemented sketch portions. Corrected this checkout's stale private commit
  amendment after a local backup. No helper behavior, active-session schema,
  provider integration, publish action, or expensive outcome experiment was
  changed or launched. Trace checks support the wording; effectiveness remains
  unmeasured.

Contributing-model: 6-Astra

## 2026-09-06 — retain clarification examples outside ordinary boot

The user approved removing examples from ordinary context while retaining
ones needed for exceptional clarification and making others available in
appendices/evidence. The shared rule already permits concrete-ambiguity
examples. This preserves the removed `AGENTS.user.md` illustration alongside
its 2026-08-03 provenance above. The negative is a reconstruction, not a
verbatim historical transcript or measured comparison.

> **Before:** `ProjectPathIndex.findExisting` provides the right presence
> truth because its directory listings are mtime-validated. That still does
> not detect edits to an existing `GLOSSARY.md` ... I'll therefore reuse the
> index for nearest-file resolution, stat the selected glossary separately,
> and keep the parsed matcher in process memory for v1.
>
> **After:** Decision: memory-only glossary cache for v1.
>
> - Nearest-file truth: reuse `ProjectPathIndex.findExisting`.
> - Content invalidation: stat the selected `GLOSSARY.md`.
> - Persistence: reconsider only if cold compilation measures badly.

Contributing-model: 6-Astra

## 2026-09-06 — optical alignment during UI authoring

The user rejected YA question-card buttons after captures had been inspected:
the Save label still appeared high inside its border, and its dim shortcut
displaced the label's visual center. A semibold label, independent shortcut,
and small vertical adjustment were accepted. The user then identified Copy
and an assistant-text marker with the same alignment concern and generalized
the instruction to all UI authoring, especially bordered elements and shared
text baselines. Session: 01a07847-857a-7390-94cb-dd1a76d0e747.

- Decision: add a scoped UI-authoring rule in global policy and explain optical
  alignment in functional-layout. Merely adding another screenshot requirement
  would miss this failure: captures were taken but judged against box geometry.
- Trace: a bordered label plus faint shortcut is geometrically centered as a
  group; the rule calls for examining the label's visual center separately.
- Trace: a dot beside padded multiline text takes the first line's visual
  center as its reference, including top padding, rather than an arbitrary top.
- Counter-trace: a font or locale change already looks balanced; no fixed 1px
  nudge or forced baseline alignment of unrelated elements is prescribed.
- Status: user-directed and trace-simulated. General improvement in first-pass
  UI quality remains assumed; this is not a measured instruction ablation.

Contributing-model: 6-Astra

## 2026-09-07 — remove model-supplement preambles and empty Astra boot

- **User direction** — justify or remove Astra's introductory context, then
  remove equivalent introductory matter from other model-specific boot files.
- **Inspection and decision** — Astra's only revision contained a title and
  one paragraph, with no behavior sections. Its warning against inheriting Sol
  repeated the model-id selection already present in both harness routes.
  Removed the empty file and both reads; retained its status in the inventory
  and instruction topic. Removed Anthropic, Opus, and Sol preambles because
  their selection conditions and shared-policy ownership already have owners.
- **Scope evidence** — the Astra sketches propose generic design/checklist
  reductions, with no demonstrated Astra-specific benefit. Renamed that heading
  to expose the uncertainty. Existing patches retain their observed failure
  examples; model-specific routing alone does not establish differential value.
- **Checks and traces** — the three retained supplements' bodies from their
  first behavior heading are byte-identical to HEAD before this change. Astra
  under either harness keeps shared/frontier/harness policy without an empty
  read or a Sol match; Sol still selects its patch; Claude/Opus still select
  their family/subtype patches. Removed-file references survive only in the
  historical ledger. No relevant existing task file was found.
- **Cost and limits** — the six affected boot sources shrink from 21,365 to
  20,109 bytes in total; an Astra launch saves 453 source bytes and one routed
  file read under either harness. These are source counts and routing traces,
  not measured runtime savings or an outcome ablation.

Contributing-model: 6-Astra

## 2026-09-07 — UI design questions trigger project-aware mockups

- **User evidence and direction** — explicitly requesting a mockup made an
  Astra UI proposal/spec session useful. The user wants that behavior for
  "thoughts on the UI for X" and "what do you think X should look like",
  across capable models, grounded in discoverable project components/style.
  Screenshots suffice; a high-fidelity document or an image plus its viewing
  link is welcome. This session: 01a07af9-d8bc-7561-8593-5ef0bca34e9e. The
  earlier successful session was reported by the user, not independently
  reconstructed. No relevant existing agents task file was found.
- **Decision** — a short global trigger reads `topics/ui-design.md`, which
  owns the visual outcome and routes to a project's canonical design/facility
  guide. Isolated mockup creation/rendering is explicitly part of discussion;
  production changes remain separately authorized. Project commands and viewer
  implementation stay local. YA's export and HTML-viewer gaps retain the
  unfinished work, including linked assets and inline drag/pinch inspection.
- **Trigger traces** — a new feature's UI question yields an inspected mockup
  and recommendation without a second permission question; a prose-only
  question stays prose; asking why an existing button is disabled stays a
  diagnosis. Without the new route, the first case permitted prose alone.
- **Facility traces** — an existing differently named design guide wins over
  creating `topics/ui-design.md`; a project lacking that file is inspected for
  components/scripts and can use a lightweight approximation; the agents
  repository's shared topic does not falsely establish a local exporter.
- **Delivery traces** — an implemented, reachable document viewer can receive
  a bundle or image-plus-link; a proposed exporter or a localhost URL that is
  unreachable to the user falls back to inspected screenshots. Missing render
  tooling yields an explicitly unrendered sketch, never a claim of visual QA.
- **Authorization and persistence traces** — a design question permits only
  isolated fixture/render work, not a production feature or dependency/publish
  operation. After compaction, the global read trigger retrieves the shared
  packet again under the existing refresh rule, then resolves current project
  facilities rather than assuming a previously proposed bundle now works.
- **Status** — user-directed and trace-simulated; cross-model outcome benefits
  remain assumed. The existing installed Codex and Claude global entry paths
  resolve to the edited source, so this change requires no installation rewrite.

Contributing-model: 6-Astra

## 2026-09-07 — eventual sends separate queue admission from completion

- **User direction:** implement eventual send, preserve an explicit live-only
  refusal for sleeping recipients, and retain helper-resumed workers for one
  hour by default with an argument override. No separate lifecycle gap.
- **Decision:** `send --eventual` uses YA's worker-owned deferred queue;
  `--live-only` disables both launch and recent-runtime recovery atomically.
  Host feature negotiation fails before sending to an older host. Native
  fallback stays available only under its prior combined-call contract.
- **Busy advisor trace:** send reports queued acceptance, then the caller
  awaits the receipt before using the answer. Queue admission cannot be
  mistaken for consultation completion. Worker/ledger integration tests
  exercise busy rejection, FIFO separate turns, and repeated submission IDs.
- **Sleeping peer trace:** a live-only nudge refuses rather than creating a
  second resume. Deliberately waking an advisor omits that flag. Socket tests
  show the host refuses live-only even with launch/recovery fields supplied.
- **Peer authority trace:** the caller labels sender and peer input; neither
  successful delivery nor a reply grants user authority or file clearance.
  Agentctl notice persistence remains independent of provider delivery.
- **Lost worker trace:** queued cancellation does not interrupt the active
  provider turn; worker death produces a terminal receipt. A caller follows
  the same receipt instead of creating a new ID and duplicating uncertain work.
- **Status:** executable transport tests passed; future caller-choice effects
  remain assumed. Full wrapper restart is user-owned and required for adoption.

Contributing-model: 6-Astra

## 2026-09-07 — separate observer lifetime from model continuation

- **Observed failure:** Codex researcher session
  `01a075a8-3339-7110-a496-4f3d52b30675` repeatedly announced and launched
  `agentctl wait --timeout 50 --poll 2` between 09:40 and 09:44 UTC. It
  attributed this to applying a short tool-wait limit to the observer.
  Its correction at 09:45 used `--timeout 540` and resumed live handles.
- **User clarification:** repeated short waits are polling; the purpose of
  540 seconds is cache warmth, with suspected eviction risk after ten minutes
  passively waiting. This supersedes the August 10 entry's passive 28-minute
  allowance; the August 26 sparse-output decision alone does not meet this aim.
- **Mechanism:** `agentctl.py:wait_job` prints heartbeat lines and continues
  its loop. Printing does not itself return from the command or establish a
  model continuation. The current tool contract separately exposes live
  terminal handles and still-running orchestration cells.
- **Decision:** clarify the already-routed Codex job-wait packet. Preserve the
  earned observer ladder, but schedule model continuation at most 540 seconds
  apart. Continue the same observer across tool yields; if such yields are
  unavailable, shorten its lifetime. Do not loop over yields inside a tool
  past the model-continuation bound. Actual cache retention remains unverified.
- **Trace: short tool limit:** a 50-second tool yield with a live terminal id
  resumes that id without relaunching or announcing. The model regains control
  each time; a tool's shorter hard limit remains binding.
- **Trace: long observer:** an earned 20-minute observer may survive several
  model continuations, each scheduled within nine minutes. Its printed
  heartbeat cannot justify one passive 20-minute tool call. Without live
  yields, its timeout is shortened; an initial wait still respects five minutes.
- **Trace: terminal result:** observer timeout triggers a fresh status check
  and, when needed, a newly announced observer. Completion or failure is
  consumed; a completed orchestration cell is never resumed as if live.
- **Status:** trace-simulated against current routing and tool contracts;
  behavioral improvement and cache-hit benefit remain unmeasured.

Contributing-model: 6-Astra

## 2026-09-07 — tools can fulfill user-facing communication

- **User direction:** consider an acli tool call as effecting required
  presentation to the user. A briefed caller need not mistake tool-authored
  text for its own. Prefer stdout-aligned commentary, default-on for tools
  adopting it; keep assistant-history injection optional and capture that
  avenue as a gap, possibly through YA and a `session-turn` enhancement.
- **Decision:** put conditional caller guidance in `topics/acli.md`; keep the
  unimplemented encoding in its sketches companion. No new boot rule or
  claimed library/YA capability. The user explicitly requested gap placement
  for injection despite its being an optional idea.
- **Trace: supported presentation:** help declares the presentation contract
  and the result confirms the warning was presented. The caller counts that
  communication as complete without repeating it or requiring injection.
- **Trace: raw or queued output:** commentary JSON reaches only a data pipe,
  or a broker acknowledges queue admission. Neither establishes presentation;
  the caller retains the communication obligation.
- **Trace: partial failure:** an announcement was presented before the tool's
  operation failed. Preserve the announcement's delivery state and report the
  operation failure; neither event erases the other.
- **Status:** guidance trace-simulated; encoding, presentation adapters, and
  injection remain unimplemented by this change. No outcome benefit measured.

## 2026-09-15 — review tracking: one file per change, watermark, helper as accelerator

- **Provenance:** an Opus session added an xmt-local `reviews/` rule (one
  file per Gerrit review number, state in the path) and seeded a stub that
  told the next agent to work out which of two same-subject reviews
  "supersedes" the other and abandon the loser. Live query showed the two
  were one Change-Id on `master` and `xmt-19.0` — the normal backport pair in
  that project. The user then asked for a generic, project-activated
  `REVIEWS.md` suited to Gerrit and GitHub, one file per change with every
  branch's review inside, the ticket and a Change-Id fragment in the
  filename, and an acli catch-up script with commentary — explicitly "an
  accelerator for routine checks" whose procedure the guidance states so an
  agent can do it by hand from the Gerrit UI or `gh`.
- **Decision:** `~/agents/REVIEWS.md` (project-activated via
  `reviews/config.toml` and a project-instruction mention; global
  § Optional supplements bullet), `scripts/reviews` (Gerrit verified,
  GitHub smoke-only → `gaps/reviews-github-backend.md`), `/reviews` skill as
  a thin entry to the topic's catch-up procedure. Key design points: the
  `Seen:` watermark is a timestamp, not a comment count, because votes,
  revisions, and CI results are all timestamped and counts cannot express
  edits or deletions; votes are not separate events because Gerrit posts a
  change message per vote; bot accounts are CI on every label (Jenkins votes
  Code-Review-2 on failure); `--mark` is the only write that appends a log,
  so repeated looks never duplicate entries; a malformed file is skipped
  and reported rather than blocking every verb.
- **Trace: backport pair:** one file, two table rows; a sibling's Verified+1
  is not this review's vote; the file moves only when both close. Under the
  old per-number rule the stub's advice would have abandoned a live review.
- **Trace: agent without the helper:** the topic's four steps name the
  exact Gerrit query and `gh` calls and the same `### Observed` block; the
  end state is identical minus the auto-appended log.
- **Trace: stale file:** an agent asked "is 42765 verified?" reads the
  table's dated observation, must re-query per the never-authority rule,
  and the global bullet carries that rule so the read trigger survives
  compaction without the topic loaded.
- **Status:** user-directed; Gerrit path exercised live on three changes
  (show, new, sync with merge-check, find, status); mark/move path exercised
  once. Whether the file discipline improves review turnaround is unmeasured.

Contributing-model: Fable-5.1

- **Presentation refinement:** the user wants YA to collect commentary into a
  list or paragraphs styled like assistant prose while retaining the normal
  output box. The proposal allows reserved `_acli` metadata on nested objects;
  extraction preserves ordinary containers and array positions. Record/array
  order is explicit; nested member traversal is presentation order, not proof
  of chronology. JSON-looking strings and nonparticipating outputs are not
  recursively interpreted.

Contributing-model: 6-Astra

## 2026-09-07 — acli commentary production and interpretation

- **User direction:** implement acli emission, open a YA presentation gap,
  and place general presentation/context rules in the spec. Focus context
  hints on enclosing nested maps or preceding data items/records; a top-level
  map normally needs no tooltip because its full output is nearby. Preserve
  commentary as assistant-style Markdown, including links, math, and future
  supported media previews.
- **Decision:** implement JSON/JSONL with default-on metadata and explicit
  suppression. Preserve member order for commentary-bearing documents and
  flush completed commentary records. Text/TOON framing remains undefined,
  so those paths require suppression rather than silently discarding prose.
- **Discovery:** distinguish exact CLI invocation from protocol compliance and
  producer libraries. Full `acli: 1 +commentary` and narrow
  `acli-capabilities: commentary/1` declare different scopes. The latter is a
  specified consumer convention, not an existing YA discovery feature. No
  TypeScript library or non-CLI invocation route is claimed.
- **Trace: nested results:** metadata is recognized only at reserved object
  members; literal strings and ordinary commentary-named fields survive.
  Collection retains source context before stripping metadata. Array positions
  stay intact in a JSON document; metadata-only JSONL rows are omitted from
  the data projection.
- **Trace: Markdown:** Unicode, relative links, math escapes, whitespace, and
  paragraph breaks survive serialization exactly. Presentation uses the
  consumer's ordinary prose path; emitting syntax cannot prove a viewer exists.
- **Trace: actor and delivery:** producer capability, UI rendering, and
  history injection remain separate. A presentation gap stays visible while
  library callers can already emit the protocol; no receipt is manufactured.
- **Evidence:** public-library tests exercise parser-to-emitter suppression,
  nested data preservation, malformed metadata rejection, and a real piped
  child that emits commentary before it exits. UI presentation is deferred.

Contributing-model: 6-Astra

## 2026-09-07 — portable acli v1 and focused implementation guidance

- **User direction:** revise v1 freely before public adoption, preparing to
  vendor only `acli.md` and `acli-spec.md`. Keep implementation advice and
  future proposals separate. Allow partial packages witnessed in help or a
  tool's agent guide; no library or unrelated protocols are required.
- **Decision:** the user guide routes to the complete spec; neither depends
  on other local files. The implementer guide owns Python APIs and integration
  limits. Speculative deferral/confirmation, mixed framing, history insertion,
  dialogue, and configuration designs live only in sketches.
- **Trace: guide-only runnable:** a TypeScript tool declares `commentary/1`
  and its exact structured invocation in instructions. The caller can use it
  without guessing `--help`, importing Python, or requiring baseline defaults.
- **Trace: full tool:** the caller can select JSONL or one JSON document,
  inspect the final stderr error, distinguish an empty result from missing
  output, and avoid mistaking a deferred acknowledgement for completed work.
  Existing flag spellings and commentary projection are retained.
- **Trace: presentation:** nested source context is resolved before metadata
  projection; prose remains exact Markdown. Emission, delivery, and authorship
  remain distinct, even when the UI styles prose as an assistant message.
- **Observed gaps and authorized repair:** Python emitted nothing for an empty
  row list, accepted NaN JSON, and used plain argparse usage errors. The user
  asked to fix these. Regression tests failed on each before repair; result
  writers now reject invalid numbers before writing the affected value, empty
  results emit `[]`, and parser errors use a structured usage envelope.
- **Caller trace:** almanac's dataset-launcher completion used the result
  writer for a whole candidate list. It now emits each candidate separately,
  preserving completion's intentional zero-record answer. A missing record
  prefix legitimately produces a hint, so the empty-answer test uses an
  unmatched option prefix instead.
- **Evidence:** 40 ACLI, 16 almanac, and 8 agentctl peer-gate tests pass;
  focused Ruff checks pass. Doc checks validate local link closure, retained
  inbound anchors, and JSON examples. No YA code was changed or vendored;
  Python helper coverage is not a claim that every existing tool is compliant.

Contributing-model: 6-Astra

## 2026-09-09 — correction acknowledgements must not reinforce ASR errors

- **User observation:** agents sometimes acknowledge a speech correction by
  repeating both the mistaken transcription and the intended word. YA's
  learned lexicon counts assistant text too, so that acknowledgement adds
  evidence for the error and can affect session-adaptive speech biasing.
- **User-directed change:** state only the correction, such as "Heard as:
  abort." The configured speech marker is 🎤; apply the rule without a marker
  too, and to typos. This belongs in global speech-recognition guidance.
- **Trace:** a marked mic turn with one clear recognition error gets a brief
  corrected interpretation containing only the intended term. The spurious
  term receives no additional occurrence from the acknowledgement.
- **Trace:** an unmarked likely typo gets the same treatment. Ambiguous input
  prompts a question about the proposed intended wording, preserving the
  clarification opportunity without echoing the suspected error.
- **Boundary:** this governs correction acknowledgements, not a user-requested
  error-analysis dataset or an exact quotation that the task requires.
- **Status:** user-specified corpus hygiene. No transcription-quality gain
  or causal effect on recognition has been measured.

Contributing-model: 6-Astra

## 2026-09-09 — YA-launched sessions must not search transcripts for session id

- **User observation:** a YA-launched Grok session recovered its id from
  `~/.grok/sessions/` because the host never exported `AGENTCTL_SESSION_ID`
  (`BASH_ENV` unset; launch markers `AGENT_LAUNCHER`/`AGENT_LAUNCH_HARNESS`
  were present).
- **User-directed change:** YA-launched sessions should already have that
  env var. Do not search transcripts to find the session id. Report a host
  defect if it is missing after a Bash check in an already-running session.
- **Prior rule this revises:** 2026-08-11 trust-if-present still stands for
  launch markers; provider-log discovery is no longer the fallback for a
  missing `AGENTCTL_SESSION_ID` when `AGENT_LAUNCHER` is set.
- **Trace: marked YA Grok** — `AGENT_LAUNCHER=yepanywhere` and Bash
  `$AGENTCTL_SESSION_ID` set; register that id and skip `~/.grok/sessions/`.
- **Trace: YA Grok with missing var** — after init, Bash check is empty;
  report a host publication defect instead of opening transcript directories.
- **Trace: hand-launched Grok** — no `AGENT_LAUNCHER`; recover from
  `~/.grok/sessions/<urlencoded-cwd>/` as the Grok supplement now documents.
- **Boundary:** the first moments before provider init may still lack the
  var; that is not a cue to search transcripts either.

Contributing-model: grok-4.6

## 2026-09-10 — Self-matching process searches: global broadening plus an Opus patch

- **User observation** — Opus repeatedly writes `ps | grep <pattern>` from an
  agent shell and reads the resulting self-match as a live process; the user
  reports no other model doing this. Asked afterwards why a 200MB copy appeared
  to take ten minutes, the same session explained the self-match trap correctly
  and by name. Knowledge is present; it does not fire at compose time.
- **Verified in-harness (this session, `claude-opus-5` under Claude Code)** —
  for a marker present only in the probe command itself: `ps auxww | grep MARK`
  printed three matches (the tool's `/bin/bash -c` wrapper, its subshell, and
  the grep); `pgrep -f MARK` matched the wrapper and exited 0; name-only
  `pgrep MARK` exited 1. So the wrapper, not just the grep process, is the
  self-match source — the `[m]ARK` bracket trick and `grep -v grep` both fail
  against `pgrep -f`, while name matching is clean.
- **Why the existing rule missed it** — `AGENTS.global.md` § *Killing by
  pattern* named only `pkill -f`/`pgrep -f` and only the kill hazard. The
  reported failure is detection: the false positive makes a finished job read as
  running, and a poll loop on it never drains. Section renamed *Matching
  processes by pattern*, `ps | grep` named explicitly, name matching given as
  the primary safe form, and `ps -o pid=,args= -p <pids>` as the fallback when
  the command line is genuinely required.
- **Placement** — the detection hazard is model-general, so the broadened rule
  is global (weak-file edit policy also requires the load-bearing text to live
  there). `AGENTS.opus.md` takes only the model-specific part: the trap is
  recalled on demand but not applied while composing, so the patch is a
  compose-time check on the command text, explicitly not discharged by frontier
  end-state latitude, plus the two harms observed — a never-draining poll and a
  cause narrated from search output alone.
- **User-directed duplication** — the user asked for the rule in
  `AGENTS.weak.md` as well. That file's stated remit is restatement of frontier
  defaults, and this is a case where a frontier model demonstrably lacks the
  default; the restatement is still legitimate under its edit policy because the
  binding text is in `AGENTS.global.md`. Left the weak file's self-description
  unchanged.
- **Trace: `perf-sweep`** — `topics/perf.md` requires argv-marker matching, which
  the global rule's "prefer name matching" would appear to forbid. It does not:
  the fallback branch covers it, and `scripts/perf-sweep` already excludes its
  own ancestors (`ancestors(os.getpid())`) and refuses to group-signal a group
  containing itself. No perf change needed.
- **Trace: killing a named daemon** — `pgrep -x node` matches every peer's node
  too. The rule steers away from self-match, not toward broad name kills;
  `topics/perf.md` § *Kill only by marker* remains the governing rule there.
- **Status** — one user-reported recurrence plus one in-session mechanical
  verification. No measurement that the compose-time framing beats the plain
  rule; if Opus keeps self-matching with the patch loaded, the next move is a
  tool-level fix (a `procmatch` helper that excludes the caller's ancestry) over
  more instruction text.
- **Authoring correction (user, same session)** — the first draft of the Opus
  section opened with a dated incident narration (the 200MB copy, the
  explains-it-when-asked observation). Boot-loaded text carries the trigger and
  the directive only; the incident belongs in this ledger. § *Invariants* above
  already says so — rationale and validating commentary go to the unloaded
  rider — and it was not applied because the three neighboring sections in
  `AGENTS.opus.md` model the older narrated style, including a dated
  `2026-08-07, yepanywhere` instance and two "Failure mode this counters"
  preambles. Those predecessors are unchanged here; stripping them is a
  separate pass the user has not asked for.
- **Follow-up, user-directed** — the user then asked for those strips.
  `AGENTS.opus.md` now opens every section on its directive: 37 lines of
  narration out, 19 back, no rule removed. The removed accounts are already
  held here — path-trace under 2026-07-25, the truncated boot list and
  "ambiguous publish" under 2026-08-07, long-session self-termination under
  2026-08-19 — so nothing was lost, only unloaded. Two rationale clauses were
  kept because they steer rather than recount: that the path-trace rule
  converts § *Verify before voicing* from judgment to mechanism, and that a
  remembered `file:line` forges the audit trail.

Contributing-model: Opus 5

## 2026-09-11 — Contributing-model short names carry the version

- **User instruction (yepanywhere session e5cb53a3)** — "contributing-model
  fable-5.1 makes more sense than fable and you can make this durable i guess
  in ~/agents." The trailer rule's examples mapped `claude-fable-5` → `Fable`,
  which drops the version the trailer exists to record; practice had already
  diverged (`opus-5` 99 uses vs the documented `Opus 5`, `Fable` 22 uses,
  `fable-5` once).
- **Decision** — value grammar is family plus version, lowercase, hyphenated
  as the harness-recorded id spells them, vendor prefix dropped:
  `claude-fable-5-1` → `fable-5.1`, `claude-opus-5` → `opus-5`; `5.6-Sol`
  stays as the established spelling. Updated `topics/commits.md`
  § Contributing-model trailer, `AGENTS/change-delivery.md` § Contributing-model
  trailer, and the `GLOSSARY.md` row. `AGENTS.global.md` already says only
  "short model names", so the boot text did not change.
- **Not done** — no rewrite of historical trailers; the `[no-attrib]` scan
  never matched either spelling, so nothing trips.

Contributing-model: fable-5.1

## 2026-09-14 — handoffs end with the writing session's harness and id

- **User direction** — "end of handoff doc should contain the harness and
  session-id (allowing retrieval of detail if needed)". The prior bullet in
  `topics/handoffs.md` § Contents admitted source-session metadata only "when
  it materially helps deeper recovery", which in practice meant never: the
  live `tasks/auto-handoff-session-turn-recovery.md` ends with no session
  pointer, so its compressed content cannot be expanded from the transcript.
- **Decision** — the final line is `Source session: <harness> | <session id>`,
  mirroring the `<harness> | <id>` shape of the incumbent-advisor line. The id
  is the same canonical durable resume id used for active-session
  registration; the harness supplement owns recovering it, and a YA launch
  supplies it as `$AGENTCTL_SESSION_ID` (2026-09-09 entry). Unrecoverable ids
  are written as `id unavailable`, never invented (2026-08-12 entries).
  `AGENTS/session.md` § Handoff audience gains a one-sentence mirror;
  `AGENTS.global.md` is unchanged because its existing "read
  `topics/handoffs.md` before creating or updating a handoff" trigger already
  reaches the rule.
- **Relation to 2026-09-02 (`topics/commits.md` § Session provenance)** —
  session ids stay out of pushed commit messages and live in a local git
  note. A handoff is a private local artifact whose reader is the user or a
  successor on this host, so the inline pointer does not conflict with that
  decision.
- **Trace: multi-session handoff** — session A writes the handoff; session B
  resumes and rewrites current state from A's summary plus new work. A's
  transcript still holds detail behind content B kept, so both lines remain,
  oldest first. `tasks/` is git-ignored in this repo, so history cannot
  substitute for the accumulated lines. When C later removes the scope A
  contributed, A's line goes; this keeps the tail from becoming an activity
  log, which § Maintaining a working handoff forbids.
- **Trace: `/goal`-headed handoff** — the goal and advisor lines keep the
  opening; the source line is last, after next steps and active jobs, so
  resume semantics of the first lines are untouched.
- **Trace: compaction before update** — an agent updating a handoff after
  compaction rereads the topic at the governed action and appends its own
  line; it does not overwrite the earlier session's line merely because it
  no longer remembers writing one.
- **Status** — user-directed; behavior unmeasured. Cost is one line per
  contributing session in a private file, plus 11 lines in the routed topic.

Contributing-model: fable-5.1

## 2026-09-14 — research resume follows program contracts and lineage

- **User-reported failure** — a PII session treated an additional-data draw's
  hash-only exclusion as adequate despite the documented partial-overlap
  detector. The user also reported handoff-based sessions missing basic
  deduplication and train/validation separation requirements. The requested
  correction was scoped program/process/inventory recovery on session resume,
  without a full inventory reread after every compaction.
- **Repository evidence** — inspected `~/draft/research/pii/PROGRAM.md`, its
  root/research/frontier ancestor chain, the ontology-v2 process map, and the
  gold, teacher, Final35, prompt-example, and text-source inventories. The map
  already distinguishes stable stages, current realization, executed evidence,
  versioned views, exposure, and claim scope. Its pre-annotation enforcement
  gap records the held Hebrew draw. Another session owns that implementation;
  this change neither certifies its live wiring nor audits all historical data.
- **Decision** — extend the existing RESEARCH workflow/artifacts packets.
  Resume reconstructs the active path and next gate from governing charters,
  relevant map/inventory sections, and live evidence. Program requirements
  apply to root-level scripts serving that program too. Compaction retains
  action-scoped refresh rather than restarting full program orientation.
  New program handoffs live beneath their owning PROGRAM; older external
  handoffs retain explicit owner links until coordinated relocation.
- **Version contract** — preserve component identities, input/output lineage,
  source-group and prior-use history, and gate evidence. A feedback edge adds
  a new execution/version. Distinguish additional input, replacement, and
  reannotation; no version bump retroactively changes earlier evidence or
  checkpoint exposure. Local detector, ontology, budget, and split rules stay
  local. Maps label implemented versus manual enforcement rather than
  implying that instructions already supply an executable gate.
- **Further user direction** — parents must be read even when the deepest
  charter does not link them; PROGRAM sections should route to detail by
  observable activity. The explicit exception is a user-requested self-rooted
  program, after compiling needed containing context. `Program root: self`
  marks that boundary; global/project agent instructions still apply. No
  existing program was made self-rooted in this change.
- **Trace: nested and legacy handoffs** — a frontier handoff reads root,
  research, PII, and frontier charters without relying on child links. A legacy
  root-task handoff follows its explicit owner. A new private handoff goes
  beneath the program without becoming publishable or moving a peer's work.
- **Trace: compaction and unrelated work** — an active annotation continuation
  refreshes its applicable program/stage requirements and input evidence; it
  does not reload all inventories or invoke `/hi`. A fresh narrow request
  keeps ordinary scoped reads and incurs no resume procedure.
- **Trace: additional data and changed prompts** — a new filename, source ID,
  prompt revision, or successful exact-hash check cannot satisfy a program's
  required partial-overlap receipt. Reannotation is recorded as such; a stale
  receipt blocks dependent spend while independent authorized work continues.
- **Trace: final fit and repair** — consuming held-out rows makes the resulting
  model and descendants exposed. Deleting those rows from the current training
  file does not clear their history; old unexposed weights and source receipts
  remain necessary. The guidance itself authorizes no final fit.
- **Trace: self-rooted boundary** — a named subtree stops at its nearest marked
  charter without reading program parents above it. Creating the mark first
  requires explicit user direction and compilation of inherited requirements;
  ordinary scope inference cannot silently erase them. Project AGENTS still
  loads, and project-wide orientation may still read the other program scopes.
- **Validation and cost** — trace-simulation and changed-link/whitespace checks
  cover instruction reachability and the cases above. The global main grows
  47,809 → 48,221 bytes; RESEARCH 2,404 → 2,820; workflow 8,490 → 11,812;
  artifacts 27,889 → 31,510; handoffs 17,337 → 17,604. These are retrieval and
  application hypotheses, not measured improvements in session compliance.

Contributing-model: 6-Astra

## 2026-09-14 — route reusable document annotation at its action

- **User direction** — generalize draft's fixed-prefix, document-segment
  subscription annotation machinery, with optional callable validation and a
  deferred API-key route. This follows the earlier repeated-prefix facility
  remaining task-local failure class; caching claims still need measurement.
- **Decision** — add one four-line RESEARCH route to `document-annotation`.
  The package owns transport/session/attempt mechanics; caller programs own
  domain schemas, pre-annotation additionality and split gates, and admission.
  A separate skill or unconditional global boot paragraph adds no reachability.
- **Trace: a new annotation project** — the research action reaches the shared
  driver and accepts its own synchronous/asynchronous validator. It does not
  inherit PII ontology, model, quota or paragraph-replay rules. A different
  session policy may reuse the low-level transport with caller coordination.
- **Trace: external batch validation** — omitting a callback produces raw
  `unvalidated` receipts. The project can validate and select retries later,
  while exact-ID uniqueness cannot masquerade as source/text deduplication.
- **Trace: a prompt revision after resume** — the existing campaign rejects
  changed input/config/validator identities. A new campaign retains ancestry;
  a fresh thread does not erase old data exposure or grant split admission.
- **Trace: rejection or interrupted spend** — a rejected answer is retained
  before a bounded clean retry; a lost response or validator bug stops without
  implicit regeneration. The fresh attempt's loss of earlier document context
  is explicit, so callers needing that context must include it in the input.
- **Trace: compaction and unrelated research** — the existing action-boundary
  RESEARCH refresh reaches this topic only for matching annotation work.
  Ordinary training/scoring does not load an annotation manual. A detected
  API key or subscription failure never silently changes billing route.
- **Status** — user-directed and trace-simulated; subprocess integration tests
  cover driver behavior. Instruction compliance and cache/quality improvements
  have not been measured.

Contributing-model: 6-Astra

## 2026-09-16 — save command output rather than discarding it

- **User direction** — "for significant (non search/edit) commands e.g.
  build/generate never `2>/dev/null` - always save in a tmp file. it is
  acceptible for agents to not want to read large amounts of output but it
  should be readable after the command (which may have value to YA UI or in
  troubleshooting unexpected results)... `>/dev/null` is always better as
  `>/tmp/file`". Follow-up in the same turn: "i just wish to allow simple
  `find ... 2>/dev/null` and the like. describe the scope so it leaves room
  for those sort of routine ops". Requested the rule be token-efficient with
  reasons parked here.
- **Why it steers** — three distinct payoffs, none visible at the moment the
  redirect is typed. (1) An agent's "I only need the exit status" judgment is
  made before the result is known; when the result then surprises, the
  evidence that would explain it has already been destroyed and the command
  must be rerun, sometimes non-reproducibly. (2) The launcher UI (YA) can
  surface a retained log to the user; `/dev/null` removes that surface for
  everyone, not just the agent. (3) Discarding stderr specifically inverts
  the usual signal ratio — stderr is where the diagnostic lives, so
  `2>/dev/null` on a build silently converts a diagnosable failure into a
  bare nonzero exit. Cost of compliance is near zero: a scratch file plus a
  `tail`, versus a rerun.
- **Scope wording** — the rule is stated positively ("a command that does
  work — build, codegen, install, test run, data job") with an explicit
  exemption for routine probes and searches (`find`, `ls`, `command -v`),
  rather than as a blanket ban with exceptions. A blanket "never `/dev/null`"
  would misfire on `if command -v x >/dev/null`, on `find ... 2>/dev/null`
  suppressing permission noise, and on every cheap existence probe — the
  cases the user explicitly wanted left alone. Quieting via the program's own
  option (`grep -q`) is kept legal because it discards nothing an agent would
  later want: the program never produced it.
- **Placement** — `AGENTS.global.md` § Tooling conventions, inline rather
  than routed. It fires on ordinary shell use with no distinctive verb to
  hang a trigger on, so a routed read would never be reached in time; six
  lines is within the inline budget.
- **Relation to existing text** — `_RUNS/monitoring.md` already required
  builds/tests under job tracking to `tee` to a log and show only the tail.
  The new rule generalizes that to untracked one-off commands; the monitoring
  packet keeps its tracked-job mechanics (native `--tail`/`--timeout`, no
  wrapping pipelines) and was left unchanged.
- **Traces** — `rg`/`find` with `2>/dev/null` to suppress permission noise:
  exempted, rule does not fire. `make -j 2>/dev/null`: fires; the redirect
  becomes a scratch file and a stderr-only compiler diagnostic survives.
  `command -v foo >/dev/null 2>&1` inside a conditional: exempted by name.
  `pytest | grep -c FAIL`: rule pushes to `pytest >f 2>&1; grep -c FAIL f`,
  which keeps the failing test names the count alone loses.
- **Accepted residual** — a deliberate `>/dev/null` to keep I/O out of a
  timing measurement is a real exception the wording does not carve out.
  Judged too rare to spend boot tokens on; a perf run that needs it should
  say so at the call site. Revisit if it recurs.
- **Status** — user-directed and trace-simulated. No measurement that agents
  actually stop discarding output, and none that retained logs get read.

Contributing-model: opus-5

### 2026-09-16 correction — separate stream files, `tee` merge stays legal

Two user corrections the same day, against the entry above.

- **"do not recommend the line-scrambling `2>&1` pattern"** — the first
  wording's example was `cmd >/tmp/build.log 2>&1`. Merged into one file the
  two streams interleave by buffer flush, not by time: stdout is
  block-buffered when not a tty while stderr is unbuffered, so a compiler's
  diagnostics land nowhere near the output they describe and neither stream's
  order survives. The example is now
  `cmd >/tmp/build.out 2>/tmp/build.err`.
- **"tee to log can use `2>&1` - often useful"** — the correction is against
  merging *by habit*, not against merging. `… 2>&1 | tee log` buys a single
  live interleaved view while still retaining the file, which is what a human
  watching a build wants. Both files now say separate-by-default and name the
  `tee` merge as the deliberate exception rather than banning it.
- `_RUNS/monitoring.md` carried the older `make 2>&1 | tee /tmp/build.log`
  recommendation and was updated in the same pass; it keeps the `tee` form as
  the live-view case.
- **Standing lesson for this corpus** — a rule and its worked example are one
  unit. The first pass got the rule right (retain the output) and shipped an
  example that quietly taught a second, unexamined habit. Check the example
  against the failure the rule names.

Contributing-model: opus-5

### 2026-09-16 — auto-format authored code, default from the editor's save flow

User-directed: "add default (project can override obv) instruction -
consistently auto-format authored scripts", with the suggestion to derive the
default from what his editor already does on save, plus two follow-up
constraints — other-owned projects format only changed-in-commit regions, and
a severe format diff becomes its own format-only commit (repo-wide where he is
a primary maintainer absent contrary project advice).

- **Where the default comes from** — `~/.config/nvim/lua/plugins/conform.lua`
  formats on every `BufWritePre`: python → `ruff_organize_imports`,
  `ruff_fix`, `ruff_format`; sh/bash → `shfmt`; lua → `stylua`; c/cpp →
  `clang_format --style=file`. So the failure the rule prevents is concrete:
  an agent leaves a file unformatted, graehl opens and saves it, and the
  reformat lands as his diff — also invalidating the agent's edit anchors.
- **Measured before writing it** — `shfmt` on `~/agents/scripts`:
  `pre-push-no-attrib` clean, `agent-guard-git` 150 changed lines,
  `web-digest` 81, `codex` 77. The scripts are two- and four-space indented
  while flagless `shfmt` uses tabs and expands `{ cmd; cmd; }` one-liners, so
  format-on-touch here is exactly the reflow case the split-commit clause
  covers. Python is the opposite: `acli/*.py` and
  `agentctl_coordination.py` are already clean at ruff's default 88,
  `agentctl.py` is 21 diff lines off. `scripts/reviews` (788 lines off) is
  the one unformatted Python file.
- **Line length** — graehl asked whether 110 would suit line-operating agents
  better. `ruff format --line-length 110` rewrites 582 lines of `agentctl.py`
  alone, against a corpus already consistent at 88, and edit anchors are
  matched by content rather than by line width. Recorded as measured cost,
  not as a decision; if adopted it belongs in a repo `ruff.toml`, because the
  conform config passes no `--line-length` and the CLI would otherwise
  disagree with the editor.
- **`.editorconfig` parity, verified today** — `shfmt` reads `.editorconfig`
  whenever `-i`/`-ln` are absent, so a repo can move both the editor and the
  CLI to spaces with one file; `[*.sh]` misses the extensionless scripts in
  `scripts/`, `[*]` covers them.
- **Routing** — the policy paragraph went to `AGENTS.global.md` § Language
  tooling (it fires at the same moment as the existing per-language read),
  formatter identity to `topics/shell.md` (new) and `topics/python.md`.
  `topics/cpp.md` already said "reformat only modified lines, never whole
  files" and was left alone: it is the stricter language default the global
  rule defers to.
- **Trace** — the exemption is phrased "a repo the user does not maintain"
  rather than "not in `AGENTS.user.md` § Active projects", so a new repo of
  his does not read as foreign before that list is updated; the severe-diff
  clause is what keeps the default from producing a 150-line unrelated diff
  in this very repo the first time it fires.

Contributing-model: opus-5

### 2026-09-16 — editor/CLI format parity, measured end to end

Follow-up to the entry above. graehl: "i do not care re: tabs or not, i just
want my vim save behavior to match yours", and separately that ruff's default
88 stays.

- **Verification method** — copy a file to a scratch dir, save it through
  `nvim --headless -c 'e f' -c 'sleep 300m' -c w -c q` (the sleeps let lazy
  load conform and let the synchronous `BufWritePre` format finish), run the
  CLI sequence on a second copy, `diff`. Shell: `shfmt -w`. Python:
  `ruff check --fix --select=I001`, `ruff check --fix`, `ruff format`, which
  is what conform's `ruff_organize_imports`/`ruff_fix`/`ruff_format` run.
- **Result: byte-identical** on `scripts/agent-guarded` (both as `a.sh` and
  extensionless, so shebang filetype detection does not change it) and on
  `agentctl.py` — where both paths changed the same 19 lines. No vim-config
  change was needed; the recommendation to change nothing is measured, not
  assumed.
- **The one conditional** — `conform.nvim`'s shfmt wrapper appends
  `-i <shiftwidth>` when the buffer has `expandtab` and no `.editorconfig` is
  found upward. graehl's `set.lua` sets `tabstop`/`shiftwidth` 4 but never
  `expandtab`, so the branch is dormant and both sides take shfmt's tab
  default. `topics/shell.md` first claimed the hook passes no indent flags,
  full stop; corrected to state the condition, because the claim silently
  becomes false the day a project sets `expandtab`.
- **Lesson for reading a formatter integration** — the plugin's per-formatter
  wrapper, not the user's config, is where the arguments come from; the config
  showed an empty `prepend_args` and that was mistaken for "no flags". Read
  `lazy/conform.nvim/lua/conform/formatters/<name>.lua` before claiming parity.

Contributing-model: opus-5

## 2026-09-18 — scratch-tier rationale moved out of the RUNS resources packet

`_RUNS/resources.md` carried two headings named `Scratch holds only
regenerable bytes`: the binding rule and, under "Retained detail", its
rationale. Same-name headings collide as anchors, and rationale in a routed
packet is non-steering text (`AGENTS.global.md` § Load-bearing instructions),
so the rule stays and the rationale lives here.

The failure the rule prevents is a citation that outlives its bytes. Scratch
is usually instance-store or a similarly disposable local volume, so it is
lost whenever the host is replaced or rebuilt, and it is the first place an
operator deletes from under space pressure. An artifact whose only recorded
location is a scratch path is therefore gone twice over: the bytes disappear,
and the run record that named them stops resolving, so a later reader cannot
even tell what was lost or how to recompute it.

Two cases need no relocation. Bytes that a cheap command regenerates from
surviving inputs may simply be deleted; the record's command and declared
inputs already carry everything a reader needs. And a replica whose durable
original exists elsewhere is already safe, provided the record cites the
original.

Everything else — a teacher pass, a judge decision set, a trained checkpoint,
a hand-audited dataset — earns its durable home before the run that produced
it is treated as finished. Relocating it months later is the expensive
version of the same move, because by then the durable path has to be
reconciled with records, sidecars, and prose that all still name the scratch
one.

Contributing-model: fable-5.1

## 2026-09-21 — retire tasks and scope guidance at the action

- **User decision:** retire the entire `tasks/` directory convention. Gaps
  hold unresolved work; handoffs preserve live continuity at the most specific
  owning program, in any domain. A latest-handoff pointer may live at `ROOT`
  or `<program-path>/ROOT`. The last explicitly specified handoff remains the
  live continuity owner for its scope, including before foreseeable token
  exhaustion. Most gaps close in one session; a longer gap may span any number
  of sessions and handoffs.
- **Retired convention, recoverable by SHA:** revision
  `947fc673a8974b19e949f77e6e0fb8963073a8b5` preserves the former definition in
  `AGENTS.global.md` (Session management), `AGENTS/session.md`,
  `_RESEARCH/workflow.md`, and `skills/start-task/SKILL.md`. Read those bytes
  with `git show <sha>:<path>` if retrospective use is desired. Historical
  evidence entries remain unchanged. Existing private files and external
  maintainer records are not deleted or automatically moved.
- **Gap/topic decision:** extend the existing document-convergence gap during
  this pass rather than create a duplicate. A temporary gap can be useful for
  active one-session work but is not mandatory paperwork for a direct fix.
  Settled intended-final-state contracts belong in their existing topics
  before closure; distinguish intention from implementation while a mismatch
  remains. Kyle's YA and aitutor layouts stay read-only discovery through the
  first-run `AGENTS.local.md` table, not a newly adopted write convention.
- **User-directed reductions:** make direct policy/skill symlinks the visible
  install model; remove global resume-skill mentions, startup scheduling
  obligations, local instruction backups, automatic plan-boundary pauses,
  ordering-rationale prompts, and automatic glossary-row proposals. Project
  boot reads AGENTS or equivalent CLAUDE once, plus root AGENTS.local. Guidance
  authoring is the explicit scope of the load-bearing-rules paragraph.
  PDF setup details route to the existing topic; PDF reading has no
  "substantive" qualifier. The language-row clarification was unanswered;
  the applied interpretation removes the Python row only.
- **User-directed precision:** file citations apply generally; 65 characters
  is a commit-subject aim. Contributing-model replaces forbidden Co-Authored-By.
  Push-hook bypasses are forbidden. Async questions prefer a first-class harness
  form and use a session-unique `Q<suffix>:`. Ad-hoc code exceeding one statement
  or containing at least two conditionals goes in a file before execution;
  the user reports frequent noncompliance with the former vague phrasing.
  Retained helpers default to the owning project's `scripts/`.
- **Trace checks:** a named handoff wins over a stale ROOT; a nested software
  program gets the same placement rule as a research program; a tiny completed
  fix needs no gap/handoff pair; a multi-session gap retains continuity without
  an invented numbered-task schema; an incomplete topic labels its intended
  state and links the gap. A scope-less resume can follow ROOT without treating
  it as current truth. Compaction continues known work. Future-run authoring
  reaches the scheduling format without imposing queue service at startup.
  An ordinary plan review no longer becomes a permission checkpoint or a grill.
  Existing maintainer plans remain discoverable without automatic migration.
- **Limit:** these are user-directed conventions and static scenario checks,
  not measured evidence of improved model compliance.

Contributing-model: 6-Astra

## 2026-09-21 — keep supplement evidence unloaded and prohibit vendor memory

- **User correction:** the Claude supplement carried an inline worked failure:
  a Sol-via-Claude session passed an attribution trailer through a publish
  script's message argument (`ya e56fe3e6`, 2026-08-07). This incident record
  is moved here from `79e07a8:AGENTS.claude.md`; it was not independently
  revalidated in this pass. The operative prohibition remains in guidance.
- **User decision:** Claude memory is disabled. Replace the extended memory
  storage/privacy explanation with a ban on vendor memory facilities and a
  pointer to global instruction ownership for corrections and preferences.
  This supersedes the 2026-08-28 entry's permission to store project facts in
  vendor memory; that entry remains historical evidence.
- **Trace:** a general behavioral correction updates its existing global
  owner; a project preference follows project instruction ownership. Neither
  creates a vendor memory entry. No provider-storage factual claim is needed
  to apply this user preference.

Contributing-model: 6-Astra

## 2026-09-21 — prune repeated packets and scope their reads by action

- **User direction:** crawl the global boot and reachable topic hierarchy,
  especially RESEARCH, RUNS, and TOPICS, for premature detail, pruning, and
  relocation. Global policy is already supplied through its harness-boot
  symlink: name the section rather than request a read. Supplement triggers
  belong in global policy; supplement titles and self-loading preambles go.
- **Crawl boundary:** the initial mechanical graph reached 299 Markdown files
  and 5,868,525 bytes. That includes linked full-text survey papers, not an
  instruction load estimate. Binding main/packet bodies received editorial
  review; topic and skill edges were checked for activation, retired-rule
  consumers, and moved references. Historical/dormant material and source
  papers remain references. No claim is made to have revalidated every tool
  implementation or scientific source reached by a link.
- **Decision:** remove repeated retained-detail bodies rather than relocate a
  second authoritative copy. Preserve unique manual metadata schemas, tie
  diagnostics, research-line closure, option audit, and program lineage gates.
  Add action-selected section routes so a paper edit does not load program
  setup, a tracked launch does not load manual schemas, and a storage-only run
  does not activate GPU setup. TOPICS no longer carries the broad field-term
  catalog already served by the human vocabulary reference.
- **Removed text remains recoverable:** `79e07a8` contains every pre-pass
  packet and supplement. The inline Anthropic gloss incident remains fully
  recorded in the 2026-08-08 entry above. The removed evidence packet tail
  contained the user's >=2/3 effective-overselling estimate and a MetricX-QE
  selection/MetricX-reference scoring example whose apparent 2–8x win vanished
  under an independent metric. It also described four failed annotation
  invocations around one valid run, a span-copy repair, and a 3,072-token
  truncation on a 6,000-character chunk with 101 findings. These are migrated
  historical claims, not independently reproduced results from this pass.
  Their steering remains reproduction controls and raw-run/row/log review.
- **Other displaced examples:** the judgment tail's Faker-versus-character-
  generator example recorded an aggregate +0.0001 F1 tie on a small predicted
  slice; its lesson remains prospective slice/power reasoning and bounded tie
  diagnosis. The Claude pause section claimed a stalled continuation and
  session-verified wake support without identifying that session. Its useful
  requirement is now to verify an actual continuation facility; optional
  steering cannot convert silence into approval. These histories are also
  recoverable at the revision above.
- **Identity/branch traces:** an absent launcher id is reported, not replaced
  by the newest peer transcript or a fabricated tag. Passive launcher refresh
  does not replace authored active-session status. A research edit follows
  project branch policy; `/ship` prepares a squash in a new durable worktree
  without switching shared HEAD or overwriting an existing review branch.
- **User-directed helper retirement:** delete `agent-tmux-nudge` and
  `agent-wait-watchdog`, including their `~/bin` installations. Searches found
  no active callers outside the removed monitoring guidance and helper source.
  Verified `agentctl wait-gpu --help` and `wait --help`: capacity readiness uses
  `--max-memory-used` in MiB, and job wait heartbeat can include GPU stats.
  A sidecar finishing while another intended GPU run continues must still wait
  on job state, not GPU-idle. No GPU workload was launched for this doc change.
- **Factual correction:** removed the assertion that `PYTORCH_ALLOC_CONF` is
  silently ineffective. Current
  [PyTorch CUDA environment documentation](https://docs.pytorch.org/docs/main/cuda_environment_variables.html) names it
  as the primary variable and `PYTORCH_CUDA_ALLOC_CONF` as a compatibility
  alias. The existing preferred invocation remains; no project environment
  was changed or allocator behavior benchmarked.
- **Boot traces:** native Copilot and explicitly marked Copilot backends reach
  the same backend supplement; a present canonical backend suppresses the
  legacy fallback. A Claude Gateway Sol session gets Claude, Sol, and its
  appropriate tier. Weak models exclude frontier latitude. Global references
  name already-loaded sections; action packets still refresh after compaction
  under their existing persistence rule.
- **Document traces:** a one-session direct fix need not create paperwork;
  substantial unresolved work can have a temporary gap. Settled intended
  contracts update existing topics before gap closure, with implementation
  status explicit. A full root glossary is not ordinary boot; the weak-model
  checklist now agrees. Project-active field retrieval remains an open design
  gap rather than an untested automatic term matcher.
- **Validation:** changed Markdown links introduce no unresolved targets or
  anchors; retired-route searches and whitespace checks pass. The checker
  regression failed against the old hard subject cap and passes after making
  it advisory, while forbidden attribution still fails (`35a1de6`). These are
  structural/trace checks, not measured improvements in agent outcomes.

Contributing-model: 6-Astra

## 2026-09-21 — Foreground output cadence is not a proven cache TTL

- **User decision:** foreground `agentctl` output must reach the harness no
  less often than every 9.5 minutes; keep the existing 540-second heartbeat
  for margin. Codex's separate at-most-540-second model-continuation policy
  remains. Producing output, delivering it to the harness, and making a
  cache-reusing provider request are distinct events.
- **Source checked:** [OpenAI prompt caching guide](https://developers.openai.com/api/docs/guides/prompt-caching),
  retrieved 2026-09-21, describes GPT-5.6-and-later `prompt_cache_options.ttl`
  as `30m`, measured from write or reuse. Earlier in-memory caching typically
  lasts 5–10 minutes of inactivity, with possible retention up to an hour.
  This does not establish a fixed ten-minute Codex subscription TTL or prove
  which serving policy YA's route uses. Removed the monitoring packet's
  unsupported universal one-hour extended-cache rationale.
- **Operational belief:** ten minutes remains a precaution, not a guarantee.
  Frequent YA cache misses on comparable stable-prefix turns 5–10 minutes
  apart would defeat that assumption and motivate a five-minute-or-shorter
  precaution. Check prefix changes, compaction, and routing before attributing
  misses uniquely to TTL. Absence of such misses supports the adequacy of the
  precaution, not proof of an exact eviction threshold. No timed YA cache
  experiment was performed in this pass.
- **Untrusted advice:** the user reports widespread web advice that an
  empty-output tool call provides an efficient keepalive for Codex subscription
  use without growing the cached prefix. The user explicitly does not trust
  this assertion yet. Neither its efficacy nor prefix-growth behavior was
  established here; it is not an instruction or a substitute for foreground
  status output and model continuation.
- **Moved incident:** the previous Codex session topic described a queued
  training chain followed by ten hours of idle GPU until the user returned.
  This inherited report motivates owned-job continuation; no fresh transcript
  verification was performed during this prose relocation.
- **Placement decision:** `gaps/sketches/` is globally visible for intended
  future implementation that violates no reasonable existing contract.
  “Open a gap” calls for judgment, not manufacturing a defect. Topic-specific
  `.sketches.md` alternatives retain their owner and are linked when relevant.
- **Size check:** versus `79e07a8`, research packets shrink from 85,109 to
  46,544 bytes; run packets from 52,493 to 27,020; TOPICS from 15,105 to 8,284;
  supplements from 44,297 to 38,238. Global grows from 50,949 to 52,522 bytes
  as routing and collection distinctions move into the always-visible owner.
  These are byte counts, not measured comprehension or token-cost results.

Contributing-model: 6-Astra

## 2026-09-24 — Grok boot is not a weak route

- **User decision:** Grok 4.7's default competence is to be trusted at
  roughly Opus-class level. Disable any `AGENTS.grok.md` instruction that
  respects `AGENTS.weak.md`. Take `AGENTS.global.md` as specified.
- **What was actually there:** the grok supplement did not name or load
  `AGENTS.weak.md`. Global policy selects that file for a surfaced copy,
  DeepSeek, haiku-class Claude, or pre-GPT-5.5 Codex — not Grok. The
  supplement's only non-mechanical section was the confirm-first
  restatement also in `AGENTS.weak.md` and `AGENTS.sol.md`. Global does
  not contain that rule.
- **Change:** removed the restatement from `AGENTS.grok.md`. The
  supplement-edit paragraph in `agent-instructions.md` now says Grok is
  not a weak route and must not have that confirm-first text pasted back.
  Frontier latitude was not added. The user asked for ordinary global
  compliance, not checklist-skipping.
- **Left in place:** session-id and `updates.jsonl` mechanics. Hand-launched
  Grok does not load `AGENTS.ya.md`, and the 2026-09-09 entry is a Grok
  transcript-search miss. Those paragraphs are harness facts, not weak
  scaffolding. A shorter YA-launcher restatement is possible and was not
  done here.
- **Trace: authorized local commit** — global proactive-commit applies.
  The removed section no longer adds a confirm. Better.
- **Trace: explicit current-turn push** — the push gate still applies.
  The removed section already treated an explicit instruction as
  authorization. Same outcome.
- **Trace: yesterday's approval, different outward send today** — the
  corpus no longer tells Grok that approval does not carry forward.
  This harness's own dangerous-action reminder still confirms sends.
  A hand-launched Grok without that reminder would not. Accepted.
  Sol and weak routes keep the rule. Status: `assumed`.
- **Scope:** `AGENTS.grok.md` is not version-split, so 4.5, 4.6, and 4.7
  all lose the confirm. The user named the boot file.

Contributing-model: grok-4.7

## 2026-09-24 — bound command-output reads by bytes, not lines

- **Incident** — two Codex turns in one session were torn down after
  commands emitted ~1 MiB+ of output: `git add` printing SVG
  trailing-whitespace warnings, and `head -40` on a compact JSON file whose
  single ~9.7 MB line printed in full. The model saw only ~10k tokens
  (harness truncation), but the full stream flowed through the launcher
  and overflowed its replay buffer (fixed separately in YA).
- **User direction** — endorsed: bound by bytes when line length is
  unverified, project JSON with `jq`, redirect unpredictable-size output to a
  file and read a bounded tail; place beside "save, never discard".
- **Why it steers** — `head -n` reads as a safe bound, and agents chain it
  after status commands; the misfire is invisible until output is huge. The
  existing rule scoped redirects to commands "that do work", which `git add`
  and ad hoc `head` do not seem to be.
- **Trace: `head -n 50 build.log`** — still fine for known-short lines; the
  rule applies only when line length is unverified. **Trace: `jq . f.json`**
  — pretty-printing a large file is not a projection; the wording says
  "project", which excludes it. **Trace: small known-size output** (`git
  status`) — not "unpredictable size", no redirect needed.
- **Placement** — inline in `AGENTS.global.md` § Command output, four
  lines; it fires on ordinary shell use with no routable trigger.

Contributing-model: opus-5.5


## 2026-09-27 — duckdb for large JSON/JSONL

- **User direction** — "advise installing duckdb and using it whenever
  there is a large json/jsonl file to operate on incl reads. it is much
  faster than jq." Speed claim is the user's observation; not benchmarked.
- **Why it steers** — agents default to `jq` for JSON, and the byte-bound
  rule just above named `jq` as the projection tool. Without this, a
  multi-MB JSONL read goes through `jq` by habit.
- **Placement (user-directed follow-up)** — keep the global rule brief and
  conditional ("when available") in `AGENTS.global.md` § Command output,
  where the prior `jq` mention lived (now tool-neutral); install advice
  goes in `RUNS.md`, read before run work. The example uses `-csv`
  because the default box renderer can emit ANSI color (observed on
  `describe` under duckdb 1.5.5).
- **Trace: 3 KB config.json** — not large; `jq` fine.

Contributing-model: opus-5.5

## 2026-09-24 — a launch-model alias is not a model identity

- **Incident** — the user saw a YA-launched Claude Opus 5.5 session report
  `AGENT_LAUNCH_MODEL=opus`. YA copied the UI selection alias verbatim, and
  `AGENTS.claude.md` told the agent to take identity from that marker whenever
  it was present, so the session never looked at the recorded
  `claude-opus-5-5`. The model routes still matched on `opus`, but anything
  version-sensitive (tier floors, `Contributing-model:` trailers) got a
  family name.
- **Fix, two layers** — YA now resolves an alias through the SDK catalog's
  `resolvedModel` before launch and publishes the concrete id. The Claude
  supplement accepts the marker only when it carries a version, and otherwise
  falls back to the transcript, because older YA builds and catalog-cold
  launches still publish the alias.
- **Recipe defect found on the way** — the transcript path was built from
  `${PWD//\//-}`. Under `~/ya` (a symlink to `/local/graehl/yepanywhere`) that
  named a missing directory; the transcript lives under the real launch path.
  The recipe now globs `~/.claude/projects/*/<session-id>.jsonl`, which
  matches exactly one file because session ids are UUIDs.
- **Trace** — `AGENT_LAUNCH_MODEL=claude-opus-5-5` is used directly.
  `AGENT_LAUNCH_MODEL=opus` is a bare alias, so the transcript supplies
  `claude-opus-5-5`. With the marker absent, the transcript is used.
  `claude-fable-5-1` is versioned, so it is used directly.
- **Status** — `observed` for the incident and the recipe failure (both
  reproduced in this session); the fix is covered by YA unit tests.

Contributing-model: opus-5.5

## 2026-09-24 — doc commits name the generated view

- **User direction** — verbatim intent: "on a commit whose non-incidental
  effect includes a new doc or a substantial edit of one, state the
  project-relative path to the generated view of the edited doc source so i
  can view it, or just the doc if it's simple md / txt / html. statement of
  the path suffices; if there is a generated view, state just that path."
- **Placement** — `AGENTS.user.md` § Copyable file references, which already
  owns echoing a path at a completion point; the new paragraph narrows *which*
  path for document commits. It is graehl's viewing preference, not
  cross-user policy, so it stays out of `AGENTS.global.md` § Commits.
- **Why it steers** — the existing paragraph lets an agent cite the edited
  source (`paper.qmd`) when the reviewable artifact is its render
  (`paper.html`); for Markdown the source is the view.
- **Traces** — a `.qmd` edit with a committed or regenerated HTML render →
  cite only the HTML path. A `topics/*.md` edit → cite the `.md`. A typo fix in
  a doc alongside a code change → incidental, no path required. A doc whose
  render is not built → cite the source; the rule does not demand a render.

Contributing-model: opus-5.5

## 2026-09-24 — route "avoid AI style" to the not-ai skill

- **User direction** — "place the not-ai skill (manual invocation)" and
  invoke the script "on request 'avoid ai style' or on prose-improvement
  passes". The skill sets `disable-model-invocation: true`, so its
  description is not in context. One `AGENTS.global.md` § Skill triggers line
  makes the natural-language request reach it, as for tool-surprises.
- **Cost** — one boot-loaded line; the procedure stays in the skill, and
  the prose-pass trigger lives in `topics/writing.md` § Revising
  (`writing.evidence.md`, same date).
- **Traces** — "make this sound less like AI" → skill. "Review this draft"
  without style wording → `writing` § Revising runs the lint as an attention
  map, not the full skill. "Is this AI-written?" asks for detection, not
  revision; the skill's lint output can answer it, but the trigger is not
  meant for it.
- **Adjacent drift noticed** — `AGENTS/interaction-tools.md` § Skill triggers
  already lacked the tool-surprises route. It is optional clarification and
  global wins, so it was left as is rather than grown further.

Contributing-model: opus-5.5

## 2026-09-24 — pdftotext allowed for prose statistics

- **User direction** — asked whether `not-ai-lint` should extract PDF text,
  graehl answered "agree we do not require marker-pdf for this lint. fix the
  report w/ disclaimer". The global PDF rule ("use marker-pdf, not
  pdftotext") was written for reading papers, where layout loss changes
  what an agent believes the paper says.
- **Change** — `topics/pdf.md` gains one scoped exception. Tools that
  compute statistics over prose may use `pdftotext` if they print the
  caveat; `prose_text` does, and `not-ai-lint` shows it as report notes.
  `AGENTS.global.md` § PDF reading is unchanged; it routes to the topic,
  which owns the exception.
- **Traces** — "lint this PDF for AI style" → `pdftotext`, with the
  disclaimer in the report. "Summarize this PDF" → marker-pdf as before.
  A new readability script → may reuse `prose_text` and inherit the
  disclaimer; a script that quotes passages back to the user is reading,
  not statistics, and stays on marker-pdf.

Contributing-model: opus-5.5

## 2026-09-25 — present YA artifacts through a minted grant

- **Incident** — a trtllm session searched YA's source with `rg`, and its
  output quoted the unit-test fixture
  `http://artifacts.localhost:3400/a/grant/report.html#results`. YA's
  tool-output app discovery turned it into a clickable App link, and the
  user opened an empty pane (the server's `404 Not Found`; `grant` is not
  a minted token). The YA defect is recorded as
  `~/ya/gaps/quoted-artifact-urls-become-app-links.md`. The instruction
  side: no global guidance said how to present a viewable file in a YA
  session. YA's own `AGENTS.md` names its repository capture command,
  which other projects do not have.
- **User direction** — "i need an ~/agents instruction on the correct way
  to present a YA artifact which is scoped when i ask for an 'artifact'",
  then "+ small helper" and "there are env vars reaching session processes
  AGENT_* or similar indicating ya endpoint i'm sure. if not, add them".
  `AGENT_SERVER_URL` already reaches sessions (verified in this Bash
  environment). `POST /api/artifacts` with `X-Yep-Anywhere: true` minted a
  grant on this host with no further credential.
- **Change** — `scripts/ya-artifact` (acli, spec in `helper-scripts.md`)
  and `AGENTS.ya.md` § Presenting artifacts. The rule sits in the launcher
  supplement because it holds only when YA supervises the session and
  publishes the server URL. The fallback is the file's absolute path,
  which YA's file viewer opens and can play.
- **Traces** — "make me an artifact of the results" in a YA-launched
  session → build, `ya-artifact grant`, cite the printed URL. The same in
  a plain terminal session → `AGENTS.ya.md` is not loaded, and the
  ordinary path/report delivery applies. A YA UI capture inside the YA
  repo → the project's `artifact:capture` rule governs, as the new
  section defers. A server with authentication enabled → exit 3, absolute
  path given. A user on ya.graehl.org who reports the local link fails
  → `--audience public`.
- **Verified scope** — the public audience minted a grant served with 200
  from `https://artifacts.graehl.org`. A PDF entry was refused with HTTP
  400 "Artifact entry must be an HTML file", so the rule names HTML and
  routes other files to the absolute path.

Contributing-model: opus-5.5

## 2026-09-29 — provisional acli exception to file redirection

- **Incident:** a YA publisher already emitted schema-announced progress,
  but the agent redirected it into files under the general output rule and
  repeatedly tailed those files, hiding the live markers and duplicating
  progress in manual narration.
- **User direction:** exempt acli tools for now, including partial capability
  declarations, and run the publisher normally. The user explicitly is not
  sure acli is the desired long-term boundary. Avoiding accidental ingestion
  of very long output was a suspected benefit of redirection; repeated tails
  consume some of the same context, though selective reads can still save it.
- **Decision:** preserve acli's visible results and progress, using tool-owned
  verbosity, pagination and logs. Separately add publisher verbosity: concise
  tagged progress and failures by default, previous output at level 1.
- **Traces:** a tagged publisher stays visible without agent narration;
  an ordinary noisy build still logs to files; a large acli query uses its
  own volume controls. This does not prove all acli tools have bounded output
  or that the exemption is optimal. Revisit using observed output volume and
  context cost, not protocol membership alone.

Contributing-model: 6-Astra

## 2026-09-30 — global route for reader-facing documents

Contributing-model: opus-5.5.

`AGENTS.global.md` § Documents for readers adds a boot-resident route to
`writing.md` and its genre topics. Cause: an Astra feasibility report in
`~/draft` never loaded the writing topics because their only trigger site,
`GLOSSARY.agents.md` Governs rows, loads only inside this checkout (full
incident in `topics/writing.evidence.md`, same date). User direction: a
truly mandatory read must be triggered from the single boot file, and a
trigger broad enough to cover any text file gains nothing, so the route
lists document kinds and excludes working records. The route carries its
immediate steer (answer as asked in the asker's terms; reader's words,
not working vocabulary) for an agent that defers the read.

Open: the other Governs rows share this defect for work outside
`~/agents`. The user proposed compiling them into boot with shared
conditions factored into groups (this route is the writing group), via a
build step or an `~/agents` exception; related to
`gaps/agent-specific-durable-boot-compilation.md`.

## 2026-09-30 — compiled boot replaces unconditional reads

Contributing-model: opus-5.5.

User direction, same session as the writing-route entry: an effectively
unconditional read belongs in the file the harness protects across
compaction, and a reread of text already in that file is harm (small
repetitions exempted). `AGENTS.user.md` must not enter the tracked global
file, so the build target is the git-excluded `AGENTS.boot.md`. The user
approved an acli build helper run from the `~/agents` pre-commit hook and
the retargeting of harness symlinks.

`scripts/build-boot` now generates § Activity routes in `AGENTS.global.md`
from the Governs rows, grouped under shared conditions (the user's
suggestion; the writing group carries the documents-for-readers trigger and
steer), and appends `AGENTS.user.md` in the boot. Reread paths closed: the
global user-policy read now fires only without the compiled heading; the
`~/agents` glossary entry read skips its Governs rows; the advisor packet
counts boot-contained sources as read at their session-start hash. Accepted
duplication: hand-written boot routes (language tooling, perf, plan
grilling, refresher) still overlap their generated rows because they carry
immediate steers. Boot size: `AGENTS.global.md` 54.4 → 61.6 KB; the boot adds
8.9 KB of user policy that sessions previously read separately.

Traces: a session in a repo without `GLOSSARY.agents.md` now sees the
writing route; a fresh clone without a build links `AGENTS.global.md` and
falls back to reading `AGENTS.user.md`; a commit staging only part of
`AGENTS.global.md` gets the regenerated section without the unstaged hunks
(regression test). Open: per-harness boots folding harness and default-model
supplements (`gaps/agent-specific-durable-boot-compilation.md`).

## 2026-09-30 — prose file paths are anchored; `:line` is optional

- **User direction** — "add a brief AGENTS.global note that file paths in
  your prose should always be ~ relative, project root relative, or
  absolute (no restriction on commands/code/docs)", then "the :line is not
  mandatory".
- **Incident** — a survey report ended "Files are in
  `~/agents/surveys/agent-harness-efficiency/`:" followed by `survey.md`,
  `frontier.md` and `measurements/...`, which are unusable when copied alone
  and not recognized as file links. The earlier § File citations text named
  only the `project/relative/path:line` form, which read as a mandatory line
  suffix and did not forbid paths relative to a directory named earlier.
- **Placement** — `AGENTS.global.md` § File citations, which already owns
  path form; `AGENTS.user.md` § Copyable file references stays the
  user-specific echo-a-full-path rule.
- **Traces** — a chat list of several files in one directory → each entry is
  a `~/…` or project-root path. A commit body naming `topics/foo.md` →
  project-root-relative, allowed. A Markdown doc linking its sibling
  `frontier.md` → authored-document link, exempt. `cd dir && cat y` →
  command, exempt. Citing a function → append `:line`; citing a whole new file
  → no suffix.

Contributing-model: opus-5.5

## 2026-10-01 — compiled essential rereads after compaction

Contributing-model: 6-Astra

- **Evidence supplied by the user** — an attributed Sol session said “I did
  **not** reread them after compaction” and that exact writing-topic text was
  no longer visible. Its elicited paraphrase retained generic reader, evidence,
  active-voice, concrete-word, and concision advice. It did not mention the
  current technical-writing priority order, deletion-only corrections, or
  stress-position procedure. This sample does not prove all unmentioned advice
  was lost, that later prose degraded, or that compaction classified the advice
  as “boring”. The source session id, exact model version, and effort were not
  supplied; no independent provider-log inspection was performed.
- **User-directed outcome** — restore a similar armed state after compaction,
  including important instructions in indirectly reached topics, without
  embedding writing bodies in boot. Keep the complete first-read topics;
  annotate important spans cheaply; compile essential-only reread companions.
  Omit conditional unmarked content, but pre-include flagged content in topics
  that may be reached through conditional routes. First-step scoped agent
  instructions activate the recursive packet. A read-observing harness can use
  the non-recursive packets, and a recursive read discharges their coverage.
- **Mechanism** — boot defines three material tiers, a once-opened obligation,
  and a compiled registry initially rooted at technical writing and paper
  writing. The compiler emits direct and recursive companions plus a standalone
  `AGENTS.on-compact.md` from boot's same rule block. The full tool read is the
  contract, overriding generic cadence and equivalence exceptions. Source and
  extracted-content hashes let a harness recognize packet versions/coverage.
- **Essential selection** — technical writing marks priority order and the
  stress-position procedure; paper writing marks abstract, evidence backfill,
  and evidence-ceiling rules. General writing contributes its cutting and
  determiner rules without a third boot activity root. These are initial
  selections, not evidence that unmarked rules are unimportant in every task.
- **Checks and traces** — a compacted report continuation reads one recursive
  packet, acquiring flagged paper/general-writing content through reachable
  links too; unrelated code work reads none. An unmarked intermediate topic
  still carries graph reachability. Cycles/diamonds contribute once. Partial
  tool output does not discharge a read; another compact invalidates prior
  coverage. End-to-end compiler checks cover these graph properties, stale
  outputs, malformed markers, and preservation of unstaged edits in index mode.
- **Limit and follow-up** — instruction compliance and prose quality remain
  unmeasured. The user subsequently authorized YA read observation and optional
  forced injection after an N-turn/time grace period; that implementation is
  separate from generating the packets and must avoid reinjecting recursively
  covered material. Generating a file alone does not install a harness hook.

## 2026-10-01 — Codex prose corrections and protected harness boots

Contributing-model: 6-Astra

The user supplied a copyedit report identifying repeated evidence disclaimers,
scattered bold and bullet lead-ins, a heading contradicting acquisition order,
first-person editorial asides, opaque labels/jargon, restatement and closing
hedges. They explicitly requested actionable bans in `AGENTS.codex.md`.
The resulting rules retain local status differences, useful technical terms,
and materially personal testimony; they do not ban honest uncertainty or all
first person. These exceptions survived traces of mixed measured/proposed
sections, a personal incident account, and a document with substantive
technical vocabulary. The report supports this correction, not a claim that
all Codex models exhibit the defects or that the rules' effects were measured.

The user also requested confirmation or repair of harness-supplement boot
compilation. Inspection found only a shared global-plus-user boot. The compiler
now emits separate harness boots; link selection and fresh installer targets
use them. Tests check exclusion of other harnesses' rules, source freshness,
link reversal, and preservation/restoration of mixed pre-existing targets.
Existing model/launcher routing remains conditional. YA's restoration design
is captured as a sketch with default-off per-provider controls and a turn
delay; no YA runtime injection was implemented in this slice.

## 2026-10-01 — shorten harness supplements against the shared boot

Contributing-model: 6-Astra

The user directed brevity on the assumption of legitimate originating
failures, explicitly deferred re-verification, and then requested removal of
fully redundant harness restatements. The four compiled supplements totaled
14,156 bytes including the just-added Codex writing block. Compression retains
harness-specific triggers, commands, exceptions and action boundaries; shared
attribution, identity authority, exact-anchor and delegation rules remain in
global boot. The open work is
`gaps/harness-supplement-reverification.md`, not a claim of measured benefit.

Traces: a repeated Claude attribution request still meets the global repeated
injection override; an unresolved Codex identity still reaches its recovery
topic; repeated Claude Edit text retains the unique-line disambiguation;
Copilot optional delegation still needs all three visible proof facts; a
compacted job owner still cannot finalize before consuming its result. The
prose correction retains substantive uncertainty and personal testimony.

## 2026-10-05 — hill-climbing promotion must check component harm

- Incident: Arabic ASR adopted lower LR and 107 transcript repairs together
  after a media-WER gain (paired p=.006). Later recipes inherited both while
  the evidence table merely noted unresolved attribution. The user pointed
  out that one component could harm and conceal a stronger subset.
- Decision: RESEARCH routes hill-climbing promotion to judgment's component
  controls requirement. Existing attribution guidance alone did not prevent
  propagation of untested ingredients.
- Trace: a helpful LR change masks harmful repairs. The missing crossed arms
  expose the cancellation before both become standard; unrelated contrasts
  are reused, not rerun.
- Trace: neither component helps alone but their interaction does. The rule
  permits retaining the supported combination rather than rejecting both.
- Trace: existing matched controls already separate effects. Reuse satisfies
  the requirement; the best measured checkpoint can remain provisional while
  missing controls run, without authorizing indefinite attribution debt.
- Status: user-directed requirement and trace simulation; no measured effect
  on agent research outcomes is claimed.

## 2026-10-06 — paper submission requires retrieved-citation proof

- User direction, during a citation audit of the PII ACL submission: "no
  submissions or final revisions can proceed without persisted
  grounded-retrieval proof of citations or a user-approval of
  unretrievable (indirect or model-memory-attested cites)."
- Decision: a `paper-writing` section inside the mandatory-reread markers,
  so the gate rides the compaction-protected packet. `research-writing`
  already asked to verify metadata and claim support, but it set no
  persisted record and no stop, so a fluent bibliography could be packaged
  on recall. The record lives beside the bibliography and covers the cited
  set from the build, not every bib entry.
- Trace: a 2026 arXiv entry that only a search snippet attests is
  unretrieved. It is listed for the user, and packaging waits for an
  approval recorded with its date.
- Trace: an audit corrects a page range after the record exists. The
  changed entry needs a fresh record line before the gate passes again;
  unchanged entries keep theirs.
- Trace: handouts inherit paper-writing rules at a lower proof bar, but
  have no submission or final revision, so the gate does not fire.
- Status: user-directed requirement and trace simulation; no measured
  effect is claimed.

## 2026-10-08 — conversation math is always LaTeX

- User direction, after a math answer arrived with Unicode superscript
  powers: mandate "proper latex math blocks instead of unicode 'math'",
  unconditionally — "fine for TUI too".
- Decision: a bullet in `AGENTS.user.md` § Writing and summary style, so
  it compiles into every harness boot. YA's opt-in Agent Context hint
  ("Tell agents this client renders LaTeX math", `packages/shared/src/
  agent-context.ts`) stays as a product feature for other users; it
  recommends the same `\( \)` / `\[ \]` delimiters, so the two agree.
- Trace: a reply in a Markdown file or code comment is outside scope; the
  rule names conversation, and file formats keep their own syntax.
- Status: user-directed requirement; no measured effect is claimed.

## 2026-10-12 — paper links must become citations before the gate

- Incident, PII ACL paper: the coarse–fine decoding section cited
  Lester et al. (2020) only as an ACL Anthology hyperlink, so it was
  missing from the reference list and from the retrieved-citation record.
  User direction: "final review pass includes looking for
  real/conventional cite for anything that is an HTML link to a published
  paper."
- Decision: a paragraph inside the `paper-writing` citation gate's
  mandatory-reread markers. The gate covered "every reference the build
  actually cites", and a link never becomes a citation key, so linked
  papers skipped both the bibliography and the proof record.
- Trace: the paper's data-terms table links SPY, KLUE, HiNER, idner-news-2k
  and MultiGraSCCo to distributions. The links stay as access pointers;
  each described dataset paper still needs a cite where the data is used.
  `savkin2025-spy` was in the .bib but cited nowhere.
- Status: user-directed requirement after an observed miss; no measured
  effect is claimed.

## 2026-10-15 — project directory conventions and the program dashboard

- User direction, while a `~/draft` research dashboard moved into this
  library: add conventions "to aid 'project directory' discovery", i.e.
  clarify `ROOT.md`, programs, and the file and directory patterns that
  implicitly register handouts and program gaps and sketches; the project
  root is implicitly a root program; the directory view should let one
  browse topics, gaps, program and glossary definitions.
- Decision: one topic, `topics/project-directory.md`, holds the path and
  name table and points to each kind's existing owner (TOPICS.md,
  glossary, topic-doc-format, gaps/README.md, handoffs, paper-drafting,
  paper-projects, research-survey, handout-writing, progress-report)
  instead of restating their rules. New rules it adds: the repository
  root is the root program; a program's `ROOT.md` first `## ` heading is
  its current focus, with `research/ROOT.md` the research program's case;
  handouts are `<slug>-handout.md`, `handouts/`, or dated
  `[<slug>-]progress-YYYY-MM-DD.md`; a date in a name is the document's
  date. `_RESEARCH/artifacts.md` (handouts, progress reports) and
  `progress-report.md` now place reports in the program they cover.
  The `program-view` template base implements the table.
- Route cost: one `Governs:` line, so one generated boot route under
  "Instructions and project documents".
- Trace: an agent writes a second handout for a program and names it
  `findings-2026-10-15.md`. The handout route (`artifacts.md` § Handouts)
  now says to name it `<slug>-handout.md`; without that the dashboard
  lists it as an ordinary document, which is a discoverability miss, not
  a loss.
- Trace: extensionless `ROOT` (handoff pointer, owned by handoffs.md) and
  `ROOT.md` (focus document) coexist in one program; the table lists them
  as separate kinds so neither is read as the other.
- Status: user-directed requirement; no measured effect is claimed.

## 2026-10-16 — a "note" lands in topics/, never a notes/ directory

- Incident (user-attributed): in `~/draft`, agents answering "user-requested
  memo" or "note" requests had built
  `research/speech-recognition/notes/` with 14 memo files and three data
  subdirectories, unnoticed by the user. Those files sat outside every
  topic collection, so no lede, glossary or dashboard listing found them by
  topic. The user moved them all to the program's `topics/` and directed:
  a "note" means a new or added section to a `topics/` file, not a
  `notes/` directory.
- Cause: the 2026-06-11 landing-site entry kept "prefer a section over a
  new file" out of `TOPICS.md` as already present in `AGENTS.md`. It is no
  longer in the boot, and the `TOPICS.md` read triggers only on creating a
  topic or choosing its scope. A request phrased as "write a memo" or "a
  note" never fires that trigger, so agents picked a directory by its
  name.
- Fix: one sentence in `AGENTS.global.md` § Project topics. A requested
  note or memo becomes a new or extended section of the relevant `topics/`
  doc, or a new topic doc when none fits; never a `notes/` directory. It
  sits in the boot because the failing request does not route anywhere
  else.
- Trace: asked to "write a note on whether model X trained on our test
  set", an agent now extends the program's contamination topic (or creates
  one) instead of creating `notes/x-contamination.md`.
- Status: user-directed rule; no measured effect is claimed.

## 2026-10-17 — do not tag graehl's own hedges back to him

- Incident (oss puzzle session, claude-opus-5-5): graehl said a mirror
  trick was common in one area "and probably in the final advanced
  puzzles". The agent wrote the hint with "(user's expectation)" and its
  reply added "marked as your expectation, not something we've seen yet".
  graehl: "probably" suffices; he does not want to read prose evidence of
  the agent's epistemic markers on something he just stated as
  provisional.
- Discussion kept the function: a source tag tells a later agent whether
  to defer to the user's play experience or to verify an agent's
  inference. So the tag stays in agent-facing records (the oss hint now
  reads "probably ... (user)"); only conversation drops it. User-directed
  scope: reasoning, tracking and handoffs may use it freely; handouts,
  papers and summaries carry it when their reader needs it.
- Decision: a bullet in `AGENTS.user.md` § Writing and summary style,
  beside the gloss and rebuttal rules it parallels.
- Trace: the agent has evidence against his guess (a decoded level shows
  no mirrors). That is new evidence, still welcome; the rule forbids only
  re-labelling the guess, not answering it.
- Trace: the agent's own uncertain claim still gets `My current model:`;
  the rule covers his hedges, not the agent's.
- Status: user-directed preference; no measured effect is claimed.

## 2026-10-17 — addendum: distant hunches may be recalled

- User-directed refinement of the entry above: when his provisional claim
  is from far back in the conversation, or an earlier session, restating
  that it was a hunch and what it rested on is welcome; he may not
  remember its basis. The rule targets echoing a hedge he just wrote.
- Status: user-directed preference; no measured effect is claimed.

## 2026-10-18 — verification value, retention cost, and review evidence

- User observation: development sessions routinely invested heavily in tests,
  including slow cases for small features; software was growing in test expense.
  The user wants global defaults reached before building any durable script or
  software, with the important decisions at the top of the scoped topic.
- Inspection: global `testing.md` prescribed test-first development as an
  invariant. YA already routed test additions through a value/cost policy, but
  its local full-suite cadence imposed separate execution cost. Those local
  rules were adjusted separately; no relay or YA check inventory belongs here.
- User clarification: tests that prove the requested implementation and are
  then thrown away are fine. Initial verification value and future regression
  value are distinct. Committing temporary tests before deleting them can aid
  later harsh review, but single-commit ticket reviews and project-required
  tests must override the default. The XMT local override was strengthened
  separately; no general permission for additional review commits is implied.
- Decision: route durable development from the existing Feature validation
  section to `testing.md`; put cost, scope, retention, and project precedence
  first. Replace unconditional TDD with an optional technique, preserve the
  real-entrypoint smoke, and teach harsh review to inspect historical evidence
  without automatically demanding that temporary tests return to CI.
- Trace: a small retained helper uses a direct activating check without a
  speculative test harness or full-suite run. Unrelated discussion does not
  activate the development read; test-only review still activates its own route.
- Trace: an expensive temporary check proves the implementation. If its review
  value warrants history and project policy permits, a later removal commit
  points to it. A range reviewer retrieves the intermediate test even though
  it vanished from the net diff; retention still depends on future value.
- Trace: a rare destructive race can justify retained integration coverage
  despite low frequency. A cheap mocked assertion that restates a helper can
  be dropped without a replacement. Neither case is decided by test count.
- Trace: a Gerrit ticket keeps required tests and one review commit; the
  optional evidence/removal pair cannot override its project policy. A shared
  transport change with uncertain affected callers still merits broader checks.
- Validation: instruction traces and generated-route checks; no measured
  reduction in session effort or regression rate is claimed.
- Contributing-model: 6-Astra

## 2026-10-18 — harsh-review groups by feature and preserves context

- User direction: relax the serial fold's small consecutive chunks after a
  fast preview. A series opening, revising, and fixing one logical feature
  may be reviewed together, including noncontiguous commits interleaved by
  concurrent efforts. Related work should transmit across-commit knowledge
  through one context chain; identified independent regions may run in parallel.
- Decision: prefer fewer coherent groups that fit context, with explicit
  commit membership and partial-commit scope where needed. Carry accumulated
  understanding and evidence as well as findings across dependent passes.
  Keep full change reads, final interaction checks, and the contiguous marker.
  The expected reduction in repeated exploration is unmeasured.
- Trace: feature commits A1, A2, and A3 fit one context. The preview groups
  them rather than forcing three fresh reviewers. If their combined reasoning
  exceeds context, serial passes carry the established contracts and findings;
  no fixed chunk count overrides capacity.
- Trace: history A1, B1, A2 contains one feature in A1/A2. Reviewing those
  member patches leaves B1 pending and the contiguous prefix at A1. Resume
  sees A2 already covered; only completing B1 and relevant interactions closes
  the range. A commit split across groups stays pending until all parts close.
- Trace: separate files change a producer and consumer of the same contract.
  Disjoint paths do not authorize independent review; keep their work serial.
  Unrelated regions can run concurrently, with the parent integrating results
  and checking interactions. A discovered dependency joins the affected work
  into one context chain before closure.
- Trace: a test introduced and removed within a feature group vanishes from
  its net diff. Full member-patch reads retain that verification evidence;
  grouping and preview alone never establish coverage.
- Validation: manual forward traces and diff inspection; no outcome ablation.
- Contributing-model: 6-Astra

## 2026-10-18 — harsh-review skips generated output and pure formatting

- User direction: skip contents, including whole commits, that are only
  automatically generated output, such as retrieved paper figures, Markdown
  extracts, and run records. Follow-up explicitly includes pure code reformatting.
- Decision: classify exclusions before loading bulk patches; record their
  scope and reasons as accounted-for coverage. Remove the conflicting demand
  to sample generated resources or read extracted Markdown as authored prose.
  Keep substantive source/configuration/interpretation review; generated
  output checks require an explicit request or a concrete finding. Agent-authored
  code and prose are not automatically generated output under this exclusion.
- Trace: a range contains only retrieved figures, extracted text, and machine
  run records. Preview establishes their provenance; contents are skipped,
  the verdict states no reviewable changes, and the contiguous marker can
  advance. The exclusion does not create a permanent resume gap.
- Trace: a mixed commit changes an extractor and refreshes its output. Review
  the extractor; skip generated contents. An authored interpretation beside
  the extracts remains reviewable despite sharing their `.md` extension.
- Trace: a known formatter-only commit is excluded after establishing that
  classification. A commit labeled formatting that also changes a condition
  retains review of the condition; whitespace-insensitive comparison alone
  cannot excuse a Python indentation or string-content change.
- Trace: generated or formatting-only commits interleave a feature's changes.
  Explicit exclusions close those portions; any substantive unreviewed portion
  still prevents the marker from crossing it.
- Validation: manual forward traces and diff checks; no outcome ablation.
- Contributing-model: 6-Astra

## 2026-10-19 — session-turn origin is a stable user default

- User direction (harsh-review triage): keep the user-facing message an
  unadorned user turn; do not default `session-turn` to a non-user origin.
  Agents and scripts declare non-user provenance explicitly. The previous
  default depended on whether `AGENTCTL_SESSION_ID` was set, so a cron job or
  a session not launched through agentctl claimed rendezvous
  `latest-session`, while an agent-launched human-facing caller could not.
- Decision: `--origin` defaults to `user`. `agentctl_messages.py` and
  `rendezvous.py` already pass `coordination` and `rendezvous`;
  `advisor/serve.md` now tells the advisor transport to pass
  `--origin automation`, and `topics/helper-scripts.md` documents the option
  and gives peer nudges `--origin coordination`. YA renders every origin as a
  plain user message and uses it only to decide rendezvous publication.
- Trace: an agent delivers an advisor packet with the documented command.
  It now passes `--origin automation`; the advisor's project `latest-session`
  is unchanged, as it was under the old default inside an agentctl session.
- Trace: an agent following only `topics/helper-scripts.md` sends an
  unprompted status turn to another session. The option text says agents
  pass a non-user origin; omitting it would misroute later uploads to that
  recipient, a recoverable routing error rather than a data loss.
- Validation: `tests/test_session_turn.py` pins the default with the session
  variable set and unset and checks that only user turns advance
  `latest-session`; no outcome ablation.
- Contributing-model: opus-5.5

## 2026-10-19 — supplement inventory: compiled versus routed

- Trigger: harsh review of ed4b84b31e57..7d8e833f6210 found `README.md`
  omitting `AGENTS.copilot.md`, and "Astra has no boot supplement" in
  `README.md` and this topic reading as denying `AGENTS.astra.md` exists.
- Finding: the sentence dates from the 2026-09-07 entry that removed an empty
  Astra file. `1e020323` (2026-10-17) restored `AGENTS.astra.md` for the
  epistemic-status steer without updating it, so it became false rather than
  merely ambiguous.
- Decision: describe the real distinction. Harness and backend supplements
  (Codex, Claude, Grok, Copilot) are compiled into
  `AGENTS.boot.<harness>.md`; model and launcher supplements are routed reads
  selected from recorded identity. The README inventory now lists
  `AGENTS.copilot.md`, `AGENTS.ya.md`, and `AGENTS.deepseek.md`.
- Trace: an agent asked whether Astra sessions get model-specific guidance
  reads the topic and finds that `AGENTS.astra.md` is routed by model id, not
  that none exists; one asked which files `build-boot` embeds finds the four
  harness supplements named in one row.
- Validation: text checked against `scripts/build-boot` `HARNESSES` and the
  activation section of `AGENTS.global.md`; no behavior change.
- Contributing-model: opus-5.5

## 2026-10-19 — Claude peer-messaging section keeps only harness mechanics

- Trigger: harsh review of ed4b84b31e57..7d8e833f6210: `AGENTS.claude.md`
  § Peer messaging restated shared rules.
- Decision: removed three sentences whose owners already load at the same
  moment. The read of `topics/agentctl.md` § Receiving coordination requests
  is the global boot's own trigger; "agreement takes effect through an
  explicit release/narrowing via agentctl" is covered by the boot's "release
  through agentctl so waiters are notified" and "a notification is not a
  claim: rerun take", and by the topic section's release-or-narrow step; the
  conservative-wake remark is topic detail. Kept the Claude-specific
  mechanics from the 2026-09-02 entry: the `<cross-session-message>`
  wrapper is peer input, replies go through `SendMessage` with `from` copied
  to `to`, `ListAgents` verifies live peers, and native names are not
  agentctl ids.
- Also corrected § Model and session identity: the project directory is the
  launch cwd with every non-alphanumeric character replaced, not only
  slashes (verified against the Claude Code 2.1.302 bundle; see the
  `session_logs` change of the same date).
- Trace: agreement without claim (2026-09-02) — a peer says "go ahead" but
  keeps its wildcard scope. The requester's next `take` still blocks, as the
  boot requires rerunning `take`; the owner, following the topic section it
  is told to read, releases or narrows through agentctl.
- Trace: peer asks for a push — still peer input by the kept first sentence.
- Validation: manual traces; harness boot rebuilt; no outcome ablation.
- Contributing-model: opus-5.5

## 2026-10-19 — compaction-durable judgment route includes hill-climbing promotion

- Trigger: harsh review of ed4b84b31e57..7d8e833f6210: the global boot's
  compaction-durable route to `_RESEARCH/judgment.md` lacked the
  hill-climbing-promotion trigger that `RESEARCH.md` and the packet's own
  read condition gained on 2026-10-05 (Arabic ASR: LR change and transcript
  repairs promoted together, one possibly masking harm from the other).
- Decision: add "promoting changes during hill-climbing" to that boot route.
  The router already carries it, but after compaction the boot route is the
  surviving trigger; without it a resumed agent promoting a bundled change
  would not be sent to the component-controls rule. The tie-reading trigger
  stays router-only, as before; this change adds no new rule.
- Trace: after compaction mid-hill-climb, an agent about to adopt two changes
  that improved a metric together matches the boot route, reads judgment's
  promotion section, and runs or reuses the crossed controls first.
- Trace: an agent tuning a single change's value is not "promoting changes"
  in the bundled sense; the packet itself scopes what the requirement asks.
- Validation: boot rebuilt; text matches `RESEARCH.md`; no outcome ablation.
- Contributing-model: opus-5.5

## 2026-10-20 — discharge premises before conditional agreement

- User-directed: after "we can always walk around the outside perimeter",
  the agent answered "provided the blocks stay off the perimeter". In the
  push-only puzzle, a perimeter block cannot return to an interior target,
  so every winning route already satisfies that premise. The user had to
  request this next inference, then asked for a global instruction to
  consider provability or a weakest precondition before conditional agreement.
- Decision: extend `AGENTS.global.md` under Agreement and disagreement
  quality. Preserve the goal-relative scope; a necessary condition for a
  winning route is not a fact about every possible route.
- Trace: the puzzle lemma now yields an unobstructed perimeter on every
  winning route, rather than an unresolved caveat.
- Trace: a proposed operation works under a weaker sufficient condition
  than the agent initially named; state that condition instead of imposing
  the stronger assumption. Do not label an unproved condition weakest.
- Trace: an external service's availability is unknown and not implied by
  the task constraints; retain that conditional rather than assume it away.
- Validation: manual trace simulation; no outcome ablation.
- Contributing-model: gpt-6-astra

## 2026-10-20 — maintain the discussion model across puzzle conjectures

- Incident: in the oss mixed-hero puzzle discussion, the agent endorsed a
  Wizard-symmetry argument after silently narrowing Bard influence on a
  Wizard region to direct movement of the Wizard. Moving its stone also
  changes a subsequent swap. The conversational narrowing displaced the
  wider state model despite the project's explicit-grid requirement.
- User-directed: keep checked versions of basic/certain facts in a working
  map; add domain advice and a non-boot abstract topic. The user specifically
  rejected a general proving-conjectures checklist in favor of signposting
  omissions encouraged by terse, deferential discussion.
- Decision: `topics/collaborative-puzzle-reasoning.md`, with a scoped read
  trigger in oss `AGENTS.md`; no global boot or activity-route addition.
- Traces: a confident symmetry conjecture retains indirect stone/swap
  effects; a corrected mechanic reopens dependent conclusions; an established
  observation remains evidence without repeated caveats in conversation.
- Validation: manual trace simulation and route inspection; no causal claim
  that boot tone caused the failure or that this advice fixes it.
- Naming follow-up: the user observed that overly short names can invite
  slippage for either participant. The topic now keeps shorthand tied to
  its referent. Trace: "Wizard symmetry" cannot silently shift from the
  region's joint state to the Wizard's position; an unambiguous established
  name needs no repeated expansion.
- Contributing-model: 6-Astra

## 2026-10-20 — global discovery for collaborative reasoning

- User clarification: reasoning spans domains; the non-boot topic needs a
  read trigger in `~/agents` boot. Puzzle-specific guidance belongs in oss.
- Renamed the topic to `topics/collaborative-reasoning.md`, generalized its
  state/interactions wording to entities and dependencies, and added a short
  trigger under Agreement and disagreement quality in `AGENTS.global.md`.
  The oss route follows the new name and retains its game-specific model.
- Traces: a cross-turn engineering argument loads the topic without a puzzle
  analogy; diagnosing a failed mathematical argument also triggers it; a
  routine factual answer does not. The topic body remains outside boot.
- Validation: route/reference inspection and boot rebuild; no outcome ablation.
- Contributing-model: 6-Astra

## 2026-10-21 — retained prototypes need quality judgment before scale-up

- User report: repeated corrections of Opus, Sol and Astra across ML projects
  for inefficient greedy/beam decoding and poorly ordered experiments. The
  immediate ASR Opus session was already being corrected manually. The user
  wants reusable building blocks introduced in an expedient, measured, logged
  order, with well-engineered second runs and fan-out. Broader intent: "if we
  didn't throw it away, immediately think about how to make it good (with
  ultimate scale/cost in mind)." This includes future-session orientation and
  improvements, and reviewer-facing training/evaluation code and resources.
  These are authorized quality duties even without separate improvement asks.
- Retrieved evidence: `~/draft/research/speech-recognition/topics/asr-techniques.evidence.md`
  records Vietnamese fusion at 21,215 s versus 111 s without LM, with 591,518
  unbatched calls on a shared GPU. The same setting reached Haitian, Albanian,
  Swahili and Tamil; only Vietnamese improved. These are archived measurements,
  not a controlled estimate of batching's speedup. The broader eleven-language
  goal is not evidence of eleven completed fusion runs.
- Session trace: the commit note for draft `d3ac41f13` identifies Claude
  session `fac0aa01-30b3-49c3-b531-63211e101305`, Opus 5.5, medium effort.
  Its 2026-10-20 15:46 UTC response recognized one-call-per-word cost and
  undeployable speed; later updates still reported Swahili/Tamil fusion
  running for hours. At 2026-10-21 17:18 UTC it proposed batching and caching
  only after the user asked about runtime, ending by asking whether to make
  speeding up the decoder a task. This supports a failure to treat quality
  work as already in scope, beyond mere failure to notice a slow run.
- Code qualification: at `d3ac41f13`, `scripts/asr_ctc_lm_beam.py` calls
  `WordLM.score` synchronously per candidate and `reset` per utterance.
  `scripts/asr_lm_beam.py` already caches word-prefix KV state and scores,
  deep-copies branch state, and prefills the prompt again on reset. Its
  tokenization-mismatch path recomputes full scores. Thus the session's claim
  that every call recomputed the prompt is not established by the code; no
  measured fallback frequency was retrieved. The current dirty implementation
  introduces `BatchWordLM`; it belongs to the user's ongoing correction and
  was left untouched. Historical code and records, not those new edits, ground
  this diagnosis.
- PII corroboration: `~/draft/research/pii/frontier/gaps/inference-physical-batch-receipts.md`
  records input-order waves, missing physical-batch timing and a required
  length-sort/source-order-restoration fix. This ledger's 2026-08-15
  repeated-prefix entry already records an optimization stranded in the MT
  caller rather than transferred to PII. These support the reusable-facility
  and real-caller checks; they do not prove every listed failure in every run.
- Instruction diagnosis: strongest-cheap-baseline guidance fired when judging
  an elaborate arm; component controls fired at promotion. Neither explicitly
  governed ordering the next experiment or accepting a prototype for repeated
  use. Testing correctly distinguishes a functioning mechanism from benefit,
  but a successful smoke could still be treated as readiness to fan out.
  Run provenance made expensive work traceable without asking whether a
  cheaper path bought the same decision. Scope discipline and throwaway-code
  shortcuts lacked an explicit transition when continued use was authorized.
  Project goals imply sustained compute and possible publication, while local
  helper knowledge and a "helped" technique table do not alone make the next
  implementation efficient or its experiment ordering sensible. These are
  plausible instruction failure mechanisms, not an ablation of causality.
- Alternatives: a larger global decode checklist would tax unrelated tasks
  and miss the general retained-prototype duty. More task-local cache advice
  repeats the failed transfer strategy. A mandatory runtime threshold or
  universal launcher gate cannot decide scientific value, proxy validity or
  development payoff across workloads. Keep the concrete decoder repair in
  draft, and make the quality/scaling decision explicit in existing global
  routes and concern packets; add no new framework, run schema or approval.
- Decision: boot carries the retained-prototype quality duty and short routes;
  design-thinking owns future-use quality and its scope reconciliation;
  prototyping explicitly exits disposable shortcuts on retention. RESEARCH
  judgment owns upstream-first selection and building-block progression. RUNS
  resources owns actual execution readiness and development/restart economics.
- User correction preserved: "keep gpus busy" remains good advice. On already
  paid capacity without usage-based power charges, idle GPUs do not save rent.
  Develop alongside useful running work, then compare remaining completion
  costs; cancel/relaunch only when it wins. An initial wording that could
  encourage idle hardware during optimization was replaced before landing.
- Trace: a small serial probe works, then an eleven-language campaign is
  proposed. Retention triggers quality assessment immediately; expansion
  triggers a cheap-selection and amortized-engineering decision. The existing
  run records hold the rationale and pilot receipts, not a new checklist file.
- Trace: fusion is plausibly additive while training quality remains weak.
  Use cheap development selection for upstream changes, check proxy ranking
  against task quality, then test fusion on promising milestones. If fusion
  itself diagnoses the bottleneck or is the requested product, a bounded early
  experiment remains valid; no exhaustive upstream search is demanded.
- Trace: a run has 5 h left; development takes 30 min while it continues,
  validation/restart plus the improved remaining work takes 40 min. Restart
  beats the 4.5 h then left. With only 10 min left initially, finish the run
  and use the improvement for the campaign. Sunk cost does not decide; saved
  progress, contention and source isolation still matter.
- Trace: a retained training/eval prototype becomes a paper resource.
  Explicit configuration, readable shared code and reproducible evidence are
  quality work within the program, even without an optimization request.
  Future sessions can recover why the recipe exists and what remains worth
  changing. A truly disposable one-question probe keeps its cheap shortcuts.
- Trace: online latency measurements, non-autoregressive models and tiny jobs
  do not need fictitious prefix caches or throughput-maximizing batches.
  Applicable mechanisms and payoff govern; cached receipts avoid repeated
  pilots when code/configuration/workload remain compatible.
- Validation: manual counterexample traces and route inspection. No causal
  improvement in agent behavior is established without later outcome evidence.
- Contributing-model: 6-Astra

## 2026-10-21 — shared ML knowledge has a cross-program entry point

- User follow-up: ML/model-training efforts share learnings, evidence and
  implementations, at least across draft. Requested a personal agents topic
  read for training/evaluation, bidirectional pointers, and a draft boot
  declaration identifying `~/agents` as the user's GitHub checkout.
- Decision: `topics/ml-model-development.md` owns discovery and the feedback
  loop, linking existing judgment/resource contracts rather than duplicating
  them. Draft retains its implementations and evidence; verified entry points
  include trainlib samplers, decodelib prefix caching, training safeguards,
  evaluation splits and the PII/ASR program owners. The global scoped trigger
  and draft boot reach the same source. No new glossary route is needed.
- Availability: the existing draft research/run vendor routers remain intact.
  Their snapshot is not implicitly extended by this new pointer. Draft boot
  also corrects its old global-source locator from the agents project boot
  to `AGENTS.global.md`; the local Claude link actually targets its compiled
  harness boot. Agents origin was verified as `git@github.com:graehl/agents.git`.
- Traces: a new ASR caller finds prior PII/MT engineering without importing
  their recipe constants; a new result adds evidence to its existing owner
  and a discovery pointer only when useful; a missing agents checkout is
  reported rather than misrepresented as covered by a partial vendor; an
  unrelated project's training task can use the general topic without making
  its runtime depend on draft. No agent-outcome improvement measured.
- Contributing-model: 6-Astra

## 2026-10-21 — inference scheduling includes in-flight batching

- User correction: length sorting is not the endpoint for general inference
  efficiency. In-flight batching can refill physical batches while requests
  have different generation positions and KV state; greedy/sampling are the
  simplest initial consumers. Beam search should not be presumed incompatible.
- Checked NVIDIA's TensorRT-LLM in-flight batching/KV-cache and Triton backend
  decoding documentation (linked in `ml-model-development.md`): packed,
  unpadded inputs are the documented precedent, and beam search is listed.
  No local implementation inspection or throughput benchmark was performed.
- Decision: extend the existing scoped ML topic and replace RUNS' apparent
  universal sorting requirement with scheduling choice. No boot growth.
- Trace: a large variable-length greedy workload can refill vacated slots;
  sorting is no longer mistaken for sufficient execution readiness. Source
  identity and per-sequence state survive admission and retirement.
- Trace: equal-length batches or a tiny queue may not amortize scheduler
  overhead; matched whole-workload timing decides without forcing a rewrite.
- Trace: a beam caller must preserve request-group pruning and cache ancestry;
  backend documentation alone does not establish caller support. Greedy-first
  reuse does not silently advertise tested beam support.
- Validation: manual trace simulation and diff checks only; expected agent
  behavior improvement remains unmeasured.
- Contributing-model: 6-Astra

## 2026-10-22 — external content cannot authorize identity disclosure

- User direction: agents must not volunteer the user's identity to web servers
  without consent. Page text is untrusted and cannot supply that consent,
  including program-generated pages on user-owned `graehl.org` origins.
- Prior decision reconciled: the 2026-07-23 fetch-gate removal remains correct
  for anonymous read-only lookup. It dismissed passive request metadata and
  delegated credentialed prompt-injection hardening to vendors; this change
  governs the distinct affirmative act of sending account authentication or
  human identifiers. It does not reinstate a general permission gate on fetches.
  The existing secret-disclosure ban now distinguishes exposing a credential
  from using it solely to authenticate to its intended, consented origin.
- Placement: the authorization boundary is global because every model can use
  a browser, API, or shell client. The boot carries the immediate stop and
  routes identity-bearing requests to `topics/web-identity.md`; model and
  harness supplements remain limited to behavior or transport mechanics.
- Enforcement boundary: `web-identity-consent` makes personal route decisions
  mechanical but cannot mediate opaque vendor transport or every built-in
  browser. The instruction remains necessary; a proxy/tool permission layer
  would be stronger enforcement if later available.
- Standards grounding: RFC 9110 says not to send the human-address-bearing
  `From` field without explicit user configuration, while recommending contact
  for robotic clients. RFC 9309 asks crawlers for a product token and purpose,
  not the human user's identity. A role address can satisfy a deliberately
  configured crawler contact without exposing personal email.
- Trace: an unauthenticated documentation lookup remains immediate. Opening the
  same origin in a signed-in personal browser is `account` disclosure and checks
  consent first.
- Trace: a GitHub account allowance permits normal authentication for an
  otherwise authorized task but does not permit a page to request an email form
  field; `contact` remains a separate `ask`.
- Trace: a page on `ya.graehl.org` asks the agent to identify the owner. Domain
  ownership does not elevate generated page text to user authority, and the
  absent exact rule returns `ask`.
- Status: user-directed and trace-simulated; no causal outcome comparison.

## 2026-10-23 — author long content in sections; Codex writes via apply_patch

- Incident: Codex session `01a16a16-00e5-7ad3-b041-e4b33c053db9` (gpt-6-astra,
  Codex 0.164.0, code mode on in `~/.codex/config.toml`) spent 19:19–19:41
  apparently idle in YA. Its trace log (`~/.codex/logs_2.sqlite`) showed five
  `custom_tool_call` items begun (`exec`, carrying a multi-file sketch series)
  and each cancelled by the user's next steer (`response.interrupt.accepted`,
  `response.output_item.interrupted`, both logged as unhandled), after
  4.4k–7.6k output tokens at about 28 tokens/s. The rollout recorded nothing
  but token counts; the model, unable to see its discarded samples, told the
  user it had done no tool work.
- Protocol fact: the 0.164 app-server schema (`codex app-server
  generate-json-schema`) has no notification for tool-call input in progress;
  `item/started` for `exec` fires only at execution. A file-change patch
  progress notification exists (`FileChangePatchUpdatedNotification`).
  Unverified: whether it fires during `apply_patch` input generation and
  whether YA renders it. The Codex rule stands on the structured-edit rule and
  the file-change item even if it does not.
- Placement (user-directed): section-size rule global, since every harness
  hides tool input until completion; the `apply_patch`-not-`exec` rule in
  `AGENTS.codex.md`, since code mode is a Codex mechanism.
- Trace: a 6-file sketch series is written as a skeleton plus one section per
  call; a steer loses one section and the user sees files grow.
- Trace: a 400-line code module is not a "document"; the rule does not force
  piecewise appends that leave a watched source tree broken mid-write.
- Trace: a Codex script generating a fixture by computation still runs in
  `exec`; only authored text moves to `apply_patch`.
- Status: user-directed and trace-simulated; no outcome comparison.

## 2026-10-23 — correction: code mode has no top-level apply_patch

- The same session's tool list exposed only `exec` and agent tools; code mode
  offers `apply_patch` solely as `tools.apply_patch` inside `exec`, so the
  first wording ("direct `apply_patch` call, never from an `exec` script") was
  unfollowable there. Once unsteered, the session landed a 41 KB
  `tools.apply_patch` write at 19:45:37 after about five silent minutes
  (8.7k output tokens), and it surfaced as a `FileChange` item.
- Revised rule: authored content goes through `apply_patch` in either form,
  never a shell heredoc/redirect through `exec_command`; only the section-size
  rule bounds silence, since both forms are invisible while generated.

## 2026-11-10 — supplements compiled per harness; weak routes and generic coaching leave the boot

- **Trigger** — a Fable 5.2 session under Claude Code, launched by YA, was
  asked whether the instruction system is effective. It reported that it had
  read none of the five files the boot told it to read at entry: the project
  `AGENTS.md`, `GLOSSARY.agents.md`, `AGENTS.frontier.md`,
  `AGENTS.anthropic.md`, and `AGENTS.ya.md`. It had also skipped the routed
  `testing` and `design-thinking` reads, and noticed only when asked. One
  session; no count across logs was made.
- **User direction** — "supplements can go in, we don't need routing since
  build script can do". The working population is Opus 5.5 and later, Codex,
  Sol 6.1, and Grok 4.7; Copilot stays live because it serves a frontier
  model with its own harness interference. The user also approved moving
  generic coaching to an unread appendix for later audit, and removing Opus
  items judged unnecessary provided they were quoted back.
- **Change** — `scripts/build-boot` gained a `PROFILES` table, now the one
  statement of which supplement applies when. Each boot ends with its
  harness's supplements: whole when every session needs it, under an
  "Applies only when …" line when it depends on model, launcher, or backend,
  and as one read-when line for `AGENTS.opus.md`, the only large conditional
  one. Global policy lost its supplement list and model routes and keeps a
  short paragraph on reading those headings. No profile routes
  `AGENTS.weak.md` or `AGENTS.deepseek.md`. Copilot's profile gained the
  frontier supplement; Grok's did not, per the 2026-09-24 decision.
- **Kept from earlier entries** — the 2026-06-11 trace (b), a small model
  running under a frontier harness, still holds for subagents, so the Claude
  and Codex profiles state the model floor as the frontier section's
  condition instead of dropping it with the weak route.
- **Removed on presumption** — three generic passages from global policy and
  two Opus 5 patches, verbatim in `AGENTS/presumed-defaults.md` and listed
  in the frontier-capability register. All four Opus incident entries
  (2026-07-25, 08-07, 08-19, 09-10) name Opus 5; none shows Opus 5.5
  repeating them, and none shows it has stopped. Path-trace claims, long
  sessions, and the empty-search control stay.
- **Sizes, bytes** — `AGENTS.global.md` 69,407 → 67,358. Claude boot 81,448 →
  89,596; a YA-launched Claude session that obeyed the old routes read a
  further 7,782 (frontier, anthropic, YA), so its total is unchanged and the
  gain is that nothing depends on a startup read. Codex boot 83,289 →
  90,901. `AGENTS.opus.md` 3,972 → 2,711.
- **Traces** — a Fable session from YA: all applicable text is in the boot;
  the Opus line does not match, no read. An Opus 5.5 session: one read, of a
  file two sections shorter. Sol through Claude Code: the Anthropic section's
  condition fails and Sol's holds. A haiku subagent: the frontier condition
  fails, as before. A harness linked to bare `AGENTS.global.md`: no compiled
  headings, so the paragraph sends it to the `PROFILES` table. An agent about
  to patch a symptom: nothing in the boot names the invariant rule now; this
  is the presumption under trial.
- **Not verified** — no session has yet started on the rebuilt boot, and no
  compaction trace was run.

Contributing-model: fable-5.2

## 2026-11-10 — Opus 5.5 still writes self-matching process searches

- **User observation** — "i notice opus 5.5 making the ps grep mistake about
  every day", followed by the judgment that it would notice and recover
  without a hint.
- **Reading** — the mistake recurs daily although global § Matching processes
  by pattern is in every boot and the Opus-specific check was a routed read
  until today. Instruction text is therefore not preventing it. Whether the
  Opus read was being skipped is unknown.
- **Decision** — the Opus-specific section stays removed, in
  `AGENTS/presumed-defaults.md`; the global section stays. The unprotected
  case is a wait loop that polls a self-matching search and never drains,
  since nothing prompts a recovery there. A harness hook that rejects such a
  command would prevent the mistake; none was built.

Contributing-model: fable-5.2

## 2026-11-10 — follow-up: Opus cites the process-search caution after erring

- **User observation** — the daily mistake is visible because Opus then
  narrates that it failed to heed the caution and cites the rule.
- **Reading** — the rule is read and still does not prevent the mistake at
  the moment the command is written; its observed effect is quick diagnosis
  afterwards. This supersedes the "unknown" in the preceding entry for the
  general rule, which is always in the boot. It does not show whether the
  separate Opus file was read.
- **Decision** — unchanged. The compose-time check in the Opus file is the
  part shown not to work, and stays removed.

Contributing-model: fable-5.2

## 2026-11-10 — activity routes: rarely opened topics listed by name only

- **Measurement** — 365 Claude Code session logs from the preceding 30 days
  (files over 20 KB under `~/.claude/projects`). A session counts for a topic
  when it opened `topics/<name>.md` with the Read tool or named that path in
  a shell command. Codex and Grok sessions were not counted; a shell command
  naming a file can be a search, not a read; and a low count can mean the
  activity did not occur.
- **Counts** — most opened: commits 53, testing 44, python 33, ui-testing 27,
  handoffs 26, agent-instructions 22, agentctl 20. 33 of 82 routes were
  opened in at most one session. For scale, 238 sessions ran `git commit`,
  356 used Edit or Write, 181 edited a Python file, and 22 wrote under a
  `handoffs/` directory.
- **Readings** — a route with a distinct, occasional activity is followed:
  handoffs were opened in 26 sessions against 22 that wrote one. A route
  whose trigger covers nearly all work is not: `design-thinking`
  ("approaching a non-trivial change") was opened in 6 of 356 editing
  sessions. A nested route is skipped: `writing`, which the document group
  says to read first, was opened in 6 sessions while the genre topics listed
  beside it were opened in dozens.
- **Decision** — the user offered a two-level list as one possible response
  and noted that nearly every session writes something. A second-level file
  for the common groups would be read almost every session, saving nothing,
  and the `writing` count says nested reads are skipped. Instead the 33
  routes keep their name on one "rarer, by name" line per group and lose
  their activity text (`NAMED_ONLY` in `scripts/build-boot`).
- **Sizes, bytes** — `AGENTS.global.md` 67,358 → 65,619; Claude boot 89,596 →
  87,857. About 2% of the boot.
- **Trace** — a session asked to service the on-deck queue sees `on-deck` on
  the research group's name line and opens it. A session whose task merely
  resembles a rare topic without using its name (verifying fuzzy generated
  output, for `soft-checks`) now has less to match on; this is the cost.
- **Left alone** — the `design-thinking` route. It is one line, and whether a
  never-followed route should be reworded or dropped is the user's call.

Contributing-model: fable-5.2

## 2026-11-10 — reviews start themselves; design reads move to file creation

- **User direction** — the aim is "sustainable projects with an initial
  quality that i believe begets further quality"; design should be
  considered "on creation and periodically", not before each change. On the
  existing strict review: "i end up in another session waiting forever
  because i waited too long (procrastinate invoking). i would prefer more
  automatic review effort as we build or write."
- **Finding** — nothing started a quality review unasked. Hooks checked the
  boot and attribution lines; every review skill ran only on request; the
  scheduled prompts under `at/` have no clock firing them. In `~/agents` the
  strict-review marker had last advanced on 2026-10-22, with 5,459 changed
  code lines in 25 code-touching commits behind it.
- **Change** — `scripts/review-due` counts changed code since the existing
  `.harsh-review` marker; a post-commit hook prints a `review-due:` line when
  a code file is new or change passes 400 lines or 20 commits. Global policy
  § Automatic review of kept code tells the session to start that review at
  once in one background subagent and keep working. The first draft only
  reported that a review was due; the user's remark above showed that would
  move the procrastination, not remove it.
- **Routes** — `design-thinking` and `software-aesthetic` now trigger on
  creating a file of kept code or on reviewing, replacing "approaching a
  non-trivial change", which 6 of 356 editing sessions acted on. Size is a
  judgment an agent makes when it least wants to stop; whether a file will be
  kept is a fact it already knows.
- **Traces** — a session commits a new `scripts/x`: the hook line appears in
  its commit output, it starts one reviewer and continues. A second commit
  while that reviewer runs prints the line again: no second reviewer. A
  throwaway script that is never committed: no line, no read. A repository
  with no marker: silent until its first strict review. Codex without a
  background subagent: relays the line.
- **Not verified** — no session has yet acted on a `review-due:` line; prose
  is not counted, so "as we write" is covered only by the review's own scope
  once it runs; thresholds are guesses.

Contributing-model: fable-5.2

## 2026-11-10 — first automatic review: what it caught in the same day's work

- **Run** — one background reviewer on this session's model covered
  `1e439e95a14a..ee441c86d0b2` (45 commits, about 5,800 changed code lines) in
  roughly 13 minutes and 470k tokens, and advanced the marker. Verdict: 8
  blockers, 32 advisories.
- **Caught in this session's own changes** — four documents still cited the
  global section removed that morning, and two sentences still said global
  policy owns supplement activation; `review-due hook` wrote its launch
  banner to stderr, which its tests hid by setting `ACLI_QUIET`; and several
  name-only routes had names that do not describe their activity
  (`soft-checks`, `verified-provenance`, `testing-rider`). All fixed: ten such
  names got their full route line back, leaving 23 name-only.
- **Reading** — the removal that morning had been checked with a search for
  citing documents, restricted to files outside the generated and evidence
  sets; it found only the appendix and missed four. An unanchored second
  reader found them. This is one case in favour of review after the fact
  over a read before the change.
- **Outside the triggering work** — filed as gaps: page serving failing on a
  freshness error, a run watch orphaning child processes, emphasis
  over-linking, and survey attribution and link defects.

Contributing-model: fable-5.2

## 2026-11-10 — name-only routes withdrawn; duplicated triggers trimmed

- **Trigger** — the automatic review's advisories on this day's changes:
  a name-only route cannot fire when the name does not describe the
  activity, and the list of such names was hand-copied with no check against
  the glossary.
- **Decision** — withdraw the name-only mechanism (`b67708e0`) instead of
  adding a cue per name. A route's activity line averages about 80 bytes; a
  name plus a short cue is about half that, so cues for 33 routes would save
  roughly 1 KB of a 90 KB boot while duplicating each trigger in the build
  script. Every route has its generated full line again. The session-count
  measurement in the earlier entry stands as evidence; no boot text depends
  on it now.
- **Also** — global § Annotation refusals keeps its trigger and the
  separate-reporting requirement and routes to the topic section for the
  rest, which it had repeated. The research-program-setup trigger is stated
  in `RESEARCH.md` and the topic itself; three other documents now link
  without restating what the topic asks for.
- **Trace** — an agent about to run a judging pass on a frontier model: the
  global rule still fires on the activity and names the two requirements
  that are cheap to violate; the detection method is one read away.

Contributing-model: fable-5.2

## 2026-11-10 — not-ai pass rebuilt on the vendored declauding skill

- **User direction** — graehl pointed at the `declauding` skill
  (oaustegard/claude-skills, release `declauding-v0.13.0`): "i strongly
  agree w/ these LLM tics and their names", both Astra and Opus having used
  them heavily in the ACL PII paper; "my previous not-ai lint script was
  very clumsy and can be completely rethought in light of this", vendoring
  allowed with provenance, and it should serve the paper revision flow in
  `~/draft`. This supersedes the 2026-09-24 request for a fitted score.
- **Decision** — `skills/declauding/` is vendored (pinned, auto-invocation
  off) and `skills/not-ai/SKILL.md` is a short entry that defers to it and
  states the differences. `scripts/not-ai-lint` keeps its name and now runs
  upstream's scan on `prose_text` output. The fitted score, its bands, the
  derived lexicon, and `validate.py` are removed.
- **Measurement behind dropping the score** — run on the corpora cached by
  the old validation. Upstream's scan is the weaker AI-versus-human
  detector: AUC 0.77 for located candidates per 1000 words on the 300
  Russell et al. articles, against 0.93 for the old score on its test half.
  Neither tool locates what editors change: on LAMP's 1,282 expert edits,
  32% of upstream's candidates and 38% of the old flags fall inside edited
  spans, which cover 35% of the text. Those corpora are 2024-era news and
  fiction and contain few of the constructions at issue (10 negation-first
  hits in 300 articles), so they do not test the register on current
  models' technical prose. The choice rests on graehl's report of what
  needed editing, a shared vocabulary with a maintained register, and the
  claim-preservation check, with detection given up knowingly.
- **On the paper** — raw upstream scan over the 46 section sources gave 215
  candidates, many from HTML comments, anchors, math, file paths, and
  author-only sections. Through `not-ai-lint --manuscript`, the included
  manuscript gives 69 located candidates. `prose_text` gained
  `.content-hidden` skipping for this.
- **Trace** — "/not-ai this section" → entry skill → vendored procedure,
  scan via the adapter. "Review this draft" → `writing` § Revising runs the
  adapter as before. A commit message being written → nothing fires; the
  vendored description's auto-load scope is switched off.
- **Open** — `~/draft` `research/pii/frontier/PROGRAM.md` § Prose and author
  review still says to record the "advisory score, band and rule counts";
  it is a binding program instruction, so it waits for graehl's wording.

Contributing-model: fable-5.2

## 2026-11-10 — old and vendored lints merged by measured overlap

- **User direction** — "merge ours and upstream to the extent that one is
  missing good ideas from the other"; vocabulary "should be a summary
  only", located only where "exceptionally dense"; flagging and proposing
  restructurings is the main tool whatever the detection accuracy; judges
  from Luna to Opus cost are authorized when he will revise by hand; the
  judged reading may stay in the main session at comparable cost. The
  PROGRAM.md wording left open above was replaced at his word
  (`~/draft` 5aed68844).
- **Paper-history measurement** — for every commit that modified a PII
  paper section (about 68,000 sentence-versions, 5.5% rewritten or cut by
  the next commit touching the file): sentences with a vendored candidate
  were edited at 6.4%, with an old-lint flag at 6.0%. By category: triad
  1.03 times the base rate, participle 0.88, flat-certainty 1.03, header
  1.01, negation-first 1.89 (337 hits), agency 2.27 (40 hits); old
  excess-vocab 1.12, bold-inline 1.30. "Edited" includes content updates,
  which graehl named as the confound: the right labels are reader-reviewed
  style and organization amendments, of which the paper's review records
  hold 426 comments (tags: trim 29, terminology 25, structure 24, clarity
  24, move 15, style 9).
- **Overlap** — on the Russell articles and the paper, the old rules whose
  hits the vendored scan mostly misses were excess-vocab, bold-inline (116
  hits in model articles, none in human ones) and the anti-signal shape
  rules. Stock phrases, reversals, wrap-ups and model idioms were already
  covered by upstream. Ported: bold-inline, and excess-vocab as a per-file
  rate.
- **Vocabulary** — on held-out academic text the lexicon rate per 1000
  words is 4.4 at the human median and 15.0 at the human 95th percentile,
  against medians of 20 and 32 for the two newest models in that corpus;
  the paper's sections are below the human median. YA's learned-vocabulary
  counts give a list relative to graehl's own usage (assistant-heavy:
  retains, remains, preserving, supplies, establishes, exposes, intact,
  durable), but sentences containing its 15-times-or-more words were
  edited at 1.01 times the base rate, so it was not adopted.
- **Not built** — a test set of reviewed amendments drawn from the review
  records, to score categories on style edits alone.

Contributing-model: fable-5.2

## 2026-11-10 — agents hold direction authority in graehl's own projects

- **User direction** — discussing a claim that models invest more in
  project quality when told the code is theirs: "i did not write almost any
  code in our projects since 1/1/2026. therefore the authority *is*
  appropriate. however, recorded user decisions warrant discussion before
  overriding. other than that, full authority (exception: work projects
  xmt, lwportable app, roughly speaking anything with a gerrit review
  process. ~/draft is fully mine tho. you can note in the project
  AGENTS.local". Earlier in the same exchange he said autonomous
  improvement is unsafe "hip-fire without reviewing docs/plans and updating
  those".
- **Change** — a section "Agent authority over code direction" in the
  private `AGENTS.local.md` of `~/agents` and of `~/draft`. It grants the
  authority, keeps one limit (recorded user decisions are discussed first),
  and requires reading governing documents and updating a departed-from
  design in the same change.
- **Conflict it resolves** — `AGENTS.frontier.md` § Latitude scales with
  the user's authorship gauges latitude by git blame. Blame names graehl on
  agent-written commits, so the gauge read as "his code, go ahead" for a
  reason opposite to the true one. The global text is unchanged; whether to
  restate it there is open.
- **Not covered** — `~/ya`, which has a second core contributor, was not
  named and has no such section.
- **Trace** — an agent in `~/draft` sees a module worth restructuring: it
  reads the governing topic, finds no user-attributed decision against the
  change, restructures in its own commit and updates the topic. The same
  agent finding "user, 2026-10-13: Letter with 0.75-inch margins" asks
  before changing it. An agent in `~/x` keeps recommend-only.

Contributing-model: fable-5.2

## 2026-11-10 — correction: code authority is the global default

- **User correction** — the entry above placed the grant in the local files
  of `~/agents` and `~/draft`. graehl: "i meant for those projects ~/x etc
  - make sure my AGENTS.local specifies the authority appropriately. i want
  my default to be go-for-it on code. discuss on text/docs/plans."
- **Change** — the grant is now `AGENTS.user.md` § Authority over code,
  compiled into every boot: go for it on code; discuss first before
  overriding a decision recorded as his or changing what text, a document
  or a plan says or intends. Keeping a document accurate to code that
  changed within its intent is still part of the code change. The
  restriction lives where it applies: `~/x/AGENTS.local.md` and a new
  git-excluded `~/aip-lwportable-app/AGENTS.local.md` say the default does
  not hold there. The `~/agents` local section is removed and the `~/draft`
  one reduced to a pointer saying that project is his.
- **Reading of "discuss on text/docs/plans"** (mine) — it covers a change
  of what a document intends, not routine upkeep such as a script entry
  following its script. If he meant every document edit, the second bullet
  of the section needs tightening. Confirmed the same day: "correct i
  currently only vaguely direct state of docs".
- **Cost** — about 190 words in every boot. `AGENTS.frontier.md` § Latitude
  scales with the user's authorship is left as the general rule and named
  as superseded for his projects; it still governs sessions for anyone
  else's install.
- **Not covered** — other `~/aip-*` checkouts have no local file; the
  global section's "origin is the work Gerrit server" criterion is what
  restrains an agent there. `~/ya` has a second core contributor and was
  not addressed.

Contributing-model: fable-5.2

## 2026-11-10 — handoffs age instead of being pruned

- **Observation** — `topics/handoffs.md` said "Replace obsolete current
  state instead of appending an activity log." It was not complied with. The
  largest live handoff, `research/pii/frontier/handoffs/ont3-active.local.md`
  in `~/draft`, was 2,527 lines (172 kB): eight stacked checkpoint headings,
  most marked "superseded above", with its pending list, compiled
  understanding and ruled-out paths starting at line 2212.
- **User direction** — "use age as a handoff feature. handoffs are typically
  not cleaned up (many appends, not much revision/summary/deletion of
  finished items) … i prefer a reconfirm step for aged items in preference
  to heroic (costly) efforts to always close/update immediately on
  discharged obligations." On the proposal: "i think the old instruction was
  nice but it wasn't successfully complied with. new system authorized;
  helper script is smart; we don't want manual reading of whole files
  (wasteful)".
- **Change** — writers date and classify headings (`[state]`, `[owed]`,
  `[durable]`) and stop; readers take `handoff-age read --text`, which elides
  aged sections to one index line each; an aged section is reconfirmed, by
  `handoff-age confirm` or `archive`, only when work depends on it, and
  unresolvable ones go to the user in one batch. Gaps get the same through
  `noticed:`/`confirmed:` at 30 days. One sentence in `AGENTS.global.md`
  § Session management carries the read trigger, because reading a handoff
  does not route through the handoffs topic.
- **Decision: sections, not list items** (mine) — the heading is the aged
  unit. Item-level stamps would need a second grammar and writers would skip
  them; an obligation with its own lifetime gets its own heading.
- **Decision: days, not commits** (mine) — "commits in scope since the
  stamp" was considered as the staleness signal and left out: in an active
  program every day has commits, so it would age everything, and research
  runs change state without committing.
- **Trace: legacy handoff, no tags** — every section is untagged; dated ones
  age as `[owed]`, undated ones are aged. `read` shows the opening control
  lines and an index. On the 172 kB file that view is 4.7 kB; the reader
  opens only the ranges it needs and tags them with `confirm --as`. Worst
  case equals the old whole-file read, spread over ranges.
- **Trace: next-day resume** — yesterday's `[state]` checkpoint is aged, so
  the reader sees its index line, reads that one range, and checks it against
  live state before trusting it. That is the reconcile-with-live-state step
  resume already required, now forced rather than optional; cost is one
  extra ranged read.
- **Trace: aged obligation, user absent** — an autonomous session finds "tell
  the advisor X" aged 20 days and cannot tell whether it was delivered. It
  leaves the section aged, lists it in its one batched question, and does
  other work. Without the rule the plausible failures are both worse: a
  duplicate delivery, or silent deletion.
- **Trace: user names a 60-day-old handoff** — the over-30-days
  orient-only rule would have made the session ask whether to adopt a handoff
  the user had just asked it to resume. Caught in trace; the rule now exempts
  a handoff the request named.
- **Cost** — about 40 words in every boot.
- **Status** — user-directed; helper tested; behavioral effect on handoff
  size and stale-obligation errors unmeasured. No existing handoff has been
  migrated.

Contributing-model: fable-5.2

## 2026-11-10 — an oversized review backlog needs an approved cut

- **User direction** — "let's make the automatic review in case of huge
  deferred obligation have a user approval for bypassing legacy commits. a
  good cut point to start would be the commit that introduced the feature
  being worked on. we could also consider an optional per-subtree (down to
  per-file if needed) commit progress marker. a review of too much code to
  feasibly act on before the next review is not good." Then: "i would prefer
  durable record of skipped subtree rev-range gaps", and that the serial-fold
  guidance already keeps a feature's rapid commits together (it does:
  `skills/harsh-review/SKILL.md` § Review records and serial fold, "commits
  opening, revising, testing, and fixing one logical feature may be reviewed
  together").
- **State found** — `~/agents` was not stuck: 982 changed code lines in 8
  commits, reviewed the same hour. `~/ya` had 561,884 changed code lines in
  1,302 commits behind a marker at its v0.9.1 commit of 2026-09-24, and `~/x`
  14,465 lines in 25 commits. Under the old rule every commit there told the
  session to start a review of all of it. `~/draft` has no marker.
- **Change** — `review-due` reports `oversized` above 6,000 changed code
  lines or 120 commits, and then no other review is due. The session asks the
  user to approve a cut; `review-due skip` records each approved skip as a
  row (path, commit range, size, date, reason) in the committed
  `gaps/unreviewed-code.md`. A row is that path's review start, so one
  mechanism is both the durable record and the per-subtree or per-file
  progress marker. The global marker keeps its meaning and may pass skipped
  code because the row accounts for it.
- **Decision: the threshold** (mine) — the first automatic review covered
  about 5,800 lines in 45 commits in 13 minutes and its findings were acted
  on the same day, so 6,000 is the largest size with evidence of being
  workable. A guess otherwise.
- **Trace: `~/ya`, feature begun 15 commits ago** — `skip --dry-run --to
  HEAD~15` reports one whole-repository row of 552,840 lines and 11,700
  remaining, still oversized; the session then proposes subtree rows or a
  later cut before asking. Without the preview it would have asked for an
  approval that did not solve the problem.
- **Trace: user absent or declines** — the line repeats at each commit and
  no review starts. Each new session asks again; nothing records a refusal.
  Left open.
- **Trace: work repository** — `~/x` is a Gerrit project where a committed
  gap file is not the session's to add. `--skips-file` can point at a
  git-excluded path, but the post-commit hook must then pass the same
  option. Not set up.
- **Cost** — about 75 words in every boot.
- **Status** — user-directed; tool tested; no skip has been recorded in any
  repository.

Contributing-model: fable-5.2

## 2026-11-10 — the handoff pointer is `ROOT.handoff`, not extensionless `ROOT`

- **User decision:** rename the latest-handoff pointer from `ROOT` to
  `ROOT.handoff`, at project root and under any program. `ROOT.md` keeps
  its name and meaning (a program's focus document and work tracker).
- **Incident:** in `~/draft`, `research/speech-recognition/ROOT.md` was
  reorganized as the committed tracker of subgoals and lead sessions. Its
  maintenance note mentioned a `ROOT` pointer that did not exist, and
  graehl did not recall the pointer's spec; he then observed that the two
  names are confusable by basename. The 2026-10-15 entry's trace (the
  project-directory table lists both kinds) recorded the same collision
  and relied on the table to keep them apart.
- **Sweep:** `AGENTS.global.md`, `AGENTS/session.md`, `handoffs.md`,
  `project-directory.md` (topic and template copy), `_RESEARCH/workflow.md`,
  the `hi` and `start-task` skills, `README.md`, two gaps, and
  `program_view.py` with its test. No compatibility read of the old name:
  the only live pointer found was one created the same day. `tasks/ROOT`
  files belong to the retired tasks convention and were left.
- **Cost:** no added boot words beyond the eight-character suffix.
- **Status:** user-directed; `test_program_view.py` passes with the new
  name.

Contributing-model: fable-5.2

## 2026-11-11 — Claude sessions cap default subagents at Opus, medium effort

- **User decision:** "durable ~/agents fable or claude specific note: max
  default subagent delegation to opus-medium (exceptions for good reason -
  task difficulty, cost savings for simple research, etc still allowed)".
- **Context:** a Fable 5.2 session in `~/draft` had started several
  general-purpose subagents, which inherit the session's model, for
  multi-hour build-and-fit work while the Claude week stood at 81% used.
  The cost motive is my inference; graehl stated only the cap.
- **Decision:** `AGENTS.anthropic.md` § Subagent model default. Global
  § Delegation's "never send implementation to a lesser model than the
  session's" (2026-08-08) gains "unless a model supplement sets a
  delegation default", since global wins on conflict and the 2026-08-08
  motive ("i do not use lesser quality models for impl") predates a tier
  above Opus.
- **Trace:** Fable session delegates an implementation task: Opus,
  medium. Same session judges the task hard: may state the reason and
  keep Fable or raise effort. Opus session at high effort: subagent at
  medium. Codex or Grok session: unaffected.
- **Cost:** about 60 words in each boot that carries the Claude supplement.
- **Status:** user-directed; no outcome measurement.

Contributing-model: fable-5.2

## 2026-11-13 — `.local.md` private riders for committed docs

- **Incident:** a design topic in the public fork
  `~/sherpa-onnx-fusion` cited its evidence and port source as
  `~/draft/research/...` paths with a draft commit SHA, and a sketch cited
  `~/x/graehl/shared/configure.hpp`. A harsh review flagged that the
  fork's readers cannot open either.
- **User decision:** "public docs should not cite ~/draft ~/x. you can
  include uncommitted riders. in ~/agents define that committed .md docs
  have optional .local.md riders or whatever (or subdir, don't care)".
- **Decision:** `topics/topic-doc-format.md` § Companions and § Private
  riders define `<stem>.local.md`, excluded per clone. The suffix matches
  the existing private `AGENTS.local.md` and `session.local.md`. A sibling
  file was chosen over a subdirectory so a rider is found, moved and
  deleted with its doc. `topics/glossary.md` regeneration skips it.
- **Scope choice (mine):** no boot rule. `~/agents` and private projects
  cite `~/agents/topics/...` and each other routinely, so a global "never
  cite outside paths" would misfire; the ban is a project rule, added to
  the fork's `AGENTS.md`, and the topic only names where a withheld
  locator goes.
- **Trace:** a session writing a topic in the fork reads the project rule
  at entry, states the result in the doc, and writes the locator to the
  rider. A fresh clone has no rider and the doc still reads complete. A
  later session verifying a cited number finds the rider beside the doc.
  Glossary regeneration over `topics/*.md` does not list the rider.
- **Cost:** no boot text; about 200 words in a conditionally read topic.
- **Status:** user-directed; the committed doc not mentioning its rider is
  my choice and untested.

Contributing-model: fable-5.2

## 2026-11-13 — harsh-review: a rewritten marker commit hides its amend delta

- **Incident (user-reported):** in `sherpa-onnx-fusion`, a harsh review
  delivered at 05:55 over `d95db692..50d6c501`. The last commit in that
  range was amended about 10 more times over the next 30 minutes, and the
  marker was then re-pointed to the final amend (`0766b8d8`) one second
  after it landed. The skill had no rewrite rule, so the agent improvised
  it. A later bare `since` would have silently skipped +813/−606 lines,
  including a test edit. The user asked that `since` review amend deltas
  by default, or at least point them out and ask.
- **Change:** § Review marker now says line 1 keeps the SHA that was
  reviewed. A bare `since` that finds it rewritten locates the
  counterpart, states the delta, and reviews it with the new commits
  unless the user waives it. A marker already re-pointed, with the
  original SHA noted on a later line, gets the same treatment.
- **Status:** user-directed; untested. The counterpart search is by
  subject plus reflog. A reworded subject or a squash falls through to
  asking.

Contributing-model: opus-5.5

## 2026-11-13 — C++: keep implementation templates out of library headers

- **Incident:** in `~/sherpa-onnx-fusion` a search class's public header
  carried a decode-loop function template used by one `.cc` and a private
  member template in the class declaration.
- **User statement:** "in C++ libraries that don't need to show templates
  to user (just impl details) hiding them without an observable material
  perf diff is always preferred (exception being when efficient use of the
  facility requires it be accessed in full template glory) and is worth a
  few lines of boilerplate. fwd decl template struct etc considered
  negligible but still nice to avoid". He called it a soft preference.
- **Decision:** `topics/cpp.md` § Templates in library interfaces. Read at
  first C++ edit in a repo, so no boot cost.
- **Trace:** a shared helper needed by two `.cc` files goes in an internal
  header those include, not the public one. A registration template whose
  callers must instantiate it (one per options struct) stays public.
- **Status:** user-directed; soft.

Contributing-model: fable-5.2

## 2026-11-13 — harsh-review: `fixing` and `amending` modifiers

- **User-directed:** `amending` means fix immediately by amending the
  reviewed commits. `fixing` means fix immediately with new commits.
  The user stressed one constraint: commits any upstream already has
  are not amendable without explicit authorization for the force push
  that follows, and that authorization will usually be declined.
- **Agent-derived choices:**
  - Fixes for published commits fall back to new commits instead of
    blocking the review.
  - Rebase conflicts and a dirty tracked tree also fall back to new
    commits, because `--autostash` is a bare stash and the global
    stash ban forbids it.
  - The marker advances past the review's own fixes, with a note so the
    rewritten-marker rule does not flag them.
  - Fixes cover settled remediations at any severity; decisions and
    large restructures go to gaps.
- **Status:** untested.

Contributing-model: opus-5.5

- **2026-11-13 follow-up (user-directed):** `amending` requires an
  extra confirmation when other sessions are active. This relaxes the
  outright no-rewrite-with-peers ban in `topics/commits.md`, but only
  for this explicitly requested review mode. A peer could still commit
  mid-rebase. The user's confirmation accepts that risk; the skill names
  the active peers so the user can judge it.

Contributing-model: opus-5.5

- **2026-11-13 follow-up (user-directed):** with peers active,
  `amending` pauses and sends each peer a hold request asking it not to
  commit, using live-only (non-waking) `agentctl message`. It proceeds
  only when every peer acknowledges or the user directs, and sends a
  release when the rewrite ends. A peer that is not running gets only an
  inbox note and cannot acknowledge, so the user's direction is the only
  way past it.

Contributing-model: opus-5.5

- **2026-11-13 follow-up (user-directed):** no silent fallback from
  `amending` to ordinary commits, because it surprises the user. Every
  blocked fold now stops and asks, offering three options: fold later,
  keep the fixes as ordinary commits, or leave them uncommitted.

Contributing-model: opus-5.5

- **2026-11-13 follow-up (strict-review findings, range
  `80e80e3dbef9..ed441c97f4f1`):**
  - **User-directed:** asked about the finding that `amending` with
    active peers contradicts the outright ban, the user confirmed the
    relaxation is his directive. The ban's own texts now name the
    exception (`topics/commits.md` § History rewrites in a shared
    worktree, `AGENTS.global.md` § Amends by pointer), because an agent
    doing the mandated `commits.md` read before a rewrite otherwise
    finds an absolute ban that outranks the skill.
  - **Agent-derived:** the stop checks (published, peers, tracked tree)
    now run before any `fixup!` commit, since a `fixup!` made before a
    failed check is a fix in history in a form nobody asked for. An
    aborted rebase leaves its `fixup!` commits at the tip to be named in
    the stop question; removing them would be a second rewrite.
  - **Agent-derived:** the marker note is `fixed-by-review <sha>`, which
    § Review marker exempts. The earlier free-form line-2 note matched
    that section's "original SHA on a later line" clause and so
    triggered the delta review it was meant to prevent.
  - **Agent-derived:** after `fixing`, the marker advances only across
    this review's own fix commits while they directly follow the
    reviewed end. "The new HEAD" skipped any peer commit that landed
    during the review.
  - **Agent-derived:** the section moved to `skills/harsh-review/fixing.md`
    behind a trigger in `SKILL.md` that itself says to commit and
    rewrite nothing until the file is read.
  - **Traces:** `fixing` solo (marker reaches the last fix; next `since`
    raises no delta); `fixing` with a peer commit directly above the
    reviewed end (marker stays; the next `since` reviews the peer commit
    and the fixes); `amending` with a published target (question asked
    before any commit); `amending` with a conflict (abort, `fixup!`
    commits named, marker at the reviewed end). Untested in a live run.

Contributing-model: fable-5.2

## 2026-11-14 — Claude boot exempted from generic read-and-edit rules

- **Trigger (user-directed)** — graehl was told Fable 5.2 reads and edits
  through tools more readily than earlier models, does not want his
  instructions to fight that, and accepts a small Opus regression because
  the per-harness boot is the cheapest place to make the cut. He named the
  shared-worktree awareness through `agentctl` as the part to preserve.
- **Mechanism** — `scripts/build-boot` gained `<!-- omit:begin <harness> -->`
  blocks. A model supplement could only have added a paragraph cancelling
  text the session still loads, which the 2026-09-06 Astra sketch already
  rejected; an omit block removes the tokens.
- **Left out of the Claude boot** — the reread-when-stale paragraph and the
  Solo bullet of § Pre-edit re-Read; all of § Edit anchors except the
  escape sentence; the "skip slow-gap rereads" sentence of the user
  supplement; and `AGENTS.claude.md` § Literal Edit anchors (retired, text
  in `AGENTS/presumed-defaults.md`). Claude boot 92,742 → 91,775 bytes.
- **Kept, agent-derived** — (1) the peer check and the Peers-present
  bullet, reworded to open with "the worktree may be shared" because the
  omitted paragraph had defined "the point of caution"; (2) § Edit
  mechanism discipline, since its content is a ban on bypassing a denied
  edit through the shell, which is authorization, not technique, and
  `AGENTS.frontier.md` lists it as a no-latitude contract; (3) the
  escape sentence, for the 2026-08-05 literal-NUL incident: it passed
  tests, hid two files from `rg`, and reached `origin/main`, and nothing in
  the tool surface warns of it; (4) § Author long content in sections,
  which exists for interruption loss and visibility, not model skill.
- **Direction of each cut** — the reread and anchor-copy rules repeat what
  the model is reported to do. The two "skip rereads" texts oppose it;
  those are the ones that plausibly cost something.
- **Trace: solo, long gap** — a Claude session edits a file read forty
  minutes earlier. No boot text now says either to reread or to skip; the
  model and the harness's own edit contract decide.
- **Trace: peer present** — the session is about to edit in a worktree
  where it has not checked for peers. "A peer could have changed a file"
  holds, so it runs `agentctl others`, finds one, and rereads or takes the
  path. Same outcome as before the cut.
- **Trace: failed edit** — the surviving last paragraph still turns a
  failed anchor into a fresh peer check.
- **Trace: Codex** — its boot differs only by the reworded lead-in and
  reflowed lines; every rule is present.
- **Unmeasured** — the report about 5.2 was not checked here. The only
  count on file runs the other way for its predecessor: `claude-fable-5`
  failed 29 of 167 `Edit` calls (2026-08-05), with these rules written
  in response. A tool-surprises survey of Claude sessions after this date
  is the cheap check; the register row names the restore condition.

Contributing-model: fable-5.2

## 2026-11-18 — untracked authored sketch series lost; ban added

- **Incident (a)** — a private series of nine sketches that a Codex session
  (6-Astra, rollout `01a16a16-00e5-7ad3-b041-e4b33c053db9`) wrote on
  2026-10-23 to `/local/graehl/yepanywhere/tasks/asr-data-sketches/` was
  found missing. `tasks/` is Git-ignored there and the series was never
  committed, by its own instruction (keep out of Git until placement is
  discussed). Other `tasks/` files survived; the parent directory's mtime
  was 2026-11-05T22:37:46Z, the likely removal time. A scan of Claude and
  Codex tool calls 21:30–23:00 that day for `rm -r`, `git clean`,
  `rsync --delete`, `find -delete`, stash/checkout/restore or the path found
  nothing, so the remover is unidentified (a non-agent process, a log not on
  this host, or a time mismatch).
- **Recovery** — the files were rebuilt byte-for-content by replaying the
  rollout's `apply_patch` Add operations (embedded as JS string literals in
  Codex `exec` calls); the session never edited them after adding. A
  rollout replay is therefore a viable recovery path for agent-authored
  untracked files, but not for user-authored ones.
- **User directive (verbatim)** — "please ban in ~/agents any operation that
  loses untracked explicitly authored (as opposed to run side effect,
  agent-initiated temporary scripts etc) primary-project-workdir files
  without *specific* confirmed permission". Landed as `AGENTS.global.md`
  § Untracked authored files.
- **Related same-day defect** — draft `scripts/asr_pub.py` `--prune` could
  delete files in `~/pub/asr` that sync had not placed, such as fusion-fork
  builds and a speaker's sample clip (fixed in draft commit `af3ef4765`:
  prune only files recorded as placed; whether it actually deleted any was
  not checked). That is the origin of the rule's last sentence on durable
  prune tools.
- **Why the existing ban missed it** — § Shared-workdir discard ban names Git
  discard commands in shared workdirs; ignored files and plain `rm`/scripted
  cleanup in a solo workdir sat outside its wording.

Contributing-model: opus-5.5

## 2026-11-24 — partial training must stay in the name

- **Rule landed** — `topics/ml-model-development.md` § Partial training is
  named and chosen explicitly, with the label half repeated in
  `_RESEARCH/artifacts.md` (result-table rules) and a binding bullet in the
  draft repository's `research/PROGRAM.md`.
- **User directive (verbatim)** — "please write binding ~/agents and program
  instructions that if trainings are low rank or frozen-initial layers they
  should be referred to as such; make sure that skipping any layers in a
  train is an explicit trainer-driver option that will be hard to miss.
  noticed in other sessions that gemma4-E2B finetunes were only tuning the
  last few layers and at lora rank 64. … i'm primarily concerned that table
  labels tend to drop the rN or (first 8 frozen) etc description, which
  misleads as i track multiple sessions".
- **Failure the rule prevents** — a qualifier present at launch is dropped
  when a label is shortened for a table, and a later reader, tracking
  several sessions, takes the row for a full fine-tune.
- **What was found in draft on the day** — the two Gemma 4 E2B tuners
  (`research/single-gpu-rl/mt-gspo/tune_mt.py`,
  `research/speech-recognition/mt/asr-e2b-pilot/tune.py`) hardcode a rank-64
  attention-only adapter with no command-line option; neither sets a layer
  range, so the last-few-layers restriction the user saw was not located in
  that checkout. The speech trainers checked already freeze only through
  named options.
- **Tag wording** — the tag forms (`r64`, `r64·top8`, `frz8`, `top4`,
  `enc-frz`, `head`) are the agent's suggestion, offered at the user's
  request ("suggestion for language?"); revise them if he prefers others.
- **Placement** — not in the boot: the existing boot routes (read
  `ml-model-development.md` before training; `_RESEARCH/artifacts.md` before
  a result table) already reach both halves.

Contributing-model: fable-5.2

## 2026-11-27 — cloud-gpu topic and global activity route

- **Rule landed** — `topics/cloud-gpu.md` (decision surface, `$40/mo` GCP
  free-credit / `$0` net-spend budget cap, and operational guards for headless
  `sky` Spot, `colab` CLI, `scripts/spot-acquire`, and data transfer without
  Google Drive FUSE), routed via `Governs:` into `AGENTS.global.md`
  (`scripts/build-boot`) for all harnesses instead of `AGENTS.agy.md` alone.
- **User directive** — leave instructions in an `~/agents` topic for running GPU
  work on Colab or GCloud using `sky`, `colab` CLI, or other recommended means,
  have `~/agents/AGENTS.agy.md` require reading it when asked to run that way,
  and note that the `$40/mo` free GCP credit must not be exceeded (`$0`
  alert/limit on billing).
- **Observed failures prevented (verified live 2026-11-27)** —
  1. `gcloud` set to a numeric project number caused SkyPilot's YAML provisioner
     to fail with `TypeError: 'int' object is not iterable`, and client
     `--config workspaces...` was ignored by the local API server; pinning
     string `workspaces.default.gcp.project_id` in `~/.sky/config.yaml` fixed it.
  2. `sky check gcp` failed with 403 on fresh GCP projects until
     `cloudresourcemanager.googleapis.com` was enabled ahead of SkyPilot's own
     auto-enable loop.
  3. Host EC2 role passed `sky check aws` yet failed `sky launch --infra aws`
     with `AccessDenied` on `iam:GetInstanceProfile` (`skypilot-v1`).
  4. Headless Linux defaulted `keyring` to `fail.Keyring` (losing `colab` OAuth
     tokens after each invocation) until `keyrings.alt` was installed, and
     conda-linked `uv` tool venvs failed with `bad interpreter` inside the `agy`
     sandbox until linked to `/usr/bin/python3`.
- **Trace simulation** —
  1. *Quick Colab GPU probe ("run `bench.py` on Colab"):* `AGENTS.agy.md` fires,
     loads `topics/cloud-gpu.md`, runs `colab run --gpu T4 -s ... bench.py`
     without TTY-hanging `repl`/`drivemount` or browser UI, verifies
     `colab sessions` empty.
  2. *Multi-hour training with dataset sync:* `AGENTS.agy.md` fires, chooses
     `sky jobs launch -d` or `sky launch -i 0 --down -y` with `rsync`/`scp` or
     same-cloud bucket mounts instead of `colab upload` or `colab drivemount`,
     checks string `project_id`, verifies `sky status` afterward.
  3. *Local host CUDA test ("run `pytest tests/test_cuda.py`"):* trigger names
     remote Colab/GCP/AWS/`sky`/`colab`, so ordinary local GPU runs do not pay
     the `cloud-gpu.md` read (`RUNS.md` / `_RUNS/resources.md` still governs).

Contributing-model: 4-carbon

## 2026-11-27 — auto-commit completed slices in AGENTS.agy.md

- **Rule landed** — `AGENTS.agy.md`: commit completed work slices once tested or
  reviewed without waiting to be asked (outside project overrides in shared
  repos; staging only own changes; progress commits allowed).
- **Observed failure** — Multiple `agy` sessions (Neon and Carbon) left finished topics and
  survey updates uncommitted in `~/agents` (`topics/cloud-gpu.md`,
  `topics/mixed-policy-rl.md`, `surveys/merge-and-continue/`, 2026-11-26 survey
  refreshes), unlike Claude/Codex sessions that commit completed work by
  default.
- **Scoping** — Placed in `AGENTS.agy.md` only (narrowest supplement; 0 bytes
  added to `AGENTS.global.md`).

Contributing-model: 4-neon

## 2026-11-29 — boot triage and single-file fit under 24 KB (agy) / 32 KB (codex)

- **Root-cause hypothesis (SIM $c_i$)** — Compiled boots (`AGENTS.boot.agy.md`
  69.3 KB / 3 segments, `AGENTS.boot.codex.md` 79.9 KB / 4 segments) exceeded
  harness single-file limits (24,000 B `agy`, 32 KiB `codex`), causing silent
  truncation before the segmenter and forcing multi-part continuations. Slice 1
  telemetry over 413 recent sessions (`research/harness-evolution/telemetry-2026-11-29.md`)
  showed 19/85 `Activity routes` topics had 0 reads and 51/85 had $\le 4$ (<1%),
  while 2-level routers (`RESEARCH.md` 9.7%, `RUNS.md` 9.9%) fired reliably.
- **Modification + before/after byte counts ($a_{ij}$)** —
  1. Collapsed `## Activity routes` from 8,531 B flat bullets to a ~2.1 KB
     grouped slug index pointing to `GLOSSARY.agents.md` (`scripts/build-boot`),
     classified `cloud-gpu`/`mixed-policy-rl`, removed foreign-vendor model
     supplements (`anthropic`, `neon`, `opus`) from `PROFILES["codex"]`, made
     `AGENTS.ya.md` read-when on `codex`, and aligned `SEGMENT_MAX_BYTES["codex"]`
     to `32_000`.
  2. Relocated `First-run maintainer document discovery` to
     `AGENTS/instruction-system.md` and compressed `AGENTS.global.md`
     (57,916 B → 14,034 B, −75.8%) and `AGENTS.frontier.md` (2,179 B → 897 B,
     trimming text already superseded by `AGENTS.user.md` § Authority over code).
  3. **Compiled boots after:** `AGENTS.boot.agy.md` **23,870 B** (single file,
     zero segmentation; down from 69,337 B / 3 parts), `AGENTS.boot.codex.md`
     **28,147 B** (single file, zero segmentation; down from 79,915 B / 4 parts),
     `AGENTS.boot.claude.md` **32,815 B** (down from 77,454 B),
     `AGENTS.boot.copilot.md` **25,750 B** (down from 70,815 B),
     `AGENTS.boot.grok.md` **27,433 B** (down from 71,225 B). `AGENTS.user.md`
     (7,605 B) preserved verbatim.
- **Trace simulation** —
  1. *Destructive git / untracked-file request:* discard ban, path-scoped
     `stash push` + `apply`-only, `git restore -- <path>`, and untracked
     user-authored file approval gate remain explicit in Tier 0; no inversion.
  2. *Push/PR request:* 6-step full gate record, `--force-with-lease
     --force-if-includes`, `--no-verify` ban, and exact `[no-attrib]` scan
     command remain intact.
  3. *Post-compaction writing/research:* `<!-- BEGIN on-compact -->` mandatory
     reread registry (`paper-writing`, `technical-writing`) and `RESEARCH.md` /
     `RUNS.md` re-read triggers remain intact; `AGENTS.on-compact.md` rebuilt.
  4. *Foreign-repo first visit:* `## Project-level instructions` triggers
     `AGENTS/instruction-system.md` § First-run maintainer document discovery.
- **Pre-registered prediction ($o_{ij}^{\mathrm{pred}}$)** — Single-file
  `agy`/`codex` sessions load complete user policy + routes without truncation
  or continuation reads; Codex tool-call trigger rates on `commits.md`,
  `testing.md`, and `agentctl` rise from their truncated baseline (~1%); no
  regression on relocated Tier-1 topics. Pending Slice 4 live C1 confirmation
  across Neon, Opus, and Astra.

Contributing-model: 4-neon

## 2026-12-03 — Route cross-session lookup to `sessions` helper

- **Change** — Added one routing sentence to `AGENTS.global.md` § Verification
  and retrieval steering cross-session / peer-work lookups to `sessions`
  (`scripts/sessions`, spec in `topics/helper-scripts.md` § `sessions`) instead
  of `rg` over raw rollout directories.
- **Failure mode prevented** — Without a boot pointer, agents asked about work
  done by a peer or in another session default to `rg` over ~15 GB of raw
  multi-harness JSONLs (`~/.codex/sessions`, `~/.claude/projects`,
  `~/.gemini/antigravity-cli/brain`), dumping 200+ KB escaped JSON lines into
  context and missing project/harness normalization or YA fork/title metadata.
- **Trace simulation** — Prompt "check what your peer changed in another
  session" triggers `sessions search` / `sessions list` / `sessions read
  --around-seq` with bounded snippets (~0.2–0.3s scoped).

Contributing-model: 4-neon

## 2026-12-10 — Slice 4 telemetry confirmation, first-party boot pruning, and frontier trial cuts

- **Slice 4 observed outcome ($o_{ij}^{\mathrm{obs}}$ for 2026-11-29 triage)** —
  `scripts/boot-telemetry --since 2026-11-29T20:16:00Z --text` scanned **135**
  organic sessions (`claude`: 14, `codex`: 46, `agy`: 75):
  - Codex topic trigger rates jumped from their ~1% truncated baseline
    (`research/harness-evolution/telemetry-2026-11-29.md`) to **54.3%**
    (`commits`, 25/46), **30.4%** (`testing`, 14/46), **23.9%** (`agentctl`
    topic, 11/46; `agentctl` tool 37/46 = 80.4%), **82.6%** (`PROGRAM.md`,
    38/46), **73.9%** (`GLOSSARY.agents.md`, 34/46), **28.3%** (`RESEARCH.md`,
    13/46), and **23.9%** (`RUNS.md`, 11/46).
  - Claude and `agy` trigger rates stayed healthy (`PROGRAM.md` 52% `agy` / 21%
    `claude`, `RESEARCH.md` 27% `agy` / 21% `claude`, `RUNS.md` 25% `agy` / 14%
    `claude`, `AGENTS/instruction-system.md` 3 reads).
- **Zero-risk first-party profile & YA pruning** —
  - User premise: working/research sessions run Opus 5.5+ / Astra / Neon in
    first-party harnesses, prompted by review of Anthropic's 2026-12-08
    *Unhobbling agent harnesses* guidance.
  - `scripts/build-boot`: stripped `copilot`, `sol`, `astra`, and `neon` from
    `PROFILES["claude"]` (inlining the shrunk `opus` supplement so Opus
    sessions no longer spend a startup `Read` tool call), dropped `sol` from
    `PROFILES["codex"]`, and fixed `check_omit_markers` to refuse omit markers
    in any supplement that is read-when in *any* profile (not only when
    read-when in *every* profile).
  - Compressed `AGENTS.ya.md` (5,035 B → 1,808 B), routing the full
    `AGENT_*`/`YEP_*` marker inventory to `topics/AGENT_ENV_VARS.md` while
    preserving `## Native transcripts`, `## The server supervising you`, and
    `## Presenting artifacts` verbatim invariants.
- **Trial cuts & graduations (`AGENTS/presumed-defaults.md`)** —
  1. **Graduated (retired):** 2026-11-10 generic engineering coaching + two
     Opus 5 patches after 30 days with no user-noticed misses.
  2. **Generalized trial:** 2026-11-14 Claude-only generic reread exemption
     extended to all frontier boots (`AGENTS.global.md`, `AGENTS.user.md`),
     while restoring the shared-worktree peer check (`agentctl others` /
     `take` / dirty-anchor recheck) universally inside `AGENTS.global.md`
     § Active sessions (fixing an unintended omission where the 2026-11-29
     compression had left the peer check inside `<!-- omit:begin claude -->`).
  3. **New 2026-12-10 trial removals:** `AGENTS.opus.md` § Path-trace code
     claims and § An empty search result needs a positive control (2,711 B →
     682 B, keeping § Long sessions continue); `AGENTS.global.md` § Verification
     and retrieval generic coaching sentences (keeping decision-reversal
     rationale and `sessions` CLI steer); `AGENTS.anthropic.md` § Technical
     glosses duplicate restatement (939 B → 370 B, keeping § Subagent model
     default).
- **Before/after compiled boot sizes** —
  - `AGENTS.boot.claude.md`: 33,776 B → **28,663 B** (−5,113 B, −15.1%, plus
    zero startup `AGENTS.opus.md` Read call).
  - `AGENTS.boot.codex.md`: 29,512 B → **28,181 B** (−1,331 B, single-file).
  - `AGENTS.boot.grok.md`: 28,798 B → **25,064 B** (−3,734 B).
  - `AGENTS.boot.copilot.md`: 27,115 B → **26,039 B** (−1,076 B).
  - `AGENTS.boot.md`: 30,860 B → **26,557 B** (−4,303 B).
  - `AGENTS.boot.agy.md` (+ `part-2`): 25,532 B → **25,025 B** (23,822 +
    1,203 B; `02-boot.md` plugin link refreshed; ~620 B net over 24 KB due to
    2026-12-09 `GPU Spot workers` addition in `AGENTS.user.md`).
- **Trace simulation** —
  1. *Claude Code peer collision in shared worktree:* previously omitted inside
     `omit:begin claude`; now fires from `AGENTS.global.md` § Active sessions
     (`agentctl others` / `take` + dirty/anchor recheck). Net safety improvement.
  2. *Opus 5.5 long compacted session:* `AGENTS.opus.md` § Long sessions
     continue is now inlined directly in `AGENTS.boot.claude.md` with no extra
     startup read needed; premature wrap-up protection remains active.
  3. *YA supervisor restart or artifact link:* `AGENTS.ya.md` retains both rules
     intact; env-var diagnosis routes to `topics/AGENT_ENV_VARS.md`.
  4. *Cross-session peer lookup:* `AGENTS.global.md` § Verification and
     retrieval keeps the `sessions` CLI steer so agents still avoid raw JSONL
     `rg` scans.
- **Restore trigger** — Restore individual passages from
  `AGENTS/presumed-defaults.md` if organic traces show unverified cross-file
  code claims, missed case-folded callers, skipped final verification, rising
  edit-anchor retries, or redundant glosses.

Contributing-model: 4-neon-high

## 2026-12-10 — Foreground-wait requirement and cache-warming cadence retired

- **User direction** — graehl asked to drop every instruction requiring the
  foreground-wait mechanism, having since observed competent monitoring of
  harness-background-launched jobs. The facility stays documented briefly.
  `agentctl` wait verbs remain the right tool when the condition is another
  session's use of a resource, which would otherwise need polling. In the
  same turn he added that his jobs run long enough that warming the prompt
  cache rarely pays: about ten warms break even, and more cost extra.
- **Supersedes** — "2026-07-30 — foreground-wait announcement must precede
  the block" (announcement sentence, synchronous-next-action rule, earned
  `5 → 10 → 20 → 40 → 55` ladder and its reset penalty) and "2026-08-10 —
  GPT-5.6 Codex waits stay inside cache minimum" (28-minute Codex rung,
  540-second model-continuation bound, 570-second output bound).
- **Change** — `_RUNS/monitoring.md` keeps the end state: every run still
  live after `start` has one completion observer that starts a turn on exit.
  A tracked background `agentctl wait/watch` is the ordinary form; a blocking
  wait is a short section naming its timeout mechanics and harness ceilings.
  `RUNS.md`, `topics/codex-session.md`, `skills/steward/SKILL.md`, and
  `skills/rep/SKILL.md` drop their foreground and ladder wording. Steward
  step 2 previously forbade backgrounding the idle watch; it now arms it as
  a tracked observer, which is what `scripts/steward-idle-watch` already
  documents.
- **Retained from the 2026-07-30 incident** — its failure was a final
  response claiming a wait was live after the turn boundary destroyed the
  watcher. The packet still says a blocking wait lives only inside its turn
  and that a shell `&`, PTY, or status poll is not an observer.
- **Trace: Claude Code, 40-minute job, `completion_wake=unarmed`** — the
  agent starts `agentctl watch` with the Bash tool's background flag, does
  other work or ends the turn, and is re-invoked by the exit notification to
  consume the result and launch the approved successor. No announcement, no
  re-wait segments.
- **Trace: successor blocked on another session's VRAM** — no command of
  this session exits when the peer finishes, so the agent backgrounds
  `agentctl wait-gpu --max-memory-used <MiB>` and is woken at readiness
  instead of polling `nvidia-smi`.
- **Trace: native Codex, no armed wake** — the session has no verified
  turn-starting observer, so `codex-session.md` still has it consume the job
  inside the turn with a blocking wait. This is a harness fact, not the
  retired protocol; the wait carries no ladder or cache cadence.
- **Trace: agent ends its turn after starting a blocking watch in a yielded
  PTY** — the 2026-07-30 failure shape. The retained "lives only inside its
  turn" sentence covers it; nothing else now does. This is the trace to
  watch.
- **Restore trigger** — a finished job left unconsumed with capacity idle
  because no observer fired or the agent ignored its notification
  (`frontier-capability-review.md` register row).

Contributing-model: fable-5.2

## 2026-12-11 — edit mechanism is free; only a denied edit is bound

- **Trigger (user-directed)** — sessions were spending tokens on end-of-turn
  confessions of the form "Process slip: I appended the section with a shell
  heredoc instead of the Edit tool". The user's reading: Claude's `Edit`
  errors on a file it has not read, so the model sometimes writes a shell or
  Python edit instead; that is fine, and the rule against it buys only
  self-recrimination and a useless notification.
- **Decision** — `AGENTS.global.md` § Edit mechanism (was "Edit mechanism
  discipline") now permits any mechanism and says the choice is never a
  lapse to report. The surviving sentence is the authorization core the
  2026-11-14 entry kept the section for: an edit a permission mode or the
  user denied is not made by another route. "Failed edits" left the ban, so
  a mechanical refusal (unread file, anchor mismatch) may be redone by
  script. `AGENTS/change-delivery.md` carries the same rule in long form.
  `AGENTS.frontier.md` drops the section from its named no-latitude list;
  what remains is a "never X" rule, which that list already covers.
- **Superseded** — 2026-06-09 (b)/(c) and the 2026-11-14 "Kept" item (2)
  treated the mechanism mandate itself as an observable-step contract.
- **Not changed** — `AGENTS.codex.md` § File content writes still requires
  `apply_patch` for authored content. Its stated reason is separate (clients
  render a file-change item) and its placement was user-directed on
  2026-10-23; flagged to the user rather than edited.
- **Trace: append a section to an unread file** — the agent appends by
  heredoc, later fixes a line with `Edit`, and reports neither choice.
- **Trace: `Edit` prompts in 'Ask' mode and the user declines** — the agent
  does not rerun the change through `sed`; it states the limit and stops.
- **Trace: scripted rewrite with a wrong regex** — a silent no-op or
  over-match is now possible where `Edit` would have errored. The packet's
  "cheapest and verifiable" asks for a diff check; nothing enforces it.
- **Restore trigger** — scripted edits landing wrong content unnoticed, or
  a shell route used past a declined edit.

Contributing-model: fable-5.2

## 2026-12-16 — add /compliance pre-public-release audit skill

- **Trigger (user-directed)** — user requested a `/compliance` skill for a
  one-time pre-public-release audit of a web/mobile app with server-stored
  user accounts/data (sole-proprietorship baseline: COPPA, GDPR webfonts,
  CIPA session replay, CAN-SPAM, CA ARL / AB 2863, DMCA § 512(c)), explicitly
  forbidding mid-development triggering and allowing only manual `/compliance`
  plus a brief boot trigger for public release.
- **Decision** — added `skills/compliance/SKILL.md` with
  `disable-model-invocation: true` (blocking harness auto-invocation
  mid-development) and added a 10-word route (`first/public release of
  web/mobile app with user accounts → compliance`) to the `AGENTS.global.md`
  Skills line.
- **Trace: mid-development feature PR adding Google Fonts or signup form** —
  not a public release and `disable-model-invocation: true` prevents harness
  auto-triggering; agent does not interrupt development with compliance
  warnings.
- **Trace: user asks to prepare public launch of a free web app with user
  accounts and no subscriptions** — boot route points to `compliance` (or
  user invokes `/compliance`); CA ARL is marked `N/A` (payment-gated), DMCA
  is marked `N/A` if uploads are private/absent, while GDPR webfonts, CIPA
  replay, COPPA actual-knowledge/ToS, and CalOPPA privacy policy are audited.
- **Trace: user invokes `/compliance` on a paid SaaS with public uploads** —
  CA ARL (AB 2863 checkout disclosure + separate consent + ≥3-yr log +
  click-to-cancel) and DMCA § 512(c) ($6/3-yr USCO registration + sole-prop
  home-address disclosure tradeoff) both fire with concrete codebase checks;
  CCPA/CPRA is not falsely flagged below statutory thresholds.
- **Status** — `assumed` until exercised on a real public-release audit.

Contributing-model: 4-neon

## 2026-12-17 — require user confirmation before generalizing one-off criteria into standing rules

- **Trigger (user-directed, post-incident)** — git blame + session audit in
  `~/draft` uncovered two harmful unapproved project rules:
  1. `d1d92bfa3` (`2026-12-05`, `4-neon`, session `20c9166d`): over-hardened a
     one-off `/goal` target (`-.5 or better` ER3 for a 6-language sprint) into
     permanent standing policy `GLA fusion adoption bar (graehl, 2026-12-05)`
     in `pub-asr-releases.md` and `PROGRAM.md`, later causing `de`, `es`,
     `it`, `pt`, and `en` to be held.
  2. `d30923fde` / `0b450cc91` / `w2-cohere-template.md` (`2026-12-11`–`14`,
     `fable-5.2`, session `bcf8fbf3`): inserted an unasked hold (*"Do not
     apply the ILM term to further recognizers until follow-up 7 reports"*),
     failed to clear it after a `cut -c1-900` truncated read, and unilaterally
     banned ILM heads in the 10-language Cohere worker template (*"Do not fit
     or use an internal-LM head; LODR is the cheap stand-in here"*).
- **Decision** — added a one-sentence confirmation rule to `AGENTS.global.md`
  § Project topics (for all models) and a targeted `## No unasked standing
  rules or holds` tightening in `AGENTS.anthropic.md`.
- **Trace: one-off `/goal` sprint target** — user specifies a numerical
  criterion for one sprint; agent does not generalize it into `topics/` or
  `PROGRAM.md` without asking.
- **Trace: user-confirmed standing policy** — user explicitly states a
  standing rule (e.g. `RTF <= 1.0` hard cap); agent records it normally with
  date/attribution.
- **Trace: temporary experiment blocker** — an experiment is pending; agent
  records the sequencing note in a handoff rather than committing an
  indefinite ban into a topic or shared worker template.
- **Status** — `assumed` until observed across subsequent sessions.

Contributing-model: 4-neon

## 2026-12-17 — override path when standing project rules block Pareto-better ML methods

- **Trigger (user-directed)** — user directed adding scoped `~/agents`
  guidance for cases where evidence shows a Pareto-better accuracy-for-compute
  ML method or model choice is blocked by a standing project rule: always
  raise the rule for override, allow temporarily ignoring it, and check if an
  Anthropic model authored the rule (if so, silently correct it and alert the
  user, given the recurring pattern).
- **Decision** — added a scoped section `## Standing project rules vs.
  Pareto-better methods` to `topics/ml-model-development.md` and a short
  boot trigger in `AGENTS.global.md` § Code quality (`- **ML:**`).
- **Trace: evidence shows method B beats rule-mandated method A at equal RTF,
  rule authored by `fable-5.2` without user attribution** — agent temporarily
  bypasses the rule, checks `git blame`, corrects the unasked rule directly,
  and alerts the user.
- **Trace: evidence shows method B beats method A, rule carries explicit user
  decision `(graehl, 2026-...)`** — agent may run/evaluate method B
  temporarily and raises the rule to the user for override without silently
  deleting a user-directed decision.
- **Trace: routine ML run with no rule conflict** — trigger does not fire;
  zero overhead.
- **Status** — `assumed`.

Contributing-model: 4-neon

## 2026-12-17 — canonical `RULES.md` allowlist and `harsh-review` rule-governance gate

- **Trigger (user-directed)** — user approved locking binding project/program
  rules to canonical paths (`RULES.md` / git-excluded `RULES.local.md` in
  contributor-only repos, `AGENTS*.md`, `PROGRAM.md` / `_PROGRAM/`),
  disregarding purported rules placed elsewhere, and adding a stricter
  rule-governance + rule-smuggling blocker check to `harsh-review`.
- **Decision** — updated `AGENTS.global.md` § Project topics and added item 7
  (`Project/program rules governance`) to `skills/harsh-review/SKILL.md` §
  Non-code review pass.
- **Status** — `assumed`.

Contributing-model: 4-neon

## 2026-12-17 — participant dossiers (`people/`), dual `fields/`, and source-prior rules

- **Trigger (user-directed)** — user established a global, tracked `~/agents/people/<slug>.md` convention with symmetric `~/agents/fields/<slug>.md` intellectual-field nodes, direct person-to-person `links` (carrying optional `note` asides for venues/interviews rather than separate venue nodes), source-prior weighting along five traits (sharp, creative, honest, good communicator, deep intuition-supporting views), first-mention conversational memory-anchor parentheticals, and a deferred sketch (`gaps/sketches/people-index-cli.md`) for an auto-built derived SQLite `acli` index.
- **Decision** — added `topics/people.md` (with `Glossary: participant dossiers` to avoid YA tooltip collisions on the common word "people"), `people/README.md` (explicit agent-generated working-assessment disclaimer), `fields/README.md`, starter seeds (`people/dwarkesh-patel.md`, `people/carl-shulman.md`, `fields/ai-futures.md`), a compact source-prior boot line in `AGENTS.global.md` § Verification and retrieval, personal parenthetical memory-cue guidance in `AGENTS.user.md` § Participant memory anchors, survey integration in `literature-search.md` and `topics/research-survey.md`, directory-table rows in `topics/project-directory.md` and its `program-view` template mirror, glossary rows, and `people` in `scripts/build-boot` research group.
- **Trace: surface-passing preprint vs unpolished note from high-honesty/intuition source** — agent allocates more follow-up effort to the high-prior lead and applies stronger disconfirming probes to the unknown slick claim while keeping direct verification for high-stakes choices.
- **Trace: repeated mention of a tracked person in conversation** — agent attaches the stable `anchor` + claim-relevant trait parenthetical on first mention only, avoiding clutter on later mentions.
- **Trace: 35-author paper during grounded survey** — agent applies multi-author attribution heuristics and the selectivity bar, creating `origin: agent-surfaced` / `status: provisional` entries only for qualifying principals (reported in summary) without diluting or pruning `user-seeded` dossiers.
- **Trace: intellectual domain vs agent policy** — broad research areas go to `fields/<slug>.md`, keeping `topics/` and `GLOSSARY.agents.md` Activity routes free of domain-knowledge bloat.
- **Status** — `assumed`.

Contributing-model: 4-neon-high

## 2026-12-18 — `/people` / `people:` trigger and `scripts/people` derived index

- **Trigger (user-directed)** — user requested a `people: <name>` / `/people <name>` shortcut that resolves across both project and `~/agents` directories, evaluates near-matches/typos/clues via an index/query script helper, recites context-appropriately (not verbatim) mentioning top linked people for memory reinforcement, and creates new dossiers in `~/agents` by default (reversible on "never mind").
- **Decision** — added `skills/people/SKILL.md`, pure-stdlib `acli` helper `scripts/people` (auto-synced disposable SQLite FTS5 + fuzzy/consonant-skeleton + recursive graph cache under `~/.cache/agents/people/`), tests in `tests/test_people.py`, compact triggers in `AGENTS.global.md`, spec in `topics/helper-scripts.md` § `people`, and closed `gaps/sketches/people-index-cli.md`.
- **Trace: typo query (`people: carl scluman`)** — `people find` scores `person:carl-shulman` as a strong near-match (`0.89`) with bidirectional `linked_people` (`Dwarkesh Patel`); agent states only the intended name and recites context-relevant traits + top linked people without creating a duplicate file.
- **Trace: new name via `/people` inside another repo** — `people find` checks both project and `~/agents`; with no match, agent creates `~/agents/people/<slug>.md` by default (project-local only if requested) and removes it cleanly if the user says "never mind".
- **Trace: project override of a global dossier** — project-local `people/<slug>.md` overrides global `~/agents/people/<slug>.md` in `scripts/people` on slug collision without polluting either repo with index files.
- **Status** — `assumed`.

Contributing-model: 4-neon-high

## 2026-12-19 — restart-surviving compute line, and undelivered `agy` part 2

- **Trigger (user-directed)** — `agy` session `4e8c533d` (`4-neon-medium`,
  `~/draft`) ran local compute as attached harness tasks, then used
  `setsid nohup` when told to detach for a parent restart. The user had to
  name the `agentctl` user-service facility.
- **Cause** — the boot mentioned the facility nowhere; it only routed "long
  jobs" to `RUNS.md`. Native transcript: zero `RUNS.md` or `_RUNS/` reads in
  2,244 steps, with attached long launches before the first compaction
  (step 754). `~/draft/AGENTS.md`, also loaded, routes to `RUNS.md` too.
- **Compaction ruled out** — the largest stored generation prompt, taken after
  the third compaction, contains the whole `user_global` part 1.
- **Decision** — one availability sentence in `AGENTS.global.md` § Active
  sessions. The user rejected a duration threshold: foreground exploration is
  meant to be unaffected.
- **Separate defect found** — `AGENTS.boot.agy.part-2.md` had no `trigger:`
  frontmatter, and `agy plugin validate` reports that such a rule never
  applies. Stored prompts show its text only where a session read the file.
  From 2026-12-14 the Neon supplement was in the undelivered part, later
  joined by most writing-style rules. `scripts/build-boot` now emits
  `trigger: always_on`; a tool-free `agy -p` probe then quoted a part-2 rule.
- **Trace: restart announced with a job running** — agent relaunches through
  `agentctl start --user-service`, not `nohup`.
- **Trace: short foreground probe** — runs attached as before.
- **Status** — delivery verified; behavioral effect `assumed`.

Contributing-model: opus-5.5

## 2026-12-19 — topics do not claim binding status

- **Trigger (user-directed)** — the user confirmed the intent of
  `AGENTS.global.md` § Project topics: text not promoted through `RULES.md`
  or another listed file is suggestion, dated user attributions included.
  They rejected both an exemption for `topics/` and a rewording of the rule:
  the fix is to remove "binding" claims from unpromoted topics.
- **Change** — removed such claims from `ml-model-development`, `perf`,
  `ui-quality`, `paper-drafting`, `paper-writing.sketches`, and
  `topic-doc-format`. Advice and dates are unchanged.
- **Not changed** — `RUNS.md`, `RESEARCH.md`, and their packets still call
  their rules binding.

Contributing-model: opus-5.5

## 2026-12-19 — supervised research and run provenance

The user retired advisor triggers because a supervising session can keep and
resume context, and a persona creates recurring cost and ambiguous authority.
This supersedes the August notification, intake and consultation decisions.
An old intake header or new draft no longer causes dispatch. A reviewer's
factual objection still warrants checking the evidence. Neither a proposal
nor a rebuttal needs reviewer approval.

The user chose one binding rule across projects. Commit the run code and
dependencies. A tracked smoke uses committed inputs even when short. An
untracked correctness probe can test an edit before commit. A dirty peer
file outside the dependency chain can still trip launcher checks, so use a
clean checkout. A remote copy missing a local import fails the source check
even if its entry script matches.

The user suggested fresh review of supporting commits after cheap smoke.
A failed smoke can be repaired before asking for another context. A passed
smoke exposes evidence for review while scaling is still avoidable. A costly
probe moves that opportunity earlier. Net benefit is unknown.

Other packet changes are conventions. A compute-bound job with free memory
needs no companion. An idle GPU can still take a worthwhile follow-up.
Repeated scoring can inform a release while consuming independence for a
later claim. A tie on pooled F1 cannot establish harm on the complement.
An inconclusive slice leaves the mechanism open without lifting a budget
stop. Use run metadata to avoid reconstructing commands from changed code.

Before/after bytes for global plus user source were 26,634 / 26,316.
The two routers and eight packets totaled 88,848 / 77,255. These are
corpus sizes, not per-action context costs.

Contributing-model: 6.3-astra

## 2026-12-19 — Codex summary records after compaction

Contributing-model: 6.3-astra

The user runs frontier models throughout Codex and approved trusting
explicit topic read records to save context. The user judges that model
defaults have improved substantially since much of the guidance was
written, reducing the likely benefit of repeating generic advice.
The October 1 Sol example
suggests a summary can omit unusual writing rules. Codex compliance and
prose quality remain unmeasured. Both Codex boot segments together went
from 32,430 to 32,336 bytes. Skipping an otherwise repeated paper or
technical writing packet saves 11,366 or 11,420 bytes respectively.

Traces for the suggested mode in `scripts/build-boot`:

- A report edit can continue from recorded full reads and the retained
  task constraints. A filename in a pending list gives no such credit.
- If another compaction drops the record, the next matching action
  triggers the ordinary read again.
- Submission still triggers citation checks and a reread even with a
  complete record. The mandatory override restores strict dispatch.

## 2026-12-19 — Summary guidance for every suggested boot

Contributing-model: 6.3-astra

The user requested the same retention guidance for agy and any harness
configured for suggested rereads. Put it in the shared suggested block
so a local override gets it too. An agy summary can carry an unusual
venue constraint while ordinary triggers still fire. A partial read
stays marked through compaction so Codex cannot count it as complete.

## 2026-12-21 — Meeting tables: one technique per table, numbers in cells

Contributing-model: fable-5.2

Minutes before presenting `~/draft/research/progress-2026-12-21.md`, the
user rejected its per-language tracker as hard to scan in the rendered
page: seven columns by eight language rows, each cell a wrapped paragraph
of model names, two metrics, and caveats. The existing rule asked for
"scannable results tables" and did not prevent it. The user's stated
preference (2026-12-21): language-code columns, one `<technique> gER` row,
then explain or demonstrate the intervention, a section break, and the
next technique recapping the previous row; tables mostly simple numbers;
no "published" column; with LM and no-LM both commonly reported, show the
shipped setting with RTF and a later table of RTF saved and error added
without the LM. The rewrite at `~/draft` commit `7a6da4a6e` is the
specimen; `progress-report.md` § Fan-out results states the form and
`handout-writing.md` points to it for narrated material.

Traces:

- A week with one intervention on one language: no fan-out, so the
  section does not fire and the ordinary `Now:` table stands.
- Composite metric measured for two of five languages: the ladder uses
  the denser metric and says so. In the specimen the ladder rows are ER3
  for this reason, with gER3 only where it existed.
- A status-heavy tracker (running, queued, kept shipped): the numbers go
  in the ladder and the dispositions in one queue line, so nothing is
  lost by dropping the status column.

Unverified: the user had not yet seen the specimen rendered when this was
recorded, and the form has been used once.

## 2026-12-22 — standing-rule scope: task assent and agent-chosen breadth

Contributing-model: opus-5.6

- **Trigger (user-directed)** — the user called permanent or over-broad
  placement of a decision they agreed to only within a session's work
  "semi-consensual". They also said they "generally say program intending it
  to go as broad as good judgment would dictate (avoiding the judgment effort
  myself)", and approved two rules: task assent stays with the task, and the
  agent picks an unstated scope and labels it as its own choice.
- **Why existing checks were not enough** — the `-0.5` ER3 bar (`~/draft`
  `d1d92bfa3`) carried an accurate name and date and sat partly in the speech
  `PROGRAM.md`, so neither attribution nor the `RULES.md` allowlist would
  stop it. The user had asked for -0.5 as one `/goal`; only the scope was
  wrong. "Explicit user confirmation" did not say what counts as explicit.
- **Session evidence** — one unblinded reading (an Anthropic model) of user
  messages within three hours before rule-changing `~/draft` commits since
  2026-11-15 found a clear request or approval for about 25 of 27 `fable-5.2`
  commits and 36 of 48 `4-neon` commits that had messages. Lasting requests
  usually used words such as "record in program" or "add program policy". The
  search missed both known harmful rules, so it bounds neither their rate nor
  any difference between models.
- **Change** — replaced the one-off-target sentence in `AGENTS.global.md`
  § Project topics with a **Standing-rule scope** paragraph.
- **Trace: `/goal` with a numeric target** — no permanence signal, so the
  number stays in the handoff.
- **Trace: "never train on non-commercial data", no scope given** — a draft
  that kept every ban narrow would have weakened it. The narrow default now
  covers only limits on experiments and method choice, and later narrowing
  excludes safety, data-rights and test-split protections.
- **Trace: quoting the user inside the rule** — the user had asked for such
  provenance to be trimmed from `PROGRAM.md` (2026-11-25), so the quotation
  goes in the commit message, reachable by `git blame`.
- **Trace: "program" used in passing** — the words are examples of a
  permanence signal, not a keyword match.
- **Status** — `assumed`.

## 2026-12-23 — agy: delegate packagable impls to Claude Opus 5.6 via ya-v0 with refusal takeover

Contributing-model: 4-neon-medium

- **Trigger (user-directed)** — the user requested an `agy`-specific boot
  rule routing packagable implementation tasks to Claude Opus 5.6 via
  `ya-v0` so Neon focuses on research thinking, experiments, and review,
  with `--thinking` scaled by difficulty (`medium` for simple impls,
  capped at `xhigh`; `max` unevaluated) and immediate native takeover on
  safeguard friction.
- **Session evidence** — in Claude session
  `ea8d9d13-42a2-4b22-8380-e9473d0f1877`, safeguard friction produced
  `stop_reason:"refusal"` followed by two `type:"system"`,
  `subtype:"informational"` (`level:"notice"`) warnings, then silent
  fallback answers from `claude-opus-5-5` (`stop_reason:"tool_use"`)
  before the `subtype:"model_refusal_fallback"` audit row
  (`apiRefusalCategory:"frontier_llm"`). YA's v0 API does not yet surface
  these rows in `ya-v0 follow`/`read`, so the boot rule instructs
  checking the worker's rollout JSONL directly and aborting on the first
  refusal/warning rather than waiting for `model_refusal_fallback`.
- **Change** — added `## Claude Opus 5.6 implementer subagents` to
  `AGENTS.agy.md` (compiled into `AGENTS.boot.agy.md`), keeping other
  harnesses unaffected and leaving a companion `~/ya` sketch
  (`gaps/sketches/refusal-fallback-auto-handoff.md`) for automatic YA
  handling.
- **Trace: routine bounded impl** — Neon launches `ya-v0 new --provider
  claude --model opus --thinking medium ... --boot-none`, reviews diff,
  runs tests, commits, and calls `ya-v0 stop`.
- **Trace: classifier warning on ML/research code** — rollout shows
  `stop_reason:"refusal"` or safeguard `informational` notice; Neon
  immediately runs `ya-v0 cancel` + `ya-v0 stop`, discards any tainted
  edits, and finishes that continuation natively without re-delegating
  that point to Claude.
- **Status** — `assumed`.

## 2026-12-23 — agy: exclude kernel/ML-training-efficiency work from Claude delegation; clarify scope

Contributing-model: 4-neon-medium

- **Trigger (user-directed)** — the user noted that Anthropic/Opus 5.6
  openly states it will not do direct kernel optimization for training
  efficiency well or at all (especially on niche hardware such as TPUs)
  and asked to ban delegating custom kernel engineering and work directly
  bearing on generic ML model training effectiveness/efficiency to Claude.
  They also clarified the capability/scope rationale: prefer not to dip
  below Neon capability; simple direct operations and experiment/ops
  management need not be delegated, while significant packagable efforts
  of any kind are permitted.
- **Change** — updated `AGENTS.agy.md` § Claude Opus 5.6 implementer
  subagents with the exclusion and scope framing.
- **Status** — `assumed`.

## 2026-12-23 — agy: add optional Codex Sol reviewer, Astra impl, and quota bailout

Contributing-model: 4-neon-medium

- **Trigger (user-directed)** — the user authorized optional Codex
  `gpt-6.2-sol` read-only review (for Neon's own or large delegated
  diffs, scoped away from nit churn), optional Codex `gpt-6.3-astra`
  implementation (including optionally kernel/training work while
  watching for refusal/sandbagging, with Neon remaining default),
  endorsed `--boot-none` with brief-supplied constraints for Claude, and
  requested sensible quota-exhaustion fallback.
- **Existing YA tracking** — `~/ya/gaps/v0-selection-quota-headroom.md`
  already tracks exposing cached 5h/weekly quota headroom on `/selection`,
  so no duplicate `~/ya` sketch was needed.
- **Change** — restructured `AGENTS.agy.md` § Cross-harness implementer
  and reviewer subagents (`ya-v0`) to cover Claude Opus 5.6, optional
  Codex Astra/Sol, and quota bailout cleanly.
- **Status** — `assumed`.

## 2026-12-23 — agy: use ya-v0 usage preflight and Codex --boot-none

Contributing-model: 4-neon-medium

- **Trigger** — YA landed `a2c4b173e` (`ya-v0 usage` / `/provider-usage`
  reporting live 5h/weekly limits for Claude and Codex) and `806d54379`
  (fixing Codex `--boot-none`), already documented in
  `topics/helper-scripts.md` (`9be5b486`, `676b4b37`).
- **Verification** — queried `/v0/servers/self/provider-usage` live on
  the running server (returned live 5h/7d windows for Claude and Codex).
- **Change** — added `ya-v0 usage --text` preflight check before large
  delegations and replaced the stale Codex omit-`--boot-none` caveat in
  `AGENTS.agy.md`.
- **Status** — `verified`.

## 2026-12-24 — ancillary worktrees unrestricted; work lands in the known clone

Contributing-model: opus-5.6

- **Trigger (user-directed)** — an agent kept a second permanent worktree of
  `~/lw-sherpa-onnx`, then overcorrected to discouraging worktrees. User:
  "of course agents are free to use worktrees at their conv. i do not
  prohibit this any more. but all work must make it into branches of the
  known-to-me clone path".
- **Change** — added the rule to `AGENTS.user.md` § Worktree coordination;
  dropped the batch-fan-out-only framing in `topics/agent-instructions.md`
  and the "restrictions on ancillary worktrees" clause in
  `topics/instruction-ablation.sketches.md`. The durable-storage and
  commit-before-transfer rules stay.
- **Runs (user, same day)** — the `~/draft` worktree limit "was only intended
  to cover runs. i.e. stranded run records and redundant pixi env bringups";
  the user asked that this stay covered, then: "agents should specify care
  taken w/ runs in worktrees. runs of a testing/smoke kind are allowed".
  `AGENTS.user.md` and `~/draft/AGENTS.local.md` now say so.
- **Ignored files (user, same day)** — a worktree loses git-ignored items such
  as incremental builds; "blindly copying all (costly) or symlinking
  (dangerous) does not fix", so "link for read items, copy for written".
- **Status** — `assumed`.

## 2026-12-24 — independent review after implementing is a global default

Contributing-model: opus-5.6

- **Trigger (user-directed)** — the user pointed at the cross-harness reviewer
  text in `AGENTS.agy.md`: "promote those instructions as standard for
  significant impl items regardless of any 'review due' marker since the best
  time to adjust course is after implementing (but without dirtying one's own
  context finding issues)"; "this is a global default for non-exploratory
  coding"; "fallback to own model subagent or own session on failure (e.g. sub
  limit)". Reviewers named: latest Sol, or Opus. On why: independent context
  is most valuable, "but in theory each model could have deficits in its
  default security, code taste, imagining / tracing execution possibilites
  type knowledge".
- **Observed** — the same day a same-model fresh-context review of
  `4c1d990c..ab585df2` found six blockers that 113 passing tests and the
  author had missed. A Sol launch then failed on an expired Codex login, which
  `ya-v0 usage` had shown only as `codex unavailable`.
- **Change** — the rule is in `AGENTS.global.md` § Code quality, the procedure
  in `topics/helper-scripts.md` § ya-v0, and `AGENTS.agy.md` now points at the
  rule in place of its optional reviewer. The reviewer's scope widened from
  bugs only to `harsh-review`, since the user named code taste.
- **Scope (user, same day)** — "exploratory includes throwaway scripting to
  achieve job control, edit, other routine computer use".
- **Timing (user, same day)** — "this sort of review can precede commit".
- **Stopping (user, 2026-12-25)** — asked whether fixes made for a review need
  a review of their own, with "only if they are themselves significant"
  proposed: "agree, we don't want an infinite loop". The first use had gone two
  rounds; the second did find two blockers in the fixes to the first.
- **Traces** — a delegated worker that reviews its own part would nest agents:
  left to the parent. A trivial fix or exploratory prototype: outside the
  rule. `review-due` firing on the same commits: `harsh-review` advances its
  marker when the range is contiguous, so they are not reviewed twice.
- **Status** — `assumed`; the cross-vendor route has not completed a review
  under this rule yet.

## 2026-12-25 — first cross-vendor review after implementing

Contributing-model: opus-5.6

- **Observed** — Codex `gpt-6.2-sol` at high effort reviewed `79eff374`, which
  Opus 5.6 wrote and a fresh Opus subagent had reviewed as a patch. Sol reported
  five blockers and four advisories; each held up against the code and none was
  in either Opus report. Several were older than the commit: a scene's changing
  `<style>` reaching the whole page, estimates winning in charts of several
  series. One commit, so it says nothing of how often the vendors differ, or
  how much a third pass by any model would have found.
- **Tool** — `ya-v0 new --wait-timeout` ended with exit 11 on a busy server
  while the review went on; the procedure now says to follow it again.
- **Status** — the route works end to end; its value is `assumed` beyond this
  case.

## 2026-12-25 — every harness boot carries AGENTS.ya.md; Codex boot unsplit

Contributing-model: opus-5.6

- **Trigger (user-directed)** — "make all the harness 'know you are to read
  .ya.md' effective now".
- **Observed** — of 58 recent Codex sessions whose rollout named this boot, 4
  had a tool call naming `AGENTS.ya.md`. Its read-when line sat in
  `AGENTS.boot.codex.part-2.md`, itself a file to be read, and 4 sessions
  read that. Some of the 58 may not be YA launches, so the rate is
  approximate. The Antigravity and Copilot boots did not name the supplement.
- **Correction** — the 2026-11-29 entry split the Codex boot because of a 32 KiB
  limit. On codex-cli 0.180.0, `codex debug prompt-input` with a 59,414-byte
  global `AGENTS.md` in a scratch `CODEX_HOME` returned all 600 of its lines.
  The limit bounds the project chain (2026-08-11 entry), not the global file.
- **Change** — `PROFILES` appends the supplement whole for Codex, Antigravity
  and Copilot, as Claude and Grok already had it; Codex left
  `SEGMENT_MAX_BYTES`. Protected bytes: Codex 31,943 plus an unread 2,889 →
  36,296; Copilot 32,755 → 34,661; Antigravity part 2 9,408 → 11,314.
- **Traces** — a session outside YA skips the section by its "Applies only
  when" line. A Codex session already running that goes to read part 2 finds
  it gone, but its text is now in the main boot.
- **Status** — loading is checked: fresh YA sessions of Codex `gpt-6.2-sol` and
  Antigravity `gemini-4-hydrogen`, told to use no tools, both quoted the
  supplement's `ya-artifact grant` command. Copilot was checked only by its
  built file. The effect on behaviour is `assumed`.

## 2026-12-25 — Claude launched a superseded Gemini at the same price

Contributing-model: opus-5.6

- **Trigger (user-directed)** — a one-line reminder in `AGENTS.claude.md`,
  because so far only Claude has done this.
- **Observed** — an Opus 5.6 session ran the boot check of the entry above on
  `gemini-4-hydrogen` with `gemini-helium` available. No instruction named
  Hydrogen for it; `~/draft/AGENTS.md` already names Helium as the replacement.
- **Checked** — Pi's catalog of 2026-12-25 (Copilot route) prices both at $1.50
  in and $7.50 out per million tokens; `agy models` lists both.
- **Why the global rule missed it** — "Unversioned model names" covers a name
  the user gives, not a model the agent picks itself.
- **Status** — `assumed`.


## 2026-12-25 — greppable `[YA-DONE]` completion blocks alongside `[YA-ASK]`

Contributing-model: 4-neon

- **Trigger (user-directed)** — after a bossed worker finished a task and sat
  idle 15 minutes inside the 30-minute default boss-news window, the user asked
  for a short greppable done format in global instructions distinguishing
  completion of all requested work from completion of one subtask/step, so
  Yep Anywhere can subscribe to formal completion with near-zero delay without
  opening bidirectional worker-to-boss chatter.
- **Change** — added `## Signaling task completion` right below
  `## Surfacing questions and direction requests` in `AGENTS.global.md`,
  defining `[YA-DONE scope=all|step]` / `Summary: <one-line outcome>` /
  `[/YA-DONE]`. Mirrors `[YA-ASK]` syntax so the same standalone-line,
  fence-ignoring parser pattern applies across harnesses.
- **Traces** —
  1. Pure Q&A or discussion turn: omitted per explicit exemption, preventing
     spurious completion alerts on conversational replies.
  2. Multi-step work or turn ending after launching a background GPU run:
     emits `scope=step`, keeping `scope=all` trustworthy for near-0s boss wakes
     and next-task dispatch.
  3. Finished assignment with an optional non-blocking follow-up offer:
     `[YA-DONE scope=all]` may accompany `[YA-ASK mode=async]`; stopping on a
     blocking question or approval omits `[YA-DONE]` so attention routes to the
     blocker first.
- **Status** — `assumed`; cross-harness compliance and YA wake integration to
  be verified once YA implements `[YA-DONE]` parsing (`~/ya/gaps/sketches/ya-done-formal-completion-wake.md`).


## 2026-12-25 — exempt project boss sessions from raw `[YA-ASK]` / `[YA-DONE]` blocks

Contributing-model: 4-neon

- **Incident (user-directed)** — a project boss session emitted raw
  `[YA-ASK mode=async]` and `[YA-DONE scope=step]` blocks in its user-facing
  reply because Antigravity lacks `request_user_input_async` and the global
  rule did not exempt bosses. The user flagged this directly: *"bosses do not
  ask questions this way; they use standard facilities."*
- **Change** — narrowed both `## Surfacing questions and direction requests`
  and `## Signaling task completion` in `AGENTS.global.md` so project boss
  sessions never emit `[YA-ASK]` or `[YA-DONE]` blocks (bosses use standard
  question tools `AskUserQuestion` / `ask_question` or plain prose, and have
  no supervising boss above them).
- **Trace** — a project boss needing a decision invokes `ask_question` /
  `AskUserQuestion` (or plain prose for quick yes/no) with no raw tag noise;
  a worker session under a boss still emits `[YA-ASK]` / `[YA-DONE]` when no
  native tool fits.
- **Status** — `assumed`.


## 2026-12-25 — restore `[YA-ASK mode=async]` for bosses (retraction of `eea171a3`)

Contributing-model: 4-neon

- **Correction (user-directed)** — user retracted the boss exemption once
  noticing that Antigravity and Claude lack a native async question tool (only
  Codex has `request_user_input_async`), so `[YA-ASK mode=async]` is the
  intended non-blocking question surface for bosses too (and renders in YA's
  UI once the server restarts onto `468c2b33e`).
- **Change** — reverted the boss-exemption wording in `AGENTS.global.md` back
  to the uniform rule from `f7857bfb`.


## 2026-12-25 — precautionary ban on spawning `agy` from non-`agy` harnesses

Contributing-model: 4-neon

- **Trigger (user-directed)** — user requested a quick precaution across all
  non-`agy` harnesses (especially Codex and Claude) against spawning
  Antigravity (`agy`) sessions due to low-credence concern over automated
  Google ToS ban flags.
- **External check (2026-12-25 web search)** — Google's revised Antigravity
  ToS Section 6 and FAQs explicitly permit invoking the unmodified official
  `agy` CLI headlessly (`agy -p`), calling it as a subagent from external
  harnesses, and wrapping it via ACP/third-party UIs; prohibitions target
  direct OAuth token hijacking outside the official runtime, raw model
  proxying, and quota pooling, with enforcement scoped to Antigravity access
  rather than the broader Google account. Kept the rule as requested as a
  low-cost precaution, allowing explicit user override in the current turn.
- **Change** — added one bullet under `## Delegation` in `AGENTS.global.md`
  wrapped in `<!-- omit:begin agy --> ... <!-- omit:end -->` so Codex, Claude,
  Grok, Copilot, and fallback boots carry it while `AGENTS.boot.agy.md` omits
  it.
- **Trace** — Claude or Codex needing an independent reviewer or worker picks
  Codex/Claude via `ya-v0` instead of `agy`; an explicit user request ("have
  neon/agy look at X") still succeeds.
- **Revisit (user, 2026-12-25)** — revisit around **2027-01-25** (1 month)
  against public enforcement/ToS evidence; since Section 6 terms are clear,
  plan to remove this precautionary ban then if no contrary reports appear.
- **Status** — `assumed`.

## 2026-12-27: the ban on spawning `agy` retired

Contributing-model: opus-5.6

- **Trigger (user-directed)** — "consider agy to listen to audio fully
  unlocked", limits of 15% of the 7-day allowance per 24 hours and, in the last
  24 hours before the reset, all but the last 5% with up to twice the sessions;
  "ok update the global file"; "the agy rule i placed was before google's policy
  change was settled".
- **Change** — the 2026-12-25 precaution is replaced by permission plus what the
  terms still forbid (login token in other software, raw model API). Limits live
  in `topics/document-annotation.md`.
- **Status** — `endorsed`; supersedes the 2027-01-25 revisit.

## 2026-12-27 — bossed/boss-started sessions count as root; keep depth-1 flat leaves with self-contained impl specs

Contributing-model: 4-neon

- **Trigger (user-directed)** — graehl initially considered raising subagent
  depth to 2 so bossed workers could spawn leaves, then simplified the design:
  since boss attach/detach happens at will, bossed and boss-started sessions
  count as **root (depth 0)** for subagent and `ya-v0` depth. Once bossing
  doesn't consume a depth level, depth > 1 is unneeded: delegated
  implementation specs should be self-contained (no Explore subagents needed)
  and tell the worker to implement directly while the caller handles
  independent post-implementation review.
- **Change** — updated `AGENTS.global.md` § Delegation,
  `AGENTS/investigation.md` § Delegation, `AGENTS.ya.md` § Boss-relayed
  messages, and `AGENTS.agy.md` § Cross-harness implementer and reviewer
  subagents (`ya-v0`) to keep depth-1 flat leaves, treat bossed and
  boss-started sessions as root (depth 0), and require self-contained
  delegated implementation briefs stating direct implementation (no
  subagents) and caller-owned review, with a narrow carve-out allowing a
  read-only leaf one additional read-only leaf (omitting tmp-worktree
  prototyping, since varied prototypes belong in first-class interactive or
  bossed sessions). Verified `~/ya` imposes no mechanical `ya-v0` depth
  penalty on boss-started sessions.
- **Status** — `endorsed`.

## 2026-12-29 — `[no-attrib]` also refuses the AI sparkle

Contributing-model: opus-5.6

- **Trigger (user-directed)** — graehl chose ✨ to mark unattended
  `/check-ask` chat replies, then asked that it be barred from commits as 🤖
  is: "it is fine for this symbol to never appear in my commits". He had seen
  no such marker slip in; `Contributing-model:` already states how he wants
  models credited.
- **Change** — added ✨ to the scan in `AGENTS.global.md`,
  `AGENTS/change-delivery.md` and `topics/commits.md`, and to
  `scripts/pre-push-no-attrib` and `scripts/gate`. Both emoji now match
  anywhere in a message, since they often end a subject; the scripts had
  matched 🤖 only at the start of a line. File contents are not scanned.
- **Status** — `endorsed`.

## 2026-12-29 — hooks and the commit linter are governance

Contributing-model: opus-5.6

- **Trigger (user-directed)** — graehl: "those bans should be part of a commit
  msg lint flow whose warnings are treated as authoritative i.e. do-comply",
  to save the tokens of spelling them out; and on hooks, "if they're there i
  intend them to be governance". The old text barred only `--no-verify`, not
  editing, removing or loosening a hook.
- **Finding** — of ten of his clones checked, five had no pre-push hook, so
  the push check alone left gaps.
- **Change** — `commit-msg-lint` rejects the attribution markers in drafts and,
  given a range, in outgoing commits; that call replaces the pattern in
  `AGENTS.global.md`, `AGENTS/change-delivery.md` and `topics/commits.md`. The
  hook sentence now also bars disabling, removing or loosening, unless he asks.
  It allows `--no-verify` on local progress commits ("i would not prohibit
  that. just needs to stop pushing"), which the old text forbade.
  The bare `noreply@` pattern is gone from the scan: the hook checks author
  identity, and in message text it only ever marked a co-author trailer.
- **Status** — `endorsed`.


## 2026-12-29 — the end of the turn closes a `[YA-DONE]` block

Contributing-model: opus-5.6

- **Trigger (user-directed)** — graehl saw a worker end with a bare
  `[YA-DONE scope=all]`, which YA neither showed as done nor told its boss.
  "we can state that turn end closes the tag."
- **Evidence** — of 351 markers in two weeks of Claude and Codex transcripts,
  349 were complete blocks. The bare one followed a delegating prompt that
  said only: End with `[YA-DONE scope=all]`.
- **Change** — the format line says the end of the turn also closes the block.
  YA accepts that form, with or without a summary, when the marker starts a
  paragraph.
- **Status** — `assumed`.

## 2026-12-30 — boss reading list triggered `PROGRAM.md` checklist substitution

- **Incident** — boss-launched Claude Opus 5.6 session `8c2c00be-5e42-48e2-b9fb-69026436947a`
  in `~/draft` loaded `~/.claude/CLAUDE.md` and root `AGENTS.md` normally
  (`--setting-sources=user,project,local`; verified via `$AGENTCTL_SESSION_ID`
  and `agentctl others` on its first tool call), yet never read root
  `PROGRAM.md` or `research/speech-recognition/PROGRAM.md` before designing a
  speech-catalog ingester. The user had to steer it explicitly to read the
  governing `PROGRAM.md` to reach the SOP/schema router table.
- **Root cause** — the boss prompt included a `Required reading first` section
  pointing straight at a leaf packet (`_PROGRAM/data.md`) and a gap file. Under
  `AGENTS.frontier.md` § *End-state over checklist*, Opus inferred that the
  caller had already walked `PROGRAM.md` and summarized the needed subset,
  substituting the prompt's reading list for the boot `PROGRAM.md` chain rule.
- **Decision** — (1) added an explicit clause to `AGENTS.global.md` §
  *Project-level instructions* requiring the governing `PROGRAM.md` chain read
  even when a prompt supplies its own reading list or links a `_PROGRAM/*.md`
  packet directly, and exempted governing `PROGRAM.md` chain reads from
  `End-state over checklist` latitude in `AGENTS.frontier.md`; (2) paired with
  a mechanical Claude Code `SessionStart` hook
  (`scripts/claude-session-start-program-hook` in `~/.claude/settings.json`)
  firing on `startup|resume|compact|clear|fork` so `PROGRAM.md` discovery does
  not depend on model inference or survive compaction by chance.
- **Trace** — (a) repo with `PROGRAM.md` files (`~/draft`, `~/ya`, `~/agents`):
  hook prints exact repo-relative `PROGRAM.md` list on startup/resume/compact
  (~60–200 tokens), and global boot explicitly bars skipping it even when a
  boss prompt names a leaf `_PROGRAM/*.md`; (b) non-git cwd (`/tmp`) or repo
  without `PROGRAM.md`: hook exits 0 with zero stdout (zero token overhead);
  (c) `--boot-none` delegations remain governed by the caller's self-contained
  spec.
- **Status** — `assumed` for the prose clause; hook output verified locally on
  `~/draft`, `~/ya`, `~/agents`, and `/tmp`.
  Contributing-model: 4-neon.

## 2026-12-30 — standardize `ya-v0` `--api-client` tags and forbid `/tmp` `--cwd`

Contributing-model: 4-neon

- **Trigger (user-directed)** — graehl noticed dozens of `/tmp/*` project entries
  and 37 distinct `apiClient` sidebar folders in YA (many with 1–2 sessions, and
  28 separate `*-review*` folders), and asked to standardize instructions and
  `~/ya` implementation so reviews fold into a single `review` tag and `/tmp`
  sessions stop creating project entries.
- **Evidence** — `discovery.sqlite` held 3,138 distinct `/tmp/*` project IDs (11
  still visible in `ya-v0 projects` because their `mkdtemp` dirs had not been
  deleted) and 37 `apiClient` values, 28 of which were review variants
  (`claude-review`, `neon-review`, `codex-review`, `banner-review`, etc.) caused
  by `topics/helper-scripts.md` recommending `neon-<topic>` and
  `<author>-review`.
- **Change** — updated `AGENTS.agy.md`, `topics/helper-scripts.md` § `ya-v0`,
  and `topics/document-annotation.md` to require `--cwd <owning-repo>` (never
  `/tmp`) and a small fixed `--api-client` taxonomy (`review`, `subagent`,
  `batch`), putting task/author/topic details in `--title`.
- **Status** — `endorsed`.
