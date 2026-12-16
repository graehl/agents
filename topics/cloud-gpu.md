# Cloud GPU dispatch (Colab, SkyPilot, and GCP/AWS Spot)

> Headless remote GPU and TPU execution from local or SSH hosts via SkyPilot
> (`sky`), Google Colab CLI (`colab`), `scripts/spot-acquire`, or serverless
> fallbacks, without browser-UI workflows.

Topic: `cloud-gpu`
Governs: running, smoking, or provisioning remote GPU/TPU work on Google Colab, GCP, or AWS, or invoking `sky` or `colab`

Read before running, smoking, or provisioning remote GPU or TPU work on Google
Colab, GCP, or AWS, or when invoking `sky` or `colab`. Local-accelerator runs on
the current host remain governed by [`RUNS.md`](../RUNS.md) and
[`_RUNS/resources.md`](../_RUNS/resources.md).

## Choosing the backend

- **SkyPilot (`sky`) on GCP Compute Engine Spot (`--infra gcp`) or AWS EC2 Spot
  (`--infra aws`)** — default for multi-hour training or evaluation, datasets
  above ~1–2 GB, or runs that must survive terminal disconnects and Spot
  preemptions. Gives real SSH/rsync (`ssh <cluster>`), object-store mounts
  (`gs://`, `s3://`), 60–91% Spot discounts, and automatic preemption recovery
  under `sky jobs launch`. GCP usage on the configured billing-linked project
  draws down active monthly Google Developer Program / AI Ultra cloud credits
  first. **Do not exceed the `$40/mo` free GCP credit (`$0` net-spend
  alert/limit on the billing account) (2026-11-27):** before launching any GCP
  job, estimate `spot_rate * max_hours + disk_and_storage` from SkyPilot's
  optimizer table, ask before launching if a run or campaign could push monthly
  GCP spend near or past `$40`, never leave stopped clusters or orphaned
  persistent disks/buckets accruing storage charges (`sky down`, not `sky stop`),
  and shift short GPU runs to Colab compute units (`colab usage`, separate pool)
  when conserving GCP credit. **Prefer GCP over paid AWS Spot while free credit
  remains:** include `gcp-credit --advisory` when reporting shared GPU
  capacity unless the requester skips GCP. `spot-acquire` does this by default, and
  do not skip GCP solely because of a naive price comparison against GCP A100s
  (always compare `RTXPRO6000:1` or `L4:1` on GCP). **Keep the credit's current
  view reliable
  (2026-12-04):** before a new GCP launch run
  `gcp-credit check --project PROJECT --reserve NAME --minutes N --max-cost USD`
  against the deployment project with the planned maximum including disks.
  Include provisioning time in the reservation. Restart an existing GCP cluster
  with `gcp-credit sky-start NAME --max-cost USD --minutes N`. Both paths
  rescan. The billing export can lag real spending. Rent GCP machines through `sky`, whose cluster history
  the estimate reads without any logging. A GCP machine rented any other way
  (`gcloud compute instances create`, the console) is logged when it starts,
  `gcp-credit rental <instance-name> --hourly <rate with disks>`, and again
  when it stops, `gcp-credit rental <instance-name> --ended`; logging the
  same instance again replaces its span, so log again whenever unsure
  (`helper-scripts.md` § gcp-credit).
- **Google Colab CLI (`colab`, `google-colab-cli`)** — default for fast (~20s
  spin-up), zero-quota-friction single-GPU or TPU probes, notebook execution,
  and short (<2h) scripts with small or public datasets. Avoid for multi-hour
  unattended training or multi-GB local uploads: `colab upload` streams over the
  chunked HTTP Jupyter Contents API, `/content` is wiped on stop/reclaim, and
  client-tethered WebSocket execution has hard 12–24h ceilings with no
  preemption recovery.
- **`scripts/spot-acquire`** — repo-native AWS Spot pool acquirer when raw
  configured AMI/subnet/security-group pools with explicit per-zone price caps
  are preferred, or when AWS credentials allow `ec2:RunInstances` without the
  `iam:GetInstanceProfile` permission SkyPilot requires.
- **Modal (`modal run --detach`)** — zero-quota serverless fallback when cloud
  GPU Spot quotas (`GPUS_ALL_REGIONS = 0` or regional capacity exhaustion) block
  VM allocation and Colab's runtime model is too fragile.

## Accelerator identifiers across tools

