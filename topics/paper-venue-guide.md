# Creating a Per-Venue Submission Guide

> How to build and maintain a reusable per-venue submission topic
> (`topics/venues/<venue>.md`) whenever a paper targets a conference or journal
> that does not yet have one, grounded in the live CFP and visually inspected
> published PDFs.

Topic: `paper-venue-guide`
Governs: creating or updating a per-venue submission guide (`topics/venues/<venue>.md`) before drafting or submitting a paper to that venue

## When to run this SOP

Before drafting a manuscript for a target venue (or when upgrading an outline
into a venue submission), check `~/agents/topics/venues/<venue>.md`. If no
guide exists for that venue—or its verification date predates the current
submission cycle—create or refresh it using this procedure before writing
section prose or locking floats.

## Required sections of `topics/venues/<venue>.md`

Keep each per-venue guide compact, operational, and verified against primary
sources (never guess dates, limits, or font rules from memory):

1. **Tracks, page limits, and exempt/mandatory sections** (cross-checked
   against the live official CFP and [`paper-venues`](../paper-venues.md)):
   - Official CFP URL and verification date.
   - Every track's page limit (e.g., short/regular vs. long/extended, review
     vs. camera-ready).
   - Exact sections **exempt** from the page limit (references,
     acknowledgements, limitations, ethics/broader impact, AI disclosure,
     appendices) and where they must appear (e.g., strictly on pages 5–6 with
     zero figures/tables spilling over).
   - Every **mandatory** section or checklist and known desk-reject traps.
2. **Template, typography, and build compliance:**
   - Official `.cls`/`.sty`/`.bst` source URL, pinned version/date, and
     `VENDORED.md` expectation.
   - Paper size (A4 vs. US Letter), column layout, required body font names,
     and exact verification command (`~/agents/scripts/venue-pdf-check` or
     manual `pdfinfo` / `pdffonts` check).
3. **Published exemplar audit (2–3 highly regarded recent papers):**
   - Select 2–3 well-regarded papers published in the target venue on closely
     related topics—covering **both** short/regular and long tracks when the
     venue offers both—and visually inspect their rendered PDFs.
   - Record concrete observations (not generic advice):
     - **Preamble & related-work budget:** how much of page 1 is spent framing
       the field vs. entering the method, and whether related work is inline in
       the Introduction or a separate section.
     - **Favored floats & visuals:** what kinds of figures/tables appear
       (horizontal pipeline diagrams, inline prompt/example specimens, compact
       dataset/license tables, Pareto or learning-curve plots) and typical
       table-to-prose balance.
     - **Terminology & metric norms:** what public metrics and naming
       conventions the venue expects (e.g., normalized WER/CER rather than
       internal lab acronyms).
4. **Length-specific structural norms:**
   - How open questions / future work are placed (inline in short-form papers;
     dedicated section in long-form papers; see
     [`paper-writing`](../paper-writing.md#calibrate-to-the-target-venue-and-reader)).
   - Expected placement of corpora/licenses, compute/cost accounting, and
     supplementary artifacts.

## Maintenance

- Pin one canonical guide per venue family under `~/agents/topics/venues/`
  (e.g., `interspeech.md`, `acl.md`, `icml.md`, `neurips.md`).
- When a new cycle's CFP opens, update the verification date, dates, and any
  changed page-limit or mandatory-section rules in both
  `topics/venues/<venue>.md` and the summary entry in `topics/paper-venues.md`.
