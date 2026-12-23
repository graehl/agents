# Paper outline — evidence

## 2026-12-20 — origin: the hybrid-transcript-repair outline in `~/draft`

graehl asked a 4-neon session to "open a paper (don't overwrite it, many
results to come)" after a promising transcript-repair result. The file,
`research/speech-recognition/papers/hybrid-transcript-repair.md` in `~/draft`
(first revision 59ff6858e, reviewed at 0ed149f1c), was labelled a working
draft. graehl's position, which this topic encodes:

- such a file is an "outline" or "seed", not a draft, because most of the work
  and analysis is still to come ("seed" is already a proposal-card status in
  `paper-drafting`, so the topic uses "outline");
- even without fully specified data and runs, "the important ideas to be
  demonstrated should be clearly specified";
- "you have to (even in an outline) define your terms + lay out
  (outline/takeaways is fine provided your peer could read and repro)";
- it is not yet polished for human readers; the aim is a more effective drive
  toward a well-evidenced, well-explored, useful submission. His model: most
  papers will be read by agents, human readers need more help in the interim,
  and a smooth reproducible source release reduces the detail owed.

Correction (graehl, same day, to my first draft of this topic): the reader is
a peer agent "but it's also me; i need a sensible view since i work on
multiple threads and may need to check in (view outline diffs etc)". The peer
operates in the project with its `GLOSSARY` and `PROGRAM` files open, so my
review complaint that project terms such as ER3 were undefined was wrong for
an outline. Definitions are owed for what the work coins, not for project
vocabulary.

Decisions (graehl, same day): standalone topic; an outline may skip the
proposal card; he will usually say "paper outline", and "open a paper" should
pass through the outline phase first.

What the review of that file found, each mapped to a required part:

- `T1 ≈ T2` (the gate behind the best result) was defined only in a separate
  SOP, and the method section still described the earlier version →
  Definitions, Method as current.
- The v1 → v2 comparison changed the gate and one teacher model together →
  Method as current (confound flag).
- On one benchmark the repaired transcripts scored 12.35% WER against 10.96%
  for the unrepaired input; the text reported only the CER gain, and bolded
  rows contained per-class regressions → Takeaways.
- The bracketing idea had no ablation against the same adjudicator given
  unbracketed inputs; that comparison sat in a backfill table → Evidence
  matrix (central-idea ablation row from the first revision).
- A no-teacher control recovered three of four defect classes, while the text
  concluded "no memorization" overall → Alternative explanations.
- Ratios such as "5.2× better" rested on 40 clips, 10 per class → Takeaways
  (N and small-N rule).
- The defect-injection procedure was unspecified → Evidence matrix
  (constructed data).
- "Do Not Overwrite" became a section heading and the file grew by appending
  → Updating an outline.

My reading of the cause, not graehl's statement: the `paper-writing` rule that
a skeleton "still begins with an abstract" was the only outline-stage
instruction, and it rewards a fluent results-dense abstract over a claim
structure. The abstract rule now limits an outline's abstract to a few plain
sentences taken from its claims.

Trace simulation before commit:

- "Open a paper" on a fresh result: the Governs row fires and the outline
  starts from claims; passes.
- A paper with complete evidence where the user asks for a draft (the
  weak7 meeting draft): § When a paper is an outline and § Leaving the outline
  phase send it to `paper-writing`; passes.
- Unresolved: the mandatory-reread registry trigger "before continuing a
  selected research paper" also matches an outline update, so the
  `paper-writing` packet's cold-reader prose rules load while this topic says
  the outline is not yet human-reader prose. This topic states the precedence
  only by describing the outline's reader; watch for outlines drifting back
  toward polish.

Untested: no outline has yet been written under this topic.

## 2026-12-20 — result tables as flat database tables