| Hardware | VRAM | SkyPilot (`accelerators:`) | GCP machine / slug | AWS family | `colab` flag |
|---|---|---:|---|---|---|
| RTX PRO 6000 Blackwell Server | 96 GB GDDR7 | `RTXPRO6000:1` | `g4-standard-*` (`nvidia-rtx-pro-6000`) | `g7e.*` | `--gpu G4` |
| H100 | 80 GB HBM3 | `H100:1` | `a3-highgpu-*` | `p5.*` | `--gpu H100` |
| A100 | 40 / 80 GB | `A100:1` / `A100-80GB:1` | `a2-highgpu-*` / `a2-ultragpu-*` | `p4d.*` / `p4de.*` | `--gpu A100` |
| L4 | 24 GB | `L4:1` | `g2-standard-*` | `g6.*` | `--gpu L4` |
| A10G / L40S | 24 / 48 GB | `A10G:1` / `L40S:1` | — | `g5.*` / `g6e.*` | — |
| T4 | 16 GB | `T4:1` | `n1-*` + `nvidia-tesla-t4` | `g4dn.*` | `--gpu T4` |
| Cloud TPU | — | `tpu-v5litepod-*` / `tpu-v6e-*` | Cloud TPU | — | `--tpu v5e1` / `v6e1` |

Watch two `colab` gotchas: an unrecognized `--gpu` string silently falls back to
`A100` (then usually 400s on entitlement), and a `400` on `colab new`/`run`
means missing tier entitlement or regional capacity—fall back to `--gpu L4`,
`--gpu T4`, or CPU.

## SkyPilot (`sky`) rules and failure guards

- **Install (`Python <= 3.13` + `pip` required):** SkyPilot rejects Python 3.14+
  and needs `pip` inside its tool venv to build remote setup wheels:
  `uv tool install --python 3.12 --with pip "skypilot[aws,gcp]"`.
- **Pin string `project_id` in `~/.sky/config.yaml`, never a numeric project
  number:** if `gcloud` holds a numeric project number, SkyPilot parses it as a
  YAML `int` and crashes during provisioning with
  `TypeError: 'int' object is not iterable`. Client `--config workspaces...`
  overrides are ignored by the local API server; write `~/.sky/config.yaml` on
  the host (`workspaces.default.gcp.project_id: <project-id>`) and set
  `gcloud config set project <project-id>`.
- **Fresh GCP project preflight & known `graehl-auth` quotas (verified 2026-12-05):**
  `sky check gcp` calls Cloud Resource Manager before its own API auto-enable
  loop. On a new project, enable once:
  `gcloud services enable cloudresourcemanager.googleapis.com serviceusage.googleapis.com iam.googleapis.com compute.googleapis.com --project <project-id>`.
  New GCP projects also default to `GPUS_ALL_REGIONS = 0` until a quota increase
  is approved; verify quota before assuming a GCP GPU will allocate. On the
  current `graehl-auth` project:
  - **`GPUS_ALL_REGIONS = 1` globally** — run **at most one** GCP GPU cluster at
    a time (`sky status` before launching); launching a second concurrent GPU
    cluster fails on quota.
  - **`A100` / `A100-80GB` Spot quota = `0`** — never list `A100` in GCP
    `accelerators:` (it wastes minutes cycling through dead regions).
  - **Working GCP Spot tiers:** **`RTXPRO6000:1`** (`g4-standard-48`, 96 GB
    Blackwell, 48 vCPU, 180 GB RAM, `~$1.23–$2.09/hr` Spot) for heavy/large-VRAM
    jobs and **`L4:1`** (`g2-standard-4`/`8`, 24 GB, `~$0.30–$0.39/hr` Spot) for
    small/medium jobs. US zones frequently stock out; let SkyPilot auto-failover
    across regions (`--infra gcp`, without pinning one US zone).
