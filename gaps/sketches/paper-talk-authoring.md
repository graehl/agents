---
slug: paper-talk-authoring
noticed: 2026-12-22
where: topics/paper-outline.md; topics/paper-writing.md; topics/document-writing-browser-interactive.md
---

**Outcome:** an agent-native authoring and live-presentation system for
technical/research talks built on a local-first HTML/Canvas scene graph, with
inline on-canvas feedback, a 3-key clicker state machine, local streaming ASR
and room-audio telemetry, and an optional monochrome AR-glasses presenter HUD.
The actionable subset—how a talk relates to a `paper-outline` vs. a written
paper, and the agent authoring and inline-review instructions—is intended to
graduate into a dedicated topic (e.g. `topics/paper-talk.md`) once piloted.

## Relationship to paper outline vs. written paper

*(Intended core of the future topic.)*

A talk is a sibling projection of the research's **evidence spine**, not a
paragraph-by-paragraph compression of a finished written manuscript.

- **Derive from `paper-outline`, not from prose.** The outline already holds
  the atomic, verifiable units a talk needs: numbered claims, definitions,
  current method, evidence matrix, baselines, ablations, negative results,
  alternative explanations, and provenance locators. Building a talk from the
  outline avoids stripping out journal-prose padding and lets a talk exist
  *before* or *in parallel with* `paper-writing` (e.g. lab talks or workshops
  while some rows are still `TBD`). Delivering an early talk also stress-tests
  the framing and exposes missing controls before committing to a written
  paper form.
- **Talk-first refinement → separate write-after paper or edited blog post.**
  It is intended that one may refine the presentation *first*—iterating on
  narrative order, structure, and visual assets on the live canvas—and then
  reuse that refined narrative order/structure and visual elements while
  authoring venue-appropriate prose, math, and citations in a separate
  downstream document (`paper-writing` / `blog-post-writing`). The unrolled
  viewer lightly polishes `speakerNotes` for skimming without turning them
  into full prose. Rather than forcing one over-complicated format to compile
  both a live interactive talk and a venue manuscript, keep the talk beside
  the manuscript (`research/<program>/papers/<paper-slug>/talk/`), sharing
  the underlying evidence spine (scripts, data, provenance locators) and
  reusing narrative structure and visual assets where they fit.
