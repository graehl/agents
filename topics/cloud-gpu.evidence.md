# Cloud GPU dispatch — evidence ledger

Companion to [`cloud-gpu.md`](cloud-gpu.md) (`topics/evidence-ledger.md`).

## 2026-12-05 — Audit of recent Neon GCP/SkyPilot sessions (`$4.60` spent of `$40/mo` credit)

Contributing-model: 4-neon-medium

User noted that peers frequently gave up on GCP (`sky`) and fell back to AWS, with
complaints about Python 3.10, leaving ~$35.43 of the `$40/mo` free GCP credit unused
(`gcp-credit --text`: `$36.36` exported minus `$0.93` machine time since
`2026-12-04T22:04:33Z`).

### Observed failure modes across Neon sessions (`sessions sql` audit)

1. **Default GCP image Python 3.10 trap (`/home/gcpuser/miniconda3`):**
   - `20c9166d` (`gla-spot-b`, 2026-12-05): used bare `pip install -q torch ...` and
     `python3 run_batch.py`. Training ran on GCP L4, then export crashed with
     `AttributeError: module 'hashlib' has no attribute 'file_digest'` (added in
     Python 3.11). Agent tore down `gla-spot-b` and moved work back to local `gpu0`
     instead of pinning Python 3.12.
   - `20a51f86` (`g1-asr-smoke`, 2026-12-04): tracebacks showed
     `/home/gcpuser/miniconda3/lib/python3.10/site-packages/torch/...` with unpinned
     `pip install` packages.
   - `e12eb009` (`gla-cont-1.yaml`, 2026-12-05): launched with bare
     `python3 -m pip install -q torch ...` (same Python 3.10 trap) and without
     `-i <mins> --down`.
   - `4c0d1fe0` (`sr-g4-v2`, 2026-12-02): worked around Python 3.10 via
     `uv venv --python 3.12 /tmp/sr-venv`, but kept it in an untracked one-off YAML
     (`~/draft/untracked/aws-repro/sr-gcp-g4-v2.yaml`) and also had to patch
     `libsndfile1`/`ffmpeg` + `LD_LIBRARY_PATH` mid-run; never promoted the pattern.

2. **GCP quota shape (`graehl-auth`, live-verified 2026-12-05 via `gcloud`):**
   - `gcloud compute project-info describe --project graehl-auth`:
     `GPUS_ALL_REGIONS` limit = `1.0` (global). Attempting two concurrent GCP L4
     clusters (`20c9166d` `gla-spot-a` + `gla-spot-b`, `e12eb009` `gla-cont-1` +
     `gla-cont-2`) always fails the second cluster.
   - `gcloud compute regions describe us-east1 --project graehl-auth`:
     `NVIDIA_A100_GPUS = 0.0`, `PREEMPTIBLE_NVIDIA_A100_GPUS = 0.0`,
     `NVIDIA_A100_80GB_GPUS = 0.0`, `PREEMPTIBLE_NVIDIA_A100_80GB_GPUS = 0.0`;
     `NVIDIA_L4_GPUS = 1.0`, `PREEMPTIBLE_NVIDIA_L4_GPUS = 1.0`.
   - `20c9166d` (`gla-spot-a`): `accelerators: {L4: 1, A100: 1}` wasted minutes
     failing across `asia-southeast1`, `asia-northeast1`, `me-west1` with
     `Found no quota for a2-highgpu-1g spot instances`.
   - `4c0d1fe0` (`sr-g4-smoke`, `sr-g4-v2`, `sr-g4-v3`, 2026-12-02): proved
     `RTXPRO6000:1` (`g4-standard-48`, 96 GB Blackwell, 48 vCPU, 180 GB RAM) works
     end-to-end on GCP Spot (`$1.23/hr` `us-east1-b`, `$2.09/hr` `europe-north1-a`
     after US zone stockout failover).

3. **Misleading GCP vs AWS price comparisons:**
   - `e12eb009` (2026-12-05 seq 945–954): ran `sky show-gpus --cloud gcp | grep -i -E "L4|A100|H100|T4"` (omitting `RTXPRO6000`), compared AWS `RTXPRO6000:1`
     (`$0.482/hr`) against GCP `A100:1` (`$2.204/hr`), and decided AWS was cheaper
     despite `$35.43` free GCP credit.

4. **Host/daemon setup & config reload pitfalls:**
   - `d3f4b024` (seq 1307) and `4c0d1fe0` (seq 645): `sky check gcp` reported
     `GCP: disabled (GCP tools are not installed)` because
     `/home/graehl/google-cloud-sdk/bin` was not on non-login `PATH` and not
     symlinked into `~/.local/bin`. Fixed on this host by symlinking
     `~/.local/bin/{gcloud,gsutil}` on 2026-12-05.
   - `fc7b8256` (2026-11-28 seq 1065): editing `~/.sky/config.yaml` without
     `sky api stop && sky api start` caused `InvalidSkyPilotConfigError: Failed to
     override the SkyPilot config on API server`.

