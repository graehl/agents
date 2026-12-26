# Paper talk — evidence

## 2026-12-23 — talk-first troubleshooting rescued `loo-unlearn-filter` after a hard-to-follow 4-page venue compression

Contributing-model: 4-neon-high

### Incident & honest assessment (`~/draft/research/loo-unlearn-filter/`)

We started with a genuine, interesting empirical finding (*curvature-selective
weight shrinking recovers memorized flipped labels on RoBERTa and memorized
non-speech poison on Lao w2v-BERT*) accumulated inside a continually grown long
manuscript (`index.qmd`). When graehl asked for a 4-page venue version
(`_interspeech.qmd`, Interspeech 2027 4+2), compressing that long draft straight
into 4 pages produced a **poorly prioritized and extremely hard-to-follow
paper**:

- It crammed too many co-equal mechanisms and numbers into dense prose (CSF,
  APU-Multi, SR-2Half, Dual-Regime Gate, EK-FAC/DataInf, 4 domains, nested
  bootstraps) without organizing around what a practitioner actually has in
  hand.
- It led with shrinking as a general late filter instead of establishing up
  front that logged training loss beats every late probe when you own the run.
- It obscured crucial failure boundaries and confounds (Lao audio-length
  shortcut and YODAS-vs-FLEURS source confound; APU collapse once length is
  matched; no test on realistic weak-recognizer speech errors; no check of
  shrinking toward zero on pre-norm/gated modern architectures).
- Even text-only patches to the 4-page draft (`bd98aa929`) only patched framing
  around the same dense structure rather than fixing priority and missing
  evidence.

### Why leaving the draft stale and troubleshooting via the talk worked

Switching to `research/loo-unlearn-filter/talk/talk.md` (deliberately leaving
`_interspeech.qmd` stale while iterating on slides + spoken notes via unrolled
`steps.html` / `talk.html`) made the work materially clearer, more practical,
and more honest:

1. **Forced prioritization:** having to state one claim per slide and put the
   strongest rival on the main path immediately restructured the story around
   graehl's four-row *"what you have in hand"* table.
2. **Bias toward one-comparison visuals and concrete specimens:** putting
   Serbian swaps, random words, and weak-recognizer errors on one scale with
   starting loss exposed that shrinking misses weak-recognizer errors (`43%–54%`
   CSF vs `63%–65%` finished loss) and that a median-loss switch misroutes them.
   Concrete specimens exposed Haitian raw-digit English TTS readings (`1939` ->
   `"nineteen thirty nine"`) and Serbian garbled recognizer words (`"ou ... sr
   ... sih"`).
3. **Rapid experiment discovery:** talk review directly triggered decisive
   follow-up experiments that the 4-page draft never demanded: `exp8_fade`
   (ruling out per-step fade), `exp8_lao_move_back` & `exp8_sr_relearn_back`
   (confirming 50% move-back + 2-half relearn across Serbian 3 seeds and Lao
   matched pairs), `exp5_transfer` (showing 80%-kept overshoots on ModernBERT
   and equal shrinking collapses on Qwen2.5-0.5B), and the Haitian CPT +
   digit-split audit separating ranking AUROC from downstream WER.
4. **High-signal human review UX:** skimming the unrolled slide+notes page also
   caught presentation and conceptual bugs in seconds—ambiguous phrasing
   (`"add silence"` vs `"silent-input (text-only) loss"`), move-back's
   post-`start` boundary (cannot easily expose upstream data baked into
   `start`), whether shrink/move-back was applied before vs after 2-half
   relearning, and SVG-card unreadability on mobile (`375×812`).

### Scope, boundary, and untested autonomous hypothesis

