---
title: "Every look a slide can have"
subtitle: "A specimen of the talk format. All numbers and names are invented."
minutes: 4
---

# Shared hull fittings held fuel cost only on matching routes {#bars-in-a-table}

| Fuel use per trip, lower is better | [Separate]{#separate .col .bars} | [Shared]{#averaged .col .bars} | [Shared, then tuned]{#trained .col .bars} |
|:--|:--|:--|:--|
| **Two harbor loops** [30 trips each]{.sub} | [7.4 L]{.good} | 8.1 L | [7.2 L]{.focus .surprising} |
| **Two bay crossings** [30 trips each]{.sub} | [6.8 L]{.good} | [27.3 L]{.worse} | [7.7 L]{.focus} |
| **Two open-sea runs** [5 trips each]{.sub} | [16.4 L]{.good} | [48.5 L]{.wrong} [worst]{.outline .wrong} | [18.0 L]{.focus} |

- [Separate hull fittings are the target, and they require one hull per route.]{at="separate"}
- [Sharing one hull works for harbor loops and spikes to 48.5 L on open-sea runs.]{at="averaged"}
- [A brief trim adjustment afterwards recovers nearly all of the penalty.]{at="trained"}

<!-- ref: invented for this specimen -->

## The same bars, one row at a time {#bars-by-row .down priority=2}

| Four coastal routes | [Calm]{.bars tip="Measured under glassy water, wind below 5 kt."} | [Choppy]{.bars tip="The same routes in 20 kt crosswind swells."} | Dry weight |
|:--|:--|:--|--:|
| [Stock hull]{#stock .row tip="Factory trim with no route adjustment."} | 19.1% | 24.6% | 984 kg |
| [Four custom hulls]{#four .row} | 14.7% | 19.2% | 3,940 kg |
| [One shared hull]{#one .row .focus} | 15.5% | 19.2% | 984 kg |

- [The stock hull is the baseline.]{at="stock"}
- [Four custom hulls cut drag, at four times the fleet weight.]{at="four"}
- [One shared hull matches them in chop, at the weight of one.]{at="one"}

<!-- ref: invented for this specimen -->

## Two groups in one table, set apart {#set-apart .down}

| Delay rate | [Calm]{.bars} | [Choppy]{.bars} |
|:--|:--|:--|
| [Four custom hulls]{#apart-four .row} | 14.7% | 19.2% |
| [One shared hull]{#apart-one .row .focus} | 15.5% | 19.2% |
| [Four custom hulls, bow foil]{#apart-four-lm .row .apart} | 9.9% | 12.8% |
| [One shared hull, bow foil]{#apart-one-lm .row .focus} | 10.4% | 13.2% |

- [Alone, one shared hull nearly ties four custom hulls.]{at="apart-four apart-one"}
- [With a bow foil added to both, it still does.]{at="apart-four-lm apart-one-lm"}

<!-- ref: invented for this specimen -->

# The stock relay printed metric bearings when asked for compass points {#before-and-after}

::: {#before .card .wrong}
**Stock relay**

[Sent]{.label} "North by northwest, four knots steady."

[Printed]{.label} "Bearing [338 degrees]{.mark .wrong}, four knots steady."
:::

::: {#after .card .good}
**After updating the harbor relay**

[Printed]{.label} "North by northwest, four knots steady."
:::

- [Request compass text and the stock relay prints raw degrees.]{at="before"}
- [The updated relay preserves the original phrasing.]{at="after"}

<!-- ref: invented for this specimen -->

# Eighteen ferries became four {#headline-numbers}

:::: {.columns}
::: {#fleet .card}
[18]{.big}

ferry hulls maintained today, one or more per route
:::

::: {#shared .card .focus}
[4]{.big .focus}

shared hulls, each with bolt-on route skegs
:::

::: {#cost .card .rival}
[+0.4 [min]{.unit}]{.big .rival}

average rise in crossing time
:::
::::

- [Today every coastal route maintains its own hull.]{at="fleet"}
- [Four shared hulls cover the entire timetable.]{at="shared"}
- [The penalty is under half a minute per trip.]{at="shared cost"}

<!-- ref: talk.repro.md#headline-numbers; synthetic specimen ferry fleet table -->

## A list the audience reads {#visible-list .down label="Audience list"}

::: {#steps}
1. **Average** the custom trim angles.
2. **Test** the shared trim for 1,000 nautical miles across all bays.
3. **Compare** against each custom hull [on its home route]{.quiet}.
:::

> "If you only have an afternoon, run the first two."

- [Three steps, and the last one is where shortcuts hide regressions.]{at="steps"}

<!-- ref: invented for this specimen -->

# A short trim pass beats three times as much full-fleet tuning {#lines}

```{#repair .chart}
form: lines
title: Delay rate as sea trials continue
alt: Averaging then trimming reaches 18.0% after 1,000 miles; full-fleet tuning reaches 20.5% after 3,000.
unit: "%"
x: Trial miles
series:
  - {id: joint, name: Full-fleet tuning, role: rival, points: {500: 27.6, 1000: 24.9, 2000: 21.6, 3000: 20.5}}
  - {id: average, name: "Average, then trim", role: focus, points: {0: 30.6, 250: 18.2, 1000: 18.0}}
reference: {id: separate, name: Custom hulls, value: 16.4}
```

- [Tuning every route together improves slowly.]{at="repair.joint"}
- [Averaging first gets lower in a third of the trial miles.]{at="repair.average"}
- [Custom hulls are still ahead, slightly.]{at="repair.average repair.separate"}

<!-- ref: invented for this specimen -->

## What the trim pass costs {#bars .down}

```{#hours .chart ahead=blur}
form: bars
title: Hours in the test basin
alt: Trimming takes 5 hours, full-fleet tuning 14, and custom hulls 21.
unit: h
rows:
  - {id: separate, name: Custom hulls, note: seven routes, value: 21}
  - {id: joint, name: Full-fleet tuning, role: rival, value: 14}
  - {id: average, name: "Average, then trim", role: focus, value: 5}
reference: {name: One shift, value: 8}
```

- [Custom hulls cost the most basin time.]{at="hours.separate"}
- [Full-fleet tuning runs overnight.]{at="hours.joint"}
- [The trim pass fits in one shift.]{at="hours.average"}

<!-- ref: invented for this specimen -->

# Watching live telemetry catches more faulty buoys than dockside checks {#dots}

```{#finds .chart}
form: dots
title: How often a faulty buoy ranks above a healthy one
alt: The live drift log scores 80 to 97%, the dockside check 55 to 87%, and the final reading 60 to 87%.
unit: "%"
scale: {min: 45, max: 100}
series:
  - {id: final, name: Final reading, role: context}
  - {id: late, name: Dockside check, role: rival}
  - {id: log, name: Live drift log, role: focus}
rows:
  - {name: North inlet, note: 8 weeks, values: {final: 60, late: 82, log: 90}}
  - {name: Outer reef, note: 8 weeks, values: {final: 87, late: 87, log: 97}}
  - {name: Tidal flat, note: 2 weeks, values: {final: 61, late: 55, log: 80}}
reference: {name: Coin flip, value: 50}
```

- [The final reading is close to a coin flip on some stations.]{at="finds.final"}
- [A dockside check does better, though not on the tidal flat.]{at="finds.late"}
- [The live drift log wins across all three stations.]{at="finds.log"}

<!-- ref: invented for this specimen -->

## Its lead is larger than the spread between weeks {#ranges .down}

```{#payoff .chart}
form: dots
title: Forecast error after dropping flagged buoys (lines show the range of 4 weeks)
alt: Dropping by the live log gives 11.9%, against 15.9% for dropping at random and 20.4% for dropping nothing.
unit: "%"
rows:
  - {id: none, name: Keep everything, role: context, value: [20.4, 17.0, 23.1]}
  - {id: random, name: Drop at random, role: context, value: [15.9, 14.2, 17.5]}
  - {id: late, name: Drop by dockside check, role: rival, value: [14.5, 13.4, 15.2]}
  - {id: log, name: Drop by live drift log, role: focus, value: [11.9, 11.3, 12.6]}
```

- [Keeping faulty buoys is the worst choice.]{at="payoff.none"}
- [Dropping at random already helps, which signals high noise.]{at="payoff.random"}
- [The dockside check helps a little more.]{at="payoff.late"}
- [The live log's whole range sits below the others.]{at="payoff.log"}

<!-- ref: invented for this specimen -->

# Crosswind swell hurts the stock hull most {#side-by-side}

::: {.compare}
```{#clean .chart}
form: bars
title: Calm water
better: lower
alt: On calm water delays fall from 19.1 to 14.7% with four custom hulls, and to 15.5% shared.
unit: "%"
rows:
  - {id: stock, name: Stock hull, value: 19.1}
  - {id: four, name: Four custom hulls, role: rival, value: 14.7}
  - {id: one, name: One shared hull, role: focus, value: 15.5}
```

```{#noisy .chart}
form: bars
title: Choppy water
better: lower
alt: On choppy water delays fall from 34.6 to 19.2% with four custom hulls, and to 19.4% shared.
unit: "%"
rows:
  - {id: stock, name: Stock hull, value: 34.6}
  - {id: four, name: Four custom hulls, role: rival, value: 19.2}
  - {id: one, name: One shared hull, role: focus, value: 19.4}
```
:::

- [Chop costs the stock hull nearly twice the delays.]{at="*.stock"}
- [Four custom hulls cut that cost by more than half.]{at="*.four"}
- [One shared hull does nearly as well in both.]{at="*.one"}

<!-- ref: invented for this specimen -->

## Two measures, each on its own scale {#own-scales .down}

::: {.compare .own-scales}
```{#errors .chart}
form: bars
title: Delay rate
better: lower
alt: Delays are 14.7% for four hulls, 15.5% for one, and an estimated 14.9% for two.
unit: "%"
rows:
  - {id: four, name: Four hulls, role: rival, value: 14.7}
  - {id: one, name: One hull, role: focus, value: 15.5}
  - {id: two, name: Two hulls, note: estimated, value: 14.9, estimated: true}
```

```{#memory .chart}
form: bars
title: Dry weight
better: lower
alt: Four hulls weigh 3,940 kg, one weighs 984, and two would weigh 1,970.
unit: kg
rows:
  - {id: four, name: Four hulls, role: rival, value: 3940}
  - {id: one, name: One hull, role: focus, value: 984}
  - {id: two, name: Two hulls, note: estimated, value: 1970, estimated: true}
```
:::

- [Four hulls have the fewest delays and the most weight.]{at="*.four"}
- [One hull takes a quarter of the weight.]{at="*.one"}
- [Two would sit between them. We have not built those.]{at="*.one *.two"}

<!-- ref: invented for this specimen -->

## The best number, an estimate, and one cell {#one-cell .down ahead=dim}

| Delay rate | [Calm]{better=lower} | [Choppy]{#noisy-street .col better=lower} | [Weight]{.bars better=lower} |
|:--|--:|--:|:--|
| [Stock hull]{#cell-stock .row} | 19.1% | 24.6% | 984 kg |
| [Four custom hulls]{#cell-four .row} | 14.7% | 19.4% | 3,940 kg |
| [One shared hull]{#cell-one .row .focus} | 15.5% | 19.2% | 984 kg |
| [Two shared hulls]{#cell-two .row .estimated} [estimated]{.sub} | 15.0% | 19.2% | 1,970 kg |

- [The stock hull is light and slow.]{at="cell-stock"}
- [Four custom hulls lead on calm water.]{at="cell-four"}
- [One shared hull beats them in chop.]{at="cell-one:noisy-street"}
- [Two shared hulls might match both, though none are built yet. Their weight is [an estimate]{.estimated}.]{at="cell-one cell-two"}

<!-- ref: invented for this specimen -->

# Each refit step trims another slice of delay {#step-by-step}

```{#recipe .chart from=previous}
form: bars
title: Delay rate after each refit step
better: lower
alt: Delays fall from 24.6% with the stock hull to 19.2 with trim, 16.8 with ballast, and 13.4 with a bow foil.
unit: "%"
rows:
  - {id: stock, name: Stock hull, value: 24.6}
  - {id: tuned, name: Route trim pass, value: 19.2}
  - {id: noise, name: Swell ballast, value: 16.8}
  - {id: lm, name: Bow foil added, role: focus, value: 13.4}
```

- [The stock hull misses a quarter of scheduled slots.]{at="recipe.stock"}
- [A route trim pass takes off five points.]{at="recipe.tuned"}
- [Swell ballast takes off two more.]{at="recipe.noise"}
- [A bow foil takes off the last three.]{at="recipe.lm"}

<!-- ref: invented for this specimen -->

## The same steps in a table {#step-table .down from=previous}

| Delay rate after each refit | [Calm]{.bars better=lower} | [Choppy]{better=lower} | Weight |
|:--|:--|--:|--:|
| [Stock hull]{#st-stock .row} | 14.1% | 24.6% | 984 kg |
| [Route trim pass]{#st-tuned .row} | 11.0% | 19.2% | 984 kg |
| [Bow foil added]{#st-lm .row .focus} | 7.9% | 13.4% | 1,240 kg |

- [The stock hull is the start.]{at="st-stock"}
- [Route trim helps in both sea states.]{at="st-tuned"}
- [A bow foil helps again, adding a quarter to dry weight.]{at="st-lm"}

<!-- ref: invented for this specimen -->

# Trimming after sharing helps every route pair {#moving-chart}

```{#repairing .chart}
form: bars
title: Fuel use of one shared hull
better: lower
alt: Trimming takes harbor loops from 8.1 to 7.2 L, bay crossings from 27.3 to 7.7 L, and open-sea runs from 48.5 to 18.0 L.
unit: L
rows:
  - {id: dialects, name: Two harbor loops, role: focus, value: 8.1}
  - {id: relatives, name: Two bay crossings, role: focus, value: 27.3}
  - {id: strangers, name: Two open-sea runs, role: focus, value: 48.5}
states:
  repaired: {dialects: 7.2, relatives: 7.7, strangers: 18.0}
  sorted: {order: [strangers, relatives, dialects]}
```

- [Untrimmed shared hulls burn 48.5 L on open-sea runs.]{at="repairing"}
- [A brief trim pass brings that down to 18.0 L.]{at="repairing" to="repaired"}
- [That leaves open-sea runs as the clear priority to refine next.]{at="repairing" to="sorted"}

<!-- ref: invented for this specimen -->

## A flat map can hide a hill {#moving-scene .down}

![A grid of points that looks flat from above and has a hill when seen from the side.](tilt.scene.js){#tilt}

- [From above, the points look evenly spread.]{at="tilt"}
- [From the side, one group stands far above the rest.]{at="tilt" to="side"}

<!-- ref: invented for this specimen -->

# One hull design sits on the coastal Pareto frontier {#pareto}

```{#frontier .chart}
# ref: talk.repro.md#pareto; route-opt/20261225T114000Z; coastal schedule
form: pareto
title: Fuel index vs. crossing time ratio (log scale)
alt: Trimmed shared hull reaches 2.10 fuel index at 0.16x time ratio, beating stock at 2.84 and 0.18x, and beating heavy ferries at 3.30 to 3.77 and 0.48x to 0.90x. Foil tuning moves it to 0.13x at 2.12.
x: {label: "Crossing time ratio", unit: "×", better: lower, log: true, min: 0.10, max: 1.10}
y: {label: "Fuel index", unit: "", better: lower, min: 1.8, max: 4.1}
budget: {id: cap, name: "Timetable cap", x: 0.20}
iso:
  - {id: slope, name: "Iso-tradeoff", slope: -1.4, through: [0.22, 2.5]}
rows:
  - {id: hvb, name: "Heavy ferry B", note: "5.1 t", role: rival, x: 0.48, y: 3.77}
  - {id: hvd, name: "Heavy ferry D", note: "~8.0 t", role: rival, x: 0.90, y: 3.30, estimated: true}
  - {id: stock, name: "Stock hull", note: "2.9 t", x: 0.18, y: 2.84}
  - {id: tiny, name: "Light skiff", note: "0.9 t", role: context, x: 0.11, y: 2.55}
  - {id: pruned, name: "Trimmed shared hull", note: "2.6 t", role: focus, x: 0.16, y: 2.10}
states:
  tuned: {pruned: {x: 0.13, y: 2.12}}
```

- [Heavy ferries sit far right of the 0.20× timetable cap, dominated on both fuel and speed.]{at="frontier.hvb frontier.hvd frontier.cap"}
- [The light skiff and trimmed shared hull define the Pareto frontier inside the cap, beating stock at 2.84.]{at="frontier.tiny frontier.stock frontier.pruned frontier.frontier frontier.slope"}
- [Foil tuning shifts the trimmed hull left to 0.13× with almost no fuel penalty.]{at="frontier.pruned" to="tuned"}

<!-- ref: talk.repro.md#pareto; coastal schedule fuel index + crossing time -->

# Each refit stage trims fuel index on the trial bridge {#waterfall}

```{#bridge .chart}
form: waterfall
title: 36-route anchor fuel index
better: lower
alt: Fuel index drops from 2.570 stock by 0.570 from hull fairing, rises 0.001 with raw ballast, then falls 0.013 with prop pitch, 0.010 with rudder seal, and 0.010 in final trim to 1.968.
unit: ""
y: {min: 1.90, max: 2.65}
rows:
  - {id: stock, name: "Stock hull", value: 2.570, total: true}
  - {id: fair, name: "Hull fairing", delta: -0.570}
  - {id: raw, name: "Raw ballast", delta: 0.001}
  - {id: pitch, name: "Prop pitch", delta: -0.013}
  - {id: seal, name: "Rudder seal", delta: -0.010}
  - {id: trim, name: "Final trim", delta: -0.010, role: focus}
  - {id: shipped, name: "Shipped hull", total: true, role: focus}
states:
  v2: {trim: -0.018}
```

- [Starting from 2.570, hull fairing takes off 0.570, while raw ballast alone stalls.]{at="bridge.stock bridge.fair bridge.raw"}
- [Prop pitch and rudder seals break the plateau step by step.]{at="bridge.pitch bridge.seal"}
- [Final trim closes the bridge at 1.968, and a second tuning pass extends the gain further.]{at="bridge.trim bridge.shipped" to="v2"}

<!-- ref: invented for this specimen -->

# Filtering cuts forecast error on every basin without hurting calm days {#dumbbell}

```{#pair .chart}
form: dumbbell
title: Tide forecast error before and after buoy filtering (lines show 3-week range)
better: lower
alt: Filtering cuts error from 28.6 to 27.8% on outer reef, 20.4 to 11.9% on drifted sensors, 24.6 to 19.2% on storm swell, and leaves calm harbor at 7.4 to 7.5%.
unit: "%"
scale: {min: 5, max: 32}
series:
  - {id: before, name: Unfiltered, role: rival}
  - {id: after, name: Filtered, role: focus}
rows:
  - {id: reviews, name: Drifted sensors, values: {before: [20.4, 17.0, 23.1], after: [11.9, 11.3, 12.6]}}
  - {id: noisy, name: Storm swell, values: {before: [24.6, 23.8, 25.4], after: [19.2, 18.6, 19.9]}}
  - {id: broad, name: Outer reef, values: {before: [28.6, 28.1, 28.9], after: [27.8, 27.4, 28.2]}}
  - {id: clean, name: Calm harbor, values: {before: [7.4, 7.1, 7.7], after: [7.5, 7.2, 7.8]}}
```

- [Drifted sensors and storm swell drop sharply once faulty buoys are masked out.]{at="pair.reviews pair.noisy"}
- [Outer reef improves modestly, and calm harbor stays flat within weekly variance.]{at="pair.broad pair.clean"}

<!-- ref: invented for this specimen -->

## Rank crossings stand out in a slopegraph {#slope .down}

```{#cross .chart}
form: slope
title: Delay rate across sea states
better: lower
alt: On calm water custom hulls lead at 14.7% over shared 15.5% and stock 19.1%. In chop shared leads at 19.2% over custom 19.4% and stock 34.6%.
unit: "%"
series:
  - {id: clean, name: Calm water}
  - {id: noisy, name: Choppy water}
rows:
  - {id: stock, name: Stock hull, role: context, values: {clean: 19.1, noisy: 34.6}}
  - {id: spec, name: Four custom hulls, role: rival, values: {clean: 14.7, noisy: 19.4}}
  - {id: merged, name: One shared hull, role: focus, values: {clean: 15.5, noisy: 19.2}}
```

- [Chop hits the stock hull hardest, rising from 19.1% to 34.6%.]{at="cross.stock"}
- [Custom hulls edge out the shared hull on calm water, then trade places in chop.]{at="cross.spec cross.merged"}

<!-- ref: invented for this specimen -->

# Harbor pilots prefer updated tide logs three to one {#stacked}

```{#pref .chart}
form: stacked
mode: diverging
title: Pilot verdict on sampled channel alerts
alt: After filtering, active alerts reach 69.8% updated closer, 11.9% tie, and 18.2% legacy closer, up from 64.5% before filtering, while held-back alerts sit at 43.9% vs 31.7%.
unit: "%"
series:
  - {id: loss, name: Legacy closer, role: wrong}
  - {id: tie, name: Tie, role: context}
  - {id: win, name: Updated closer, role: good}
rows:
  - {id: kept, name: Active alerts, note: filtered set, values: {loss: 21.0, tie: 14.5, win: 64.5}}
  - {id: held, name: Held back, note: 41 alerts, values: {loss: 31.7, tie: 24.4, win: 43.9}}
states:
  filtered: {kept: {loss: 18.2, tie: 11.9, win: 69.8}}
```

- [Before holding back sparse-buoy warnings, active alerts already beat legacy logs three to one, while held-back ones sit near even.]{at="pref.kept pref.held"}
- [Filtering out those 41 noisy alerts lifts the active set to 69.8% wins.]{at="pref.kept" to="filtered"}

<!-- ref: invented for this specimen -->

## Grouped rows avoid repeating a station family {#grouped-dots .down}

```{#grouped .chart}
form: dots
title: Fault detection score with 15% stuck gauges, grouped by sensor board
alt: On Board Alpha recalibrating beats damping across Inlet (77 vs 31%), Reef (95 vs 61%) and Sound (90 vs 55%). On Board Beta it leads on Sound (85 vs 74%), Reef (96 vs 82%) and Inlet (78 vs 72%).
unit: "%"
scale: {min: 25, max: 100}
series:
  - {id: shrink, name: Damp, role: rival}
  - {id: relearn, name: Recalibrate from zero, role: focus}
rows:
  - {group: "Board Alpha", name: Inlet, values: {shrink: 31, relearn: 77}}
  - {group: "Board Alpha", name: Reef, values: {shrink: 61, relearn: 95}}
  - {group: "Board Alpha", name: Sound, values: {shrink: 55, relearn: 90}}
  - {group: "Board Beta", name: Sound, values: {shrink: 74, relearn: 85}}
  - {group: "Board Beta", name: Reef, values: {shrink: 82, relearn: 96}}
  - {group: "Board Beta", name: Inlet, values: {shrink: 72, relearn: 78}}
reference: {name: Chance, value: 50}
```

- [Damping collapses on Board Alpha, dropping to 31% on the Inlet gauge.]{at="grouped.shrink"}
- [Recalibrating from zero leads across both boards and every station.]{at="grouped.relearn"}

<!-- ref: invented for this specimen -->

## A reference line across a bar column anchors chance {#table-ref .down}

| Detection score at equal 2-pass budget | [North cove, 10%]{.bars better=higher ref=50% ref-label=chance} | [East shoal, tight pairs]{.bars better=higher ref=50% ref-label=chance} |
|:--|:--|:--|
| [**2-pass replay** from start]{#tr-log .row} | 69% | [44%]{.wrong} |
| [**Step 50% back**, no sweep]{#tr-back .row .rival} | 66% | 85% |
| [**Step back, then sweep**]{#tr-both .row .focus} | 74% | 90% |

- [On East shoal, a 2-pass replay falls to 44%, visibly below the 50% chance line.]{at="tr-log"}
- [Stepping back avoids that drop at 85%, and sweeping leads both sites at 74% and 90%.]{at="tr-back tr-both"}

<!-- ref: invented for this specimen -->

# Dual-slot dispatch falls back safely when dock match drops {#d2-pipeline}

```{#berth .d2 alt="Fast planner proposes two berths, the dispatcher verifies both slots in one pass, assigns two berths on match, and falls back to single-berth dispatch if match rate drops below 25%."}
direction: right
draft: "Fast Berth Planner" { class: focus }
verify: "2-Slot Berth Check"
emit: "Assign 2 Berths" { class: good }
draft -> verify: "propose b(t+1)"
verify -> emit: "match"
steps: {
  fallback: {
    guard: "Match < 25%?" { class: rival }
    one: "1-Berth Dispatch" { class: context }
    verify -> guard: "miss"
    guard -> one: "fallback"
  }
}
```

- [A fast berth planner proposes the next slot, and one check verifies both berths together.]{at="berth.draft berth.verify berth.emit"}
- [If match rate ever drops below 25%, the dispatcher falls back cleanly to single-berth mode.]{at="berth.draft berth.guard berth.one" to="fallback"}

<!-- ref: invented for this specimen -->

## Build-time word diffing highlights radio log edits automatically {#text-diff .down}

::: {#tx .diff}
[Harbor]{#orig .label} clearing north jetty, vessels keep starboard in the narrow channel

[Raw log]{#raw .label .wrong} clearing north jetty, vessels keep star board in the narrow channel

[Cleaned]{#fix .label .good} clearing north jetty, vessels keep starboard in the very narrow channel
:::

- [Two receivers split "star board", which the diff marks automatically against the harbor log.]{at="tx.orig tx.raw"}
- [The cleaned log preserves "starboard" and highlights only the inserted word.]{at="tx.fix"}

<!-- ref: invented for this specimen -->

# Three lines turn a mean reading into an outlier filter {#code-morph priority=2}

::: {#algo .magic-move}
```python
err = residual(readings, target)
update(err)
```

```{#per_sample .python}
err = residual(readings, target, reduce=False)
update(err.mean())
```

```{#filtered .python}
err = residual(readings, target, reduce=False)
keep = err < quantile(err, 0.9)  # drop stuck-buoy spikes
update(err[keep].mean())
```
:::

- [Standard averaging collapses all buoy residuals before updating the tide table.]{at="algo"}
- [Switching to per-buoy residuals exposes each sensor's individual error.]{at="algo" to="per_sample"}
- [Masking spikes above the 0.9 quantile takes one extra line, leaving unchanged tokens anchored in place.]{at="algo" to="filtered"}
- [[?] Dropping the worst residual tail above the 0.9 quantile works because stuck sensors stay high-error longer than brief wave surges.]{at="algo"}

<!-- ref: invented for this specimen -->

## Line charts animate across states with their weekly bands {#lines-motion .down label="Weekly bands"}

```{#curve .chart}
form: lines
title: Forecast error over trial miles (bands show 4-week range)
alt: Unfiltered runs end at 20.5%, while filtering cuts the curve down to 16.8% across all four weeks.
unit: "%"
x: Trial miles
y: {min: 14, max: 32}
series:
  - {id: base, name: Unfiltered, role: rival, points: {500: [28.0, 26.8, 29.1], 1500: [23.2, 22.0, 24.5], 3000: [20.5, 19.6, 21.4]}}
  - {id: ours, name: Filtered, role: focus, points: {500: [27.6, 26.5, 28.6], 1500: [22.4, 21.4, 23.5], 3000: [19.8, 18.9, 20.7]}}
states:
  filtered:
    ours: {500: [24.0, 23.1, 24.9], 1500: [18.4, 17.6, 19.2], 3000: [16.8, 16.1, 17.5]}
```

- [Before tuning the threshold, both runs track closely down to around 20%.]{at="curve.base curve.ours"}
- [Dropping stuck spikes shifts the filtered curve and its 4-week band down to 16.8%.]{at="curve.ours" to="filtered"}

<!-- ref: invented for this specimen -->

## Per-buoy mask weight defines every symbol on the slide {#mask-formula .down label="Math rule"}

::: {#eq-box .card .focus}
\[
w_i = \mathbb{1}\!\left[r(\mathbf{s}_i, y_i) \le q_{0.9}(\mathbf{r})\right]
\]

Scalar mask \(w_i \in \{0,1\}\) keeps sensor reading vector \(\mathbf{s}_i \in \mathbb{R}^d\) with reference tide \(y_i\) whenever its scalar residual \(r(\mathbf{s}_i, y_i)\) stays below the 90th-percentile threshold \(q_{0.9}\) of the window residual vector \(\mathbf{r} \in \mathbb{R}^B\) (here \(q_{0.9} = 2.41\), keeping 90% of buoys).
:::

- [Each symbol is defined directly on the slide: scalar mask, reading vector, window residual vector, and concrete 90% threshold 2.41.]{at="eq-box"}

<!-- ref: invented for this specimen -->

## Four weeks agree within one percentage point {#filter-seeds .down label="4 weeks"}

::: {#seed-note .card}
Across four trial weeks, filtered forecast error stays between **16.1%** and **17.5%**, never overlapping the unfiltered range (**19.6%** to **21.4%**).
:::

- [Every week lands well below the unfiltered band, from 16.1% to 17.5%.]{at="seed-note"}

<!-- ref: invented for this specimen -->

## Per-buoy filtering adds under two percent cycle time {#filter-overhead .down label="Cycle cost"}

::: {#cost-note .card}
Computing per-buoy residuals and a single window quantile adds **1.4%** wall-clock cycle time at window size 256.
:::

- [The filter adds only 1.4% to cycle time because the quantile runs once per window.]{at="cost-note"}

<!-- ref: invented for this specimen -->

## Falling back to full windows prevents empty updates {#filter-fallback .down label="Fallback"}

::: {#fb-note .card}
If fewer than **50%** of buoys fall below the threshold, the cycle skips masking and updates on the full window.
:::

- [A 50% floor guarantees the estimator never runs on a degenerate window.]{at="fb-note"}

<!-- ref: invented for this specimen -->
