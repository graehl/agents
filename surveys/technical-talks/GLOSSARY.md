# Glossary: technical-talks survey

> Survey-scoped vocabulary governing `surveys/technical-talks/` — slide-ready
> infoviz, declarative diagramming, animated state transitions, and ML-talk
> authoring systems.

| Term | Meaning |
|---|---|
| **Apprehension & congruence** | Tversky et al. (2002) principles for animation: transitions must reflect the conceptual structure of the change (*congruence*) and remain slow/simple enough to perceive accurately (*apprehension*). |
| **Build-time baking (frame-diffing)** | Pre-rendering animation keyframes at build time into SVG attribute/text deltas (`talk_build/motion.py`), eliminating runtime diagram/layout engines at the cost of a fixed-topology DOM invariant. |
| **Compound scenegraph** | Bluefish's extension of a tree scenegraph that tracks both hierarchical containment and cross-hierarchy adjacency/alignment relations via `<Ref>` proxies (`pollock2024-bluefish`). |
| **Declarative relation** | A relaxed UI component that positions or connects elements without owning them exclusively (e.g., `Align`, `Distribute`, `Background`, `Arrow` in Bluefish/GoFish). |
| **Expressivity cliff** | The abrupt jump in effort when a high-level template grammar cannot express one extra annotation or mark, forcing a drop to raw coordinates or low-level DOM/SVG code. |
| **FLIP** | *First, Last, Invert, Play* layout animation technique (used by GSAP Flip and CSS View Transitions): measure start/end bounding boxes, apply inverse transforms, then animate to identity. |
| **Iso-slope / budget curve** | A contour line on a 2D Pareto scatter encoding a constant trade-off ratio (e.g., constant latency-adjusted quality, FLOPs budget, or memory ceiling) to make dominance and exchange rates legible at a glance. |
| **Object constancy** | Preserving identity of visual marks across state transitions (via key fields or `data-id`) so viewers track what moved, grew, or reordered instead of re-reading from scratch (Heer & Robertson 2007). |
| **One-minute slide constraint** | The presentation regime for conference/lab talks: projector-legible (≥30 px on a 1600 px stage), one comparison per frame, viewed for ~45–75 s while listening, distinct from dense print posters or hover-driven dashboards. |
| **Progressive click highlight (`at=`)** | `talk.md` binding `[spoken words]{at="target"}` that lights named SVG `<g id>` groups, chart series/rows, or table cells/rows in sync with speaker clicks while dimming or blurring unmentioned parts. |
| **Semantic role** | Argument-level styling class in `talk_build` (`.focus`, `.rival`, `.good`, `.wrong`, `.context`, `.estimated`) that drives color, stroke dash, and marker shape consistently across slides and grayscale output. |
| **Staged transition** | Splitting a multi-change animation (e.g., axis rescale + mark move + label enter) into sequential sub-steps so viewers follow each change separately (`kim2020-gemini`). |
| **Token-centric dataflow** | Mechanistic ML visual idiom (e.g., `cho2024-transformer-explainer`) that tracks concrete input tokens as continuous visual ribbons/heatmaps through operations rather than static box-and-arrow block diagrams. |
| **Viscosity** | Cognitive-dimensions metric for how much code must be rewritten to switch between related visual encodings (e.g., static small multiples vs. click-highlighted vs. animated; `zong2022-animated-vegalite`). |
| **Zero-network runtime** | Hard deployment constraint for talks: the built HTML deck must render, animate, and present completely offline (no CDN fonts, JS, tiles, or remote APIs). |
| **Q&A Jump Palette** | Zero-dependency client-side command palette (`/` or `Cmd/Ctrl+K`) in `talk.html` that fuzzy-ranks beats, detours, notes, tooltips, and evidence refs in ≤2 keystrokes without exposing search UI on the audience projector. |
| **Labeled detour chip** | Compact semantic pill (`label="Lao"`, `label="CSF"`) replacing opaque numeric detour links (`Details: 1 · 2 · … · 11`) on beats with >5 detours. |
| **Local-ASR companion bridge** | Optional localhost-only (`ws://127.0.0.1:<port>`) streaming ASR daemon (e.g., Sherpa-ONNX Zipformer with deck hotwords) that feeds live Q&A transcripts into the Speaker HUD's ranker as 1-click suggestions without ever hijacking the projector. |
