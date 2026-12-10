# Session continuity details

> Slow-path rationale and mechanics for session state, handoffs, active-session coordination, resume, and scheduled prompts.

Consult the matching named section when creating a handoff, coordinating an
active session, resuming work, or processing a scheduled prompt.
`AGENTS.global.md` retains the binding rules and wins on conflict.

## Session management

Session continuity is primarily resume-by-session-id plus live state
(active sessions, handoffs, gaps, run metadata). `/hi` is an optional explicit
recovery operation, mainly worth reaching for after a disconnect or corrupted
resume; compaction alone does not invoke it. Recover prior context only on a
greeting or explicit resume signal — a fresh, specific request is independent.

Gaps hold unresolved work; handoffs preserve compiled continuity. Follow
`topics/handoffs.md` for most-specific-program placement, the last specified
handoff's live maintenance, and temporary `ROOT.handoff` pointers. A private handoff
cannot replace a truthful status/cutoff on an incomplete committed artifact.
Search the relevant gaps and handoffs before defining new work, and follow
their canonical topic links. Preserve existing maintainer document conventions
as read-discovery surfaces without silently adopting their write rules.

Dated progress entries — a handoff or gap status or
plan note, a journal append — name the contributing model, in the same
short form as the `Contributing-model:` commit trailer (§ Commits), so
effort can be fairly attributed when several models or sessions touch
one task. Topic docs carry no model identity. Prefer recording the
session id over hand-counted effort stats (turns, user chars):
transcripts make those mechanically derivable later, while live counts
are unreliable across compaction and multi-session commits.

### Handoff audience

A handoff or persistent plan — a program handoff, a `.bearings.md`, or any
ad-hoc "write me a handoff/plan" doc — has exactly
two readers: the user, and a fresh agent of similar capability. Never
write down to a lesser reader. "Similar capability" means peer skill with
zero shared context: the receiver can re-derive reasoning from the same
artifacts but was not in the room, so it carries none of this session's
working memory. Use this model to decide what the handoff contains; do
not recite it inside one — an `Audience:` line that names these readers
recites the rule instead of applying it, wasting the opening on meta the
readers don't need.

Both halves of that cut against the default tendency to flatten a handoff
into basic narration:

- Preserve the compiled understanding the session paid for — ruled-out
  hypotheses, the load-bearing constraint, "don't try X, it dead-ends at
  Y," the actual crux. It is the highest-value, least-recoverable content
  and the first thing a flattened handoff drops.
- Restate context by default. Omit it only to the extent it lives in
  specific pointed-to material the receiver will actually open (a named
  doc, a cited code section, a linked prior report) — not merely because
  a peer could in principle reconstruct it from the repo.

This governs resume/handoff artifacts. Outward-facing reports keep their
own reader model — e.g. `topics/progress-report.md` writes for colleagues from
last Monday's meeting without repeating global context — so do not apply this
pin to them.

When the work uses a durable advisor/oracle co-session that is resumed and
grown rather than recreated for each review, the handoff records its serving
logical relation and incumbent. Immediately after an optional `/goal X` line,
record `Advisor metadata: <role/scope> | <path>`, followed when one is serving
by `Incumbent advisor session: <role/scope> | <harness> | <canonical durable
harness resume id> | address: <path>`. Record a differing public address or
provider-native handle in the address file. Verify the real ids, update the
line on replacement or provider-session change, and omit disposable subagents.
A fresh-per-consult policy retains the metadata line but removes the incumbent
line after closure. Full intake, resume, and unavailable-id handling is in
`topics/handoffs.md`.

Every handoff ends with `Source session: <harness> | <session id>` for the
session that wrote it, so the transcript behind the summary stays reachable;
`topics/handoffs.md` § Contents owns the id source and the multi-session rule.

### Active sessions

The normal path is `agentctl active`, `others`, `take`, and release through
`clear --drop` or `active 'DONE: ...'`; see `topics/agentctl.md` § Other
coordination uses. The following raw convention is the unavailable-helper
fallback and storage reference. Raw edits do not send release notifications.

On the first planning-to-act step in a shared workdir, write
`.agentctl/active/<session-id>` with a short present-tense status line.
Create `.agentctl/active/` if missing. Recover the provider's real
resumable session id and key the entry by it — the provider supplement
names the mechanism. Trust a launcher-published id; otherwise recover an id
from evidence tied to this live session. Never invent a personal tag or select
the newest transcript merely by recency. Report missing identity when it
cannot be established.

