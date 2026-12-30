# Helper scripts

> Repeatable agent operations get a named CLI helper with a tight
> spec — name, UI, post-conditions, 2-3 input/output examples — so
> any agent rebuilds the same tool from spec when missing and
> recognizes broken output without guesswork.

Topic: `helper-scripts`
Governs: adding a helper to ~/bin or scripts/, or using sessions, queued-anchor, session-turn, or ya-v0

## When to add a helper

A helper earns its weight when (a) the inline form has a chronic
fiddly failure mode (≥3 observed across sessions), (b) the operation
is mechanical enough that a script removes ambiguity, and (c) the
post-condition can be expressed as a test the script itself runs
(exit code). Commit-message linting clears the bar; one-off shell
pipelines do not.

## Where impls live

- **Canonical source**: `scripts/<name>` in this repo. Python
  3.10+ pure-stdlib unless a dependency is justified.
  Every helper ships with its initial tested impl — specs without a
  working impl are aspirational, not installable.
- **Runtime install**: `~/bin/<name>` per machine. Agent installs
  on first use (symlink to the canonical source, or copy if the env
  rejects symlinks). Assumption: a Python 3.10+ interpreter is on
  PATH.
- **Local fallback**: if the installed helper fails its own post-
  conditions on a known-good input in this env, replace
  `~/bin/<name>` with a fresh impl built to the same spec — keep
  the name and CLI identical so callers do not change.
- **Project-shaped helpers** (those that know repo-specific
  conventions): repo-local gitignored `scripts/agent/<name>` inside
  the consuming project. Agent rebuilds from spec on first use per
  clone.

## Rebuild trigger

If the named helper is missing on a system, or its output fails its
own post-condition checks against a known-good input, rebuild from
the spec entry below. The examples are the test suite — pass them
all or do not ship the rebuild. Do not invent a different UI.

## Spec entries

### commit-msg-lint

**CLI**: reads a draft on stdin (pipe or file). When no draft is offered
(stdin is a terminal or `/dev/null`), it reads the current `HEAD` commit
message via `git log -1 --format=%B`. On success echoes the checked message
verbatim to stdout, exits 0. On violation lists issues on stderr (one per
line, prefixed `commit-msg-lint:`), exits 1. An empty piped or file draft
exits 2 and prints nothing: in `git commit -F <(commit-msg-fmt … |
commit-msg-lint)` a failed formatter otherwise committed the change under
`HEAD`'s message. No draft and no readable `HEAD` message also exits 2.
Subjects over 65 characters produce an advisory stderr warning without
changing success.

**Post-conditions** (derived from global § Commits):
- aim for subject ≤65 chars (advisory)
- no literal `\n` anywhere in the message (shell-quoting symptom)
- blank line between subject and body if body present
- body lines ≤71 cols, except where the longest single token on
  the line is itself >71 (unavoidable long-token carve-out for
  URLs, paths, identifiers)
- no AI attribution: a `Co-Authored-By:` trailer, a "generated with" banner
  naming an assistant, or a robot or sparkle emoji anywhere

`commit-msg-lint RANGE` checks only the attribution rule, over each commit in
a git revision range, plus bot or vendor no-reply authors and committers. It
names each offender by full SHA: exit 0 clean, 1 found, 2 bad range. It serves pushes from clones without the
`pre-push-no-attrib` hook. A refusal is to be complied with, not argued with;
there is no fix mode, since these markers should not be written at all.

Not enforced (deliberately — these are visual/judgment rules the
linter would mis-fire on): bullet/indent preservation, narrative
quality, presence of `Topic:` trailers, `Known coverage gaps:`
section structure.

**Examples**:
1. Single-line subject `feat: do thing` → exit 0, echoed verbatim.
2. Subject or body containing literal `\n` (e.g. `feat: foo\nbody`) →
   exit 1 and identify the affected subject or line.
3. 70-char subject + valid body → exit 0, message echoed unchanged,
   stderr `warning: subject 70 chars; aim for <=65`.
4. Clean subject, blank line, body line of 85 cols of prose →
   exit 1, `line 3: 85 > 71 cols`.
5. Clean subject, blank line, body line containing a single
   90-char URL with no spaces → exit 0 (long-token carve-out).
6. No stdin in a Git checkout with `HEAD` → lints `HEAD` and echoes
   the commit message on success.

**Canonical source**: `scripts/commit-msg-lint` (in this repo).
**Install target**: `~/bin/commit-msg-lint` (symlink by default).

**Usage**:
```sh
git commit -F <(commit-msg-lint < draft.txt) && rm draft.txt
# or, fail fast before committing:
commit-msg-lint < draft.txt && git commit -F draft.txt
# or, check the current commit:
commit-msg-lint
```

### commit-msg-fmt

**CLI**: `commit-msg-fmt [-m "subject" [-m "para" ...]]`. Writes a
formatted commit message to stdout, exits 0. With no `-m` args, reads a
draft from stdin: the first line is the subject, and contiguous body lines
form paragraphs separated by explicit blank lines. With `-m`, the first
argument is the subject and passes through unwrapped; subsequent arguments
are paragraphs wrapped to 71 cols. `-m` args are joined with single newlines
— **no blank lines are inserted automatically**, unlike `git commit -m -m`.
To insert a blank line, pass `-m ''`. Empty stdin or an empty subject exits 2.

**Post-conditions**:
- output line 1 equals the first `-m` arg or stdin line verbatim
- each body line ≤71 cols (except where a single token in the
  input is itself >71)
- blank lines come only from explicit `-m ''` or stdin blank lines
- output ends with exactly one trailing newline
- literal `\n` in either input form is rejected with exit 1; message
  structure uses real stdin lines or separate `-m` arguments

**Scope limitation**: each `-m`, or each group of contiguous stdin body
lines, is treated as one plain-prose paragraph. Pre-formatted content
(bullets, hanging indents, ASCII diagrams, tables, code blocks) must not be
passed through this formatter — write those messages directly with
`git commit -F` instead. The formatter intentionally collapses internal
whitespace when wrapping.

**Examples**:
1. `commit-msg-fmt -m "feat: do thing"` → `feat: do thing` + newline.
2. `commit-msg-fmt -m "feat: do thing" -m "" -m "Body paragraph
   long enough to wrap across two lines at 71 cols of width."`
   → subject, blank line, body wrapped to ≤71 cols.
3. `commit-msg-fmt -m "feat: do thing" -m "" -m "Para 1." -m "" -m
   "Para 2."` → subject, blank, `Para 1.`, blank, `Para 2.`.
4. `commit-msg-fmt -m "feat: do thing" -m "Body, no blank above."`
   → subject directly followed by body line; commit-msg-lint will
   flag the missing blank.
5. `printf 'feat: do thing\n\nA long body paragraph.\n' |
   commit-msg-fmt` → subject, blank line, reflowed body paragraph.
6. `commit-msg-fmt < /dev/null` → exit 2, `empty stdin`.
7. `commit-msg-fmt -m "feat: do thing" -m "Body\nTrailer"` → exit
   1 and instructs the caller to use a separate `-m` argument.

**Canonical source**: `scripts/commit-msg-fmt` (in this repo).
**Install target**: `~/bin/commit-msg-fmt` (symlink by default).

**Composes with commit-msg-lint**:
```sh
git commit -F <(commit-msg-fmt -m "feat: do thing" -m '' \
  -m "Body paragraph." | commit-msg-lint)
# or reflow and check a plain-prose draft:
git commit -F <(commit-msg-fmt < draft.txt | commit-msg-lint)
```

### at-queue

Sole writer of the clone-local activation store described in
`topics/at-scheduling.md`; provider launch and object-level scheduling judgment
remain outside it. Every
mutation goes through this helper — the store is machine-owned, and callers
must not hand-edit it.

**CLI** (all verbs take `--root <project>`; all emit one JSON line):
- `activate --job <name> --run-after <RFC3339>` — schedule a prompt source and
  record the hash of the bytes being approved. Also the re-approval action
  after a source changes. Replacing a live claim also requires its
  `--occurrence <receipt>`.
- `pause --job <name>` / `resume --job <name>` — stop or restart scheduling
  without discarding the schedule.
- `claim --session <canonical-id> --harness <name> --owner-pid <pid>` —
  atomically claim at most one due job. `--owner-pid` is required and must
  outlive the claim: its process-start identity is the exclusion proof. The
  result includes an opaque `occurrence_id` receipt.
- `done --job <name> --occurrence <receipt> (--run-after <RFC3339> | --park)
  [--status <s>]` — clear only that run occurrence and stamp the outcome.
- `list` — report every job's state and `blocked_by` reason.

**Exit codes**: 0 success; 3 `claim` found nothing claimable; 4 refused, with a
JSON `error` naming what to fix; 2 argparse usage.

**Post-conditions**:
- An absent `<project>/at/` is never created, and a claim that takes nothing
  writes no activation file.
- A tracked `at-activation.json` is refused by every verb, because clone-local
  activation is what stops a `git pull` from scheduling agent work.
- Loading a file at-queue did not write (non-canonical formatting) succeeds but
  emits a `warnings` entry.
- Prompt sources are never rewritten; `activate` and `done` touch only
  activation.
- A same-host claim whose recorded process is gone is re-claimable with no
  heartbeat, lock-breaking, or adjudication. Foreign-host liveness stays
  unknown and blocked.
- A source whose bytes differ from the approved hash is skipped, not run.
- `done` retains the claimed hash rather than approving source edits made
  during the run; stale occurrence receipts cannot alter a newer claim.

**Examples**:
1. No activation → `claim` exits 3 with `{"status":"none","skipped":{}}`.
2. Due `at/review.md` → exit 0 with `job`, `occurrence_id`, `source`,
   `prompt_sha256`, `run_after`; a concurrent `claim` exits 3 with
   `skipped:{"review":"already running"}`.
3. Source edited after activation → `claim` exits 3 with
   `"prompt changed since activation; re-activate to approve"`.

**Canonical source**: `scripts/at-queue` (in this repo). No install is
required; callers use this path only when it exists and is executable.

### session-turn

Sends one user turn to a durable provider session and streams one compact JSON
record per lifecycle event. This is a generic cross-session transport; it does
not select a research advisor or impose an advisor protocol.

**CLI**:

- `session-turn <claude|codex> <provider-session-id> [options]` sends and
  normally waits through terminal;
- `session-turn send <claude|codex> <provider-session-id> [options]` detaches
  after durable host acceptance;
- `session-turn await <submission-id> [--after-cursor <n>] [--timeout
  <seconds>]` replays and follows that accepted submission; and
- `session-turn receipt <submission-id>` performs a point-in-time receipt
  lookup.

Turn options are `[--ya-session-id <id>] [--submission-id <id>] [--cwd
<path>] [--model <name>] [--effort <level>] [--timeout <seconds>]
[--idle-timeout <seconds>] [--origin <user|coordination|rendezvous|automation>]`;
`send` additionally accepts `--eventual` and `--live-only`. `--origin` is
metadata independent of the provider's `user` role; the recipient still sees
an ordinary user message. It defaults to `user`, and only a `user` turn makes
its session the project's rendezvous `latest-session`
([rendezvous](rendezvous.md)). An agent or script
sending a turn on its own initiative passes a non-user origin, normally
`automation`. The combined form additionally accepts
`[--wait-timeout <seconds>]`. The turn body
is stdin. Turn `--timeout` defaults to 30 minutes, accepts 1 second through 2
hours, and bounds queue waiting plus provider work; a native provider CLI owns
its own duration.
Combined `--wait-timeout` begins after host acceptance, defaults to zero (wait
through terminal), and bounds only observation. Await `--timeout` has the same
observer meaning and zero means unbounded. `--cwd`, `--model`, and `--effort`
apply when protocol 3 resumes an absent worker and when native resume is
required. An incumbent provider-host worker retains its owning project and
configuration. stdout is compact JSONL and flushes after every record;
warnings, continuation commands, and native provider diagnostics go to stderr.

