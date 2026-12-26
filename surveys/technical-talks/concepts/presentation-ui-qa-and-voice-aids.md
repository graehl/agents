# Concept: Presentation UI, natural Q&A search, and local voice-query sketch

**Layer 0 — Triage**
- **Scope:** Stage 4A addendum to `surveys/technical-talks/` focused strictly on a **natural search UI** (typed + optional local voice query) for jumping to slides, details/detours, and evidence entries during Q&A or review — **explicitly excluding** heuristic speech-to-talk-position alignment or voice auto-advance.
- **Phase split:**
  - **Concrete Stage 4B-2 implementation target:** Static, zero-network **typed natural-search UI** (`/` or `Cmd/Ctrl+K` Q&A jump palette), **labeled detour chips** replacing opaque `Details: 1 · 2 · … · 11`, return-to-spine jump stack, and sandbox-safe Presenter HUD (`?view=presenter` + `BroadcastChannel`).
  - **Sketch / proposal level (future phase, not Stage 4B-2):** Optional local-ASR voice-query input feeding the exact same search box, with full presenter-laptop CPU/RAM/latency budgets and presentation-room audio I/O + privacy guardrails below.
- **Delta over existing deck UIs & current `talk_build`:** Existing slide tools rely on visual thumbnail grids (`O`/`Esc` in Slidev/Reveal.js/Keynote) or slide-number recall; current `talk_build` collapses >5 detours into opaque numbers (`Details: 1 · 2 · … · 11` at `talk_build/talk.js:264-274`), hides unplanned detours from the speaker script (`speaker.js:138`), and fails inside popup-blocked/sandboxed viewers (`talk.js:545-560`).
- **Adopt-when:** Any talk with ≥6 detours or dense evidence riders (e.g., the 29-detour `loo` talk), any deck viewed in sandboxed artifact viewers (YA / VS Code), or live conference Q&A and post-talk review.

---

## 1. Presentation UI & natural "find the detail" search (Stage 4B-2 target)

### 1.1 Comparative matrix of Q&A & presenter navigation patterns

