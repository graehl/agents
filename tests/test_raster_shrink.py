#!/usr/bin/env python3
"""Tests for figure_shrink.raster_shrink — bounded WebP raster compaction."""

from __future__ import annotations

import io
import random
import sys
import tempfile
import traceback
from pathlib import Path

from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from figure_shrink import (
    ASSET_CEILING_BYTES,
    BUDGET_BYTES,
    RASTER_MAX_EDGE,
    RASTER_MAX_PIXELS,
    VECTOR_PREFER_BYTES,
)
from figure_shrink.raster_shrink import (
    shrink_raster_bytes,
    shrink_raster_file,
)


def _assert(cond: bool, msg: str = "assertion failed") -> None:
    if not cond:
        raise AssertionError(msg)


def _noisy_png(width: int, height: int, mode: str = "RGB") -> bytes:
    """Deterministic photo-like RGB/RGBA PNG (high entropy, realistic figure)."""
    rng = random.Random(42)
    channels = 4 if mode == "RGBA" else 3
    raw = bytes(rng.randrange(256) for _ in range(width * height * channels))
    img = Image.frombytes(mode, (width, height), raw)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_budget_constants_ordered() -> None:
    _assert(0 < VECTOR_PREFER_BYTES < BUDGET_BYTES < ASSET_CEILING_BYTES)
    _assert(RASTER_MAX_EDGE == 2048)
    _assert(RASTER_MAX_PIXELS == 2048 * 2048)


def test_tiny_png_is_not_bloated() -> None:
    buf = io.BytesIO()
    Image.new("RGB", (1, 1), (128, 128, 128)).save(buf, format="PNG")
    raw = buf.getvalue()
    out, suffix = shrink_raster_bytes(raw, ".png")
    _assert(len(out) <= len(raw), (len(out), len(raw)))
    if out == raw:
        _assert(suffix == ".png", suffix)


def test_flat_large_png_never_bloats() -> None:
    buf = io.BytesIO()
    Image.new("RGB", (2400, 1800), (240, 240, 240)).save(buf, format="PNG")
    raw = buf.getvalue()
    out, _suffix = shrink_raster_bytes(raw, ".png")
    _assert(len(out) <= len(raw), (len(out), len(raw)))


def test_large_png_downscales_to_2k_ceiling_and_webp() -> None:
    raw = _noisy_png(2600, 1950)
    out, suffix = shrink_raster_bytes(raw, ".png")
    _assert(suffix == ".webp", suffix)
    _assert(len(out) < len(raw) / 3, (len(out), len(raw)))
    with Image.open(io.BytesIO(out)) as im:
        w, h = im.size
        _assert(max(w, h) <= RASTER_MAX_EDGE, (w, h))
        _assert(w * h <= RASTER_MAX_PIXELS, (w, h))
        _assert(abs(w / h - 2600 / 1950) < 0.02, (w, h))


def test_panoramic_strip_respects_2k_edge_cap() -> None:
    raw = _noisy_png(4096, 512)
    out, suffix = shrink_raster_bytes(raw, ".png")
    _assert(suffix == ".webp", suffix)
    with Image.open(io.BytesIO(out)) as im:
        w, h = im.size
        _assert(w == 2048 and h == 256, (w, h))


def test_animated_gif_is_left_untouched() -> None:
    f1 = Image.new("RGB", (64, 64), (255, 0, 0))
    f2 = Image.new("RGB", (64, 64), (0, 0, 255))
    buf = io.BytesIO()
    f1.save(buf, format="GIF", save_all=True, append_images=[f2], duration=100, loop=0)
    raw = buf.getvalue()
    out, suffix = shrink_raster_bytes(raw, ".gif")
    _assert(out == raw and suffix == ".gif", (len(out), suffix))


def test_shrink_raster_file_writes_sibling_webp_and_respects_dry_run() -> None:
    raw = _noisy_png(2400, 1200, mode="RGBA")
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "fig.png"
        src.write_bytes(raw)
        dry_target, orig, new = shrink_raster_file(src, dry_run=True)
        _assert(dry_target == src.with_suffix(".webp"), dry_target)
        _assert(orig == len(raw) and new < orig, (orig, new))
        _assert(not dry_target.exists(), "dry_run wrote file")

        target, orig2, new2 = shrink_raster_file(src, dry_run=False)
        _assert(target == src.with_suffix(".webp") and target.exists())
        _assert(src.exists(), "original fallback was deleted")
        _assert(target.stat().st_size == new2 < orig2)


def test_images_differing_only_in_extension_keep_separate_webps() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "a.png").write_bytes(_noisy_png(2400, 1200))
        (root / "a.jpg").write_bytes(_noisy_png(1200, 2400))
        first, _, _ = shrink_raster_file(root / "a.png")
        content = first.read_bytes()
        second, _, _ = shrink_raster_file(root / "a.jpg")
        _assert(first != second, second)
        _assert(first.read_bytes() == content, "first WebP was overwritten")
        # A rerun finds its own output again.
        again, _, _ = shrink_raster_file(root / "a.png")
        _assert(again == first, again)


def main() -> int:
    tests = [
        fn
        for name, fn in sorted(globals().items())
        if name.startswith("test_") and callable(fn)
    ]
    failed = 0
    for fn in tests:
        try:
            fn()
            print(".", end="", flush=True)
        except Exception:
            failed += 1
            print(f"\nFAIL {fn.__name__}:")
            traceback.print_exc()
    print(f"\n{len(tests) - failed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
