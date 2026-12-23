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

- Exact beat-definition syntax (e.g. thin TSX/MDX vs. a small typed TS/HTML
  DSL) that keeps authoring ergonomic under HMR while keeping the compiled
  presentation runtime minimal.
- How interactive widgets (live plots, parameter sweeps) degrade in the async
  reader view and in static PDF export when a venue demands slide PDFs.
- Whether `Down` detours should allow nested depth (>1 level) or stay flat
  stacks per main-spine beat to keep the 3-key mental model trivial.
- How much of the inline on-canvas annotation tool should be shared with
  interactive HTML document review (`document-writing-browser-interactive`).

Contributing-model: 4-neon

## Proposed first format and review loop (2026-12-23)

Use plain YAML for the manifest and beats. Give the agent one example and
this instruction:

> Name the claim and point to its evidence. Pick one visual. Write the
> bullets in speaking order, naming what to look at for each. Put the
> full comparison one level down. Keep IDs when rewording or reordering.
> Check the text rendering, then show the changed beat in the YA side panel.

The interesting authoring decision is *when the audience can see each
result*. For the common case, the order of first mention answers it. A
bullet can move with its reveal in one edit. No second list of steps to
keep in sync, and no component code or clock in the source.

### A complete small example

Suppose the paper directory contains `outline.md` with claim C2 and a
generated `results/latency.csv` with these illustrative rows:

```csv
method,median_ms,p99_ms
baseline,40,90
cached,25,105
```

`talk/talk.yaml` names the inputs once. Paths resolve from the manifest.

```yaml
schemaVersion: 1
id: cache
title: |-
  What did caching buy us?
paperRef: ../outline.md
budget: {targetSec: 30}
data:
  latency: {file: ../results/latency.csv, key: method}
spine: [tradeoff]
```

`talk/beats/tradeoff.yaml` takes its ID from the filename. The table
transposes the selected records so each metric occupies one row. The
order of `rows` controls placement independently of speaking order.

```yaml
claimRefs: [C2]
timing: {estSec: 25, priority: core}
title: |-
  Which requests got faster?
elements:
  times:
    type: comparison
    data: latency
    columns: [baseline, cached]
    rows:
      - field: median_ms
        label: |-
          Median (ms)
      - field: p99_ms
        label: |-
          99th percentile (ms)
speakerNotes:
  - id: typical
    text: |-
      The typical request got faster.
    highlights: [times.median_ms]
  - id: tail
    text: |-
      The slow end got worse. Which would our users notice?
    highlights: [times.p99_ms]
down:
  - id: raw
    title: |-
      All measured latencies by method
    elements:
      source: {type: table, data: latency, full: true}
    speakerNotes:
      - id: inspect
        text: |-
          Compare the two methods.
        highlights: [source]
```

Here the complete dataset is tiny. Adding methods or metrics to the CSV
expands the full table and leaves the Stage selection alone. Changing a
measurement updates both. The paper can read that CSV directly. A proposed
`talk text --paper` would group the beats by claim, listing their titles,
bullets, selected rows and columns, full asset or data path, and outline
locator. That gives the writer a way to find the caveat and reproduce the
comparison when combining several beats into one paper figure. Keep the
manuscript and the claim wording in their existing files.

### The YAML an agent needs to write

- Indent two spaces per level. Use `|-` even for one-line titles, labels,
  notes, alt text, equations and code. Paste the content literally one
  level deeper. This preserves internal newlines and strips the final
  newline. A colon followed by a space, a leading `#` and LaTeX backslashes
  all survive. Keep extra indentation inside code. If the first content
  line itself needs leading spaces, use `|2-` to mark the two spaces
  belonging to YAML explicitly.
- Leave identifiers, enums and simple relative paths bare. Single-quote
  ambiguous metadata strings such as `'001'` or `'true'`. Use decimal
  numbers and lowercase booleans for typed values. Allow compact brackets
  and braces for single-line lists and maps of scalar metadata only.
- Check syntax on YAML tokens and nodes before decoding to typed values.
  Reject folded strings, double-quoted escapes, anchors, aliases, merge
  keys, explicit tags, duplicate keys and multiple documents. Report the
  source line and show a corrected field. A schema alone can't distinguish
  a literal backslash from a YAML escape once the parser has consumed it.

### What the compiler has to know

