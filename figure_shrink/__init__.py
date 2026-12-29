"""figure_shrink — byte and pixel limits for survey extract figures.

This package's top level is dependency-free so `scripts/related-work`, which
runs on a bare Python, can enforce the same limits it states. Vector window
fitting (`figure_shrink.raster_windows`) needs PyMuPDF and NumPy; raster
compaction (`figure_shrink.raster_shrink`) uses Pillow when available.
Contract: topics/research-survey.md (extract figures).
"""

# A vector figure at or under VECTOR_PREFER_BYTES keeps its pure vector form
# without comparing against raster. Above that (up to BUDGET_BYTES), the
# smaller effective form wins between SVG and a <=2 MP WebP render.
VECTOR_PREFER_BYTES = 150_000
# A vector figure over BUDGET_BYTES is fitted by rounding paths and rasterizing
# its densest regions (tightened from 10 MB to 500 KB, 2026-12-29).
BUDGET_BYTES = 500_000
# No committed extract asset may exceed this. Stays above every existing
# committed survey asset while preventing multi-tens-of-MB bloat.
ASSET_CEILING_BYTES = 10_000_000

# Raster retention targets tuned for frontier vision models (~2k x 2k px
# practical inspection ceiling).
RASTER_MAX_PIXELS = 2048 * 2048
RASTER_MAX_EDGE = 2048
RASTER_WEBP_QUALITY = 85
