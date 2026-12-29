# Paper talks from one Markdown file

> A talk is one `talk.md` beside its paper: headings are beats, pictures and
> tables are on stage, bullets are what the speaker says, and `scripts/talk`
> turns it into one HTML page, to read or to present, and chat Markdown.

Topic: `paper-talk`
Governs: writing, revising, building or reviewing a talk or slide deck about research

What to put in the pictures is in [`slide-visuals`](slide-visuals.md). Ideas
not built yet are in [`gaps/sketches/paper-talk-authoring.md`](../gaps/sketches/paper-talk-authoring.md).

## Advised before-paper troubleshooting step (2026-12-23)

Build and troubleshoot a short slide+notes talk **before** drafting a venue
manuscript or spending a long time iterating in outline prose
([`paper-outline`](paper-outline.md), [`paper-writing`](paper-writing.md)).
When rescuing an over-packed or hard-to-follow draft, leave the manuscript
stale and troubleshoot in `talk.md` + its built page (`talk.html`) first. The talk format's bias toward one-comparison visuals,
concrete specimens, and audience roleplay ("imagine saying this bullet while
showing this slide") surfaces misprioritized claims, buried practical baselines,
and missing controls much faster than prose or outline tables. Use the outline
for the flat evidence/definition ledger, the talk to settle priority and
visuals, and `paper-writing` once the story holds up.

## Decide what the talk says

1. **Write the one sentence a listener should repeat afterwards.** Every main
   beat supports it. A beat that does not is a detour or is cut.
2. **Start from the evidence, not from the paper's prose.** Read the result
   files. A paper section, a run log or an outline gives leads; its order and
   wording were made for a different reader. Recompute each number you say.
3. **Let the interest set the length.** The pilot has one idea, so it is five
   minutes. Do not fill a slot because the slot exists.
4. **Open with a specimen**, such as four real reviews, before any aggregate.
   Say when specimens were picked because they are clear, and follow them with
   the whole set.
5. **Define a coined word on the main path, before the first result that uses
   it.** The pilot said "shrink" on five slides and explained it only in a
   detour, and its first reader could not tell which method was meant. Give the
   word one slide with a worked example; the formula can stay in the detour.
6. **Put the strongest rival on the main path.** If a simpler method wins
   somewhere, say where. An audience forgives a bounded claim, and will find
   the boundary anyway. On new objectives, always report the untouched
   baseline score—even when it obviously fails—to expose metric blindness.
7. **Leave missing evidence visible** as `TBD[...]`, phrased as the test and
   what result would sink the claim. Do not write around it.

The main path asks for trust: it states a result and moves on. That is right
for a talk, provided the details are one level down. A detour holds the
method, the full comparison, the spread over seeds, and the case where the
method loses. Detours are part of the talk. The reading page shows each one
in place, so anyone can inspect them later without the speaker.

The paper and the talk each have their own prose. They share data, evidence
and any figure that suits both.

## The file

```markdown
---
title: "What does the model forget first?"
subtitle: "Finding wrong labels after a model has memorized them"
minutes: 5
---

# Loss finds wrong labels only until they are memorized {#loss-fades}

![Loss ranks a wrong label above a right one 92% of the time after 2
passes, falling to 48% after 15.](figures/loss-fades.svg){#fades}

TBD[Repeat over 10 seeds. The claim fails if loss stays high in most.]{#seeds}

- The usual check is training loss. [A useless score would be a coin flip.]{at="fades.chance"}
- [After two passes, loss works 92% of the time.]{at="fades.early"}
- [After fifteen it is down to 48%.]{at="fades.loss fades.chance"}

<!-- ref: data/auroc_by_epoch.csv; one run, seed 42 -->

## How much to shrink {#how .down}

| Rule | Score |
|:--|--:|
| [Shrink all weights equally]{#equal .row} | 80% |

- [Shrinking everything already gives 80%.]{at="equal"}

<!-- ref: evidence/exp2.json#/epochs/15/summary/uniform/auc -->
```

- `#` is a main beat. `##` with `.down` is a detour from the beat above it.
  Give both an id, and keep ids when you reword or reorder.
- `minutes:` is the time you mean to speak, without questions. See
  [Time and priorities](#time-and-priorities).
- `style:` (optional; `typography:` is an alias) selects a typography preset from
  `~/agents/talk_build/styles/` (default `folio-lf`: Fraunces display, static
  Libre Franklin body/charts/UI, STIX Two Math, static Source Serif 4 notes,
  Source Code Pro mono; `inter` restores the stock Inter baseline), a path to a
  custom JSON/YAML style file, or an inline YAML mapping (`extends:`, `fonts:`,
  `roles:`, and `tones:`, where each font entry takes either a local `file:` or
  a pinned `url:` + `sha256:` cached once and embedded offline, and `roles:` /
  `tones:` accept full replacements or relative/abs deltas such as `weight: "-100"`,
  `size: "-4%"`, `letter_spacing: "+0.004em"`, `color`, `bar`, and `opacity`).
  `talk build --style <name-or-path>` overrides frontmatter for a single build.
- Images, charts, tables, cards, formulas and paragraphs are **on stage**. Bullets are
  **spoken**: the audience never sees them, and each one is one click.
- `[words]{at="target"}` lights a target while those words are said. Several
  targets are separated by spaces. A bullet with no target leaves the picture
  as it was. A list the audience should read goes inside a `:::` block.
- Words, tables, bars and dots are written, not drawn. Color, outline and
  highlight come from classes; see
  [`slide-visuals`](slide-visuals.md#write-it-before-you-draw-it) and the
  specimen, `~/agents/talk_build/specimen/talk.md`, which uses every one.
- A target is a figure (`fades`), a part of an SVG figure (`fades.loss`, from
  `<g id="loss">` in the file), a series or row of a chart (`repair.average`), a span (`[80%]{#equal}`), a card, or a whole table row
  or column when the span has `.row` or `.col`. A target on a whole figure lights all of its parts.
- `at="merged:noisy"` is one cell: the row `merged` in the column `noisy`. It gets
  an outline, and where rows are shown one by one its row lights with it.
  `at="*.merged"` is the part `merged` of every picture on the slide that has one.
- `[words]{at="target" to="after"}` also moves a picture to its state `after`; see
  [Motion](#motion).
- What a bullet names is blurred until that bullet: the words cannot be read,
  though a dot's place or a bar's length can be guessed. So a result cannot be read
  before it is said, and moving the bullet moves the reveal.
- **A picture is not blurred in pieces (2026-12-24).** The one that the first bullet
  is about, or the panels of a `.compare` that it points into together, opens clear,
  so that viewers can begin to read it at once. Bullets then light a part and dim
  the rest a little. Only a second picture, which comes up later, is blurred until
  a bullet first points into it.
- `ahead=blur` or `ahead=dim` decides otherwise, for a slide (`# Title {#id ahead=dim}`)
  or one chart, card or row, which overrules its slide. `blur` hides each part until its
  bullet, and suits a run of bars compared a few at a time. `dim` hides nothing: use it
  where scanning ahead does no harm, such as a table that viewers know how to read.
- Alt text states what the picture shows, with its numbers. It is what `talk
  md` prints and what a screen reader says.
- Math is `\( ... \)` and `\[ ... \]`. Equations are encouraged whenever they
  clarify the mechanism, paired with concrete numbers they produce. Universal
  field notation (expectations, integrals, gradients, means, norms) needs no
  definition unless an unconventional shorthand is used; because audience
  familiarity is uneven, define **problem-specific symbols**—including whether
  they are scalars, vectors, matrices, or sets—a little more explicitly than in
  a dense paper (at least in the speaker notes, and preferably directly on the
  slide). Prefer bolding vectors when not already written in indexed component
  form. Standard accents, hats, and subscripts are fine; keep notation legible
  from the back of a room and gloss it where helpful. The page embeds a math
  font when there is a formula.
- A beat lists its detours under its picture as compact labeled chips (up to
  four plus a `+N more (/)` overflow button opening the Q&A search palette),
  and a detour names its beat above its title. Give every detour on a beat with
  more than two detours an author-chosen short code name via `label="..."`
  (`## How wind chill scales {#wind-chill .down label="Wind"}`); `talk check`
  warns on missing (`missing-detour-label`) or duplicate
  (`duplicate-detour-label`) labels. When `label` is omitted, slides fall back
  to the full title (1–2 detours) or `#id` (>2 detours) with no heuristic
  chopping. Hovering or focusing a chip shows an instant styled tooltip with
  the full title; Reading summaries, `Slides + notes` Details, the speaker
  window, and the Presenter HUD show `code — full title`.
- Names use letters, digits, `-` and `_`, in the talk and in SVG part ids:
  write `fig-loss`, not `fig:loss`.
- An image is a paragraph of its own, in SVG, PNG, JPEG, GIF or WebP. Raw
  HTML and footnotes are refused. A detour is the place for a footnote.

### Time and priorities

Set `minutes:` to the slot less its questions, or, with no slot, to the words
at 140 a minute divided by 0.7: the rest goes to pauses and to looking at the
picture. Left out, the page uses that figure and `check` prints it. The speaker
can type another in the speaker's window, which adds `&minutes=10` to the address.

`{#id priority=2}` on a heading says what to give up when time is short:

| Priority | On a main beat | On a detour |
|---|---|---|
| none | always said, the same as 1 | shown only when somebody asks, and not in the time |
| 1 | always said | planned: it counts in the time |
| 2 | can be cut | planned, can be cut |
| 3 | is cut first | planned, is cut first |

- Give 2 or 3 to every beat that the one sentence survives without, and check
  that the beats left still make the argument. `check` states the time with
  every cut taken. That version should fit when a session runs late.
- A cut beat takes its detours with it.
- `→` never enters a detour by itself, planned or not; ↓ does. A detour you
  always show is a main beat.

### Tooltips

`[Weak recognizer]{tip="Transcripts we replaced with a small model's output."}`
explains the words on pointing or tapping, on any slide and in the reading
page; it sits beside other marks, as in `{#weak .col .bars tip="..."}`. It works
in any table cell, and on any words in brackets.

- **Give one to every column and row label that the notes do not explain**, column
  heads first. Say what the thing is and how it was made or labeled.
- Where rows and columns could be taken for the same kind of thing, such as a
  recognizer that made the errors and one that finds them, the tips say which
  is which.
- A listener in the room never sees a tip. What they need goes in a note.
- `talk md` lists the tips under the table. Paper does not show them.

### Charts

Bars, lines and dots are written as numbers, and `talk` draws them. The type,
spacing, colors and labels are already settled, and a better look later
reaches every talk. The keys and when to use which form are in
[`slide-visuals`](slide-visuals.md#charts-from-numbers).

````markdown
```{#repair .chart}
form: lines
title: Error rate as training goes on
alt: Averaging then repairing reaches 18.0% in 1,000 steps; joint training 20.5% in 3,000.
unit: "%"
x: Training steps
series:
  - {id: joint, name: Joint training, role: rival, points: {500: 27.6, 3000: 20.5}}
  - {id: average, name: "Average, then repair", role: focus, points: {0: 30.6, 1000: 18.0}}
reference: {id: separate, name: Separate models, value: 16.4}
```
````

Two or three pictures that must be seen at once go in `::: {.compare}`
([`slide-visuals`](slide-visuals.md#side-by-side)).

### Motion

Use state transitions (`states:`, `from=previous`, `.d2` `steps:`,
`::: {.magic-move}`) generously wherever a before→after change, ablation climb,
or mechanism step carries the point. A picture moves only when a note says so;
`talk check` flags `much-motion` only above 6 moving slides.

Charts (`bars`, `dots`, `dumbbell`, `slope`, `stacked`, `pareto`, `waterfall`,
and `lines` including range bands) name their later states. Each says what
changes from the state before it, and `order` moves the rows:

````markdown
```{#rate .chart}
form: bars
rows: [{id: a, name: Dialects, value: 8.1}, {id: b, name: Strangers, value: 48.5}]
states:
  repaired: {a: 7.2, b: 18.0}
  sorted: {order: [b, a]}
```

- [Averaging fails on strangers, at 48.5%.]{at="rate"}
- [Training takes that to 18%.]{at="rate" to="repaired"}
````

**A row can come from the row before it.** With `from=previous` on a slide or a chart
(`# Title {#id from=previous}`), each newly named row starts as a copy of the one
named before, then slides to its place while its bar takes its own length. The eye
is carried along the column it has to compare. Two rows in a note come from the two
in the note before, in order. `[Merged]{#merged .row from=stock}` names one source.
It works for the rows of a table, and of `bars` and `dots` charts without `states`;
those rows are blurred until they arrive. It has to be asked for, because a bar that
turns into another says that one thing became the next: right for the steps of a
recipe or doses of one treatment, wrong for rival methods.

While a picture moves, a number that changes is not shown, since no value between
was measured. It goes at the start, and the new one comes at the end. In a table
column without bars the old number travels and turns into the new one on arrival.

Anything else, flat or in space, is a **scene**: a module that returns the picture
as SVG for any position, and names the positions a note can move to. It is an
image in the talk, `![What it shows.](figures/tilt.scene.js){#tilt}`.

```js
export const states = { above: { tilt: 90 }, side: { tilt: 14 } };
export const seconds = 1.6; // 0.8 unless said
export default ({ tilt }) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 660">…</svg>`;
```

- A scene is a program: every `talk` command runs it, and what it imports, with
  your own permissions. Read a scene from someone else before you check their talk.
- It changes marks by their attributes and words. Its `<style>`, if it has one, stays
  the same in every state.
- `to="after"` moves every picture on the slide that has a state `after`, which suits
  charts side by side; `to="rate.after"` moves only `rate`.
- The first state shows until a note moves it. The slide shows the state that the
  notes so far lead to, however it was reached: a step plays the move, a step back
  plays it backwards, and a jump shows where it ends, as does an address.
- Reading opens on the last state, and moves to a note's state when the note is
  pointed at or stepped to. Print and pages without scripts keep the last one, so
  that has to be the one worth keeping. A chart marks where each value began; a scene
  draws such a mark itself. A viewer who asked for reduced motion sees no moves, only
  the states.
- Relaxed `reconcile()` automatically aligns dynamic SVG trees across states by
  fading entering and exiting elements (with staged `exit → move → enter`
  timing when moves and fades combine), so scenes and `.d2` `steps:` can add or
  retire elements cleanly without manual hidden placeholders everywhere. For
  the same position a scene must return the same picture.
- The build draws every position, 30 a second, so the page holds no code of the
  scene. A cloud of 300 points over two moves adds about 200 kB.

### Evidence

`<!-- ref: locator; locator or note -->` (`ref:`, `refs:`, `run:`, `runs:`)
uses the canonical syntax of [`claim-provenance`](claim-provenance.md), plus
`# ref: ...` comments inside YAML `.chart` blocks and two talk additions: a
JSON pointer after the path (`results.json#/epochs/15/auc`) and a `ref`
attribute on a span (`[80%]{ref="results.json#/..."}`). At build time,
`talk_build` resolves locators locally using `scripts/claim-refs` rules
(`.meta.json`, `.meta.md`, `runs/aim/` records, ancestor `evidence/` dirs) into
canonical provenance levels (`run-record`, `meta-md`, `no-producer`,
`record-missing`, `unresolved`, `ambiguous`, `no-locator`).

Keep the boundary between detours and riders crisp:

- **Live Q&A depth** (method details, seed spread, failure cases, backup
  slides) stays a `.down` detour inside `talk.md`.
- **Audit and reviewer detail cut from the talk** (trimmed columns/ablations,
  exact commands, commit SHAs, reproduction notes) goes in sibling
  `talk.repro.md` and `talk.trims.md` riders (auto-discovered beside `talk.md`).

Raw `<!-- ref: ... -->` comments never appear in `<main id="ui-read">`. By
default, resolved provenance and riders feed the top-bar **Review** mode
(hover popovers + click-to-Evidence, off by default and suppressed in
presenting/print) and the **Evidence** view. For externally shared copies where
embedded provenance must be omitted completely, build with `--public`.

## The loop

```bash
scripts/talk check TALK_DIR             # slide/note lints, TBDs, speaking time
scripts/claim-refs check TALK_DIR       # canonical provenance audit
scripts/talk md TALK_DIR --beat loss-fades   # one beat, for review in chat
scripts/talk build TALK_DIR             # _build/talk.html, one file with every view
scripts/talk build --public TALK_DIR    # redact embedded provenance/repro/trims
scripts/talk shots TALK_DIR             # browser overflow check + per-click QA PNGs
scripts/talk watch TALK_DIR             # rebuild on every change
```

1. Write the beats and notes with `check` until it reports no errors. Read the
   warnings too: `drawn-words` names a figure to write instead of draw.
2. Run `shots` and **look at the images**, at least the first and last click of
   each beat. `shots` reports text that leaves the slide or its figure, and a picture
   that the reading view cannot hold in windows from 1440 to 375 px wide. It
   cannot see a missing glyph, a result shown too early, or a title that
   jumps. The pilot had all three, and `check` passed.
3. Show the user `_build/talk.html`: `ya-artifact grant --no-commentary` opens
   it in YA, and `build` itself states the file's project path. In your message
   cite that path, not the artifact URL. Quote changed beats with `talk md`.
4. Rebuild figures from their data script whenever the data changes, then
   search the notes and alt text for the old numbers.

Speaking time assumes 140 words a minute over the main beats and the detours
that have a priority. Leave room for pauses: the pilot's 3.5 minutes of words
fill a 5-minute slot.

## The page

`talk.html` is one file that works with no network. A bar at the top switches
views, `×` hides it and `☰` brings it back. The address records the view and
the place, so one link can open any of them:

| View | Address | For |
|---|---|---|
| Reading | `talk.html#beat` | readers: each picture beside its notes, detours folded in place; also prints, and works without scripts |
| Slides + notes | `talk.html?view=slides#beat.3` | readers who want the talk's pace, and rehearsing |
| Every click | `talk.html?view=clicks` | authors checking what shows at each note |
| Evidence | `talk.html?view=evidence` | auditing `ref:` citations, provenance levels, `talk.repro.md`, `talk.trims.md`, `TBD`, and `[?]` hypotheses by beat |
| Presenter | `talk.html?view=presenter` | sandbox-safe in-tab Presenter HUD (`P` key) with 16:9 scaled current/next slides, full detour tray, and script |

Add `&nav=off` to hide the bar and `&notes=off` to hide the notes. In the
slides, → or Space goes on, ← goes back, ↓ and ↑ step through every note and
detour in order, Shift → goes to the next slide, `n` toggles the notes. Going
on from the last note of a detour returns to where the talk was. Scrolling the right-side notes column in
`Slides + notes` advances the active slide/step to the bottommost visible note
for fast proofreading, while keyboard `→`/`←` and direct note clicks remain
authoritative.

- **Q&A search palette (`/` or `Cmd/Ctrl+K`, or `Jump (/)`):** searches all
  slides, detours, notes, tooltips, and canonical provenance entries offline
  with stopword-stripping weighted ranking (`"what about arctic"` and `"wind"` hit
  the target detour immediately). `Enter` jumps and pushes `{beat, click, view}`
  onto a return stack (`Alt+←` or the floating `← Back to: <beat>` pill returns
  without disturbing pace tracking); `Tab` previews privately in the Presenter
  HUD without changing the audience screen.
- **3-mode `Spotlight` (`Full` → `50%` → `Off`, `?spotlight=soft|off`):**
  affects **only** defocus/blur and read-ahead dimming (`Full`: default blur +
  dimming; `50%`: blur off, dimming contrast halved so active focus stays clear
  while skimming ahead; `Off`: blur off and dimming off at full legibility).
  Step transitions and info-bearing animations always run normally. Suppressed
  automatically in presenting (`bare`) and print.
- **Review mode (`Review`, `?review=on`):** off by default and hidden when
  presenting or printing; hovering backed beats/charts/tables shows resolved
  `ref:` locators, provenance level, commit/command, and linked `.repro.md` /
  `.trims.md` detail, and clicking jumps straight to the Evidence view.

In the reading page, → and ← step through the notes and light what each is
about, as pointing does. They pass over closed details; from inside an open one
they go on through the other details of its slide, opening each, and come out
at the next slide's first note, or going back at the slide's own last note. Tab
goes to the next detail and Enter opens it. Both
go on from the last note pointed at or stepped to, or from what is on screen
once that has scrolled away.

**Present** (or `S`) opens the speaker's window, and leaves this one bare for the
projector; either window moves both. The speaker sees:

- the slide on screen and the next click;
- every note in order, with those said and those to come dimmed. The wheel
  scrolls ahead without moving the talk, and a click on a note goes there;
- the pace, under the slides and with no seconds: a bar for how much is said, a
  mark for where the clock is, and "On pace" or about how many minutes off. The
  target time is spread over the planned notes by their words, and the clock
  starts at the first step. Going back for a question loses nothing, and
  closing the window does not stop the clock; "Restart clock" begins a new run;
- when behind, which beats to skip, by priority. Shift → passes them.

In popup-blocked viewers (such as the YA artifact viewer), **Present** falls
back automatically to the sandbox-safe in-tab **Presenter** HUD
(`?view=presenter`, `P` key) with 16:9 scaled current/next previews, full detour
chip tray, and an `All detours` script toggle (also available in the popup
speaker window). Any two manually opened tabs of the same `talk.html` sync
bidirectionally over `BroadcastChannel` (with `localStorage` fallback on
`file://`).

The slides are played by the reveal.js inside the installed Quarto (MIT).

## Writing the notes

- One bullet is one breath and one thing to look at. `check` warns above 45
  words; split there.
- Say what the picture means. The title already says what it is.
- Say no number the slide does not show. `check` warns about percentages; look
  for the rest yourself. If a result is worth saying, give it a row or a mark.
- Write for the ear: "loss gets it right 92% of the time" rather than "an
  AUROC of 0.92". Name the metric in a detour. Build speaker notes in short
  spoken-register SVO sentences made for live paraphrase, not nested clauses.
- **Cold-reader literal-naming pass:** strip internal codenames (`add8`, `W1`,
  `v2`, `si+sq`), gloss external datasets once, name mechanisms literally (do
  not call an additive bias a "gate" or wrong-direction filtering "ungated"),
  and reserve `anchor`/`core` for subset comparisons.
- **Precision, byte units, and pilot scope:** match numeric precision to
  uncertainty (drop trailing digits beyond uncertainty or beside `CI incl. 0`;
  `talk check` warns on `inconsistent-decimals` within table columns), pick one
  byte-unit convention deck-wide (if using informal binary `GB` on slides,
  state it once on Slide 1; `talk check` warns on `mixed-byte-units`), and
  never split unsaturated intermediate pilots into separate claims.
- **Plain direct speech — no wordplay or `"Do X, and [Y]"` clichés (2026-12-24):**
  Listeners get one pass in real time and cannot rewind to catch clever
  wordplay or unglossed foreign-language references (e.g., calling an
  untranslated Swedish clip *"a churchyard turns into gibberish"* when no
  English gloss appears on the slide). Avoid overused imperative punchlines
  (*"Do X, and [cutesy/dramatic outcome]"*); state condition and outcome
  directly in plain indicative prose.
- **Name quantities and failures plainly (2026-12-24):** Say *regression*,
  *WER rise*, or *forgetting* for unguarded capacity loss or bad output rather
  than vague *"drift"*. Always pair bounds with their metric (*"within +0.18
  WER"*, never bare *"at +0.18 max"*), and cut routine verification or filler
  words (*"Hashing live weights shows..."*, filler *"exact"*) unless the
  method itself is the claim.
- **Devising hypotheses (`[?]`) and germinating quick tests (2026-12-24):**
  Unmarked speaker notes should by default be supported by runs or be
  overwhelmingly standard field folklore. Beyond that, speaker notes are
  encouraged to include speculative mechanistic links and "just-so"
  explanations as cognitive-map helpers and mnemonics for speaker and audience
  — stated directly and assertively rather than buried in tentative
  open-questions prose as in a paper. Tag those lines compactly with `[?]`
  (or `[hyp]`), typed as is at the start of the bullet, instead of verbose verbatim disclaimers ("My guess is…"); the
  speaker can voice a `[?]` line naturally without cluttering the notes. Treat
  every `[?]` as a seed for cheap, effective follow-up runs that can confirm
  or disconfirm it even partially before paper freeze.
- Titles are full claims a listener could disagree with.
