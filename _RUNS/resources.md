# Run resources and launch authority

> Guidance and rationale for GPU-visible Python, storage preflight, capacity use,
> on-deck fillers, and routine run-operation authority.

Read this packet before implementing, repeating, or scaling ML training,
evaluation or decoding, before testing accelerator visibility or allocating
GPU capacity, before a run with a nontrivial storage
footprint, or before launching an on-deck filler. `RUNS.md` is the router and
wins on conflict.

## Practice

Read ML execution readiness for ML implementation, repeats and scaling;
GPU access and utilization for accelerator work, Storage preflight and
Scratch for substantial writes, On-deck GPU fillers for queue tending, and
Routine run-operation authority for authorized run plumbing. Conditions may
overlap; a CPU storage job does not activate GPU configuration.

### ML execution readiness

After a new run passes a cheap smoke, consider a fresh review call on the
commits supporting that run before scaling. If the smoke itself is costly,
consider review before it. Give a fresh-context reviewer
the goal, commit range (including dependencies), full launch configuration
and available smoke evidence. Ask what could invalidate the scaled run
despite a passing smoke. Verify findings and repeat affected checks after fixes.
This is optional, with no sign-off or change to periodic review coverage.

A bounded first correctness probe may use a simple implementation. Before the
second substantive run, a larger budget, or fan-out across languages, domains
or models, reconsider the plan at its new scale: what decision will the runs
buy, could a cheaper experiment decide it, and which implementation work pays
back over the remaining campaign? Apply `_RESEARCH/judgment.md` § Experiment
order for model development for selection. Make the shared training/evaluation
path efficient enough for the proposed work; a completed smoke or a quality
gain alone does not establish readiness. Inspect the real execution path and
reuse established project facilities.

For every greedy, sampled or beam decode, verify the applicable basics:
efficient scheduling with source-order restoration for offline inputs
(length sorting/bucketing for static batches is usually sufficient; reserve
continuous/in-flight batching for sustained high-volume queues with wide
length variance—see `~/agents/topics/ml-model-development.md` § Quality,
experiment order, and execution);
actual batching across examples and live beam hypotheses; incremental KV
state reuse and shared-prefix prefill reuse; and reuse of unchanged encoder
outputs, logits or scores across compatible comparisons. Beam width is not
batch size, a Python loop of GPU calls is not batched execution, and a score
memo is not proof that the model avoids repeated prefix computation. Inspect
cache identity, invalidation and branch-state handling; record unsupported or
inapplicable mechanisms and the concrete alternative rather than silently
omitting them. Online latency/order constraints may justify different
scheduling. Training gets the same attention to padding, data loading and
repeated evaluation overhead without changing its intended sampling law.

Run a bounded representative pilot through that path, including long inputs
and partial batches. Check output/score correspondence, actual batch occupancy,
cache reuse or recomputation, wall time, memory and projected total cost;
compare task quality when numerical regrouping can alter decoding. Use the
existing run record for these receipts and the enabled settings. A flag or
backend capability is not evidence that this caller uses it. Fix avoidable
serial work or recomputation before adopting that path for repetition or
fan-out when the improvement pays back over the planned work. A deliberately
serial latency measurement remains valid when that is the named question.
Reuse valid receipts until code, configuration or workload changes invalidate
them; this is not a mandate to optimize every possible kernel.

Keep GPUs doing useful work while developing improvements. For already-paid
capacity without usage-based power charges, idling it saves no compute rent.
Compare continuing the current run with developing, validating and restarting
or resuming on the improved path, crediting progress made during development
and including lost progress, startup and contention costs. Cancel/relaunch
when that finishes the useful work sooner or buys more value within the same
budget; otherwise finish and improve subsequent runs. Record a simple estimate
in the run note and revise it from pilot timing. Already-spent compute is sunk;
remaining useful work and opportunity cost decide. Preserve required outputs
and source isolation while developing beside a live run.

### GPU access for Python ML commands

Use GPU visibility when testing accelerator behavior. A sandboxed detection
failure alone cannot establish that the host lacks a GPU. Keep CPU-only
inspection and help paths independent of GPU access where possible.

