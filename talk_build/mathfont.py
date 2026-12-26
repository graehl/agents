"""The math font the page carries, so a formula looks the same on every machine.

Browsers set MathML in whatever math font is installed, and accents, primes and
tall parentheses go wrong without a good one. STIX Two Math is under the SIL
Open Font License 1.1. It is embedded only in a talk that has a formula.
"""

from __future__ import annotations

import base64

from talk_build import pinned

VERSION = "2.13b171"
SHA256 = "094191335def3f0452c81ec0713cfc2f29bb6af8cecbf79b60881fbf2db97562"
URL = (
    f"https://raw.githubusercontent.com/stipub/stixfonts/v{VERSION}"
    "/fonts/static_otf_woff2/STIXTwoMath-Regular.woff2"
)


def css(html: str) -> str:
    """Rules that embed the font, or nothing when the page has no formula."""
    if "<math" not in html:
        return ""
    saved = pinned.data_home() / "stix-two-math" / f"{SHA256[:16]}.woff2"
    if not saved.is_file():
        saved.parent.mkdir(parents=True, exist_ok=True)
        part = saved.with_suffix(".part")
        part.write_bytes(pinned.download(URL, SHA256))
        part.replace(saved)
    data = base64.b64encode(saved.read_bytes()).decode()
    return (
        '@font-face { font-family: "Talk Math"; '
        f'src: url("data:font/woff2;base64,{data}") format("woff2"); }}\n'
        'math { font-family: var(--font-math, "Talk Math", math); }\n'
    )
