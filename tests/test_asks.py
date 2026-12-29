"""asks: repeated or concurrent syncs add nothing twice, and one session acts."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

TOOL = Path(__file__).resolve().parent.parent / "scripts" / "asks"


def message(key: str, *asks: dict[str, Any]) -> dict[str, Any]:
    return {
        "key": key,
        "sent": "2026-12-28T10:00:00.000Z",
        "sender": "Ann",
        "asks": list(asks),
    }


REVIEW = {"what": "Review the page", "quote": "could you review?"}


class AsksTest(unittest.TestCase):
    def setUp(self) -> None:
        self._state = tempfile.TemporaryDirectory()
        self.addCleanup(self._state.cleanup)

    def run_asks(
        self, *argv: str, session: str = "s1", stdin: Any = None, code: int = 0
    ) -> dict[str, Any]:
        done = subprocess.run(
            [str(TOOL), *argv, "--json"],
            input=json.dumps(stdin),
            capture_output=True,
            text=True,
            env={
                **os.environ,
                "XDG_STATE_HOME": self._state.name,
                "AGENTCTL_SESSION_ID": session,
            },
        )
        self.assertEqual(done.returncode, code, done.stderr)
        return json.loads(done.stdout) if code == 0 else {}

    def test_concurrent_syncs_record_each_message_once(self) -> None:
        batch = [message(f"m{i}", REVIEW) for i in range(5)]
        with ThreadPoolExecutor(8) as pool:
            results = list(
                pool.map(
                    lambda i: self.run_asks(
                        "ingest", "mail", session=f"s{i}", stdin=batch
                    ),
                    range(8),
                )
            )
        self.assertEqual(sum(r["recorded"] for r in results), 5)
        self.assertEqual(self.run_asks("list")["count"], 5)

    def test_closed_ask_stays_closed_when_its_message_is_read_again(self) -> None:
        self.run_asks("ingest", "teams", stdin=[message("m", REVIEW)])
        self.run_asks("resolve", "1", "reviewed")
        self.run_asks("ingest", "teams", stdin=[message("m", REVIEW)])
        self.assertEqual(self.run_asks("list")["count"], 0)

    def test_one_of_many_concurrent_claims_wins(self) -> None:
        self.run_asks("ingest", "mail", stdin=[message("m", REVIEW)])

        def claim(i: int) -> int:
            env = {
                **os.environ,
                "XDG_STATE_HOME": self._state.name,
                "AGENTCTL_SESSION_ID": f"s{i}",
            }
            argv = [str(TOOL), "claim", "1"]
            return subprocess.run(argv, env=env, capture_output=True).returncode

        with ThreadPoolExecutor(8) as pool:
            codes = sorted(pool.map(claim, range(8)))
        self.assertEqual(codes, [0] + [5] * 7)

    def test_peer_claim_blocks_closing_until_taken_over(self) -> None:
        self.run_asks("ingest", "mail", stdin=[message("m", REVIEW)])
        self.run_asks("claim", "1", session="dead")
        self.run_asks("resolve", "1", "done", code=5)
        self.run_asks("claim", "1", "--takeover", "no reply in thread")
        self.assertEqual(self.run_asks("resolve", "1", "done")["status"], "done")

    def test_bad_batch_records_nothing(self) -> None:
        bad = message("b", {"what": "no quote"})
        self.run_asks("ingest", "mail", stdin=[message("a", REVIEW), bad], code=3)
        unjudged = {"key": "c", "sent": "2026-12-28", "sender": "Ann"}
        self.run_asks("ingest", "mail", stdin=[unjudged], code=3)
        self.assertEqual(self.run_asks("list")["count"], 0)
        again = self.run_asks("ingest", "mail", stdin=[message("a", REVIEW)])
        self.assertEqual(again["recorded"], 1)

    def test_repeated_ask_joins_the_first(self) -> None:
        self.run_asks("ingest", "mail", stdin=[message("a", REVIEW)])
        nudge = message("b", {"same_as": 1, "quote": "any news?"})
        self.run_asks("ingest", "teams", stdin=[nudge])
        self.assertEqual(self.run_asks("list")["count"], 1)
        self.assertEqual(len(self.run_asks("show", "1")["messages"]), 2)

    def test_window_overlaps_last_sync_and_mark_never_moves_back(self) -> None:
        self.assertTrue(self.run_asks("window", "mail")["first_sync"])
        self.run_asks("synced", "mail", "2026-12-20T00:00:00Z")
        self.run_asks("synced", "mail", "2026-12-10T00:00:00Z")
        window = self.run_asks("window", "mail")
        self.assertEqual(window["after"], "2026-12-19T22:00:00Z")
        self.assertTrue(self.run_asks("window", "teams")["first_sync"])

    def test_ledger_is_private(self) -> None:
        self.run_asks("list")
        path = Path(self._state.name) / "agents" / "asks" / "asks.db"
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(path.parent.stat().st_mode), 0o700)


if __name__ == "__main__":
    unittest.main()
