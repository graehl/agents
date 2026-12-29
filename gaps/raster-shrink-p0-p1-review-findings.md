# `figure_shrink/raster_shrink.py` & integration P0/P1 review findings

- **Date:** 2026-12-29
- **Contributing-model:** 4-neon
- **Source:** Read-only `review-due:` creation review (`figure_shrink/raster_shrink.py`, `tests/test_raster_shrink.py`, and integration in `scripts/pdf-figures-svg`, `scripts/related-work`, `topics/pdf.md`), verified against primary source at `d907fe88`.

## Verified P0 defects

1. **`_render_pdf_webp()` renders the full PDF page instead of `rect` (`scripts/pdf-figures-svg:336`):**
   `isolated_page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)` omits `clip=rect` after `figure_svg` restores `page.cropbox`, so every dense-vector `raster-smaller` WebP outputs the full page (body prose + page aspect ratio) and fails `aspect_agrees()` on reruns. Fix: pass `clip=rect` and assert output WebP pixel dimensions/aspect ratio in `tests/test_pdf_figures_svg.py:345-355`.
2. **`scripts/related-work` silently no-ops raster compaction when run directly (`scripts/related-work:4`):**
   The PEP-723 header specifies `# dependencies = ["pyyaml>=6"]` without `"pillow"`, so `_load_pil()` hits `ImportError` in the isolated `uv run --script` env and returns untouched bytes. (`verify.toml:29` masks this via `--with pillow`, and `tests/test_related_work.py` only passes 8-byte PNG stubs.) Similarly, `topics/pdf.md:57-59` documents `python3 -m figure_shrink.raster_shrink`, which fails outside `~/agents` and silently prints `compacted 0` when Pillow is absent. Fix: add `"pillow"` to `scripts/related-work:4`, make `raster_shrink.__main__` fail loudly when Pillow is missing, document a runnable `uv` invocation in `topics/pdf.md`, and add a real decodable-PNG test in `tests/test_related_work.py`.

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
- **Periodic review coverage gap:** `.harsh-review` was **not** advanced for the 59-commit backlog (`5c02345ac800..d907fe887250`) because the read-only review subagent sandbox did not mount `/home/graehl/agents/.git`. Run the periodic review from an environment with `git` access to `~/agents` before advancing `.harsh-review`.