**Eventual send and live-only delivery**:

Use `session-turn send <harness> <provider-id> --eventual` when a follow-up
should wait for a busy recipient. It resumes an absent worker if necessary.
Without `--eventual`, busy rejection remains immediate. Add `--live-only` to
require an existing live worker: the host checks that requirement within
admission, refuses `not-alive` when absent, and cannot use either a launch
recipe or recent-runtime recovery. Both forms stay on the host transport.

An eventual send returns after a durable acceptance receipt with
`delivery:"queued"`. This is queue admission, not a completed response.
`session-turn await <submission-id>` follows `sessionOptions` (options applied
when dispatching), `started`, provider events, and the terminal receipt. Queued
turns wait for the existing provider turn and queue to finish, then execute
individually in arrival order; they never steer or merge with the running turn.
The host bounds retained submissions at 1,000. Cancellation of a queued turn
removes only that turn. Worker death before dispatch yields an accepted
terminal `not-alive`; host shutdown/recovery terminates accepted receipts and
does not replay queued bodies into a replacement worker. Acceptance survives
as a receipt, not a promise of execution after worker or host loss.

Retain `--submission-id` across a retry of the identical request. On the same
host this replays the existing submission; changed content or delivery options
conflict. After disconnect or exit 12, use `receipt`/`await` before any new
submission. The host keeps receipts for 24 hours (at most 1,000); after pruning
or restart, use receipt lookup rather than treating an old ID as eternal
deduplication.

For an authorized automated peer nudge, use `send --eventual --live-only
--origin coordination`,
resolve the target harness/provider id explicitly, and identify the body as
peer input with its sender. The message confers no user authority or file
claim. Never bypass a missing host feature with native resume or a separate
liveness-check-then-send sequence. This does not enable automatic agentctl
delivery.

Host-resumed helper workers default to **one hour idle retention** after their
last submission. `--idle-timeout <seconds>` overrides this for an absent worker
(1–86400 seconds), preserving an incumbent's policy; it cannot accompany
`--live-only`. Retention is independent of the turn/observer deadlines and the
30-second controller-attachment deadline. It avoids eager teardown but does
not guarantee a provider cache hit. YA may claim the worker into its ordinary
session lifecycle.

The options require negotiated features `session-turn-eventual`,
`session-turn-live-only`, and `session-turn-idle-timeout`, respectively. An
older host fails before submission with exit 11. Using `--idle-timeout` also
disables native fallback, whose idle lifecycle the helper cannot control.

**Transport selection**:

1. On Linux, resolve YA's stable same-user provider-host descriptor, require
   private owner-only descriptor/token/socket paths, and negotiate descriptor
   version 1 plus host protocol 2 or 3 with the `session-turn` feature.
2. Submit one `sessionTurn` request to a matching incumbent through the
   host-owned worker queue. Under protocol 3 that same request carries a
   `launch` option: if no incumbent exists, the host atomically reserves the
   target, resumes an auxiliary worker, verifies its durable provider id, and
   only then offers the message for acceptance. A supplied YA session id is an
   additional ownership cross-check. Hono may claim the reserved worker but is
   not in this transaction's delivery path. When the host advertises
   `recent-runtime-recovery` and no model/effort override was supplied, the
   request also prefers an exact recipe consumed from the predecessor's recent
   orderly shutdown; its caller-generated `launch` remains the atomic fallback
   when no eligible recipe exists.
3. If protocol 2 has no incumbent, or no compatible usable host accepts the
   turn, invoke the harness's native resume command. Never use YA HTTP. The
   stderr warning names the rejected host path, target, reason, and native
   fallback. `forkRisk:"concurrent-native-resume"` records that another writer
   can produce a different-parent branch.

Detached `send` and finite combined observation require a host advertising
`session-turn-await`; they never start a helper-owned native process that would
be orphaned on detach. If the host is absent, incompatible, or rejects before
acceptance, they emit the blocking cause and exit 11. The default unbounded
combined form retains native fallback.

The stable wrapper records are `transport`, `accepted`, `providerEvent`,
`interruptRequested`, `waitExpired`, and terminal `terminal` or `error`. Turn
records name the selected `transport`, `harness`, durable `providerSessionId`,
and `submissionId`; await records necessarily identify transport and
submission. Host records include a cursor equal to the retained record count
through that record. Host-normalized provider events retain their `message`;
native JSONL records live under `providerRecord`. Terminal records carry the
host receipt or a native `native-record:<count>` watermark. `transport`
records report `resumeIfAbsent` and `resumeRecentRuntime` where applicable. A
caller has not received the result until it reads a terminal `terminal` or
`error` record. A shell or tool yielding partial JSONL while the helper remains
running is not completion.

One send creates exactly one logical provider turn with one terminal boundary,
although any number of provider events, tool cycles, status records, or
compaction boundaries may precede it. `await` addresses that submission, never
all activity on a session. Omitting `--after-cursor` replays from record zero;
supplying the last observed cursor drains only later records. After the host
has pruned the in-memory stream or restarted, await can return its durable
terminal receipt but cannot recreate discarded provider events.

**Exit codes**: 0 completed, or durably accepted for detached `send`;
10 provider failed, a queued recipient died, or the submitted turn was
interrupted; 11 transport failed before acceptance; 12 delivery is uncertain
after acceptance; 13 the observer deadline expired while the accepted turn
remains active or available for later observation; 2 argparse usage. Exit 13
emits a nonterminal `waitExpired` record with the latest cursor and prints the
exact `session-turn await ... --after-cursor ...` continuation command to
stderr. It does not interrupt, cancel, or resubmit the provider turn. The
session can remain busy until that already accepted turn reaches terminal.

**Post-conditions**:

- Host dispatch uses only the documented host control socket and
  `sessionTurn`; it never attaches as a Hono controller, opens a worker socket,
  or writes provider-child stdin.
- Protocol 3 incumbent selection, absent-worker resume, and message offer are
  one receipt-keyed `sessionTurn` transaction. The helper does not first
  provoke an unavailable result and then issue a separate launch request.
- One client-generated submission id follows the turn across host receipt
  lookup and native fallback. A host error explicitly marked unaccepted, or a
  post-disconnect `sessionTurnStatus` result proving no receipt, permits native
  fallback. Any accepted or uncheckable delivery blocks fallback and exits 12.
- `send` stays connected through `accepted`, then closes only its listener.
  `await` uses `awaitSessionTurn` with an explicit or zero cursor and follows
  only that receipt-keyed submission. Neither observer disconnect nor exit 13
  cancels host-owned work.
- Ctrl-C requests `interruptSessionTurn` for a hosted submission. On native
  fallback it signals only the helper-created process group, with bounded
  escalation; neither path kills an unrelated incumbent session.
- Native fallback launches with the supplied target YA session, or otherwise
  the target provider session, as `AGENTCTL_SESSION_ID`; it uses the target
  harness as `AGENT_LAUNCH_HARNESS`. It removes caller-owned provider ids,
  launcher/route/backend and initial model/effort facts, agentctl launch-depth
  state, YA's Bash bridge, and both canonical and legacy session wake/browser
  capabilities. Unrelated configuration, including `AGENT_GUARD`, remains
  inherited. The complete name-by-name boundary is in
  [`AGENT_ENV_VARS`](AGENT_ENV_VARS.md) § Fresh native session boundary.
- Native acceptance requires both a successful write/flush of the complete
  turn body and a harness-recognized provider JSON lifecycle record. Non-JSON
  warnings and unknown JSON records remain provider events but cannot prove
  acceptance. A process that exits without both conditions is a transport
  failure before acceptance; stderr states that an active writer or invalid
  resume handle may be the blocking cause.
- Provider output is consumed and emitted line by line. A compaction event is
  an ordinary provider event and does not replace terminal receipt tracking.
- The wrapper accepts at most 900 KiB for one turn and never loads or replays a
  whole provider conversation.

**Examples**:

1. `session-turn claude <provider-id> < review.md` with a compatible incumbent
   emits `transport:provider-host`, `accepted`, provider events, then a terminal
   receipt without starting a second Claude resume.
2. With protocol 3 and no incumbent, the same command resumes an auxiliary
   worker inside that `sessionTurn` request, reports `resumeIfAbsent:true`, and
   reaches acceptance without Hono. Explicit cwd/model/effort values become
   launch and reattachment facts; the host reaps an unclaimed auxiliary worker
   after its one-hour idle deadline (or the supplied `--idle-timeout`).
3. The same command with no descriptor emits the native-resume fork-risk
   warning, wraps Claude's stream JSON, and exits according to the native
   process result. Native Claude can form a different-parent branch under
   concurrent resume; native Codex refuses an active writer. Without explicit
   overrides, either native CLI may use its current model/effort defaults.
4. A socket disconnect after `accepted` never starts native resume. The helper
   checks `sessionTurnStatus`; if no terminal receipt is reachable it emits
   `uncertain-after-acceptance`, includes the exact `session-turn receipt`
   command, and exits 12.
5. `session-turn send codex <provider-id> --submission-id S` emits acceptance
   and returns. `session-turn await S --after-cursor 1 --timeout 30` drains
   later records. If that observer deadline expires, exit 13 and stderr provide
   the next cursor-bearing await command while the original turn continues.
6. After an orderly host restart, a feature-capable combined/send request with
   no explicit model/effort asks the host to prefer the predecessor's exact
   launch recipe. The same request carries its ordinary launch recipe as an
   atomic fallback; no failed lookup or Hono round trip comes first.

**Canonical source**: `scripts/session-turn` (in this repo).
**Install target**: `~/bin/session-turn` (symlink by default).

### ya-v0

Thin `acli: 1` Node driver over Yep Anywhere's HTTP API v0 for creating,
supervising, and controlling Codex (`gpt-6.2-astra`, etc.), Claude (`opus`,
etc.), and Antigravity sessions on the operator's logged-in subscriptions
(never `~/keys.sh` API keys). Works over `AGENT_YA_V0_SOCKET` (Unix HTTP),
`AGENT_YA_V0_URL`, or `AGENT_SERVER_URL` (`X-Yep-Anywhere: true`), and
addresses remote peer YA servers via `--server <serverId>`.

Use `ya-v0` for **supervised delegated implementation and independent review**
across harnesses (in contrast to `document-annotate`, which is for tool-free
fixed-prompt batch annotation). Requires `agentApiEnabled` and
`agentApiManagementEnabled` on the target YA server (`ya-v0 status --text`
reports `management=true`). Always pass `--cwd <owning-repo>` (never a `/tmp`
scratch directory; pass scratch or patch paths in the prompt instead) and a
standardized `--api-client <tag>` from this small set so YA groups automated
sessions cleanly without spawning one-off sidebar folders or per-tag Codex boot
homes (put author/topic detail in `--title`):

- `review` — all independent / harsh / diff reviews (regardless of author,
  reviewer model, or topic).
- `subagent` — delegated implementation, research, or smoke-check workers.
- `batch` — automated batch annotation or evaluation loops (use a dedicated
  pipeline tag only for high-volume recurring campaigns).

Claude sessions started this way
have no MCP servers or claude.ai connectors; do connector work in the
hand-started session.

**Always stop finished one-shot/unsupervised sessions:** When a script or
caller drives a single-shot or batch job via `ya-v0 new` (including reviews
and multimodal annotation batches), record the returned `sessionId` and run
`ya-v0 stop <sessionId>` in a `finally` cleanup path once the turn completes
(or fails). Leaving finished CLI-launched sessions running holds provider
processes and inotify watchers until the server's interactive idle timeout
(often many hours), long past provider prefix/KV-cache retention.

**CLI** (global flags: `--server <id>`, `--socket <path>`, `--url <url>`,
`--token <tok>`, `--json` [default], `--pretty`, `--text`, `--acli-quiet`):

