# Paper venues, schedules, and build compliance

> Recurring submission calendars, formatting and page limits, easy desk-reject
> traps, and reproducible multi-build recipes for ML, NLP, speech, and security
> venues.

Topic: `paper-venues`
Governs: choosing a target conference/journal, configuring a venue build, or checking submission compliance

Verify the current cycle's official Call for Papers and style package before
upload; dates and rules below were verified **2026-12-03** for the 2027 cycle.
Per-venue exemplar audits and detailed submission guides live under
`topics/venues/<venue>.md` (created/refreshed via
[`paper-venue-guide`](paper-venue-guide.md); e.g.,
[`venues/interspeech.md`](venues/interspeech.md)).
Mechanical PDF checks and `qmd-venue-pdf` adapter mechanics live in
[`document-writing-printable`](document-writing-printable.md).

## Cross-venue desk-reject rules

- **No concurrent dual submission.** ICML, ACL/ARR, COLM, NeurIPS, Interspeech,
  USENIX Security, ACM CCS, and IEEE SaTML all prohibit submitting the same
  paper simultaneously to two archival venues (instant desk reject + potential
  sanctions). Submitting *distinct* papers to different venues, or submitting
  sequentially after a rejection, is allowed.
- **No style-file tampering.** Never shrink margins, font size, `\linespread`,
  or `\baselineskip`, or edit the official `.sty`/`.cls` to fit a page limit.
  Pin unmodified official style files alongside a `VENDORED.md` recording URL,
  revision/date, and SHA-256.
- **Fonts are checked by name, not width.** `venue-pdf-check`
  (`~/agents/scripts/venue-pdf-check`) verifies all fonts are embedded. Its
  only profile is `--profile acl`, which adds paper size and accepted body
  font names. For every other venue, check paper size and body font by hand
  against the current call. Never substitute a metric clone (e.g., Liberation
  Serif for Times — ARR desk-rejected a paper for this in 2026-10).
- **Double-blind hygiene.** Strip author names, affiliations, ORCIDs,
  acknowledgements, self-identifying repo URLs, and PDF metadata (`pdfauthor`)
  in review builds; cite own prior work in third person.
