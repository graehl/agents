# Concept: Declarative charts and grammars for offline slides

**Layer 0 — Triage**
- **Scope:** Statistical/benchmark visualization libraries that compile declarative data specs into projector-legible SVG/Canvas for zero-network ML talks: **Observable Plot**, **Vega-Lite (`vl-convert`)**, **Apache ECharts**, **D3**, **Typst Lilaq**, and **GoFish**.
- **Delta over hand-drawn Matplotlib/SVG:** Separates data + semantic encoding from pixel coordinates, enabling consistent typography, direct labeling, and automated scale/domain resolution across slides without repeating layout boilerplate.
- **Evidence ceiling & failure boundary:** Mature ecosystems for standard statistical forms (Pareto scatter, waterfall, slopegraph, dumbbell, diverging stacked bars). However, **none** natively wire into `talk.md`'s `[spoken words]{at="target"}` click-highlight contract or `--focus`/`--rival` grayscale-safe role tokens without a thin wrapper or post-processor.
- **Adopt-when:** Adding a new statistical chart form to `talk_build` (prefer native Python SVG generation in `talk_build/chart.py` for canonical ML-talk forms; use `vl-convert` or Observable Plot via Node/`linkedom` only as build-time SVG generators for exotic/one-off statistical graphics).

---

## Layer 1 — Operational comparison & offline pipelines

