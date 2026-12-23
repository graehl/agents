# Paper outline

> The working form of a paper while most of its evidence is still owed:
> numbered claims, operational definitions, the current method, an evidence
> matrix, and ranked next experiments, written so that a peer agent could
> reproduce what exists and choose what to run next.

Topic: `paper-outline`
Governs: opening a paper, or writing or updating a paper outline

## When a paper is an outline

"Open a paper", "start a paper on X", and "paper outline" all begin here. A
paper stays an outline while the runs and analysis its claims depend on are
mostly owed. Call that state an outline, not a draft, in its status line and
in reports: `Status: outline`. It lives at the lightweight path
[`paper-drafting`](paper-drafting.md) names,
`research/<program>/papers/<paper-slug>.md`. Keep it at exactly that path: the
program dashboard lists `papers/<slug>.md` files among the program's papers,
marked as outlines, with their open `` `TBD` `` count
([`project-directory`](project-directory.md)), and a file placed elsewhere is
not listed as a paper.

A skeleton is an outline at its barest: claims and a plan with almost nothing
measured. It is the same document at an earlier point, not a separate kind.
A filled-in outline carries roughly the information of the finished paper.
What polishing for a human reader adds is mostly the analysis and runs that
having to make full sense to that reader forces.

An outline may be opened directly from a promising result, without a proposal
card. Its header then carries the three facts the card would have supplied,
under `paper-drafting` § Establish the evidence ceiling first: the strongest
claim the present evidence carries, the strongest simple practitioner baseline
and whether it has been run, and the paper forms the work could plausibly
take.

An outline does not commit to one form. It gathers the support each plausible
form would need ([`successful-paper-forms`](successful-paper-forms.md)): a
result-first paper and a narrative of discovery are two, and a program may
have explored others. Putting a submission into one form comes later, and it
winnows the outline's material and deepens what remains.

The outline steers the research. It has two readers. One is a peer agent
working in the project, with its glossaries and program charters loaded but
none of the session, who must be able to reproduce every reported number,
reimplement every named thing, and see which experiment is worth running next.
The other is the user, checking in between other threads, who needs the state
of the paper from the top of the file and a diff that shows what changed since
the last look. Neither needs finished prose: write takeaways and tables, and
leave motivation, transitions, and polish to
[`paper-writing`](paper-writing.md).

## Required parts

Keep these parts in this order. A part with nothing yet says so in one line
instead of being left out.

1. **Abstract.** At most four plain sentences taken from the claims: the
   problem and regime, the intervention, the principal result or its `TBD`,
   and the boundary, including where the method loses.
2. **Claims.** Number the ideas the paper will demonstrate, and write them
   before the data exists. Each claim is one sentence a reader could disagree
   with, followed by its status (`supported`, `partial`, `untested`,
   `refuted`), the matrix rows that bear on it, and the comparison and outcome
   that would refute it. The claim that the work is useful belongs in this
   list with the others.
3. **Definitions.** Define what this work introduces: every coined name,
   condition label, symbol, and threshold, where it first appears, precisely
   enough to reimplement (the unit it applies to, such as span, utterance, or
   corpus; the threshold; the tool or function). A pointer to the code symbol
   or document that owns the definition is enough. Terms the project glossary
   or program charter already defines need no definition here; those are owed
   to outside readers in `paper-writing`. A name carried over from working
   notes, such as a numbered protocol whose earlier numbers appear nowhere, is
   explained or replaced.
4. **Method as current.** Describe the version that produced the best reported
   result, and label each result with the version that produced it. When a
   revision changed more than one thing, say so and list the run that would
   separate the changes.
