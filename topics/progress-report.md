# Progress report

> A progress report (research progress report) is a dated installment in a
> project's `research/` stream for colleagues from last Monday's meeting:
> discussion and mild publicity with visual/typographic anchors worth
> scrolling through and narrating, without repeating global context.

Topic: progress-report
Governs: writing a dated research progress report

## Reader model (graehl, 2026-12-09)

Follow [`technical-writing`](technical-writing.md) for evidence-separation,
display, and whole-document revision discipline. Follow
[`research-writing`](research-writing.md) for prior art that changes a current
interpretation, baseline, decision, or publication claim; link the fuller
survey or paper instead of copying its bibliography.

Write for **last Monday's meeting**: colleagues already in the room across the
group's active programs. The purpose is **discussion and mild publicity**—to
surface what moved, what surprised us, what is up for debate, and what peers on
neighboring threads can reuse. Consequences:

- **Do not repeat global context.** Colleagues already know the group's broad
  mission, product shell, and standing metrics from last Monday; never spend
  the opening re-explaining the overall program or app every week. Open with
  `follows <previous-report>`, a brief legend only for newly introduced terms
  or metric directions (`↓` / `↑`), and jump straight into the week's deltas.
- **Give the room something interesting to look at while scrolling and
  narrating.** As with [`handout-writing`](handout-writing.md), build a real
  visual spine: crisp typographic anchors (claim-bearing headings, compact
  callout/takeaway lines), embedded graphs and diagrams, representative
  input/output or failure examples, and scannable results tables. We scroll
  through the report live and talk over it—walls of prose defeat the meeting.
- **Budget for a ~45-minute meeting (≤ 8 pages, preferably shorter).**
  Multiple research programs may append deltas to the shared
  `research/progress-YYYY-MM-DD.md` draft during the week; schedule an
  **early Monday morning cleanup and audience-polish pass** before the meeting
  to trim to length, merge overlapping updates, remove stale `[TBD]` stubs,
  and verify all displays.
- **Define every acronym, codename, and internal term at first use.** Never
  assume the narrator or colleagues remember what a shorthand, metric, recipe,
  split label, or run codename means (`ER3`, `GLA`, `MX24`, `CPT`, `biattn`,
  `all18`, `WeakN`, etc.). Spell out or gloss each one inline on first mention
  (or via a short inline footnote/key) so the narrator can explain it cleanly
  on the spot without digging into git.
- **Conclusions stay legible without digging into git.** Links to papers,
  topic docs, and run artifacts are optional depth, never required to follow
  the table or takeaway.
- **Polish is unimportant during mid-week drafting; legibility, defined terms,
  and discussion value are paramount by Monday morning.**

## Generate by reconciling the previous report

Read the immediately preceding progress report in full, then inspect what was
actually done since through the relevant working documents, research log, run
records, result tables, and decisions. Enumerate every thread the previous
report left active or planned and account for each one in the new report. Add
new threads only when work since the previous report made them
decision-relevant.

For the first report, use the program's starting state and original plan as the
prior frontier and state that no earlier installment exists.

This is a reconciliation, not transcription. The previous report supplies the
promised frontier; current evidence says what advanced, changed, stalled, or
disappeared. Do not silently drop an old active/planned item because another
thread became more interesting.

## Opening and thread delta shape

Open with a `follows <previous-report>` pointer, a one-line metrics/new-terms
legend (only for directions or terms not already shared last week), and an
at-a-glance **Headline deltas** table or visual anchor so the room sees the
week's movement in 15 seconds. Skip any global refresher re-stating the whole
program; link a program charter or prior handout if a newcomer wants background.

The body is delta- and discussion-oriented: organize by program or shared theme
so coordinated work across threads is visible. It is still a curated report,
not a raw log. Include chronology only when it changes evidence,
interpretation, or plan; move routine run status and debugging elsewhere.

Give each continuing thread a compact delta shape:

