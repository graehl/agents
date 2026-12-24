"""The slide player: reveal.js as Quarto ships it, embedded in the page.

reveal.js (https://revealjs.com, MIT) gives the slides their keys, touch,
overview and the speaker window. Quarto is already needed for its Pandoc, so
this downloads nothing and takes whatever release that Quarto carries.
"""

from __future__ import annotations

import base64
import subprocess
from functools import cache
from pathlib import Path


class RevealError(RuntimeError):
    pass


@cache
def home() -> Path:
    done = subprocess.run(
        ["quarto", "--paths"], capture_output=True, text=True, check=False
    )
    share = done.stdout.strip().splitlines()[-1:] or [""]
    found = Path(share[0]) / "formats/revealjs/reveal"
    if done.returncode or not (found / "dist/reveal.js").is_file():
        raise RevealError(f"Quarto has no reveal.js at {found}")
    return found


def css() -> str:
    return (home() / "dist/reveal.css").read_text()


def scripts() -> str:
    """Encoded, because the speaker window's own HTML would end an inline script."""
    files = (home() / "dist/reveal.js", home() / "plugin/notes/notes.js")
    return "".join(
        '<script src="data:text/javascript;base64,'
        f'{base64.b64encode(path.read_bytes()).decode()}"></script>'
        for path in files
    )