- **Creating a presentation from an existing paper (reverse entry point).**
  When a written paper already exists (ours or someone else's), do *not*
  compress it section-by-section or paste dense paper figures onto the Stage.
  The future topic needs explicit process/instructions for this path:
  1. *Extract the evidence spine*: pull out the core claims, baselines,
     ablations, negative results/boundaries, symbol dependency order, and
     underlying figure data/scripts.
  2. *Rebuild an oral arc for the target duration*: decide what earns a slot
     on the lean main spine vs. what moves to `Down` detours or searchable
     appendix beats.
  3. *Re-project dense visuals*: derive simplified stage views or progressive
     highlight steps for every paper figure/table, keeping the full paper
     figure one `Down` press away.
  4. *Verify fidelity*: check every stage number, baseline, and caveat
     against the source paper so compression never inflates claims.
- **Audience register (specialist room vs. "HN reader" cut).** Fundamentally
  the same audience—even fatigued experts in a conference room want a crisp
  hook and visual mental model before formalism. The real deltas for a
  specialist room are narrow: (1) standard-for-field terms and compact math
  notation are more likely to carry immediate value without unpacking (fresh
  notation or coined definitions may still be necessary on stage, and should
  always take a tutorial bent—shown alongside a concrete example or
  visualization rather than as a bare symbolic definition), and
  (2) brief **cite tags** as related material is introduced add orientation,
  *strictly* for well-known citations the room will recognize (unrecognized
  cites add clutter on stage and belong in `Down` notes or the paper). A
  broad technical / "HN reader" cut simply trades those shortcuts for a bit
  more accessible motivation and intuition while keeping the same evidence
  spine.
- **Own an oral, depth-layered form.** A written paper linearizes derivations,
  ablations, and edge cases into sections and appendices. A talk keeps a
  lean **main spine** (visual-first beats, progressive reveals, interactive or
  zoomable figures) and pushes technical depth—derivations, full ablation
  tables, code, failure analyses, backup slides—into explicit **`Down`
  detours** attached to the relevant beat.
- **Three synchronized views from one source:**
  1. **Stage view** (projector/stream): full-bleed DOM + Canvas/SVG/WebGL +
     live widgets, zero chrome, continuous state transitions.
  2. **Presenter HUD** (laptop/tablet window or AR glasses): current/next
     beat, available `Down` depth, pacing/slack, out-of-band cues, Q&A queue.
  3. **Published online views (alternate builds from the same file format):**
     - **Unrolled viewer** (blog/online default): skimmable, scrollable, and
       expandable (not page-advance), unfolding the main spine with a calm
       **2-column visual + notes** layout—avoiding distracting scroll-rate
       mismatches or continuous scroll-linked animations. Where a visual can
       reflow cleanly, reflow it to minimize off-vertical alignment; when a
       visual is delicately arranged or has relative spatial geometry that
       must stay intact and width is tight (e.g. portrait phone), fall back to
       stacking the preserved visual above and notes below. In this **hybrid**
       unrolled view, key `preserveSpatial` or step-through beats can also opt
       in to an embedded slide/stage frame in place. All lightly
       polished (not full-prose) `speakerNotes` stay visible and searchable
       (no hidden tooltips or gutter leader lines), linked to visual regions
       via numbered/color/feature-coded pills with **mutual subtle lighting
       emphasis on mouseover** (hovering either a note or a visual region
       softly lights its counterpart; on touchscreens, tap-to-highlight
       dismisses on a second tap with zero reflow—except split-pane
       adjustment when the figure and all its notes do not fit on a very small
       screen—and never accidentally triggers navigation or `Down` expansions)
       and where selecting/stepping drives
       the visual through the same `speakerNotes[i].highlights`
       spotlight/expansion states used on Stage; `Down` detours and full
       figures/tables appear as explicit inline disclosure blocks (no
       unguessable click-to-expand targets). The same clicker/keyboard
       navigation (`Back`/`Forward`/`Down`) remains usable alongside
       scrolling (brief top-of-page keybind onboarding hint TBD).
     - **Explorer view**: an interactive variant of the presenter interface
       preserving live widgets, beat/depth map, `Back`/`Forward`/`Down`
       traversal, search/jump, and an optional synced narration/transcript
       drawer—avoiding the unreadable 90-slide build-step PDF.

## Formal data model and stage-density contract

*(Intended core of the future topic + schema.)*

Prior programmable-talk formats each solve part of the problem, and several
components should be reused rather than reinvented:

- **Slipshow** (`panglesd/slipshow`, academic speaker): closest precedent for
  aspect-free / unrolled talks—replaces fixed 16:9 frames with a continuous
  vertical "blackboard" of variable-height *slips* compiled from extended
  Markdown to standalone offline HTML (`{pause}` reveals, LaTeX, code-line
  highlights, speaker view, replayed hand-drawings). Missing: 3-key `Down`
  detour stacks, formal typed beat/figure-projection schema, and HMR mutual
  editor / inline agent feedback. Worth inspecting closely before designing a
  runtime.
- **Open Presentation Format (OPF)** (`openpresentation.org`): explicit
  JSON/YAML schema with decoupled asset/theme/variable registries and
  semantic regions, but targets flat PPTX/OOXML slides (no `Down` depth
  graph, no interactive HTML/Canvas widgets, no state-diff morphing).
- **Slidev / Animotion / Quarto (+ Closeread) / Touying**: strong HMR and
  state-morphing ergonomics (Slidev/Animotion), scientific code cells
  (Quarto), and 2-column sticky-visual essays (Closeread), but data models
  stay implicit in markup conventions (`---`, `:::`, click indices) and lack
  first-class `Down` stacks, pacing metadata, stage-vs-paper figure
  contracts, or element-bound agent feedback.
- **Manim Slides / Motion Canvas / tldraw**: proven for programmatic math
  animations and spatial architecture walkthroughs—treat as embeddable beat
  components rather than the whole talk format.
- **Living Papers (UW IDL)**: unified scholarly document schema with
  interactive components + static fallback + citations, but article-centric
  rather than live-talk/HUD-centric.
- **2025–2026 AI HTML slide skills** (`frontend-slides`, `html-slides`,
  `modern-ppt`): strong one-shot 16:9 CSS styling, but disposable monoliths
  without a modular beat schema, `Down` depth, hybrid unrolled view, or
  structured inline canvas review back to an agent.
- **Reusable building blocks (do not NIH)**:
  - *Local ASR + fuzzy script tracking (handles skips/improv)*:
    `guidalleprane/prompter` (`faster-whisper` + sliding-window fuzzy match +
    LAN web HUD), `silverstein/linecheck` (Tauri/Rust on-device tracking +
    stealth HUD), `wlphi/prompter` (offline Vosk / Web Speech + cue points).
  - *Even Realities G1 BLE glasses HUD*: `even-g1-web` (zero-dependency Web
    Bluetooth TypeScript SDK—browser Presenter HUD can push directly to G1
    without a native app), `even-realities/EvenDemoApp` (dual-arm BLE spec),
    `Mentra-Community/MentraOS` + `TeleprompterOnSmartGlasses`,
    `elvisoliveira/g1-open-teleprompter`.

### Hands-on evaluation (2026-12-22) and keepers

Installed and tested the top real-speaker engines locally in scratch to
separate concrete keepers from full-stack baggage:

- **Slipshow v0.13.0** (`43 ms` compile, `4.0 MB` self-contained HTML: ~163 KB
  JS runtime + embedded MathJax/fonts): **Keep** its action-on-target camera
  vocabulary (`pause`, `down`, `up`, `focus`, `reveal`) and natural
  mobile-friendly vertical flow—in a scrolled talk, `down(target)` + lighting
  (dimming prior context while keeping it visible above) is the natural
  default move, while `up(target)` marks a main-level transition that
  intentionally drops previous context.
  Useful as an initial **projection target**; reject as sole long-term runtime
  (linear scripted scrolling only, no `Down` detour stacks, no typed beat
  schema or HMR mutual editor).
- **Quarto 1.9.38 + Reveal.js (`scroll-view`) + Closeread** (`~1.9 s` compile,
  `3.3 MB` Reveal / `1.2 MB` Closeread; already our paper-authoring stack):
  **Keep** shared data/scripts/figures/citations with Quarto papers, and
  borrow **Closeread's** declarative focus-effects grammar (`scale-by`,
  `pan-to`, `hl-lines`, `focus-on`) for `speakerNotes[i].highlights[]`. Reject
  as live talk runtime (~2 s full Pandoc rebuild breaks instant mutual HMR
  editing; Reveal and Closeread are separate formats).
- **Slidev** (`2,450` npm packages resolved just for `@slidev/cli` + default
  theme): **Keep** only the standalone ideas/components—Vite HMR dev shell and
  `shiki-magic-move` (usable standalone for code morphing without Slidev/Vue).
- **Confirmed lightweight component keepers:** `shiki-magic-move` (code
  morphing), `KaTeX` (fast small math over MathJax), `even-g1-web` (BLE G1
  HUD), `faster-whisper` + `guidalleprane/prompter` fuzzy alignment pattern,
  and `Manim`/`tldraw` strictly as optional embedded beat widgets.

### Proposed file type (3-layer typed schema)

A talk is a directory (or compiled JSON manifest) validated by a formal
schema, cleanly separating the **deck graph**, **per-beat modules**, and
**sidecar review/recording artifacts**:

1. **Deck manifest (`talk.yaml` / `talk.json`)**: `schemaVersion`, `id`,
   `title`, `paperRef` (pointer to `paper-outline` / manuscript), shared
   `data` and `assets` registries (referencing the paper's `scripts/` outputs
   directly), `budget` (target duration), ordered `spine` of beat refs, and
   searchable `appendix` beats.
