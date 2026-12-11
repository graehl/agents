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
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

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


class StatusCacheTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        mock_env = patch.dict(
            os.environ, {"XDG_STATE_HOME": tmp.name, "CLOUDSDK_CONFIG": tmp.name}
        )
        mock_env.start()
        self.addCleanup(mock_env.stop)
        self.who = self.enter_patch("caller")
        self.who.return_value = "caller-a"
        self.query = self.enter_patch("query_credit_use")
        self.query.return_value = {
            "exported_through": gcp_credit.utc_iso(None),
            "usage_through": gcp_credit.utc_iso(None),
            "credits": [],
        }
        self.sky = self.enter_patch("sky_clusters")
        self.sky.return_value = ([], "ok")
        self.table = self.enter_patch("export_table")
        self.table.return_value = (
            "p",
            "p.d.gcp_billing_export_v1_123456_789ABC_DEF012",
        )
        self.account = self.enter_patch("project_billing_account")
        self.account.return_value = "123456-789ABC-DEF012"
        gcp_credit.append_ledger(
            {
                "kind": "anchor",
                "amount": 10,
                "at": gcp_credit.utc_iso(None),
                "billing_account": self.account.return_value,
            }
        )

    def enter_patch(self, name):
        p = patch.object(gcp_credit, name)
        self.addCleanup(p.stop)
        return p.start()

    def invoke(self, *args):
        output = StringIO()
        with redirect_stdout(output), redirect_stderr(StringIO()):
            gcp_credit.main(list(args))
        return output.getvalue()

    def test_cache_identity_ttl_refresh_and_ledger_invalidation(self):
        self.assertFalse(json.loads(self.invoke())["cached"])
        self.who.return_value = "caller-b"
        self.assertTrue(json.loads(self.invoke())["cached"])
        self.assertEqual(self.table.call_count, 1)
        self.assertFalse(json.loads(self.invoke())["cached"])
        self.assertFalse(json.loads(self.invoke("--refresh"))["cached"])
        self.who.return_value = "caller-c"
        with patch.object(
            gcp_credit.time, "time", return_value=gcp_credit.time.time() + 86401
        ):
            self.assertFalse(json.loads(self.invoke())["cached"])
        self.assertIn("$10.00", self.invoke("--advisory"))
        gcp_credit.append_ledger(
            {
                "kind": "anchor",
                "amount": 5,
                "at": gcp_credit.utc_iso(None),
                "billing_account": self.account.return_value,
            }
        )
        self.assertEqual(self.invoke("--advisory"), "")

    def test_start_checks_fresh_funds_and_reserves_for_other_starts(self):
        clusters = [
            {
                "name": name,
                "cloud": "GCP",
                "status": "STOPPED",
                "duration": 3600,
                "total_cost": 1,
            }
            for name in ("first", "second")
        ]
        self.sky.return_value = (clusters, "ok")
        self.enter_patch(
            "stopped_cluster_project"
        ).return_value = "actual-cluster-project"
        with patch.object(gcp_credit.subprocess, "run") as sky:
            sky.return_value.returncode = 0
            self.invoke("sky-start", "first", "--max-cost", "7", "--minutes", "60")
            sky.assert_called_once()
            self.assertEqual(sky.call_args.args[0][-2:], ["--", "first"])
            with self.assertRaises(SystemExit):
                self.invoke("sky-start", "second", "--max-cost", "4", "--minutes", "60")
            self.assertEqual(sky.call_count, 1)
            self.assertEqual(self.query.call_count, 2)
            self.assertEqual(self.invoke("--advisory"), "")
            self.sky.return_value = ([], "unavailable")
            with self.assertRaises(SystemExit):
                self.invoke("check", "--max-cost", "1")

    def test_check_rejects_other_account_and_legacy_anchor(self):
        self.account.return_value = "654321-789ABC-DEF012"
        with self.assertRaises(SystemExit):
            self.invoke("check", "--max-cost", "1")
        gcp_credit.append_ledger(
            {"kind": "anchor", "amount": 15, "at": gcp_credit.utc_iso(None)}
        )
        self.table.return_value = ("unbound", "p.d.t")
        with self.assertRaises(SystemExit):
            self.invoke("check", "--max-cost", "1")

    def test_new_launches_cannot_reserve_same_credit(self):
        gcp_credit.append_ledger(
            {
                "kind": "anchor",
                "amount": 0,
                "at": gcp_credit.utc_iso(None),
                "billing_account": "654321-789ABC-DEF012",
            }
        )
        self.invoke("check", "--reserve", "first", "--minutes", "60", "--max-cost", "8")
        with self.assertRaises(SystemExit):
            self.invoke(
                "check", "--reserve", "second", "--minutes", "60", "--max-cost", "8"
            )

    def test_stopped_cluster_routes_billing_check_to_actual_project(self):
        self.sky.return_value = (
            [
                {
                    "name": "bench",
                    "cloud": "GCP",
                    "status": "STOPPED",
                    "cluster_hash": "hash",
                }
            ],
            "ok",
        )
        self.account.side_effect = lambda p: (
            "123456-789ABC-DEF012" if p == "p" else "654321-789ABC-DEF012"
        )
        with patch.object(gcp_credit.subprocess, "run") as sky:
            sky.return_value.returncode = 0
            sky.return_value.stdout = json.dumps(
                [
                    {
                        "name": "bench",
                        "status": "STOPPED",
                        "cluster_hash": "hash",
                        "owner": ["me [project_id=paid-project]"],
                    }
                ]
            )
            with self.assertRaises(SystemExit):
                self.invoke("sky-start", "bench", "--max-cost", "8", "--minutes", "60")
            self.assertEqual(sky.call_count, 1)
            self.assertEqual(sky.call_args.args[0][:2], ["sky", "status"])
            self.assertEqual(self.account.call_args.args, ("paid-project",))

    def test_unanswering_sky_status_is_unavailable_not_a_traceback(self):
        self.sky.return_value = (
            [
                {
                    "name": "bench",
                    "cloud": "GCP",
                    "status": "STOPPED",
                    "cluster_hash": "hash",
                }
            ],
            "ok",
        )
        timeout = gcp_credit.subprocess.TimeoutExpired("sky", 120)
        for stdout, raised in (("not json", None), ("{}", None), ("", timeout)):
            with (
                self.subTest(stdout=stdout, raised=raised),
                patch.object(gcp_credit.subprocess, "run") as sky,
            ):
                sky.side_effect = raised
                sky.return_value.returncode = 0
                sky.return_value.stdout = stdout
                with self.assertRaises(SystemExit) as stopped:
                    self.invoke(
                        "sky-start", "bench", "--max-cost", "8", "--minutes", "60"
                    )
                self.assertEqual(
                    stopped.exception.code, gcp_credit.ExitCode.UNAVAILABLE
                )
                self.assertEqual(sky.call_count, 1)


if __name__ == "__main__":
    unittest.main()