```markdown
## <claim-bearing thread heading>

Previously: <one-sentence anchor of where this thread stood last Monday>
Now: <new evidence and what changed, with caveats first>
<inline figure, diagram, results table, or concrete example to narrate over>
Planned: <next action, cost/likelihood when material, and
          pursue | hold | park | wrapped verdict>
```

Keep `Previously:` to one concrete sentence anchoring the delta (not
"unchanged" and not a full historical recap).

For every prior active/planned thread, use one of these dispositions:

- continuing — `Now:` plus `Planned:` as above;
- deliberately parked — `Tabled because: <decision and reason>`; or
- deferred without a firm table decision — `Maybe next time: <credible revisit
  condition or timing, plus an honest likelihood/intention>`.

These are alternative successors to `Previously:`. Do not write `Now: nothing
done` followed by `Planned: nothing`; use `Tabled because:` or `Maybe next
time:` to communicate the actual disposition.

A newly opened thread may use `Previously: Not in the prior report; <why it
opened now>`. Routine chronology still belongs in the research log.

A final `## Detailed narrative and raw results` section is allowed for fuller
chronology, supporting tables, and additional examples. Keep the strongest
self-describing table or representative input/output example inline in the
thread when it efficiently explains `Now:`; do not make the reader search a
long final dump to discover the evidence behind the delta.

When several deltas coalesce into a candidate publication claim, consult
[`paper-writing`](paper-writing.md) for the form-led claim and evidence spine.
The report can preview that paper case while retaining its own dated-stream
contract.

## Scanability, visual anchors, and live narration

Assume the report is **scrolled through and narrated live** in a meeting, and
skimmed afterward. Typographic anchors, figures, diagrams, tables, and bold
cells carry the room; prose supplies the speaking notes and caveats. Concretely:

- **Visual anchors welcome:** Embed or reference existing paper/experiment
  graphs (SVG/PNG), lightweight architecture/pipeline diagrams (Mermaid or
  SVG), and concrete input/output or error examples whenever they give
  colleagues something sharper to look at than prose.
- Every major results claim appears in a **results table**, not only in prose.
  Bold the runs/conditions that are **new since last Monday** — the bolded
  cells are the stream's visual record of weekly movement.
- Apply the self-decoding display contract from `technical-writing`; emphasize
  what is new without making the prior baseline visually disappear.
- A colleague glancing only at headings, figures/diagrams, tables, and bolded
  text must still recover the conclusions, discussion prompts, and triage
  verdicts.

## Fan-out results: one small table per technique (graehl, 2026-12-21)

When a thread applies a sequence of interventions to several parallel
instances (languages, domains, model sizes), do not build one wide table
with a row per instance and prose in the cells. A cell holding a model
name, two metrics, an arrow, and a caveat wraps to ten lines in the
rendered page and cannot be scanned while someone is talking. Present a
ladder instead:

- **Columns are the instances** under their short codes (two-letter
  language codes). **Rows are `<technique codename> <metric>`.** A cell is
  one plain number: a delta or an absolute value, with the table saying
  once which it is, which direction is better, and what an empty mark
  means.
- **One technique per table.** Under it, two to four bullets explain or
  demonstrate the intervention: the eval sets behind the columns, the one
  before/after pair worth saying aloud, and why an instance is missing.
  Model names, corpus sizes, and caveats go in these bullets, never in a
  cell.
- **Separate techniques with a horizontal rule or subheading.** The next
  table repeats the earlier technique rows above its new bold row, so the
  room sees the accumulated effect without scrolling back.
- **No status, "published", or history columns.** Disposition belongs in
  the `Planned:` line or a one-line queue under the ladder.
- **Close with the shipped configuration** per instance: the headline
  error metrics plus the cost metric (RTF, latency, size). When an optional
  component is routinely reported both ways (with and without the language
  model), the shipped table shows the shipped setting, and one following
  table shows what dropping the component saves in cost and adds in error.

Use the metric the room uses. An internal product composite retired from
papers is still the right row label here. When that metric exists for only
some rows, show the denser metric in the ladder and say so instead of
leaving most cells empty.

