# Concept: Presentation UI, "find the detail" Q&A navigation, and offline voice-recognition aids

**Layer 0 — Triage**
- **Scope:** Stage 4A addendum to `surveys/technical-talks/` covering (1) low-latency Q&A slide/detour retrieval UIs, sandbox-safe presenter HUDs, and return-to-spine breadcrumbs; (2) 100% offline local streaming ASR aids (Sherpa-ONNX, Moonshine ONNX, whisper.cpp) for pacing and live Q&A retrieval; and (3) a concrete Stage 4B handoff spec for `talk_build/`.
- **Delta over existing deck UIs & current `talk_build`:** Existing slide tools assume linear delivery with slow visual thumbnail grids (`O`/`Esc` overview in Slidev/Reveal.js/Keynote) or slide-number recall; current `talk_build` collapses >5 detours into opaque numeric links (`Details: 1 · 2 · … · 11` at `talk_build/talk.js:264-274`), hides unplanned detours from the speaker script (`speaker.js:138`), and fails to open a presenter view inside popup-blocked/sandboxed viewers (`talk.js:545-560`).
- **Evidence ceiling & failure boundary:** Command-palette fuzzy/token search (VS Code / Linear / `cmdk` / MiniSearch idioms) achieves ≤2-keystroke retrieval over 30–100 beats+detours+evidence entries in <1 ms with zero external dependencies (~120 LOC vanilla JS). Local streaming ASR (`sherpa-onnx` Zipformer over `ws://localhost` or Moonshine ONNX q8) runs reliably offline at <200 ms partial latency, **but** must never auto-advance or hijack the audience projector on unconfirmed transcripts; ASR belongs strictly as an optional **speaker-HUD sidecar** ranking candidate jumps for 1-click confirmation.
- **Adopt-when:** Any talk with ≥6 detours or dense evidence riders (e.g., the 29-detour `loo` talk), any deck viewed inside sandboxed artifact viewers (YA / VS Code), or live conference Q&A where audience questions jump arbitrarily across backup slides.

---

## 1. Presentation UI & "find the detail" Q&A navigation schemes

### 1.1 Comparative matrix of Q&A & presenter navigation patterns

