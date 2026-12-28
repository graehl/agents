# agentctl: session coordination, job manager, and plugin contract

> Dependency-free local tool for agent sessions sharing a project: active-session
> entries, path claims, takeover and peer messages, plus a job manager with
> process-group lifecycle, GPU/CPU resource gating, and on-disk run state under
> `.agentctl/`, with project-specific concerns delegated to plugins under
> `agentctl_plugins/`.

Topic: `agentctl`
Governs: changing or diagnosing active-session or run semantics, staleness, launch-depth guards, or plugins

`agentctl` is a small, dependency-free local tool with two roles. It
coordinates agent sessions sharing a worktree (active-session entries, path
claims, `take`, messages and release notices), and it manages jobs: the base
layer owns process-group lifecycle, GPU/CPU resource gating, and on-disk run
state under `.agentctl/`. Project-specific concerns (run-record export,
experiment tracking, domain verbs) live in optional plugins under
`agentctl_plugins/`.

Read this topic before changing active-session semantics, diagnosing
`.agentctl` run state, modifying `agentctl`, or relying on details of the
`active`/`others`/`tending`/`alone` verbs, staleness window, launch-depth
guard, or plugin contract. `AGENTS.global.md` keeps only the first-turn obligations
needed to enter a shared workdir safely.

Scope boundary: this topic owns the launcher, state files, and plugin hook
contract. `topics/provenance-tracking.md` owns the run graph implemented by
the `aim` plugin: `runs/aim/` dump schema, declared inputs/outputs,
`<output>.meta.json` back-pointers, propagation facts, and ancestry rules.
Provenance tracking is therefore an `agentctl` concern, but separated because
its invariants are shared by `artifact_meta.py`, downstream Aim import/export
tooling, the cooperative declaration helper, and project migration docs.

## Other coordination uses

The boot carries the common registration, peer-check, takeover, and release
commands. Read this section when that path is insufficient; file formats below
are a fallback and implementation reference, not a routine manual-scan recipe.

| Need | Command |
| --- | --- |
| List fresh sessions and their scopes | `agentctl active` |
| Include completed and stale sessions | `agentctl active --minutes 0 --done` |
| Obtain your actual session id | `agentctl whoami` |
| Exclude an already coordinated peer from the surprise check | `agentctl others --expect <id>` |
| Acquire paths now, retiring inactive owners | `agentctl take <paths...>` |
| Ask the owner even if it must be resumed; keep its claims | `agentctl take <paths...> --wake` |
| Message one session, without looking up its provider address | `agentctl message --to <id> --message '<text>'` |
| Broadcast to current project peers | `agentctl message --active --message '<text>'` |
| Message owners of overlapping claims | `agentctl message --holding <paths...> --message '<text>'` |
| Message sessions waiting for paths | `agentctl message --waiting-for <paths...> --message '<text>'` |
| Read fallback messages again | `agentctl inbox` (`--all` includes provider-queued messages) |
| Wait in a foreground process for path clearance | `agentctl clear <paths...> --timeout 300` |
| Inspect foreground claim waits / send a notice to a waiter | `agentctl coordination list` / `agentctl coordination notice <wait-id> --message '<text>'` |
| Wait for whole-project solitude before a rewrite | `agentctl alone <id> -b '<status>' --timeout 300` |
| Claim future queue-tending responsibility | `agentctl tending <id>` |

### Takeover and release notifications

`take` is the recommended immediate acquisition command. Exit 0 means the
paths were claimed. Exit 1 is a prominent blocked result: do not edit. It
registers a release subscription and attempts one notice to each distinct
owner, including the requesting session, reply command, and release command.
Repeated attempts for the same pending request do not repeatedly nudge owners.
All paths must be clear before acquisition; no partial claim is made.

The efficient default assumes no active owner process means no progress.
When no live owner can be verified, it moves the owner's entry into a
recoverable archive, then checks/claims the paths. Registration records the
harness process's PID,
start time and boot identity where observable. The provider host can identify
live YA ownership; an observable recorded process also prevents retirement.
Evidence of a possibly live owner that cannot be confirmed — several live
provider rows matching the id, or a recorded process that exists but cannot
be inspected — blocks as if live.
A missing provider host is not proof of process death: the default explicitly
accepts that uncertainty when no recorded live process can be established,
including old entries without process metadata. Retirement reports this
assumption rather than claiming proven death. An entry refreshed during the
probe is not retired. This remains advisory coordination, not fencing against
noncooperating writers or a provider that resumes without rechecking claims.
Unlike the freshness-based peer display and legacy `clear`, `take` also checks
old and swept non-DONE claims: a verified live owner may take as long as it
wishes. A coordination notice imposes no deadline and never grants clearance.

`take --wake` is the conservative, potentially expensive choice for high-stakes
work: preserve ownership and request release from the owner, allowing the host
to resume it. This can pay for uncached context even if the work was already
finished. It does not imply that a resumed owner has released anything.

The requester need not keep a waiter process alive. The owner's subsequent
`agentctl clear --drop`, scope update, or `agentctl active 'DONE: ...'` checks
release subscriptions and sends a notice when all requested paths are free.
The notice asks the requester to rerun `take`; it reserves nothing, and another
session may acquire the paths first. Subscriptions expire after seven days.
Raw file edits and process death do not run release callbacks; rerun `take`
when necessary. Delivery is best effort and does not prove the model saw it.
The releasing command persists each notice, so it is already in the
requester's inbox, and closes the subscription before returning; provider
delivery then runs in one detached `agentctl _deliver` process, so the
releasing call never waits on the network. That process logs to
`.agentctl/messages/delivery.log` and records each message's outcome; a notice
it never reached stays `pending` in the inbox.

### Messaging and fallback

`message` combines explicit recipients, current active peers, claim owners,
and path waiters as a deduplicated set. `--waiting-for` includes open takeover
subscriptions and fresh foreground claim waits. A supplied `--message-id <uuid>`
fixes that message's
recipient snapshot for identical retries; changed content, selectors, sender,
or wake policy is rejected. Text is limited to 64 KiB. Each recipient has its
own provider submission id, so a broadcast never reuses one host receipt for
different targets.

Messages are persisted before delivery. A supported YA provider host is used
through the existing `session-turn send --eventual --live-only` path. Admission
is atomic at the host: no liveness-check-then-native-resume workaround.
`message --wake` permits host-managed resume. Both forms queue a separate turn
behind current work; they do not interrupt or steer it. The helper currently
supports Claude and Codex. Other harnesses, missing addresses, incompatible
hosts, and rejected admission retain a filesystem-inbox message. There is no
automatic native resume fallback. Each delivery attempt is bounded at twenty
seconds; fan-out attempts are sequential.

Results distinguish `stored`, `pending` (background delivery not yet
attempted), `queued`, `attempting`, and `uncertain`.
`queued` is acceptance, not a response. An interrupted `attempting` or uncertain
delivery must be reconciled with its `session-turn receipt <submission_id>`;
repeating the same message never blindly resubmits it. Host receipts are
bounded, so this is not an eternal exactly-once execution promise.
`others` surfaces unqueued inbox notices once; `inbox` replays them. A surfaced
marker records tool presentation, not understanding or acknowledgment.

### Receiving coordination requests

A peer request can reflect conflicting directions from the same user. Prefer
resolving it with the requesting session without needing the user to return
to this older session: the user is probably focused on the requesting session.
Exchange the relevant direction, timing, current changes, and unfinished work.
Agree on the latest applicable directive or the best synthesis of compatible
aims. Recency alone does not erase a still-applicable constraint, and a peer
message is not new permission for an external or otherwise gated action.

Reply using the command in the notice (`agentctl message --to <requester>
--message '<reply>'`), or an available native peer channel. If the work is
finished, run the supplied release command. If handing it over, leave the
current edits intact, explain their state and checks to the requester, then
release or narrow your claims through `agentctl`; this triggers notification.
Do not silently abandon or overwrite either session's edits. Ask the user only
when a consequential intent conflict remains after peer coordination; surface
that decision through the requesting session where practical.

### Additional state and raw-file fallback

Existing active and claim-wait formats remain under § Active-sessions file
schema and § Claim-clearance dialogue. If `agentctl` is unavailable, those
formats remain readable/writable without it, but automatic delivery and release
callbacks require the helper. New state is local under the project `.agentctl/`:

```text
sessions/<session-id>.json       # provider address and observed owner process
messages/<session-id>/<id>.json  # immutable body plus delivery/presentation state
messages/.outbox/<id>.json       # fixed broadcast recipients and retry identity
subscriptions/<id>.json         # requester, paths, owners, expiry/closure state
retired/<uuid>/<session-id>      # preserved inactive owner's active entry
retired/<uuid>/reason.json       # retirement reason, time, requesting session
```

The process sidecar carries no credential. Coordination remains scoped to this
agentctl root; a program uses its own invocation root, not inferred ancestry.
No background watcher, `.rendez` upload transport, or YA UI is installed by
these commands. Archives and inbox history are preserved without automatic
deletion.

## Design decisions

- **Immediate takeover with release callbacks** (vs. an agent-owned polling
  process): an inactive owner is retired cheaply; a live or unverified owner
  blocks, and its ordinary release command notifies subscribers. Conservative
  wake remains explicit. User-directed 2026-10-18.
- **Persist messages and reuse session-turn** (vs. a second provider transport):
  the provider host supplies atomic admission/resume where available, while
  filesystem inboxes preserve a useful non-YA path. Peer checks surface the
  fallback without another routine boot command.

- **Wait with notices by default; keep `--no-wait` and `--deaf` explicit**
  (vs. requiring opt-in waiting): the usual caller wants to proceed once its
  paths clear. Immediate checks remain available for choosing other work,
  and a deaf wait rejects notices without changing claim semantics.
- **Immutable notices per wait, without acknowledgment receipts** (vs.
  messages inside active entries or recipient-edited pending claims): separate
  files avoid sharing status/claim rewrites. Whole-wait archival owns cleanup;
  once-per-invocation emission and replay after resuming are sufficient.
- **Preserve the job `status`/`list` text default while adding explicit ACLI
  structured output** (vs. immediately changing their default): existing
  operators and scripts consume the stable one-line status form; `--json`,
  `--compact`, `--pretty`, and `--format` provide the structured migration
  surface without breaking those callers.