- **No fabricated citations.** Verify every cited entry before submission per
  [`paper-writing`](paper-writing.md#gate-submission-on-retrieved-citations)
  (ACL/ARR and ICML enforce zero-tolerance desk rejection on hallucinated refs).
- **Readable figures and tables.** Avoid shrinking figure/table text below
  legible print size (~7–8 pt minimum); ACL explicitly desk-rejects unreadable
  zoom-required figures/tables.

## Venue calendar and compliance reference

### ICML (International Conference on Machine Learning)

- **Recurring cadence:** Yearly; abstract mid-January, full paper late January;
  final decisions early May.
- **2027 verified dates (AoE):** Abstract **2027-01-14**, Paper **2027-01-22**,
  Stage-1 screen rejection **2027-02-23** (in time to revise for COLM), Final
  notification **2027-05-03** (in time for NeurIPS).
- **Template & layout:** Official `icml2027.zip`
  (`https://media.icml.cc/Conferences/ICML2027/styles/icml2027.zip`) with
  `icml2027.sty` + `icml2027.bst`. **2-column, US Letter** (`612 × 792 pt`,
  `6.75" × 9.0"` text block), `pdflatex` with `\RequirePackage{times}`
  (`NimbusRomNo9L` / Times).
  - Review: `\usepackage{icml2027}` (hides authors automatically).
  - Preprint: `\usepackage[preprint]{icml2027}`.
  - Camera-ready: `\usepackage[accepted]{icml2027}`.
- **Page limit:** **8 pages** main body (camera-ready: **9 pages**); unlimited
  references and appendices in the same PDF (`\newpage \appendix \onecolumn`).
- **Mandatory excluded sections (unnumbered, after main body, before refs):**
  - `\section*{AI Disclosure Statement}` (≤ 1 page, required; the
    [generative-AI policy](https://icml.cc/Conferences/2027/UseOfGenerativeAIByAuthors)
    allows it before or after the references). It covers the authors' own
    use of generative AI and does not replace methods reporting: when a
    model is part of the methodology (generating or annotating data,
    evaluating outputs, producing synthetic data, acting as a pipeline
    component), describe that use in the main paper in enough detail to
    understand and reproduce it.
  - `\section*{Impact Statement}` (required).
  - `\section*{Acknowledgements}`: **must be omitted** in blind review;
    camera-ready only.
- **Easy desk-reject traps:** Overflowing onto page 9; leaving `[accepted]` or
  Acknowledgements in review PDF; omitting the AI Disclosure or Impact
  Statement; leaving a model-in-the-methodology description only in the
  disclosure statement;
  modifying `icml2027.sty` spacing; non-single-paragraph abstract (>4–6
  sentences triggers camera-ready correction).

### ACL / EMNLP / NAACL via ARR (ACL Rolling Review)

- **Recurring cadence:** Bi-monthly ARR cycles (10-week review); January ARR
  feeds ACL, May/June feeds EMNLP.
- **2027 verified dates (AoE):** **ARR Jan 2027 (final cycle for ACL 2027):**
  Paper **2027-01-04**.
- **Template & layout:** Official `acl-style-files`
  (`https://github.com/acl-org/acl-style-files`, `acl.sty` + `acl_natbib.bst`).
  **2-column, A4** (`595.28 × 841.89 pt`), `\usepackage[review]{acl}` for
  submission, `[preprint]` for arXiv, default for camera-ready.
  - Under `xelatex`, explicitly load `TeXGyreTermesX` (main) and
    `Inconsolatazi4` (mono) from TeX Live — **never** Liberation Serif.
- **Page limit:** **8 pages** (long) or **4 pages** (short); +1 page
  camera-ready. Unlimited references and appendices.
- **Mandatory excluded sections (after conclusion, before refs):**
  - **Limitations** (mandatory; excluded from page limit).
  - **Ethical Considerations** (optional/encouraged; excluded).
- **Easy desk-reject traps:** Wrong paper size (US Letter instead of A4);
  unaccepted body font name (always run
  `~/agents/scripts/venue-pdf-check --profile acl --review --text <pdf>`, which
  runs `aclpubcheck`); "appendix abuse" (hiding core results/methods in
  appendices); tiny unreadable figure/table fonts; incomplete co-author
  OpenReview profiles (ORCID/affiliations).

### COLM (Conference on Language Modeling)

- **Recurring cadence:** Yearly; submission typically late March.
- **2027 dates:** Not yet finalized (tentatively **~late March 2027** based on
  2026).
- **Template & layout:** Official `COLM-org/Template`
  (`colm<YYYY>_conference.sty` + `.bst`), **1-column** (`5.5"` width,
  ICLR-like), double-blind.
- **Page limit:** **9 pages** main body; unlimited references and appendices;
  optional Ethics / Reproducibility statements (≤ 1 page each, excluded).
- **Easy desk-reject traps:** Loading conflicting `geometry` packages or
  altering template margins; exceeding 9 pages.

### NeurIPS (Conference on Neural Information Processing Systems)

- **Recurring cadence:** Yearly; abstract early–mid May, paper mid-May;
  decisions September.
- **2027 dates:** Not yet finalized (historically **mid-May 2027**).
- **Template & layout:** Official `neurips_<YYYY>.sty`, **1-column**, US
  Letter, double-blind.
- **Page limit:** **9 pages** main body; unlimited references, appendices, and
  mandatory **NeurIPS Paper Checklist** (appended at end, excluded).
- **Easy desk-reject traps:** Omitting or failing to fill out the Paper
  Checklist; exceeding 9 pages; tampering with template spacing.

### Interspeech

- **Recurring cadence:** Yearly; paper submission mid-February, update 1 week
  later.
- **2027 verified dates (AoE):** Paper **2027-02-09**, update **2027-02-16**
  (São Paulo).
- **Template & layout:** Official `Interspeech27.cls` (LaTeX only; Word
  obsolete), **2-column**, double-blind.
- **Page limit:** **Regular:** 4 pages content + up to **2 pages** references &
  acknowledgements (6 total). **Long:** 8 pages content + up to 2 pages refs &
  acknowledgements (10 total).
- **Easy desk-reject traps:** Putting non-reference/non-acknowledgement content
  on pages 5–6 (regular) or 9–10 (long); using non-official class files.

### Security / Trustworthy ML Venues (USENIX Security, ACM CCS, IEEE SaTML)

- **USENIX Security:** Two cycles/year (Aug + Jan). **2027 Cycle 2:** Reg
  **2027-01-19**, Paper **2027-01-26**. Official `usenix.sty`, **2-column, US
  Letter** (`7" × 9"`, 10pt Times). **13 pages** main body (camera-ready: 20
  total); **mandatory Open Science appendix** (~1p, excluded).
- **ACM CCS:** Two cycles/year (mid-Jan + mid-Apr). **2027 tentative:** C1
  ~**2027-01-11 / 01-15**, C2 ~**2027-04-12 / 04-19**. Official ACM `sigconf`
  (`acmart`), **2-column**, **12 pages** main body (confirm final CFP).
- **IEEE SaTML:** Yearly, late September (**2027 closed 2026-09-29**; next
  expected ~late Sep 2027 for 2028). **12 pages** main body; unlimited refs &
  appendices (Open Science, Ethics, LLM usage excluded).

### TMLR (Transactions on Machine Learning Research)

- **Recurring cadence:** **Rolling** (submit anytime, OpenReview).
- **Template & layout:** Official `tmlr.sty`, **1-column**, double-blind.
- **Page limit:** **No page limit** (ideal for unified/extended archival
  papers combining related conference papers).

## Multi-build setup (canonical full + venue short/long)

Keep one canonical Quarto manuscript (`index.qmd` + `sections/_NN-*.qmd`) and
derive both the full/arXiv version and venue-compliant PDFs without forking
prose:

1. **Full / working / arXiv build:** Standard `quarto render` (HTML + US Letter
   working PDF) and `~/agents/scripts/qmd-arxiv .` for clean arXiv source
   bundles.
2. **Venue review build (`qmd-venue-pdf`):** Place pinned unmodified official
   style files, `VENDORED.md`, `template.tex`, optional `print.lua`, and
   `qmd-venue-pdf.json` under `<paper>/<venue>/` (e.g., `icml2027/` or
   `acl-short/`). Run:
   ```bash
   ~/agents/scripts/qmd-venue-pdf --config <venue>/qmd-venue-pdf.json --text
   # ACL/ARR: font names, A4 and aclpubcheck
   ~/agents/scripts/venue-pdf-check --profile acl --review --text <pdf>
   # any other venue: font embedding only
   ~/agents/scripts/venue-pdf-check --text <pdf>
   ```
   `acl` is the only profile. For other venues, check paper size, body font,
   margins and page limit by hand against the venue section above and the
   current call.
3. **Short-vs-full content switching:** When a paper targets a short venue
   first (e.g., 4-page ACL short) while preserving a full 8–9 page version for
   arXiv / COLM / ICML:
   - Keep full detail in dedicated `sections/_NN-*.qmd` or appendix fragments.
   - The builder takes the main body from the root manuscript's
     `{{< include >}}` directives, minus the config's `back-matter` and
     `appendices`; the config has no main-fragment list. Give the short
     build its own root beside `index.qmd` (e.g., `_short.qmd`) that includes
     only the shared fragments it keeps, and point the config's `root` at it:
     ```markdown
     ---
     title: "Paper title"
     ---

     {{< include sections/_00-abstract.qmd >}}
     {{< include sections/_01-intro.qmd >}}
     {{< include sections/_03-method.qmd >}}
     {{< include sections/_05-results.qmd >}}
     {{< include sections/_90-limitations.qmd >}}
     ```
     The root needs a front-matter `title` unless the config sets one, and
     every fragment named under `abstract`, `back-matter`, or `appendices`
     must appear in it; here the config names `sections/_00-abstract.qmd`
     as `abstract` and `sections/_90-limitations.qmd` under `back-matter`.
   - Alternatively or additionally, use Quarto conditional blocks
     (`::: {.content-visible when-profile="full"}` / `when-profile="short"`)
     with `_quarto.yml` profiles so one fragment serves both builds.
   - Never hand-edit generated `.tex` until an explicit cutover recorded per
     [`document-writing-printable`](document-writing-printable.md#markdown-to-latex-refinement).
