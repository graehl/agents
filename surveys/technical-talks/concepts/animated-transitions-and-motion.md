# Concept: Animated transitions, click reveals, and motion systems

**Layer 0 — Triage**
- **Scope:** Empirical foundations and engineering mechanisms for meaningful slide motion — **Heer & Robertson (2007)**, **Gemini (2020)**, **Animated Vega-Lite (2022)**, **Shiki Magic Move**, **GSAP Flip**, **CSS View Transitions API**, **Reveal.js Auto-Animate**, **Slidev**, **Manim Slides**, **Motion Canvas**, and **`talk_build/motion.py`**.
- **Delta over static slides or embedded MP4s:** Meaningful state transitions preserve *object constancy* (viewers track what moved, grew, reordered, or filtered rather than re-reading a new slide from scratch) while remaining speaker-paced, reversible (`←`), jumpable by URL hash, and collapsible to a clean final state in reading/print views.
- **Evidence ceiling & failure boundary:** Perceptual studies confirm animated transitions improve object tracking and value estimation over jump cuts (Heer & Robertson 2007), and are preferred in presentations even when static small multiples win in exploratory analysis (Robertson et al. 2008; cited in [kim2020-gemini](../related-work/readings/kim2020-gemini.md)). Failure mode: simultaneous multi-axis + mark + sort morphs violate *apprehension* (Tversky et al. 2002); **staging** (e.g., rescale axes, pause, then move marks) and **slow-in/slow-out easing** are load-bearing.
- **Adopt-when:** The *change itself* is the claim (before→after repair, hyperparameter sweep, step-by-step code/pseudocode evolution, Pareto frontier shift, or decoding step).

---

## Layer 1 — Mechanism matrix & `talk_build` contrast

