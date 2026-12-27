# Working handoffs

> A working handoff is current resume state for one named work scope, maintained
> at significant milestones and reconciled with live project evidence before use.

Topic: `handoffs`
Governs: creating or updating a handoff

## Selecting the handoff

The last explicitly specified handoff governs live continuity for its named
work scope. Keep using it across turns, compaction, and model changes; a later
unrelated request does not silently change its scope. An existing named plan,
gap, or maintainer artifact may serve that role without a duplicate document.

For a new handoff, default to `<program-path>/handoffs/<scope>.md` under the
most specific program owning the work. Use the common parent for work spanning
child programs, and project-root `handoffs/<scope>.md` when no narrower program
applies. Programs are general subprojects, not research-only containers; their
definition and charter rules live in [TOPICS.md](../TOPICS.md#program-scope-charters).
Prefer an established in-program handoff location over a parallel collection.

`ROOT.handoff` or `<program-path>/ROOT.handoff` may temporarily point to the most recently
worked-on handoff. Store a path relative to the pointer's directory. A
scope-less resume may use it as a hint; it does not select the artifact active
work maintains or prove that its target explains the newest dirty files.
Update a pointer only for its own scope, preserving another session's live
entry point.

Handoffs are private by default; exclude a newly created private directory via
`.git/info/exclude`. A repository may explicitly choose shared handoffs.
Placement does not itself make private state publishable. Preserve existing
handoffs and references when changing conventions; an older location remains
readable and can name its owning program without immediate relocation.

Gaps hold unresolved work and link the governing topic; handoffs carry the
compiled context needed to continue it. A gap can close in one session or
span as many sessions and handoffs as needed. A private handoff does not replace
an honest committed account of incomplete repository state. Dormant candidates
remain in sketches. Do not create a handoff for small completed work already
explained by its commit and live state.

## Maintaining a working handoff

Update the known handoff when a significant milestone makes its current-state
or next-step claims materially false: a plan boundary lands, a material
decision changes direction, a blocking job finishes, the named unit completes,
or work deliberately pauses. Before foreseeable token exhaustion or another
interruption, bring that same handoff up to date while there is still capacity
to preserve the crux, unfinished work, and next action. This is continuity
maintenance, not permission to abandon authorized work. Do not interleave
handoff writes with routine edit/build/test cycles.

Date and classify what you write (§ Age and reconfirmation), then stop. Adding
a newer dated section above an older one is fine; do not spend a milestone
rewriting or deleting what earlier sections said. Staleness is settled when the
handoff is next read, by age. A completed private auto-handoff may be removed
when it has no continuation value. A gap exits according to its local
lifecycle, normally with the change that closes the incompleteness.

Updating a handoff records state; it does not authorize executing its next
steps. A session doing the work owns the truth and the stamp of the sections it
writes; clearing what has aged belongs to the reconfirm pass.

### Signaling directed handoff creation and updates (`[YA-DONE]`)

When the user (or supervising boss) directs a working handoff or triage/plan
document for ongoing work, surface its creation and subsequent material
revisions through a standalone `[YA-DONE]` block (per `AGENTS.global.md` §
Signaling task completion, using `scope=all` when no further requested work
remains or `scope=step` while follow-up work or background jobs continue):

- **On creation:** start `Summary:` with
  `Handoff created: <path> — <scope/crux>`.
- **On a material change** (plan boundary, direction shift, new blocking
  result, or revised queue — not typo fixes or routine timestamps): start
  `Summary:` with `Handoff updated: <path> — <what changed>`.

Emit these prefixes for user- or boss-directed handoffs/plans (not routine
unasked continuity checkpoints), so supervising sessions and the user can spot
new or changed plans without polling.

## Age and reconfirmation

Handoffs grow by appending, and nobody reliably prunes them. So each section
carries its age, a reader takes only the fresh part, and an aged section is
reconfirmed when work next depends on it. `handoff-age`
([spec](helper-scripts.md#handoff-age)) does the reading and the edits, so no
step here needs a whole-file read or a hand edit of a long file.

**Writing.** Every heading carries the date its section was true and a class
tag saying how fast that truth decays:

- `[state]`: live facts such as running jobs, current status, and the next
  action. Aged the day after its date.
- `[owed]`: obligations: pending, requested, promised. Aged after 7 days.
- `[durable]`: compiled understanding: the crux, constraints, and ruled-out
  paths with reasons. Never aged by date; revise it when contradicted.

For example `## [state] Checkpoint at 2026-11-10 05:20 UTC` or
`## [owed] Verify the span spec (2026-11-08)`. A subsection
without its own date or tag takes its parent's. An untagged section ages as
`[owed]`, and an undated one is aged. Give an obligation whose lifetime differs
from its neighbours its own heading. Keep `[durable]` sections first and the
newest `[state]` section directly after them.

**Reading.** Read a handoff with `handoff-age read --text <file>`, never whole.
It prints the fresh and durable sections and one `<!-- aged … -->` line per
aged section, with that section's line range. An aged section is a claim: do
not rely on its state or act on its obligations before reconfirming it. When
choosing among handoffs, `handoff-age list <dir>` gives each file's newest
stamp; a handoff whose newest stamp is over 30 days old only orients, and
unless the user's request named it, its next steps need the user's
confirmation before adoption.

**Reconfirm pass.** When the work at hand depends on an aged section, read
just its line range and check it cheaply against live state: commits,
artifacts, run records, active sessions. Then, by heading line number:

- still true: `handoff-age confirm <file> <line>…`, adding `--as <class>` when
  it was untagged;
- discharged or superseded, with evidence: `handoff-age archive <file>
  <line>…`, which moves it and its subsections to the sibling
  `<name>.archive.md`. Nothing reads an archive routinely;
- cannot tell: leave it aged and ask the user once, in one batch naming each
  such item and its age. An unanswered item stays aged; it is neither executed
  nor dropped.

Sections the work does not touch may stay aged. Archiving shifts line numbers,
so name every section in one call or list again. When `list` shows aged bytes
dominating a file, archive its superseded `[state]` sections in the same pass.

## Contents

Write for the user and a fresh peer-capability agent with no session memory.
Include only what that reader needs to resume accurately:

- when the work remains inside a not-yet-satisfied formal goal loop, open the
  handoff with `/goal X`, replacing `X` with its checkable end state; when the
  handoff is resumed, treat that line exactly as a separate user turn preceding
  the rest of the handoff. When no formal loop exists but a checkable goal would
  usefully govern continuation, the handoff may declare one the same way;
- the remaining scope, acceptance boundary, and current status, including
  how the task fits its program and where the controlling plan lives;
- compiled understanding that is expensive to reconstruct: the crux,
  load-bearing constraints, and ruled-out paths with reasons;
- the single best next action, followed by other live next steps;
- concrete paths, symbols, commits, artifacts, and gap/topic links;
- active jobs with job/run identity, log and output paths, plus the action to
  take when each finishes;
- other environment metadata only when it materially helps deeper recovery;
  and
- as the final line, `Source session: <harness> | <session id>`, so a reader
  can open the writing session's transcript for detail the handoff compresses.
  Use the harness family name the launch marker uses (`claude`, `codex`,
  `grok`, …) and the same canonical durable resume id the harness supplement
  gives for active-session registration; never invent one, and write `id
  unavailable` when it is unrecoverable. Keep one line per session whose
  transcript still backs content in the handoff, oldest first; drop a line
  when the handoff no longer relies on that session's work.

An opening `/goal X` needs no additional handoff structure by itself.
On resume, process the goal as though the user had entered that
command in its own turn immediately before entering the remaining handoff. The
remainder may therefore include later or “after” work retained through the
provider's normal goal/plan facility. Merely writing or updating the stored
handoff still does not begin executing it.

Treat legacy advisor fields and outstanding consultation requests as history.
Recover decisions from user direction and current evidence.

No rigid section template is required. Do not include chat/tool chronology,
empty ceremonial sections, or an `Audience:` line. Collaborator-relevant
status for an incomplete committed artifact still belongs with that artifact;
a private handoff cannot make a misleading shared artifact honest.

## Resuming

Treat a handoff as declared state, not current truth. Reconcile it with the
worktree, recent commits, active sessions, run/on-deck metadata, artifacts, and
only then provider logs needed to fill a specific gap. State a material
discrepancy rather than silently forcing live evidence to fit the handoff.

Candidate extensions are kept in [handoff sketches](handoffs.sketches.md), not
in this current protocol.