- Discovery: `status`, `servers`, `projects [--match <path>]`,
  `models --provider <codex|claude|antigravity> [--routing direct|aar]`,
  `usage [--provider <id>]` (remaining 5-hour/weekly/model limits of direct
  logins; Claude and Codex read live, Antigravity only YA's last reading; an
  older server returns 404),
  `sessions [--project <id>|--cwd <path>] [--api-client <name>] [--limit N]`.
- Lifecycle & turns (prompt from `--prompt <text>` or stdin):
  - `new [--provider <p>] [--cwd <path>|--project <id>] [--model <id|short name>]
    [--thinking <lvl>] [--permission-mode <default|acceptEdits|plan|bypassPermissions|auto>]
    [--routing direct] [--api-client <name>]
    [--boot-none|--boot-text <str>|--boot-file <abs-path>]
    [--idempotency-key <key>] [--detach] [--wait-timeout <s>] [--no-block-exit]`.
    Without `--provider` the model name picks it (`opus`, `sol`, or a name saved
    in YA); an older server refuses that.
  - `send <sessionId> [--prompt <text>|--compact [--instructions <text>]]
    [--idempotency-key <key>] [--detach] [--wait-timeout <s>] [--no-block-exit]`
  - `follow <sessionId> [--after <cursor>] [--timeout <s>] [--no-block-exit]`
  - `read <sessionId> [--limit N] [--tail-compactions N]`
  - `scope <sessionId>`: brings the session's readable conversation file on the
    server's host up to date and prints its path, with the user's first and
    latest messages and the native transcript path. The file has everything both
    sides said and the transcript line of each item; Claude, Codex and Pi only.
    An older server returns 404
  - `receipt <receiptId> [--follow] [--timeout <s>]`
- Control: `requests <sessionId>`,
  `respond <sessionId> <requestId> --allow|--deny`, `inputs <sessionId>`,
  `cancel-input <sessionId> <inputId>`, `cancel <sessionId>`,
  `stop <sessionId>`.

**Exit codes** (aligned with `session-turn`): `0` completed; `2` usage; `4`
not found/unauthorized/management disabled; `10` provider/launch failure; `11`
transport failure before acceptance; `12` uncertain after acceptance (inspect
via `ya-v0 receipt <id>`); `13` observer `--wait-timeout`/`--timeout` expired
while turn continues (emits exact `ya-v0 follow ...` resume command); `14`
blocked on pending permission request or Claude `AskUserQuestion` (inspect via
`ya-v0 requests <id>`, then `respond` or `cancel`).

**Examples**:
```bash
# Discover live model IDs and verify v0 management is enabled
ya-v0 status --text
ya-v0 models --provider codex --text
ya-v0 models --provider claude --text

# Supervised Claude Opus impl session (virgin boot, direct subscription)
ya-v0 new --provider claude --cwd ~/agents --model opus --thinking high \
  --routing direct --permission-mode bypassPermissions \
  --api-client subagent --title "Implement X" --boot-none --wait-timeout 600 \
  --prompt "Implement X and run tests."

# Supervised Codex 6.2-Astra impl session (direct subscription)
# --boot-none works on Codex with a YA server built from 2026-12-23 or later;
# an older server can end in launch_uncertain, so omit it there.
ya-v0 new --provider codex --cwd ~/agents --model gpt-6.2-astra --thinking high \
  --routing direct --permission-mode bypassPermissions \
  --api-client subagent --title "Implement Y" --wait-timeout 600 \
  --prompt "Implement Y and run tests."

# Follow-up turn and clean teardown
ya-v0 send <sessionId> --wait-timeout 600 --prompt "Address review feedback."
ya-v0 stop <sessionId> --text
```

#### Independent review through `ya-v0`

The global rule *Review after implementing* (`AGENTS.global.md` § Code
quality) says when. Fresh context is most of the value: the reviewer has not
absorbed the author's assumptions, and the author's context is not spent on
the search. A second vendor's model may also notice what the author's model
tends to miss in security, code taste, or tracing executions.

1. Fix what is reviewed. The review can come before the commit, which spares
   fix-up commits: save `git diff HEAD -- <paths>` to a patch file, name any
   new untracked files, and leave those paths alone until the review ends. For
   committed work, give the range `<base>..<end>` as SHAs.
2. Run `ya-v0 usage --text`. A provider shown `unavailable` probably has an
   expired login, which only the user can renew: report it once and take the
   other provider. Skip one with little left, too.
3. Choose the model, by the newest version the provider accepts: Codex
   `gpt-6.2-sol` for code Claude wrote, Claude `opus` for code Codex wrote,
   either one for other authors. Prefer Codex for kernels and ML training,
   which Opus 5.6 restricts. `ya-v0 models` can list older models than the
   provider accepts; `~/.codex/config.toml` names the one in use.
4. Launch it as a background command and go on with work that does not touch
   the reviewed files:

```bash
ya-v0 new --provider codex --cwd <repo> --model gpt-6.2-sol --thinking high \
  --routing direct --permission-mode bypassPermissions --boot-none \
  --api-client review --title "Review: <short topic>" --wait-timeout 1800 \
  --prompt "$(cat brief.md)"
```

The brief names the repository, the patch file or range, what the change is for, any
decision of the user's that is not up for review, the test command, and where
scratch files go. It asks for `~/agents/skills/harsh-review/SKILL.md` over that
change (for a patch, without the skill's marker and range records, which need
commits), with each finding reproduced where possible, and says to change no
tracked file, commit nothing, and start no agents. Leave out your own doubts
and conclusions, which would anchor the reviewer.

5. The command may end before the review does: exit 11 or 13 is only the
   watching that stopped. `ya-v0 read <sessionId>` shows `activity`; while it is
   `working`, go on with `ya-v0 follow <sessionId>`.
6. Confirm each finding against the code before acting on it, then
   `ya-v0 stop <sessionId>`.
7. Mark the review session's disposition so inspecting it in YA later shows
   that the caller received and handled it (since `--boot-none` reviewers emit
   no `[YA-DONE]` block or file): run `ya-v0 label <sessionId> acted` (or
   `clean` / `gap-filed`) and optionally prefix its title with the short
   outcome or commit SHA (`ya-v0 title <sessionId> "[fixed <sha>] ..."`).

If the launch fails, or the turn ends on a login, usage limit or refusal, stop
that session and give the same brief to a subagent of your own model. Where
there are none, review the change in your own session, reading the diff afresh.

**Canonical source**: `~/ya/scripts/ya-v0.mjs` (tests: `~/ya/scripts/ya-v0.test.mjs`).
**Install target**: `~/bin/ya-v0` (symlink).

### web-identity-consent

Returns the user's consent decision for disclosing identity to one web route.
It classifies intent only: identity values and credentials never enter its
arguments or output. The governing authorization boundary is
[`web-identity`](web-identity.md).

**CLI**: `web-identity-consent <url> --disclosure
<anonymous|account|contact> --action <read|write> [--config FILE]`. It is acli
baseline. The default config is the private, git-excluded
`~/agents/web-identity-consent.toml`. It emits one record containing `decision`,
normalized `origin` and `path`, disclosure, action, config path, and the matched
rule's non-secret reason when present. Exit 0 means `allow`, 3 means `ask`, 4
means `deny`; usage or invalid policy exits 2 with an error envelope.

**Post-conditions**:
- `anonymous` is allowed after URL validation without reading identity policy;
  it means no account, credential, cookie, contact field, or handle is sent.
- Missing config or no matching `account`/`contact` rule returns `ask`, never an
  inferred allowance.
- Origins match exactly after normalizing scheme, IDNA host, and default port;
  a suffix lookalike, subdomain, other scheme, or other port does not inherit.
- The longest matching path prefix wins. A prefix matches a complete path
  segment, and equal-specificity conflicting decisions invalidate the policy.
- The checker never follows a redirect, performs a network request, or reads an
  identity value. Callers check every effective destination independently.
- An allowance reports identity consent only. It never reports that the
  request's write or other side effect is authorized.

**Examples**:
1. Missing config plus `https://example.com --disclosure account --action read`
   → `ask`, exit 3.
2. An exact `https://github.com` account rule → `allow`; the same request to
   `https://github.com.evil.example` → `ask`.
3. An account allowance plus `--disclosure contact` → `ask`; classes do not
   imply one another.

**Canonical source**: `scripts/web-identity-consent` (in this repo).
**Install target**: `~/bin/web-identity-consent` (symlink by default).

### build-boot

Compiles the one instruction file each harness protects across compaction.
A read that fires every session costs a second copy of text the session
already needs; a protected file keeps it without the read. So the boot
carries what every session would otherwise load: the global policy, the
activity routes, and `AGENTS.user.md`. It also builds
`AGENTS.boot.<harness>.md` for each present Codex, Claude, Grok, Copilot, or
`agy` supplement. Each boot ends with the supplements its entry in the script's
`PROFILES` table names: the harness supplement, then model and launcher
supplements. That table is the one statement of which supplement
applies when. A supplement every session of that harness needs is appended
under `# <Scope> policy (compiled from AGENTS.<name>.md)`; one that depends on
the model or launcher is appended with an opening "Applies only when …" line;
a large conditional one contributes a single read-when line under
`# Supplements to read when they apply`. A supplement file that is absent is
skipped. The shared `AGENTS.boot.md` carries the `None` profile.

Any compiled source may withhold lines from named harness boots:
`<!-- omit:begin claude, codex -->` … `<!-- omit:end -->`, each marker alone
on its line. Those harnesses' boots lose the block; every other boot, the
shared boot, and `AGENTS.on-compact.md` keep its lines and lose only the
markers, so a block may split a paragraph. An unknown harness name, a nested
or unclosed block, or a stray end fails the build (exit 4), naming the
source file and its line; so does any marker in a read-when supplement,
which sessions read uncompiled. Use it for a rule
that one harness's population makes dead weight while others still need it;
a rule only one harness needs belongs in that harness's supplement.

**CLI**: `build-boot [--repo <dir>] install [--check]`,
`build-boot build [--check] [--index] [--output <path>]`, and
`build-boot link [--check] [--to-global]`; acli baseline with completion.

**Post-conditions**:
- `install` runs `build`, then `link`, then adds the repository's pre-commit
  hook (`build --index`) if absent, and emits the three results in that order.
  Run it after every clone or pull, since neither the boots nor the hook are
  in git. A hook that does not call `build-boot`, or a configured
  `core.hooksPath`, is reported on stderr and left alone. It creates no
  harness links: when none loads this checkout, `link` says on stderr to run
  `install-agents install`.
- `build` regenerates the section of `AGENTS.global.md` between the
  `BEGIN/END generated: activity routes` markers from the Governs rows of
  `GLOSSARY.agents.md`, grouped by the script's `GROUPS` table under one
  shared condition each. A topic no group names lands in *Other
  activities* and is listed in `unclassified_topics`. It then writes the
  git-excluded `AGENTS.boot.md`: the global policy followed by
  `# User policy (compiled from AGENTS.user.md)`. Personal policy therefore
  never enters the tracked global file.
- `--index` also rewrites the section inside the staged `AGENTS.global.md`
  blob from staged glossary/topic sources, so unstaged edits stay out of the commit. The
  `~/agents` pre-commit hook runs `build --index`.
- `build` also compiles the mandatory-reread registry from topics with
  `Mandatory-reread:` metadata; the marker convention is in
  `topics/topic-doc-format.md`. For every topic with marked essential content,
  it writes adjacent `.mandatory-reread.md` (own excerpts only) and
  `.mandatory-reread.recursive.md` (reachable essential excerpts inlined).
  Local Markdown topic links and explicit include directives form the graph;
  unmarked intermediates are traversed, and cycles/diamonds contribute once.
  Missing explicit dependencies and malformed blocks fail before output writes.