Specimen: § 1 "Per-language ASR data-cleaning & CPT ladder" of
`~/draft/research/progress-2026-12-21.md` (commit `7a6da4a6e`), which
replaced a seven-column, eight-row tracker of this kind.

## Self-contained terms (export targets)

Reports get pasted into Confluence, emailed, and printed; repo-relative
links do not resolve there. Anything load-bearing lives in the document
itself:

- A named enumeration referenced by number ("rung 4", "stage 2",
  "tier 1") requires a defining table in an appendix of the same
  document, with in-document anchor links from the references. A
  `topics/` link may supplement the appendix, never substitute for it.
- Project coinages ("the single-knob law", recipe or metric nicknames)
  get a definition at first use: a clickable footnote or a brief
  parenthetical. The first-use gloss rule above is the floor; coinages
  recurring across sections deserve the footnote form so a scanner
  landing mid-document is not stranded.

## Multi-program accumulation and Monday polish

During the week, different programs may add their own sections or update
`[TBD]` cells in the shared `research/progress-YYYY-MM-DD.md` working draft.
Before Monday's ~45-minute meeting, run a dedicated early-Monday cleanup pass:

1. Trim or fold verbose tables/details so the full document stays at **≤ 8
   printed pages (preferably shorter)**.
2. Sweep every acronym, codename, split label, and recipe name to confirm it is
   defined at first use.
3. Resolve or drop `[TBD]` placeholders and verify every embedded figure or
   diagram renders cleanly.

Once disseminated, an installment is frozen. Commit it verbatim; never revise
it afterward. Corrections and retractions go in the next installment.

## Stream contract (cumulative context)

Each report builds directly on last Monday's meeting and prior installments:

- Do not re-derive prior conclusions or repeat global project context; link
  older reports, topic docs, and papers for depth.
- Open with `follows <previous-report>` so the stream order is explicit.

File naming: `research/<program>/progress-YYYY-MM-DD.md` in the project repo,
in the program the report covers, or `research/progress-YYYY-MM-DD.md` for a
report spanning programs; the date in the name is the report's date
([project-directory](project-directory.md)).

## Content emphasis

- **Plan changes, not run status.** Every continuing thread ends with the
  `Planned:` decision, not a number dump. Live run state belongs in run metadata
  and logs, not here.
- **Explicit triage.** `Planned:` names the next concrete cell (experiment or
  deliverable), its cost, the probability it yields something worth keeping,
  and a pursue / hold / wrapped verdict. `Tabled because:` records a park;
  `Maybe next time:` makes a noncommittal deferral equally visible. A summary
  table at the end may recap all four triage states. Rationale: a large-scope
  program must
  deliberately neglect lesser curiosities unless they are cheap or close to
  a nicely tied-up (even if small) paper-ready finding; the report is where
  that neglect is made explicit and accountable rather than implicit drift.
- **Surface relationships.** Writing the report is itself the triage
  exercise: look across threads for shared shapes, combinations, and
  candidate unifying claims that no single thread shows alone. Name them.
- **Reframe negatives.** A "number didn't go up" result is often worth
  restating as a claimable finding ("what scale/setup is *required* for
  X?"). The report is the place to catch thinking that stopped too soon.
- **Caveats lead.** When a result is underpowered, circular, or a
  prompt-selection lead rather than a quality claim, say so before the
  numbers, not after — this stream is consumed by people who will quote it.

## Rationale

Three forces motivate the form. First, the consuming audience reads
conclusions, not repos: anything load-bearing that lives only in run
metadata or topic docs is invisible to them. Second, periodic forced
synthesis surfaces cross-thread relationships and stalls that day-to-day
run management hides. Third, explicit per-thread triage with costs and
likelihoods is the mechanism that keeps a large-scope exploratory program
from accumulating half-pursued curiosities.

Prototyped as `research/progress-2026-05-18/-06-01/-06-10.md` in the MT
conditioned-diversity branch; the 06-10 instalment is the first carrying
the full triage-table form.
