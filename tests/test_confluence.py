#!/usr/bin/env python3
"""`confluence activity`: others' comments and edits, without repeats or noise."""

from __future__ import annotations

import argparse
import importlib.util
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "confluence"


def _load():
    loader = SourceFileLoader("confluence_under_test", str(SCRIPT))
    module = importlib.util.module_from_spec(
        importlib.util.spec_from_loader(loader.name, loader)
    )
    loader.exec_module(module)
    return module


confluence = _load()
PAGE = {"id": "7", "title": "Lao ASR"}
TAG = '<ac:link><ri:user ri:account-id="me" /></ac:link>'


def version(number: int, author: str, day: int, message: str = "", minor: bool = False):
    return {
        "number": number,
        "authorId": author,
        "createdAt": f"2026-12-{day:02}T00:00:00.000Z",
        "message": message,
        "minorEdit": minor,
    }


def comment(ident: str, page: dict, day: int):
    history = {
        "createdDate": f"2026-12-{day:02}T00:00:00.000Z",
        "createdBy": {"displayName": "Will"},
    }
    return {
        "content": {
            "id": ident,
            "container": page,
            "history": history,
            "body": {"storage": {"value": f"<p>why, {TAG}?</p>"}},
            "_links": {"webui": f"/c/{ident}"},
        }
    }


VERSIONS = [
    version(9, "will", 28, "reworded"),
    version(8, "robot-app", 28),
    version(7, "me", 27),
    version(6, "will", 27),
    version(5, "ann", 26, "tables (asr_pub sync)"),
    version(4, "ann", 26, minor=True),
    version(3, "ann", 26, "Automated update"),
    version(2, "will", 1),
]


def fake_request(args, method, path, payload=None, missing=None):
    if path.endswith("/user/current"):
        return {"accountId": "me"}
    if "/versions" in path:
        return {"results": VERSIONS}
    if "/rest/api/user?" in path:
        who = path.partition("accountId=")[2]
        return {"displayName": who, "accountType": "app" if "app" in who else "user"}
    if "comment" in path:
        other = {"id": "8", "title": "Not mine"}
        rows = [comment("1", PAGE, 27), comment("2", other, 27), comment("3", PAGE, 20)]
        return {"results": rows}
    return {"results": [{"content": PAGE}]}


def test_activity():
    confluence._request = fake_request
    args = argparse.Namespace(after="2026-12-25T00:00:00Z", site="https://x/wiki")
    rows = confluence.cmd_activity(args)["rows"]
    # Own, minor, automated, app and older edits are gone; Each of Will's two has its own key.
    # The comment on a page the user never edited and the older one are gone.
    assert [(r["key"], r["by"]) for r in rows] == [
        ("page/7/v6", "will"),
        ("comment/1", "Will"),
        ("page/7/v9", "will"),
    ], rows
    assert rows[1]["text"] == "why, @you ?"


def test_a_person_writing_about_syncing_is_not_automation():
    for text in ("sync with William's numbers", "robot section", "autocorrect fix"):
        assert not confluence.AUTOMATED_EDIT.search(text), text


if __name__ == "__main__":
    test_activity()
    test_a_person_writing_about_syncing_is_not_automation()
    print("ok")
    sys.exit(0)
