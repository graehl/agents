#!/usr/bin/env python3
"""Unit tests for agentctl spot cross-session GPU registry and refcounted leases."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

AGENTCTL = str(Path(__file__).resolve().parents[1] / "agentctl")


def run_spot(state_file: Path, *args: str, session: str = "sess-a") -> tuple[int, dict]:
    env = {**os.environ, "AGENTCTL_SPOT_STATE": str(state_file), "AGENTCTL_SESSION_ID": session}
    proc = subprocess.run(
        [AGENTCTL, "spot", *args, "--json", "--acli-quiet"],
        capture_output=True,
        text=True,
        env=env,
    )
    payload = {}
    for line in reversed((proc.stdout + "\n" + proc.stderr).splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                payload = json.loads(line)
                break
            except json.JSONDecodeError:
                pass
    return proc.returncode, payload


class TestAgentctlSpot(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.state = Path(self.tmp.name) / "workers.json"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_register_lease_colocate_and_refcount_teardown(self) -> None:
        rc, out = run_spot(
            self.state,
            "register",
            "i-abc123",
            "--provider",
            "aws",
            "--region",
            "us-east-2",
            "--type",
            "g7e.12xlarge",
            "--gpus",
            "2",
            "--vram-gib",
            "96",
            "--price-hr",
            "3.60",
            "--caches",
            "draft,hf",
            session="sess-a",
        )
        self.assertEqual(rc, 0, out)
        self.assertEqual(out["worker"]["priority"], "normal")
        self.assertEqual(len(out["worker"]["per_gpu"]), 2)

        # Session A leases 40G -> gets idle gpu0
        rc, l1 = run_spot(self.state, "lease", "i-abc123", "--job", "job-a", "--vram-gib", "40", session="sess-a")
        self.assertEqual(rc, 0, l1)
        self.assertEqual(l1["gpu"], 0)

        # Session B leases 60G -> prefers idle gpu1
        rc, l2 = run_spot(self.state, "lease", "i-abc123", "--job", "job-b", "--vram-gib", "60", session="sess-b")
        self.assertEqual(rc, 0, l2)
        self.assertEqual(l2["gpu"], 1)

        # Session C leases 28G -> co-locates on gpu0 (56G free >= 28+8=36G), NOT gpu1 (36G free >= 36G, tie-break more free)
        rc, l3 = run_spot(self.state, "lease", "i-abc123", "--job", "job-c", "--vram-gib", "28", session="sess-c")
        self.assertEqual(rc, 0, l3)
        self.assertEqual(l3["gpu"], 0)

        # Session A tries to terminate while B and C hold leases -> refused
        rc, term_fail = run_spot(self.state, "terminate", "i-abc123", session="sess-a")
        self.assertNotEqual(rc, 0)

        # Release A, B -> still cannot terminate because C holds a lease
        rc, r1 = run_spot(self.state, "release", "i-abc123", "--job", "job-a", "--immediate", session="sess-a")
        self.assertEqual(rc, 0)
        self.assertFalse(r1["can_terminate"])
        self.assertEqual(r1["remaining_leases"], 2)

        rc, r2 = run_spot(self.state, "release", "i-abc123", "--job", "job-b", "--immediate", session="sess-b")
        self.assertEqual(rc, 0)
        self.assertFalse(r2["can_terminate"])
        self.assertEqual(r2["remaining_leases"], 1)

        # Release C -> refcount hits 0, immediate allows termination
        rc, r3 = run_spot(self.state, "release", "i-abc123", "--job", "job-c", "--immediate", session="sess-c")
        self.assertEqual(rc, 0)
        self.assertTrue(r3["can_terminate"])
        self.assertEqual(r3["remaining_leases"], 0)

        # Now terminate succeeds
        rc, term_ok = run_spot(self.state, "terminate", "i-abc123", session="sess-c")
        self.assertEqual(rc, 0, term_ok)
        self.assertEqual(term_ok["state"], "terminated")

    def test_deadline_blocks_colocation_on_active_gpu(self) -> None:
        run_spot(
            self.state,
            "register",
            "i-dead1",
            "--region",
            "us-east-2",
            "--type",
            "g7e.2xlarge",
            "--gpus",
            "1",
            "--vram-gib",
            "96",
            "--priority",
            "deadline",
            "--deadline-note",
            "meeting in 2h",
            session="sess-a",
        )
        rc, l1 = run_spot(self.state, "lease", "i-dead1", "--job", "urgent", "--vram-gib", "30", session="sess-a")
        self.assertEqual(rc, 0, l1)

        # Another session cannot co-locate on a deadline GPU without --allow-deadline
        rc, l2 = run_spot(self.state, "lease", "i-dead1", "--job", "bg", "--vram-gib", "20", session="sess-b")
        self.assertNotEqual(rc, 0)

        # With --allow-deadline (explicit override), co-location succeeds
        rc, l3 = run_spot(
            self.state,
            "lease",
            "i-dead1",
            "--job",
            "bg",
            "--vram-gib",
            "20",
            "--allow-deadline",
            session="sess-b",
        )
        self.assertEqual(rc, 0, l3)


if __name__ == "__main__":
    unittest.main()