Check live use and queued leases with `nvidia-smi` and
`agentctl list --host --live` before allocation. Preserve the project's
allocator settings unless diagnosing a measured problem such as fragmentation.
Record deviations that could affect timing or memory comparisons.

### Storage preflight

Before a run likely to write substantial outputs, checkpoints, cache entries,
or temporary files, estimate what it will write and check free space on every
filesystem it will use. Include output, model/data cache, checkpoint, and temp
mounts rather than checking only the working directory. Resolve insufficient
space before launch; remove only artifacts known to be stale under the normal
deletion and shared-worktree rules. A remote worker also follows its project's
host/storage runbook.
Account for transient peaks such as old and new checkpoints coexisting, and
record a material capacity assumption when the launch depends on it.

### Scratch holds only regenerable bytes

A host's fast scratch tier — `/scratch`, instance-store NVMe, or the project's
named equivalent — is a high-performance `/tmp` that happens to survive reboot.
Presume that evicting anything on it to reclaim space is reasonable, and that
nothing on it survives host replacement. Only efficiently regenerable bytes
belong there: caches, model and package downloads, intermediates, and
performance replicas.

Scratch may still be the landing zone for an expensive or unreproducible write
when the fast path is what makes the run practical. Relocating that artifact to
durable storage is then part of the run, not later cleanup: move it out before
calling the run complete, and refer to it at the durable path from then on.

A replica may stay on scratch for speed after the durable copy exists. Cite the
durable home rather than the replica, so the reference still resolves once the
replica is evicted.

### GPU utilization and parallelism policy

Keep useful work moving within the user's scope and budget. For a fully
idle local or already-running Spot GPU, apply the speculative follow-up
guidance in `topics/ml-model-development.md`. Compare the opportunity with
on-deck work and advertise intent before launch.

- Co-locate independent work when it improves useful throughput. Check
  sustained utilization, peak memory with headroom, other bottlenecks,
  urgency and isolation of inputs and outputs. Free VRAM alone says little
  about throughput. Keep timing baselines isolated.
- Verify progress from the first expected payload signals (logs, steps or
  device activity). A PID alone cannot distinguish startup from a stall.
- Gate chained GPU successors by observed VRAM release rather than a fixed
  sleep; workers may retain memory after the parent exits.
- When another session or project may launch on the same GPU, launch with
  `agentctl start --gpu-lease <VRAM needed> ...`. The amount is a share
  (`50%`) or a size (`24G`), taken from a prior run's `vram_peak=` plus
  headroom. The run then queues until that much is uncommitted, instead of
  colliding with a peer's run that hasn't allocated yet. Leases are
  advisory: they order cooperating `--gpu-lease` launches and cap
  nothing. Size the lease to the real need, because an undersized lease
  still lets the payload exhaust VRAM. `agentctl list --live` shows each
  run's `lease=` and `vram_max10m=` (recent peak), plus each GPU's
  `leased=`/`uncommitted=`; `list --host` shows every project's runs. Add
  `--gpu-sample 5` for a denser, slower reading before a tight fit. Contract: `topics/agentctl.md` § GPU use
  and VRAM leases.
- When a run finishes, promptly report its headline result, key metrics, and
  one or two useful output comparisons.
- For authorized free-credit overflow (GCP or Colab), check current
  eligibility, remaining credit, projected cost and automatic teardown
  before launch. Apply the account limits in `topics/cloud-gpu.md` even
  when the provider shows more credit.

#### On-deck GPU fillers

`on-deck/` is an optional guarded queue of single-step fillers; its contract is
`topics/on-deck.md`. The queue answers what should run next, while `.agentctl/`
records what is running. `/steward` performs one fill-until-full pass;
`/rep steward` repeatedly services it. An absent queue is a no-op.

A steward may launch an eligible entry without confirmation when its guard
passes, its skip condition is false, and its cost is within steward autonomy.
Preempt a lower-priority filler only when the saved time justifies lost work and
the stop is safe.

### Routine run-operation authority

Routine, reversible plumbing needed for an already-approved run—GPU access,
project edits, shell execution, logging, and stopping processes launched by this
session—is authorized. This does not broaden the task: global big-effect,
shared-worktree, secrecy, and destructive-action gates still govern. After a
sidebar, resume the agreed run step unless the sidebar changed the plan; ask
only when the remaining alternatives materially differ.