- `AGENTS.on-compact.md`, beside the boot output, extracts the global policy's
  `BEGIN on-compact` / `END on-compact` block after registry generation. It is
  ready for an optional harness to inject; the build enables no injection.
  Boot and on-compact contain dispatch rules, never the writing packet bodies.
- Each companion carries JSON HTML comments `reread-coverage` (repo-relative
  base source path → SHA-256 of its extracted essential text) and
  `reread-source-hashes` (same paths → SHA-256 of full source text). A verified
  complete recursive read covers every listed packet for the current
  compaction boundary. Metadata alone or truncated content is not read proof.
  Harness observers may use direct companions for precise missing coverage.
- All generated companions and `AGENTS.on-compact.md` are local build outputs,
  excluded through `.git/info/exclude` alongside `AGENTS.boot.md`. `--check`
  checks them all without writing, including transitive content changes.
- `--check` writes nothing and exits 3 when the section, boot, or a
  companion is stale, so rerunning without `--check` fixes it. A missing or
  malformed source or marker exits 4 in both modes, before any write.
- A `*.mandatory-reread*.md` companion that no topic produces any longer is
  listed in `orphaned_rereads`; `build` removes it and `--check` counts it
  stale.
- `link` retargets harness instruction symlinks that resolve to this
  checkout's `AGENTS.global.md`, shared boot, or harness boots to the matching
  harness boot for standard harness paths, otherwise the shared boot (or back
  with `--to-global`). Targets come from `~/.config/agents/build-boot.json`
  (`{"targets": [...]}`), else the standard paths for Claude Code, Codex, Pi,
  OpenCode, Grok, and Copilot. Regular files and links elsewhere are reported
  and left alone. Every link and rename is planned and validated first, so a
  refusal (exit 4 for an unbuilt destination) changes nothing.
- `link` also renames, with suffix `.build-boot-disabled`, any
  `~/.opencode/` or `~/.config/opencode/` `agent(s)`, `command(s)`,
  `mode(s)`, `plugin(s)`, `skill(s)`, or `tool(s)` link that resolves to this
  checkout or an ancestor: OpenCode globs those directories for definitions,
  so such a link turns every repository Markdown or script file (vendored
  `node_modules` included) into one, and startup fails on the first invalid
  file. `--check` reports these as `misdirected` and exits 3; `mv` undoes the
  rename.

**Canonical source**: `scripts/build-boot` (in this repo); run from the
checkout.

### review-due

Reports when tracked code has gone unreviewed long enough that a review
should start, so reviews stay small and nobody has to remember to ask. It
reads the strict-review marker, line 1 of the untracked `.harsh-review`
(owned by `skills/harsh-review`), and never starts a review or moves the
marker. `AGENTS.global.md` § Automatic review of kept code says what a
session does with its output.

**CLI**: `review-due [--repo <dir>] [--max-lines N] [--max-commits N]
[--max-review-lines N] [--max-review-commits N] [--skips-file <path>] status`,
`review-due … hook`, `review-due … skip --to <rev> [--path <p>]…
[--reason <text>] [--dry-run]`, and `review-due … unskip --path <p>…`; acli
baseline with completion.

**Post-conditions**:
- Code is a tracked file with a source-code suffix, or an executable file
  with no suffix (`scripts/build-boot`). Paths under `node_modules`,
  `vendor`, `vendored`, or `third_party` are not counted, and neither is
  prose.
- A **creation** review is due while a code file added since the marker
  exists. A **periodic** review is due when changed code lines exceed
  `--max-lines` (default 400) or code-touching commits exceed
  `--max-commits` (default 20).
- `status` emits `reviewed`, `head`, `changed_lines`, `commits`,
  `new_files`, both thresholds, and `due` (a list of `creation`,
  `periodic`).
- `hook` prints one `review-due:` line per due review and nothing
  otherwise, exit 0. A post-commit hook calls it; in `~/agents` the
  untracked `.git/hooks/post-commit` runs
  `scripts/review-due hook --acli-quiet` before its final `exec`, so the
  launch banner stays off stderr as well.
- When changed code lines exceed `--max-review-lines` (default 6000) or
  code-touching commits exceed `--max-review-commits` (default 120), the
  only due review is `oversized`: `hook` prints one
  `review-due: oversized backlog, start no review: …` line naming the three
  largest top-level subtrees, and `status` adds `by_subtree`.
- `skip` appends one row per `--path` (default the whole repository) to the
  committed `--skips-file` (default `gaps/unreviewed-code.md`, created with
  gap front matter): `` - `<path>` `<base>..<end>` N lines, M commits;
  skipped <date>: <reason> ``. `base` is where that path was already
  reviewed or skipped to; a path's row that reaches the marker is extended
  in place. `--dry-run` writes nothing. Both forms report `remaining`, the
  counts after the skip. It never moves the marker.
- Counting starts each file at the end of the furthest row covering it
  whose end is past the marker, else at the marker. Rows at or behind the
  marker stay as the record and change no count. The record may be edited
  by hand: its prose and any list line the tool cannot read stay where they
  were written across rewrites, and such a line is ignored for counting,
  listed under `skips_unreadable`, and named in a `hook` line. A row wrapped
  onto indented continuation lines is read whole and rewritten on one line.
- A `--to` not after where the path is reviewed or skipped to, or not in
  HEAD's history, exits 5; an unknown `--to` exits 4. `--path` is
  normalized (`./legacy/` is `legacy`), repeats collapse, and a path with
  no code change in the range gets no row and is listed under
  `no_code_changed`. `--reason` is one line, required for every path
  except one being repaired.
- `unskip --path <p>…` removes those paths' rows once a review has covered
  them, and the record file with its last row; no matching row exits 4.
- A row whose end commit is no longer in HEAD's history stops applying;
  `status` lists it under `skips_needing_repair` and `hook` prints a line
  giving the repair: `skip --path <p> --to <rev>` for that path replaces
  the broken row in place, keeping its start when that commit survived and
  the reason and date the user approved, and reports the old row beside the
  new one under `repaired` so a changed size is visible. A repair whose
  span holds no code under the path exits 5 and keeps the broken row; when
  the rewrite removed that code, `unskip` is the way to drop it.
- With no marker `status` and `hook` report nothing due: a repository is
  enrolled by its first strict review. `skip` without a marker, or a marker
  naming a commit the repository lacks, exits 4.

**Examples**:
- Marker at the previous commit, then a commit adding executable
  `scripts/tool`: `hook` prints
  `review-due: creation review due for new kept code: scripts/tool`.
- A commit adding only `notes.md`: `hook` prints nothing.
- `--max-lines 1` after a two-line edit to `lib.py`: `hook` prints
  `review-due: periodic review due: 2 changed code lines in 1 commits since <sha12>`.
- Three lines changed under `legacy/` and two in `lib.py` before commit C,
  one line after it: `skip --to C --path legacy --reason old` leaves
  `status` at 3 changed lines; a later one-line edit under `legacy/` is
  counted again.

### install-agents

Installs this checkout's global instructions and skills at the current
user-level locations recognized by supported agent harnesses. It preserves
unrelated skills and records enough prior filesystem state for a guarded
uninstall.

**CLI**: `install-agents <install|status|uninstall> [--home <dir>]
[--repo <dir>] [--harness <name>[,<name>...]] [--json]`.
`--harness` is repeatable and defaults to all of `codex`, `claude`, `pi`,
`opencode`, `grok`, and `copilot`; documented aliases normalize to those
names. `--home` deliberately accepts a synthetic directory for rehearsal.
`status` exits 3 when an instruction or skill target is missing or drifted;
usage and safe refusals exit 2.

**Post-conditions**:
- Harness instruction paths resolve through ordinary symlinks to that
  harness's `<repo>/AGENTS.boot.<harness>.md` when `build-boot` has built it,
  else `<repo>/AGENTS.boot.md`, else `<repo>/AGENTS.global.md`. The installer
  never creates or edits `~/AGENTS.md` and offers no hardlink mode.
- An absent skill root becomes a link to `<repo>/skills`; an existing directory
  retains unrelated entries and receives one link per repository skill. A root
  already resolving to the source is unchanged.
- Before mutation, `~/.local/state/agents-install/active.json` and its named
  backup directory record every target's prior kind, content or link target,
  mode, and inode/link metadata. `uninstall` restores mutated paths in reverse
  order and retains the backup. Before its first mutation, uninstall validates
  the kind and digest or link target of every restore object.
- Install, status, and uninstall refuse a target whose symlinked parent escapes
  the selected home. Uninstall also refuses to overwrite post-install drift. A
  repeated install for the same checkout and harness selection is a no-op when
  complete and extends the manifest when new repository skills need per-skill
  links. It also retargets an instruction link to the boot file the rule above
  now selects, keeping the recorded pre-install state for uninstall. A link
  already pointing at another of the checkout's instruction files, as
  `build-boot link` leaves it, is not drift.

**Examples**:
1. `install-agents status` reports every supported harness without writing.
2. `install-agents install --home "$test_home"` followed by matching `status`
   and `uninstall` rehearses a complete round trip outside the real profile.
3. `install-agents install --harness codex,grok` installs only those harnesses;
   changing that selection requires uninstalling the active install first.

**Canonical source**: `scripts/install-agents` plus the
`scripts/install_agents/` Python package (in this repo). Run it from the
checkout; it has no separate `~/bin` install target.

### vendor-skill

Copies a subdirectory of a remote git repo into this tree, pinned to an
exact upstream commit, and writes/refreshes a `VENDORED.md` provenance
record. Implements the convention in `topics/vendoring.md`.

**CLI**:
- `vendor-skill <repo> <subpath> [dest]` — sparse-clone `<repo>` at HEAD,
  copy `<subpath>` into `dest` (default `./<basename(subpath)>`), write
  `dest/VENDORED.md`. `<repo>` accepts a full URL, `git@host:org/repo`,
  `host/org/repo`, or `org/repo` (defaulting host `github.com`). Exit 0 on
  success.
- `vendor-skill --check <dest>` — re-read `dest/VENDORED.md`, sparse-clone
  upstream at HEAD, diff the vendored files against current upstream.
  Exit 0 = in sync (prints `up to date: <sha>`), exit 3 = drift (prints a
  unified diff). Modifies nothing.
- Usage/parse errors and a missing/incomplete `VENDORED.md` exit 2.

**Post-conditions**:
- After a vendor: `dest` contains the upstream subpath files (exec bits
  preserved); `dest/VENDORED.md` exists with an Upstream **Commit** equal
  to the clone's `git rev-parse HEAD` (full 40-char SHA), a per-file
  sha256 table matching `sha256sum` of the copied files, and a License
  section describing detected upstream license files or their absence.
- A re-vendor over an existing `dest` preserves the hand-written body of
  the `## Local changes` section verbatim; all other sections regenerate.
- `--check` never writes; its temp clone is removed regardless of outcome.

**Examples**:
1. `cd skills && vendor-skill xl0/agent-files skills/librarian` → vendors
   into `skills/librarian/`, prints `vendored …@ <sha12> -> …` and (since
   that repo has no LICENSE) a no-license warning.
2. `vendor-skill --check skills/librarian` with upstream unchanged → exit
   0, `up to date: <sha12>`.
3. Edit a vendored file locally, then `vendor-skill --check skills/librarian`
   → exit 3 and a unified diff of the local edit.
4. Put a note under `## Local changes`, re-vendor the same subpath → exit
   0, files re-pinned to upstream, the note still present.

**Canonical source**: `scripts/vendor-skill` (in this repo).
**Install target**: `~/bin/vendor-skill` (symlink by default).

### queued-anchor

Grounds a queued user message's composition time against the provider
session transcript, so its referents resolve against what the sender
had actually seen rather than the current conversation tail
(`AGENTS.global.md` § Queued-send time separators). Models essentially never
perform this wall-clock-to-turn mapping unaided; the transcript's
per-message timestamps make it mechanical.