- **Never run on SkyPilot's default GCP `miniconda3` Python 3.10 or bare `pip install`:**
  SkyPilot's default GCP GPU image puts `/home/gcpuser/miniconda3/bin/python`
  (**Python 3.10**) on `PATH`, which breaks Python 3.11+ stdlib (e.g.
  `hashlib.file_digest`) and silently drifts from local Python 3.12 / PyTorch /
  Transformers pins. Always create a **pinned Python 3.12 `uv` venv** in `setup:`
  (never compile `flash-attn` / full Pixi from source on ephemeral Spot VMs; use
  binary wheels with `--extra-index-url https://download.pytorch.org/whl/cu130
  --index-strategy unsafe-best-match`, or the project's pinned bootstrap such as
  `~/draft/scripts/gcp/setup-env.sh`), activate it in `run:`, and smoke-check
  `sys.version_info[:2] == (3, 12)` and `torch.cuda.is_available()`. For audio/ASR
  workloads, install `libsndfile1` and `ffmpeg` via `apt-get` in `setup:`.
- **Blackwell runtime env (`g4-standard-*` / `RTXPRO6000`):** export
  `DISABLE_ADDMM_CUDA_LT=1` (prevents cuBLASLt `CUBLAS_STATUS_NOT_INITIALIZED`
  on odd-width matmuls, same as AWS `g7e.*`) and
  `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` in `run:`.
- **Daemon `PATH` and config reload:** SkyPilot's `google.auth` spawns `gcloud`
  to read project state. Symlink `gcloud` and `gsutil` into `~/.local/bin` (not
  only `~/.bashrc`/`~/.profile`) so non-login shells and the `sky api` daemon
  never report `GCP: disabled`. After any `PATH` change or edit to
  `~/.sky/config.yaml`, restart with `sky api stop && sky api start` (stale API
  server config causes `InvalidSkyPilotConfigError: Failed to override the
  SkyPilot config on API server`).
- **Current CLI flags & teardown guard:** Use `sky gpus list --infra gcp` (not
  deprecated `sky show-gpus --cloud gcp`). Always pass `-i <mins> --down` (e.g.
  `-i 5 --down`) on ephemeral `sky launch` so a crashed script or forgotten
  cluster cannot leak credit.
- **AWS host IAM role trap:** an EC2 workstation's instance profile (e.g. a
  storage-only role) can pass `sky check aws` yet fail `sky launch --infra aws`
  with `AccessDenied` on `iam:GetInstanceProfile` (`skypilot-v1`). Verify with a
  cheap `--down` smoke or configure static launcher credentials (`aws configure`)
  before planning AWS Spot runs; static credentials are also required whenever
  mixing AWS and GCP in one workflow.
- **Execution modes:**
  - *Managed Spot jobs (hours-long training):* `sky jobs launch -n <name> -d task.yaml`
    with `use_spot: true` and periodic checkpointing + `--resume` against a
    mounted `gs://` or `s3://` bucket so preemptions auto-recover across zones.
    Monitor via `sky jobs queue` and `sky jobs logs <name>`.
  - *Single ephemeral runs:* `sky launch -c <name> --infra gcp -i 0 --down -y task.yaml`
    (auto-tears down on completion; still run `sky down -y <name>` if you want
    immediate deletion without waiting out the 1-minute idle grace window).

## Google Colab CLI (`colab`) rules and failure guards

- **Headless Linux install (interpreter + keyring):** install against system
  `/usr/bin/python3` (so sandboxed `--help` checks do not fail on unmounted
  conda interpreters) and include `keyrings.alt` so headless hosts without an
  unlocked D-Bus SecretService persist OAuth refresh tokens automatically in
  `PlaintextKeyring` instead of `fail.Keyring` (which otherwise forces
  re-authentication on every command):
  `uv tool install --force --python /usr/bin/python3 --with keyrings.alt google-colab-cli`.
- **CLI auth vs in-VM auth:** default `--auth=oauth2` caches a copy-paste token
  once via `colab sessions` (verify with `colab whoami` and `colab usage`). If
  using `--auth=adc`, `gcloud auth application-default login` must include all
  four scopes (`openid`, `cloud-platform`, `userinfo.email`, `colaboratory`) and
  appear *before* the subcommand (`colab --auth=adc ...`). Never suggest
  `colab auth` to fix CLI 401/403s—`colab auth` injects VM-side GCP credentials
  inside an already-running kernel.
- **One-shot vs persistent kernel:**
  - *Ephemeral one-shot:* `colab run --gpu T4 -s <name> script.py [args...]`
    allocates a VM, streams script stdout (CLI status goes to stderr),
    propagates exit codes, and tears down the VM even on failure.
  - *Stateful multi-step session:* `colab new -s <name> --gpu L4`,
    `colab install -s <name> ...`, `colab exec -s <name> -f step.py`,
    `colab ssh -s <name> -- 'nvidia-smi' </dev/null`,
    `colab download -s <name> /content/out.pt ./out.pt`,
    `colab log -s <name> -o run.ipynb`, then **`colab stop -s <name>`**.
    Imports and GPU tensors persist across `colab exec` calls until `stop` or
    `restart-kernel`.