2. **Beat module (`beats/<beat-id>.*`)**:
   - *Provenance & dependencies*: `id`, `claimRefs` (numbered claims in
     `paper-outline`), `defines` / `requires` (symbols/terms, powering live
     omission checks on the HUD).
   - *Pacing, speaker notes & HUD*: `timing: { estSec, priority: core | trim | detour }`,
     `speakerNotes`: ordered list of **outline/bullet-form** note items (the
     primary specification of narration, optionally paired with realized
     spoken text when performed), where **each speaker note item specifies at
     minimum its own visual highlight locations** (`highlights[]` targeting
     `elementId`s, equation terms, plot series, or canvas regions); plus
     `hud: { bridgeToNext, cues }`.
   - *Stage composition*: semantic `layout` slot + typed `elements[]`, each
     with a stable semantic `id` and optional declarative `steps` (state-diff
     overrides for progressive focus). Beats are **aspect-free /
     reflow-capable by default**—since most beats do not depend on fixed 16:9
     pixel coordinates—and explicitly flag `preserveSpatial` only when a
     diagram has load-bearing 2D spatial relationships that must stay intact
     across viewports (Stage, Explorer, and Unrolled).
   - *Depth*: `down[]` stack of child beats (derivations, full tables,
     ablations, code, failure cases).
3. **Sidecars (outside the talk source)**: `.feedback/annotations.jsonl` for
   inline review/reader comments and `recording/alignment.json` for
   beat-aligned audio and video export.

### Stage-density contract for figure-like items

A 10–25 minute talk is **attention-budget-constrained** rather than
page-budget-constrained, so it typically carries **more visual specimens**
than a 4–8 page paper on the same work (worked examples for fresh notation,
intuition diagrams, single-claim chart slices, failure cases)—each **much
sparser** than a paper figure (the write-after paper later selects and packs
the strongest specimens into denser multi-panel figures).

Dumping a hyper-dense paper figure (multi-panel subplots, many series, tiny
legends, large tables) onto the Stage—or showing a sharp, surprising visual
*before* verbally contextualizing it—forces the audience into visual
decipherment and alignment, reducing retention of what is said. The data
model enforces a **short/stage version** and **context-before-sharpness** by
construction:

- **Stage view vs. full view**: every `figure`, `table`, or `diagram` element
  on the main spine specifies either a **stage projection** over the shared
  data/generator (`focus`, `highlightSeries`, `simplifyLabels`, `annotate`,
  `step`) or a dedicated simplified `stage` graphic distinct from the `full`
  paper asset. Raw paper figures/tables on the main spine without a stage
  projection (or explicit `simple: true`) are flagged by the schema/linter.
- **Extreme blur-first & selective unblurring (inverse of highlighting; Stage
  and video only, not self-paced unrolled reading)**:
  when a complex visual enters while the speaker is still establishing
  context, render it **heavily blurred** (silhouette only—no readable labels
  or curves to decipher prematurely), then **unblur each element as it is
  mentioned** (via `speakerNotes[i].highlights[]` masks/targets). Unmentioned
  parts stay unreadable so they cannot steal attention; previously explained
  parts can remain sharp or settle into softly dimmed context.
- **Persistent visual environment + dynamic signaling over rapid churn or
  laser pointers**: for multi-part technical explanations, prefer establishing
  one stable visual environment and spending structured minutes stepping
  through it—using smooth state transitions (dimming non-focal context,
  spotlighting, or bounded focal expansion of the pointed-to region) rather
  than rapid meme/signpost slide churn (seductive details + loss of spatial
  anchor) or jittery physical laser pointers. Full hyper-dense paper
  figures/tables still live in a `Down` detour (one click away in Q&A, and
  always inspectable in the async reader/explorer view).
- **Typographic emphasis + lighting**: pair spatial lighting (dimming
  non-focal context to ~40–55% opacity) with deliberate face/axis shifts so
  emphasis changes semantic register without colored-box clutter:
  - *Superfamily semantic roles* (matched x-height/proportions, e.g. IBM Plex
    or Adobe Source, plus CSS `font-size-adjust` when pairing families): bind
    each face to a fixed role (neutral sans = structure/labels, serif italic =
    focal claim/insight, mono = exact symbols/metrics/code).
  - *Variable-font axis transitions*: animate `GRAD` (optical grade) for
    reflow-free emphasis (no width change or line-wrap jumps) and subtle
    `CASL`/`slnt`/`opsz` shifts for focal voice changes.
  - *Nested visual internals*: nested image, stroke/hand-drawn, SVG, and 3D
    components can also expose internal spatial anchors and lighting (e.g.
    SVG node IDs, normalized region masks over images/strokes, or 3D scene
    node highlights/spotlights)—mechanically trickier than flat DOM nodes,
    but addressable through the same `highlights[]` target contract.
- **Pace-sweeping highlights (with or without ASR)**: focal highlights,
  lighting, and typographic emphasis sweep smoothly across the visual
  highlight locations attached to each `speakerNotes` line—either aligned
  live by local ASR against the speaker notes or driven without ASR via
  clicker sub-steps or gentle timed pacing (always yieldable to clicker
  control).

## Authoring paradigm and agent-native format

*(Intended core of the future topic + authoring toolchain.)*

To make agent authoring and iteration fast and reliable, eliminate translation
overhead between visual geometry and source code:

- **One module per beat, stable semantic IDs.** Each main-spine beat is its
  own small file or delimited block (with its `Down` stack nested inside), and
  every visual element carries an explicit `id` (`el="rank-plot"`,
  `el="takeaway"`) plus dev-mode `data-src` file/line attributes. Editing beat
  7 never touches or reloads the rest of the deck.
