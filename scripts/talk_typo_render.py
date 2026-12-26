#!/usr/bin/env python3
"""Render a talk with an optional typography config and capture competition shots.

Builds `<out>/talk.html` and photographs:
  - `<out>/slide-1920x1080.png`       (full 1920x1080 presentation slide, all-lit state)
  - `<out>/slides-notes-1440x900.png` (1440x900 Slides + notes view showing slide + notes)
Verifies 0 external network requests, 0 page errors, and 0 slide/figure overflows.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

DEFAULT_SOURCE = _REPO_ROOT / "talk_build/typography_bench/talk.md"

OUTSIDE_JS = """() => {
  const host = document.querySelector('#ui-slides section.present:not(.stack) .slide');
  const beat = host.shadowRoot;
  const out = [];
  const seen = (e) => (e.getAttribute('aria-label') || e.textContent).trim().replace(/\\s+/g, ' ').slice(0, 60);
  const over = (r, b) => Math.max(b.left - r.left, b.top - r.top, r.right - b.right, r.bottom - b.bottom);
  const slide = host.getBoundingClientRect();
  for (const e of beat.querySelectorAll('h1, p, ul, ol, pre, table, svg, img, math, .tbd')) {
    const by = over(e.getBoundingClientRect(), slide);
    if (by > 2) out.push({text: seen(e), leaves: 'slide', by: Math.round(by)});
  }
  for (const e of beat.querySelectorAll('svg text')) {
    if (!e.getClientRects().length) continue;
    const by = over(e.getBoundingClientRect(), e.ownerSVGElement.getBoundingClientRect());
    if (by > 1) out.push({text: seen(e), leaves: 'figure', by: Math.round(by)});
  }
  return {outside: out, scale: Number(host.dataset.scale)};
}"""


def _ensure_playwright() -> None:
    try:
        import playwright  # noqa: F401
    except ImportError:
        if os.environ.get("TALK_TYPO_UV_REEXEC") == "1":
            raise
        env = dict(os.environ, TALK_TYPO_UV_REEXEC="1")
        cmd = [
            "uv",
            "run",
            "-q",
            "--with",
            "playwright==1.58.0",
            "--with",
            "pyyaml",
            "python",
            str(Path(__file__).resolve()),
            *sys.argv[1:],
        ]
        raise SystemExit(subprocess.call(cmd, env=env))


async def _capture(
    html_path: Path, out_dir: Path, beat_id: str, total_clicks: int
) -> dict:
    from playwright.async_api import async_playwright

    from talk_build.shots import installed_browser

    result: dict = {
        "html": str(html_path),
        "slide_png": str(out_dir / "slide-1920x1080.png"),
        "slides_notes_png": str(out_dir / "slides-notes-1440x900.png"),
        "errors": [],
        "requests": [],
        "outside": [],
        "scale": 1.0,
    }

    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=installed_browser())

        def attach(page) -> None:
            page.on("pageerror", lambda e: result["errors"].append(str(e)[:300]))
            page.on(
                "console",
                lambda m: (
                    result["errors"].append(m.text[:300]) if m.type == "error" else None
                ),
            )
            page.on(
                "request",
                lambda req: (
                    result["requests"].append(req.url)
                    if req.url.startswith("http")
                    else None
                ),
            )

        # 1. Full 1920x1080 slide at final all-lit click
        ctx1 = await browser.new_context(
            offline=True,
            viewport={"width": 1920, "height": 1080},
            reduced_motion="reduce",
        )
        p1 = await ctx1.new_page()
        attach(p1)
        await p1.goto(f"{html_path.resolve().as_uri()}?view=slides&bare")
        await p1.evaluate("talk.ready")
        await p1.evaluate("([b, c]) => talk.go(b, c)", [beat_id, total_clicks])
        await p1.evaluate("document.fonts.ready")
        await p1.wait_for_timeout(120)
        found = await p1.evaluate(OUTSIDE_JS)
        result["outside"] = found["outside"]
        result["scale"] = found["scale"]
        await p1.screenshot(path=result["slide_png"])
        await ctx1.close()

        # 2. 1440x900 Slides + notes view at middle click so said/now/later notes show
        mid_click = min(2, total_clicks) if total_clicks >= 2 else total_clicks
        ctx2 = await browser.new_context(
            offline=True,
            viewport={"width": 1440, "height": 900},
            reduced_motion="reduce",
        )
        p2 = await ctx2.new_page()
        attach(p2)
        await p2.goto(f"{html_path.resolve().as_uri()}?view=slides")
        await p2.evaluate("talk.ready")
        await p2.evaluate("([b, c]) => talk.go(b, c)", [beat_id, mid_click])
        await p2.evaluate("document.fonts.ready")
        await p2.wait_for_timeout(120)
        await p2.screenshot(path=result["slides_notes_png"])
        await ctx2.close()

        await browser.close()

    return result


def main(argv: list[str] | None = None) -> int:
    _ensure_playwright()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--style",
        "--typography",
        dest="typography",
        default=None,
        help="Optional built-in style preset name or JSON/YAML style file (defaults to folio-lf).",
    )
    ap.add_argument(
        "--out",
        type=Path,
        required=True,
        help="Output directory for talk.html, PNG captures, and report.json.",
    )
    ap.add_argument(
        "--source",
        type=Path,
        default=DEFAULT_SOURCE,
        help=f"Source talk.md (default: {DEFAULT_SOURCE}).",
    )
    ap.add_argument(
        "--beat",
        default=None,
        help="Beat id to capture (defaults to first main beat).",
    )
    args = ap.parse_args(argv)

    from talk_build import check, deck, render, typography

    src = args.source.expanduser().resolve()
    if src.is_dir():
        src = src / "talk.md"
    if not src.is_file():
        print(f"error: source not found: {src}", file=sys.stderr)
        return 4

    try:
        talk = deck.load(src)
        typo = typography.load(args.typography) if args.typography else None
    except (deck.DeckError, typography.TypographyError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 3

    problems = check.problems(talk)
    errs = [p for p in problems if p["level"] == "error"]
    if errs:
        print(f"error: talk check failed: {errs}", file=sys.stderr)
        return 3

    target_beat = None
    if args.beat:
        target_beat = next((b for b in talk.beats if b.id == args.beat), None)
    else:
        target_beat = next((b for b in talk.beats if not b.down), talk.beats[0])
    if target_beat is None:
        print(f"error: beat {args.beat!r} not found", file=sys.stderr)
        return 4

    out_dir = args.out.expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    html_path = out_dir / "talk.html"
    html_path.write_text(render.page(talk, typo=typo))

    report = asyncio.run(
        _capture(html_path, out_dir, target_beat.id, len(target_beat.notes))
    )
    active_typo = typo or talk.typography or typography.default()
    report["typography"] = active_typo.name or typography.DEFAULT_STYLE
    (out_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))

    from talk_build.shots import SMALLEST

    bad = bool(
        report["errors"]
        or report["requests"]
        or report["outside"]
        or (report["scale"] or 1) < SMALLEST
    )
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