- **Ban interactive TTY subcommands in agent sessions:** never invoke bare
  `colab repl` (without piped stdin), bare `colab ssh` (without `-- <cmd>`,
  which also allocates a billable runtime if none exists), `colab auth`, or
  `colab drivemount` from an agent—they block waiting on `/dev/tty`.

## Data movement and Google Drive

- **Default to `rsync`/`scp` and cloud buckets over Google Drive:**
  - *SkyPilot:* `workdir: .` rsyncs code automatically, `sky launch` writes an
    `ssh <cluster>` host entry into `~/.ssh/config` so ordinary
    `rsync -avP ./data/ <cluster>:/data/` and `scp` work directly from this
    host, and `file_mounts` mounts `gs://` or `s3://` buckets natively. Keep
    compute in the same cloud as large datasets to avoid ~$0.09/GB cross-cloud
    egress.
  - *Colab:* `colab exec -f script.py` sends local code with no upload step; use
    `colab upload`/`colab download` for small artifacts, or `gs://` / `scp` over
    `colab ssh` for larger transfers from this host.
- **Warning — never `rsync -aL` a whole Hugging Face `models--*` cache dir:**
  HF hub caches store weights once in `blobs/` and symlink them from
  `snapshots/<rev>/`. Running `rsync -aL` on the parent `models--*` directory
  dereferences every snapshot symlink *and* copies `blobs/`, doubling transfer
  and disk usage (which can silently fill a worker's root volume). Either copy
  with plain `rsync -a` (preserving relative symlinks when copying the full
  `models--*` tree) or `rsync -aL` **only** the single `snapshots/<rev>/`
  directory onto large NVMe scratch (`/opt/dlami/nvme` or `/scratch`).
- **Avoid `colab drivemount` in automated workflows:** `drivemount` mounts the
  user's *entire* `My Drive` (Google's `dfs_ephemeral` OAuth flow has no
  native single-subfolder scope; `drive.file` only sees app-created files),
  throttles heavily on small-file I/O, and requires a human browser click + TTY
  Enter on *every* new Colab VM.
- **If a single Google Drive subfolder is explicitly required:** create a
  dedicated GCP service account, share *only* that Drive folder with the service
  account's email, and access it via the Drive API or `rclone` (or scope user
  `rclone` with `--drive-root-folder-id <folder-id>`), rather than mounting all
  of `My Drive`.

## Cross-session Spot GPU sharing and priority (2026-12-09)

Single sessions already reuse a warm Spot worker across their own sequential queue. To share warm Spot workers **across concurrent sessions** without cold-start churn or premature teardown, use `agentctl spot` (registry at `~/.agentctl/spot/workers.json`, flock-guarded):

- **Register on bring-up:** `agentctl spot register <id> --provider aws|gcp --region <R> --type <T> --gpus <N> --vram-gib 96 --price-hr <P> --access "<ssh/ssm/sky>" --priority normal [--caches draft,hf]`
- On a Spot request, report `agentctl spot list --text` across sessions and regions, including full GPUs, free GiB on partially leased GPUs, jobs and preferences. `scripts/spot-acquire` prints the registry to stderr before its first AWS request. For raw AWS or SkyPilot requests, run the listing separately. Use `--min-free-vram <GiB>` for a subsequent fit check.
- Lease with `agentctl spot lease <id> --job <name> --vram-gib <GiB> [--aloneness 0..1] [--urgency 0..1] [--eta 45m]`. Ordinary jobs pack onto shared GPUs when space and headroom permit.
- **Refcounted teardown & proactive peer handover (graehl, 2026-12-09):** Never leave a finished Spot worker billing idle while waiting for the user to bridge a handover or confirm teardown. When your work on a worker ends and no other session currently holds a lease:
  1. **Locate and message sibling sessions directly:** inspect `agentctl others`, `agentctl spot list`, and (when Yep Anywhere `/v0/me` grants `peerAccess: true`) active sibling sessions in the same project to find GPU-bound peers. Message likely candidates directly with `worker_id`, SSH access, free VRAM, warm caches, and hourly price, asking them to take a lease (`agentctl spot lease`) and take over responsibility for tearing the worker down when done.
  2. **Hand off teardown responsibility or tear down:** never drop your lease and leave the worker running with no owner. Once a peer takes a lease and agrees to handle teardown, release yours (`agentctl spot release <id> --job <name>`). If nobody claims the worker within ~10–15 min—and no explicit keep-alive directive forbids teardown—terminate the cloud instance and run `agentctl spot terminate <id>`.
  3. **Last resort under an explicit keep-alive:** if the user explicitly asked to keep the host alive for handover and no sibling session responds within ~10–15 min, rather than burning cloud spend at 0% GPU utilization, keep the GPUs productive on safe, non-conflicting high-value project backlog (e.g., `on-deck/` or clear research-program backlog) with low-priority `normal` leases that yield immediately when a sibling claims the host, and alert the user.