Line 1 is the gist; line 2 may be `scope: <paths>`, with plain
paths or separator-anchored globs (`/**` subtree, `*.ext`; full schema in
`topics/agentctl.md`). Update at milestones, after 10+ min of
continuous work, or at the 60-min heartbeat cap. On completion start line
1 with `DONE`, preferably `DONE: <one-line summary>`. Pure read-only or
interview sessions may skip this.

Without the helper, check for active peers with `find .agentctl/active -maxdepth 1 -type f
-mmin -70`, ignoring entries whose line 1 starts with `DONE`. Task notes,
run logs, and commit status do not satisfy active sessions. `agentctl
active "<banner>" [paths...]` is the run-free convenience for writing your
own entry; `agentctl active` lists fresh non-DONE entries. Prefer two
verbs over carrying a peer belief: `agentctl others <session-id>` answers
"am I alone?" by exit code (0 alone, nonzero peers) with your own entry
excluded — use it as `agentctl others <id> && <solo-only step>`, re-run
at the point of caution rather than trusting a stale reading (see
`AGENTS.global.md` § *Active sessions*). Peers you already
account for — typically ones you spawned — are excluded by id with
`--expect <peer-id[,...]>` (multi-arg or CSV; `--expect-count N`
tolerates N more unnamed), so exit 0 means no surprising peers; an
expected peer that is DONE or aged out still passes, with one `# ` info
line on stderr. `agentctl alone <id>
-b "<status>" [scope...]` blocks until every other peer is gone (for an
intentionally project-serial step, e.g. a whole-project amend/rebase),
then registers your entry. Neither verb narrows to `scope:` overlap; a
waiting `alone` is visible to browsers but never counts as a peer.
`agentctl take <paths> && <edits>` is the recommended immediate per-path form;
it blocks on verified live ownership without imposing an owner deadline.
`agentctl clear <paths> && <edits>` remains the foreground-wait form: one
check+claim before an intended sequence of edits, after which the held
files need no per-edit re-check while your entry stays fresh. `--carve`
claims through a peer's covering wildcard (an exact peer claim blocks);
`clear --drop <paths>` releases finished files, keeping wildcard scope.
The default waits and streams peer notices. Use `--no-wait` to get an
immediate verdict and choose other work, or `--deaf` to wait without notices.
For dialogue, pause the wait, then resume or cancel it as described in
`topics/agentctl.md` § Claim-clearance dialogue; a notice grants no clearance.
Re-run `clear` when a new sequence starts — a resume or long pause is a
new sequence, and re-claiming a held path is a cheap refresh.

A steward-type session — one that will keep launching queued work when
it wakes (e.g. `/steward` between hourly rounds) — adds a `tending:`
line to its entry while such launches stay armed, and checks `agentctl
tending <session-id>` before clearing a queue: exit 0 also claims
tending, nonzero names the session already tending it, so two stewards
never race one queue (schema and mechanics in `topics/agentctl.md`).

Read `topics/agentctl.md` before changing active-session semantics,
diagnosing `.agentctl` run state, modifying `agentctl`, or relying on
details of the `active`/`others`/`tending`/`alone` verbs, staleness
window, sweep, launch-depth guard, or plugin contract.

### Resume source priority

If a first-turn handoff or context-compression message carries a link/session
id, browse that session to catch up — scan for commit/topic boundaries and read
the last two sections closely.

After a disconnect, crash, restart, or compaction, retain any already-known
work scope. For a named resume use the named artifact. A scope-less resume may
read the relevant program's `ROOT.handoff`, else project `ROOT.handoff`, as a staleable hint.
Then reconcile against live state: worktree and recent commits,
`.agentctl/active/`, run and `on-deck/` state, artifacts, then provider logs
needed to fill a specific gap. A recent relevant handoff or
`*.bearings.md` can orient when the first hint is missing or unrelated.

### Future-run entries

Services schedule and trigger future runs. Ordinary agent sessions do not
service an `at/` queue. Creating or changing an entry routes to
`topics/at-scheduling.md` for its format and submission mechanism; scheduler
implementation details stay with that service contract.