| System | Motion mechanism | Offline / single-file HTML fit | Speaker-paced (`→`/`←`/jump) | Reading/print fallback | Strengths & failure modes |
|---|---|---|---|---|---|
| **`talk_build/motion.py` (current)** | Build-time 30fps SVG attribute/text diffing (`stops`, `changes`) | **Excellent:** 0 runtime scene JS, deterministic, single HTML | Native (`to="state"`, reversible, URL-addressable) | Opens on final state; marks start ghost | **Hard limit:** strict same-element-tree invariant (`MotionError` if element count/order changes); no staged sub-steps; `lines` lacks `states:` |
| **Gemini** ([reading](../related-work/readings/kim2020-gemini.md)) | Declarative `step := (component, change, timing, enumerator)` between Vega start/end states | Needs Vega/Gemini JS runtime (~300 KB+) | Can drive discrete steps | Final Vega state | Proved declarative staging eliminates 7/11 D3 dev animation bugs; great **design template** for `talk_build` staged transitions |
| **Animated Vega-Lite** ([reading](../related-work/readings/zong2022-animated-vegalite.md)) | `time` encoding channel + timer-driven selections (`key`, `rescale`) | Needs Vega JS runtime | Timer-first; slider/click binding optional | Swapping `time`→`column` gives small multiples | Low-viscosity unification of static/interactive/animated; clarifies `rescale: false` vs `true` policy |
| **Shiki Magic Move** ([shiki-magic-move](https://shiki-magic-move.netlify.app/)) | Token-level AST/Myers diff + FLIP position morph across code/text states | **Excellent:** build-time Shiki tokenization + tiny (~5 KB) FLIP runtime | Native per-click state stepping (used in Slidev) | Static final or side-by-side code blocks | **Best-in-class** for progressive pseudocode, algorithm diffs, and annotated token/transcript diffs |
| **GSAP Flip** ([gsap.com/docs/v3/Plugins/Flip](https://gsap.com/docs/v3/Plugins/Flip/)) | JS FLIP (`getState` → DOM mutate → `Flip.from`) | Offline bundle (~30–50 KB); note GreenSock license for MorphSVG | Full timeline & reverse control | Final DOM state | Smoothly handles reparenting/reordering/grid-to-slide shifts; MorphSVG is paid |
| **CSS View Transitions API** (`document.startViewTransition`) | Browser-native raster/DOM snapshot morph via `view-transition-name` | **Zero KB library** (native Chromium/modern browsers) | Instant with DOM state switches | Graceful fallback (instant swap) | Great for layout/card/panel morphs; **weak** for internal SVG path/coordinate morphing (cross-fades snapshots instead of tweening vertices) |
| **Reveal.js Auto-Animate** (`data-auto-animate`, `data-id`) | Cross-`<section>` CSS/SVG property matching by `data-id` | Already inside `talk_build`'s Reveal.js! | Native slide-to-slide | Separate sections in print | Forces duplicating whole slides for one chart transition; breaks `talk.md`'s one-beat-many-clicks model |
| **Slidev** ([sli.dev](https://sli.dev/)) | Vue SPA with `<v-clicks>`, `magic-move`, Mermaid, UnoCSS | Static SPA bundle (directory, not single HTML); PDF `--with-clicks` | Native | PDF/SPA | Strong developer-talk UX, but replaces `talk.md`'s reading-view + speaker-pace + `check`/`shots` pipeline |
| **Manim Slides** ([manim-slides](https://manim-slides.eertmans.be/)) | Python Manim rendered to H.264/WebM clips split at `self.next_slide()` | Offline HTML/Reveal.js + video files (heavy, multi-file) | Pause/loop/next clip; reverse is jump-to-clip | Static poster frame | **Unmatched** for 3D geometric/vector-space intuition (3Blue1Brown), but slow render loop and non-searchable raster video |
| **Motion Canvas** ([motioncanvas.io](https://motioncanvas.io/)) | TypeScript generator-based Canvas animation + `beginSlide()` | Offline browser app / rendered video | Interactive Presentation Mode | Video/frames | Great for algorithm/async-flow animations; separate authoring toolchain from Markdown talks |

### Concrete architectural lessons for `talk_build`
1. **Keep build-time SVG diffing (`motion.py`), but relax two bottlenecks:**
   - Support `states:` on `lines` (and new `pareto` / `waterfall` / `dumbbell` / `stacked` forms), not just `bars` and `dots`.
   - Allow **staged transitions** (inspired by [Gemini](../related-work/readings/kim2020-gemini.md)): e.g., `stage: [rescale, move]` or automatic enter/exit fade via `opacity` without forcing authors to hand-preallocate invisible elements in `.scene.js`.
2. **Adopt token-level FLIP (Shiki Magic Move style) for code & text diffs:**
   - A lightweight, zero-network token-diff + CSS-transform FLIP pass (~100 lines of JS in `talk.js`) handles both **code/pseudocode step-throughs** and **ASR/MT/LLM transcript before→after diffs** far better than static `.card` swaps.
3. **Reserve Manim Slides / Motion Canvas strictly for bespoke geometric/3D clips:**
   - Embed as offline local `<video>` (or WebM/MP4 loop) only when continuous 3D camera motion or fluid vector-field deformation is the central pedagogical point; never use video for 2D statistical charts or text.

---

## Layer 2 — Primary artifact pointers
- Heer & Robertson (2007), *Animated Transitions in Statistical Data Graphics*, IEEE TVCG: DOI `10.1109/TVCG.2007.70539` · [idl.uw.edu/papers/animated-transitions](https://idl.uw.edu/papers/animated-transitions)
- Kim & Heer (2020), *Gemini*: [arXiv:2009.01429](https://arxiv.org/abs/2009.01429) · [reading](../related-work/readings/kim2020-gemini.md)
- Zong et al. (2022), *Animated Vega-Lite*: [arXiv:2208.03869](https://arxiv.org/abs/2208.03869) · [reading](../related-work/readings/zong2022-animated-vegalite.md)
- Shiki Magic Move: [shiki-magic-move.netlify.app](https://shiki-magic-move.netlify.app/)
- GSAP Flip: [gsap.com/docs/v3/Plugins/Flip](https://gsap.com/docs/v3/Plugins/Flip/)
- Manim Slides: [manim-slides.eertmans.be](https://manim-slides.eertmans.be/) · Motion Canvas: [motioncanvas.io](https://motioncanvas.io/)
- Slidev: [sli.dev](https://sli.dev/)