- **Priority & co-location policy:**
  - **Default `priority=normal` (throughput-first):** wall-time latency is rarely critical; accepting up to ~40% slowdown to co-locate another job in free GPU VRAM (or extend a warm worker's lifetime) is preferred over paying 10–25 min of cold-start bootstrap + data staging on a new Spot launch.
  - A tight benchmark uses `--aloneness 1` even at ordinary urgency. Set `--priority deadline` for an explicit wall-time deadline and give the reason in `--deadline-note`. `exclusive` and `deadline` express maximum aloneness and urgency respectively. Both permit sharing when necessary. Check the selected GPU’s other leases before interpreting benchmark timings. A deadline owner can lease the full GPU to reserve headroom.
- **Reuse-vs-launch heuristic:** prefer reusing or extending a warm worker whenever (1) an idle GPU or `priority=normal` VRAM slot fits with `≥ 8 GiB` headroom, (2) a GPU on it frees within `< 20 min`, or (3) it already holds warm caches (`~/draft`, HF weights, dataset slice).

### Spot audit and 30-minute idle reclaim (graehl, 2026-12-14)

Before acquiring new Spot capacity (or when hitting a Spot quota limit), audit all running Spot workers—not just the local registry—so orphaned or stale-leased boxes are reclaimed instead of billing idle:

1. **Inventory both sources:** check `agentctl spot list` **and** live cloud Spot instances owned by `graehl` across usable regions (AWS EC2 `instance-lifecycle=spot` with `owner=graehl`; `sky status` when GCP is in use) so unregistered workers are caught.
2. **Quick idleness probe** on each running worker (SSH/SSM): inspect GPU utilization/VRAM (`nvidia-smi`), active compute/transfer jobs (`uptime`, `ps`, `tmux`/`screen`), and latest work-directory file modification time.
3. **30-minute idle threshold → take ownership:** a Spot worker is reclaimable when GPU utilization is `0%` (`0 MiB` compute VRAM), no active training/eval/transfer process is running, the latest work-dir write is `≥ 30 min` old, and you have verified that every owning session (including every lease holder) is inactive. Neither silence nor absence from a local `agentctl others` listing establishes inactivity. If ownership is uncertain, leave the worker and leases intact until resolved.
   - **Preserve artifacts first:** check whether the worker's run artifacts/checkpoints are already local; if not, `rsync` them back (e.g., to `.scratch/<worker-id>-recovered/`) and note the path.
   - **Reuse or terminate:** recheck ownership and leases before acting. Never release another session’s active lease or terminate a worker while one remains. Release only stale leases (`agentctl spot release <id> --job <job> --session <stale-owner-id> --immediate`), then either register/lease the worker for your job or terminate the cloud instance and run `agentctl spot terminate <id>`.
   - Do not leave an idle Spot worker running merely because another session launched it or left a stale lease.

## `agy` execution, permissions, and teardown verification

- Keep `colab ...` and `sky ...` invocations prefix-direct (avoid `env VAR=...`
  or subshell wrappers unless `~/local.sh` is required to repair `PATH`) so
  `agy` `/permissions` allow rules (`command(colab)`, `command(sky)`) match
  every subcommand cleanly. Both tools write state outside the workspace
  (`~/.config/colab-cli/`, `~/.sky/`) and require unsandboxed network access.
- Before ending any turn sequence that provisioned remote compute—unless the
  user explicitly asked to leave a named session or detached `sky jobs` run
  alive—verify zero leaked resources with `colab sessions` and/or `sky status`.
