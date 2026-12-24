# Paper talks from one Markdown file

> A talk is one `talk.md` beside its paper: headings are beats, pictures and
> tables are on stage, bullets are what the speaker says, and `scripts/talk`
> turns it into a click-through stage, a reading page and chat Markdown.

Topic: `paper-talk`
Governs: writing, revising, building or reviewing a talk or slide deck about research

What to put in the pictures is in [`slide-visuals`](slide-visuals.md). Ideas
not built yet are in [`gaps/sketches/paper-talk-authoring.md`](../gaps/sketches/paper-talk-authoring.md).

## Advised before-paper troubleshooting step (2026-12-23)

Build and troubleshoot a short slide+notes talk **before** drafting a venue
manuscript or spending a long time iterating in outline prose
([`paper-outline`](paper-outline.md), [`paper-writing`](paper-writing.md)).
When rescuing an over-packed or hard-to-follow draft, leave the manuscript
stale and troubleshoot in `talk.md` + its unrolled review view (`steps.html` /
`talk.html`) first. The talk format's bias toward one-comparison visuals,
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
   the boundary anyway.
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
- Images, tables, formulas and paragraphs are **on stage**. Bullets are
  **spoken**: the audience never sees them, and each one is one click.
- `[words]{at="target"}` lights a target while those words are said. Several
  targets are separated by spaces. A bullet with no target leaves the picture
  as it was.
- A target is a figure (`fades`), a part of an SVG figure (`fades.loss`, from
  `<g id="loss">` in the file), a span (`[80%]{#equal}`), or a whole table row
  when the span has `.row`. A target on a whole figure lights all of its parts.
- What a bullet names is hidden until that bullet. So a result cannot be read
  before it is said, and moving the bullet moves the reveal.
- Alt text states what the picture shows, with its numbers. It is what `talk
  md` prints and what a screen reader says.
- Math is `\( ... \)` and `\[ ... \]`. Both pages embed a math font when there is
  a formula. Prefer a word subscript to an accent or a prime, which are hard to
  see from the back of a room: \(v_{\text{typical}}\), not \(\tilde v\). A
  formula alone is a poor slide; pair it with numbers it produces.
- A beat lists its detours under its picture, and a detour names its beat above
  its title. Both are links, on the stage and in the notes.
- Names use letters, digits, `-` and `_`, in the talk and in SVG part ids:
  write `fig-loss`, not `fig:loss`.
- An image is a paragraph of its own, in SVG, PNG, JPEG, GIF or WebP. Raw
  HTML and footnotes are refused. A detour is the place for a footnote.

### Evidence

`<!-- ref: locator; locator or note -->` uses the syntax of paper sections
([`claim-provenance`](claim-provenance.md)). Two additions suit talks: a JSON
pointer after the path (`results.json#/epochs/15/auc`), and a `ref` attribute
on a span for a single number (`[80%]{ref="results.json#/..."}`). Paths are
relative to the talk or to the paper's directory. Put the reference on the
beat that says the number, and note anything a reader would otherwise assume
wrongly, such as "one seed". The comments stay in the source; no built page
contains them. Nothing checks that a locator resolves yet.

## The loop

```bash
scripts/talk check TALK_DIR    # errors, warnings, open TBDs, speaking time
scripts/talk md TALK_DIR --beat loss-fades   # one beat, for review in chat
scripts/talk build TALK_DIR    # _build/{talk,steps,stage}.html (pure HTML/SVG)
scripts/talk shots TALK_DIR    # browser overflow check + per-click QA PNGs
scripts/talk watch TALK_DIR    # rebuild on every change
```

1. Write the beats and notes with `check` until it reports no errors.
2. Run `shots` and **look at the images**, at least the first and last click of
   each beat. `shots` reports text that leaves the slide or its figure. It
   cannot see a missing glyph, a result shown too early, or a title that
   jumps. The pilot had all three, and `check` passed.
3. Hand the user `talk.html` (pictures beside notes), `steps.html` (the stage
   unrolled: every click beside what is said) and `stage.html?notes`, through
   `ya-artifact grant`. Quote changed beats with `talk md`.
4. Rebuild figures from their data script whenever the data changes, then
   search the notes and alt text for the old numbers.

Speaking time assumes 140 words a minute over the main beats. Detours are not
counted. Leave room for pauses: the pilot's 3.5 minutes of words fill a
5-minute slot.

Both pages are single files that work with no network. The stage is played by
Slipshow, an unmodified pinned release downloaded once and checked against its
SHA-256. Its limits: detours come after the last main beat, because it plays
one line of slides; and its player is GPL-3.0, so a published `stage.html`
carries that license for the player.

Speaker notes are off unless the address asks for them: `stage.html?notes`
shows them below the slide, `?notes=side` at its right, and `n` toggles them.
The pane highlights the current note. Slipshow's own `s` opens a second window
for two screens, which needs popups, so it does not work from a YA artifact link.

## Writing the notes

- One bullet is one breath and one thing to look at. `check` warns above 45
  words; split there.
- Say what the picture means. The title already says what it is.
- Say no number the slide does not show. `check` warns about percentages; look
  for the rest yourself. If a result is worth saying, give it a row or a mark.
- Write for the ear: "loss gets it right 92% of the time" rather than "an
  AUROC of 0.92". Name the metric in a detour.
- **Devising hypotheses (`[?]`) and germinating quick tests (2026-12-24):**
  Unmarked speaker notes should by default be supported by runs or be
  overwhelmingly standard field folklore. Beyond that, speaker notes are
  encouraged to include speculative mechanistic links and "just-so"
  explanations as cognitive-map helpers and mnemonics for speaker and audience
  — stated directly and assertively rather than buried in tentative
  open-questions prose as in a paper. Tag those lines compactly with `[?]`
  (or `[hyp]`) instead of verbose verbatim disclaimers ("My guess is…"); the
  speaker can voice a `[?]` line naturally without cluttering the notes. Treat
  every `[?]` as a seed for cheap, effective follow-up runs that can confirm
  or disconfirm it even partially before paper freeze.
- Titles are full claims a listener could disagree with.
