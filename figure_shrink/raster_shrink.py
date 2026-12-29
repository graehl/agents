"""figure_shrink.raster_shrink — bound raster figure dimensions and re-encode to WebP.

Paper extracts often carry multi-megapixel uncompressed PNGs or 12,000 px wide
strips that frontier vision models downsample anyway. Resizing to an area cap
(`RASTER_MAX_PIXELS`, ~2 MP) plus a generous long-edge safety cap
(`RASTER_MAX_EDGE`, 3200 px for wide/tall multi-panel strips) and re-encoding
as WebP preserves text and plot readability while cutting byte size 3-10x.

Never bloats: if an image is already within bounds and WebP is not strictly
smaller than the original bytes, the original payload and suffix are kept.
Animated images (e.g. multi-frame GIF/WebP) are left untouched.
"""

from __future__ import annotations

import io
import math
import re
from pathlib import Path

from figure_shrink import (
    RASTER_MAX_EDGE,
    RASTER_MAX_PIXELS,
    RASTER_WEBP_QUALITY,
)

__all__ = [
    "RASTER_MAX_EDGE",
    "RASTER_MAX_PIXELS",
    "RASTER_WEBP_QUALITY",
    "compact_markdown_rasters",
    "shrink_raster_bytes",
    "shrink_raster_file",
]

_MD_RASTER_LINK = re.compile(
    r"(!\[[^\]]*\]\()(?P<path>[^)\s]+?\.(?:png|jpe?g|bmp|tiff))(\))"
)


def _load_pil():
    try:
        from PIL import Image, ImageOps
    except ImportError:
        return None, None
    return Image, ImageOps


def _target_size(
    width: int, height: int, *, max_pixels: int, max_edge: int
) -> tuple[int, int]:
    if width <= 0 or height <= 0:
        return width, height
    area = width * height
    long_edge = max(width, height)
    if area <= max_pixels and long_edge <= max_edge:
        return width, height
    scale = min(
        math.sqrt(max_pixels / area) if area > max_pixels else 1.0,
        max_edge / long_edge if long_edge > max_edge else 1.0,
    )
    return max(1, round(width * scale)), max(1, round(height * scale))


def shrink_raster_bytes(
    content: bytes,
    suffix: str,
    *,
    max_pixels: int = RASTER_MAX_PIXELS,
    max_edge: int = RASTER_MAX_EDGE,
    quality: int = RASTER_WEBP_QUALITY,
) -> tuple[bytes, str]:
    """Return `(bytes, suffix)` compacted for survey retention, or original."""
    Image, ImageOps = _load_pil()
    if Image is None:
        return content, suffix
    try:
        with Image.open(io.BytesIO(content)) as opened:
            if (
                getattr(opened, "is_animated", False)
                and getattr(opened, "n_frames", 1) > 1
            ):
                return content, suffix
            image = ImageOps.exif_transpose(opened)
            width, height = image.size
            new_w, new_h = _target_size(
                width, height, max_pixels=max_pixels, max_edge=max_edge
            )
            resized = (new_w, new_h) != (width, height)
            if resized:
                image = image.resize((new_w, new_h), Image.Resampling.LANCZOS)
            if image.mode in ("RGBA", "LA") or (
                image.mode == "P" and "transparency" in image.info
            ):
                if image.mode != "RGBA":
                    image = image.convert("RGBA")
            elif image.mode != "RGB":
                image = image.convert("RGB")
            buf = io.BytesIO()
            image.save(buf, format="WEBP", quality=quality, method=4)
            webp_bytes = buf.getvalue()
            if len(webp_bytes) < len(content):
                return webp_bytes, ".webp"
            if resized:
                # Resized diagram/flat-color PNG can beat lossy WebP; keep
                # whichever smaller form is strictly smaller than original.
                png_buf = io.BytesIO()
                image.save(png_buf, format="PNG", optimize=True)
                png_bytes = png_buf.getvalue()
                if len(png_bytes) < len(content):
                    return png_bytes, ".png"
    except OSError:
        return content, suffix

    return content, suffix


def shrink_raster_file(
    path: Path,
    *,
    dry_run: bool = False,
    max_pixels: int = RASTER_MAX_PIXELS,
    max_edge: int = RASTER_MAX_EDGE,
    quality: int = RASTER_WEBP_QUALITY,
) -> tuple[Path, int, int]:
    """Compact a raster file beside itself as `.webp` when smaller.

    Returns `(resulting_path, original_bytes, new_bytes)`. The original file is
    left on disk when `.webp` is written so marker's fallback crop stays intact.
    """
    raw = path.read_bytes()
    shrunk, new_suffix = shrink_raster_bytes(
        raw,
        path.suffix.lower(),
        max_pixels=max_pixels,
        max_edge=max_edge,
        quality=quality,
    )
    if new_suffix == path.suffix.lower() and shrunk == raw:
        return path, len(raw), len(raw)
    target = path.with_suffix(new_suffix)
    if target != path and target.exists() and target.read_bytes() != shrunk:
        # Another image has that name, such as the WebP made from `a.jpg`
        # when this is `a.png`.
        target = path.with_name(path.name + new_suffix)
    if not dry_run:
        target.write_bytes(shrunk)
    return target, len(raw), len(shrunk)


def compact_markdown_rasters(
    markdown: Path,
    *,
    dry_run: bool = False,
    max_pixels: int = RASTER_MAX_PIXELS,
    max_edge: int = RASTER_MAX_EDGE,
    quality: int = RASTER_WEBP_QUALITY,
) -> int:
    """Compact local raster images linked from `markdown` to WebP when smaller.

    Rewrites the Markdown links in place (leaving the original crops on disk as
    untracked fallbacks). Returns the number of links compacted.
    """
    text = markdown.read_text(encoding="utf-8")
    rewrites: dict[str, str] = {}
    for match in _MD_RASTER_LINK.finditer(text):
        rel = match.group("path")
        if rel in rewrites or "://" in rel:
            continue
        source = (markdown.parent / rel).resolve()
        if not source.is_file():
            continue
        target, _orig, _new = shrink_raster_file(
            source,
            dry_run=dry_run,
            max_pixels=max_pixels,
            max_edge=max_edge,
            quality=quality,
        )
        if target.name != source.name:
            new_rel = str(Path(rel).with_name(target.name))
            rewrites[rel] = new_rel
    if rewrites and not dry_run:
        updated = text
        for old, new in rewrites.items():
            updated = updated.replace(f"]({old})", f"]({new})")
        markdown.write_text(updated, encoding="utf-8")
    return len(rewrites)


if __name__ == "__main__":
    import sys

    for arg in sys.argv[1:]:
        md = Path(arg)
        count = compact_markdown_rasters(md)
        print(f"{md}: compacted {count} linked raster(s)")