| Package | Spec paradigm | Offline static SVG build | Zero-network runtime | Click-target (`<g id>`) & CSS role wiring | Animation / state transitions | Best ML-talk fit |
|---|---|---|---|---|---|---|
| **Observable Plot** ([observablehq.com/plot](https://observablehq.com/plot/)) | Concise JS mark-composition grammar (`Plot.dot`, `Plot.barY`, `Plot.ruleY`, `Plot.line`) | Node.js + `linkedom`/`jsdom` (`document` option) emits clean `<svg>` | 100% static SVG (0 KB runtime JS) | Good: `ariaLabel` / class / post-process `g` wrapping; CSS `var(--focus)` works in inline SVG | Static by default; needs FLIP/WAAPI or baked frames | Rapid prototyping & custom statistical hybrids (waterfall, slopegraph, dumbbell, Pareto) |
| **Vega-Lite + `vl-convert`** ([vega.github.io/vega-lite](https://vega.github.io/vega-lite/), [vl-convert](https://github.com/vega/vl-convert)) | JSON Grammar of Graphics + layered/faceted specs | Rust binary / Python `vl_convert.vegalite_to_svg(spec)` — **zero Node, zero browser** | 100% static SVG (or ~300 KB bundled Vega runtime for interactive) | Moderate: emits `<g class="mark-...">` groups; per-datum `id` requires Vega `name`/`description` or post-processing | None in static SVG; [Animated Vega-Lite](../related-work/readings/zong2022-animated-vegalite.md) / [Gemini](../related-work/readings/kim2020-gemini.md) require JS runtime | Python-native declarative specs where JSON is committable evidence (see `topics/pareto-figures.md`) |
| **Apache ECharts** ([echarts.apache.org](https://echarts.apache.org/)) | Declarative JS option object; SVG or Canvas renderer | Server-side SVG (`echarts.init(null, null, {renderer: 'svg', ssr: true})`) | Offline bundle (~1 MB full, ~150–300 KB tree-shaken) for live morphs | Poor for external CSS `at=` dimming; owns its own DOM/theme and hover state | **Best-in-class `universalTransition`** (morphs bar↔pie↔scatter by `id`) | Embedded interactive/morphing widgets when single-file size is relaxed |
| **D3** ([d3js.org](https://d3js.org/)) | Low-level scales, shapes, joins, transitions | Node + `linkedom` or browser | Small (~15–30 KB modular) | Full control over `<g id>` and `var(--role)` | Imperative `.transition()`; high bug rate vs. declarative ([Gemini](../related-work/readings/kim2020-gemini.md): 7/11 D3 devs made transition bugs) | Custom bespoke mechanistic scenes, never routine slide charts |
| **Typst + Lilaq** ([lilaq.org](https://lilaq.org/)) | Native Typst plotting package for publication/slide figures | `typst compile --format svg` (millisecond Rust CLI) | 100% static SVG/PDF | Weak for HTML `at=` (Typst emits `<path>` glyphs without semantic `id`s unless post-processed) | Step-by-step slide frames via Touying `#pause` (no smooth tweening) | Best if the whole deck is authored in Typst/Touying rather than `talk.md` |
| **GoFish** ([gofish-graphics](https://github.com/gofish-graphics/gofish), DOI `10.1109/TVCG.2025.3634250`) | Recursive Gestalt operators (spacing, containment, connection) bridging GoG and diagrams | TS/Python build to SVG | Static SVG | High potential (named components/operators), early ecosystem (2025–2026) | Not yet a turnkey slide-transition engine | Watching closely for hybrid chart+diagram specimens (waffle, mosaic, annotated ribbons) |
| **`talk_build/chart.py` (baseline)** | Minimal YAML (`form: bars \| lines \| dots`), 5 semantic roles, `states:` | Pure Python stdlib + PyYAML → inline `<svg>` | 0 KB chart library; ~38 KB `talk.js` handles `at=` + baked motion | **Native:** every row/series/ref is `<g id="chart.item">`, `var(--focus)` + grayscale-safe dashes/markers | Declarative `states:` + `order` + `from=previous` (only `bars` & `dots`) | Core ML-talk charts once missing canonical forms are added natively |

### Key operational takeaways for `talk_build`
1. **Why native `talk_build/chart.py` beats wrapping a heavy JS chart library for canonical ML forms:**
   - `talk_build` enforces three presentation-specific invariants that general-purpose libraries (Observable Plot, Vega-Lite, ECharts) do **not** enforce by default:
     1. **Projector typography & direct labeling:** ≥30 px axis text, 36–38 px values on a 1700 px canvas (`talk_build/chart.py:25`), zero legends, direct end-labels with collision-avoidance (`spread()` at `chart.py:319`).
     2. **Semantic role + grayscale redundancy:** `.focus`/`.rival`/`.good`/`.wrong`/`.context` automatically bind both CSS color tokens and distinct stroke dashes/marker shapes (`STROKES` at `chart.py:114`).
     3. **Click-target & motion integration:** every named item gets a deterministic `<g id>` for `at="chart.item"`, `ahead=blur`, and build-time frame-diffing (`motion.py:48`).
   - Wrapping Vega-Lite or Observable Plot for standard ML forms (Pareto, waterfall, dumbbell, diverging stacked) still requires writing a custom theme, direct-label collision solver, role-to-stroke mapper, `<g id>` injector, and state-diffing bridge — often *more* glue code than implementing the form directly in `chart.py` (~120–200 lines of Python SVG per form).
2. **Where external declarative libraries win:**
   - **Vega-Lite (`vl-convert`)** or **Observable Plot (Node + `linkedom`)** are ideal as an **offline build-time escape hatch** for non-canonical exploratory/statistical charts (e.g., hexbin density, ridgeline, small-multiple heatmaps) where hand-coding SVG scales is wasteful, provided the output is treated as a static SVG figure (or wrapped with `<g id>` layers).

---

## Layer 2 — Primary artifact pointers
- Observable Plot headless SVG guide: [observablehq.com/plot](https://observablehq.com/plot/)
- `vl-convert` offline Rust/Python compiler: [github.com/vega/vl-convert](https://github.com/vega/vl-convert)
- Apache ECharts Universal Transition: [echarts.apache.org/handbook/en/how-to/animation/transition](https://echarts.apache.org/handbook/en/how-to/animation/transition/)
- Typst Lilaq plotting: [lilaq.org](https://lilaq.org/)
- GoFish (Pollock & Satyanarayan, IEEE TVCG 2025): DOI `10.1109/TVCG.2025.3634250`, [vis.csail.mit.edu](https://vis.csail.mit.edu/)
- Grounded readings: [zong2022-animated-vegalite](../related-work/readings/zong2022-animated-vegalite.md), [kim2020-gemini](../related-work/readings/kim2020-gemini.md).