- Read a restricted YAML 1.2 subset (string keys, ordinary scalars, lists
  and maps, no duplicate keys, tags, aliases or includes). Use sequences
  wherever order matters. Map keys give elements their IDs. Reserve slash
  for paths and dot for parts of an element. Expand defaults into the
  typed manifest above, retaining a source location for each field.
- Start with one focal element by default. A comparison exposes one target
  per selected field, a table exposes the whole table. A text block,
  equation or image needs only a whole-element target initially. Images
  carry alt text and either a stage/full asset pair or `simple: true`.
  Let the theme place and size these. A dense custom plot can ship as two
  generated images until there's a reason to add a plot primitive.
- Each note names one or more targets. For Stage, keep the title and
  headers legible, reserve the final geometry, blur future rows, dim
  earlier rows and light the current targets. Repeating a target brings
  it back into focus. Require every selected metric to get a mention.
  Compute each state from the prefix of notes so jumping straight to
  `tradeoff/tail` works exactly like stepping there. The reader starts
  with everything legible. Selecting a note changes emphasis only.
- Keep `down` flat for the pilot. Children inherit claim references and
  have their own element scope, e.g. `tradeoff/raw/inspect` identifies a
  note. Count only spine estimates against the ordinary talk budget.
  Check `requires` against earlier spine definitions even if a detour
  defines the missing term. A listener may never visit it.

### Figures and interactive HTML Canvas

Make the figure useful before adding interaction. For a second version
of the same beat, replace `times` with the following element. Keep both
notes and their targets unchanged. The two SVGs could come from the same
script that makes the paper PDF figure.

```yaml
times:
  type: figure
  paperFigure: fig-latency
  data: latency
  stage: ../figures/latency-stage.svg
  full: ../figures/latency.svg
  regions: ../figures/latency-stage.regions.json
  alt: |-
    With caching, median latency falls from 40 to 25 ms
    and 99th percentile latency rises from 90 to 105 ms.
  caption: |-
    Caching improves the median at the expense of the tail.
  interactive:
    component: latency-bars
    defaults: {units: ms, scale: shared}
```

Delete just `interactive` and the figure still works. For a single-focus
image, omit `regions` too and target `times`. For this two-panel plot the
generator emits the panel bounds alongside the SVG, for example:

```json
{
  "viewBox": [0, 0, 800, 400],
  "regions": {
    "median_ms": [0, 0, 800, 200],
    "p99_ms": [0, 200, 800, 200]
  }
}
```

Each rectangle gives left, top, width and height in the stage SVG's
coordinates. Fit the inert image and overlay together, including any
letterboxing. Use the rectangles for focus masks and note selection.
Never apply them to the differently composed full figure. The reader
gets an explicit full-figure disclosure and the caption. Stage can keep
the conclusion out of sight until the second cue.

For a live plot, the **component owns drawing and hit testing, the beat
owns the explanation**. Reuse the paper's local component registry where
possible. The talk loader supplies the selected dataset inline, the
component's validated options, and the current note state. The component
returns the same semantic names on pointer or keyboard selection. It
computes fresh bounds from its own scales after resize or zoom. Canvas
pixels and screen coordinates never become note IDs.

For example, let the reader toggle from milliseconds to percentage change
relative to baseline. If the author wants to make that comparison during
the talk, a note can request it directly:

```yaml
- id: relative
  text: |-
    How large is the tail penalty relative to baseline?
  highlights: [times.p99_ms]
  view:
    times: {units: percent_change}
```

Resolve each note's `view` over the component defaults. Visiting
`relative` directly must show the same result as stepping there. Reader
exploration stays local until reset or the next explicit cue. A redraw
signals completion once the requested state is ready for capture. Later
video can interpolate between these views without replaying mouse events.
Keep JS, drawing loops and imports in separately tested local modules.
The YAML can only select registered components and their declared options.

Give a nondefault view that carries a claim its own static equivalent.
Here the comparison component can emit a small table of percentage changes
from the same CSV for text, print and failed JS. If it can't, require an
explicit still or table for that cue. Show the initial fallback until
mount succeeds. Keep values and controls accessible in HTML alongside
the canvas. Test direct entry, resize, exploration followed by reset,
and disabled JS. Compare labels, units, selection and values with the
fallback. A bounding-box check on the canvas alone misses a clipped axis
or a series drawn against the wrong scale.

### What to carry over from the Quarto paper builds

The useful boundary is the paper's named inputs and outputs. Rebuilding
the manuscript on each note edit would put page layout in the preview
loop. See [the paper template](../../qmd_build/templates/paper/_quarto.yml),
[figure choices](../../topics/document-writing-figures.md) and
[rich blocks and HTML builds](../../topics/document-writing-browser-interactive.md).