| Tool / Pattern | Q&A lookup mechanism | Latency to find *"what about Lao?"* in 40-slide deck | Works in sandboxed / popup-blocked iframe? | Zero-network single-HTML fit | Failure mode in live Q&A |
|---|---|---|---|---|---|
| **Keynote / PowerPoint** | Slide number + `Return`, or visual Light Table grid | High unless speaker memorized slide numbers (`#34`) | N/A (native app) | No | Speaker forgets backup slide numbers under Q&A pressure; Light Table exposes all slides if mirrored |
| **Slidev** ([sli.dev](https://sli.dev/)) | `O` Overview thumbnail grid; `/presenter` route; browser `Cmd+F` | Medium–High (visual scan of 30+ thumbnails) | Partial (`/presenter` route needs second tab) | Multi-file SPA | No built-in natural search across backup notes & evidence |
| **Reveal.js + `reveal.js-menu`** ([quarto.org](https://quarto.org/)) | `Esc`/`O` overview; `M` slide-title sidebar menu; `S` popup speaker notes | Medium (scrolling flat title list; no fuzzy/note/evidence search) | Popup `S` blocked in sandboxed iframes | Offline JS plugin | Flat title list misses questions phrased via metric/dataset/method terms inside notes or evidence |
| **iA Presenter** ([ia.net](https://ia.net/presenter)) | Linear narrative script + `Cmd+F` | Medium (good for script text, weak for branching detour trees) | N/A (native app) | No | Optimized for linear storytelling, not deep 29-detour scientific Q&A trees |
| **Current `talk_build`** (`talk.js`, `speaker.js`) | `Details: 1 · 2 · … · 11` when `downs.length > 5` (`talk.js:267`); `↓` into detour; `S` `window.open` popup (`talk.js:545`) | **Poor** for large detour sets: opaque numbers on slide, unplanned detours hidden in speaker script (`speaker.js:138`), no global search | **Blocked** (`window.open` returns `null`, dead-end hint at `talk.js:557-560`) | **100% single-HTML** | Speaker cannot tell which number is *"Lao"* or *"CSF"*, cannot search earlier beats' detours, and cannot open Presenter HUD in YA artifact view |
| **Natural Search Palette + Labeled Chips (Proposed)** | `/` or `Cmd/Ctrl+K` zero-dep natural-query palette over **titles, short chips, IDs, notes, tooltips, & evidence refs**; compact labeled chips on slide/HUD; `Alt+←` return stack | **≤2 keystrokes + Enter** (<1 s; e.g., `/ l a o ↵`, `/ c s f ↵`, or natural phrase `"how does csf work"`) | **Yes:** in-tab docked Presenter HUD + `BroadcastChannel` two-tab sync | **100% single-HTML** (~150 LOC vanilla JS, 0 KB external deps) | Requires concise optional `label:` (or auto-shortened title) so chips stay legible on projector |

### 1.2 Concrete diagnosis of current `talk_build` Q&A friction
1. **Opaque numeric detours (`talk_build/talk.js:264-274`):** Once a beat has >5 detours, `talk.js` replaces every link's visible text with `1`, `2`, …, `11` and hides the title inside a hover `title=""` attribute — unreadable on projectors, touchscreens, and fast Q&A scans.
2. **Unplanned detours invisible in speaker script (`talk_build/speaker.js:138`):** `row.hidden = !beat.priority && !here;` hides every Q&A backup slide from the speaker's script unless already open, breaking even `Cmd+F` in the speaker window.
3. **Popup-only presenter mode (`talk_build/talk.js:545-560`):** `window.open("", "", "popup,width=1240,height=780")` returns `null` inside sandboxed viewers (YA artifact viewer, embedded previews). Two-tier fallback fixes this cleanly:
   - *Tier A (In-tab / Sandbox-safe HUD):* `?view=presenter` (or `P` toggle) renders a split layout (scaled stage + next click + pace + natural search + full detour tray) inside the same tab — zero `window.open`.
   - *Tier B (Dual-screen without popup blockers):* Any two tabs of the same `talk.html` sync `{beat, click, black, started}` over **`BroadcastChannel`** (with `localStorage` `storage`-event fallback on `file://`).
4. **Return-to-main-spine safety:** Jumping across detours and evidence entries during Q&A needs an explicit **jump history stack** (`← Return to: <beat>` pill + `Alt+←`) so the speaker can pop back to the exact main-spine beat & click without disturbing pace tracking.

### 1.3 Zero-dependency natural-query ranking (typed now, voice-query-ready later)
Rather than bundling Fuse.js (~25 KB) or MiniSearch (~22 KB), a **~90-line zero-dependency ranker** in `talk.js` scores all beats, detours, and evidence entries in <0.5 ms and handles **both** terse 2-letter shortcuts (`csf`, `lao`) and natural-language Q&A phrases (`"what about lao"`, `"how does csf work"`):
- **Query normalization:** Lowercase, strip punctuation, drop common English stopwords (`what`, `about`, `how`, `does`, `the`, `is`, `work`, `show`, `me`) when ≥1 content token remains — so `"what about Lao?"` and `"lao"` produce identical top hits.
- **Weighted indexed fields per item:**
  1. `chip` / short label & `id` (`4.0×`) — e.g., `lao`, `csf`, `seeds`, `ablations`
  2. `title` (`3.0×`)
  3. `parent` beat title, `evidence` / `ref` locators, & metric/dataset names (`2.0×`)
  4. `notes` (spoken bullets), `alt` text, & `tips` (`1.0×`)
- **Scoring:** Per content token, take best match across fields: exact word match (`1.0`) > word-prefix (`0.85`) > substring (`0.65`) > ordered character subsequence (`0.4`, e.g., `wfa` → `waterfall`). Rank by sum of weighted scores with a small coverage bonus for matching multiple query tokens.
- **Projector privacy:** Invoking `/` or `Cmd+K` inside the Speaker HUD keeps the palette strictly on the speaker's screen; `Tab` previews a candidate in the HUD, and only `Enter` / click commits the jump to the audience screen.

---

## 2. Local voice-query search & ASR aids — Sketch / Proposal (Future Phase)

> **Scope note:** This section is a **sketch/proposal** for a future phase (not a Stage 4B-2 implementation target). Per user steering, we explicitly **exclude** heuristic speech-to-talk-position alignment, pacing inference, and voice auto-advance. The sole proposed voice use case is **voice-to-search-query**: capturing a short spoken Q&A question or keyword phrase locally and feeding the transcript into the exact same natural-search ranker from §1.3 to display Top-3 candidate jumps on the Speaker HUD.

### 2.1 Local English ASR model options & presenter-laptop CPU/RAM/latency budgets

A presenter laptop during a conference or lab talk typically has **no discrete GPU** (Apple Silicon M1–M4 or x86 ultrabook CPU + unified RAM), is already driving an external 1080p/4K projector + browser + possibly Zoom/OBS screen-share, and must avoid loud fan spin-up or thermal throttling.

| Model & Runtime | Quantization / Size | Peak RAM | Laptop CPU RTF (lower = faster) | Latency profile | LibriSpeech Clean WER | Presenter-laptop verdict |
|---|---|---|---|---|---|---|
| **Sherpa-ONNX Streaming Zipformer-en** (`k2-fsa/sherpa-onnx`) | INT8 (~60–90 MB) | **~150–300 MB** | **0.04–0.08** (1–2 CPU threads) | **50–150 ms** true streaming partials | ~3.0–3.5% | **Best low-footprint streaming default:** negligible RAM/fan impact, native **hotword boosting (`hotwords.txt`)** for technical acronyms (`CSF`, `LOO`, `Lao`, `WER`, `LoRA`, `GRPO`) |
| **NVIDIA Parakeet TDT 0.6B (v2/v3)** via `sherpa-onnx` | INT8 (~650 MB) | **~1.3–2.7 GB** (ORT tensor peak) | **0.05–0.09** (~11–18× real-time on CPU) | ~150–300 ms endpointed utterance | **~2.0–2.2%** (near-SOTA English) | **Best accuracy-per-second on 16+ GB laptops** for push-to-talk Q&A utterances; heavier RAM footprint than Zipformer |
| **Moonshine (`base` / `small`)** ONNX (native or Transformers.js WebGPU/WASM) | INT8 (~65–150 MB) | **~150–350 MB** | **<0.10** (variable-length encoder) | **100–250 ms** short-utterance latency | Competitive on short queries | **Strongest short-query / zero-padding encoder** (avoids Whisper's 30 s padding waste); native local process preferred over in-browser WASM to avoid stealing browser animation threads |
| **Whisper (`whisper.cpp` `base.en` / `small.en`)** | Q5 / Q8 (~60–200 MB) | **~80–260 MB** | **0.07–0.25** | 400 ms–1.2 s (fixed 30 s window padding) | ~3.6–4.5% | **Reliable fallback** when already installed locally; slower time-to-first-token on short 2–5 s queries than Moonshine/Parakeet/Zipformer |
| **Browser Web Speech API** (`SpeechRecognition`) | Browser built-in | Negligible | Cloud-dependent | Variable | N/A | **Explicitly ruled out:** Chromium routes audio to Google cloud servers and fails offline, violating our hard zero-network constraint |

**Budget takeaway for presenter laptops:**
- Target **≤500 MB RAM** and **≤2 CPU cores (<15% sustained CPU)** for an always-ready background companion during a live talk → **Sherpa-ONNX streaming Zipformer-en (INT8)** or **Moonshine-base (INT8)** fits comfortably even on an 8–16 GB laptop alongside Zoom/projector.
- On a 16–32 GB laptop running push-to-talk (decode only while hotkey is held, idle 0% CPU otherwise), **Parakeet TDT 0.6B (INT8 via `sherpa-onnx`)** delivers the highest English accuracy (~2.0% WER) at ~15× real-time with ~200 ms turnaround on a 4-second Q&A phrase.
- **Technical jargon boosting is load-bearing:** General English ASR routinely mangles paper acronyms (`CSF` → `"see us if"`, `LOO` → `"Lou"`, `Lao` → `"low"`, `LoRA` → `"Laura"`). Passing an auto-extracted deck lexicon (`chips + titles + capitalized/glossary tokens`) as Sherpa-ONNX hotwords (or a post-ASR phonetic/fuzzy bias in the §1.3 ranker) directly solves this.

### 2.2 Presentation-room audio input/output considerations

Live conference rooms and seminar rooms are hostile acoustic environments; audio capture design matters more than raw LibriSpeech WER:

1. **Speaker bleed, room PA echo, & acoustic feedback:**
   - If the laptop plays any audio (e.g., an embedded demo clip or remote Zoom questioner over room PA), the laptop mic picks up PA reverb + speaker bleed.
   - **Guardrail:** The companion **captures audio only** (read-only input stream, never monitors/routes mic audio to speakers) so it can never cause PA feedback squeal. When a demo clip plays in `talk.html`, capture pauses automatically.
2. **Push-to-talk / hotkey capture vs. always-on room-mic Q&A capture:**
   - *Room-mic eavesdropping (distant audience member without a handheld mic):* Far-field SNR is typically poor (<5 dB) with room reverb and side-chatter; always-on listening also burns CPU/battery and creates privacy discomfort.
   - **Recommended default — Push-to-Talk (PTT) / Hotkey (`Hold V` or `Click Mic` on Speaker HUD) while repeating the question:** Standard conference etiquette already asks speakers to repeat audience questions into their lapel/podium/laptop mic (*"The question is: what happens on Lao with CSF?"*). Holding a PTT key (or toggling single-utterance capture with VAD auto-stop after 1.2 s silence) gives clean near-field audio from the speaker's own mic, 0% CPU when idle, and zero false triggers during banter.
   - *Optional room/handheld-mic mode (Zoom/remote or routed PA feed):* When the laptop receives clean remote audio via virtual loopback or a tabletop USB boundary mic, a single-shot *"Listen Q&A"* toggle with VAD auto-stop can capture the questioner directly, still strictly outputting **suggested HUD chips** (never auto-jumping).
3. **Mute, privacy, & zero-network guardrails:**
   - **Explicit live indicator:** High-contrast `● MIC LIVE` badge in the Speaker HUD whenever capture is active; single-tap `Esc` / `M` hard-mutes and clears the transient query buffer.
   - **RAM-only, zero persistence:** Audio frames stay in a volatile in-memory ring buffer (<10 s) and are discarded immediately after transcription; nothing is written to disk and zero packets ever leave `127.0.0.1`.
   - **Strict zero-network static deck boundary:** Core `talk.html` never requests `getUserMedia()`, never embeds WASM ASR weights, and never opens a socket unless explicitly opted in via `?voice=ws://127.0.0.1:18765` (or an explicit *Connect local ASR* button in the Presenter HUD). If the companion is not running, `talk.html` behaves identically to a pure static HTML file with zero console errors.

### 2.3 Proposed localhost companion protocol (sketch)
If implemented in a future phase, a thin ~80-line local daemon (`scripts/talk-voice` wrapping `sherpa-onnx` + `sounddevice` at 16 kHz mono PCM) talks to the Speaker HUD over `ws://127.0.0.1:18765`:
- **HUD → Companion (on connect):** `{"type": "hello", "talk": "<slug>", "hotwords": ["LOO", "CSF", "Lao", "WER"]}`
- **HUD → Companion (PTT press/release):** `{"type": "listen", "active": true | false}`
- **Companion → HUD (streamed query text):** `{"type": "query", "is_final": false | true, "text": "what about Lao and CSF"}`

`talk.js` simply populates the natural-search palette input with `text` and runs the **exact same §1.3 ranker**, pinning the Top-3 candidate slides/detours/evidence cards on the Speaker HUD for 1-click (`Enter` or `1`/`2`/`3`) confirmation. **No automatic projector jump, no speech-to-slide alignment.**

---

## 3. Actionable Stage 4B-2 handoff spec for `talk_build/` (`2c9ddfb1`)

### Concrete Stage 4B-2 implementation targets (static, zero-network `talk.html` only)
1. **P0 — Compact labeled detour chips (`talk_build/talk.js:264-274`, `deck.py`):**
   - Support optional `label="..."` attribute on `## Detour {#id .down label="Lao"}` headings; when omitted, auto-derive a 2–3 word chip from the detour title or humanized `id`.
   - Replace `Details: 1 · 2 · … · 11` (`downs.length > 5`) with:
     - On the **audience slide**: up to 4–5 compact labeled chips + a `+N more (/)` overflow pill.
     - On the **Speaker HUD / notes panel**: all detours of the current beat as labeled chips, plus an *"All detours"* toggle (fixing `speaker.js:138` where unplanned detours are hidden).
2. **P0 — Offline Natural-Search Q&A Jump Palette (`/` or `Cmd/Ctrl+K`, ~150 LOC in `talk.js`):**
   - Index all beats, detours, and evidence rider entries (`id`, `kind`, `parent`, `chip`, `title`, `notes`, `alt`, `tips`, `refs`).
   - Implement the §1.3 stopword-stripping weighted prefix/substring/subsequence ranker so both terse keys (`/csf`, `/lao`) and natural questions (`"what about lao"`) hit the right slide/detour/evidence entry in ≤2 keystrokes or one short phrase.
   - Keyboard + touch: `↑`/`↓` select, `Enter` jump (updates audience screen), `Tab` preview privately in Speaker HUD, `Esc` close; ≥40 px tap targets + visible `Jump (/)` button.
3. **P0 — Return-to-main-spine jump stack (`talk.js`):**
   - Push `{beat, click}` onto `jumpStack` on every palette, detour-chip, or evidence jump; render a `← Back to: <beat>` pill in the Speaker HUD (`Alt+←`) to return cleanly without disturbing pace tracking.
4. **P1 — Sandbox-safe Presenter HUD & `BroadcastChannel` sync (`talk.js`, `speaker.js`):**
   - In-tab `?view=presenter` (`P` key) fallback when `window.open` is blocked (`talk.js:545-560`, e.g., YA artifact viewer).
   - Bidirectional `BroadcastChannel` (`talk-sync:<slug>`, with `localStorage` fallback for `file://`) so any two manually opened tabs sync audience + presenter without popup blockers.

### Deferred to future phase (sketch only — do NOT build in Stage 4B-2)
- Optional local-ASR voice-query companion (`scripts/talk-voice` over `ws://127.0.0.1:18765`, Sherpa-ONNX Zipformer/Parakeet/Moonshine, PTT hotkey, hotword boosting, RAM-only privacy guardrails). Keep `talk.js`'s search input cleanly callable (`setSearchQuery(text)`) so a future companion hook plugs in with ~40 LOC and zero refactoring.

---

## Layer 2 — Primary artifact pointers
- Current `talk_build` presenter & detour implementation: `talk_build/talk.js` (`:264-274`, `:542-561`), `talk_build/speaker.js` (`:1-256`)
- Sherpa-ONNX (Zipformer / Parakeet TDT 0.6B INT8 streaming & hotwords): [k2-fsa.github.io/sherpa/onnx](https://k2-fsa.github.io/sherpa/onnx/) · [github.com/k2-fsa/sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx)
- Moonshine ONNX (Useful Sensors): [github.com/usefulsensors/moonshine](https://github.com/usefulsensors/moonshine)
- `whisper.cpp`: [github.com/ggml-org/whisper.cpp](https://github.com/ggml-org/whisper.cpp)
- Client-side zero-dependency search references: [Fuse.js](https://www.fusejs.io/) · [MiniSearch](https://lucaong.github.io/minisearch/)
- Presentation presenter/overview references: [Slidev](https://sli.dev/guide/ui.html) · [Reveal.js Speaker View](https://revealjs.com/speaker-view/) · [Quarto / reveal.js-menu](https://quarto.org/docs/presentations/revealjs/presenting.html)
