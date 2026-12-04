"""gcp-credit: the current-view estimate counts each machine's time once."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "scripts" / "gcp-credit"
_loader = importlib.machinery.SourceFileLoader("gcp_credit", str(TOOL))
_spec = importlib.util.spec_from_loader("gcp_credit", _loader)
gcp_credit = importlib.util.module_from_spec(_spec)
_loader.exec_module(gcp_credit)

HOUR = 3600.0


class PendingTest(unittest.TestCase):
    def test_only_time_after_the_horizon_counts(self) -> None:
        after, total = gcp_credit.seconds_after(
            [[0, 2 * HOUR], [3 * HOUR, None]], horizon=HOUR, now=4 * HOUR
        )
        self.assertEqual((after, total), (2 * HOUR, 3 * HOUR))

    def test_sky_cost_is_prorated_and_other_clouds_skipped(self) -> None:
        clusters = [
            {
                "cloud": "GCP",
                "name": "a",
                "cluster_hash": "h1",
                "usage_intervals": [[0, 2 * HOUR]],
                "total_cost": 4.0,
            },
            {
                "cloud": "AWS",
                "name": "b",
                "cluster_hash": "h2",
                "usage_intervals": [[0, 2 * HOUR]],
                "total_cost": 9.0,
            },
            {
                "cloud": "GCP",
                "name": "old",
                "cluster_hash": "h3",
                "usage_intervals": [[0, HOUR]],
                "total_cost": 1.0,
            },
        ]
        pending = gcp_credit.pending_sky(clusters, horizon=HOUR, now=5 * HOUR)
        self.assertEqual([(p["id"], p["estimate"]) for p in pending], [("h1", 2.0)])


class RentalLogTest(unittest.TestCase):
    def run_tool(self, state: str, *argv: str) -> dict:
        done = subprocess.run(
            [sys.executable, str(TOOL), *argv],
            env={**os.environ, "XDG_STATE_HOME": state},
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(done.stdout)

    def test_relogging_a_machine_replaces_its_span(self) -> None:
        with tempfile.TemporaryDirectory() as state:
            first = ("rental", "vm-1", "--hourly", "2", "--start", "2026-01-01T00:00")
            self.run_tool(state, *first)
            self.run_tool(state, *first)
            self.run_tool(state, "rental", "vm-1", "--end", "2026-01-01T03:00")
            self.run_tool(state, "rental", "vm-1", "--end", "2026-01-01T03:00")
            ledger = [
                json.loads(line)
                for line in Path(state, "gcp-credit", "ledger.jsonl")
                .read_text()
                .splitlines()
            ]
        rentals = gcp_credit.current_rentals(ledger)
        self.assertEqual(list(rentals), ["vm-1"])
        self.assertEqual(rentals["vm-1"]["start"], "2026-01-01T00:00:00Z")
        pending = gcp_credit.pending_rentals(
            rentals, horizon=gcp_credit.epoch("2026-01-01T01:00:00Z"), now=9e12
        )
        self.assertEqual([p["estimate"] for p in pending], [4.0])


if __name__ == "__main__":
    unittest.main()
