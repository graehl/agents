"""Download a pinned file once, refusing anything whose SHA-256 is not the expected one."""

from __future__ import annotations

import hashlib
import http.client
import os
import urllib.request
from pathlib import Path


class PinnedFileError(RuntimeError):
    pass


def data_home() -> Path:
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")


def download(url: str, sha256: str) -> bytes:
    try:
        with urllib.request.urlopen(url, timeout=120) as reply:
            data = reply.read()
    except (OSError, http.client.HTTPException) as error:
        raise PinnedFileError(f"cannot download {url}: {error}") from error
    digest = hashlib.sha256(data).hexdigest()
    if digest != sha256:
        raise PinnedFileError(f"{url} has SHA-256 {digest}, expected {sha256}")
    return data
