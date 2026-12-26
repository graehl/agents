# Visuals for slides

> A slide is seen for a minute, from a distance, by someone who is also
> listening, so it shows one comparison and reveals each part as it is said.

Topic: `slide-visuals`
Governs: drawing, choosing or revising a figure, table or diagram for a slide

For figures in papers and reports see
[`document-writing-figures`](document-writing-figures.md). For how a talk
points at the parts of a figure see [`paper-talk`](paper-talk.md). This
topic and `talk` settle a slide's chart form, color and labels. The `dataviz`
skill is written for pages with a pointer to hover, and differs; for a slide,
follow this.

## What to show

| The beat says | Show |
|---|---|
| this really happens | two to four actual examples, quoted |
| it changes over time or dose | one line chart, two lines at most |
| this one, not that one | two bars or dots with their values |
| what matters among several choices | a dot plot, sorted, with the do-nothing case |
| which should I use | a table: situation, choice, result |
| how it works | the formula, or the same examples before and after |

- **Prefer a before and after of the same specimens** to a block diagram of the
  method. In the pilot, a paper's box-and-arrow pipeline was replaced by the
  same four reviews with the model's confidence before and after. It explains
  the method and shows that it works.
- **Point at every row that has an id.** Parts that notes name dim while another
  is spoken of, and in a table they are hidden until their note, so an unnamed row
  is the brightest thing on the slide. `talk check` reports it (`unmentioned`).
  Name the row in the note that covers it, and say in that note why it is there.
  When notes point at a chart's series, give its rows no id.
- **One comparison per picture.** Split a multi-panel paper figure into beats,
  and keep the full version in a detour.
- **Do not reuse a paper figure unchanged.** Redraw it from the same data with
  fewer series and larger type.
- **Room left on a slide is no reason to add a second topic.** Notes that follow
  each other often tempt an author to compare A in the first rows and B in the
  rest. If A and B are unrelated, give each its own slide or detour; a title that
  needs "; and" or "plus" to cover both is the sign. If they share a theme they
  may share a slide, but never run together: start B's first row with `.apart`
  (thick rule and space), or give B its own table, which gets the same rule.
- A table suits a slide when each row is a choice the listener might make, up
  to about five rows, or seven of one line each. With more, split the slide.
  Highlight whole rows by default; use `at="row:col"` when one specific cell is
  the punchline (`#one-cell` in the specimen).
- **Self-contained quantities and parallel row metadata:** never leave bare
  `k`/`M` magnitudes in `.sub` (`1.5k steps`, not `1.5k`; `talk check` warns on
  `bare-sub-count`). Anchor raw compression or architectural cuts against the
  untouched base once in the header, keep comparable rows' `.sub` metadata
  parallel, and leave dominated rows sparse.
- **Mid-table regime switches:** when `.apart` switches measurement regimes
  (e.g., training-data QE audit vs. reference-scored eval), tag the second
  regime explicitly in the cells rather than relying on the column header.
- **Compressed waterfall tails and unfamiliar mechanisms:** when a large
  initial waterfall drop compresses later branches, pair it with a 1-line
  callout or a zoomed 2-panel `.compare`. For unfamiliar structural mechanisms
  (attention masks, per-layer width profiles), prefer a compact schematic
  (example matrix or sparkline) over opaque labels (`enc-heavy`).

## Write it before you draw it

Words, numbers in rows, bars and dots are written in `talk.md`, never drawn as
an SVG or a picture. Written, they wrap on a phone, keep one type size and one
set of colors, can be searched, and their numbers are checked against the
notes. Of the first 21 figures drawn by hand in two talks, 9 were tables or
bars with every word placed by coordinates, and they looked it.

Each look below is on a slide of the specimen,
[`talk_build/specimen/talk.md`](../talk_build/specimen/talk.md). Read its
source beside its pictures: `talk shots ~/agents/talk_build/specimen`.

