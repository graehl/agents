# Sketch: Talk & Paper Authoring + `talk_build` Lessons (2026-12)

- **Status:** promoted (2026-12-26) — approved subset promoted into `topics/slide-visuals.md`, `topics/paper-talk.md`, `topics/technical-writing.md`, `topics/paper-talk.evidence.md`, and `talk_build/check.py` (`mixed-byte-units`, `bare-sub-count`, `inconsistent-decimals`; orphan-wrap check intentionally skipped)
- **Date:** 2026-12-26
- **Contributing-model:** 4-neon
- **Source:** Live authoring/review iteration on the MADLAD-400 generalist MT talk (`research/mt/papers/madlad-400-generalist-mt/talk/talk.md`)

This sketch distills recurring, generalizable visual, rhetorical, and tooling patterns from live deck review—filtering out talk-specific particulars so only rules that reliably improve future talks and papers are promoted.

---

## 1. Visual & Layout Guidance (`topics/slide-visuals.md`)

1. **Every number and axis must be self-contained (unit, sign, and base anchor).**
   - Never leave bare magnitudes in sub-captions (`1.5k` looks like `N=1500`; write `1.5k steps`).
   - Any axis or sparkline showing a cut/loss must state direction explicitly (`−% removed` vs. `% kept`) and anchor raw architectural numbers (`d_ff = 8192 → 7168 / 5120`, not bare `7168`).
   - In compression/ablation tables, state the untouched base once in the header (e.g., `base 2.94B / ~3.0 GB W8`) and report parallel reductions (`−X`, `−Y%`) across comparable rows; leave dominated/rejected baselines sparse so attention stays on viable options.

2. **Keep row metadata parallel and separate distinct measurement regimes with `.apart`.**
   - Comparable rows in a table should carry the same tuple of secondary facts (`params/cut + size + steps`), placed in compact `.sub` lines so primary labels and findings stay on one line.
   - When a single table combines two measurement regimes (e.g., training-data QE audit vs. reference-scored trained-model evaluation), separate them with `.apart` and explicitly tag the second regime in the cells—do not rely on a column header to disambiguate a mid-table metric switch.

3. **Use a calm, always-present semantic hue for performance regressions (`.worse`).**
   - Relying solely on a header arrow (`↓`) with neutral gray bars forces readers to re-decode polarity on every row, while `.wrong` is too loud for mild/moderate degradation.
   - Use `.worse` (muted red-tinged face + matching bar tint, customizable in typography `tones:`) on regression-delta columns/marks, reserving `.wrong` for collapses and failures.

4. **Show unfamiliar mechanisms schematically instead of naming them with jargon.**
   - When a central intervention alters model structure or computation (e.g., attention masking, per-layer width profiles), include a compact concrete schematic (a 6–8 token example matrix or per-layer sparkline) rather than an opaque label (`enc-heavy` easily reads backward).
   - Keep custom schematics anchored to the exact row/concept they explain in their header.

5. **Fix recurring typography/layout defects in `talk_build` defaults, not per-slide hacks.**
   - Patterns already promoted to `talk_build` from this session: `.unit` no-wrap inside `.big` KPI cards; `.diff-row` at `0.86em` + `text-wrap: balance` to prevent single-word orphan wraps; larger upright unmasked D2 edge labels positioned cleanly outside arcs; `from:` waterfall branching for 1-step dead-end diversions; `.worse` face + `tones:`/`extends:` in typography configs.
   - Note on waterfalls: when a large initial drop compresses later small-delta branches into ~1 px slivers, either pair the waterfall with a 1-line asymmetric callout below or split into a 2-panel `.compare` (macro drop + zoomed tail).

---

## 2. Language, Precision & Rhetoric Guidance (`topics/paper-talk.md`, `topics/technical-writing.md`)

1. **Write speaker notes for live paraphrase, not formal prose.**
   - Notes read aloud in paraphrase need short, clear subject–verb–object structure (one idea per click, under ~45 words) without heavy subordinate clauses or parenthetical dumps.
   - Give the interpretation, contrast, or transition—never recite cells the audience is already reading on stage.

2. **Run a cold-reader jargon & naming-accuracy pass.**
   - **No internal codenames:** replace project cohort/run tags (`add8`, `main16`, `W1`, `si+sq`) with descriptive audience terms (`18 core`, `22 lower-share`, `21 matched controls`).
   - **Spell out non-universal acronyms** on first use and gloss external corpora once (`HPLT v2.0 (open web bitext)`).
   - **Name mechanisms literally:** do not call an additive per-layer embedding bias a "gate" unless there is a literal gating unit; do not call a wrong-direction filter "ungated" or "flipped QE" when plain phrasing (`QE filtered in X→en direction only`) states what actually happened.
   - **Context-dependent labels:** use `anchor` / `core` only when comparing a fuller set against a fixed subset, not in standalone titles.

3. **Match numeric precision to uncertainty, and never split unsaturated pilots into separate claims.**
   - Round talk numbers to the last informative digit (e.g., 3 decimals for MetricX-24; drop trailing digits when a 95% CI includes 0).
   - Pick one byte-unit convention across the deck (e.g., `GB` everywhere with a single `*` binary-`GiB` note on Slide 1) rather than mixing `GB` and `GiB`.
   - Do not break an unsaturated intermediate pilot out as its own waterfall bar or separate claim; only break out steps that independently test a distinct method's effectiveness.

4. **Always include the untouched baseline—especially to expose metric blindness.**
   - Even when an untouched baseline obviously fails a new objective (e.g., formal output evaluated against an informal reference), report its metric score in the table: it calibrates whether the automatic metric is blind to the target attribute (register, style, adequacy) and motivates dedicated compliance checks.

---

## 3. Candidate Lightweight `talk check` / `talk shots` Additions

- **Bare-count lint:** warn on `k`/`M`-suffixed numbers in `.sub` cells with no following unit/noun (catches `1.5k` missing `steps` or `pairs`).
- **Mixed byte-unit lint:** warn when a deck mixes `GB` and `GiB` (or `MB` and `MiB`) without an explicit convention note.
- **Over-precision lint:** warn on 4+ decimal digits in talk tables/charts when sibling cells use ≤ 3 decimals or sit beside `CI incl. 0`.
- **Orphan-wrap check (`talk shots`):** flag `.diff-row` or card lines whose final wrapped line contains a single short word.
