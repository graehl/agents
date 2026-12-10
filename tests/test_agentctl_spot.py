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

        # Session C exactly fills gpu1's shareable slice, leaving 8G headroom.
        rc, l3, _ = run_spot(self.state, "lease", "i-abc123", "--job", "job-c", "--vram-gib", "28", session="sess-c")
        self.assertEqual(rc, 0, l3)
        self.assertEqual(l3["gpu"], 1)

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

    def test_deadline_advisory_and_error_codes(self) -> None:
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

        # Another session sees the worker's urgency when sharing it.
        rc, l2, _ = run_spot(self.state, "lease", "i-dead1", "--job", "bg", "--vram-gib", "20", session="sess-b")
        self.assertEqual(rc, 0, l2)
        self.assertEqual(l2["per_gpu"][0]["urgency"], 1)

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

        # Negative / NaN VRAM and invalid --gpu rejected at argparse (exit 2)
        rc_neg, _, _ = run_spot(self.state, "lease", "i-x", "--job", "j", "--vram-gib", "-5")
        self.assertEqual(rc_neg, 2)
        rc_nan, _, _ = run_spot(self.state, "lease", "i-x", "--job", "j", "--vram-gib", "nan")
        self.assertEqual(rc_nan, 2)
        rc_gpu, _, _ = run_spot(self.state, "lease", "i-x", "--job", "j", "--vram-gib", "10", "--gpu", "bogus")
        self.assertEqual(rc_gpu, 2)
        rc_neg_gpu, _, _ = run_spot(self.state, "lease", "i-x", "--job", "j", "--vram-gib", "10", "--gpu", "-1")
        self.assertEqual(rc_neg_gpu, 2)

    def test_exclusive_and_deadline_requests_share_only_fit(self) -> None:
        run_spot(
            self.state,
            "register",
            "i-busy1",
            "--region",
            "us-east-2",
            "--type",
            "g7e.2xlarge",
            "--gpus",
            "1",
            "--vram-gib",
            "96",
            session="sess-a",
        )
        rc, _, _ = run_spot(self.state, "lease", "i-busy1", "--job", "norm", "--vram-gib", "20", session="sess-a")
        self.assertEqual(rc, 0)

        # A benchmark can have maximum aloneness with ordinary urgency.
        rc, excl_err, _ = run_spot(
            self.state,
            "lease",
            "i-busy1",
            "--job",
            "excl-job",
            "--vram-gib",
            "20",
            "--exclusive",
            "--allow-deadline",
            session="sess-b",
        )
        self.assertEqual(rc, 0, excl_err)
        self.assertEqual(excl_err["lease"]["aloneness"], 1)
        self.assertEqual(excl_err["lease"]["urgency"], 0)

        # Deadline is the independent urgency axis.
        rc, dead_err, _ = run_spot(
            self.state,
            "lease",
            "i-busy1",
            "--job",
            "dead-job",
            "--vram-gib",
            "20",
            "--priority",
            "deadline",
            session="sess-b",
        )
        self.assertEqual(rc, 0, dead_err)
        self.assertEqual(dead_err["lease"]["urgency"], 1)

        # Explicit --allow-deadline lets a deadline job opt into VRAM co-location
        rc, dead_ok, _ = run_spot(
            self.state,
            "lease",
            "i-busy1",
            "--job",
            "dead-job",
            "--vram-gib",
            "20",
            "--priority",
            "deadline",
            "--allow-deadline",
            session="sess-b",
        )
        self.assertEqual(rc, 0, dead_ok)

        # Out-of-range GPU index returns ExitCode.USAGE (2)
        rc, oor, _ = run_spot(
            self.state, "lease", "i-busy1", "--job", "j", "--vram-gib", "10", "--gpu", "3", session="sess-c"
        )
        self.assertEqual(rc, 2, oor)

    def test_idle_gpu_fit_error_omits_colocation_headroom(self) -> None:
        run_spot(
            self.state,
            "register",
            "i-idle1",
            "--region",
            "us-east-2",
            "--type",
            "g7e.2xlarge",
            "--gpus",
            "1",
            "--vram-gib",
            "96",
        )
        rc, err, _ = run_spot(self.state, "lease", "i-idle1", "--job", "huge", "--vram-gib", "100")
        self.assertEqual(rc, 5, err)
        self.assertIn("need=100.0G", err["error"]["message"])
        self.assertNotIn("108.0G", err["error"]["message"])

    def test_ordinary_jobs_pack_and_protect_benchmark_before_deadline(self) -> None:
        run_spot(
            self.state, "register", "w", "--region", "r", "--type", "g7e", "--gpus", "2"
        )

        def lease(job: str, *opts: str) -> dict:
            rc, result, _ = run_spot(
                self.state, "lease", "w", "--job", job, "--vram-gib", "8", *opts
            )
            self.assertEqual(rc, 0, result)
            return result

        self.assertEqual(lease("train")["gpu"], 0)
        self.assertEqual(lease("eval")["gpu"], 0)
        self.assertEqual(lease("bench", "--aloneness", "0.9")["gpu"], 1)
        lease("urgent", "--gpu", "0", "--urgency", "1")
        self.assertEqual(lease("background")["gpu"], 0)
        rc, _, _ = run_spot(
            self.state,
            "lease",
            "w",
            "--job",
            "bad",
            "--vram-gib",
            "1",
            "--aloneness",
            "1.1",
        )
        self.assertEqual(rc, 2)

    def test_register_guards_list_min_free_vram_priority_release_all_and_prune(self) -> None:
        run_spot(
            self.state,
            "register",
            "i-guard1",
            "--region",
            "us-east-2",
            "--type",
            "g7e.12xlarge",
            "--gpus",
            "2",
            "--vram-gib",
            "96",
            session="sess-a",
        )
        rc, _, _ = run_spot(self.state, "lease", "i-guard1", "--job", "train", "--vram-gib", "60", session="sess-a")
        self.assertEqual(rc, 0)
        rc, _, _ = run_spot(self.state, "lease", "i-guard1", "--job", "train", "--gpu", "1", "--vram-gib", "20", session="sess-b")
        self.assertEqual(rc, 0)

        # Shrinking --vram-gib below active leased VRAM on gpu0 (60G) fails with CONFLICT (5)
        rc, shrink_vram, _ = run_spot(
            self.state,
            "register",
            "i-guard1",
            "--region",
            "us-east-2",
            "--type",
            "g7e.12xlarge",
            "--gpus",
            "2",
            "--vram-gib",
            "40",
            session="sess-a",
        )
        self.assertEqual(rc, 5, shrink_vram)
        self.assertIn("60.0G leased", shrink_vram["error"]["message"])

        # Shrinking --gpus below active lease on gpu1 fails with CONFLICT (5)
        rc, shrink_gpus, _ = run_spot(
            self.state,
            "register",
            "i-guard1",
            "--region",
            "us-east-2",
            "--type",
            "g7e.2xlarge",
            "--gpus",
            "1",
            "--vram-gib",
            "96",
            session="sess-a",
        )
        self.assertEqual(rc, 5, shrink_gpus)

        # priority subcommand updates worker priority and exclusivity
        rc, prio, _ = run_spot(
            self.state,
            "priority",
            "i-guard1",
            "--priority",
            "deadline",
            "--deadline-note",
            "paper deadline",
            "--exclusive",
        )
        self.assertEqual(rc, 0, prio)
        self.assertEqual(prio["priority"], "deadline")
        self.assertTrue(prio["exclusive"])

        # Capacity remains visible with both advisories set.
        rc, lst_excl, _ = run_spot(self.state, "list", "--min-free-vram", "10", "--allow-deadline")
        self.assertEqual(rc, 0, lst_excl)
        self.assertEqual(lst_excl["count"], 1)

        # release --all-sessions drops both sess-a and sess-b leases for "train"
        rc, rel_all, _ = run_spot(
            self.state, "release", "i-guard1", "--job", "train", "--all-sessions", "--immediate", session="sess-c"
        )
        self.assertEqual(rc, 0, rel_all)
        self.assertEqual(rel_all["released_count"], 2)
        self.assertEqual(rel_all["remaining_leases"], 0)
        self.assertTrue(rel_all["can_terminate"])

        rc, term, _ = run_spot(self.state, "terminate", "i-guard1")
        self.assertEqual(rc, 0, term)

        # list --all --min-free-vram must NOT match terminated workers
        rc, lst_term, _ = run_spot(self.state, "list", "--all", "--min-free-vram", "20")
        self.assertEqual(rc, 0, lst_term)
        self.assertEqual(lst_term["count"], 0)
        # Plain list --all still shows terminated workers
        rc, lst_all, _ = run_spot(self.state, "list", "--all")
        self.assertEqual(rc, 0, lst_all)
        self.assertEqual(lst_all["count"], 1)

        # Re-registering a terminated worker is refused with CONFLICT (5)
        rc, res_err, _ = run_spot(
            self.state,
            "register",
            "i-guard1",
            "--region",
            "us-east-2",
            "--type",
            "g7e.12xlarge",
            "--gpus",
            "2",
            "--vram-gib",
            "96",
        )
        self.assertEqual(rc, 5, res_err)
        self.assertIn("terminated", res_err["error"]["message"])

        # prune --older-than-hours 0 removes terminated workers
        rc, pruned, _ = run_spot(self.state, "prune", "--older-than-hours", "0")
        self.assertEqual(rc, 0, pruned)
        self.assertEqual(pruned["removed"], ["i-guard1"])
        self.assertEqual(pruned["count"], 1)


if __name__ == "__main__":
    unittest.main()
