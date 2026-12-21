# Interspeech Submission Guide

> Operational venue guide for Interspeech submissions, grounded in the 2027
> CFP and visual inspection of published Interspeech 2020 and 2025 PDFs.

Topic: `venues/interspeech`
Governs: drafting, formatting, and checking a submission to Interspeech
Verified: 2026-12-21 (2027 cycle; São Paulo)

## 1. Tracks, page limits, and exempt/mandatory sections

- **Tracks (2027 cycle):**
  - **Regular:** **4 pages** of content (text, figures, tables, footnotes) + up
    to **2 pages** strictly for **References & Acknowledgements** (6 pages max).
  - **Long:** **8 pages** of content + up to **2 pages** strictly for
    **References & Acknowledgements** (10 pages max).
- **Strict page-boundary rule (top desk-reject trap):** Zero figures, tables,
  or body text may spill onto page 5 (Regular) or page 9 (Long). Use
  `\clearpage` before `\bibliography` only after verifying all `figure*` /
  `table*` floats land on pages 1–4 (or 1–8).
- **Appendices:** Not permitted in the review PDF (no unlimited appendix pages
  unlike ICML/ACL/NeurIPS). Place corpus/license inventories or extended tables
  in the arXiv/HTML companion or a compact main-body table.
- **Double-blind & mandatory elements:** Anonymous author/affiliation block,
  omit Acknowledgements in review PDF, include `Index Terms` (`\keywords{...}`),
  and comply with the Interspeech AI-use disclosure rule if applicable.

## 2. Template, typography, and build compliance

- **Official class:** `Interspeech.cls` (`Interspeech27.cls` for 2027) +
  `IEEEtran.bst`, pinned with `VENDORED.md` (never tamper with margins, font
  size, or line spacing).
- **Layout:** 2-column, **A4** (`595.28 × 841.89 pt`), `pdflatex` + `bibtex`.
- **Checks before submission:** `pdfinfo main.pdf` confirms A4 and exact page
  count (`<= 6` Regular / `<= 10` Long); visual inspection confirms zero
  non-reference floats on pages 5–6; `grep -E 'Overfull|Undefined|Error' build.log`
  is clean.

## 3. Published exemplar audit (visually inspected PDFs)

- **Prakash et al. (Interspeech 2025),** *Better Pseudo-labeling with
  Multi-ASR Fusion and Error Correction by SpeechLLM* (`arXiv:2506.11089`,
  5 pages = 4 content + 1 refs):
  - *Preamble:* ~0.9 pages of crisp narrative Introduction (no separate
    literature-survey bloat; walks directly from problem → pseudo-labeling →
    ROVER → LLM error correction → SpeechLLMs → *"In this work..."*).
  - *Floats & visuals:* Full-width horizontal **pipeline/architecture diagram**
    at top of page 2; inline monospace **prompt + input/output specimen** on
    page 3; compact **Dataset / Duration / Domain summary table**; 2 compact
    result tables on page 4.
- **Park et al. (Interspeech 2020),** *Improved Noisy Student Training for
  Automatic Speech Recognition* (`arXiv:2005.09629`, 5 pages = 4 content + 1
  refs):
  - *Preamble:* ~0.8 pages Introduction + concise 2-paragraph `1.1 Related
    Work` citing the classical ASR self-training lineage (Lamel et al. 2002,
    Kahn et al. 2020), entering `2. Method` at the top of page 2.
  - *Style:* Formalizes the method cleanly with compact equations and clear
    named experimental subsections rather than a wall of unmotivated tables.
- **Terminology norms:** Report **normalized WER** (and **CER** for
  non-space-delimited languages or character-level analysis); avoid internal
  lab metric acronyms in headlines or abstracts. Keep abstracts focused on
  problem, method, headline numbers, and scope—leave bootstrap resample counts
  and mechanical test details in the body/captions.

## 4. Length-specific structural norms

- **Regular (4+2):** Keep open questions, unexamined follow-ups, and
  limitations **inline** inside the final Discussion/Conclusion section rather
  than spending a standalone Future Work section. Use 1 horizontal pipeline
  figure, 1 worked prompt/example specimen (for LLM/prompt methods), 1 result
  plot, and 2–3 compact tables.
- **Long (8+2):** Include a dedicated **Open Questions / Future Work** section
  plus a compact corpus/source/license table in the main body.
