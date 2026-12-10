# Presumed frontier defaults

> Rules removed from the boot on the presumption that current frontier
> models follow them unprompted, kept verbatim so each can be restored.

No session reads this file routinely. It is the audit list for active trials
recorded in `topics/frontier-capability-review.md`: restore a passage to its
owning file when a session trace shows the behavior it asked for was missed,
and delete it here once restored or judged unnecessary.

The 2026-11-10 batch (generic code-mapping/full-file reads, anti-slop
fallbacks, fix-the-invariant coaching, and two Opus 5 patches) graduated on
2026-12-10 after 30 days with no user-noticed misses; Git history retains the
verbatim text.

## Removed from `AGENTS.claude.md` (2026-11-14)

Removed with the Claude boot's exemption from generic read-and-edit guidance
(`topics/frontier-capability-review.md`).

### Literal Edit anchors

For repeated `Edit.old_string` text, add a nearby unique source line instead
of more repeated body text.

## Trial-removed 2026-12-10 (Opus 5.5+ / Astra / Neon frontier unhobbling)

Removed on trial on the premise that working/research sessions run Opus 5.5 or
better frontier models in first-party harnesses and no longer need generic
verification or read-before-edit coaching (`topics/frontier-capability-review.md`).

### From `AGENTS.global.md` § Verification and retrieval

Verify cheaply checkable facts (paths, flags, schemas, defaults) before voicing
them. Run a concrete verification pass before finalizing non-trivial
deliverables.

### From `AGENTS.global.md` § Pre-edit re-Read and `AGENTS.user.md` § Worktree coordination

Generalized from the 2026-11-14 Claude-only `omit:begin claude` exemption to
all frontier boots; the shared-worktree peer check (`agentctl others` / `take`
and dirty/anchor surprise recheck) stays universal in `AGENTS.global.md`
§ Active sessions.

> Re-read before editing if content left context (always after compaction) or
> peers/user could have edited it.

> After a solo peer-check, skip slow-gap rereads absent such an announcement or
> context loss.

### From `AGENTS.opus.md` § Path-trace code claims

Never state as settled fact a specific, checkable claim about the
current project's code that you have not read or searched this session
— what a caller does, which flag exists, how a schema is shaped. Either
look first — one Read or `rg`, then cite what you saw (`file:line`, or
the command and its result) — or keep the claim and mark it
("unverified — inferred from the module name"). Cite or label; no third
register. This turns global § Verification and retrieval from a
judgment call into a mechanical one.

Boundaries that keep this cheap and non-recursive:

- Provenance grounds out at this session's tool output: a claim
  supported by quoted Read/search output needs nothing further.
- Scope is this project's code, config, and docs. General language and
  public-library knowledge, and code currently visible in your context
  (just read, just written), need no ceremony.
- A universally-quantified claim ("the only caller", "never set")
  needs the search that would falsify it, not a spot check.
- A claim an edit or a user decision will rest on gets verified, not
  merely labeled; the label is for incidental claims not worth a
  detour.
- A citation asserts you saw that output this session. A `file:line`
  quoted from memory forges the audit trail.

No end-state latitude here (`AGENTS.frontier.md`): the visible
citation or label is itself the contract.

### From `AGENTS.opus.md` § An empty search result needs a positive control

Before an empty result becomes "no caller", "never set", or "nothing
reads it", make the same command prove it can match: add a term already
known present, or re-run against a file known to contain the thing. This
is the falsifying search § *Path-trace code claims* requires, turned on
the search itself.

Case is the usual reason a search cannot match. A lowercase pattern
misses the identifier that embeds it — `saturated` does not find
`seenSaturated` — so a getter with a live caller reads as dead code, and
the claim built on it is universally quantified.

### From `AGENTS.anthropic.md` § Technical glosses: exact, diagnostic, or omitted

Apply `AGENTS.user.md`'s optional-gloss rule and `AGENTS.global.md`'s
cadence-driven-contrast rule mechanically in technical summaries. Do not add a
parenthetical or parallel contrast merely for cadence or symmetry. Choose one
of three forms: the shared name alone, the concrete operational distinction
the claim uses, or a deliberately coarse uncertainty marker introduced with
`My current model:` that exposes your understanding for correction. This is
not a demand to explain the referent from first principles.