- Share figure and table labels, bibliography keys, term definitions,
  data extracts and generators. Resolve `paperFigure` against a paper
  anchor when available. Use the SVG sibling for HTML and leave PDF
  selection to Quarto. A paper's Mermaid or Graphviz diagram can enter
  as a rendered asset. For a multi-panel figure, give the relevant panel
  its own stage export and retain the composite for detail.
- Keep inline math, emphasis, code and citation keys in literal text
  fields. Use a small Markdown renderer with math support and explicit
  reference resolution. Put citation details, table notes and term
  previews in the reader, accessible by focus or tap. Keep only the
  deliberate short cite or definition on Stage. Leave paper numbering,
  float placement, column sizing and venue-specific output to Quarto.
- Follow the paper HTML convention of a captioned static block enhanced
  via `data-component` and `data-source`. For a page-local OJS plot,
  reuse its data and static export first. Extract a shared module only
  if the interaction earns a place in the talk. Avoid importing the
  generated Quarto page or requiring its execution environment.
- For a saved YA review artifact, adopt the `qmd-html` receipt and
  `ya-artifact:v1` regeneration convention. Hash the referenced beat
  files, data, figures, region maps, components and theme. Map rendered
  notes and figures back to YAML ranges and asset paths in a hash-bound
  sidecar, following `ya-source-target:v1`. Check compatibility with YA
  on a pilot before relying on source jumps. Keep this packaging work
  off the live edit path.

### Review in the session

Proposed commands run from the talk directory. `talk text tradeoff`
prints what survives projection, including the values behind each cue.

```text
tradeoff  C2  25s / 30s    Which requests got faster?
                            baseline   cached
1 typical  Median (ms)            40       25
  The typical request got faster.
2 tail     99th percentile (ms)   90      105
  The slow end got worse. Which would our users notice?
  Down raw  All measured latencies by method
```

This is enough to spot a reversed comparison or a missing qualification
before looking at typography. `talk check` should fail on an unknown
field, nonunique data key, missing asset, dangling target or duplicate
ID in its scope. Report the file, line, offending value and legal choices.
Resolve claim IDs against the outline when it has machine-readable anchors,
otherwise print the locator for manual review. A valid reference can't
tell us whether the bullet is true.

Use one Python loader (e.g. ruamel.yaml for locations, Pydantic for closed
types, standard CSV reader) for all commands. Emit resolved JSON with
ordered notes, display values, target IDs and per-note visual states.
Keep local paths and source locations in a separate development map.

- `talk html` writes a self-contained HTML file with a scrollable reader
  and a Stage toggle. A small template, CSS and a script selecting states
  by ID suffice for the example. Use the same HTML in the YA side panel.
  This first slice could skip the Slipshow and Closeread adapters above
  because the comparison needs identical targeting in both views.
- `talk watch` adds a local preview endpoint and a change notification
  stream for a YA app pane. Watch referenced inputs too. Validate a whole
  revision before publishing it, then replace changed beats by ID. Keep
  the current view, note, open detail and scroll anchor. If the note went
  away, land on its beat and say so. On error keep the last good preview
  visibly marked stale and print the diagnostic in the session.
- `talk check --render tradeoff` could use Playwright to step through
  the same HTML, capture each focus state and flag clipping at projector
  and narrow reader widths. Check the pictures for legibility and whether
  the second row gives away the result before its cue.

For example, with the pane on `tradeoff/tail`, the user says “lead with
the regression.” Move the entire `tail` note first and revise the second
bullet to acknowledge the tradeoff. The pane stays on `tail`, now with the
median obscured. The table keeps its row order. The user can accept that
revision in chat or ask to move the row too. That round trip is the first
pilot's test of the format.

### Leave a narrow path to recorded performance

Later, a recording sidecar can list visits in playback order, each with a
note path, realized narration, audio interval and optional word-to-target
cues. Bind it to a digest of the resolved talk and assets so changed
numbers or reordered bullets prompt review before reuse. A visit can
linger on a row, sweep between named targets or revisit a detail. A video
renderer can seek between the same Stage states on a fixed clock, derive
captions and chapters from the visits, and link back to the corresponding
reader anchors. The author can finish and review the whole talk without
writing any of that timing data.

Contributing-model: 6.3-astra