5. **Evidence matrix.** One row per claim and experiment: conditions,
   strongest simple baseline, N, metric, result or `TBD`, and a locator
   (commit, command, artifact path). A `TBD` names the missing measurement and
   the outcome that would refute the claim. The ablation that removes only the
   paper's central idea is a row from the first revision, even while it is a
   `TBD`. Constructed data, such as injected defects or a filtered subset,
   has its construction procedure defined or linked.

   A locator has to resolve in a fresh clone, so commit the scripts that
   built the data and produced each reported number. Unless the project
   places run code elsewhere, a directory beside the outline works:
   `research/<program>/papers/<paper-slug>/scripts/`, which the paper
   directory absorbs when the outline later moves to
   `<paper-slug>/index.<source-extension>`.

   Lay result tables out like flat database tables: one row per measured
   arm, one fact per cell, and the evaluation condition (dataset, task,
   corruption set, method version) either in its own column on every row or
   fixed for the whole table and stated above it. Give each condition its own
   table when its rows are not comparable with another's, and repeat that
   condition's do-nothing baseline in it. Do not start a new condition
   partway down a table with a label in the first column, or pack two arms
   into one cell.
6. **Takeaways.** One plain sentence per result, giving its direction against
   doing nothing and against the strongest baseline. A condition where the
   method is worse than doing nothing is stated in the same place and at the
   same weight as a win. Do not bold selected cells. Give N with each number;
   at small N report counts and withhold multiplicative summaries.
7. **Alternative explanations.** Each one is paired with the control that
   would tell it apart from the claim. When a control supports less than the
   claim says, narrow the claim (§ Updating an outline).
8. **Next experiments.** Rank them by the claim verdict each could change per
   unit of cost, and name that claim. The decisive test of the headline claim
   comes first unless its cost forbids it. As in `paper-writing`, listing an
   experiment does not authorize running it.
9. **Use and release.** What a practitioner does differently if the claims
   hold, and which code, data, or weights will be released. A runnable release
   reduces the detail the paper itself owes.

## Updating an outline

Revise the outline in place; git keeps the history. A request not to overwrite
a paper protects the file and its recorded results. It does not make the
outline append-only.

Keep the diff readable for the user checking in: leave the part order and
claim numbers stable, change only the lines a result touches, and do not
rewrap or reorder untouched text. The abstract and the claims with their
statuses, at the top, are the check-in view.

When a result lands, the same edit updates the claim's status, the matrix row,
the takeaway, the method if it changed, and the ranking of next experiments. A
refuted claim stays in the list with its status, and the abstract loses any
sentence that depended on it.

Git history holds the earlier wording, so the outline need not carry a trail
of dead claims. When a result overturns or narrows a central claim, a short
"overturned" or "previously thought" note beside the claim that replaced it
keeps the change of hypothesis visible to a reader of the current file. Such
a note can stay for a while. Whether the final paper uses it depends on its
form: a result-first paper may cite it only as a limitation, while a
narrative form tells how the finding was reached, in an order rebuilt for the
reader's curiosity instead of copied from the lab record
([`successful-paper-forms`](successful-paper-forms.md), intervention-ladder
form and its note on reconstructed narrative).

## Leaving the outline phase

Do not spend a long time polishing an outline into a narrative. Once the
outline holds crisp claims, operational definitions, and a flat evidence
matrix—before locking a full venue manuscript—the advised next step is to
build and troubleshoot a short slide+notes talk
([`paper-talk`](paper-talk.md)) (2026-12-23). Its bias toward one-comparison
visuals, concrete specimens, and unrolled slide+notes review makes prioritizing
claims and spotting missing controls faster and more engaging than extended
outline iteration. Keep the outline as the compact reproducibility/evidence
ledger while the talk settles the argument and figures.

Move to `paper-writing` when the user asks for a draft, or when the claims the
paper needs are supported or refuted and talk troubleshooting has settled the
priority order and visuals. That is where one form is chosen; expect it to drop
some of the outline and
to call for more analysis or runs on the rest. Building several forms from
shared sections is sketched but not practiced
([`paper-writing.sketches.md`](paper-writing.sketches.md) § Variants of one
paper). The claims, matrix, and
locators that survive become that topic's evidence-bearing spine and
provenance record. A proposal or outline review uses
[`paper-reviewer`](paper-reviewer.md).

When the paper becomes a built project, move the outline into it
(`git mv papers/<slug>.md papers/<slug>/index.<source-extension>`), so the
history follows and no second copy stays behind. The dashboard marks a paper
that still has both forms.
