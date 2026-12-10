# Long-run monitoring and completion

> Rules, protocols, and rationale for detachment, completion observers, waits, status reporting, and failure reconstruction.

Read this packet before launching a job expected to outlive the session,
waiting on, monitoring, or summarizing a long job, or reconstructing a
run-policy failure. `RUNS.md` is the router and wins on conflict.

## Binding rules

For launch or waiting, read Long-running commands and its applicable
subsections through Blocking waits. Natural pause run status applies to
status/handoff pauses; Failure postmortems applies to policy-failure
reconstruction.

### Long-running commands

For a generic command timeout, state the elapsed limit, show the exact command
and useful log tail, and ask whether to extend the timeout or change flags.
Builds and tests keep full output in a log; never discard upstream status behind
a bare `| tail`.

For `agentctl` monitoring, use native `wait`/`watch --timeout` and `--tail`.
Never wrap it in shell `timeout` or pipe it through `tail`: the pipeline can
report the wrong process status. A watch-window timeout returns 124 and leaves
the job running; `[agentctl-watch-timeout-v1]` distinguishes it from a payload
that itself exits 124.

#### Launch observation and completion observers

Run `agentctl start` in the foreground. Its default launch observation begins
only after dependency/resource waits and reproducibility checks pass and the
payload process is created, then returns an early terminal status during the
next five seconds; process-creation failure returns before the clock starts. A
failure also prints the log tail. `--launch-wait 0`
explicitly skips that window. Do not background `start`, locally or through
SSH; if immediate return from a deep queue is needed, use `--launch-wait 0` and
attach the explicit observer below.

Every run still live after `start` returns must have one completion observer:
something that starts a turn when the run ends, on success or failure. The
reported `completion_wake=armed` qualifies. When it is `unarmed`, start an
explicit `agentctl wait/watch` through the harness's tracked background
facility, the one that reports a background command's exit as a completion
event, and carry on with other work or end the turn. A shell `&`, passive PTY,
tmux pane, repeated `status`, or intention to check later is not an observer.
Only explicit wait/watch commands are candidates for backgrounding; never the
launch command itself. Where the harness has no such facility, the observer
is a blocking wait inside the turn (§ Blocking waits).

When a watched job ends or an awaited resource becomes available, consume the
result and launch or attach an already-approved successor in the same turn
before resting at a status update. A finished nonzero/unknown return code is
failure: inspect the log and report it.

#### Detach long runs from the session

A run expected to exceed about 15 minutes launches through detached
`agentctl start ... -- <cmd>` without `--watch`. Keep `start` foreground through
its bounded launch observation. Under YepAnywhere, `agentctl` automatically
places the wrapper in a transient systemd user service, outside the app-server
session cgroup; `--user-service` requests the same boundary elsewhere and
fails visibly when no user manager is available. `--no-user-service` is an
explicit downgrade to the process-session wrapper. Then rely on an armed
completion wake or attach a completion observer as above.
Short smokes and janitorial jobs may remain attached.

#### Waiting on jobs and other sessions' resources

The harness reports only the exit of commands it launched. A condition set by
another session's use of a resource (GPU memory, fleet capacity, a peer's path
claim, a new on-deck entry) reaches the agent only through a command that
exits when the condition holds. Use the `agentctl` wait verbs for these rather
than an agent-authored polling loop, run through the same tracked background
facility or blocking:

- `agentctl wait A B --timeout <t>` (or `A,B`) returns when all jobs reach the
  target, or at the first with `--any`. A job that already finished satisfies
  the wait at once, so waiting on a job that may have just ended is safe.
  `PROJECT:JOB` waits on another project's job on this machine
  (`agentctl wait draft:train-x`); `agentctl list --host` lists every
  project's jobs. `--heartbeat-gpu --gpu 0` adds GPU state to the status
  lines.
- `agentctl wait-gpu --gpu 0 --max-memory-used <MiB> --timeout <t>` waits for
  capacity independently of a job; choose the threshold from the successor's
  VRAM requirement and headroom.
- `agentctl fleet-watch` waits across local and remote workers
  (`topics/agentctl.md` § Fleet capacity watch).
- `agentctl wait-work` waits for a new launchable item.
- `agentctl clear <paths>` waits for a peer's path claim. A streamed peer
  notice is an observation point: the agent may pause the wait to converse,
  then resume or cancel it under `topics/agentctl.md` § Claim-clearance
  dialogue. The notice grants neither clearance nor user authorization.

Job completion and GPU readiness are different conditions: do not substitute
GPU-idle for a sidecar's terminal status, and watch a short sidecar by job
completion while another intended GPU job still runs.

Do not schedule model turns or status output to keep the prompt cache warm
during a wait. Jobs here run long enough that warming costs more than one
cold read: about ten warms break even, and every one after that is a loss.
Leave an unchanged healthy run alone until its observer fires; pull logs when
something needs diagnosis, not on a timer.

After an interrupted wait, timeout, or no-output poll, query
`agentctl status <job>` before saying the job is pending. Never claim a wait
remains live after its process resolved.

When nothing is waiting and GPU-fill/steward work is active, idle capacity is
the failure: launch an eligible useful or speculative job at low recorded
priority rather than entering an empty wait.

#### Blocking waits

A wait may also block in the foreground of the turn, which suits a short wait
whose result gates the very next action, and any harness without a tracked
background facility. The `agentctl` call carries its native `--timeout` and
the tool-call allowance sits slightly above it so `agentctl` regains control
first. Claude Code's ceiling is `BASH_MAX_TIMEOUT_MS=3540000` (59 minutes,
set in `~/keys.sh` and kept on YA's claude-provider env allowlist); its
two-minute Bash default otherwise kills a call that does not ask for more.
Codex has no such setting, so `agentctl --timeout` carries the bound alone.
A timeout with the job still healthy segments one logical wait: check state
and wait again.

A blocking wait lives only inside its turn. A final response ends it, so
before ending a turn with a run still live, confirm that a tracked observer
or armed wake survives the turn, and never report a wait as live otherwise.

#### Natural pause run status

At a natural pause in a project with run/GPU state, end with a fresh concise
run/GPU footer: active jobs or explicitly none, GPU use or idle, and whether
the known queue is exhausted. Always include `Pending GPU Jobs: ...`, using
`none known` when truthful. This observability footer does not weaken the
keep-busy rule.

#### Failure postmortems

When reconstructing a failure to follow run policy, cite the governing
_RUNS or AGENTS section and distinguish direct evidence from post-hoc inference.
Prefer section names and short exact phrases over vague summaries.
