# Visuals for slides

> A slide is seen for a minute, from a distance, by someone who is also
> listening, so it shows one comparison and reveals each part as it is said.

Topic: `slide-visuals`
Governs: drawing, choosing or revising a figure, table or diagram for a slide

For figures in papers and reports see
[`document-writing-figures`](document-writing-figures.md). For how a talk
points at the parts of a figure see [`paper-talk`](paper-talk.md). For chart
form and color, use the `dataviz` skill where it is installed.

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
- **One comparison per picture.** Split a multi-panel paper figure into beats,
  and keep the full version in a detour.
- **Do not reuse a paper figure unchanged.** Redraw it from the same data with
  fewer series and larger type.
- A table suits a slide when each row is a choice the listener might make, up
  to about five rows. Highlight whole rows. If only one cell is highlighted,
  the rest of its row can give the answer away.

## Drawing it

- Draw at the size it is shown (the stage is 1600 wide in these figures), with
  no text under 30 px and key numbers at 38 px or more.
- **Label lines and bars directly, and drop the legend.** Put the final value
  in the label: "Loss: 48%".
- **Name the axis in words the speaker uses**: "How often a wrong label ranks
  above a right one". Keep the metric's proper name for a detour.
- Draw the reference that gives a number meaning: a coin flip, no filter, or
  the perfect filter.
- **Give each idea one color for the whole talk**, and repeat the distinction
  in words or position, for color-blind viewers and bad projectors. The pilot
  uses orange for wrong labels, blue for the method, and gray for everything
  else.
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
  groups. Otherwise the first click gives away the ending.
- Leave axes, column heads and row names outside the groups, so the audience
  can get their bearings before the first result.
- End on a view with everything lit when the point is the comparison.
- Keep the picture still between clicks. Nothing should move except emphasis,
  and titles should sit at the same height on every slide.