## Specify the slide even when the first viewer shows a page (2026-12-23)

The first renderer can be a viewport-independent blackboard or paper.
The first **model** should already describe what belongs together on a
slide, where it goes, and how attention moves within it. A beat owns a
composition. Stepping changes the state of that composition without
duplicating the slide. A reader can stop and step through the very same
states a presenter uses, then return to the fully legible page.

### Asset, frame and layout

Keep three choices separate. Which file supplies the marks? Which part
of that file do we want? Where does it sit in the composition? For
example, extend the figure version of `tradeoff` above. In the manifest,
register a stage asset:

```yaml
assets:
  bars:
    file: ../figures/latency-stage.svg
    type: svg
    regions: ../figures/latency-stage.regions.json
```

In the beat, replace the figure's `stage` path and sibling `regions` with
the following `stage` value, retaining its data, alt text and full figure:

```yaml
stage: {asset: bars, frame: all}
```

A bare file path remains shorthand for the whole asset with type inferred
from its extension. A typed reference can select a named SVG region
(`frame: p99_ms`), a PDF page (one-based), or a still from a video
(`frame: {atMs: 1250}`). Define selectors per type and validate them.
Selecting a frame restricts the available targets. A still of the tail
panel alone could never satisfy the earlier median cue. A live Canvas
uses its registered component and named view over the referenced data.
Give it a static asset for projections that cannot run the component.

Add a second element under `elements`:

```yaml
question:
  type: text
  text: |-
    Would you enable caching?
```

Place both elements with this beat-level layout:

```yaml
layout:
  type: split
  weights: [2, 1]
  slots:
    - {element: times, fit: contain}
    - {element: question, align: center}
  narrow: stack
```

The slide puts the plot on the left and the question on the right.
The blackboard can stack them in slot order. Omit layout for ordinary
flow in an explicit `order` list (implicit for one element). Allow
`split` and `stack` to nest. For diagrams where relative positions carry
meaning, allow a `spatial` group with a local `viewBox` and a rectangle
per child. Fit that group as one unit even on a narrow page. Only that
group needs coordinates. A beat may optionally request a Stage aspect
ratio. Never infer a fixed slide size from the first asset's dimensions.

### Focus states and stepping

Ordinary notes still need only `highlights`. Give the beat a palette of
roles for future, current and previously mentioned targets. A note can
optionally name several steps when the same sentence needs more than
one visual move. For example, add this beat-level palette:

```yaml
focus:
  future: {blur: heavy, light: 0.35}
  current: {blur: none, light: 1, emphasis: strong}
  past: {blur: none, light: 0.55, emphasis: normal}
  transition: {effect: fade, ms: 250}
```

Keep `typical` as written. Replace the second note with this item:

```yaml
- id: tail
  text: |-
    The slow end got worse. Would you enable caching?
  highlights: [times.p99_ms, question]
  steps:
    - id: inspect
      focus: [times.p99_ms]
    - id: decide
      focus: [question]
      style:
        times.median_ms: {light: 0.85}
        times.p99_ms: {light: 0.85}
        question: {emphasis: italic, scale: 1.1}
      transition: {effect: cut}
```

The first cue lights the median and leaves the tail and question blurred.
`tradeoff/tail/step/inspect` clears the tail and dims the median. At
`tradeoff/tail/step/decide` both rows are sharp and nearly full strength.
The question comes into focus in larger italic type. The plot stays put.
The two steps share one bullet, so the unrolled text never repeats it.

- With no steps, synthesize one focusing all the note's highlights.
  With steps, require the union of their focus lists to match the note's
  highlights. Expand to an ordered list of addressable states. Distinguish
  step paths from detour paths by reserving a `step` segment in serialized
  links, e.g. `tradeoff/tail/step/decide`.
- For each state, assign current targets first, past to earlier mentions,
  future to the rest of the cue targets. Leave untargeted context such
  as axes and headings clear. Apply theme defaults, beat role settings,
  then this step's per-target overrides. Overrides expire on the next
  step. `light` is a relative intensity from zero to one. The theme maps
  blur and typographic roles to available filters, faces or font axes.
  Reserve space for the largest emphasis to avoid moving neighbors.
  Transitions describe entry only. Seeking lands on the resolved state.
- Provide next/previous **focus** within the beat in both reader and
  presenter views. Keep the existing beat-level Forward and Down semantics.
  Entering a beat starts at its first cue. Selecting a note goes to its
  first step. Back restores the exact visited state, including the step.
  A future performance can schedule these same addresses against audio.

