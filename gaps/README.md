# gaps/ — unresolved project incompleteness

`gaps/` holds one file per unresolved project incompleteness: a
noticed defect, approved work needed to meet project goals, or a partially
landed unit whose current repository state is incomplete or misleading. The point is that
such state must not evaporate into chat. In this repository gaps are committed
and greppable; another project may choose different tracking while preserving
the same semantic boundary.

This is the durable-capture half of *"capture adjacent gaps; don't chase
or drop them"* (`AGENTS.global.md`). The other half is the fix-in-place exception:
when the fix is cheap *and* in scope (the seam is already open), just fix
it as its own commit — no gap file needed. A temporary gap is useful when
active work needs a reviewable statement of the mismatch and chosen resolution,
even if it closes in the same session. Extend a matching gap first.

Intended future implementation that exposes no current defect or violation of
existing reasonable topic contracts belongs in `gaps/sketches/<slug>.md` in
the owning scope. “Open a gap” does not require inventing a defect: use judgment
to choose a gap or sketch from the user's intent. A sketch records the desired
outcome, proposed approach, and unresolved decisions without asserting that
current behavior is broken; its approach is a suggestion unless it says why
not (§ Sketches suggest). Remove it when implemented or abandoned, promoting
durable contracts into the owning topic. Topic-specific design alternatives
may remain in a `.sketches.md` companion; link rather than duplicate them.
Private resume state belongs in a program-scoped handoff. The
top-level gap files record unresolved project incompleteness; the `sketches/`
subdirectory distinguishes intended future implementation from those defects.

## Sketches suggest

This covers `gaps/sketches/` and `.sketches.md` alike (graehl, 2026-12-29).

- **Reading:** a sketch's approach, stage order, parameters and gates are
  ideas to start from. Depart from them freely when evidence or judgment
  favors another way; no approval is needed and a departure is not a
  deviation to report. Only a reason stated in the sketch makes an approach
  the required or first one, and it holds only while that reason does.
  Binding rules and user decisions that a sketch cites keep their own force.
- **Writing:** when you conclude that an approach is the only one, or should
  come first, say so and say why: the measurement, constraint or dependency
  that led there, so a reader can tell when it no longer applies. Without
  such a reason, don't write "must", "mandatory" or a fixed stage order;
  offer the approach as one option.

## Why committed, and why its own directory

- **Committed.** A gap is unresolved work that should survive a fresh clone
  and be visible to peers. Private handoffs preserve session continuity.
- **Not `topics/`.** A topic doc is a lasting cross-cutting contract; a gap
  is transient — it exists only until fixed, then it is removed.
- **Not `on-deck/`.** On-deck entries are executable, guarded run-queue
  items a steward launches. A gap has no launch command and no
  scheduler, and never grows one: gaps are addressed by a frontier
  agent in active dialog — or a subsession it chooses and manages —
  never by queueing or launching a fixer process, because the user
  needs visibility into what actions sessions take in response to
  commands. Tending on-deck does not itself put unrelated gaps in scope.

## Scoped gaps directories

Like `topics/`, a glossary/program scope may own a sibling `gaps/`, created
on first need — `surveys/llm-intelligence/gaps/` for example. Choose the
owning scope as for a topic doc; the project root is the default. This root
README governs every scoped directory — do not copy it. A `gaps/` directory's
presence marks live backlog in that subtree. When the owning scope has a
`PROGRAM.md`, the goals a gap claims are impaired are that charter's.

## Reading

Glance at the enclosing scopes' `gaps/` directories, nearest first, when
starting work in an area — a filed gap is known context, and its fix may
now be in scope (then fix and remove it as its own commit). Capture without
this read side is write-only memory.

A gap ages from its `noticed:` date, or its `confirmed:` date once it has one.
`handoff-age list <gaps-dir>` shows which files are aged (30 days). Before
working an aged gap or citing it as known context, check its premise against
the current tree. If it still holds, run `handoff-age confirm <file> 1`, which
stamps `confirmed:`; if not, it exits under *Remove when moot* below. Gaps
nobody is about to use may stay aged.

## Lifecycle

- **Create** `gaps/<slug>.md` when you notice an adjacent defect you are
  deliberately not fixing now, or when a partially committed unit needs an
  honest visible account of what remains. Check existing entries first; an
  observation duplicative of or close enough to an existing entry extends
  that file rather than filing a duplicate.
- **Choose useful granularity.** `TOPICS.md`'s landing-site principles apply —
  one home plus pointers, name the retrieval trigger — at a finer grain than
  topics. A gap file is either a **triage pool** (one running file at a
  topical scope holding less-investigated, vague noticed items until a pass
  triages them into a working plan or promotes one to its own file) or a
  **work unit** (a specific proposal carrying the claim that program — or
  project — goals stay impaired until it clears). Most close in one session;
  others span as many sessions and handoffs as needed. Promotion out of a pool
  is the normal way old material becomes a
  new file. A capability-gated `.sketches.md` companion beside the owning
  formal topic and its gap link both ways; do not create an alternate
  `*.gaps.md` discovery namespace or require routine scans of every topic
  companion.
- **Remove** `gaps/<slug>.md` in the same commit that fixes the gap. Do not
  archive it — git history is the record, and the commit message narrates
  the closure.
- **Remove when moot** — a gap obsoleted by other work (code deleted,
  premise falsified, fixed independently) exits by its own small commit
  naming the reason. Without this exit the empty-`gaps/` target becomes
  unreachable and the directory rots like the scattered TODOs it
  replaces.

## Topics before closure

Write settled intended-final-state contracts in the owning topic before closing
the gap when they guide the work. Explicitly distinguish intended behavior
from implemented/current behavior and link the gap for the remaining mismatch.
Do not create a second topic merely for the plan, or present an unimplemented
intention as achieved. At closure, reconcile the topic with the result and
remove the gap and its live links together.

## Entry format

Light by design — a gap is low-ceremony. Reference code by symbol or path,
never a bare line number (a committed doc outlives the line).

```markdown
---
slug: <kebab-case>
noticed: <YYYY-MM-DD>
where: <symbol or path>
---

**Gap:** what is off — the symptom, and the invariant it violates if known.
**Noticed while:** the task that surfaced it (marks it adjacent, not core).
**Fix sketch:** the seam or approach, or "unknown — needs diagnosis".
```
