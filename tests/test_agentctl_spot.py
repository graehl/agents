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


def run_spot(state_file: Path, *args: str, session: str | None = "sess-a") -> tuple[int, dict, str]:
    env = {**os.environ, "AGENTCTL_SPOT_STATE": str(state_file)}
    cmd = [AGENTCTL, "spot", *args]
    if session is not None and args and args[0] in ("register", "lease", "release"):
        cmd.extend(["--session", session])
    cmd.extend(["--json", "--acli-quiet"])
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env)
    payload = {}
    combined = proc.stdout + "\n" + proc.stderr
    for line in reversed(combined.splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                payload = json.loads(line)
                break
            except json.JSONDecodeError:
                pass
    return proc.returncode, payload, combined


class TestAgentctlSpot(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.state = Path(self.tmp.name) / "workers.json"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_register_lease_colocate_and_refcount_teardown(self) -> None:
        rc, out, _ = run_spot(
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
        rc, l1, _ = run_spot(self.state, "lease", "i-abc123", "--job", "job-a", "--vram-gib", "40", session="sess-a")
        self.assertEqual(rc, 0, l1)
        self.assertEqual(l1["gpu"], 0)

        # Session B leases 60G -> prefers idle gpu1
        rc, l2, _ = run_spot(self.state, "lease", "i-abc123", "--job", "job-b", "--vram-gib", "60", session="sess-b")
        self.assertEqual(rc, 0, l2)
        self.assertEqual(l2["gpu"], 1)

        # Session C leases 28G -> co-locates on gpu0 (56G free >= 28+8=36G)
        rc, l3, _ = run_spot(self.state, "lease", "i-abc123", "--job", "job-c", "--vram-gib", "28", session="sess-c")
        self.assertEqual(rc, 0, l3)
        self.assertEqual(l3["gpu"], 0)

        # Session A tries to terminate while B and C hold leases -> ExitCode.CONFLICT (5)
        rc, term_fail, _ = run_spot(self.state, "terminate", "i-abc123", session="sess-a")
        self.assertEqual(rc, 5, term_fail)
        self.assertEqual(term_fail["error"]["code"], "conflict")

        # Release A, B -> still cannot terminate because C holds a lease
        rc, r1, _ = run_spot(self.state, "release", "i-abc123", "--job", "job-a", "--immediate", session="sess-a")
        self.assertEqual(rc, 0, r1)
        self.assertFalse(r1["can_terminate"])
        self.assertEqual(r1["remaining_leases"], 2)

        rc, r2, _ = run_spot(self.state, "release", "i-abc123", "--job", "job-b", "--immediate", session="sess-b")
        self.assertEqual(rc, 0, r2)
        self.assertFalse(r2["can_terminate"])
        self.assertEqual(r2["remaining_leases"], 1)

        # Release C with grace window -> draining blocks non-forced terminate
        rc, r3, _ = run_spot(
            self.state, "release", "i-abc123", "--job", "job-c", "--grace-seconds", "60", session="sess-c"
        )
        self.assertEqual(rc, 0, r3)
        self.assertFalse(r3["can_terminate"])
        self.assertEqual(r3["state"], "draining")

        rc, term_drain, _ = run_spot(self.state, "terminate", "i-abc123", session="sess-c")
        self.assertEqual(rc, 5, term_drain)
        self.assertIn("draining", term_drain["error"]["message"])

        # Forced terminate succeeds during grace window
        rc, term_ok, _ = run_spot(self.state, "terminate", "i-abc123", "--force", session="sess-c")
        self.assertEqual(rc, 0, term_ok)
        self.assertEqual(term_ok["state"], "terminated")

        # Releasing or leasing a terminated worker returns CONFLICT (5)
        rc, rel_term, _ = run_spot(self.state, "release", "i-abc123", "--job", "job-c", session="sess-c")
        self.assertEqual(rc, 5, rel_term)
        rc, lease_term, _ = run_spot(self.state, "lease", "i-abc123", "--job", "job-d", "--vram-gib", "10")
        self.assertEqual(rc, 5, lease_term)

    def test_release_session_isolation_same_job_name(self) -> None:
        run_spot(self.state, "register", "i-iso1", "--region", "us-east-2", "--type", "g7e.12xlarge", "--gpus", "2")
        rc1, _, _ = run_spot(self.state, "lease", "i-iso1", "--job", "eval", "--vram-gib", "20", session="sess-a")
        rc2, _, _ = run_spot(self.state, "lease", "i-iso1", "--job", "eval", "--vram-gib", "20", session="sess-b")
        self.assertEqual((rc1, rc2), (0, 0))

        # Session A releasing "eval" must NOT drop Session B's "eval" lease
        rc, rel, _ = run_spot(self.state, "release", "i-iso1", "--job", "eval", "--immediate", session="sess-a")
        self.assertEqual(rc, 0, rel)
        self.assertEqual(rel["released_count"], 1)
        self.assertEqual(rel["remaining_leases"], 1)
        self.assertEqual(rel["other_session_leases"], 1)
        self.assertFalse(rel["can_terminate"])

        # Unknown job returns NOT_FOUND (4)
        rc, nf, _ = run_spot(self.state, "release", "i-iso1", "--job", "nonexistent", session="sess-a")
        self.assertEqual(rc, 4, nf)
        self.assertEqual(nf["error"]["code"], "not_found")

    def test_deadline_blocks_colocation_and_error_codes(self) -> None:
        # Unknown worker returns NOT_FOUND (4)
        rc, nf, _ = run_spot(self.state, "lease", "i-missing", "--job", "x", "--vram-gib", "10")
        self.assertEqual(rc, 4, nf)
        self.assertEqual(nf["error"]["code"], "not_found")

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
        rc, l1, _ = run_spot(self.state, "lease", "i-dead1", "--job", "urgent", "--vram-gib", "30", session="sess-a")
        self.assertEqual(rc, 0, l1)

        # Another session cannot co-locate on a deadline GPU without --allow-deadline -> CONFLICT (5)
        rc, l2, _ = run_spot(self.state, "lease", "i-dead1", "--job", "bg", "--vram-gib", "20", session="sess-b")
        self.assertEqual(rc, 5, l2)
        self.assertEqual(l2["error"]["code"], "conflict")

        # With --allow-deadline, co-location succeeds
        rc, l3, _ = run_spot(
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

    def test_list_readonly_corrupt_state_and_bounds(self) -> None:
        # Read-only list on nonexistent state does not create workers.json
        rc, lst, _ = run_spot(self.state, "list")
        self.assertEqual(rc, 0, lst)
        self.assertFalse(self.state.exists())

        # Corrupt JSON fails loudly with ExitCode.DATA (3) and does not wipe file
        self.state.parent.mkdir(parents=True, exist_ok=True)
        self.state.write_text("{corrupt", encoding="utf-8")
        rc, err, _ = run_spot(self.state, "list")
        self.assertEqual(rc, 3, err)
        self.assertEqual(self.state.read_text(encoding="utf-8"), "{corrupt")
        self.state.unlink()

        # Negative / NaN VRAM rejected at argparse (exit 2)
        rc_neg, _, _ = run_spot(self.state, "lease", "i-x", "--job", "j", "--vram-gib", "-5")
        self.assertEqual(rc_neg, 2)
        rc_nan, _, _ = run_spot(self.state, "lease", "i-x", "--job", "j", "--vram-gib", "nan")
        self.assertEqual(rc_nan, 2)


if __name__ == "__main__":
    unittest.main()