| You were about to draw | Write | Specimen beat |
|---|---|---|
| a grid of numbers with a bar under each | a table with `.bars` on the column heads | `#bars-in-a-table`, `#bars-by-row` |
| two bar panels, such as clean and noisy | the same: one `.bars` column for each panel | `#bars-by-row` |
| boxes of text, quoted examples, before and after | `::: {.card .good}` blocks | `#before-and-after` |
| one to three large numbers | `[18]{.big}` (or `[≤ 0.20× [RTF]{.unit}]{.big}` for a no-wrap scaled unit) in cards inside `:::: {.columns}` | `#headline-numbers` |
| steps, or bullets the audience reads | a list inside `::: {#steps}` | `#visible-list` |
| bars with one measure | `.chart`, `form: bars` | `#bars` |
| a quantity that changes | `.chart`, `form: lines` (supports `states:` + range bands) | `#lines`, `#lines-motion` |
| several methods on several tasks; ranges over seeds | `.chart`, `form: dots` (`group:` avoids repeated prefixes) | `#dots`, `#ranges`, `#grouped-dots` |
| 2D tradeoff / accuracy vs. latency or RAM with budget cap | `.chart`, `form: pareto` (`log`, `budget`/`budgets`, `iso`, `states`) | `#pareto` |
| cumulative ablation or step-by-step recipe deltas | `.chart`, `form: waterfall` (`better: lower\|higher`, `states`) | `#waterfall` |
| paired before→after shift per row with signed deltas | `.chart`, `form: dumbbell` (or `dots` + `connect: true`) | `#dumbbell` |
| rank crossings between two conditions | `.chart`, `form: slope` (`states`) | `#slope` |
| composition parts, 100% shares, or win/tie/loss diverging bars | `.chart`, `form: stacked` (`mode: parts \| 100% \| diverging`) | `#stacked` |
| chance or budget reference line across `.bars` table columns | `[Col]{.bars ref=50% ref-label="chance"}` | `#table-ref` |
| two or three pictures to compare at once | `::: {.compare}` | `#side-by-side`, `#own-scales` |
| the best number, an estimate, one cell | `better=`, `.estimated`, `row:column` | `#one-cell` |
| values that change, rows that trade places | a `.chart` with `states` | `#moving-chart` |
| steps, each compared with the last | rows with `from=previous` | `#step-by-step`, `#step-table` |
| routing gate, filter funnel, decision tree, or state machine | ```` ```{#id .d2} ```` (offline D2 with role classes + `steps:`) | `#d2-pipeline` |
| annotated ASR/MT/LLM text diff (before/baseline/repaired) | `::: {#id .diff}` (build-time token diff) | `#text-diff` |
| progressive multi-step code or pseudocode reveal | `::: {#id .magic-move}` (build-time FLIP morph) | `#code-morph` |
| something that turns, spreads or merges | a scene | `#moving-scene` |
| a custom geometric mechanism that none of the above fits | an SVG, following [Drawing it](#drawing-it) | |

`talk check` reports a drawing that should have been written (`drawn-words`).
If it is wrong about one, mark the image `.by-hand`.

### Emphasis

A **role** says what a thing is to the argument, and the color follows. Roles
work the same on words, rows, cards and chart items:

| Role | Is |
|---|---|
| `.focus` | what the talk argues for |
| `.rival` | what it is compared with |
| `.good`, `.wrong` | a right and a wrong outcome |
| `.worse` | a performance loss or regression delta (soft red-tinged; softer than `.wrong`) |
| `.context` | everything else, in gray |

In a chart a role is the part a series plays, not how well it did: a rival that
fails is still `.rival`. `.wrong` is for a method shown to do harm. Methods that
tie for the same argument may share `.focus` in a chart of single dots.
Give a thing the same role on every slide, and keep to one `.focus` where you
can. A card that ends well is `.good` even when it began with a failure: the
role is about what is in it, and is never picked for its hue.

On words, in brackets: `[29.0%]{.focus}` colors, `[worst]{.wrong .outline}` puts a
box around, `[fifth council]{.wrong .mark}` shades behind, `[aside]{.quiet}` grays,
`[30 hours each]{.sub}` is a small second line, and `[Said]{.label}` a small
heading above a quotation. `**bold**` stays in ink. One or two of these on a
slide are emphasis; six are noise.

On a table, from inside a cell:

- `[One merged model]{#one .row .focus}` names its row as a target and tints it.
- `[Averaged]{#averaged .col}` in the head names the cells below as a target.
  The head itself stays readable. In a table with both, a row is its cells
  outside those columns, and its name stays readable too.
- `[Noisy]{.bars}` in the head draws each number below as a bar from zero. Bars of
  the same unit share one scale across columns. Add a role such as `.worse` on the
  head (`[Δ loss]{.bars .worse better=lower}`) to tint that column's bars when no
  row or cell role overrides them. Add `ref=50%` (and optional
  `ref-label="chance"`) when a chance or budget anchor gives the bars meaning
  (`#table-ref`). A cell with no number has none. Give one number per cell and
  one unit per column; a range goes in a `.sub` line, which has no bar.
- `[Noisy]{better=lower}` in the head puts ↓ beside it and the best number below in
  bold, ties too. Use it on every numeric `.bars` column instead of hand-bolding
  winners. A chart takes `better: lower`.
- `[Two models]{#two .row .estimated}`, or `[~3.8 GB]{.estimated}` in one cell, draws a
  dashed edge: a projection, not a measurement. Mark every projected or
  extrapolated value `.estimated` (`estimated: true` in charts); it never wins
  `better`. Say in words, too, that it is an estimate.
- `at="merged:noisy"` in a note outlines one cell. `noisy` needs `.col` in the head.
- `.col`, `.bars` and `better=` count cells to find their column. Merged cells may
  stand in a head row above theirs, but not in their own row or in the body.

- `[Synthetic]{#syn .row .apart}` starts a new group: a thick rule and space
  above its row. See `#set-apart` in the specimen.

- `[Weak recognizer]{tip="..."}` explains a label on pointing. Every label the
  notes do not explain gets one: [Tooltips](paper-talk.md#tooltips).

A card takes a role for its edge, and `.outline` for a box around it.
Text on a slide grows a little when there is room and shrinks when there is
not, so do not set sizes.

### Converting a talk that has drawn tables

1. Run `talk check` and list the `drawn-words` and `empty-slide` warnings.
2. Take the numbers from the data file the figure was drawn from, not from the
   picture. Keep the beat's id, notes and `ref:`.
3. Rewrite it by the table above. Row and part ids change, so update each
   `at="..."`: `at="fig.part"` becomes `at="row-id"` for a table, and stays
   `at="chart.item"` for a chart.
4. Replace `.tone-log`, `.accent-shrink` and the like by the role that is meant.
   The old names still work, but they say a hue of one particular talk.
5. Run `talk shots`, look at the first and last click of each changed beat, then
   delete drawings and scripts that nothing uses, if they are yours.

## Side by side

When the point is the difference between two or three pictures, and paging back
and forth would lose it, put them in one block:

````markdown
::: {.compare}
```{#clean .chart}
form: bars
title: Clean speech
...
```

```{#noisy .chart}
form: bars
title: Noisy speech
...
```
:::

- [Noise costs the stock model most.]{at="*.stock"}
````

- The charts share one scale, and rows with the same names are named once. Charts
  of different measures need `.compare .own-scales`, or are refused.
- Give the same thing the same id in each, and `at="*.stock"` lights it in all.
- A chart's `title` is its label; an image takes one from `![alt](a.svg "Before")`.
  Panels have no headings of their own. If one seems to need a heading, it is a
  second topic: give it a slide.
- It is an exception to one comparison per picture only in form: the block still
  makes one. Numbers in two columns are better as a table with two `.bars` columns.

See `#side-by-side` and `#own-scales` in the specimen.

## Charts from numbers

A `.chart` block ([`paper-talk`](paper-talk.md#charts)) is YAML:

| Key | Holds |
|---|---|
| `form` | `bars`, `lines`, `dots`, `pareto`, `waterfall`, `dumbbell`, `slope`, or `stacked` |
| `title` | what is measured, in the speaker's words; the claim is the slide's title |
| `alt` | what the chart shows, with its numbers |
| `unit` | `"%"`, `×`, or a word set after each value |
| `rows` | `{id, name, note, role, group, value}` (`x`/`y` for `pareto`; `delta`/`total: true`/`from: <id>` for `waterfall` where `from:` branches a step from an earlier row instead of the preceding dead-end bar; `estimated: true` draws dashed) |
| `series` (`lines`) | `{id, name, role, points: {x: y}, labels: [x]}`; the last value is always shown, and `labels` names others to show |
| `series` (`dots`, `dumbbell`, `slope`, `stacked`) | `{id, name, role}`; each row supplies `values: {series-id: value}` |
| `x`, `y` (`pareto`, `lines`) | axis label or `{label, unit, better, log, min, max}` |
| `budget` / `budgets`, `iso` (`pareto`) | threshold lines with feasible-region shading and iso-slope reference curves |
| `mode` (`stacked`) | `parts`, `100%`, or `diverging` (win/tie/loss) |
| `connect` (`dots`/`dumbbell`) | `true` or `[from_id, to_id]` directional connector with signed delta column |
| `reference` | `{id, name, value}`: the line that gives the rest meaning |
| `better` | `lower` or `higher`: said beside the title, and the best measured value is bold |
| `states` | what notes can move the chart to: [Motion](paper-talk.md#motion) |
| `max` (`bars`/`stacked`); `scale: {min, max}` (`dots`/`dumbbell`/`slope`) | explicit scale when the default does not suit |

- `bars` compares separate things and always starts at zero. Never put small
  decisive ablation deltas (e.g., `2.001 → 1.988 → 1.978 → 1.968`) into
  zero-baseline `bars`; use `form: waterfall`, `form: dumbbell`, or
  `from=previous`. Never pack quantitative budgets or multi-step state machines
  into bullet-stuffed `.card` walls of text with inline flags/paths; use `.big`
  KPIs, `form: pareto` with `budget:`, or `.d2` with `steps:`.
- `talk check` warns on `focus-dimmed` (when a slide's final click dims `.focus`
  targets—end on the claim or light `.focus` on the last note) and
  `label-collision` (when row `note:` subtitles or `pareto` labels crowd;
  promote a second metric crammed into `note:` to `form: pareto` or split).
- Mark cuttable beats `priority=2` or `priority=3` so
  `spoken_minutes_after_cuts < spoken_minutes`.

## Offline diagrams, diffs, and code morphs

Use `.d2` **only when a routing gate, filter funnel, decision tree, or state
machine is the mechanism**—not for generic box-and-arrow method blocks (prefer
before/after concrete specimens). Compiled offline at build time via local `d2`
with zero network (`#d2-pipeline` in the specimen):

````markdown
```{#mtp .d2 alt="Draft head proposes, verifier checks, fallback on low acceptance."}
direction: right
draft: "Draft Head" { class: focus }
verify: "2-Token Verify"
draft -> verify: "propose"
steps: { fallback: { guard: "Accept < 25%?" { class: rival }; verify -> guard: "miss" } }
```
````

For annotated ASR/MT/LLM text diffs (0 JS in reading/print; `#text-diff`):

````markdown
::: {#repair .diff}
- [Reference]{#ref .context} The fifth council met in four years.
- [Baseline]{#base .wrong} The fifth counsel met in four years.
- [Repaired]{#fix .good} The fifth council met in four years.
:::
````

For progressive code/pseudocode reveals with zero-network FLIP morphing
(`#code-morph`; requires an `#id`):

````markdown
::: {#algo .magic-move}
```python {#start}
loss = cross_entropy(logits, y)
```
```python {#filtered}
loss = (cross_entropy(logits, y) * keep_mask).mean()
```
:::
````
- In `dots` and `lines`, `[11.9, 11.3, 12.6]` in place of a value is the value,
  then the lowest and highest seen, also inside a row's `values`. Say in the title what the range is.
- `log: true` spaces a line chart's x by ratio, for 1, 2, 4, 8 or a sweep from
  1% to 100%.
- With several series in `dots`, point at series or at rows, not at both.
- The role decides a series' mark, fill, line style and color, so a chart reads
  in grayscale and you choose none of them. Two series of one role would look
  the same and are refused.
- Dots show how a gap varies from row to row. With four series, split the slide:
  three for the claim, and the other pair in a detour. A table with the best in
  each row marked is second best (`crowded-chart`).
- Rounding must not hide the claim. If two values read 85% and 85% and one is
  said to win, show a decimal.
- When the claim is that one measure moves and another does not, two `.bars`
  columns show it better than dots.
- Sort rows by what the slide claims, such as the size of the lead.
- The slide's title says what the chart shows: "Logged loss finds planted errors
  best on all five benchmarks", not "During training: log, prune, and retrain".
- Quote a name that contains a comma or a colon.

## Drawing it

- Only for what cannot be written. Use the chart's colors: `fill="var(--focus)"`, `--rival`,
  `--good`, `--wrong`, `--context`, with `--ink` and `--muted` for words. Color
  the marks and leave the words in ink. These are checked for color-blind
  viewers and as text on white; a new hue is not.
- Set no `font-family`: the page supplies Inter, about 5% wider than Arial, so
  leave that much room beside a label placed by measurement.

- Draw at the size it is shown (the stage is 1600 wide in these figures), with
  no text under 30 px and key numbers at 38 px or more.
- **Label lines and bars directly, with no legend.** Put the final value
  in the label: "Loss: 48%".
- **Name the axis in words the speaker uses**: "How often a wrong label ranks
  above a right one". Keep the metric's proper name for a detour.
- Draw the reference that gives a number meaning: a coin flip, no filter, or
  the perfect filter.
- **Give each idea one color for the whole talk**, and repeat the distinction
  in words or position, for color-blind viewers and bad projectors.
- Show the spread over runs once there is more than one run. A shaded band
  reads better at a distance than error bars. With one run, say so.
- Avoid symbol characters such as ✗ or ⚑ in SVG text. A machine without the
  font shows an empty box. Draw a path or write the word.
- Round for the ear: 62%, not 0.6222. But never let rounding claim more than
  the data: 99.98% is "over 99.9%", not "100.0%".

## Revealing it

- Group everything said together in one SVG `<g id="...">`: the marks, their
  labels and their values.
- **Split a line where the story turns.** If the note says "at first it works"
  and the next says "then it fails", make the early points and the rest two
  groups, so that each note lights its own. A picture opens clear, so its ending
  is in view from the start; where the ending must wait, put it in a second
  picture or a later state.
- Leave axes, column heads and row names outside the groups, so that they do not
  dim with a result.
- End on a view with everything lit when the point is the comparison.
- Keep the picture still between clicks, except where the move is what the note
  says ([Motion](paper-talk.md#motion)). Titles sit at the same height on every slide.