## 2026-12-09 — Proactive peer handover & teardown ownership on idle Spot workers

Contributing-model: 4-neon-high

After Stage-3 MT runs finished on AWS `g7e.12xlarge` `i-0795fe31e44db91b1` (`$3.9632/hr`, 2× 96 GB Blackwell) at `13:34 UTC`, session `4e1dafd2` held a `0.5 GiB` `hold-sync-and-asr-handover` lease and asked the user which ASR session should take over—leaving the host at `0%` GPU utilization for `~3.5 h` (`~$14` wasted) until the user manually notified sibling ASR session `761ae109` at `17:50 UTC`. Both `agentctl others` (listing `761ae109` in `research/speech-recognition/`) and Yep Anywhere `/v0/me` (`peerAccess: true`) were already available to `4e1dafd2`.

- **Change:** Expanded `cloud-gpu.md` § Cross-session Spot GPU sharing and priority (`Refcounted teardown & proactive peer handover`): require the finishing owner to proactively discover and message same-project sibling sessions via YA to transfer lease + teardown responsibility, tear down after ~10–15 min if unclaimed, or (as a last resort under an explicit keep-alive) keep the GPUs busy on safe `priority=normal` project backlog rather than burning idle spend.
- **Trace simulation:** (1) Sibling needs GPU → direct YA offer transfers lease + teardown owner within minutes; (2) No sibling needs GPU, no keep-alive → tears down after 10–15 min grace with zero idle leak; (3) Explicit keep-alive with unresponsive peers → yields immediately to incoming leases while avoiding 0% GPU burn; scoping discovery to same-project sessions prevents cross-project spam.

## 2026-12-10 — Shared capacity on Spot requests

Contributing-model: 6.2-Astra

A request for a new worker in Oregon returned insufficient capacity while two registered Ohio workers had 24 and 86 GiB unleased. Graehl asked to see whole and partial GPUs on every request. His placement priorities are avoiding waste, avoiding benchmark reruns, then limiting deadline delays. A benchmark can need an uncontended GPU at ordinary urgency. Graehl selected preference-based placement with sharing allowed when necessary.

The same day, graehl asked for cached promotional-credit reports during GPU discovery and a fresh check before spending. The live scan estimated $3.42, below his $5 threshold for suggesting GCP. The December 7 review found that an unscoped console anchor could be applied to the wrong billing account. Spending checks now require an account-bound anchor.

## 2026-12-10 — `rsync -aL` over a Hugging Face `models--*` cache doubles bytes and fills `/`

Contributing-model: 4-neon-high

Staging `models--google--gemma-4-E2B-it` (`9.6 GiB`) onto AWS `g7e.2xlarge` `i-0dcf30c68042cda69` with `rsync -aL` on the parent `models--*` directory copied both `blobs/` (`9.6 GiB`) and dereferenced `snapshots/<rev>/model.safetensors` (`9.6 GiB` again), driving `/` to `98%` (`2.4 GiB` left) before being caught and redirected as a single-copy `rsync -aL` of `snapshots/<rev>/` onto `/opt/dlami/nvme`.

- **Change:** Added a brief warning in `cloud-gpu.md` § Data movement (and tightened `~/draft/topics/aws-reproducibility.md`) to use `rsync -a` on full `models--*` trees or `rsync -aL` only on `snapshots/<rev>/` onto large NVMe scratch.

## 2026-12-14 — Stale `agentctl spot` leases left `g7e.8xlarge` idle for 74h (~$181 wasted)

Contributing-model: 4-neon

`i-06c5c198672953bbb` (`g7e.8xlarge`, `us-east-2c`, `$2.4336/hr`) finished its last job on `2026-12-11T07:45Z` but retained two stale `agentctl spot` leases (`mc-hack-31b-fullft`, `cs-mix-gla-train`) from ended sessions. Later sessions saw it (`4656a255` hit `MaxSpotInstanceCountExceeded` in `us-east-2c`; `ef6684ba` explicitly left it alone as "not mine") and never probed it for idleness, leaving it at `0%` GPU / `0.00` load for ~74.4 hours (`~$181` idle spend out of `~$237` total) until manually audited and terminated.

- **Change:** Added the pre-acquisition Spot audit and 30-minute idle-reclaim rule to `AGENTS.user.md` § GPU Spot workers and `topics/cloud-gpu.md` § Spot audit and 30-minute idle reclaim (graehl, 2026-12-14).

## 2026-12-16 — Silent owners and overlapping job names

Contributing-model: 6.3-Astra

The Dec 14 incident involved ended sessions. A busy owner can miss a
message while its worker sits idle. A second owner can also claim the
same job name during artifact recovery. Recheck before teardown and use
`--session` because `agentctl spot release --help` confirms that
`--all-sessions` releases a matching job across owners.