- **Semantic layout primitives over pixel nudging.** Beats declare intent and
  data (`split-60-40`, `focal-figure`, `code-step`, `equation-block`,
  `bento-grid`), while a shared theme owns typography, spacing, and contrast.
  The agent drops down to raw Canvas/SVG/D3/WebGL only inside isolated
  bespoke-diagram components.
- **State-diff transitions.** Consecutive beats and `Down` steps declare
  target states for shared element `id`s; the runtime morphs between them
  (FLIP / View Transitions: position, scale, opacity, highlighted subset,
  interactive plot parameters) instead of requiring hand-coded animation
  timelines.
- **Headless layout/geometry self-check.** A fast CLI step renders only
  modified beats in headless Chromium and outputs PNGs plus a DOM geometry
  audit (text overflow, overlapping bounding boxes, off-screen elements) so
  the agent catches collisions before human review.
- **Speak-first drafting (optional entry point).** Record a 5-minute rough
  spoken explanation; local ASR transcribes it, and the agent segments the
  argument into a main spine + `Down` detours with initial visuals so
  authoring starts by editing a live canvas rather than a blank deck.
- **HMR mutual editor (standalone or YA app pane).** Use existing HMR
  tooling (e.g. Vite HMR) to host a live *mutual* authoring interface—either
  standalone in a browser or embedded in the Yep Anywhere (YA) app pane
  beside the agent conversation. Both human direct-manipulation/inline pins
  and agent file edits hot-swap in place while preserving the active beat and
  `Down` depth, avoiding the reload-and-reinterpret friction of a static
  browser-loaded script.
- **Lean presentation runtime + two delivery modes.** Presenting does not
  depend on a heavy third-party slide framework (Reveal.js, Slidev, etc.); it
  uses a small, purpose-built runtime we define around the 3-key state
  machine, state-diff transitions, Stage/HUD/Reader views, and the local state
  stream. That runtime runs in two modes:
  - *Standalone bundle mode (starting point)*: compiled to static HTML+JS—a
    self-contained zero-Wi-Fi bundle with no dev server or authoring
    dependencies (for archival, sharing, static interactive publication, or
    hostile conference Wi-Fi). Non-web viewers (e.g. native, video, or glasses
    renderers) may be added later on top of the same beat graph / state
    stream, starting with static HTML+JS. Richer published features—reader
    comments anchored to `beatId`/`elementId` (reusing the annotation schema),
    popular-spot / detour-engagement logging, and recorded beat-aligned audio
    (both interactive playback and video export suitable for YouTube)—layer on
    top when a lightweight backend or media pipeline is available.
  - *Live-agent presentation mode*: Stage/HUD served directly as a mode of the
    full HMR authoring shell (with the full library set and agent bridge
    live), enabling on-the-fly beat edits, plots, and synthesis during Q&A or
    discussion.

## Inline on-canvas feedback protocol

Upgrades the lightweight inline HTML comment-box pattern (previously tried on
printed-page material in `~/draft` `pii`) into a structured, batchable review
protocol:

- **Element-bound pins.** In Author/Review mode, clicking an element (or
  dragging a region / drawing a rough arrow) writes a structured record to a
  local sidecar file (e.g. `.feedback/annotations.jsonl`) via the dev server:
  - `beatId`, `downDepth`, `viewport`
  - `elementId` + `data-src` locator + bounding box
  - optional dragged region / sketch overlay + auto-cropped local PNG
  - `comment` — typed or **push-to-talk local voice note** (pointing at a
    plot and speaking *"make this curve red, drop bullet 3, move the proof
    into a Down step"*)
  - optional 1-click intent chip: `tweak`, `rewrite`, `move-to-down`,
    `redraw`, `cut`
- **Batch-and-resolve loop.** Walk through the talk with the 3-key clicker,
  dropping 6–10 pinned comments without stopping to wait. Tell the agent to
  process open annotations; because every pin maps directly to `beatId` +
  `elementId` + `data-src`, the agent edits beats in parallel, runs the
  geometry audit, and marks pins `resolved`. On reload, resolved pins offer a
  quick before/after toggle to accept or re-open.
- **Direct manipulation for trivial tweaks.** Dragging a split ratio, nudging
  a callout anchor, fixing a typo in-place, or reordering beats in a strip
  writes straight back to the beat's declarative props without an LLM
  round-trip.

## Supervised out-loud read-through and timing calibration

Human co-authors rarely rehearse an agent-drafted script out loud early
enough; if the co-author stumbles or has to squint to understand a beat, the
audience will certainly be lost. The authoring app turns the first out-loud
read-through into a rewarding, instrumented pass:

- **Live motivation & budget feedback**: a visible progress/coverage bar fills
  as beats are read out loud, alongside real measured duration vs. target talk
  budget, giving tangible satisfaction for completing the read-through.
- **Word-level ASR alignment + calibrated duration cache**: hook the authoring
  app to an ASR with fine word/pause timing. The speaker reads freely
  (improv and paraphrasing permitted). Unchanged text spans cache their
  measured spoken duration—including **natural pauses for visual digestion**
  of figures/equations on first sight, which a flat WPM estimate misses.
  Later edits fall back to the speaker's calibrated rate for modified spans
  only.
- **In-stream asides as implied edits**: while reading, the speaker can speak
  meta-asides directly into the same audio stream (*"aside: drop that
  caveat"*, *"wait, why does rank-16 plateau—clarify this"*). The agent
  separates talk speech from meta-asides and converts asides (and
  clarification questions) into pinned inline annotations/implied edits on the
  active beat and clause—no stopping to type.

## Live presentation runtime

- **Zero-Wi-Fi local bundle, minimal runtime.** The built talk runs off
  `localhost` in a browser on our own lightweight presentation runtime (no
  third-party slide framework), with bundled fonts, assets, live widgets, and
  local ASR, and Stage/Presenter HUD windows synced via `BroadcastChannel` or
  a local WebSocket.
- **3-key clicker state machine (`Back` / `Forward` / `Down`):**
  - `Forward`: advances to the next beat on the *main spine* (if currently
    inside a `Down` detour, pops cleanly back to the next main beat so the
    speaker is never trapped in a branch).
  - `Down`: steps deeper into the current beat's detail stack.
  - `Back`: pops the navigation history stack (strict undo of the last
    transition—whether `Forward`, `Down`, or a voice jump—rather than
    geometric left).
- **Speech recognition (two distinct modes):**
  - *Implicit speech-to-outline alignment (clicker-driven default)*:
    advancing beats stays clicker-driven by default because paraphrasing,
    improv, and speaking errors make fully autonomous progression prone to
    unpredictable misfires. Always-on local alignment tracks spoken position
    against the beat graph without stealing clicker control, driving pacing,
    omission checks, and optional pace-sweeping highlights.
  - *Free-ramble / semantic-follow mode (opt-in)*: an experimental mode for a
    speaker with strong command of the material backed by a rich arsenal of
    beats—the speaker rambles in whatever order fits the room while the
    runtime continuously matches speech to the beat graph. Two viable display
    modes:
    - *Private-HUD default*: queue the top \(n\) candidate jump beats on the
      Presenter HUD for one-tap confirmation while keeping the Stage clean.
    - *Shared-stage perimeter mode*: shrink the current frame slightly on the
      presentation screen and surface \(n\) next candidates semi-legibly
      around its perimeter, letting the presenter interact with the same
      display as the audience (selecting one explicitly, or auto-jumping to
      the top match with hysteresis if none is chosen).
  - *Live presentation-edit (+ navigate/search) agent (live-agent mode)*:
    when presenting from a networked laptop in **live-agent presentation
    mode** (running as a presentation mode of the full HMR authoring shell so
    all authoring libraries and the agent bridge are present), route voice or
    typed commands to an agent that can **navigate and search** across beats,
    paper source, and repo artifacts (*"jump to the ablation table"*, *"show
    the kernel from `trainer.py`"*) and **edit or synthesize beats on the
    fly** during Q&A or discussion (*"plot A vs. B from the eval CSV"*,
    *"highlight that outlier row"*, *"sketch a quick comparison diagram"*).
    Edits hot-swap cleanly via HMR, with a HUD preview-before-project toggle
    to avoid projecting half-baked frames. Core playback, 3-key navigation,
    and local ASR still work offline (or via the standalone bundle).
- **Out-of-band cues and room telemetry:**
  - *Dynamic time-budgeting*: each beat carries an estimated duration and a
    cuttability tag (`core`, `trim`, `detour`). Elapsed time + speech-aligned
    position produce real-time slack (`-1m 10s`) and concrete recovery moves
    (*"skip `Down` on next 2 beats"*, *"+2m spare: safe to run live demo"*).
  - *Silent continuity cues*: 1-line next-beat transition bridge (avoiding the
    click-then-glance pause), transcript-based dependency/omission checks
    (e.g. *"define \(\tau\)"* before a beat that uses it), and speaking-rate
    or mic-clipping warnings.
  - *Room audio over audience CV*: a room-facing mic (separated from the
    speaker lapel via AEC) detects laughter, applause, and restless murmur,
    and **transcribes mumbled audience Q&A in real time** so the HUD can
    pre-stage the matching appendix beat before the questioner finishes.
    Camera stays presenter-facing (framing/compositing for hybrid talks)
    rather than aimed at a dim audience; an optional QR backchannel handles
    opt-in *"too fast / lost me / question"* signals cleanly.

## AR glasses Presenter HUD (optional hardware subscriber)

Monochrome waveguide glasses with no camera (Even Realities G1/G2-style) solve
the lectern/eye-contact problem without privacy or NDA friction. By default,
their tight display constraints (~3–5 short lines pushed over BLE at ~1–2 Hz)
encourage a minimal instrument cluster rather than a wall of prose (though full
verbatim "read this out" teleprompter-on-glasses modes may prove superior for
some applications and remain an unproven option worth testing):

```text
14:20 / 20:00   [-1m10s  skip ↓]
NEXT → Why rank-16 plateaus
[!] define τ    |  ↓ CUDA detour (2m)
```

- **Default-quiet**: stays near-blank (time slack + 1-line next-beat bridge)
  during normal flow; flashes transient alerts (`FAST`, `define τ`, or live
  Q&A transcript + suggested appendix beat) only when triggered.
- **IMU glance-to-expand**: slight head-tilt or clicker long-press reveals
  the current beat's 3-bullet cues, then auto-fades back to quiet.
- **Decoupled state stream**: the lectern laptop runs the Stage renderer,
  local ASR, room audio, and beat state machine, publishing a tiny JSON state
  stream (`current`, `next`, `depth`, `slack`, `alert`). The browser Presenter
  HUD and the BLE glasses bridge are interchangeable subscribers.

## Automatic performance into video

Because every beat carries `speakerNotes` lines with per-line `highlights[]`
targets, deterministic HTML/Canvas state transitions, and timing/priority
metadata, a talk can be **performed automatically into video** (for YouTube,
virtual conference uploads, or async sharing):

- **Audio track (bullet-first realization)**: specify narration first as
  concise `speakerNotes` bullets, then realize and speak it as a human
  presenter would—either via a human recorded out-loud performance or
  agent-realized speech + TTS—using word-level timestamps to drive exact
  `highlights[]` sweeps, state-diff transitions, and natural visual-digestion
  pauses.
- **Deterministic render & YouTube upload bundle**: capture the Stage
  deterministically via headless Chromium (virtual-time frame stepping) +
  FFmpeg, emitting a turnkey package for authors putting a paper on YouTube:
  muxed video with embedded chapter bookmarks, a generated 1280×720
  **thumbnail** (rendered from the talk's focal visual + short headline),
  **bullet-default subtitles** (concise `speakerNotes` bullets as the clean
  default caption view, alongside optional verbatim SRT/VTT captions), a
  ready-to-paste **description** (prominently featuring the published
  **unrolled viewer URL**—GitHub Pages or self-hosted—plus paper/code links
  and the timestamped outline/chapters `00:00 ...`), and an optional
  **pinned-comment** draft (e.g. unrolled-talk link, key takeaways, `Down`
  deep-dives, or Q&A prompts).
- **YouTube-wrapped interactive companion (working around YouTube's link
  limits)**: YouTube restricts clickable video-surface overlays (Info Cards
  require Partner Program for external links and cannot jump to an external
  outline). Embedding the YouTube upload inside our own hosted
  unrolled/explorer page via the YouTube IFrame Player API (`getCurrentTime` /
  `seekTo`) combines YouTube's video CDN with a synced clickable outline,
  in-surface citation/link bookmarking, and `Down` detours.
- **Duration cuts from one source**: filter by beat `timing.priority` and
  `Down` inclusion rules to render multiple cuts (e.g. 5-minute lightning
  summary vs. 15-minute conference talk) from the same talk file.
- **Tweet-thread publication bundle**: project main-spine beats into a
  ready-to-post thread of short posts (strictly `<280` characters, typically
  much shorter—distilled from each beat's headline and `speakerNotes`
  bullets, closing with the hosted unrolled-talk and paper links), each paired
  with either a static stage image or a short looping/mouseover video
  animation rendered from the beat's focal state transition via the same
  headless Chromium + FFmpeg pipeline.

## Staged delivery plan

Main focus is a workflow that yields **better-written, talk-ready conference
papers**; auto-YouTube is the high-priority ancillary target.

1. **Stage 1 — Core schema, authoring workflow, and initial projection + static
   views (main focus):** own the formal beat/manifest schema and
   `paper-outline` → talk workflow. Initially **project down** from our formal
   source to existing viewers (Slipshow for scrolled talks, Quarto Closeread
   for 2-column unrolled output) to validate authoring fast with minimal
   runtime code, then introduce the lean custom Stage (3-key
   `Back`/`Forward`/`Down`) + hybrid Unrolled viewer, HMR mutual editor
   (standalone + YA app pane) with element-bound inline canvas annotations,
   and headless geometry audit. Pilot on one real paper outline, then graduate
   durable authoring contracts into `topics/paper-talk.md`.
2. **Stage 2 — Bullet-first performance & auto-YouTube (high-priority
   ancillary):** bullet-first `speakerNotes` → realized/spoken narration
   (supervised out-loud human read-through with in-stream meta-asides +
   calibrated pause cache, or agent-realized TTS), deterministic headless
   Stage render + FFmpeg into the turnkey YouTube upload bundle (video +
   embedded chapters + 1280×720 thumbnail + bullet-default subtitles &
   verbatim SRT/VTT + description with hosted unrolled URL + pinned comment),
   plus the YouTube IFrame interactive wrapper.
3. **Stage 3 — Live stage augmentation (optional modular subscribers):**
   browser Presenter HUD + BLE AR-glasses (`even-g1-web`), dynamic
   time-budgeting, local ASR omission/pace cues, room-audio Q&A transcription,
   live-agent edit mode, and opt-in free-ramble perimeter UI.
4. **Deferred:** automated ingestion of arbitrary published PDFs / arXiv
   papers into our presentation format (including generating speaker notes
   from external PDFs).

## Graduation boundary

- **Promote to `topics/paper-talk.md` after a real pilot:** relationship to
  `paper-outline` and written paper, provenance parity, spine + `Down`
  structure, agent authoring rules, inline on-canvas feedback protocol, and
  headless geometry verification.
- **Keep optional / modular:** local streaming ASR alignment, room-audio Q&A
  transcription, and the BLE AR-glasses HUD bridge—all consume the same
  presentation state stream without complicating basic talk authoring.

## Unresolved

- How interactive widgets (live plots, parameter sweeps) degrade in the async
  reader view and in static PDF export when a venue demands slide PDFs.
- Whether `Down` detours should allow nested depth (>1 level) or stay flat
  stacks per main-spine beat to keep the 3-key mental model trivial.
- How much of the inline on-canvas annotation tool should be shared with
  interactive HTML document review (`document-writing-browser-interactive`).

## Concrete format and review loop (2026-12-23)

Prefer **Markdown beat files (`beats/<id>.md`)**—or named-anchor sections in
a single `.md` for small talks—with a **brief structured header** holding
pointers to content, data, assets, layout, and metadata. The header format
itself is flexible (plain YAML, TOML, or compact JSON/JSON5); the invariant
is that an agent can make small local text edits without a full code-backed
parse → modify → rewrite round-trip.

Treat each `.md` beat as a **composition hub**, not a self-contained single
file: external rich assets (SVGs, CSVs, interactive JS/Canvas/3D modules,
video) live in their own files and are referenced from the header or embedded
inline in the `.md` with layout hints (`split`/`stack`/`spatial`, weights,
fit/align), while every rich/interactive embed defines a **rich-context
alternative** (static SVG/table or Markdown+math fallback) so `talk md`,
print/PDF, and non-JS viewers stay legible.

Give the agent one example and this instruction:

> Name the claim and point to its evidence. Pick one visual. Write the
> bullets in speaking order, tagging what to look at inline for each clause.
> Put the full comparison one level down. Keep IDs when rewording or
> reordering. Run `talk check` and `talk md`, then preview the changed beat
> in the YA side panel.

The key authoring decision is *when the audience can see each result*. In
the common case, order of first mention answers it: moving a bullet moves
its reveal in one edit, with no parallel timeline list to keep in sync and
no component code or clock in the beat file.

### A complete small example

Suppose the paper directory contains `outline.md` with claim C2 and a
generated `results/latency.csv`:

```csv
method,median_ms,p99_ms
baseline,40,90
cached,25,105
```

`talk/talk.yaml` names shared inputs once (paths resolve from the manifest):

```yaml
schemaVersion: 1
id: cache
title: "What did caching buy us?"
paperRef: ../outline.md
budget: {targetSec: 30}
data:
  latency: {file: ../results/latency.csv, key: method}
spine: [tradeoff]
appendix: []
```

`talk/beats/tradeoff.md` takes its ID from the filename. The header holds
pointers and layout; the Markdown body holds `speakerNotes` bullets with
`\( ... \)` math (per `~/ya` support) and inline `[clause]{@target ...}`
anchors:

```markdown
---
claimRefs: [C2]
defines: []
requires: [p99]
timing: {estSec: 25, priority: core}
hud: {bridgeToNext: "Why tail latency matters for interactive UX"}
layout:
  type: split
  weights: [2, 1]
  slots:
    - {element: times, fit: contain}
    - {element: question, align: center}
  narrow: stack
elements:
  times:
    type: comparison
    data: latency
    columns: [baseline, cached]
    rows:
      - {field: median_ms, label: "Median (ms)"}
      - {field: p99_ms, label: "99th percentile (ms)"}
  question: {type: text, text: "Would you enable caching?"}
down:
  - id: raw
    title: "All measured latencies by method"
    elements:
      source: {type: table, data: latency, full: true}
    notes:
      - "[Compare the two methods.]{@source}"
---

# Which requests got faster?

- [The typical request got faster.]{@times.median_ms}
- [The slow end got worse.]{@times.p99_ms}
  [Would you enable caching?]{@question emphasis=serif-italic expand=true}
```

Adding methods or metrics to the CSV expands the full `down` table while
leaving the Stage selection untouched; changing a measurement updates both.
The paper reads the same CSV directly.

### Asset, frame, layout, and continuity

Keep three choices separate: which file supplies the marks, which part of
that file is framed, and where it sits in the composition.

- **Assets and typed frame selectors:** register reusable stage assets in
  `talk.yaml` (`assets: {bars: {file: ../figures/latency-stage.svg, type: svg,
  regions: ../figures/latency-stage.regions.json}}`) and reference them as
  `stage: {asset: bars, frame: all}` (a bare file path remains shorthand for
  the whole asset). Typed selectors pick a named SVG region (`frame: p99_ms`),
  a 1-based PDF page, or a video still (`frame: {atMs: 1250}`), restricting
  available targets accordingly.
- **Aspect-free layout with opt-in `spatial`:** omit `layout` for ordinary
  flow in an explicit `order` list (implicit for one element). Allow `split`
  and `stack` to nest, with `narrow: stack` for tight viewports. For diagrams
  where relative 2D positions carry meaning, use a `spatial` group with a
  local `viewBox` and child rectangles—fit as one unit even on a narrow page.
  Only `spatial` groups take coordinates; never infer slide size from an
  asset's dimensions.
- **Cross-beat visual continuity:** allow an optional deck-scoped `morphId`
  (or `persist: true` / shared `scene`) on elements so a persistent visual
  environment can span multiple spine beats with smooth FLIP/morph
  transitions instead of hard-cutting between beats or cramming 3 minutes
  into one mega-beat.

### Focus states, inline anchors, and 3-key stepping

- **Single semantic source—never committed per-state copies:** author each
  text block, table, or visual *once* semantically and derive every focus
  state (`future`/`current`/`past`, lighting, unblur, emphasis, `view`
  overrides) from the ordered cues. Never commit redundant copies of the same
  text or figure in different highlight states; any materialized per-step
  frames or static snapshots are build/capture outputs, not authored source.
  Keeping focus and transitions semantic also leaves each viewer free to
  choose its own rendering or animation (e.g. smooth blur/unblur, `GRAD`, and
  FLIP morphing on Stage/video; calm lighting without blur in Unrolled;
  plain typographic markers in `talk md`).
- **Inline `@target` anchors drive steps automatically:** inline
  `[clause]{@target ...}` spans in the Markdown bullets derive both the
  ordered focus steps and the beat's highlight set without maintaining a
  separate `highlights` list, and provide clause-level anchors for ASR
  pace-sweeping and TTS alignment. Optional per-span attributes set semantic
  typographic roles (`emphasis=sans|serif-italic|mono|grad`), focal
  `expand=true` (spotlight-zoom keeping faint surrounding context), `light`
  (0–1), `transition`, or component `view` overrides (e.g.
  `{@times.p99_ms view.units=percent_change}`).
- **Prefix-computed `future` / `current` / `past` states:** each beat has a
  focus palette (e.g. `future: {blur: heavy, light: 0.35}`, `current: {blur:
  none, light: 1, emphasis: strong}`, `past: {blur: none, light: 0.55}`—with
  Stage keeping untargeted axes/headings clear and the unrolled reader
  starting fully legible). Compute every state from the prefix of cues so
  jumping directly to `tradeoff/2/step/2` yields the exact same state as
  stepping there. Reserve space for the largest emphasis (preferring
  reflow-free `grad`) to avoid moving neighbors.
- **Strict 3-key clicker semantics:** `Forward` advances to the next
  focus/step along the main spine (crossing beat boundaries when a beat's
  steps finish, and popping out of `Down` detours back to the next main-spine
  step); `Back` pops exact visited-state history (including step); `Down`
  enters/steps the beat's flat detail stack. Whole-beat skip is an optional
  keyboard/HUD shortcut, never a required 4th clicker button.
- **Validation rules:** check `requires` against earlier *spine* definitions
  even if a `Down` detour defines the term (a listener may never visit it).
  Count only spine estimates against the talk budget. Require every selected
  stage metric/element to get a mention.

### Figures and interactive HTML Canvas

Make every figure useful statically before adding interaction. Replacing
`times` above with a figure element keeps the Markdown notes and `@target`
anchors unchanged:

```yaml
times:
  type: figure
  paperFigure: fig-latency
  data: latency
  stage: ../figures/latency-stage.svg
  full: ../figures/latency.svg
  regions: ../figures/latency-stage.regions.json
  alt: "With caching, median latency falls from 40 to 25 ms and p99 rises from 90 to 105 ms."
  caption: "Caching improves the median at the expense of the tail."
  interactive:
    component: latency-bars
    defaults: {units: ms, scale: shared}
```

Deleting `interactive` leaves a working figure; omitting `regions` targets
`times` as a whole. For multi-panel SVGs, the generator emits
`regions.json` (`{"viewBox": [0,0,800,400], "regions": {"median_ms": [0,0,800,200], "p99_ms": [0,200,800,200]}}`)
for Stage focus masks and unrolled note selection (never applied to the
differently composed `full` figure).

For live Canvas/SVG widgets, **the component owns drawing and hit-testing;
the beat owns the explanation**. Keep JS, drawing loops, and imports in
separately tested local modules; beat headers only select registered
components and validated options. Note-level `view` overrides resolve over
component defaults so direct entry matches stepping, and reader exploration
stays local until reset or the next cue. Every non-default view carrying a
claim requires a static fallback (table or still) for text, print, and
disabled JS.

### What to carry over from Quarto paper builds

- Share figure/table labels, bibliography keys, term definitions, data
  extracts, and generators. Resolve `paperFigure` against a paper anchor when
  available; use the SVG sibling for HTML and leave PDF/float/column layout
  to Quarto.
- Follow the paper HTML convention of a captioned static block enhanced via
  `data-component` and `data-source`, reusing OJS plot data/static exports
  without requiring Quarto's execution environment in the live edit loop.
- For saved YA review artifacts, adopt the `qmd-html` receipt and
  `ya-artifact:v1` / `ya-source-target:v1` hash-bound source-mapping
  conventions (kept off the live edit path).

### Four-command authoring, review, and projection loop

One loader compiles the manifest and Markdown beats into a resolved JSON IR
(ordered steps, display values, target IDs, per-step visual states, plus a
separate dev source map) powering four commands:

1. **`talk check`**: validates the full model independently of the viewer
   (unknown fields, non-unique data keys, missing assets, dangling targets,
   unplaced elements, impossible frame selectors, `requires` order, and
   stage-density rules). Reports projection losses separately (e.g. "stacked
   split, outlined focus, omitted blur") and flags premature reveals for
   Stage rehearsal.
2. **`talk md [beat]`**: renders clean Markdown with `\( ... \)` / `\[ ... \]`
   math per `~/ya` support—tables, clickable stage-figure links, ordered
   bullets with target traces, and `Down` detours—for fast in-session prose
   review without leaving chat. `talk md --paper` groups beats by `claimRefs`
   with outline locators and full asset/data paths for write-after paper
   drafting.
3. **`talk html` / `talk watch`**: writes the self-contained Stage + Unrolled
   HTML (or serves a live HMR preview endpoint for a standalone browser or
   the YA app pane, watching referenced CSVs/figures/components, preserving
   the active view/beat/step/detail on reload, and keeping the last good
   preview visibly marked stale on error).
4. **`talk check --render [beat]`**: steps through the compiled HTML in
   Playwright at projector and narrow reader widths to catch clipping,
   overflow, and premature reveals.

### Narrow path to recorded performance

A recording sidecar lists visits in playback order (note/step path, realized
narration, audio interval, optional word-to-target cues), bound to a digest
of the resolved talk IR and assets so changed numbers or reordered bullets
prompt review before reuse. A video renderer seeks between the same
addressable Stage states on a fixed clock, generating bullet-default
subtitles, verbatim captions, YouTube chapters, description, thumbnail, and
tweet-thread clips without requiring any timing data during authoring.

Contributing-model: 4-neon
Contributing-model: 6.3-astra

## Implementation suggestions (model suggestion, non-binding)

The sketch above is clear enough to implement directly without throwaway
prototype code. Five plumbing suggestions to avoid early friction in Stage 1:

1. **Zero-Node core CLI (`scripts/talk` via `uv run --script`):** follow
   `scripts/related-work`'s pattern—one Python entrypoint (`scripts/talk` on
   `acli`) backed by a small `talk_build/` package (`ruamel.yaml` + `pydantic`
   + `watchfiles`). Keep the Stage + Unrolled viewer runtime in vanilla ES
   module + CSS (~300–500 lines, zero `node_modules` for ordinary talks);
   introduce Vite only when a talk opts in to bundled TS/Canvas widgets.
2. **One frozen viewer-agnostic JSON IR (`talk.ir.json`):** `talk md`,
   `talk html`, `talk watch`, `talk check --render`, and any future
   Slipshow/Closeread/video projection all consume the same resolved IR
   (never re-parsing Markdown/YAML in JS). Emit `sourceMap` (`beat/step/el` →
   `{file, lineStart, lineEnd}`) as a separate dev sidecar so `talk watch`
   and inline canvas annotations map back to exact source lines without
   bloating the standalone published bundle.
3. **Unambiguous inline anchor syntax:** parse `[clause]{@target k=v ...}`
   strictly when `{@` immediately follows `]`, outside `\( ... \)` /
   `\[ ... \]` math and fenced code blocks, so it never collides with
   Markdown links or LaTeX. Assign deterministic step addresses
   (`<beat>/<noteIdx>/<stepIdx>`, with optional explicit `id=...` override).
4. **Lightweight hot-swap in `talk watch`:** a small Python SSE (`/events`) +
   `watchfiles` server watching beat `.md` files, `talk.yaml`, referenced
   CSVs, and SVGs gives sub-100 ms hot-swap in the YA app pane or standalone
   browser—patching the JSON IR in place while preserving active view, beat,
   step, open `Down` detail, and scroll anchor, and keeping the last good
   preview visibly marked stale on validation error.
5. **Pilot before expanding primitives:** build the minimum viable slice
   (`comparison`, `table`, `figure` + `regions.json`, `text`/Markdown+KaTeX,
   `split`/`stack`/`spatial`) and pilot end-to-end on one real
   `paper-outline` (5–8 beats) through `talk check` → `talk md` → `talk watch`
   in YA → `talk check --render` before adding extra primitives or graduating
   settled rules to `topics/paper-talk.md`.

Contributing-model: 4-neon