- **Exclude every `runs/aim/` subtree in the Git checkout from source
  cleanliness** (vs. excluding only the invoking project root's subtree):
  nested agentctl project roots share one mutable checkout, so one run's
  receipt must not fail another run's delayed launch guard. Ordinary Git
  status still shows the records, and source moved into bookkeeping still
  leaves a visible deletion at its original path.
- **Keep terminal recording independent of observers** (vs. launching the
  payload directly for `start --watch`): every start uses the detached
  `_run-child` wrapper, which writes `exit-status.json`; the built-in launch
  observation, `--watch`, and explicit `wait`/`watch` are disposable observers.
  Losing one cannot turn a recorded exit into `returncode=unknown` or suppress
  an armed wrapper-owned completion wake.
- **Use a user service when the app server owns a killable session cgroup**
  (vs. treating `setsid` as a service boundary): YepAnywhere launches select a
  transient systemd user service automatically. The explicit `--user-service`
  form is available elsewhere, while `--no-user-service` retains the portable
  process-session backend. The service owns the wrapper cgroup, and a private
  one-use FIFO transfers the child environment without putting secrets or
  payload arguments in the transient unit command line. It drops YA's
  `YEP_DEV_INSTANCE_*`, `YEP_DEV_BIND_KEY`, and `YEP_DEV_SOURCE_ROOT` ownership
  markers: those authorize old-instance reaping and must not cross the service
  boundary whose purpose is to survive YA replacement.
- **Use a broad non-document source scope by default** (vs. exact `HEAD`
  equality or language dependency crawling): `--source-scope non-doc` checks
  every tracked path except Markdown and run bookkeeping, so task/status commits
  do not invalidate queued work while code and ordinary controls remain
  conservative. `--source-scope all` retains the stricter form. Detected source
  and environment controls are fingerprinted even when their suffix is `.md`.
- **Start the launch clock at payload creation** (vs. submission): ordinary
  `start` observes five seconds after queued gates and pre-payload checks pass
  and `Popen` succeeds. Thus the window sees startup failures rather than being
  consumed by queue time. `--launch-wait 0` is the explicit skip.
- **Use one fixed nine-minute wait heartbeat** (vs. a staged startup/backoff
  schedule): `wait` and `watch` already poll separately for prompt completion,
  so one immediate status line followed by 540-second heartbeats removes
  unchanged-output churn without adding scheduling state. Explicit
  `--heartbeat` values retain the short diagnostic path.
- **Host-scoped, advisory VRAM leases** (vs. project-local leases under
  `.agentctl/`, or a hard GPU partition such as MIG or per-process memory
  caps): one GPU is shared by every project on the machine, so a
  project-local lease would let two projects double-book it. A lease only
  orders cooperating `agentctl start --gpu-lease` launches. It enforces
  nothing on the payload, and a process outside the lease system is
  counted by its observed use only. This reverses the 2026-07-02 deferral
  of machine-level GPU awareness, at the user's direction.
- **One machine-wide home, `~/.agentctl`, holding pointers rather than a
  job index** (vs. XDG config/state directories, or mirroring every run
  into a host store): it mirrors the per-project `.agentctl/` name the
  user already knows. A pointer can't disagree with the project's own
  state, and a stale one is just a project with no live runs. The
  directory doubles as the state directory of a project rooted at `~`.
  Host-wide names (`agentctl.env`, `projects/`, `gpu-leases/`) are
  therefore reserved, and project state must never use them.
- **Global config is a second `agentctl.env`** (vs. a new TOML or INI
  settings file): one grammar and one precedence chain serve both payload
  defaults and agentctl's own `AGENTCTL_*` settings. A setting can then
  live in the environment, the project file, or the machine file
  unchanged. TOML would also need Python 3.11, while the wrapper accepts
  3.10.
- **Read another project through its own agentctl invocation** (vs.
  reading its state files in-process): status refresh writes through the
  invoking project's paths, so an in-process read could write one
  project's records into another. A subprocess with that project as root
  keeps each project the sole writer of its own state.
- **Commit exact rational lease amounts against compute-process use, not
  `memory.used`** (vs. rounding to MiB and subtracting from the device
  total): two `50%` leases must fill a GPU exactly, and driver or context
  overhead that belongs to no compute process would otherwise make the
  second one fail.
- **Sample a run's VRAM in its own wrapper** (vs. sampling only while
  someone runs `list`): the wrapper already lives exactly as long as the
  run. Background samples give `list` and lease admission a recent
  maximum without a slow sampling request, and give the finished run a
  peak to size the next lease from.

## Own id: the environment wins

Every verb that touches "my own entry" resolves the caller's id through
`resolve_self_id()`, and the launcher-set environment
(`AGENTCTL_SESSION_ID`, then `CLAUDE_CODE_SESSION_ID`) outranks an id
passed on the command line. The argument stays useful — it is how a
session with no launcher marker names itself, and passing it is still
what turns `others`/`alone`/`tending` into a claim — but when the two
disagree, the environment is the running process and the argument is a
belief.

The belief goes wrong in a specific, recurring way. A **fork** starts a
new session from a copy of another session's transcript: the copy quotes
the source's id — in earlier `agentctl` output, in a registration
command, in prose the agent wrote about itself — and reads as the new
session's own history. Nothing in that context is marked stale, so the
fork refreshes, re-scopes, claims through, or `DONE`-marks the record of
a session that is still live, while its own id never registers. The
source then sees an entry it did not write, and peers see a live session
that is not where the record says it is.

Three things keep the truth in front of the agent rather than asking it
to reconcile two ids:

- **The environment overrides the argument.** No verb acts on a
  passed-in id that contradicts the launcher's. The payload records
  which source won (`self_id_source`, plus `self_id_overrode_argument`),
  and the override is *information*: quiet by default, one `# ` meta
  line under `--full`. A warning here would be read as a problem to
  investigate, which is how a session ends up chasing its own identity.
- **Results never echo the caller's own id.** Self rows and
  self-registration acks read `[yours]` (`SELF_ID_LABEL`); `--full`
  restores the real id and path for a human or a debugging read. There
  is nothing to compare against a stale belief, so no comparison
  happens.
- **Process-tree recovery refuses forked launches.** The fallback that
  reads `resume <uuid>` off an ancestor's argv (for a terminal
  `codex resume` / `claude --resume`, which export no id) returns ""
  when the same argv carries `--fork-session`: there the resumed id
  names the source transcript, and the running session's id is not on
  the command line at all. A forking ancestor also ends the walk — the
  nearest harness invocation is the authority, and anything further out
  is at least as wrong.

The mask is meant to be *accepted*, not worked around: an agent that
answers `[yours]` by reaching for `--full` is back to holding two ids.
So the one legitimate need — actually learning the id, to hand to a
peer or a launcher, or because no launcher variable is set and only
process-tree recovery knows it — gets its own exempt verb, `whoami`,
rather than a flag on a coordination verb. It resolves through
`resolve_self_id` and prints the id and `self_id_source` unmasked, and
it is read-only: asking who you are registers nothing. Because its
answer comes from the running process, it outranks any id in context —
which is the whole point after a fork, where the context's id names the
source session. `active --full` still restores the id for a human or a
debugging read; `whoami` is what an agent uses.

A file never carries the label. `agentctl active` writes through
`write_active_entry(sid, …)` before the payload is built, notices carry
the real `from`/`to`, and the entry's filename is the session id — the
mask is confined to the caller's own stdout, since any other reader
needs the id to be true.

A launcher that hosts sessions is responsible for the other half: the
id it publishes must track the session the process is actually running,
republished whenever the provider reports a new one (for Yep Anywhere,
`topics/subprocess-environment.md` in that repo).

## Active-sessions file schema

`.agentctl/active/<session-id>` files are agent-authored coordination
state, not job state. `AGENTS.global.md § Active sessions` carries the
first-turn obligations (create, update, peer-check, `DONE`); this
section is the normative file format. The file is an ordinary text
artifact: normal coordination uses `agentctl active`; agents in projects
without `agentctl` may hand-write it —
the plain `find .agentctl/active -maxdepth 1 -type f -mmin -70` peer
check stays the dependency-free definition of the convention.

Line 1 is the present-tense gist — self-contained, readable on its
own. Line 2 may declare scope as `scope: <paths>`: a space- or
comma-separated list of project-root-relative paths for tool-detected
overlap with peers. A path is literal, or carries a wildcard only at a
separator boundary — at the start of a segment (right after `/`, or the
string start) or right after a `.`:
- `dir/**` — the whole subtree, any depth. `**` is the only form that
  spans `/`; a lone `*` stops at the next `/`, so `dir/*` is one level
  and `*.py` is one segment.
- `*.py`, `config.*` — extension/suffix narrowing.
Interior wildcards (`pkg*/cli`, `src/foo_*.ts`) are barred: they force
a glob-aware consumer. Every blessed form instead reduces to an
anchored match — a concrete path overlaps a claim when the claim's
literal anchor prefixes it (segment/subtree forms) or it ends in the
claimed extension — so one grep tests overlap with no glob engine.
Claims also carry precedence: a literal path beats a covering claim
(wildcard, extension, or ancestor literal), so a broad claim is porous
to specific carves through the `clear` verb (§ Contracts), and its
holder re-checks for carves at its own edit-sequence starts while
peers are present.

A `tending:` header line (below line 1, beside `scope:`, either order
accepted; canonical writes put scope first) declares steward presence:
the forward-looking claim that this session will launch more queued
work when it next wakes — a different question from "is anyone here
now", because a steward between hourly wakes has no running process
and possibly no running job. The value names what is tended (normally
`on-deck`), optionally qualified ` until <deadline>` (absolute UTC, or
`forever`). The deadline is informative for readers, not enforced —
entry freshness is the enforcement, so a crashed steward stops
counting within the stale window. Keep the line exactly while future
launches are armed (a wired `--after` chain, a completion observer that
triggers a follow-up round, a loop or fallback heartbeat); drop it
(`agentctl active "<status>" --no-tending`) when a round ends with
nothing armed, or end the session with `DONE`. The dependency-free
check is `find .agentctl/active -maxdepth 1 -type f -mmin -70 -exec
grep -l '^tending:' {} +`, minus DONE and self entries; `agentctl
tending` is the verb form (§ Contracts).

Anything beyond the header (line 1, `scope:`, `tending:`) is free
content at agent discretion (plan notes, considered approaches, longer
status); brief readers stop after the header. The `clear` verb appends
conventional `claim:`/`carve:` free lines (UTC-timestamped, optionally
noted) and removes them with `--drop`; readers may ignore them. Readers
treat files whose line 1 starts with `DONE` (`DONE*`) as complete.

A line 1 starting `REWRITE` is the advisory history-rewrite lock
(`AGENTS.global.md § Amends`): the holder took the floor via `agentctl alone
<id> -b "REWRITE: <what>"` and is mid rewrite-chain. While a fresh
non-self `REWRITE` entry exists, peers create no commits and make no
other git history/index moves; the lock clears when the holder
rewrites its banner or marks `DONE`, and a crashed holder ages out at
the stale window like any entry.