- **Human UX vs autonomous agent hypothesis (graehl, 2026-12-23):** The
  human-in-the-loop talk review clearly feels easier, more engaging, and
  roleplay-motivated (*"imagine saying this to an audience and showing this
  slide"*). graehl suspects an autonomous agent-only version of talk
  troubleshooting would also outperform long outline/draft iteration, **but
  there is no evidence yet**—we have not tested whether an agent simulating
  giving a talk catches the same prioritization and taste failures without
  human skimming.
- **Role of `paper-outline`:** Keep `paper-outline` for the compact
  reproducibility/evidence/definition ledger; avoid prolonged narrative or
  structural iteration in outline prose. The advised sequence is: compact
  outline (claims, definitions, flat evidence matrix) -> talk troubleshooting
  (priority, one-comparison visuals, specimens, human review) -> venue paper
  draft.

## 2026-12-24 — encourage assertive `[?]` speculation in speaker notes to prime understanding and germinate cheap tests

Contributing-model: 4-neon-high

- **Directive (graehl, 2026-12-24):** Unmarked speaker notes should be
  supported by runs by default (or overwhelmingly standard field folklore,
  acknowledging folklore is occasionally overturned). Beyond that, speaker
  notes are encouraged to include speculative mechanistic links / "just-so"
  stories as cognitive-map helpers and mnemonics for speaker and audience,
  stated assertively to prime intuition—unlike papers, where those belong in
  tentative open-questions framing. Tag speculative notes compactly with `[?]`
  (or `[hyp]`) rather than padding spoken prose with verbose disclaimers (the
  speaker already knows how to voice a `[?]` tag appropriately).
- **Experimental payoff:** Writing concrete, falsifiable hypotheses into talk
  review repeatedly germinated cheap, decisive probes during
  `loo-unlearn-filter` (e.g., questioning `"halfway"` spawned the `1%–100%`
  move-back sweep revealing two regimes; questioning post-relearn step-back
  uncovered Lao `+16.9` pt ALL and Serbian `weak40` `+5.4` pt rescues;
  questioning autoregressive decoder vs encoder memorization spawned selective
  move-back probes). Recording `[?]` directly in notes keeps those leads
  visible so cheap confirmation/disconfirmation runs happen before paper freeze.

## 2026-12-24 — one page, reveal.js in place of Slipshow, charts from numbers

Contributing-model: opus-5.6

- **Directives (graehl, 2026-12-24):** the reader and viewer experience comes
  first, and presenting may stay a sketch; all views may share one static file
  with a bar that can be dismissed, reachable from a single link; default to
  `talk.html`, with slides beside notes as the other view advised for readers;
  "there is no reason to use slipshow", and reveal "sounds much more plausible
  as a technical shortcut"; the build should state the file's project path,
  since the artifact link was not the one wanted; figures had subpar type and
  "arbitrary and primary" colors, so common cases may carry data with a hinted
  look.
- **Why reveal.js:** it already ships in the Quarto the build needs, is MIT,
  nests detours below a slide, and has a speaker window. Slipshow played
  detours after the last beat and was GPL-3.0.
- **Why roles:** both talks used Tailwind primaries per idea. The palette was
  searched for text contrast of at least 4.5 and passes the `dataviz` all-pairs
  checks except a warning between green and brick (color-blind distance 6.3), so
  those two always need words as well.

## 2026-12-26 — MADLAD-400 talk review lessons & low-false-positive `talk check` lints

Contributing-model: 4-neon

- **Source:** Live authoring/review iteration on
  `~/draft/research/mt/papers/madlad-400-generalist-mt/talk/talk.md` (distilled
  in `gaps/sketches/talk-authoring-and-tooling-lessons-2026-12.md`) and
  5-deck smoke check across `talk_build/specimen/talk.md` and the 4 `~/draft`
  talks.
- **Why promoted:** Recurring cold-reader failures—bare `1.5k` sub-captions,
  internal codenames (`add8`, `W1`, `si+sq`), figurative mechanism names
  ("gate" for an additive bias), missing untouched-baseline scores hiding
  metric blindness, mixed `GB`/`GiB`, and mismatched table column decimals—all
  surfaced repeatedly during live review and generalize across talks (and, for
  the non-slide subset, into `topics/technical-writing.md`, keeping standard
  SI/IEC byte units in papers).
- **Tooling lints added (`talk_build/check.py`):** `mixed-byte-units`,
  `bare-sub-count`, and `inconsistent-decimals` (segmenting tables by `.apart`
  and ignoring non-numeric cells, integers, scientific notation, and
  parentheticals). Smoke-tested on 5 decks: 0 warnings on `specimen`, `madlad`,
  and `hybrid-transcript-repair`; caught real bare `1k` counts and mixed
  column decimals in `multilingual-asr-consolidation` and `loo-unlearn-filter`.
  Orphan-wrap checking was intentionally skipped to avoid noisy layout false
  positives.
- **Checked:** 74 and 95 slide images of the two talks without an error, a
  network request or overflowing text; Inter's extra width made two
  hand-placed labels collide until hand-drawn text was set tighter.

## 2026-12-24 — a speaker's window of our own, priorities, keyed reading, tooltips

Contributing-model: opus-5.6

- **Directives (graehl, 2026-12-24):** a clock counting up beside the notes is
  distracting; a target time, with an advised default, and a subtle pace;
  priorities on main and detail slides; future notes visible and dimmed, with
  the mouse wheel on them. In reading: the bar must not take the keyboard,
  arrows step through notes as pointing does, Tab goes to the next detail from
  the current place without the standard focus ring, and an opened detail
  scrolls into view. Table labels, columns first, take tooltips, prompted by a
  column head "Weak recognizer" (a source of errors) above a row "Whisper on
  silence" (a detector), neither explained.
- **Why not reveal's window:** its template is fixed, shows one note at a time,
  and drives two copies of the page by messages, which needed a workaround to
  keep them from undoing clicks. The page now draws the window itself, so there
  is one state and no message.
- **Wheel, a choice:** it scrolls the notes and never moves the talk, since a
  trackpad would show the audience several clicks at once.
- **Pace, a choice:** it is off only beyond half a minute or 8% of the target,
  and suggests cutting only what the author marked.
- **Review:** a second reader's probes found ten defects that the tests had
  passed, among them that going back for a question marked delivered slides to
  be skipped, and that closing the window lost the clock. All are fixed; the
  views and the window had also run in Firefox before the fixes.
- **Not tested:** a real projector, a clicker, Safari, or an audience.

## 2026-12-24 — spoken-note language discipline (plain indicative prose, no wordplay, explicit metrics)

Contributing-model: 4-neon-high

- **Directive (graehl, 2026-12-24):** Explicitly directed adding spoken-note
  language notes (*"ok, add some (not too specific but examples permitted)
  language notes for talks"*) after reviewing
  `~/draft/research/speech-recognition/papers/multilingual-asr-consolidation/talk/talk.md`,
  which surfaced four recurring LLM spoken-note habits that read poorly aloud:
  1. Imperative punchlines (`"Do X, and [Y]"`: *"Add Romance languages without
     replaying Swedish and..."*, *"Average specialists and..."*) introduced
     during editorial rewrites and copied forward.
  2. Untranslated/cutesy wordplay (*"a churchyard turns into gibberish"*
     referring to unglossed Swedish `kyrkogården` on the slide) — live
     listeners cannot rewind to decode clever references.
  3. Vague euphemisms and unitless bounds: calling unguarded `+10.0` pt
     forgetting *"drift"*, and writing bare *"at +0.18 max"* instead of
     *"within +0.18 WER"*.
  4. Needless verification/filler phrasing (*"Hashing live weights shows..."*,
     filler *"exact"* on fleet selection or paired checks).
- **Trace check:** Rules are scoped to `topics/paper-talk.md` § Writing the
  notes (not boot-loaded) with an explicit escape hatch (*"unless the method
  itself is the claim"*) so genuine contrasts (e.g., exact solver vs.
  heuristic, or `"Exact match"` on a transcript card) stay untouched.
