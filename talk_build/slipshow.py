"""Fetch the pinned Slipshow release once, verify it, and run it unmodified.

Slipshow (https://github.com/panglesd/slipshow, GPL-3.0) is called as a separate
program. The stage HTML it writes embeds its own player code, so a published
stage file carries that license for the player.
"""

from __future__ import annotations

import hashlib
import os
import platform
import subprocess
import tarfile
import tempfile
import urllib.request
from pathlib import Path

VERSION = "0.13.0"
SHA256 = {
    "linux-arm64": "a98790534313cf9e09307f635786de2f7877f98d618823f781a50f938bce9769",
    "linux-x86_64": "d6f0d3009fd573b4bcb4a91b33617640ebe70ae471c1f274868b460532d344a5",
    "macos-arm64": "0fdde874f8a630393ff557acad00603500fe58f86115fd5cb2f980dae3914a1d",
    "macos-x86_64": "11e82d0b1a49d27a68495e75e057355ea8c94646dfc6e03088894d4da94c32c0",
}
RELEASES = "https://github.com/panglesd/slipshow/releases/download"


class SlipshowError(RuntimeError):
    pass


def install_root() -> Path:
    data = os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share"
    return Path(data) / "slipshow"


def target() -> str:
    system = {"Linux": "linux", "Darwin": "macos"}.get(platform.system(), "")
    machine = {"aarch64": "arm64", "AMD64": "x86_64"}.get(
        platform.machine(), platform.machine()
    )
    name = f"{system}-{machine}"
    if name not in SHA256:
        raise SlipshowError(f"Slipshow {VERSION} has no release build for {name}")
    return name


def program_path() -> Path:
    return install_root() / f"slipshow-{VERSION}" / "bin" / "slipshow"


def installed() -> bool:
    return program_path().is_file()


def binary() -> Path:
    """Path of the pinned program, downloading it on first use."""
    program = program_path()
    if installed():
        return program
    home = program.parent.parent
    build = target()
    url = f"{RELEASES}/v{VERSION}/slipshow-{build}.tar"
    install_root().mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=install_root()) as scratch:
        archive = Path(scratch) / "slipshow.tar"
        with urllib.request.urlopen(url, timeout=120) as reply:
            archive.write_bytes(reply.read())
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        if digest != SHA256[build]:
            raise SlipshowError(f"{url} has SHA-256 {digest}, expected {SHA256[build]}")
        unpacked = Path(scratch) / "unpacked"
        with tarfile.open(archive) as tar:
            tar.extractall(unpacked, filter="data")
        try:
            unpacked.rename(home)
        except OSError:
            if not program.is_file():  # otherwise another build won the race
                raise
    return program


def compile_html(source: Path, output: Path) -> None:
    done = subprocess.run(
        [str(binary()), "compile", str(source), "-o", str(output)],
        capture_output=True,
        text=True,
    )
    if done.returncode or not output.is_file():
        raise SlipshowError(f"slipshow failed: {done.stderr.strip()[:600]}")
