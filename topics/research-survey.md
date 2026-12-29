# Topic: research-survey

> How the project surveys an active research field and maps its
> frontier; governs `literature-search.md`, `field-map.md`,
> `frontier-map.md`, and the `surveys/` artifact tree.

Governs: surveying a research field, mapping its frontier, fetching related work, or extracting/reading a paper

## Contracts

- A **field survey is standalone reference material**, not a branch-scoped
  `research/` artifact. Its default and canonical cross-project location is
  `~/agents/surveys/<field-slug>/`, and it outlives any single experiment
  branch. Use another project-local location only when the user explicitly
  requests it. Research papers reference the canonical survey rather than
  duplicating per-paper related-work extraction.
- **Survey requests default to grounded and persistent.** An explicit `light`,
  `recall`, or `ungrounded` modifier selects one ungrounded mode: answer in
  conversation from model memory plus optional light search, without
  downloading primary sources or creating or modifying survey artifacts. A
  field- or frontier-survey request with no such modifier runs the grounded
  fetch+read pipeline and maintains the canonical survey tree. An ordinary
  explanation that does not request a survey remains conversational.
- **Per-survey layout.** A survey subdir holds: `survey.md` (the "total
  survey" — map + territory/relationships, linking to concept pages by short
  handle); `GLOSSARY.md` (survey-scoped vocabulary, governing every doc below
  the subdir by path, as a research program's glossary governs its subtree);
  `concepts/<short>.md` (committed per-concept understanding/analysis pages);
  `related-work/` (`papers.yaml` manifest + committed Markdown/provenance under
  `extract/` + committed per-paper reading notes under `readings/`); and
  `frontier.md` (the frontier overlay). Where the top-level glossary is a
  lone `GLOSSARY.md`, each survey subdir is also listed as a row there so
  surveys are discoverable from the shared vocabulary; beside a
  `GLOSSARY.agents.md` a row is optional, since `surveys/` itself and
  cross-links reach them ([glossary](glossary.md) § Contracts).
- **Survey tooling runs in its own environments, and a missing dependency
  is repaired, never a reason to skip a step.** Invoke `related-work` as a
  command, not as `python3 scripts/related-work`: its `uv` script header
  supplies its Python and PyYAML. PDF extraction needs the isolated
  `marker-pdf` tool environment of [pdf](pdf.md) with its model and GPU
  stack, and HTML derivation runs a pinned `html2text` through `uvx`; the
  default `python3` provides none of these. When `audit`, `fetch` or an
  extraction stops on a missing module or tool, install or select that
  environment and rerun before committing survey edits.
- **`related-work/` is driven by the shared `related-work` engine, never by a
  per-survey script.** `~/agents/scripts/related-work` (on `PATH`) owns fetch,
  extraction, and reconciliation for every survey: `init` scaffolds a new
  `related-work/`, `fetch` builds extracts and stages their committed subset,
  `stage` re-stages that subset for existing extracts, `audit` validates
  required citation metadata, reconciles `papers.yaml` against `extract/`,
  and exits 3 on drift; `status` derives the grounding banner's counts, and
  `list` reports the manifest. Do not write a survey-local
  `fetch.sh`: the last one accumulated three defects the engine now has tests
  for — extracts rekeyed out from under their sentinels, a manifest that
  silently drifted from disk, and a bare invocation that queued every pending
  download at once. A survey needing behavior the engine lacks extends the
  engine.
- **Field and frontier are two views on one representation, not two artifact
  kinds.** A frontier-survey is *additive*: it foregrounds the
  **lower-trustworthiness** subset of a field — unproven / unreproduced claims —
  and adds void + capstone analysis in `frontier.md`. Trust level is already
  carried by each node's effectiveness grade and `[G]`/`[R]` tag; the frontier
  view filters and ranks on it rather than re-representing the field. A frontier
  grounded pass runs *within* an established survey dir (`field-map.md` builds
  the map; `frontier-map.md` overlays on it — the same
  `surveys/<field-slug>/` representation). An ungrounded frontier pass may read
  that map but remains conversation-only and does not modify it.
- **Concept artifacts: three tiers (agent-onboarding packets).** Because the
  primary searcher and reviewer of a survey after initial browsing is a future
  agent onboarding post-cutoff research, structure survey artifacts as a
  tiered, delta-first operational packet rather than prose summaries:
  - **Layer 0 — Triage card (~150–250 tokens; in `survey.md` map nodes and the
    opening header of `readings/<key>.md` / `concepts/<short>.md`):**
    provenance (arXiv/DOI, date, code/weights repo + pinned SHA), **delta over
    pretraining prior** (2–3 sentences naming the exact departure from a known
    baseline; skip textbook motivation), **evidence ceiling & failure
    boundary** (strongest supported claim, strongest baseline + fairness,
    scale/domain regime, and where it loses), and an **adopt-when trigger**.
    Small enough to scan 30–50 papers in one context.
  - **Layer 1 — Operational spec (~1–2k tokens; in `related-work/readings/<key>.md`
    and `concepts/<short>.md`, loaded on demand):** written from a **fetch+read**
    of the full text so a future agent can reason accurately and reimplement
    without hallucinating defaults: (1) **symbol & shape table** (non-standard
    symbols, tensor shapes, units, defaults), (2) **minimal diff-pseudocode /
    equations** (15–40 lines showing only the delta from baseline), (3)
    **load-bearing hyperparameters & gotchas** (init, numerical stability,
    schedules, silent failure modes), (4) **flat evidence & ablation matrix**
    (separating the central-idea-only ablation from bundled data/compute/tuning
    changes, with key curve/Pareto numbers digitized out of figures and cited
    to section/table/page locators), and (5) **composability & skeptics'
    notes** (interactions/conflicts such as FP8/FSDP/memory plus unverified
    claims, confounds, and weak baselines).
  - **Layer 2 — Primary artifact pointers & optional extract (`papers.yaml`,
    source URLs, pinned code SHAs, and—when a grounded field survey persists
    one—`surveys/<field-slug>/related-work/extract/<key>/`):** durable links
    to primary sources and page/section locators, plus a link to the persisted
    full-text extract whenever a grounded survey keeps one (read on demand
    rather than routinely traversed).
- **Standalone paper reads ("extract / read this paper") leave a durable
  Layer 0+1+2 packet.** Reading or extracting a paper outside a field survey
  writes a committed `<key>.md` packet using the same Layer 0/1/2 structure.
  - *Placement:* default to the canonical cross-project store
    `~/agents/papers/<key>.md` (matching `surveys/` in `~/agents/`); use
    project-local `papers/<key>.md` only when explicitly requested or clearly
    project-private.
  - *Lookup:* search **both** project-local `papers/` and `~/agents/papers/`
    (plus relevant `surveys/*/related-work/readings/`) before re-reading a
    paper, and link canonical `~/agents/papers/<key>.md` from surveys rather
    than duplicating the same read across surveys.
  - *No persisted extract required:* a routine standalone read ("read this
    paper", "tell me in detail about it") does **not** need to save or commit
    a PDF extract; Layer 2 pointers to the primary source suffice. Using the
    full figure-preserving `marker-pdf` pipeline (which is expensive) is at
    the agent's discretion for standalone reads—prefer HTML (`arxiv.org/html/`)
    or lighter extraction when sufficient, and invoke `marker-pdf` only when
    dense equations, tables, or figures warrant it.
  - *Frontmatter & future indexing:* keep Layer 0 metadata in consistent YAML
    frontmatter (`key`, `title`, `authors`, `year`, `venue`, `arxiv`/`url`,
    `code_repo`, `code_sha`, `regime`, `adopt_triggers`, `fails_on`) so `rg`
    works immediately and a local, uncommitted DuckDB index (`fts` + optional
    `vss` over Layer 0) can be rebuilt statelessly once the corpus grows past
    ~100–150 packets.
- **Our understanding of each paper read is committed, not only its text.**
  Whatever summary-level result a reader produces for a paper (a subagent's
  digest, the user's remarks, a later rereading) is saved in a section of
  the concept page or pages it bears on, under a heading naming the paper's
  citation key, written for the purpose that prompted the read. A result
  that reaches only the conversation or a synthesis sentence is lost.
  A reader normally writes one per-paper summary first,
  `related-work/readings/<key>.md`, named after the extract's key and kept
  outside `extract/` (whose Markdown the engine owns and hashes): producing
  it helps the reader, and it saves later readers the full text in most
  cases. It opens
  with the extract's `**Source:**` link line, then a dated entry naming the
  reader (the model's short name, or the user), the purpose, and how much
  was read. It gives what the paper claims, with numbers cited to
  `extract/<key>/…md:line`; what that means for the purpose; what the paper
  does not show; and leads worth fetching. Brief a delegated reader to
  write these sections and files itself, so the saved text is the reader's
  own. Concept sections link the per-paper summary when one exists.
- **Two names per paper, and the extract takes the durable one.** The
  **citation key** exists from the moment a paper enters `papers.yaml`; the
  **short handle** — our name for the concept, which may only vaguely resemble
  the paper title — is added later, and only for a paper that earns a concept
  page. So extracts are keyed by citation key: keying them by `short` orphans
  every already-fetched extract the day a handle is assigned.
- **An extract starts with a link to its original.** Its first line is
  `**Source:** *Title* — [PDF](…) · [arXiv](…)`, or `[PDF](…)` or
  `[original page](…)` for non-arXiv sources. Reports and papers can then cite
  our grounded extract directly, and a reader can reach the paper in one
  click. `fetch` writes the line and records the Markdown hash after it.
  `related-work stamp` retrofits older extracts, and `audit` reports a missing
  line as `source-link` drift.
- **Committed Markdown is the full-text extract authority.** Every fetched
  survey commits its `.md`, `.fetched` provenance, and each local figure or
  image the Markdown references — and only those. Saved HTML/PDF, scripts,
  styles, fonts, unrelated page requisites, and figure files the Markdown
  does not link (superseded raster crops, the rest of an arXiv page bundle)
  are rebuildable source cache and remain ignored; they may stay in the
  author's workdir for fidelity review without becoming repository
  authority. The survey's `related-work/.gitignore` hides all of `extract/`
  except Markdown and `.fetched`, so `git add <dir>` and `git commit -a`
  can never sweep cache in; the linked figures are staged by
  `related-work stage`, which `fetch` runs on every new extract and which
  force-adds exactly the set `audit` checks. Do not hand-type `git add -f`
  for extract assets, and do not loosen the ignore rules to admit images by
  extension: no pattern can express "referenced by the Markdown". Source
  preference: when an HTML view exists
  (`arxiv.org/html/<id>`, a blog page), derive the `.md` from it — cleaner and
  cheaper than PDF reconstruction; fall back to **marker-pdf**
  (global § PDF reading; setup in `topics/pdf.md`) only
  for PDF-only papers. The committed understanding page remains the primary
  artifact reasoned and routinely traversed on; the committed full text is the
  source-faithful reference when its summary omits a needed detail. A completed
  extract carries a `.fetched` sentinel written *only* on success — so a
  crashed extraction is retried rather than cached as done — recording the
  method, source URL, validators, derivation version, source/target hashes, and
  fidelity result when applicable. `related-work audit` rejects untracked
  Markdown/provenance, missing or untracked local assets, tracked raw sources,
  and hash drift. `related-work fetch --derive-only` backfills missing Markdown
  from already-saved HTML without network access or a PDF fallback;
  `related-work fetch --revalidate` additionally asks whether a source changed.
  With no validators to send, revalidation means "may have changed", never
  "fresh".
- **A figure whose PDF original is vector is extracted as vector.** marker
  rewrites every figure region — vector originals included — to a raster crop
  at a resolution fixed once at extraction time (`_page_<n>_Figure_<k>.jpeg`),
  and no later zoom recovers what that crop did not capture, which is the one
  thing a durable full-text extract exists to protect. So `related-work fetch`
  asks the same marker run for per-block geometry and hands it to
  `scripts/pdf-figures-svg`, which recuts each figure region from the source
  PDF as SVG and repoints the markdown link. A referenced SVG or raster crop
  is committed with the Markdown; the raster crop stays *linked* for a placed
  bitmap or whose geometry disagrees with the crop — the tool names each such
  case in its output rather than passing over it. `--no-svg-figures` opts out;
  a host that cannot run the pass (no `uv`) reports `figures: raster only
  (…)` on the fetch row, never a silent no-op.
- **A recut figure carries only its own drawings and fits a byte budget.**
  MuPDF's SVG device writes every drawing on the page under the figure's
  clip, so each recut first drops drawings lying wholly outside the figure
  (one 188 MB figure became 53 MB with no pixel changed), and every export
  drops the empty clip groups MuPDF leaves behind. A figure still over
  `figure_shrink.BUDGET_BYTES` (500 KB, tightened from 10 MB on 2026-12-29)
  first has its path coordinates rounded to three decimals (`rounded`, fully
  vector); failing that, its regions of highest drawing cost per unit area
  become embedded 300-dpi bitmap windows, leaving the sparse, zoomable rest
  vector (`windowed`). The SVG opens with a `figure_shrink` comment naming
  the change and check scores. A result is accepted only if its 300-dpi
  render matches the source within a one-pixel shift tolerance on mean,
  visible-pixel and worst-block error, with no new renderer warning;
  otherwise the raster crop stays linked (`oversize`). Above
  `figure_shrink.VECTOR_PREFER_BYTES` (150 KB), `scripts/pdf-figures-svg`
  favors the smaller effective form between the SVG and a crisp WebP render
  capped to `figure_shrink.RASTER_MAX_EDGE` (2048 px per side, matching
  frontier vision models' ~2k × 2k px inspection ceiling; `raster-smaller`).
  Kept raster crops and HTML-derived raster figures are compacted through
  `figure_shrink.raster_shrink` to `≤ 2048 px` WebP (q=85, never bloating;
  animated images untouched). An HTML visual over `BUDGET_BYTES` fails the
  HTML derivation, because fitting it needs the PDF original, and an arXiv
  paper whose HTML derivation fails falls back to its PDF on the same fetch
  (`html_failure` on the row). `stage` refuses, and `audit` reports as
  `asset-size`, any linked asset over `ASSET_CEILING_BYTES` (10 MB), so no
  fitting failure can reach a push. Derived build artifacts (such as uniform
  image indices) stay out of git and are rebuilt from scripts after fetch.
  Shape-preserving reduction is a sketch:
  [`gaps/sketches/svg-shape-compression.md`](../gaps/sketches/svg-shape-compression.md).
- **HTML visuals are linked local assets.** The HTML derivation preserves
  inline SVG and image resources from `img`, `object`, and `embed`; vector
  sources under `BUDGET_BYTES` stay SVG and rasters are bounded to `≤ 2048 px`
  WebP when smaller. Captions remain
  in the Markdown. Standalone SVG restores XHTML/MathML namespaces for
  `foreignObject` labels and preserves SVG attribute/tag case. Figures inside
  retained HTML tables use local `img` links,
  which participate in the same staging and audit as Markdown image links.
  Simple tables stay Markdown, spanning tables retain HTML structure, and
  LaTeXML equation arrays become aligned display math. Figure-internal labels
  are checked through asset preservation rather than scored as missing prose.
  Every protected visual, table, and equation array must survive exactly once;
  `.fetched` records those counts alongside prose and MathML fidelity.
  Missing assets or unsupported visual content reject derivation. Ordinary
  fetch may retrieve missing images; `--derive-only` stays offline and requires
  saved requisites. Rebuild older derivation versions with
  `fetch --derive-only` or `fetch --revalidate`.
- **Failed PDF downloads remain diagnosable.** Beside the PDF cache, a failed
  attempt leaves `<name>.download.json` recording the response status, content
  type, initial bytes, and error; a later successful download removes it. A successful HTTP response without a PDF signature
  is rejected and retained as `<name>.failed-download`; it cannot overwrite
  a previous valid PDF or reach marker as if it were one. These diagnostics
  remain ignored source cache.
- One field map serves both the survey paper/presentation use and the
  prior-art-reconnaissance, instruction, and personal-mastery-reference uses;
  these are views or sparse overlays on the map, not separate factual
  artifacts.
- **Frontier analysis depends on a field map.** Void-ranking is unfounded
  without a map of what is already filled; `frontier-map.md` builds
  the relevant region of `survey.md` first if none exists.
- **Survey-to-participant roster integration.** Grounded surveys consult
  `people/` and `fields/` (project-first, else `~/agents/`) as a fresh-work
  source prior and link the corresponding `fields/<field-slug>.md` node (via
  `survey: surveys/<field-slug>/`) when present. When a principal clears the
  selectivity bar in [people](people.md), auto-create an
  `origin: agent-surfaced` / `status: provisional` dossier with explicit
  `attribution:` provenance and report it in the survey summary.

## Design decisions

- **Require complete citation-shaped entries before grounding** (vs. allowing
  null metadata until fetch): a manifest remains usable as a bibliography and
  the audit can enforce one stable schema throughout the survey lifecycle;
  `verified: false` carries the uncertainty cost until the values are checked.
- **Run a pinned `html2text` through `uvx` for HTML derivation** (vs. vendoring
  it or requiring a global install): the pure-Python converter stays
  reproducible without importing its source into this repository. Before
  accepting output, the engine scores each substantive visible source block
  by the share of its five-word sequences found in a link-free conversion. It
  accepts when at least 98% of all sequences survive, no more than 2% of
  blocks (at least one) fall below 90%, and no flagged block of 30 or more
  words falls below 50%. It requires every MathML expression exactly once as
  TeX, and records hashes plus the result, including flagged blocks, in
  `.fetched`.
- **Protect rich content before the pinned prose converter** (vs. replacing
  it with pandoc or reconstructing every HTML paper from PDF): on the
  2026-09-30 paper fixture, pandoc retained SVG as a data URI and kept spanning
  tables, but still dropped object figures. Explicit asset extraction and
  structure protection preserve all these elements without another converter
  dependency. Cached MMS and TDT papers retain respectively 18 and 11 visual
  elements, 15 and 10 tables, and all 186 and 406 MathML expressions; TDT's 56
  equation arrays become display math. This verifies preservation on those
  papers, not universal support for browser-generated graphics. Unsupported
  canvas, iframe, audio/video, or SVG external dependencies fail explicitly.
- **Tolerate a few short flagged blocks** (vs. requiring every block to
  pass): a single caption, title block, page control or notation-heavy
  sentence converting below 90% rejected whole papers whose body was intact;
  ten sources in the 2026-09-30 speech surveys failed this way. The total and
  long-block limits still reject a lost paragraph.
- **Separate committed authority from source cache** (vs. treating the whole
  fetched page tree as one artifact): Markdown and its referenced assets are
  reviewed and distributed; raw HTML/PDF can remain locally for comparison but
  is ignored and trivially re-fetched from recorded provenance. *Revisit
  candidate (2026-12-22):* because full-text extracts are reproducible from
  Layer 2 provenance (`papers.yaml` + source URLs), committing full extracts
  under `extract/` may be dropped once Layer 1 operational packets prove
  reliably complete and self-contained for downstream agents.

## Invariants

- **Grounding mode is explicit and orthogonal to length.** Ungrounded (`light`,
  `recall`, or `ungrounded`: model memory + optional light search) vs grounded
  (fetch → markdown → citation-verified) is stated at the top of every output.
  An ungrounded answer caps effectiveness grades at `single-source`, carries a
  provenance line, and is never persisted; it must not present itself as
  grounded. Length words such as `brief` do not change grounding.
- **Citation metadata is complete independently of grounding.** Every
  `papers.yaml` entry carries nonempty title, authors, venue, and year fields;
  `related-work audit` reports any missing field as drift. `verified: false`
  marks those values as needing confirmation, not as permission to omit them.
- **Concept understanding pages follow a fetch+read.** `concepts/<short>.md` is
  written from an actual read of the fetched full text — its
  `related-work/extract/<key>/`, or the fetched primary source — not from
  pretrained recall; a durable, checked understanding is the goal. Ungrounded
  output never creates a concept page; a page is added only after fetch+read.
- **Understanding pages hyperlink the viewable full text.** Every
  `concepts/<short>.md` includes **direct, clickable** markdown links (not bare
  arXiv ids) to where the full text is viewed/downloaded — the HTML viewer and/or
  the PDF — so a reader on GitHub reaches the paper in one click. Use the exact
  URL the fetch downloads from (`arxiv.org/html/<id>` + `arxiv.org/pdf/<id>`, a
  transformer-circuits `index.html`, or a blog post); it doubles as the extract's
  reconstitution source.
- Every effectiveness claim is graded and conditioned on baseline, benchmark,
  and regime. A bare "works well" is rejected. `field-map.md` owns the grade
  vocabulary and its definitions; do not restate the list here, since a second
  copy is what let this one fall two grades behind.
- A fresh, decision-relevant claim remains in `frontier.md` with its exact
  claim, regime, independent-check status, and revisit condition until its
  evidence changes what `survey.md` should teach.
- Discovery narratives distinguish documented history, retrospective,
  rational reconstruction, and conjecture; a finished-method decomposition
  is not presented as the path by which its pieces were noticed and combined.
- A frontier void is not a capstone candidate until a falsification search
  (aimed at *finding* prior work, not confirming absence) is recorded.

## Known edge cases

- An active field's survey decays; recency is load-bearing. Surveys carry a
  coverage-cutoff date and search scope — but no per-claim "last updated"
  dates, which create false confidence.
- Ungrounded frontier passes are allowed in conversation for brainstorming,
  but every candidate is labeled speculative and none is persisted: model
  recall and light search cannot rule out that a "void" is already filled.