### What a limited projection owes the author

Keep the resolved layout, targets, styles and transitions in the compiled
document even if a particular output drops every effect. For the first
blackboard, a static figure and a numbered list of focus targets beside
the notes suffice. A minimal stepper could outline the selected region
and bold its note. A paper projection can show the final clear figure
once. Neither should freeze the opening blur into a published figure.

Have `talk text` expose placement and each step's intended result.
For example, the last two lines of the focus trace could read:

```text
tail/inspect   bright times.p99_ms   dim times.median_ms   blurred question
tail/decide    italic question x1.1  both rows at 0.85      cut
```

Have `talk check` validate the full model independently of the selected
viewer. Unknown targets, unplaced elements and impossible frame selections
are errors. Report projection losses separately, e.g. “stacked split,
outlined focus, omitted blur and fade”. Flag a premature reveal explicitly
for Stage rehearsal. A readable page cannot verify the timing of a reveal.

Contributing-model: 6.3-astra

## Format reconciliation: Markdown beats + brief structured header (2026-12-23)

Prefer **Markdown beat files (`beats/<id>.md`)**—or named-anchor sections in
a single `.md` for small talks—with a **brief structured header**
holding pointers to content/data/assets, layout, and metadata, rather than
pure `|-`-heavy restricted YAML. The header format itself is flexible (plain
YAML, TOML, or compact JSON/JSON5)—the invariant is that an agent can make
small local text edits without a full code-backed parse → modify → rewrite
round-trip. This keeps agent authoring instructions minimal, eliminates YAML
one-liner escaping boilerplate, and makes the source directly readable.

### Concrete beat shape (`talk/beats/tradeoff.md`)

```markdown
---
claimRefs: [C2]
defines: []
requires: [p99]
timing: {estSec: 25, priority: core}
hud: {bridgeToNext: "Why tail latency matters for interactive UX"}
layout:
  split: [2, 1]
  slots: [times, question]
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
down: [tradeoff-raw]
---

# Which requests got faster?

- [The typical request got faster.]{@times.median_ms}
- [The slow end got worse.]{@times.p99_ms}
  [Would you enable caching?]{@question emphasis=serif-italic expand=true}
```

### Key adjustments over the pure-YAML proposal above

1. **Preserve the 3-key clicker:** `Forward` advances to the next focus/step
   along the main spine (crossing beat boundaries when a beat's steps finish,
   and popping out of `Down` detours back to the next main-spine step);
   `Back` pops exact visited-state history; `Down` enters/steps the beat's
   detail stack. Whole-beat skip is an optional keyboard/HUD shortcut, not a
   4th required clicker button.
2. **Cross-beat visual continuity:** allow an optional deck-scoped `morphId`
   (or `persist: true` / shared `scene`) on elements so a persistent visual
   environment can span multiple spine beats with smooth FLIP/morph
   transitions instead of hard-cutting between beats or cramming 3 minutes
   into one mega-beat.
3. **Inline `@target` anchors replace redundant `highlights` + `steps`:**
   inline `[clause]{@target ...}` spans in the Markdown bullets derive the
   ordered focus steps and highlight set automatically, removing double-edit
   lint drift and giving clause-level anchors for ASR pace-sweeping and TTS
   alignment.
4. **Restore Stage/HUD primitives in v1:** include `defines`/`requires`,
   `hud.bridgeToNext`, searchable `appendix` beats, first-class focal
   `expand` (spotlight-zoom), and semantic typographic roles (`sans` /
   `serif-italic` / `mono` / reflow-free `grad`) alongside Astra's
   prefix-computed `future`/`current`/`past` palette and `split`/`stack`/
   `spatial` layout model.
5. **Four-command authoring & preview loop (including `~/ya` session prose):**
   - `talk check` — validates schema, targets, `requires` order, stage-density
     contract, and projection losses.
   - `talk md [beat]` — renders clean Markdown + `\( ... \)` / `\[ ... \]`
     math per `~/ya` support for fast in-session prose review (`talk md
     --paper` groups beats by `claimRefs` with locators/assets for
     write-after paper drafting).
   - `talk html` / `talk watch` — self-contained Stage + Unrolled HTML and
     live HMR preview in standalone browser or the YA app pane.
   - `talk check --render [beat]` — Playwright geometry, clipping, and
     premature-reveal check at projector and narrow reader widths.

Contributing-model: 4-neon