| Tool / Pattern | Q&A lookup mechanism | Latency to find *"what about Lao?"* in 40-slide deck | Works in sandboxed / popup-blocked iframe? | Zero-network single-HTML fit | Failure mode in live Q&A |
|---|---|---|---|---|---|
| **Keynote / PowerPoint** | Slide number + `Return`, or visual Light Table grid | High unless speaker memorized slide numbers (`#34`) | N/A (native app) | No | Speaker forgets backup slide numbers under Q&A pressure; Light Table exposes all slides if screen is mirrored |
| **Slidev** ([sli.dev](https://sli.dev/)) | `O` Overview thumbnail grid; `/presenter` route; browser `Cmd+F` | Medium–High (visual scan of 30+ thumbnails) | Partial (requires `/presenter` second tab via Vite/SPA) | Multi-file SPA | No built-in semantic/keyword command palette across backup notes & evidence |
| **Reveal.js + `reveal.js-menu`** ([quarto.org](https://quarto.org/)) | `Esc`/`O` overview; `M` slide-title sidebar menu; `S` popup speaker notes | Medium (scrolling flat title list; no fuzzy/note/evidence search) | Popup `S` blocked in sandboxed iframes | Offline JS plugin | Flat title list misses questions phrased via metric/dataset/method terms inside notes or evidence |
| **iA Presenter** ([ia.net](https://ia.net/presenter)) | Linear narrative script + `Cmd+F` | Medium (good for script text, weak for branching detour trees) | N/A (native app) | No | Optimized for linear storytelling, not deep 29-detour scientific Q&A trees |
| **Current `talk_build`** (`talk.js`, `speaker.js`) | `Details: 1 · 2 · … · 11` when `downs.length > 5` (`talk.js:267`); `↓` into detour; `S` `window.open` popup (`talk.js:545`) | **Poor** for large detour sets: opaque numbers on slide, unplanned detours hidden in speaker script (`speaker.js:138`), no global search | **Blocked** (`window.open` returns `null`, dead-end hint at `talk.js:557-560`) | **100% single-HTML** | Speaker cannot tell which number is *"Lao"* or *"CSF"*, cannot search earlier beats' detours, and cannot open Presenter HUD in YA artifact view |
| **Command Palette + Labeled Chips (Proposed)** | `/` or `Cmd/Ctrl+K` zero-dep fuzzy+token palette over **titles, short labels, IDs, notes, tooltips, & evidence refs**; compact labeled chips (`short:`/`chip:`) on slide/HUD; `Backspace` return stack | **≤2 keystrokes + Enter** (<1 s; e.g., `/ l a o ↵` or `/ c s f ↵`) | **Yes:** in-tab docked Presenter HUD + `BroadcastChannel` two-tab sync | **100% single-HTML** (~150 LOC vanilla JS, 0 KB external deps) | Requires concise optional `label:` (or auto-shortened title) so chips stay legible on projector |

### 1.2 Concrete diagnosis of current `talk_build` Q&A friction
1. **Opaque numeric detours (`talk_build/talk.js:264-274`):** Once a beat has >5 detours, `talk.js` replaces every link's text with `1`, `2`, …, `11` and hides the title in a `title=""` tooltip. On a projector, tablet, or during rapid Q&A, numbers carry zero semantic scent.
2. **Unplanned detours invisible in speaker script (`talk_build/speaker.js:138`):** `row.hidden = !beat.priority && !here;` hides every Q&A backup slide from the speaker's script unless you already jumped into it — breaking even browser `Cmd+F` inside the speaker window.
3. **Popup-only presenter mode (`talk_build/talk.js:545-560`):** `window.open("", "", "popup,width=1240,height=780")` is blocked in sandboxed viewers (YA artifacts, embedded previews) and awkward on single-screen rehearsals. A **two-tier presenter mode** solves both:
   - *Tier A (Single-tab / Sandbox-safe HUD):* `?view=presenter` (or in-tab toggle `P`) renders a split layout (scaled stage + next-click + pace + searchable Q&A/detour drawer) inside the same tab — zero `window.open` required.
   - *Tier B (Dual-screen without popup blockers):* Any two tabs of the same `talk.html` (or `window.open` when permitted) sync `{beat, click, black, started}` over the native **`BroadcastChannel`** API (fallback `localStorage` `storage` event for `file://` origins where `BroadcastChannel` is partitioned).
4. **Return-to-main-spine safety:** Jumping from Beat 10 → Detour 3.4 → Detour 7.2 during Q&A needs an explicit **jump history stack** (`← Return to: <beat>` pill + `Alt+←` / `Esc` from Q&A jump) so the speaker can always pop back to the exact main-spine beat & click without losing pace tracking.

### 1.3 Zero-dependency client-side ranking algorithm (≤2 keystrokes)
External libraries like **Fuse.js** (~25 KB, bit-parallel Myers) or **MiniSearch** (~22 KB, BM25 + prefix) are clean, but a talk has at most ~30–150 searchable units (beats, detours, evidence entries). A **~80-line zero-dependency scorer** baked into `talk.js` is faster (<0.5 ms), smaller (~2 KB), and tailored to scientific talks:
- **Indexed fields per beat/detour/evidence entry (with field weights):**
  1. `chip` / short tag & `id` (weight `4.0`) — e.g., `lao`, `csf`, `ablations`, `seeds`
  2. `title` (weight `3.0`)
  3. `parent` beat title & `evidence` / `ref` locators + metric names (weight `2.0`)
  4. `notes` (spoken bullets), `alt` text, and `tips` (weight `1.0`)
- **Matching rules:** Tokenize query on whitespace; every token must match at least one field via (a) exact word-prefix match (highest boost, e.g., `csf` → `CSF`), (b) substring match, or (c) ordered character subsequence (`lao` → `Lao`, `wfa` → `waterfall`) with word-boundary bonus.
- **Privacy on projector:** When presenting on dual screens, pressing `/` or `Cmd+K` **inside the Speaker HUD** opens the palette *only on the speaker's screen* (audience keeps seeing the current slide until the speaker presses `Enter` or clicks a result!). When invoked on the main window in single-screen mode, it opens a clean overlay with an option to preview before committing.

---

## 2. Local voice-recognition & live-delivery aids (100% offline)

### 2.1 Practical offline streaming ASR engines (2025–2026)

| Engine | Runtime & footprint | Streaming latency | Setup / offline reliability | Best role for ML talks |
|---|---|---|---|---|
| **Sherpa-ONNX** ([k2-fsa/sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx)) — streaming Zipformer / Paraformer | Native C++ or Python local daemon (`streaming_server.py` / `sherpa-onnx-online-websocket-server`); ~40–120 MB ONNX | **50–150 ms** true streaming partials | **Best:** zero browser tab CPU/RAM bloat, works over `ws://localhost:6006`, supports custom hotwords/boosting for technical jargon (`CSF`, `LoRA`, `WER`, `Lao`) | **Primary recommendation** for optional local companion daemon |
| **Moonshine ONNX** ([usefulsensors/moonshine](https://github.com/usefulsensors/moonshine)) via Transformers.js | In-browser WebGPU / WASM worker (`moonshine-base-ONNX` q8, ~65 MB cached) | ~150–300 ms chunked | Zero daemon install, **but** requires first-visit model download/cache and competes with browser animation/WebGL thread | Viable zero-daemon browser experiment, **not** for core single-file `talk.html` |
| **whisper.cpp** (`stream` / `server`) | Native C++ CLI/HTTP/WS daemon; `base.en` (~140 MB) or `small.en` (~460 MB) | 500 ms–1.5 s sliding window | Very reliable offline, strong domain vocabulary | Good fallback to Sherpa-ONNX when higher accuracy on accented Q&A outweighs 1 s latency |
| **Web Speech API** (`SpeechRecognition`) | Browser built-in | Variable | **Unacceptable for offline talks:** Chromium routes audio to Google cloud servers; silently fails with `network` error when offline | **Explicitly ruled out** (violates hard zero-network constraint) |

### 2.2 Three voice-assist modes — and the "never hijack the projector" invariant
Recent speech-to-slide HCI/ASR literature highlights two critical failure modes:
- **Visual interference / hallucination** (*VAPO* / *SlideASR*, 2025–2026): multimodal models biased by visible slide text hallucinate unuttered words or mis-align when speakers paraphrase rather than read verbatim.
- **Unwanted auto-advance distraction:** Automatic click-advancing on live speech causes catastrophic false positives during off-script asides, audience laughter, or Q&A tangents.

Accordingly, offline voice aids should be ranked into three tiers with strict human-in-the-loop control:
1. **Live Q&A Question Capture → Ranked HUD Suggestions (Highest value, lowest risk):**
   - Speaker toggles *"Listen Q&A"* (`L` key or mic button on Speaker HUD) when an audience member asks a question.
   - Local ASR streams partials + final utterance (`"What happens on Lao or low-resource languages with CSF?"`) to the Speaker HUD's Q&A matcher.
   - The HUD runs the **exact same zero-dependency BM25/fuzzy ranker** (with stopword stripping + deck-vocabulary hotword boosting) and displays the **Top 3 candidate detours / evidence cards** as 1-click / `1` `2` `3`-key jump pills on the speaker's screen — **never changing the audience projector automatically**.
2. **Soft Pacing / Drift Alignment Cue (Medium value, zero risk):**
   - While speaking on the main spine, local ASR matches rolling 5-second transcript windows against the current and next bullet's keywords (`talk.beats[i].notes`).
   - Instead of auto-clicking, it highlights a subtle *"Ready for next click"* indicator on the Speaker HUD (or tracks spoken progress more accurately than word-count interpolation when a speaker improvises).
3. **Auto-Advance by Voice (Explicitly opt-in / NOT recommended for live talks):**
   - Useful only for hands-free solo rehearsal or accessibility; disabled by default so a misrecognition never advances the projector mid-sentence.

---

## 3. Crisp architectural boundary: Core static `talk.html` vs. Optional local companion

To protect `talk.html`'s hard zero-network, single-file reliability while enabling live voice assistance:

| Concern | Core static `talk.html` (always on) | Optional local companion (`talk-voice` / Sherpa-ONNX) |
|---|---|---|
| **Network & external deps** | **Zero network, zero mic permissions, zero WASM models** | Localhost-only (`ws://127.0.0.1:<port>`, default `18765`); never touches internet |
| **Failure / absence behavior** | 100% functional (slides, reading, clicks, evidence, Q&A palette, HUD) | Gracefully absent: Speaker HUD hides voice controls unless `?voice=ws://127.0.0.1:18765` (or user clicks *Connect local ASR* and handshake succeeds) |
| **Projector authority** | Sole authority over slide state (`at`, `black`) | **Read-only advisor:** sends transcripts/ranked suggestions to Speaker HUD; never mutates projector state without speaker click/key |
| **Domain jargon accuracy** | Exports a lightweight deck lexicon (`titles + chips + ids + glossary/technical terms`) | Companion can load the deck's exported hotwords list directly into Sherpa-ONNX `hotwords.txt` for high recall on acronyms (`CSF`, `LOO`, `WER`, `LoRA`, `GRPO`, `Lao`) |

### Minimal JSON-over-WebSocket companion protocol (`ws://127.0.0.1:18765`)
- **HUD → Companion (on connect):**
  ```json
  {"type": "hello", "talk": "loo-unlearn-filter", "hotwords": ["LOO", "CSF", "Lao", "WER", "AUROC"]}
  ```
- **HUD → Companion (mode toggle):**
  ```json
  {"type": "mode", "mode": "qa" | "pace" | "idle"}
  ```
- **Companion → HUD (streaming transcript):**
  ```json
  {"type": "transcript", "is_final": false, "text": "what about Lao and CSF", "ts": 1766700123.4}
  ```
  `talk.js` feeds `text` directly into the **same client-side Q&A ranker** used by the keyboard command palette — so the companion daemon stays a dumb, swappable ~80-line Sherpa-ONNX (or whisper.cpp) audio-to-JSON bridge with zero duplicated search logic.

---

## 4. Actionable Stage 4B handoff spec for `talk_build/` (`2c9ddfb1`)

Prioritized implementation spec grounded in `talk_build/talk.js`, `talk_build/speaker.js`, and `talk_build/deck.py`:

### P0 — Replace opaque `Details: 1 · 2 · … · 11` & add Offline Q&A Jump Palette
1. **Compact labeled detour chips (`talk_build/talk.js:264-274`, `deck.py`):**
   - Support optional `label="..."` (or `chip="..."`) attribute on `## Detour {#id .down label="Lao"}` headings in `talk.md`; when omitted, auto-derive a 2–3 word chip from the detour title (or its `id` humanized, e.g., `csf-ablation` → `CSF ablation`).
   - Replace the `> 5` numeric collapse (`1 · 2 · … · 11`) with:
     - On the **audience slide**: up to 4–5 compact labeled chips + a single `+N more (/)` overflow pill (or clean collapsible tray) so the stage never overflows and numbers never appear without meaning.
     - On the **Speaker HUD / notes panel**: show **all** detours of the current beat as labeled chips *plus* a quick toggle to show all deck detours (fixing `speaker.js:138` where unplanned detours are hidden).
2. **Offline Q&A Jump Palette (`/` or `Cmd/Ctrl+K`, ~150 LOC in `talk.js`):**
   - Build a flat client-side search index at `talk build` time (or from `beats` + evidence rider data in `talk.js`) containing `{id, kind: "beat"|"detour"|"evidence", parent, chip, title, text, refs}`.
   - Instant weighted prefix/substring/subsequence ranker (≤2 keystrokes → top 8 results showing `[Detour of X]` badge, title, and matching snippet).
   - Keyboard: `↑`/`↓` select, `Enter` jump (updates audience screen), `Tab` preview in Speaker HUD without moving audience screen, `Esc` close.
   - Touch-friendly: tap targets ≥40 px + visible `🔍 Jump (/)` button in the top bar and Speaker HUD.
3. **Return-to-main-spine breadcrumb & jump history stack (`talk.js`):**
   - Push `{beat, click}` onto a `jumpStack` whenever jumping via palette, detour chip, or evidence link.
   - Show a compact `← Back to: <beat title>` button in the Speaker HUD (and `Alt+←` / `Backspace` outside inputs) to pop cleanly back to the exact main-spine click without disturbing `delivery.reached` pace tracking.

### P1 — Sandbox-safe Presenter HUD & `BroadcastChannel` two-tab sync
1. **In-tab Presenter View (`?view=presenter` / `P` key):**
   - When `window.open` fails (`talk.js:557`) or when the user chooses *Presenter (in tab)*, render the Speaker HUD layout (live scaled stage + next click + pace + Q&A search + full detour list) directly inside the current tab — works 100% inside YA artifact viewers and sandboxed iframes.
2. **Two-tab `BroadcastChannel` sync (`talk_build/talk.js` + `speaker.js`):**
   - Key channel by `talk-sync:<deck-slug>` (with `localStorage` fallback for `file://`). Any tab opened with `?view=presenter` syncs `{beat, click, black, started}` bidirectionally with any tab opened with `?view=slides&notes=off`, completely bypassing popup blockers on dual-monitor setups.

### P2 — Optional Local-ASR Companion Hook (Speaker HUD only)
1. **Passive WebSocket client (~50 LOC in `speaker.js`):**
   - Activated only when `?voice=ws://127.0.0.1:18765` is present or via an explicit *Local ASR* toggle in the Speaker HUD (hidden by default; zero mic access in `talk.html`).
   - Sends `hello` with auto-extracted deck hotwords (`chip`s + capitalized/technical tokens from titles & evidence).
   - On `transcript` messages in `mode: "qa"`, feeds text into the P0 Q&A ranker and pins the top 3 suggested detour/evidence chips to a *"Heard question → Jump?"* strip in the Speaker HUD (clickable or `Alt+1`/`2`/`3`, **never auto-jumping the projector**).
2. **Reference companion script (outside `talk.html`, e.g., `scripts/talk-voice`):**
   - Thin Python wrapper around `sherpa-onnx` streaming Zipformer + `sounddevice` (16 kHz mono PCM) exposing `ws://127.0.0.1:18765` with deck hotword boosting.

---

## Layer 2 — Primary artifact pointers
- Current `talk_build` presenter & detour implementation: `talk_build/talk.js` (`:264-274`, `:542-561`), `talk_build/speaker.js` (`:1-256`)
- Sherpa-ONNX streaming WebSocket server: [k2-fsa.github.io/sherpa/onnx](https://k2-fsa.github.io/sherpa/onnx/) · [github.com/k2-fsa/sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx)
- Moonshine ONNX (Useful Sensors / Transformers.js WebGPU+WASM): [github.com/usefulsensors/moonshine](https://github.com/usefulsensors/moonshine)
- Zero-dependency client-side search references: [Fuse.js](https://www.fusejs.io/) · [MiniSearch](https://lucaong.github.io/minisearch/)
- Presentation framework presenter/overview references: [Slidev Presenter](https://sli.dev/guide/ui.html) · [Reveal.js Speaker View](https://revealjs.com/speaker-view/) · [Quarto / reveal.js-menu](https://quarto.org/docs/presentations/revealjs/presenting.html)