The §3.3 table of the same outline held two benchmarks (FLEURS `cy`, then
spontaneous `btb-40`) in one grid, the second introduced by a bold label in
the first column, with one row packing two teachers as `28.52% / 57.74%`.
graehl initially took the second block's Protocol 3 rows as measured on the
first block's data, and suspected my review had done the same. His advice,
now in the Evidence matrix part: "separate tables for separate conditions or
at least a thick separator for the new condition or a different column for
different task/eval", and "presentation akin to a (some normal form or just
flat) db table would seem appropriate for keeping it clear for agents".

## 2026-12-20 — run scripts beside the outline

The scripts behind the same outline's synthetic-defect benchmarks were not
committed anywhere in `~/draft`, so a reviewer could not check whether two
rows of one table were scored on the same clips. graehl: outline authoring
"can advise that scripts used for runs could be committed in a subdir related
to the outline path". The `<paper-slug>/scripts/` location is my choice,
picked because `paper-drafting` later relocates the outline into that
directory; it is advice, and a project's own placement rule wins.

## 2026-12-20 — outlines listed with papers; "skeleton" defined

graehl wants an outline to show in the project browser. The program dashboard
already listed `papers/<slug>.md` in a separate "Paper skeletons" list; he
chose to drop that section and define "skeleton" as "an extremely bare
'outline'", reasoning that "the info value of an outline form paper that is
fleshed out is roughly the same as a polished for human reader paper", except
that polishing "triggers more analysis+runs due to the forcing function of
having to really make sense to me, i.e. impact is mainly review/understanding
driven". Outlines are now paper records in `program_view.py`, listed with the
built papers and on the papers page with their open-`TBD` count.

## 2026-12-20 — two tweaks from the authoring session, softened

The 4-neon session that rewrote the transcript-repair outline under this topic
asked for two additions: remove `papers/<slug>.md` when promoting to
`papers/<slug>/index.qmd` (the `gla-fusion-lm` double listing), and keep a
refuted claim's wording intact with the replacement appended as a new claim,
to avoid HARKing (hypothesizing after the results are known) when a central
mechanism is replaced, as happened that day when bracketing lost to the
unbracketed arm. I proposed a stricter form of the second: freeze a claim's
wording once any result bears on it. graehl: "hard rules lead to unwieldy
results", and then "soften your 'rule' idea. we have the git history". The
topic now asks only for a short note of the earlier prediction beside the
replacing claim and leaves the wording trail to git; the duplicate is caught
by the dashboard instead of by a rule. He added that such a note can stay
"for some time", since "the *narrative* of discovery is possibly something
that will be preserved even in a final paper".

## 2026-12-20 — an outline is form-neutral

My first version had the outline header name "the governing form", and a
later line leaned toward a narrative of discovery. graehl: narrative "is just
one organization"; result-first ("lead with the reason to care") is another,
used in the submitted PII tagging paper in `~/draft`; and the "outline simply
should prepare support for all plausible paper forms... generally putting a
submission in a form involves some winnowing and deepening". The header now
lists plausible forms, and the single governing form is chosen on leaving the
outline phase.

Contributing-model: fable-5.2

## 2026-12-23 — talk-first troubleshooting before venue drafting

Contributing-model: 4-neon-high

On `~/draft/research/loo-unlearn-filter/`, compressing a continually grown long
paper (`index.qmd`, anchored on a genuine shrinking finding) straight into a
4-page Interspeech submission (`_interspeech.qmd`) produced a poorly
prioritized, hard-to-follow manuscript. Switching to talk preparation
(`talk/talk.md` + unrolled slide+notes review, leaving the draft stale) was far
more effective at surfacing priority, weak baselines, missing controls, and
visual clarity than prolonged outline or draft prose editing. `paper-outline`,
`paper-writing`, and `paper-talk` now advise using a short slide+notes talk as
the step between a working outline (kept as the compact evidence/definition
ledger) and venue drafting. Full incident analysis and the untested hypothesis
about autonomous agent-only talk troubleshooting are recorded in
[`paper-talk.evidence.md`](paper-talk.evidence.md).