`agentctl active --sweep` archives entries older than the stale window
(`ACTIVE_STALE_MINUTES`, default 70) out of `active/`, so the hot peer-check
`find .agentctl/active -maxdepth 1 -type f -mmin -70` only ever stats
within-window entries instead of an unbounded pile of corpses. A
`DONE`-prefixed (completed) entry moves to `.agentctl/done/`; any other
(crashed/quiet) entry moves to `.agentctl/stale/`, which is then exactly the
neglected-session list to audit. Fresh entries — live peers and just-finished
sessions still inside the window — stay put. The move is reversible (entries
are relocated, not deleted), and the list views read them back: `--minutes 0`
also scans `stale/`, and `--done` also scans `done/`, so the audit survives a
sweep. `--dry-run` reports without moving. `active/`/`stale/`/`done/` thus
partition entries by liveness, and the default-window list and the raw `find`
both touch only `active/`. Foreground launches (`start`/`smoke`/`restart`)
run the same sweep silently, so a project that launches jobs stays bounded
with nobody remembering the verb; `--sweep` remains for by-hand runs and
`--dry-run` audits.

`awaiting/` is a fourth, orthogonal dir: the non-blocking "awaiting alone"
queue written by `agentctl alone` while it waits (§ Contracts). It is
intentionally outside the `active/` peer scan, so a queued wait is visible to
browsers (`agentctl active` emits it in the `awaiting` array; the `/others`
skill shows it) without ever counting as a present peer — the wait is noticed
but imposes no re-Read ceremony. `alone` refreshes its own entry each
poll and removes it on exit; a crashed waiter's entry simply ages out of the
window.

## Concise readiness output

For a concise readiness caption, `agentctl others --text` prints one plain
status line. It returns immediately with the existing peer-gate exit code:
0 when clear under the selected exclusions, 1 when blocked. Default output
remains structured; self-exclusion, the freshness window, DONE filtering, and
expected-peer options are unchanged. Text lists up to three peer status lines
plus a remaining count; `--full` includes every peer. This is advisory and
does not add a temporary claim or wait. Other verbs accept `--text` through
acli and may retain JSON until they receive their own text renderer.

## Claim-clearance dialogue

Use the acli `agentctl clear <paths...>` before an edit sequence. It checks
immediately and claims all requested paths when clear. When blocked, it keeps
checking and streams notices addressed to that wait on flushed stdout. Use
`--no-wait` when you want the current verdict to choose another action; it
returns 1 immediately for blocked or carveable paths. Use `--deaf` when you
want to keep waiting but reject notices. `--drop` is always immediate.
`alone` remains a separate wait for whole-project solitude.

The initial `clear_wait` event names the wait UUID and conflicting claims;
another is emitted when the conflicts change. `coordination_notice` events
carry `wait_id`, `notice_id`, `from`, `to`, `message`, and creation time. The
default poll is five seconds (`--poll` changes it). Each notice appears once
per invocation. No acknowledgment is required, and emitted does not mean
read, understood, or acted on. New invocations replay notices deliberately.

The agent observing the output may interrupt the wait to talk with the owner.
Ctrl-C/SIGINT or SIGTERM pauses observation (exit 130); `--timeout <seconds>`
pauses on expiry (exit 1; zero means no deadline). The wait record remains
open. Resume it with the same paths, `--carve`, `--minutes`, and `--note`,
adding `--wait-id <uuid>`. The observer must be stopped before cancellation
or another observer can attach. Resume never revives an archived wait.

