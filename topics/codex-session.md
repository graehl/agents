# Codex session mechanics

> Recover a real Codex session identity and preserve owned work across waits
> without loading rare recovery and run mechanics into every task.

Topic: `codex-session`
Governs: recovering Codex session identity or waiting on owned jobs under Codex

`AGENTS.codex.md` routes the matching section at identity-recovery and owned-job
boundaries. Shared registration semantics belong in `agentctl.md`; run policy
belongs in `RUNS.md` and its packets. Higher-priority tool limits still govern
which wait durations the current harness can actually use.

## Identity recovery

Use the real resumable id, not a personal tag. The `~/bin/codex` wrapper exports
`AGENTCTL_SESSION_ID` from positional `codex resume <id>`; when absent,
`agentctl` can walk process ancestors for it. `AGENTCTL_NO_PROC_SESSION_ID`
disables that fallback. A present launcher id already supplies the answer.

Only after the normal environment/process routes fail, use available evidence
to establish this session's id. Recovery is open-ended, not a fixed sequence.
Useful clues include rollout files under `~/.codex/sessions/` (first-line
`session_meta.payload.id` and cwd), launch time, process state, and distinctive
conversation content. Recency or an absent active entry can rank candidates;
neither proves identity when fresh or resumed peers share the cwd.

Set `AGENTCTL_SESSION_ID` to the recovered id and call `agentctl active` in the
same Bash invocation; agent-set environment does not persist across tool
calls. If recovery remains ambiguous, report the specific missing evidence
instead of registering a false identity. An invented id leaves an orphaned
live-peer entry when a later shell or resume supplies the real one.

## Job ownership and waits

Do not assume native Codex will start another turn after a final response.
Before a final response with owned work still running or queued, confirm a
completion observer that will start a turn: `agentctl start` reported
`completion_wake=armed`, or another wake you verified for this job. A
launcher's completion-wake facility being available does not establish that a
wake is armed for this job. Without one, consume the work and the successor
decisions you own inside the turn, blocking on `agentctl wait`/`watch` under
`_RUNS/monitoring.md` § Blocking waits. Explicit user deferral is the
exception.

After compaction, re-verify job state and continue; compaction does not clear
the obligation. A completed job still needs its result consumed.

Waits carry no cache-warming cadence: do not shorten an observer or schedule
model continuation to keep the prompt cache warm
(`_RUNS/monitoring.md` § Waiting on jobs and other sessions' resources).

A tool's `yield_time_ms` controls one call's blocking interval; it does not set
`agentctl wait --timeout`. Continue the same live terminal `session_id` with
`write_stdin`, or the same still-running orchestration `cell_id` with
`functions.wait`, rather than launching a series of short-lived observers.
`--poll` checks job state; `--heartbeat` prints status; neither sets observer
lifetime. Consume a terminal result instead of reusing its handle.