**CLI**: `queued-anchor <seconds-ago> [--session <id>]
[--project-dir <dir>] [--transcript <jsonl>]`. `<seconds-ago>` is N
from the leading `--- (Ns ago)` separator. Transcript discovery:
`--transcript` wins; else the session id (`--session`, defaulting to
`$AGENTCTL_SESSION_ID` then `$CLAUDE_CODE_SESSION_ID`) names
`~/.claude/projects/<cwd-dashed>/<id>.jsonl`; else the newest
transcript in that directory. Claude Code jsonl only (v1); other
harnesses exit 3 and the caller falls back to judgment. On success
prints one JSON line: `composed_at`; `anchor` (timestamp plus
≤160-char `text_head` of the last visible assistant text at
composition, null when composition predates all assistant output);
`anchor_turn_continued` (the anchor's turn kept producing text after
composition); `activity_at_composition` (latest thinking or tool_use
event at composition when it postdates the text anchor — a sender
watching the live stream may be reacting to mid-turn activity, not
completed text; null otherwise); `unseen_turn_heads` (ascending;
first visible text of each assistant turn the sender had not seen).
Exit 0 success, 2 usage, 3 no transcript or no timestamped user
events (JSON `error` line on stderr).

**Post-conditions**:
- `composed_at` equals the newest user event's timestamp minus
  `<seconds-ago>`; sidechain (subagent) events are ignored.
- `anchor` is the latest visible assistant text at or before
  `composed_at`; `unseen_turn_heads` holds exactly the turn-opening
  texts after it, in order.
- `anchor_turn_continued` considers only later text in the anchor's assistant
  turn and stops at the next user event. `activity_at_composition` considers
  only activity in the assistant turn live at composition; an earlier turn's
  trailing tool call cannot become current merely because no newer text exists.
- Read-only: never writes anything.

**Examples** (fixture: user@T+0s, assistant "Alpha result is
ready"@T+10s, assistant "Alpha continued detail"@T+20s (same turn),
user@T+100s, assistant "Beta answer"@T+110s, assistant tool_use
`Bash {"command":"git push"}`@T+120s (turn continues), user@T+200s):
1. `queued-anchor 150 --transcript fx.jsonl` → composed T+50; anchor
   "Alpha continued detail"; `anchor_turn_continued` false; unseen
   heads `["Beta answer"]`.
2. `queued-anchor 185 --transcript fx.jsonl` → composed T+15; anchor
   "Alpha result is ready"; `anchor_turn_continued` true (the T+20
   event follows within the turn); unseen heads `["Beta answer"]`.
3. `queued-anchor 300 --transcript fx.jsonl` → anchor null; unseen
   heads `["Alpha result is ready", "Beta answer"]`.
4. Nonexistent `--transcript` → exit 3,
   `{"error": "no transcript found"}` on stderr.
5. `queued-anchor 75 --transcript fx.jsonl` → composed T+125; anchor
   "Beta answer"; `activity_at_composition` kind `tool_use`, head
   `Bash {"command": "git push"}` — the sender was likely reacting
   to that in-flight command; unseen heads `[]`.

**Canonical source**: `scripts/queued-anchor` (in this repo).
**Install target**: `~/bin/queued-anchor` (symlink by default).

### perf-sweep

Pre-run / end-of-session sweep for the perf measurement discipline in
`topics/perf.md`: makes leftover measurement processes visible before
they degrade a shared host, and reaps them on request. Report-first
because debris is a finding — possibly a lifecycle defect in the
measured system — so even a fully reaped sweep exits nonzero.