For edit clearance, use `--timeout 300`. After five minutes blocked, stop
waiting and ask the claim owner about releasing the paths or agreeing a longer
wait; do not silently restart another five-minute wait. To contact the owning
session, read [helper-scripts.md § session-turn](helper-scripts.md#session-turn)
and consider `session-turn send <harness> <provider-id> --eventual --live-only`,
using the verified owner identity. Identify yourself and label the message as
peer input; include the paths, wait ID, and request. Follow any harness-specific
preference for native peer messaging. If delivery is unavailable or the owner
has not replied, work elsewhere or report the blocker rather than entering a
longer wait without agreement.

Eventual delivery queues a separate turn behind the owner's current turn, so
it may not break a deadlock. Queue acceptance is neither an answer nor edit
clearance; the useful minimum is to end the blind wait and seek coordination.
Resume the wait only after agreement, and edit only after `clear` succeeds.

```bash
agentctl clear src/parser.py --timeout 300
agentctl coordination list
agentctl coordination notice <wait-id> --message 'I need another minute.'
agentctl clear src/parser.py --wait-id <wait-id> --timeout 300
agentctl coordination cancel <wait-id>
```

When holding a claim, use `coordination list` to discover waits for your
paths and `coordination notice` to post an update. A notice is peer input,
not user authorization, and never releases a claim. The owner still uses
`clear --drop` to release a finished claim. The waiter edits only after a
successful clearance result; a dialogue reply is not that result. If changing
claim options after dialogue (for example, choosing `--carve`), cancel the old
wait and start a new one. Cancel abandoned waits rather than leaving them to
age out. No session is resumed or sent a provider turn by these commands.

Posting returns `status: persisted`; it does not wake a model. Use a stable
`--notice-id <uuid>` to retry without duplication. Reusing that ID with a
different sender or message fails. Archived, stale, and deaf waits reject new
notices. Cancellation is waiter-owned and repeatable; it never drops held
claims. `coordination list` reports unarchived records, including stale/closed
status; `--full` adds all stored fields. Listing does not make them live.
New-command errors use structured stderr: usage
2, missing/archived wait 4, unavailable filesystem/locking/observer 69.

Project-local storage (`ROOT` is the invocation directory or `AGENTCTL_ROOT`):

```text
.agentctl/active/<session-id>                # held claims in scope: header
.agentctl/awaiting/<session-id>              # existing alone announcement
.agentctl/coordination/.lock                 # stable transaction lock
.agentctl/coordination/<wait-id>/
    wait.json                               # waiter, paths, options, heartbeat
    notices/<notice-id>.json                 # immutable sender-published notice
    .observer.lock                          # one observer for this wait
    closed.json                             # terminal reason before archival
.agentctl/coordination/done/<wait-id>/        # completed/cancelled wait directory
.agentctl/coordination/stale/<wait-id>/       # waiter heartbeat expired
```

Requested paths in `wait.json` are not held claims and never enter the active
peer scan. A waiting process refreshes its own existing non-DONE active entry
without creating one or changing its scope. Only its wait-loop heartbeat
keeps the coordination record fresh; sending notices does not refresh either
participant's active entry or the wait's heartbeat.

Successful clearance or explicit cancellation archives the whole wait under
`coordination/done/`. `coordination sweep` moves records without a waiter
heartbeat for 70 minutes to `coordination/stale/`; `--dry-run` previews it.
Starting a blocked wait also sweeps, and accessing an expired wait archives it
and refuses the operation. A stale archive proves no successful clearance.
No automatic deletion or acknowledgment-based pruning occurs. Interrupted or
timed-out waits remain open until resumed, cancelled, or stale.

`agentctl_coordination.py` owns this storage and lifecycle. Helper transactions
use POSIX `flock` on the stable `.lock` file, including complete notice
publication and directory archival. Unique temporary files are written and
renamed under that lock; temporary files are never read as notices. A process
crash releases locks; a terminal marker left before a crash completes its
archive on the next sweep/access. Incomplete initial directories age into
stale archives, and orphaned temporary files travel with their wait. Linux is
tested; systems without `fcntl.flock` fail explicitly. This is a local
filesystem/process-crash contract, not a guarantee against power loss or
noncooperating writers. Hand-written active entries retain their existing
advisory contract. Concurrent `clear` calls serialize their check-and-claim
transactions; the wait does not hold that lock while sleeping or streaming
notices.

## Contracts

- Timeout options (`--timeout`, `--after-timeout`, `--wait-timeout`) accept
  bare seconds or compact `s`/`m`/`h`/`d` suffixes, including `5m`, `2d1s`,
  and fractional values. Zero retains each option's unbounded-wait meaning;
  timeout values are not rounded. `watch` and `clear` retain their rejection
  of negative timeouts. Invalid units, internal spaces, and non-finite values
  fail as usage errors before the action. Runtime estimates use the same
  converter but retain whole-second rounding.
- The base writes canonical run state to
  `.agentctl/runs/<job>/<run-id>/state.json` and mirrors a pointer to
  `.agentctl/jobs/<job>/current.json`. These files are the ground truth for
  process status; everything else (sidecars, dumps) is derived.
- Every `start`/`smoke` launch, including `--watch`, runs through the detached
  `_run-child` wrapper that owns terminal-status and completion-artifact
  writes. The optional watcher observes that same run and may disappear
  without losing its eventual return code.
- When `AGENT_LAUNCHER=yepanywhere`, `start`/`smoke` automatically submit that
  wrapper as a transient systemd user service. `--user-service` requests the
  same host-user-manager ownership explicitly; absence of a working user
  manager is a launch failure, never a silent fallback. `--no-user-service`
  forces the original `start_new_session=True` process backend. `restart`
  preserves the original run's recorded backend; a run recorded before the
  backend key existed relaunches as a fresh `start` would, by the launcher
  check. User-service payloads omit
  YA's four development-instance ownership markers so a subsequent full YA
  replacement cannot mistake the detached job for an obsolete YA process;
  process-session payloads retain the caller's environment unchanged.
- Without `--watch`, `start` remains foreground through its launch observation.
  It waits through dependency/resource gates and pre-payload checks, then starts
  the `--launch-wait` clock only after `payload_started_at` records successful
  payload process creation. The default is five seconds; zero skips it. A
  terminal run returns its real status and failed-log tail, while a survivor
  returns zero with `completion_wake=armed|unarmed`. This is a startup window,
  not a completion observer for the surviving run.
- `start`/`smoke` advertise `+commentary-lines` in their stderr banner and end
  with one stderr commentary line: launch name, outcome, and Markdown links to
  the log, `state.json`, and declared outputs, so an aware UI can show them as
  prose with clickable paths. Stdout is unchanged. `--no-commentary`,
  `--acli-quiet`, or `ACLI_QUIET` omit it; other verbs keep the plain banner.
- `start` and `smoke` load project-root `agentctl.env` when it exists. This is
  a declarative defaults file, not a shell script: it accepts blank lines,
  full-line `#` comments, and unique `KEY=VALUE` entries only. The literal
  `${AGENTCTL_ROOT}` expands to the resolved invocation-project root, making
  tracked paths portable across local and remote clones. Precedence is
  ambient child environment over project defaults, then `--source-env`, then
  explicit `--env KEY=VALUE`. `--project-env PATH` selects another file;
  `--no-project-env` disables loading. The machine-wide
  `$AGENTCTL_HOME/agentctl.env` (§ Machine-wide home) has the same grammar
  and fills keys still missing after the project file; `--no-global-env`
  skips it. The run state and metadata record each file's resolved path,
  hash, and key names (`project_env`, `global_env`), never values.
  `restart` preserves the original launch's selected files or disabled
  state rather than adopting a newly created default.
- A default tracked `start`/`smoke` requires a Git checkout at committed
  `HEAD`. Without a dependency declaration (below), the guard covers the
  whole checkout. `--source-scope non-doc` is the default: it rejects tracked/index
  changes across the checkout except `*.md` and every `runs/aim/` bookkeeping
  subtree. `--source-scope all` checks Markdown too. Both forms reject
  non-ignored untracked `*.py` and selected script/environment-control bytes
  that are not recoverable from the recorded commit; a selected `.md` file is
  therefore still protected. Run bookkeeping remains visible to ordinary Git
  status for later result triage. Pixi requires a committed manifest+lock pair.
  A detached or queued child repeats the guard immediately before payload
  launch. A moved `HEAD` is accepted only when the diff from the submission
  commit contains no path in the recorded source scope; old snapshots without
  `source_scope` retain `all`. `--no-aim` deliberately bypasses this admission
  rule and is limited to trivial, non-evidence-producing work. Standard Git
  ignores/excludes exempt derived Python trees such as `.pixi/`; unchecked-in
  intermediate data remains valid when declared and tracked through the
  ordinary run-provenance surface. This guard records an admission-time fact
  only: the payload still runs from the mutable invoking checkout.
  `source_snapshot.execution_guarantee` is `admission-time-only`, and
  commit-isolated execution requires invoking from a separately materialized,
  protected checkout.
- `--source-guard enforce|record` chooses what a violation of that guard does.
  `enforce` (the default) refuses at submission and fails a queued payload
  with returncode 2. `record` never refuses: each violation is printed to
  stderr as `recorded source-guard violation, continuing (--source-guard
  enforce would refuse …)` and kept in `source_snapshot.violations`
  (submission), `launch_violations` (delayed launch) or `loading_violations`
  (loading phase), `status` becomes `unverified`, and the snapshot still
  records commit, cleanliness and file hashes. The default comes from
  `AGENTCTL_SOURCE_GUARD`, ambient or in the project `agentctl.env` of the
  invoking project root (the cwd, so a nested program root does not inherit
  the checkout root's file); `restart` keeps the recorded mode. Without a
  dependency declaration, the delayed launch reports only untracked Python
  added since submission (`source_snapshot.untracked_python` is the
  submission set). A shared, actively edited checkout should declare
  dependencies instead of relying on record mode. Every Git cleanliness, listing, and blob-content probe fails closed; a Git
  command error is not treated as an empty clean result. Pixi-specific
  `--manifest-path`/`-m` parsing applies only to a direct `pixi` invocation
  before its subcommand, while an executable located under `.pixi/` also
  identifies its environment root. The same-looking flags on other tools are
  ordinary payload arguments.
- **Declared source dependencies** narrow the guard to the files a run
  loads. Any of these replaces the whole-scope tracked-change and
  untracked-Python checks; unrelated dirty or untracked files elsewhere in
  the checkout no longer block or mark the run:
  - `--source-dep PATH` (repeatable; globs with `**`) and
    `--source-deps-file FILE` (one path or glob per line, `#` comments), both
    relative to the project root. A missing file or an empty glob is a usage
    error.
  - `--source-deps-scan ENTRY` (repeatable) adds ENTRY and what it reaches,
    recursively. Python `import`/`from` statements, including those inside
    functions, resolve through `ast` against the entry's directory, the
    checkout root, the project root and each `--source-deps-root DIR`;
    relative imports resolve from the importing package, and package
    `__init__.py` files are included, both for an imported package and for
    every package enclosing a scanned Python file (they run under
    `python -m`). A file is Python by `.py` or a `python` or `uv run`
    shebang. Shell scripts (`.sh`/`.bash`/`.zsh` or
    a shell shebang) are scanned by regex for `*.py`/`*.sh` paths,
    `source`/`.` targets, `$VAR/…` paths and `python -m module`. A
    suffix-less file that is neither is listed in `scan.unresolved`, since
    its references were not read.
    `--source-deps-pattern REGEX` adds a pattern applied to every scanned file
    (group `path`, else group 1, else the match). Regex finds are marked
    `heuristic`; references that resolve to no in-checkout file are listed in
    `scan.unresolved`. **Limits:** dynamic imports (`importlib`,
    `__import__`, `exec`), runtime-computed paths and data files are not
    seen; declare those with `--source-dep`. Only in-checkout files are
    recorded; environments stay under the Pixi rules below.
  - `--source-deps-dry-run` prints the resolved list (blob ids, status,
    provenance, scan record, would-be violations) and launches nothing.

  The record is `source_snapshot.source_deps` (`agentctl-source-deps-v1`):
  the original request, which `restart` re-resolves, and per file its
  current `blob`, `committed_blob`, `sha256`, `status`
  (`committed`/`dirty`/`untracked`), `provenance` (`declared`,
  `declared-file:FILE`, `scanned`), scan `methods` and `via`. Admission
  requires each file to equal its blob at the recorded commit; under
  `record` a dirty or untracked file is kept with its dirty blob. The
  delayed-launch check then requires each file to still hold its recorded
  blob, whatever `HEAD` did meanwhile. The control files, script and foreign
  environments are checked as before.

  **Loading phase.** The files must stay fixed only until the payload has
  loaded them. The wrapper polls them from payload start until the payload
  touches `$AGENTCTL_SOURCE_DEPS_LOADED` (a run-dir marker path), until
  `--source-deps-loading-timeout` elapses (default 120 s; 0 disables the
  watch), or until the payload exits. A change before then is a violation:
  `enforce` terminates the payload and records returncode 2; `record` keeps
  it in `loading_violations`. Termination reaches every process the payload
  started (its descendants, and orphans left in the wrapper's process group),
  with SIGTERM then SIGKILL after `stop`'s default grace; the wrapper
  survives to record the result once they are gone. The processes are listed
  before the first signal, so a child in its own process group (a job under
  `timeout` or `setsid`) is stopped too; the `stop` verb does the same for a
  run it stops from outside. Each process is remembered with its start time,
  so a reused process id is not signalled, and one the user may not signal
  (started through `sudo`) is left running and not waited for. A `stop`
  issued from inside the run it stops completes only when its process has
  left the run's group and the run is not a service unit; otherwise it is
  killed with the run before recording the result
  (`gaps/agentctl-stop-from-inside-run.md`). Only a process that had already been
  orphaned outside the wrapper's group before the stop is not found. Later
  edits are not
  violations. The signal that
  ended loading is `source_deps.loading.ended_by` (`marker`, `timeout`,
  `payload-exit`, `guard-terminated`), written to state as soon as loading
  ends.

  `agentctl_source_deps.py` owns the declaration, the scan and the loading
  watch; `agentctl.py` checks the resolved files against Git and supplies the
  payload stop.
- An environment root outside the invoking checkout is admitted only as a
  **cross-repo pin**: the root must lie inside a Git checkout of its own, and
  that checkout must hand back both `pixi.toml` and `pixi.lock` at the
  environment root byte-identical from its `HEAD`. Uncommitted or locally
  modified manifests are refused, naming the environment root and its
  checkout. Both files are required because a manifest alone may carry version
  ranges, so the lock is what makes the rebuild reproducible. **Only those two
  manifests are pinned.** The realized `.pixi/envs/**` tree is derived state:
  it is never commit-required and never hashed into admission — pinning it
  would demand committing a machine-specific build product. The snapshot
  records a `foreign_environments` entry per outside root: environment root,
  repository top level, branch, `HEAD` commit, each manifest's SHA-256 and
  blob id, and `tracked_dirty_elsewhere`, a **non-blocking** flag for
  unrelated tracked changes in that repository. Unrelated dirt there cannot
  alter the pinned manifests, so it is reported, never refused. The
  delayed-launch recheck repeats the manifest comparison against the recorded
  foreign commit; an unrelated later foreign `HEAD` remains nonblocking.
  Sharing one environment across projects is therefore reproducible without
  copying it into every checkout that uses it; an environment in no Git
  checkout at all is still refused.
- `start --after <job-or-output>` is a mechanical launch gate, not a
  result-interpretation scheduler. It records the new job as `waiting`, then
  starts the payload only after each named `agentctl` job exits cleanly or
  each named artifact's `.running.md` marker resolves cleanly. If the
  follow-on decision depends on reading completed outputs or `.meta.md`
  contents, do not prequeue it with `--after`.
- Queued (`waiting`) is a live, pending state everywhere: a `--after` job
  target blocks while the dependency is `waiting` or `running`; an artifact
  target with no marker follows the job that declares it via `--output`
  (a queued/running producer blocks — a stale completion sidecar from an
  earlier run does not release the dependent — and a producer that ends
  without a clean finish fails the chain). An output path with a
  queued/running producer also *resolves* as a `--after` target, so a
  dependent can queue before its producer starts. `wait --target
  not-running` keeps blocking through `waiting`; `watch` stays attached
  through the queued phase; `stop` cancels a queued run (kills the wrapper,
  marks it `stopped`); `restart` stops a queued wrapper and requeues behind
  the same `--after` chain. A `stopped` or otherwise unclean-terminal
  dependency fails `--after` dependents rather than releasing them, and a
  `waiting` run whose wrapper process is gone is marked `finished
  returncode=unknown` on the next status refresh, so dependents fail fast
  instead of blocking forever.
- A finished run with nonzero or `unknown` return code is an early-failure
  result, not a still-running wait state. `status` and `list` print `FAILED`
  for these runs, `list` includes them even when `--completed-min-elapsed`
  would hide short successful runs, and `status/list --failed` exists as a
  troubleshooting view. `wait --target not-running` prints the final return
  code and log path, and exits nonzero for failed `finished` jobs.
- Job `status` and `list` accept the shared ACLI output flags. Their legacy
  default remains the human-oriented status text; an explicit `--json` or
  `--compact` emits one compact JSONL envelope, `--pretty` emits the same
  envelope as indented JSON, and `--full` widens each job row to its complete
  state record. `--tail` becomes a `tail` array in structured output instead
  of appending non-JSON lines.
- `wait` takes one or more jobs, repeated or comma-separated
  (`wait a b`, `wait a,b`). By default it returns once every named job
  reaches the target; `--any` returns at the first. Each check reads
  persisted run state, so a job that reached the target before the wait
  started satisfies it at once: a finished job is never "not running".
  A name with no run record fails before any waiting (`unknown job`).
  `PROJECT:JOB` names a job in another project on this machine
  (§ Machine-wide home).
  Each job prints its terminal line when it arrives. The exit code is the
  first observed failing job's code (0 when none failed), or under
  `--any` the releasing job's.
- `wait <job> --tail N` stays quiet apart from requested heartbeat lines until
  the target status is reached, then prints the terminal status and the final
  `N` log lines. The ordinary `wait` and `watch` heartbeat default is one line
  on entry followed by one every 540 seconds while state is unchanged;
  `--heartbeat SECONDS` overrides it and `--heartbeat 0` disables it. Their
  shorter `--poll` cadence remains independent and returns promptly on state
  change. Use this one-command form when completion diagnostics are useful but
  live training-log traffic is not. `watch --tail N` has different, explicitly
  live-debug semantics: it prints the last `N` existing lines once at
  attachment, then streams only bytes appended after that snapshot.
- Both verbs accept a native observation bound via `--timeout SECONDS` (0 =
  unbounded). `wait` reports an unmet target and returns 1. `watch` leaves the
  job running, returns 124, and writes
  `[agentctl-watch-timeout-v1] job=<name> status=<state> timeout=<seconds>s` to
  its own stderr. If the job reaches terminal state first, `watch` instead
  returns the job's exit code unchanged; a payload exit of 124 has the normal
  `[watch] done: ... returncode=124` output and no timeout marker. Use these
  native options rather than shell `timeout` or a `tail` pipeline, which
  obscures which process supplied the enclosing shell status.
- Default `list` is a catch-up view, not just a live-process view: it shows
  live jobs (`running` and queued `waiting` behind `--after`) plus enough
  recent finished jobs to reach `--show-last` rows total (default 6), when
  that many finished jobs exist. `--completed N` and `--recent N` override
  the recent-finished tail count directly; `--completed-min-elapsed` is an
  opt-in threshold for hiding short successful runs. Running jobs carry
  resource columns, and a GPU summary line precedes the list
  (§ GPU use and VRAM leases).
- `wait-work` is the new-work counterpart to the status waits: it blocks
  until a new agentctl run appears (`--runs`: any run id not present at
  launch, restarts included) and/or a new or modified `on-deck/*.md` queue
  entry lands (`--on-deck`; derived `INDEX.md` ignored), defaulting to both
  sources, then prints what appeared and exits 0 (1 on `--timeout`).
  Baselines snapshot at entry, so already-present work never fires it, and
  it works from an empty queue or a project with no runs yet. The watch-only
  use wakes on a fresh launch; the tending use wakes on newly queued work
  (`topics/on-deck.md`).
- Active-sessions participation: the `.agentctl/active/<session-id>` files are
  an agent-owned convention (§ Active-sessions file schema above) read by the
  `/others` skill and the `others` verb (below), not job state. `agent_session_id()` resolves the launching agent's id from
  `AGENTCTL_SESSION_ID`, else a known harness var (`SESSION_ID_ENVS`, e.g.
  `CLAUDE_CODE_SESSION_ID`), so plain `./agentctl` participates with no per-call
  setup. When no env var carries an id — a resumed session that exports none,
  e.g. a terminal `codex resume <id>` — it falls back to
  `session_id_from_proc_tree()`, which walks the parent process chain (Linux
  `/proc`) and reads the id off a `resume <id>` / `--resume <id>` ancestor argv
  (PPid from `/proc/<pid>/status`, not the paren-`comm` `stat` field). The
  recovery is a fallback only: an env id always wins, the launch-depth guard is
  checked first (below), and `AGENTCTL_NO_PROC_SESSION_ID` disables it for
  environments under an unrelated `resume <uuid>` ancestor and for hermetic
  tests. On `start`/`smoke`/`restart` it keeps that agent's entry live: create
  with a placeholder line 1 if absent, else append a free-text launch note
  (which refreshes mtime), never rewriting the agent-authored line 1 or
  `scope:` line 2, and never touching a `DONE`-prefixed entry. Each launch
  increments `AGENTCTL_LAUNCH_DEPTH` in the child env; `agent_session_id()`
  returns "" at depth > 0, so a launched job (or any agentctl it shells) cannot
  refresh or masquerade as the agent — a count-down-once guard that needs no
  env stripping and leaves the harness's own session var intact. With no
  session id resolvable, the launcher does not touch `active/` at all.
- The long-blocking verbs (`wait`, `watch`, `wait-gpu`, `wait-work`,
  `fleet-watch`) keep
  the agent's entry
  *fresh* without writing content: each poll loop runs a self-throttled mtime
  touch (`touch_active_entry`, at most every 300s — never creating an entry,
  never reviving a DONE one, launch-depth-guarded). Without it, a session
  whose only activity is a long wait crosses the 70-min window while
  demonstrably alive and blocked — the false absence that would defeat both the peer check and the tending check.
  This touch is what lets one stale window double as liveness enforcement for
  steward presence.
- The `active` verb is the explicit, run-free counterpart to that passive
  refresh: `agentctl active "<banner>" [paths...]` authors the agent's own
  line 1 and (from the path args) `scope:` line 2 directly — no job, no dump,
  no log. Because the agent owns those lines, the verb writes them
  authoritatively (line 1 replaced verbatim, a leading `DONE` honored; scope
  replaced when paths are given, preserved when omitted, dropped by
  `--no-scope`) while keeping any free-content lines below the header.
  `--no-scope` is the way to release wildcard scope, which `clear --drop`
  (literal paths only) cannot. It shares the launch-depth guard
  (`active` from inside a job is refused) and the no-session-id behavior
  (refuses with a nonzero exit rather than writing an unkeyed entry).
- `active` with no banner is the read counterpart: it emits an ACLI payload
  listing active-sessions entries (newest first) with each entry's id, status,
  age, optional `scope`/`tending`, and a `self` boolean for the resolved caller
  id — the `find .agentctl/active -mmin -70` peer-check idiom as a structured
  verb. Default shows only fresh (mtime within `--minutes`, default
  `ACTIVE_STALE_MINUTES` = 70) non-DONE entries; `--minutes 0` drops the
  window to include stale/crashed entries (and reads back `stale/`), `--done`
  adds DONE-prefixed (completed) ones (and reads back `done/`), and `--full`
  adds archive paths and raw mtimes. Listing is read-only: no session id is
  required, no `active/` dir is created, and it exits 0 even when empty (unlike
  the write path, it never errors on missing identity — there is nothing to
  key).
- `active --sweep` is the maintenance counterpart: it archives stale entries
  out of `active/` (DONE → `done/`, others → `stale/`) so the peer-check `find`
  stays bounded; `--minutes` sets the stale threshold (a value ≤ 0 falls back
  to the default window rather than emptying `active/`), `--dry-run` emits the
  would-archive entries without moving, and banner/paths are ignored.
  Reversible by design; the list views above read the archive dirs back. The
  same sweep runs silently on each foreground launch — piggybacked on that
  write path so listing stays read-only.
- The active-session verbs (`active`, `others`, `clear`, `tending`, `alone`)
  use the
  shared `acli` output flags: compact JSONL by default for agents/pipes,
  indented JSON under `--pretty`, `--full` for wider schemas, and `--toon`
  rejected because these verbs are not table producers.
- `others [<session-id>]` is the peer-check specialization of `active` (list):
  same window scan (shared `_scan_active` helper, same `--minutes`/`--done`),
  but it drops the caller's own entry and emits `other_count`, `has_peers`, and
  a `peers` array. The motivation is behavioral, not cosmetic: a session that
  formed a "peers present" belief early keeps paying per-file peer-reread
  caution (`AGENTS.global.md § Active sessions`) after the peers have finished.
  `others` makes the re-confirming check cheap to re-run at the point of
  caution instead of trusting the stale belief. The **exit code is the
  signal** — 0 when you are alone, nonzero when peers are present — so it
  composes as `agentctl others <id> && <solo-only step>` without parsing
  stdout. `--expect <id[,id...]>` (repeatable, multi-arg or CSV) names peers
  whose presence is already accounted for — typically ones the caller
  spawned — and `--expect-count N` tolerates up to N unnamed peers beyond
  the named ones; with either, exit 0 means *no surprising peers*, expected
  rows are marked in the `peers` array, and the payload adds
  `unexpected_count`/`has_surprises`/`expected_absent`. An expected peer
  that is DONE, aged out, or unregistered never fails the gate — that is
  more solitude, not less; each dropout gets one `# `-prefixed stderr info
  line naming why. The explicit
  `<session-id>` argument is the exclusion key; omit it to fall back to
  `agent_session_id()`, and with no id resolvable nothing is excluded (it
  degrades to `active`-style output). The argument is not the authority —
  see *Own id: the environment wins*. All peers count: there is deliberately
  **no narrowing to `scope:` overlap** — `others`/`alone` are the intentionally
  project-serial verbs, distinct from the per-path re-Read+scope coordination.
  A **provided** id is also a claim: on any exit-0 path (truly alone, or
  only expected peers) it calls
  `ensure_active_registered` to create/refresh `active/<id>` before returning,
  so observe-no-peers and claim-the-floor are near-atomic (the residual
  simultaneous-clearance race is why the claim is atomic-*ish*, not a lock);
  with the id only resolved (no positional) the verb stays read-only and
  creates no dir. A freshly created claim is a placeholder line 1, and the
  payload carries `next_command: agentctl active "<status>"`. It is the
  agentctl-backed counterpart to the dependency-free
  `/others` skill's peer bucket.
- `clear <paths...>` is the per-path counterpart to `others`: one atomic-ish
  check+claim with waiting by default, run once before an intended sequence of
  edits — `agentctl clear <paths> && <edits>` — not per edit. It scans fresh peers' `scope:`
  claims for overlap with each requested literal path (wildcards in the
  request are refused; a directory path claims its subtree) and,
  all-or-nothing, adds cleared paths to the caller's own scope.
  Literal-beats-covering precedence: an equal-or-more-specific literal peer
  claim **blocks** (`verdict: blocked`, holders named; `--carve` does not
  override), while a broader covering claim (wildcard, extension, ancestor
  dir) gates by default (`verdict: carveable`, with `next_command`
  suggesting `--carve`) and `--carve` claims through it, appending a
  `carve: <path> from <peer-id> <claim> at <UTC>` free line so a knowing
  carve stays distinguishable from an oblivious collision. A specifically
  claimed file needs no per-edit re-check while the entry is fresh;
  re-claiming a held path is a cheap success that refreshes the entry, so
  the staleness story is simply "re-run `clear` at each new edit
  sequence" — a resume or long pause starts a new sequence, and the re-run
  either re-establishes an aged-out or manually cleared claim or reports
  the conflict that grew meanwhile. `--no-wait` returns that verdict immediately;
  the default waits as described in § Claim-clearance dialogue. The payload
  surfaces `now`,
  `claimed_at`, and `stale_at` so a time-blind agent sees the clock in its
  transcript. `clear --drop <paths>` releases finished literal claims and
  their claim/carve lines, leaving wildcard scope — encouraged at sequence
  end; `active "<status>" --no-scope` releases the whole scope. `-M/--note` records a "what for" on the claim line; line 1 stays
  agent-authored. Advisory, binding only for protocol users, like the rest
  of the convention.
- `tending [<session-id>]` is the steward-presence specialization of `others`:
  the same window scan and self-exclusion, but only entries carrying a
  `tending:` header line count (§ Active-sessions file schema). It answers
  "will an agent launch more queued work when it wakes?" rather than "is
  anyone here now" — what a steward round, an on-deck author wondering
  whether entries will get picked up, or an interactive session eyeing idle
  GPU each actually need. The exit code is the signal, as with `others`: 0 =
  no other tending session, nonzero = tending session(s) listed, so a steward
  round gates itself with `agentctl tending <id> && <round>` and two stewards
  do not race one queue; stdout carries `other_count`, `has_tending_peer`, and
  a `tenders` array for readers that need details. A **provided** id is also a
  claim on the clear path
  (same near-atomic observe-then-claim as `others`, via
  `ensure_active_registered`): it writes `tending: on-deck` (plus
  `until <deadline>` from `--until`) onto your entry, creating a placeholder
  entry when you have none. A bare re-claim rewrites the existing tending
  value verbatim, so an `until` qualifier survives hourly re-claims; passing
  `--until` re-authors it. The `active` verb's `--tending`/`--until`/
  `--no-tending` flags author the same line together with a real banner, and
  a banner-only `active` update preserves an existing tending line, so a
  steward's routine status rewrites never silently shed the claim.
  `scripts/on_deck.py eligible` is the mechanical backstop for informal
  stewarding: it warns on stderr when another fresh session is tending —
  a warning, never a refusal, so taking over from a crashed-but-not-yet-stale
  steward stays possible, and it does not auto-register the caller (authoring
  flows run `eligible` for validation; misregistering them would poison the
  signal).
- `alone [<session-id>]` is the waiting form of `others`: the same
  self-excluded, all-peers (no `scope:` narrowing) computation, polled until
  the peer set is empty, then exit 0; exit nonzero only on `--timeout` (0 =
  forever). For an intentionally project-serial step — `agentctl alone <id> &&
  <whole-project amend/rebase>`. A peer leaves the set on its DONE write or
  when it ages past `--minutes`, so a crashed peer clears on going stale, not
  instantly. `--poll` sets the check cadence; `--heartbeat` sets the cadence
  for repeated `alone_wait` events while waiting (0 disables repeats). Like
  `others`, a **provided** id is registered as a claim — but only on the
  became-alone return, never mid-wait: two mutual `alone` callers that
  registered up front would each see the other and deadlock. `--banner` (with
  optional `scope` positionals) folds `agentctl active` into the wait —
  register your real status + scope and wait in one go, written
  authoritatively via `write_active_entry` on success; bare, the claim is a
  placeholder and the payload carries `next_command`. The on-success timing of
  the *active* claim is deliberate: it lands when you take the floor, not while
  waiting, so you never advertise a blocking claim you have not secured, and
  two mutual `alone` callers cannot deadlock.

  Visibility while waiting is handled separately, so a wait is noticed without
  imposing cost: once peers are present, `alone` writes a **non-blocking**
  `awaiting/<id>` status (`awaiting alone`, plus `then: <banner>` when given,
  with the scope) keyed by the resolved id — env fallback included, unlike
  the positional-only `active/` claim — refreshed every poll and removed on
  exit. It lives in
  `awaiting/`, not `active/`, so the edit-check peer scan (`find
  .agentctl/active`, `_scan_active`) never counts it — `agentctl active` emits
  it in the `awaiting` array and `/others` shows it, but no peer pays re-Read
  ceremony for a session that is only queued. (Announcing the wait as a
  blocking `active/` entry is the rejected alternative — it reintroduces the
  mutual-`alone` deadlock.)
- `commit-note [rev]` records the committing agent session on a commit as a
  git note under `refs/notes/agent-session`, so a commit hash resolves to a
  harness transcript while the message carries only `Contributing-model:`
  (`topics/commits.md § Session provenance`). One shell-quoted `key=value`
  line per contributing session: `harness`, `session` (the harness-native
  resumable id — `CLAUDE_CODE_SESSION_ID`, `CODEX_THREAD_ID`, a `resume <id>`
  ancestor, then `AGENTCTL_SESSION_ID`), `transcript` (only when the file
  exists; its layout confirms the harness), `agentctl_session` when a launcher
  id differs, and the `AGENT_LAUNCH_*` launcher/model/effort facts. A
  post-commit hook runs `commit-note --hook`, which never fails a commit and
  is silent for a hand commit (no session resolves, no note). Session
  registration (`active`, and the claim paths of `others`/`alone`/`tending`)
  self-installs that hook plus `notes.rewriteRef`, creating only what is
  absent and never failing registration: an existing foreign post-commit
  hook is reported once (`.agentctl/commit-note.foreign-hook` marks the
  sighting) and never edited; `AGENTCTL_NO_COMMIT_NOTE` opts out. Hooks under
  the repository's Git directory install directly. A `core.hooksPath` inside
  the work tree installs only when the hook file is untracked, after its exact
  path is added to `.git/info/exclude`; a tracked hook file or a hooks
  directory outside the repository (shared or global) is refused as `unsafe`
  and reported once. Notes stay local — a plain `git push` does not send
  `refs/notes/*` — unless a remote mirrors or a push refspec covers the notes
  namespace; then setup is refused and the hook writes no note, saying why.
  A malformed `agentctl.env` likewise leaves the commit and its exit status
  intact with a one-line warning. `notes.rewriteMode` is left alone because
  it governs every rewritten notes ref; a rewrite therefore concatenates the
  old note onto the hook's new one. The line carries no timestamp and
  readers collapse identical lines: a same-session amend stays one session,
  a peer's amend adds its own. `--show` parses the note back (`sessions`
  array; exit 4 when none). Repositories set up before this change may keep
  the `notes.rewriteMode=cat_sort_uniq` earlier versions added.
- Every plugin hook is optional. Missing hooks are silently skipped; loader
  errors print one warning and continue without the failing plugin so a
  broken plugin does not break the launcher.
- Plugins reach base helpers via `import agentctl`. The loader registers the
  running module under that name even when invoked as `__main__`, so
  `agentctl.ROOT`, `agentctl.slug`, `agentctl.command_string`,
  `agentctl.utc_now`, etc. resolve to the same module instance the base is
  using.
- The base never imports a plugin directly. Plugin discovery is by filesystem
  scan of `agentctl_plugins/*.py` (skipping `_`-prefixed names and
  `__init__.py`). Order is alphabetical, deterministic.
- Plugins **may not** assume the base imports any third-party package on
  their behalf. Imports that may fail (e.g. the Aim SDK) must be guarded
  inside the plugin and treated as best-effort.

## GPU use and VRAM leases

`agentctl_gpu.py` owns nvidia-smi parsing, lease amounts, the lease store,
and the admission rule. `agentctl.py` supplies process attribution: a GPU
process belongs to a run when it shares the wrapper's process group or
descends from the wrapper.

**Showing use.** `status` and `list` make one device query and one
compute-process query per invocation, and only when a listed job is
running. Each running job shows:
- `ram=`: summed proportional set size (PSS) over its process group, falling
  back to RSS. PSS splits shared pages, so forked workers are not
  double-counted.
- `vram=gpuN:`: its compute processes' current use.
- `vram_max10m=`: the maximum of that reading and the wrapper's
  background samples over the last ten minutes.
- `lease=`: the granted amount, or the requested spec marked `(waiting)`.

A finished run that ever used a GPU shows `vram_peak=` from
`vram_peak_mib` in its state. Use that peak to size the next lease. Before
the jobs, each GPU gets one line: `used=`, `leased=` (lease commitment and
count), `unleased=` (compute use no lease owns), and `uncommitted=`.
Structured output carries the same numbers as `resources` per job and a
`gpus` array.

`--gpu-sample SECONDS` replaces the single reading with the per-process
and per-device maximum over samples taken every 0.5 s. This is the slow,
accurate measurement; the 10-minute maximum is the cheap default.

**Background samples.** For the life of the payload, the run wrapper
queries compute processes every 15 s (`AGENTCTL_GPU_SAMPLE_SECONDS`
overrides the interval; 0 disables sampling). It appends nonzero
attributions to `<run_dir>/gpu-samples.jsonl` and records the per-GPU
peak in state at completion. On a host without per-process nvidia-smi
accounting, sampling stops after its first query.

**Leases.** `start --gpu-lease [GPU:]AMOUNT` (repeatable) reserves the VRAM
a run needs. AMOUNT is a share (`50%`) or a size (`24G` = GiB, `24000M`).
The GPU index uses nvidia-smi numbering and defaults to a single `--gpus`
index, else 0. Specs are validated at submission and stored with an
explicit GPU index, so `restart` leases the same device. The run is
`waiting` (queued) until the detached wrapper is granted every lease at
once. Admission runs after any `--after` and `--wait-max-memory-used`
gates and before the final source guard, and it reuses `--wait-poll`,
`--wait-heartbeat`, and `--wait-timeout`. A timeout fails the run with
return code 1; an unusable GPU query fails it with 2.

A lease is advisory. It orders cooperating launches and nothing more:
- it does not cap the payload's allocation;
- it does not stop a process launched outside `agentctl start --gpu-lease`;
- it does not preempt anything.

Admission counts every live lease at the largest of three figures: its
amount, its run's current use, and its run's recent sampled peak. It adds
every compute process no lease owns at that process's current use. A
request fits when that commitment plus the request is at most the device
total. Amounts stay exact rationals, so two `50%` leases fill a GPU
exactly. Memory held outside compute processes, such as driver overhead,
is never committed. Without per-process accounting, the commitment falls
back to the larger of total leases and `memory.used`. Attribution
assumes nvidia-smi PIDs are in the caller's PID namespace. When they are
not, a leaseholder's use also counts as unleased, which over-blocks
rather than over-admits.

Leases live host-wide under `$AGENTCTL_HOME/gpu-leases/` (setting
`AGENTCTL_GPU_LEASE_DIR` overrides it), one JSON file per lease. The holder record names the wrapper's PID, start ticks, process
group, PID namespace, project, job, run, and run dir. Check-and-write
happens under one `flock` on `.lock`, so two runs cannot both claim the
same free memory. A lease ends when its wrapper removes it after the
payload exits, or when `stop` removes the stopped run's leases. A
crashed holder's record is purged by the next admission once its PID no
longer matches. A holder that the caller cannot see (another PID
namespace, sandboxed `/proc`) is presumed alive.

Waiting has no queue order. A large request can wait behind a stream of
smaller ones that keep fitting (see [sketches](agentctl.sketches.md)).

## Machine-wide home

`$AGENTCTL_HOME` (default `~/.agentctl`; settable only in the environment)
holds what every project on the machine shares:

```text
~/.agentctl/agentctl.env       # machine-wide defaults and settings
~/.agentctl/projects/<hash>    # one line: a project root that has launched
~/.agentctl/gpu-leases/        # VRAM leases (§ GPU use and VRAM leases)
```

These three names are reserved. When `~` is itself a project, its project
state (`jobs/`, `runs/`, `active/`, …) shares the directory and never uses
them.

**Configuration.** Each `agentctl.env` is the declarative `KEY=VALUE`
format described under § Contracts. A key fills the payload environment
of a launch, and an `AGENTCTL_*` setting also steers agentctl itself.
Lookup order is:
1. the ambient environment;
2. the project-root `agentctl.env`;
3. `$AGENTCTL_HOME/agentctl.env`.

The settings read this way are `AGENTCTL_SOURCE_GUARD`,
`AGENTCTL_GPU_SAMPLE_SECONDS`, `AGENTCTL_GPU_LEASE_DIR`, and
`AGENTCTL_NO_COMMIT_NOTE` ([AGENT_ENV_VARS](AGENT_ENV_VARS.md) marks them).
Process-context variables such as `AGENTCTL_ROOT` and
`AGENTCTL_LAUNCH_DEPTH` are not settings. The global file lives outside
any checkout, so it is never part of source admission; its hash and key
names are recorded in run state as `global_env`.

**Cross-project views.** Every `start`/`smoke` writes its project's
pointer. `list --host` runs the ordinary `list` for the invoking project,
then for each other pointed-to project that still has `.agentctl/jobs/`,
most recent first. It prints one host-wide GPU summary on top and the
other options apply per project; `--json` nests each project's envelope
under `projects`. `wait PROJECT:JOB` (mixable with local names) reads
that project's job on each poll. PROJECT is a path, or the directory
name of a pointed-to project when unique; an unknown or ambiguous name
fails before waiting. A foreign project is always read by running
agentctl with that project as `AGENTCTL_ROOT`, so it alone writes its
state. Each read costs one agentctl start-up, roughly 0.2–0.3 s. A read
that times out, cannot start, or exits unavailable or temporary (69, 75)
warns on stderr and is retried on the next poll, using the last state read;
after five such polls in a row the wait fails. An unknown job, a usage
error, or unreadable output fails at once.

## Fleet capacity watch

`fleet-watch` is one wait across the local GPU and any number of
named SSH workers. It exists to replace agent-authored polling loops: the
calling agent supplies the free-VRAM requirement of the smallest worthwhile
on-deck run, receives no output while the condition is false, and regains
control when capacity is durable or a watched job ends.

The local target is implicit. Remote targets are additive and probed
concurrently, so one slow SSH round does not multiply by the worker count:

```bash
~/agents/agentctl fleet-watch \
  --target hi=ubuntu@172.18.93.214 \
  --target g7=ubuntu@54.175.245.181 \
  --root hi=/local/draft \
  --root g7=/local/draft \
  --ssh-arg=-i \
  --ssh-arg=/home/graehl/.ssh/id_ed25519_rws \
  --min-free-memory 30000 \
  --timeout 3300
```

`--min-free-memory` is available VRAM, not a nearly-idle used-memory
threshold. A 96-GiB GPU already using 60 GiB is therefore eligible for a
30-GiB run when the remaining headroom is durable. The foreground process is
a blocking primitive, not a dashboard: it emits nothing until a wake
condition is satisfied. Its one flushed stdout event follows the shared
`acli` contract: compact JSONL for agents and pipes, pretty JSON for an
interactive human, with `--compact`, `--json`, `--pretty`, and `--full`
overrides. Structured errors are the last stderr line and use the common
usage, not-found, and unavailable exit classes.

Every wake event has `kind: "fleet_watch"`, a definitive `reason`
(`capacity_available`, `work_ended`, or `timeout`), an `events` list naming
the capacity/job/PID transition, and a `fleet` snapshot. Fleet rows include
the target, GPU, free memory, capacity verdict when requested, and known
native jobs or watched PIDs. `--full` adds host, total/used memory, power,
utilization, GPU process IDs, and capacity reload-risk evidence. This keeps
the default result compact without making the detailed state unrecoverable.

One sample never releases the wait. With the default ten-second poll:

- two consecutive qualifying samples establish ordinary capacity;
- six are required if a PID seen on the GPU disappears from the GPU process
  list but remains alive, because the process may be between unload and
  reload;
- three are required when GPU-process enumeration is unavailable.

Any below-threshold sample silently resets the candidate. A capacity event
names free memory, the requested minimum, sample count, native jobs still
running, and any watched completions accumulated while
`--no-wake-on-job-end` was active.

Native job awareness is opportunistic. On local and SSH targets with
`agentctl`, the watcher automatically discovers jobs live at entry or later,
then reports their terminal status, elapsed time, and return code. A named
`--job NAME=JOB` may also be supplied. Job/PID endings wake the agent by
default so it can do a rough result check before filling the capacity;
`--no-wake-on-job-end` deliberately sleeps through them and waits for GPU
capacity instead, so it is valid only with `--min-free-memory`.

The local target always means the invocation project's agentctl state. A
named `HOST=local` target may select its GPU or jobs explicitly, but its
`--root` must resolve to that same project. Use a separate invocation for a
different local project; accepting the path while reading the invocation
project would silently monitor the wrong jobs.

Foreground invocations should use a sub-hour timeout (`--timeout 3300` is
the normal 55-minute bound) so the agent periodically regains control even
when no resource or job transition occurs. The verb defaults to that bound;
`--timeout 0` is the deliberate unbounded override. A timeout is itself a
wake: it emits `reason: "timeout"` with an explicit empty `events` list and
the final fleet snapshot, then exits 1.

A fresh remote needs only SSH and `nvidia-smi` for capacity monitoring.
Install-free process monitoring uses `--pid NAME=PID`. If `<root>/agentctl`
is executable, or `agentctl` is on the remote `PATH`, native job state is
added; asking for a named job without either is an error rather than a
silent downgrade.

A remote that launches tracked work has a stronger precondition: its project
root is a Git checkout with the recorded commit available and a clean selected
source scope. Copying `agentctl` alone is enough for monitoring, but an rsynced
source snapshot without `.git` is intentionally rejected as an experiment
source. Transfer named data/artifacts separately and declare them as inputs;
use a checkout (or a future verified snapshot materialization), not a mutable
source rsync, for code.

This verb is a wake point, not a scheduler. Worker provisioning, staging,
successor choice, launch, result interpretation, and artifact copy-back
remain explicit agent actions after it returns. A copied remote `agentctl`
is useful for native job state and launches but is never a prerequisite for
capacity monitoring.

## Cross-session Spot GPU registry (`spot`)

`agentctl_plugins/spot.py` registers `agentctl spot {register,list,lease,release,priority,terminate,prune}`
backed by an `flock`-guarded JSON registry at `$AGENTCTL_HOME/spot/workers.json`
(override via `AGENTCTL_SPOT_STATE`). Sessions register live Spot workers,
query free VRAM (`list --min-free-vram`), and hold refcounted per-GPU VRAM
leases so concurrent sessions pack onto warm multi-GPU workers without
premature teardown:

- `lease --gpu any` ranks GPUs on the named worker that fit the request.
  Busy GPUs must also have the configured headroom. Placement considers
  aloneness first, urgency second, then packs onto the smallest sufficient
  busy GPU. Both preferences range from 0 to 1 and default to 0. `--exclusive`
  sets aloneness to 1 and `--priority deadline` sets urgency to 1. Either
  permits sharing when necessary. The lease response lists the selected GPU
  and the jobs on it.
- `register` refuses shrinking `--gpus` or `--vram-gib` below active per-GPU
  leases and refuses resurrecting a `terminated` worker.
- `release` is session-scoped by default (`--all-sessions` overrides) and
  enters a draining grace window on refcount 0 (`--immediate` skips it);
  `terminate` refuses active leases or draining windows unless `--force` is
  passed. Operational policy lives in `topics/cloud-gpu.md` § Cross-session
  Spot GPU sharing and priority.

## Job-completion wake

`agentctl_plugins/wake.py` closes the
Codex dead-stop gap (`AGENTS.codex.md § Turn-End Is A Dead Stop`): a
supervised launch may inherit canonical
`AGENT_SESSION_WAKE_URL`/`AGENT_SESSION_WAKE_TOKEN` or YA's transitional
`YEP_SESSION_WAKE_URL`/`YEP_SESSION_WAKE_TOKEN` pair. The canonical complete
pair wins; otherwise the complete legacy pair is accepted without mixing names.
The plugin arms on launch-depth-0 launches carrying a pair (`--no-wake` opts
out), and `on_finish` — called by detached `_run-child` finalization for both
pre-payload failures and payload completion — POSTs a one-line completion
summary (`[agentctl-wake] job <name> finished returncode=<rc> …`) back to the
launching session, which also settles the run's
[session wait](#ya-session-waits). The wrapper survives agent teardown with the
launch-time env.
The wake appends the last non-empty log line for a failed job, never follows HTTP
redirects with the bearer credential, and persists no URL or token in run state.
Best-effort:
stdlib HTTP with a three-second timeout, one retry, then one log line and stop;
YA heartbeat turns are the backstop. The name-by-name child behavior is in
[`AGENT_ENV_VARS`](AGENT_ENV_VARS.md); the endpoint, token, delivery-time gate,
resume-on-wake rules, and provider-CLI fallback contract live in YA's
`topics/session-wake.md`.

## YA session waits

Under YA, agentctl registers what the session is waiting for through HTTP API
v0 (`~/ya/topics/http-api-v0.md` § Session waits, revision `2026-12-28.1`), so
the UI and supervisors can see it. `agentctl_ya_waits.py` owns the connection,
field bounds and failure policy. The waits are display only: they deliver no
wake and never change a command's result.

| Source | Registered | Settled |
|---|---|---|
| `agentctl` (`agentctl:<job>:<run_id>:<random>`) | `start`, when a completion wake is armed; before launch, so an instant run still finds its wait | `on_finish`, by the wake itself: `completed` for 0, `cancelled` when the payload died of SIGHUP, SIGINT or SIGTERM, else `failed`. `on_terminated`: `cancelled` for `stop`, `failed` for a wrapper found dead. `on_launch_aborted`: `cancelled` for an interrupt, else `failed` |
| `agentctl-wait` (`agentctl-wait:<jobs>:<pid>`) | `agentctl wait`, before its first sleep; never when already satisfied or inside a job | On exit: `completed` or `failed` by the returned code; `cancelled` on timeout, interrupt or error |

`ya_wait_id` and `ya_wait_session_id` in run state name the registered wait;
the credential and address are never persisted. `watch`, `wait-gpu` and
`wait-work` register nothing.

- **Settled by the wake.** YA revokes the v0 connection when the session's
  provider process ends, which an idle session's does, but the wake credential
  outlives it. So the wake POST also carries `resolvesWaitIds`, `waitStatus` and
  `waitOutcome`, and YA settles the wait as it accepts the wake. Older servers
  ignore those fields. The v0 `resolveWait` is the fallback for a wake that
  failed or was not sent.
- **Older YA.** A server without `sessionWaits`, or answering any of these
  routes with 404, 405 or 501 and no missing-session or missing-wait code, gets
  one stderr note per process suggesting an upgrade.
- **Other failures.** One stderr note (the run log, once detached), no retry,
  and after a transport failure no further attempt in that process. A note
  repeats only error codes agentctl knows, since any other text could echo the
  credential.
- **Time.** Each request, answer included, gets 2.5 s in all. Registering for
  `agentctl wait --timeout` also stops at that timeout; settling afterwards can
  add up to 2.5 s.
- **Interrupted registration.** The ids are recorded before the create request,
  so a wait the server admitted is settled even if its reply never arrived.
- **Stale waits.** A run that ends without a wake (stopped, or its wrapper
  killed) after the v0 connection is revoked cannot settle its wait. YA orphans
  a `process-session` run's wait once the wrapper pid is gone, but does not
  probe `systemd-user-service` waits: those stay pending until `expiresAt`
  (24 h, or twice a longer estimate; at most 30 days).

## Hook surface

All hooks are optional; the base calls them via `getattr` and a small
`_call_hook` / `_first_hook` dispatcher.

| Hook | Phase | Effect |
|------|-------|--------|
| `register_args(parser)` | parser build | Add args to `start`/`smoke`. Called once per parser. |
| `register_verbs(subparsers)` | parser build | Add top-level subcommands. |
| `on_start(args, state, env)` | pre-launch | Mutate `state` and `env` before subprocess fork. |
| `on_launch_aborted(state, env, error)` | `on_start` or the launch raised | Undo what `on_start` registered elsewhere: no wrapper owns the run, so nothing else will. |
| `on_launched(state, env)` | post-launch | Read the recorded wrapper pid and unit. The wrapper owns `state` by now, so do not write it. |
| `default_output_path(args, run_dir) -> Path \| None` | pre-launch | First non-None wins. Used when user did not pass `--output`. |
| `on_meta_built(state, meta_text, *, output_path, log_path, build_meta) -> str \| None` | post-meta | Write sidecars; return updated meta text or `None`. `build_meta()` rebuilds with current state. |
| `on_finish(state)` | post-child-exit | Update plugin-owned completion artifacts after outputs are stat'd. |
| `on_terminated(state)` | stop, or a dead wrapper observed | The run ended before its wrapper could call `on_finish`. |
| `on_status_print(state, lines)` | status print | Mutate the bits list appended to the one-line status. |
| `on_note(state, note, stamp, *, meta_path, meta_text)` | `note` verb | React to post-run analysis note. |
| `on_restart(state, args)` | restart | Refill plugin-specific args on the rebuilt namespace. |

## State schema

The base writes a flat dict to `state.json`. Canonical keys (read freely):

`job`, `launch_name`, `run_id`, `serial`, `mode`, `status`, `started_at`,
`finished_at`, `returncode`, `pid`, `pgid`, `payload_pid`,
`payload_started_at`, `launch_wait_seconds`, `launch_backend`, `service_unit`,
`pid_namespace`,
`pid_start_ticks`, `pid_cmdline`, `argv`, `cwd`, `log_path`, `headline_path`,
`output_path`, `meta_path`, `state_path`, `exit_status_path`, `run_dir`,
`runtime_estimate`, `runtime_estimate_seconds`, `context_note`,
`pre_run_note`, `post_run_note`, `post_run_noted_at`, `analysis_notes`,
`depends_on`, `wait_on`, `wait_after`, `queued_at`, `source_env`,
`project_env`, `global_env`, `git_branch`, `git_commit`, `source_snapshot`,
`machine_snapshot`, `launch_gpu_stats`, `gpu_lease_specs`, `gpu_leases`,
`gpu_lease_poll`, `gpu_lease_heartbeat`, `gpu_lease_timeout`,
`vram_peak_mib`, `ya_wait_id`, `ya_wait_session_id`.

`gpu_lease_specs` holds the requested specs with explicit GPU indexes;
`gpu_leases` holds what was granted (`lease_id`, `gpu`, `spec`, exact
`mib`). `vram_peak_mib` maps GPU index to the run's sampled peak MiB.

`pid`/`pgid` identify the detached wrapper. `launch_backend` is
`systemd-user-service` or `process-session`; service-backed runs also record
`service_unit`. `payload_pid` identifies the user process, and
`payload_started_at` appears only after its `Popen` succeeds; that field starts
the launch-observation clock. `launch_wait_seconds` records the requested
window so `restart` preserves it.

`project_env` is null when project defaults were absent or disabled. Otherwise
it contains `path`, `sha256`, and `keys`; values are deliberately excluded.

`user_argv` preserves the payload argv before translated `--input` and
`--output-arg` declarations are appended. Restarts rebuild translated flags
from declarations against that original argv, preventing duplicate flags.
For run state written before `user_argv` existed, restart removes the exact
declaration-owned suffix from final `argv` before rebuilding it. It refuses a
legacy record whose suffix disagrees with its input/output declarations.

Plugins should write their own keys directly on `state` (the dict is the
in-memory record passed to every hook). Existing convention from the `aim`
plugin: `aim`, `aim_run_hash`, `experiment`, `tags`, `aim_dump_record`. New
plugins should namespace less obviously named additions to avoid collisions.

## Run-tracking framing

Two intended use cases for `agentctl`, both first-class:

1. **Tracked runs.** Default. Every launch writes an Aim-format run record
   under `runs/aim/<experiment>/` (see `aim` plugin and the
   `aim-text-dump-v1` schema). These dumps are the authoritative branch
   record for the run; live `.aim/` is a rebuildable materialization,
   produced by downstream tooling like `import_aim_text.py`. The tracked form
   also enforces commit-aligned source admission and records the selected source
   snapshot plus best-effort host/OS/GPU/cloud identity.
2. **Trivial / untracked runs.** `--no-aim` opts out of dump writing.
   Useful when the value of running through `agentctl` is just the launcher
   + state-tracking + permission story (an agent with `agentctl` in `PATH`
   does not need raw shell exec rights for routine launches), not the
   research-record story. It bypasses commit-aligned source admission and must not
   produce experimental evidence.

The Aim SDK is **not** required. The plugin writes JSON dumps directly and
says nothing about the SDK during ordinary runs. If the SDK is installed,
users can run `aim up` to browse the materialized view after import. Only
code that actually needs the SDK reports its absence: for example,
`artifact_meta.write_aim_run`, called when a script has Aim mirroring
enabled, raises an `ImportError` naming `pip install aim`.

## Failure visibility ADR

Decision: treat early failures as first-class status output, not as a special
case left to log inspection. The launcher already records child return codes in
`exit-status.json` and refreshes state from that sidecar, so the status layer
can reliably distinguish `finished returncode=0` from `finished returncode=1`
without reading logs. Agents are prone to interpret "no summary rows yet" or
an interrupted polling command as "still running"; surfacing `FAILED` in the
same one-line status path makes the cheap check harder to skip.

Operational consequences:

- Ordinary `agentctl start` observes the first five payload seconds, returns an
  early terminal code, and prints the failed-log tail. Dependency, resource,
  source-admission, and payload-process-creation failures use the same terminal
  finalization path, including completion hooks.
- `agentctl status <job>` is the required truth check after a manual sleep,
  timeout, interrupted tool call, or apparent lack of output.
- In a sandboxed PID namespace, an invisible recorded PID is inconclusive, but
  a visible PID that fails the recorded launch identity (`pid_start_ticks` or
  `pid_cmdline`) is conclusive PID reuse; status refresh may mark that run
  `finished returncode=unknown` rather than keeping it `running`.
- `agentctl list --failed` is the fastest catch-up view for failed runs that
  have aged out of the default recent tail or are hidden by explicit filters.
- Default `list` includes failed finished runs regardless of
  `--completed-min-elapsed`, because a job that failed after 18 seconds is
  often more important than a job that succeeded after 18 seconds.
- `agentctl wait <job> --target not-running` is preferred over ad hoc
  `sleep; cat summary` loops when a run's terminal state matters, because it
  returns nonzero for failed `finished` jobs and prints the log path.

## Wrapper Python resolution

`./agentctl` treats its install directory as `CODE_ROOT` and the invocation
directory (or `$AGENTCTL_ROOT`) as the project `ROOT`. State, logs,
project-relative inputs/outputs, git metadata, and `runs/aim/` records are
rooted in the project; plugin code and shared helper imports are rooted in
`CODE_ROOT`. This lets a single global `~/agents/agentctl` operate inside many
projects without writing their state under `~/agents`.

The wrapper finds a Python ≥ 3.10 by checking, in order:

1. `$AGENTCTL_PYTHON` (explicit override)
2. `.agentctl/python` project pointer file: first non-comment line names the
   interpreter (absolute, `~`-prefixed, or relative to the project root). Use
   this to pin a project whose desired env is shadowed by an earlier match in
   the list below — e.g. a research env carrying extra packages (an experiment
   tracker, say) under a non-default path, losing to a bare project-root
   `.pixi/envs/default`.
3. `.venv/bin/python`, `.pixi/envs/default/bin/python` under the project root
4. `$CONDA_PREFIX/bin/python` (active conda env)
5. `python3.13`, `python3.12`, `python3.11`, `python3.10` on PATH
6. bare `python3` if it is recent enough

Bare `python3` is intentionally last because legacy distros still ship
Python 3.6 there. The wrapper hard-fails with an actionable message if no
suitable interpreter is found.

## Invariants

- The base does not call any plugin's functions directly by name. All plugin
  interaction goes through the hook dispatcher.
- A plugin with a syntax error or failing top-level `import` is skipped
  with one stderr warning; the rest of the launcher continues to work.
- `state["aim_run_hash"]`, when present, is the discovery key used by
  `artifact_meta.find_aim_run_record/text` to locate dumps. The `aim` plugin
  synthesizes this from `state["run_id"]` (24-hex md5); any other plugin that
  populates this key must guarantee uniqueness per dump tree.
- `runs/aim/` is the current canonical dump root. No fallback dump root
  should be used for new writes.
- `.agentctl/` is runtime state and should normally be gitignored. `runs/`
  policy is project-specific: commit `runs/aim/` when a project declares text
  run dumps to be reviewable branch authority; otherwise ignore it as runtime
  provenance.
- Every `agentctl` invocation calls `ensure_state_ignored()` (in `main()`),
  which adds an *uncommitted* `/<path>/.agentctl/` rule to the repo's
  `$GIT_DIR/info/exclude` when git does not already ignore the dir — so the
  state dir stays untracked without editing the project's committed
  `.gitignore`. No-op when `ROOT` is not under git control, when the dir is
  already ignored (probed via a path under it so directory-only patterns like
  `.agentctl/` match before the dir exists), or on any git/fs error
  (best-effort, never the caller's task).

## Catch-up notes

<!-- observed -->
The `fleet` plugin uses `register_verbs` to add a multi-host foreground
monitor without putting SSH or fleet semantics in the base launcher. The
run-record `aim` plugin exercises other lifecycle hooks; together the two
plugins establish both top-level verb extension and launch-lifecycle
extension without direct plugin calls from the base.

<!-- assumed -->
The 24-hex md5-of-run_id synthesis for `aim_run_hash` is collision-safe
within agentctl-generated dumps because run_ids are unique. It is **not**
guaranteed not to collide with externally-generated real Aim hashes;
treat the `agentctl_run_id` field as the truly authoritative identifier
when both are present.

Candidate extensions are kept in [agentctl sketches](agentctl.sketches.md).
