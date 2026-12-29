---
slug: raster-shrink-p0-p1-review-findings
noticed: 2026-12-29
where: figure_shrink/raster_shrink.py
---

# `figure_shrink/raster_shrink.py` & integration P0/P1 review findings

- **Date:** 2026-12-29
- **Contributing-model:** 4-neon
- **Source:** Read-only `review-due:` creation review (`figure_shrink/raster_shrink.py`, `tests/test_raster_shrink.py`, and integration in `scripts/pdf-figures-svg`, `scripts/related-work`, `topics/pdf.md`), verified against primary source at `d907fe88`.

## Verified P0 defects

1. Fixed 2026-12-29: the full-page WebP render.
2. **Compaction silently does nothing without Pillow.** `scripts/related-work`
   now declares it. Still open: `topics/pdf.md` documents
   `python3 -m figure_shrink.raster_shrink`, which fails outside `~/agents` and
   prints `compacted 0` without Pillow. Make `raster_shrink`'s `__main__` fail
   loudly, document a runnable `uv` command, and test `scripts/related-work`
   with a real PNG.

## Verified P1 defects

3. **In-place overwrite in `shrink_raster_file()` (`figure_shrink/raster_shrink.py:139-144`):**
   When `new_suffix == path.suffix.lower()` and `shrunk != raw` (e.g. resized `.png` fallback or re-encoded `.webp`), `target = path.with_suffix(new_suffix)` silently overwrites the original fallback crop in place while callers checking `target.name != source.name` under-report it. Also `scripts/pdf-figures-svg:332` labels non-WebP fallback outputs under JSON key `"webp"`.
4. **PNG round-trip drops smaller rasters in `_render_pdf_webp()` (`scripts/pdf-figures-svg:336-344`):**
   When 300-dpi PNG beats WebP (e.g. 18 KB PNG vs 22 KB WebP vs 250 KB SVG), `shrink_raster_bytes` returns `".png"`, `_render_pdf_webp` returns `None`, and the 250 KB SVG is kept. Encode directly from `pix.samples` instead of PNG round-tripping.
5. **`compact_markdown_rasters()` safety and parsing bugs (`figure_shrink/raster_shrink.py:36-38, 160-183`):**
   Missing directory containment on `(markdown.parent / rel).resolve()` (allows `../../` writes outside the markdown tree), unscoped `updated.replace(f"]({old})", ...)` (mutates regular links and code snippets), case-sensitive/narrow `_MD_RASTER_LINK` regex, redundant re-encoding of unshrinkable repeated links, and zero unit tests for `compact_markdown_rasters` / `__main__`.
6. **`shrink_raster_bytes()` mode/error handling (`figure_shrink/raster_shrink.py:50-63, 93-113`):**
   `PA` / `tRNS` alpha loss and `I;16`/`I`/`F` clipping to white on `.convert("RGB")`; `except OSError:` misses `DecompressionBombError`, `SyntaxError`, and `ValueError`; comment on line 104 contradicts line 102 returning `webp_bytes` without comparing against resized `png_bytes`.
7. **Dead `RASTER_MAX_PIXELS` default & docstring drift (`figure_shrink/__init__.py:12, 23-24`, `figure_shrink/raster_shrink.py:4-7`):**
   Docstrings say `~2 MP` / `3200 px` while code sets `2048 * 2048` / `2048` (making the pixel-area cap mathematically redundant whenever `max_pixels == max_edge ** 2`).

## Minor follow-ups & periodic-review note

- `tests/test_raster_shrink.py:34-42` uses pure-Python `rng.randrange(256)` over ~33M bytes instead of `rng.randbytes(...)`; `pdf-figures-svg` re-processes `.webp` links on reruns and does not explicitly close `pymupdf.Document`.