**CLI**: `perf-sweep <marker> [--kill] [--kill-group] [--grace S]
[--no-environ]`. `<marker>` is a literal run identifier (≥5 chars) matched
as a substring against
every process's `/proc/<pid>/cmdline` and, unless `--no-environ`, its
`environ` — env matching finds measured-system children that
inherited the marker env var but carry no argv marker. Prints
greppable `SURVIVOR:` lines (`pid= pgid= age= src=argv|env cmd=`),
`GROUPMATE:` lines for unmatched processes sharing a survivor's
process group (the usual tell that the measured system, not the
driver, spawned them), then with `--kill` a TERM → grace → KILL pass
(`--kill-group` extends it to each survivor's whole group) with
`KILLED:`/`UNKILLABLE:` lines. A `PROTECTED_GROUP:` line means a
survivor shares a process group with the sweep or one of its ancestors;
that group is not signaled, and only its marker-matched processes are
reaped. A final `SWEEP:` summary line follows.
Exit 0 = nothing matched; 10 = debris found (even if fully reaped);
11 = debris remains after kill; 2 = usage (short marker, negative grace,
or `--kill-group` without `--kill`).

**Post-conditions**:
- Never signals anything in report-only mode (the default).
- Never signals a process unless its cmdline/environ matches the
  marker or (under `--kill-group`) it shares a marked survivor's
  process group; never signals itself, its ancestors, or pid/pgid
  ≤ 1.
- Revalidates each target's captured process start time and process group
  immediately before every TERM or KILL. A group signal additionally requires
  a still-matching original survivor in that group; a reused PID or ownerless
  group is not signaled.
- Never group-signals a process group containing itself or an ancestor;
  marker-matched processes in such a group still receive the requested
  per-process signals.
- A post-kill rescan, not signal bookkeeping, decides exit 10 vs 11.
- Exit 0 ⇔ no `SURVIVOR:` line printed.

**Examples**:
1. `perf-sweep no-such-marker-xyzzy` → `CLEAN: …`, exit 0.
2. `setsid python3 -c 'import time; time.sleep(300)' --run-id M &`
   then `perf-sweep M` → one `SURVIVOR: … src=argv …`, exit 10;
   `perf-sweep M --kill` adds `KILLED:`, exit 10; rerun → exit 0.
3. `PERF_RUN_ID=M setsid python3 -c '…sleep…' &` (no argv marker) →
   `perf-sweep M` finds it as `src=env`; `perf-sweep M --no-environ`
   exits 0.
4. `setsid bash -c 'sleep 300 & exec python3 …sleep… --run-id M' &`
   → `perf-sweep M` prints the python as `SURVIVOR:` and the
   unmarked `sleep 300` as `GROUPMATE:`; `--kill --kill-group`
   reaps both.

**Canonical source**: `scripts/perf-sweep` (in this repo).
**Install target**: `~/bin/perf-sweep` (symlink by default).

### not-ai-lint

**CLI**: `not-ai-lint [paths...] [--manuscript ROOT] [--since REVISION]
[--skip CATEGORY] [--skip-quoted] [--statement-headers]
[--text|--json|--pretty] [--limit N]`. Reads each path, or stdin when none
(or `-`) is given, as Markdown, Quarto, or text. A `.pdf` path goes through
`pdftotext`. Prose extraction is the shared `prose_text` module; the
candidates come from the vendored scan
`skills/declauding/scripts/declaude_lint.py`, run on the extracted prose,
plus two of our own that the scan lacks: `bold-inline` (bold inside running
prose, other than a bullet's lead or a symbol) and `excess-vocab`. Excess
vocabulary is reported as `vocabulary` (count, rate per 1000 words, top
words, and a human and model reference range) and becomes located findings
only where one paragraph holds three or more such words. A `triad` or
`participle` candidate that is the only candidate in its paragraph has
`alone: true`, and `--text` collapses those to one line of line numbers per
category.
`--manuscript` adds a Quarto root and the files its live `{{< include >}}`
directives name, in order. `--since` keeps only candidates on lines changed
in the working tree since a git revision. For each input it emits one
record: `format`, `notes` (extraction caveats; always present for PDF),
prose `words`, `by_category` (count and top matches), `findings` (line,
`loc`, col, category, note, match; `--limit`, default 40, truncates the
list and `--full` or `--limit 0` shows all), and `findings_total`. `loc` is
the source line, `p<page>:<line>` for PDF, or `-` for a whole-document
candidate (line 0). `--text` prints the notes, a per-category table, one
`path:loc:col: [category] match — note` line per finding, and a final
`Advisory:` line. There is no score. It is acli with `complete` and
`+commentary`.

**Post-conditions**:
- code, math, URLs, emails, paths and file names, identifiers, `--flags`,
  Quarto markup and unconditionally hidden Quarto blocks, tables,
  citations, References sections, HTML comments, and YAML front matter
  never produce findings;
- counts in `by_category` cover every finding regardless of `--limit`;
- with `--since`, whole-document candidates are omitted and a note says how
  many;
- a missing vendored scan, one that does not return its JSON report, or a
  missing `skills/not-ai/data/lexicon.tsv` exits 3 with an error envelope; an unreadable input exits 4; `--since`
  outside a git work tree or with an unknown revision exits 5; and a PDF
  without a working `pdftotext` exits 69. It never falls back to built-in
  rules or another extractor.

**Examples** (the test suite is `tests/test_not_ai_lint.py`):
1. `echo 'The gain is not a tuning artifact. It is a property of the
   labels.' | not-ai-lint --text` → a `-:1:…: [negation-first]` line and an
   `Advisory:` last line, exit 0.
2. Text whose only such construction sits inside a code fence, an HTML
   comment, or a `.content-hidden` block → no `negation-first` category,
   exit 0.
3. `not-ai-lint /nonexistent.md` → stderr error envelope, exit 4.
4. `not-ai-lint --text paper.pdf` → `note: PDF text extracted with
   pdftotext …` and findings located as `paper.pdf:p2:14:5:`.
5. `not-ai-lint --text --manuscript paper/index.qmd` → one report for the
   root and one per included section, in include order.

The scan's rules are upstream's: change them by re-vendoring
`skills/declauding` or by a local change recorded in its `VENDORED.md`.
This script holds only rules upstream has no counterpart for, each with the
measurement that justifies it in a comment.

**Canonical source**: `scripts/not-ai-lint` (in this repo).
**Install target**: `~/bin/not-ai-lint` (symlink by default).

### talk

Builds and checks a research talk written as one Markdown file. The format
and how to author in it are `topics/paper-talk.md`; code is `talk_build/`.

**CLI**: `talk check|md|build|shots|watch <talk.md or its directory>`; `md`
takes `--beat ID`. It is acli with `complete`. It needs Quarto (for its
Pandoc); `shots` also needs `uv` and downloads Playwright 1.58.0 if absent,
using a Chromium already in `~/.cache/ms-playwright` when there is one.
reveal.js comes from the installed Quarto and Inter from `talk_build/fonts/`.
The first talk with a formula downloads STIX Two Math 2.13b171, refuses it if
the SHA-256 differs, and embeds it (about 0.7 MB).

**Post-conditions**:
- `check` writes nothing; it exits 1 when any problem is an error, and 0 with
  only warnings or open TBD items;
- `build` writes `_build/talk.html`, holding every view, and
  `_build/talk.receipt.json` (input and output hashes) beside the source, and
  states the page's project path as acli commentary (`--no-commentary` stops
  that). The page is complete before it replaces the old one, loads nothing
  from the network, and contains no `ref:` comment. Any error stops it with
  exit 3 and leaves the old page. It removes the `steps.html` and `stage.html`
  of older builds;
- `shots` builds, replaces the QA PNGs in `_build/shots/`, one per click, and
  exits 1 if a page raised an error, asked for the network, or has text outside
  the slide or its figure. It does not judge how a slide looks.

**Examples**:
1. `talk check --text research/x/talk` → `8 beats, 6 detours, about 3.5 of
   5.0 minutes`, then one line per problem. It adds the time that is left once
   every beat with priority 2 or 3 is cut.
2. `talk md research/x/talk --beat how --text` → that beat's Markdown.
3. `at="curve.nope"` with no such SVG group → `error: #fades unknown-part`,
   exit 1.

### ya-artifact

Presents a built file to the user through the Yep Anywhere server
supervising the session (`AGENTS.ya.md` § Presenting artifacts). It asks
that server for an artifact grant, so the printed URL is live. Agents
otherwise tended to compose or pass along `/a/<token>/` URLs, which open
an empty 404 pane.

**CLI**: `ya-artifact grant <file>[#section] [--audience local|public]`
and `ya-artifact revoke <grant-id>`. The server is `$AGENT_SERVER_URL`,
which YA publishes to sessions it launches without any credential. `grant`
POSTs `{path, audience}` to `/api/artifacts` with `X-Yep-Anywhere: true`
and prints `url` (fragment appended), `id`, `expiresAt`, `path`,
`audience`, plus a Markdown link as commentary; `--text` prints only the
URL. `revoke` DELETEs `/api/artifacts/<id>`; the server's revoke is
idempotent, so the result states only that no live grant has that id. It
is acli with `complete` and `+commentary`.

**Post-conditions**:
- a printed URL came from the server's grant response, never from
  local construction beyond the caller's fragment;
- unset `AGENT_SERVER_URL` or an unreachable server exits 69, a missing
  file exits 4, and an HTTP refusal (serving off, auth required, or a
  non-HTML entry, which the server rejects with "Artifact entry must be an
  HTML file") exits 3, each with an error envelope. It never falls back to
  a guessed URL;
- the grant does not own the file: expiry or revocation never deletes it.

**Examples**:
1. `ya-artifact grant --text out/report.html#results` in a YA session →
   `http://artifacts.localhost:3400/a/<token>/report.html#results`, exit 0.
2. `AGENT_SERVER_URL= ya-artifact grant out/report.html` → error envelope
   naming the unset variable, exit 69.
3. `ya-artifact grant /nonexistent.html` → `not a file` envelope, exit 4.
4. `ya-artifact grant out/paper.pdf` → HTTP 400 `Artifact entry must be
   an HTML file` envelope, exit 3.

**Canonical source**: `scripts/ya-artifact` (in this repo).
**Install target**: `~/bin/ya-artifact` (symlink by default).

### ya-session

**CLI**: `ya-session <YA-session-id-or-viewer-URL> [--server URL]`
with standard acli JSON, pretty and text modes. Reads
`GET /api/sessions/:id/native-source`, with no credentials, redirects or
provider launch. Server precedence: `--server`, `AGENT_SERVER_URL`, then the
viewer URL's origin. Hosted/relayed viewer URLs need the backend selected
through the first two. A native-facing URL's `yaSessionId` query supplies the
public resource ID; a bare ID must be a YA resource ID.

**Post-condition**: one result names `sessionId`, `projectId`, `provider`,
`native` (`family`, `storageScope`, `id`, or null), `transcriptPath`, and
`status` (`available`, `unbound`, `missing`, `unsupported`). Unbound/missing
paths stay null; the helper never guesses a store. Exit 0 for an explicit
lookup result, 2 for bad arguments, 3 for HTTP refusal, 4 for 404, 69 for no
reachable server, 70 for malformed server output. Requires the new endpoint;
an older running server needs a user-performed restart after installation.

**Examples**:
1. `ya-session PUBLIC_ID --server http://localhost:3400 --text` → provider,
   native ID and transcript path when available.
2. `ya-session 'http://localhost:3400/projects/P/sessions/N?yaSessionId=Y'`
   → resolves Y, including when N is a native ID shared by several stores.
3. Accepted but not yet bound → `native: null`, `transcriptPath: null`,
   `status: unbound`, exit 0.

**Canonical source**: `scripts/ya-session`; HTTP-boundary tests:
`tests/test_ya_session.py`. **Install target**: `~/bin/ya-session` (symlink).

### spot-acquire

Acquires a requested number of AWS Spot instances across several zones,
each with its own price cap. Agents otherwise hand-rolled per-region
`run-instances` retry loops whenever capacity was short (graehl,
2026-10-14).

**CLI**: `spot-acquire --config FILE --pool ZONE=MAXPRICE [--pool ...]
[--count N] [--instance-type T] [--interval 5m] [--deadline 2h]
[--running-timeout 10m] [--on-acquire CMD] [--tag K=V] [--log-dir DIR]
[--dry-run]`. The JSON
config maps each region to its image, security groups, subnet per zone,
user data, and root size; `REGION=MAXPRICE` covers every configured zone in
that region. Each round reads live prices and tries the cheapest pools at
or under their caps. MaxPrice equals the cap, so AWS refuses anything above
it. The tool streams one JSONL `acquired` record per instance once it is
running (id, zone, quote, IPs), then `setup` records and a final `done`.
`--on-acquire` runs in the background per instance with `SPOT_*`
environment variables. It is acli with no optional packages.

**Post-conditions**:
- never launches more than COUNT: launches are sequential and count-gated,
  and client tokens make a retried request idempotent;
- only a running instance counts as acquired: one that dies before running
  gets a `lost` record and its slot is retried; one still pending after
  `--running-timeout` keeps its slot, is rechecked each round, and appears
  in `done.pending` if it never runs;
- capacity and price refusals are retried each round, while any other AWS
  error drops that pool with a `pool_dropped` record;
- exit 0 at COUNT; 69 when the deadline passes short of COUNT (acquired
  instances keep running and billing); 70 when every pool has failed with
  a non-capacity error. Setup failure never changes the count or the exit
  status;
- every attempt is appended to `DIR/spot-acquire-attempts.jsonl`.

**Examples**:
1. `spot-acquire --config c.json --pool us-west-2=2.0 --pool eu-north-1c=1.9
   --count 2` → two `acquired` records, then `done`, exit 0.
2. Every quote above its cap until `--deadline 0` → `done` with
   `acquired: 0`, exit 69, and no `run-instances` call.
3. `--dry-run` → one `dry_run_ok` record per pool that AWS accepts.

**Canonical source**: `scripts/spot-acquire` (in this repo); tests in
`tests/test_spot_acquire.py` use a fake `aws` on `PATH`.
**Install target**: `~/bin/spot-acquire` (symlink by default).

### handoff-age

Ages the heading sections of a handoff or gap file, so a reader takes the
current part of a long file without reading the rest, and stale sections
are restamped or moved out by line number instead of by hand edits.
[handoffs](handoffs.md) § Age and reconfirmation says what a session does
with it; `gaps/README.md` § Reading covers gaps.

**CLI**: `handoff-age [--state-days N] [--owed-days N] [--gap-days N]
[--today YYYY-MM-DD] <verb>` with `list <file-or-dir>…`, `read <file>`,
`confirm <file> <line>… [--as state|owed|durable]`, and
`archive <file> <line>…`; acli baseline with completion.

**Post-conditions**:
- A section is a Markdown heading with its text up to the next heading of
  any level; `#` lines inside a code fence are not headings.
- A section's date is the `confirmed <date>` in its heading, else the first
  ISO date there that is not part of a path or longer token (a `T<time>`
  suffix is fine), else its nearest enclosing section's. A date later than
  today leaves the section aged. Leading front
  matter with `noticed:` dates the whole file (`confirmed:` wins) and makes
  it class `gap`.
- A heading tag `[state]`, `[owed]`, or `[durable]` sets the class, which
  subsections inherit. A section is aged at 1 day (`state`), 7 days
  (`owed`, and untagged), or 30 days (`gap`) past its date; an undated
  section is aged; `durable` never is.
- `list` emits per file `bytes`, `aged_bytes`, `section_count`,
  `aged_count`, `newest` (stamp), `modified`, and per section `line`,
  `end`, `level`, `class`, `date`, `age_days`, `aged`, `bytes`, `title`.
  A directory expands to its `*.md` minus `README.md` and `*.archive.md`,
  without sections unless `--full`.
- `read` returns the file with each aged section replaced by one
  `<!-- aged <age> <class> L<first>-<last> <size>: <title> -->` line.
  Text before the first heading and every `Source session:` line are
  always kept. `--text` prints the view itself.
- `confirm` sets or replaces `confirmed <today>` in each named heading
  (line 1 names a gap's front matter) and, with `--as`, its class tag.
- `archive` appends each named section with its subsections to the sibling
  `<name>.archive.md` under an `<!-- archived <today> from <name> -->`
  line, then removes it from the file. The archive is written first.
- A line number that is not a heading line exits 4 and writes nothing.

**Examples**:
- `# Checkpoint at 2026-09-01` listed on 2026-11-10 → `age_days` 70,
  `aged` true; its undated `## Detail` subsection reports the same date.
- `confirm f.md 12 --as durable` on `# Notes` → `# [durable] Notes
  (confirmed 2026-11-10)`; `list` then reports it not aged.
- `archive f.md 19` → that section and its subsections are in
  `f.archive.md` and gone from `f.md`.

**Canonical source**: `scripts/handoff-age` (in this repo); tests in
`tests/test_handoff_age.py`.
**Install target**: `~/bin/handoff-age` (symlink by default).

### sessions

Locates and reads activity from other agent sessions (a peer, earlier
thread, or work done elsewhere) across Claude, Codex, and Antigravity
transcripts—plus opportunistic read-only Yep Anywhere metadata for
custom titles, fork/subagent edges, and catalog-only providers (`pi`,
`grok`, `copilot`). Replaces ad-hoc `rg` over multi-gigabyte raw rollout
JSONLs with a DuckDB + ZSTD Parquet index (~24× smaller, bounded
snippets, cross-harness schema).

**CLI**: `sessions [--index-dir DIR] [--ya-db PATH] <verb>` with standard
acli JSONL/pretty/text/TOON/CSV/MD output (`acli: 1 complete +toon
+tables`):
- `list [--project SUBSTR | --here] [--harness H] [--model M] [--since 7d|ISO] [--q TITLE] [--events-only] [--include-self] [--limit 30]`
- `search <pattern> [--regex] [-i|--ignore-case | -s|--case-sensitive] [--project SUBSTR | --here] [--harness H] [--model M] [--role user|assistant|tool|system] [--kind message|thinking|tool_use|tool_result|compaction] [--tool NAME] [--since 7d|ISO] [--session ID] [--include-self] [--limit 20] [--snippet-chars 240]`
  (Two-phase smart-case by default: all-lowercase `<pattern>` is case-insensitive by recency; mixed/uppercase `<pattern>` ranks exact-case hits first and backfills remaining slots with case-folded hits (`exact_case: true|false`) in a single scan. `-i` ranks purely by recency; `-s` requires exact case. `list` and `search` exclude the calling session by default via `current_session_ids()`; pass `--include-self` or `--session ID` to include it.)
- `read <session_id> [--from-seq N] [--to-seq M] [--around-seq N --context 5] [--include-thinking] [--max-chars 8000] [--full] [--follow-fork]`
- `tree <session_id>` — fork/subagent lineage around a session.
- `sql "<SELECT ...>" [--limit 200]` — read-only DuckDB SQL over `sessions`, `events`, `session_edges`, and `session_lineage(sid)`: one statement DuckDB parses as a SELECT (including `FROM`-first, `VALUES`, `DESCRIBE`, `SHOW`, `SUMMARIZE`), optionally under `EXPLAIN [ANALYZE]`.
- `schema` — table schemas, counts, freshness lag, and example queries.
- `sync [--force] [--workers N]` / `compact` — explicit incremental catch-up or monthly ZSTD Parquet compaction.

All read verbs accept `--no-sync` (skip TTL catch-up) and `--fresh`
(force catch-up before querying). Default freshness TTL is 30s with
`flock` serialization; when another sync holds the lock, readers fall
back to the active Parquet snapshot with a stderr warning.

Timestamps are stored as UTC `YYYY-MM-DDTHH:MM:SS.mmmZ`, so string order
is time order. An ISO `--since` value is an instant: its zone offset is
honored, and a value without one is read as UTC.

**Post-conditions**:
- Read-only against native transcripts and YA `discovery.sqlite`. Never
  hard-fails or blocks on missing/locked/schema-drifted YA DB (warns on
  stderr and serves native index).
- Byte-offset tailing stops at the last complete `\n` so live sessions
  are safe mid-write; `--full` on `read` retrieves the verbatim native
  JSONL record by `(source_path, source_byte_offset, source_byte_len)`
  and omits it with a `raw_record_changed` warning when those bytes no
  longer match the indexed record's checksum.
- A deleted transcript's events leave query results at the next sync, and
  archived Codex rollouts (`archived_sessions/`) stay indexed.
- A sync that finds an index written in an older format reindexes every
  transcript once (minutes on a multi-gigabyte corpus).
- Requires only Python 3.11+ stdlib and the `duckdb` CLI on `PATH` (or
  `DUCKDB_BIN`). Index defaults to `/local/$USER/agent-sessions` when
  writable, else `${XDG_DATA_HOME:-~/.local/share}/agent-sessions` (or
  `AGENT_SESSIONS_INDEX_DIR`).

**Examples**:
1. `sessions search "parquet" --here --since 7d --text` → bounded
   snippets with `session_id#seq`, timestamp, harness, and role/kind.
2. `sessions read <id> --around-seq 42 --context 5 --text` → readable
   window around hit `seq=42` (excluding thinking by default).
3. `sessions sql "SELECT harness, count(*) FROM events GROUP BY 1" --md`
   → Markdown aggregation table across all indexed harnesses.

**Canonical source**: `scripts/sessions` and `session_index/` (in this
repo); tests in `tests/test_session_index.py`.
**Install target**: `~/bin/sessions` (symlink by default).

### gcp-credit

Reports how much of a Google Cloud promotional credit remains, such as the
monthly credit a Google AI subscription grants. Google publishes no API for
a credit's "remaining value": the Cloud Billing API has no credit method, an
API key cannot read billing data, and the console's own backend refuses a
gcloud login. The tool therefore keeps a ledger. `anchor` records the figure
the console shows; `status` subtracts the credit the Cloud Billing BigQuery
export shows applied to usage that started after the anchor, and adds any
`grant` recorded since.

That export is written daily, so the exported figure can trail real usage
by a day. `status` therefore leads with a current estimate that also
subtracts machine time later than the export's newest usage row, from two
records that each count a machine once:

- SkyPilot's own cluster history (`sky cost-report`), which keys every
  cluster by `cluster_hash` and keeps its usage intervals. A GCP machine
  launched through `sky` needs no logging.
- `rental` records for GCP machines rented any other way, keyed by a
  machine id. The latest record per id is the machine's one span, so
  logging the same machine again replaces its span.

The estimate prices SkyPilot clusters at SkyPilot's rate and rentals at
their logged hourly rate. It leaves out what neither record holds: disks
and buckets that outlive a machine, network egress, and API usage such as
Vertex AI. The daily export catches those up.

**Setup, once per billing account**: create a BigQuery dataset (default
`billing_export` in the gcloud default project), then in the console under
Billing > Billing export enable "Standard usage cost" into it. The export
table appears within a few hours.

**CLI** (`acli: 1`), using the `gcloud` and `bq` logins:
- `gcp-credit [status] [--project P] [--dataset D] [--billing-account ID] [--table T] [--credit-match REGEX]`
  — `remaining_estimate` (current), `remaining_exported` (as of the daily
  export), the `pending` machines between them, and per-credit rows marked
  `counted` when `--credit-match` (default `PROMOTION`, matched against
  `<credit type> <credit name>`) selects them. Status reuses a snapshot
  under 24 hours old. A second call from the same parent process within an
  hour rescans, as does `--refresh`. A scan takes about 10–15 seconds.
  Results include `checked_at` and `cached`. Ledger edits and changes to
  billing options or the active Cloud SDK configuration invalidate reuse.
- `gcp-credit --advisory` prints an estimated balance above $5 and reuses
  the daily snapshot on repeated calls. `spot-acquire` includes this line
  in its shared GPU report unless given `--skip-gcp`.
- `gcp-credit check --max-cost USD` rescans before a planned GCP launch.
  Budget compute for the maximum duration, plus disks and other charges.
  `gcp-credit sky-start NAME --max-cost USD --minutes N` checks funds and
  starts one stopped GCP cluster. SkyPilot sets timed autostop even while
  jobs are busy. Stopped disks can still incur charges. Starts through this
  wrapper reserve the planned dollars on this host for the run duration,
  including ambiguous start failures. Before a new launch add
  `--reserve NAME --minutes N --project PROJECT` to `check`, using the
  deployment project and budgeting for provisioning and runtime. Plain
  `check` only quotes available funds. Direct SkyPilot calls bypass the wrapper.
- `gcp-credit anchor <dollars> [--as-of ISO] [--billing-account ID]` records
  the console balance against its billing account (default: the project's
  linked account). Older unbound anchors still support status. Record the
  current console balance once before using one of the spend gates.
- `gcp-credit grant <dollars> [--as-of ISO]` — record a later grant, such
  as each month's.
- `gcp-credit rental <id> [--hourly DOLLARS] [--start ISO] [--end ISO | --ended]`
  — record a GCP machine rented outside SkyPilot. The first record of an
  id needs `--hourly` and starts now unless `--start` is given; a later
  record keeps whatever it does not pass again, and a repeated `--ended`
  keeps the first end. A record without an end counts as running until
  one is logged.

**Post-conditions**:
- The ledger is append-only JSONL at
  `${XDG_STATE_HOME:-~/.local/state}/gcp-credit/ledger.jsonl`; the newest
  anchor wins, only grants at or after it count, and the newest record of
  each rental id wins.
- `usage_through` is the export's newest usage end, or the anchor time
  when that is later or the export has no rows; machine time after it is
  the pending estimate. `exported_through` is when the export last wrote.
- While the export table does not exist, `export` is `missing`, the text
  says so, and the exported figure is the anchor plus grants alone.
- `sky` is `ok` or says why SkyPilot's history could not be read, in which
  case its clusters are absent from the estimate and the text says so.
- A credit that expires unused is not seen: re-anchor from the console
  after an expiry, or whenever the two figures should be reconciled.
- Exit 4 with guidance when no anchor exists.

**Example**: `gcp-credit --text` →

```text
~$31.94 left now (estimate) = $33.86 exported - $1.92 machine time since 2026-12-05T03:00:00Z (sr-g4-v3 $1.92 running)
$33.86 exported: STALE UP TO A DAY (daily billing export, written 2026-12-05T09:10:00Z) = $36.36 at 2026-12-05T00:00:00Z + $0.00 granted - $2.50 applied
```

**Canonical source**: `scripts/gcp-credit` (in this repo); tests in
`tests/test_gcp_credit.py`.
**Install target**: `~/bin/gcp-credit` (symlink by default).

### asks

Remembers what colleagues have asked the user to do, in one SQLite database
shared by every project and session. It reads no mail itself: an agent running
the [`check-ask` skill](../skills/check-ask/SKILL.md) fetches and judges
messages, and this tool makes repeated, overlapping and concurrent runs safe.

**CLI** (`acli: 1`); `SOURCE` is `mail`, `teams`, `calendar`,
`documents`, `jira` (read with `jira activity`), `confluence` (`confluence
activity`), `gerrit` (`reviews inbox --gerrit`) or `github` (`reviews inbox`):
- `asks window SOURCE [--overlap 2h]` — the time to fetch after, the `through`
  time to pass to `synced`, and messages already judged in that span. The
  first sync reaches back 7 days.
- `asks ingest SOURCE < batch.json` — record judged messages and their asks in
  one transaction. A message already recorded is skipped with all its asks. A
  message must carry `asks`, `[]` when it asks nothing. An ask whose `thread`
  matches an open ask joins it. `same_as` joins a named open ask. When the
  named one is closed it joins that ask's open renewal or the open ask on its
  thread, or opens one. An ask whose `link` has the `focusedCommentId` of a
  recorded Confluence comment joins that comment's ask, even a closed one,
  because it is the same comment arriving by another route; Jira comments
  use the same link form. With
  `withdrawn` it drops the ask it reaches that way, or only marks it while a
  worker holds the claim.
- `asks synced SOURCE THROUGH` — advance the source's mark; it never moves back.
- `asks list [--all] [--project P]`, `asks show ID` — open asks, oldest first;
  one ask with its messages and history.
- `asks claim ID [--takeover CLAIM --why WHY]`, `release ID WHY`, `note ID TEXT`,
  `edit ID [--what] [--ref] [--project]`, `resolve ID RESULT`,
  `drop ID WHY`, `reopen ID WHY`.

**Post-conditions**:
- At most one worker obtains a claim. `claim` exits 5 while any claim stands,
  even this session's, since subagents share its id; `--takeover` succeeds only
  against the claim number it names. On a claimed ask, `note`, `release`,
  `resolve` and `drop` exit 5 unless `--claim` gives the number in force. The
  recorded session is `AGENTCTL_SESSION_ID`,
  else `CLAUDE_CODE_SESSION_ID`.
- Closed asks are kept and stay closed when their message is read again.
- Asks sent before a source's first sync completed are marked `backlog`,
  whenever they are ingested, and keep the mark.
- The database is `${XDG_STATE_HOME:-~/.local/state}/agents/asks/asks.db`,
  readable only by its owner. It quotes private mail; keep it out of git.
- The file `session` beside it holds the id of the user's running `check-ask`
  session, if any. The skill writes it; `asks` does not read it.

**Design decisions**:
- **Message ids decide what is new** (vs. the time of the last check): search
  indexes lag and syncs fail partway. The time only bounds the fetch. The
  overlap covers index lag alone, since a failed sync leaves the mark where it
  was; each re-read message costs an agent several hundred tokens.
- **SQLite** (vs. DuckDB, Markdown or a directory): several processes write
  briefly, and DuckDB locks out other processes while one has the file open
  for writing.
- **An ask is one request with one reply target, never changed by a later
  message** (vs. reopening or redirecting it): messages arrive out of order and
  while a reply is being sent, and each such change allowed a double, misplaced
  or lost reply. The cost is that a late notice about finished work can open an
  ask that the next run must close.
- **Claims never expire** (vs. a timeout): a session can die after sending but
  before resolving, so a person or agent must check before a retry.

**Limitations**:
- A message edited after it was judged is not judged again.
- A message indexed more than the overlap late is missed; `window --overlap 2d`
  looks further back.
- Teams keys are `<chatId>/<messageId>`. Graph scopes a reply's id to its root
  post, but search results do not give the root. The ids are millisecond
  timestamps, so a clash needs two posts in one channel in one millisecond.

**Canonical source**: `scripts/asks` (in this repo); tests in
`tests/test_asks.py`.
**Install target**: `~/bin/asks` (symlink by default).

### corpus-watch

Lock-free multi-session watcher and pull-query for new rows appended to
shared DuckDB corpus stores (e.g. `teacher-annotations-v1.duckdb`), noticing
batches added by *other* sessions (`producer_session != $AGENTCTL_SESSION_ID`)
without holding or blocking DuckDB read/write locks.

Producers append one atomic JSONL record (`O_APPEND`) per ingested batch to
the sibling sidecar (`<stem>.events.jsonl` for `.duckdb` paths; otherwise
`<path>.events.jsonl`). Consumers persist locked, merged byte-offset cursors
under `${XDG_STATE_HOME:-~/.local/state}/corpus-watch/<session>[.f-<hash>].json`
(filter-scoped when `--annotators`, `--dirs`, or `--include-self` is passed so
filtered or self-excluding queries never hide events from other query modes).

**CLI** (`acli: 1 complete`):
- `corpus-watch record --db <path> --batch-id <id> --rows <N> [--annotators a,b] [--dir-counts JSON] [--usd-cost F] [--session ID] [--notes TEXT]` — append one event line (`--rows >= 1`, finite `--usd-cost >= 0`).
- `corpus-watch whats-new --db <path> [--db ...] [--session ID] [--cursor FILE] [--annotators a,b] [--dirs d1,d2] [--include-self] [--peek]` — pull-query unseen rows added by other sessions since this session's cursor; advances cursor unless `--peek`.
- `corpus-watch watch --db <path> [--db ...] [--session ID] [--cursor FILE] [--annotators a,b] [--dirs d1,d2] [--include-self] [--from-end] [--min-rows 5000] [--min-interval 15m] [--flush-after 30m|none] [--poll 15s] [--timeout DUR] [--stream]` — open-ended blocking watcher (use `--timeout` or run as a background task). Fires one coalesced delta (`trigger: "min_rows" | "flush_after"`, exiting `0` unless `--stream`) once `elapsed >= --min-interval` and either `pending_rows >= --min-rows` or (`pending_rows > 0` and `--flush-after` elapsed since first unseen event). On `--timeout`, emits any pending rows with `trigger: "timeout"` and exits `0`.
- `corpus-watch self-test` — isolated temp-dir verification of self-exclusion, torn-line safety, `--dirs` filtering, and cursor merging.

**Post-conditions**:
- `read_new_events` advances byte offsets only through the last `\n` byte so concurrent mid-write partial lines are never lost.
- Session ID resolves `AGENTCTL_SESSION_ID` then `CLAUDE_CODE_SESSION_ID` (`AGENT_ENV_VARS.md`); when unset, events are never falsely self-excluded against other unset producers.
- Invalid flags, non-positive `--rows`/`--min-rows`/`--poll`, non-finite `--usd-cost`, or non-object `--dir-counts` exit `2` (`ExitCode.USAGE`).

**Examples**:
- `corpus-watch whats-new --db /gr6/graehl/mt-corpora/teacher-annotations-v1.duckdb --text`
- `corpus-watch watch --db /gr6/graehl/mt-corpora/teacher-annotations-v1.duckdb --from-end --min-rows 2000 --min-interval 10m --flush-after 20m --text`

**Canonical source**: `scripts/corpus-watch` (in this repo); tests in `tests/test_corpus_watch.py`.
**Install target**: `~/bin/corpus-watch` (symlink by default).

### gate

Optional mechanical + semantic big-effect command gate (`acli: 1 +commentary`)
for git pushes and wrapped high-impact commands. Emits a structured JSON/JSONL
gate record carrying Markdown `_acli.commentary` (or renders Markdown directly
with `--text`, data-only with `--no-commentary`).

**CLI** (place encoding flags `--json`, `--pretty`, `--text`, `--full`,
`--no-commentary` after the subcommand):
- `gate push [--repo PATH] [--remote origin] [--refspec SPEC] --auth REASON [--why TEXT] [--scope TEXT] [--force --policy-quote QUOTE [--expected-remote-sha SHA]] [--no-fetch] [--dry-run]` — runs live `git fetch`, ahead/behind fast-forward check, and `scripts/pre-push-no-attrib` over outgoing commits; rejects deletion refspecs (`:branch`), `+`-prefixed force refspecs, and leading-dash option injection; redacts HTTP(S) URL credentials; blocks (`exit 3`) on any failed check or missing `--auth`; otherwise pushes with `--` (adding `--force-with-lease --force-if-includes` under `--force`; the lease is pinned only to a tip named by `--expected-remote-sha`, which requires `--force`).
- `gate run --action LABEL --why TEXT --auth REASON [--check TAG=VALUE]... [--check-cmd TAG=CMD]... [--policy-quote QUOTE] [--dry-run] -- CMD [ARGS...]` — requires explicit `--` before the gated argv so trailing gate flags cannot be swallowed; runs repeatable `--check-cmd` predicates (via `shlex.split`, no `shell=True`); blocks (`exit 3`) if any check fails or `--auth` is missing; otherwise executes exact argv.

**Exit codes**: `0` passed/executed (or `--dry-run`), `1` gated command failed
after passing checks (also writes compact JSON error envelope to stderr), `2`
usage error, `3` gate blocked (ordinary gate record on stdout, command not run),
`4` repo/remote/ref not found.

**Usage note**: populate `--auth`, `--why`, `--scope`, `--refspec`, and
`--policy-quote` deliberately (use `--dry-run` first when uncertain), never as
rote filler, and follow any completed big-effect action with a brief summary of
what was shipped or changed and what it means (commits/paths/effects).

**Canonical source**: `scripts/gate` (in this repo); tests in
`tests/test_gate.py`.
**Install target**: `~/bin/gate` (symlink when installed; also callable as
`~/agents/scripts/gate`).

### people

Auto-synced pure-stdlib SQLite fuzzy/typo, alias, FTS5, and recursive graph
query helper (`acli: 1 complete`) over committed `people/<slug>.md` and
`fields/<slug>.md` Markdown files across project-local and global `~/agents/`
directories (project-local overrides global on slug collision) and, when it
exists, the private rolodex (`topics/people.md` § Contracts), whose entries win
over both and carry `scope: private` wherever a verb prints them, also as a
linked person, graph node or author match. The index is readable only by its owner.
Only Markdown files are committed; the disposable SQLite index under
`${XDG_CACHE_HOME:-~/.cache}/agents/people/<hash>.sqlite` increments from file
mtimes on every call.

**CLI** (optional global flags `--project-dir DIR`, `--global-dir DIR`,
`--db FILE`, and `--public` to leave out the rolodex, precede the subcommand;
standard `acli` output flags follow it):
- `people find <query...> [--kind all|person|field] [--limit N]` — fuzzy/typo
  (token + trigram + consonant-skeleton) + alias + FTS5 clue search across both
  people and fields; each person hit includes `traits`, `fields`, and
  bidirectional `linked_people` (direct links + shared-field neighbors with
  anchors).
- `people show <slug> [--kind all|person|field]` — full structured record +
  body for one exact slug; exits `4` with top near-match hints when missing.
- `people graph <slug> [--kind all|person|field] [--hops N]` — `WITH RECURSIVE`
  neighborhood traversal across direct `links` and `fields` edges (default 2
  hops, capped at 5).
- `people list [--kind all|person|field] [--origin ...] [--status ...] [--field SLUG] [--trait AXIS]` — filter dossiers/fields.
- `people floorplan` — intellectual-field rooms with anchored people and
  unfielded direct-link hubs.
- `people lint` — validate frontmatter syntax, required `anchor`/`gloss`,
  dangling `links`/`fields` targets, tracked links to entries that only the
  rolodex has, and
  colliding folded aliases (`exit 3` on issues).
- `people survey-match <papers.yaml-or-survey-dir>` — fuzzy/alias match paper
  authors against `people/` and surface top linked neighbors. Each hit carries
  `match: exact|near`; a near hit may be a different person with a similar
  name, so verify it before treating the author as tracked.

**Examples**:
- `people find --text "carl scluman"` → near-matches `person:carl-shulman`
  with traits, `ai-futures`, and linked `Dwarkesh Patel`.
- `people graph --text dwarkesh-patel --hops 2` → traverses `dwarkesh-patel` →
  `carl-shulman` → `ai-futures`.
- `people lint --text` → exits `0` when clean, `3` on dangling links or
  duplicate aliases.

**Canonical source**: `scripts/people` (in this repo); tests in
`tests/test_people.py`.
**Install target**: `~/bin/people` (symlink by default).

### copilot-direct

Direct GitHub Copilot CLI (`copilot`) and direct `copilot-api` HTTP
(`/v1/responses`, `/v1/chat/completions`, `/v1/messages`) wrapper and
benchmark (`acli: 1 complete`), bypassing Claude Code gateway overhead and
format translation for OpenAI models (default `gpt-6.3-astra`, effort
`medium`).

Routes:
- **Direct `copilot-api` HTTP (`--route api`)**: default for `call` and
  `annotate` (also `review --route api`). Speaks native `/v1/responses` with
  `reasoning.effort` and strict native `json_schema` (when `--json-schema`
  is given), zero Claude gateway translation, ~5–11 ms client overhead and
  101–396 B wire overhead (mock), single-process concurrency, resumable
  atomic-flush JSONL batching.
- **Direct `copilot` CLI (`--route cli`)**: default for `review` when the
  model needs read-only codebase tools (`--allow-tool view`, `rg`, `glob`,
  with all mutating/shell tools omitted from `--available-tools`; `--allow-bash`
  is opt-in). Runs in an isolated temp `COPILOT_HOME`, feeds prompts via
  piped stdin (never `argv`), and records exact `totalNanoAiu` AI credits
  from `--usage-output-file`. Carries ~1.3–1.5 s startup and 16.4–19.9 KB
  built-in agent prompt overhead (unstrippable even with 0 tools).

**CLI** (`acli: 1 complete`; `--base-url` is accepted before or after the
subcommand; standard `acli` output flags `--json`, `--pretty`, `--text`,
`--acli-quiet` follow the subcommand):
- `copilot-direct usage [--allow-exhausted]` — check remaining monthly
  Copilot AIC via `GET /usage`; emits the normal quota record on stdout and
  exits `4` (`quota_exceeded`) when `0` credits remain (so callers can
  cleanly fall back to `ya-v0`).
- `copilot-direct models` — list `/v1/models` and supported endpoints.
- `copilot-direct call [--route api|cli] [--model M] [--effort E] [--endpoint auto|responses|chat|messages] [--system S | --system-file F] [--json-schema FILE|JSON] [--prompt P | --prompt-file F | stdin] [--max-output-tokens N] [--tools LIST] [--cwd DIR] [--isolated-home|--no-isolated-home] [--no-check-quota] [--timeout S]` — one-shot completion.
- `copilot-direct annotate [--input FILE.jsonl|-] [--output FILE.jsonl] [--route api|cli] [--model M] [--effort E] [--endpoint E] [--system S | --system-file F] [--workers N] [--json-schema FILE|JSON] [--resume] [--max-output-tokens N] [--no-check-quota] [--timeout S]` — resumable batch JSONL annotation/judging (each row requires non-empty `prompt` or `text`, plus optional `id`; workers capped at 8 for `api`, 4 for `cli`); halts cleanly with exit `4` on mid-batch quota exhaustion while preserving already-completed rows.
- `copilot-direct review [--route cli|api] [--cwd DIR] [--range REF | --staged | --diff FILE] [--brief TEXT] [--test-cmd CMD --allow-bash] [--context-file FILE]... [--no-tools] [--model M] [--effort E] [--isolated-home|--no-isolated-home] [--timeout S] [paths...]` — independent harsh code review (`--route cli` explores the repo read-only; `--route api` sends the diff directly over `/v1/responses`).
- `copilot-direct benchmark [--mode live|mock] [--with-claude-gateway] [--model M] [--effort E] [--timeout S]` — benchmark `direct-copilot-api` vs `direct-copilot-cli` (and optionally `claude --bare` gateway comparator in mock mode) on both annotation and review tasks.

**Exit codes**: `0` success, `2` usage/missing-input error, `3` malformed
JSONL input/resume file or missing prompt, `4` Copilot monthly AIC exhausted
(fall back to `ya-v0`), `75` upstream HTTP/CLI failure or timeout.

**Examples**:
- `copilot-direct usage --text` → reports remaining Copilot AIC; exits `4` when exhausted.
- `copilot-direct review --route api --staged --brief "Check edge cases" --text` → single-shot diff review over direct `/v1/responses`.
- `copilot-direct annotate --input items.jsonl --output out.jsonl --resume --workers 4 --json-schema schema.json --text` → resumable strict-JSON batch annotation.
- `copilot-direct benchmark --mode mock --with-claude-gateway --text` → local wire-capture overhead benchmark without spending AIC.

**Canonical source**: `scripts/copilot-direct` (in this repo); tests in
`tests/test_copilot_direct.py`.
**Install target**: `~/bin/copilot-direct` (symlink by default).
