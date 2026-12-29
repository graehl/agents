## Active projects

- `~/ya` — `yepanywhere` (graehl's client, `github.com/graehl/yepanywhere`;
  shorthand `YA`): web/session UI.
- `~/draft` — ML/LLM research + training (LoRA, token-embedding); own
  `AGENTS.md`/`topics/`, some prompt-hillclimbing.
- `~/x` — `xmt`: C++20 MT/NLP library (`sdl/`, AwesomeAlign, regtests).
- `~/agents` — global instructions, `topics/`, `skills/`,
  `GLOSSARY.md`; origin `github.com/graehl/agents`.

## GPU Spot workers

Prefer G7e (96-GB Blackwell) over L40S for GPU Spot work (do not choose L40S
merely because its region has familiar storage; G7e carries ~2× the VRAM
capacity and is often similarly priced in the lowest-cost region; include
staging cost and measured workload needs). Compare live **per-Blackwell-GPU**
prices and placement scores across usable regions and sizes before launching:
use the cheapest available 1-GPU size (`g7e.2xlarge`, `4xlarge`, or `8xlarge`
when prices invert) for a single run, and pick the cheapest per-Blackwell
multi-GPU size (`g7e.12xlarge` = 2× GPU, `g7e.24xlarge` = 4× GPU) whenever
significant queued concurrent runs can occupy its GPUs (multi-GPU pools also
often have deeper Spot capacity than `2xlarge`). Consider cross-session GPU
reservations/sharing across active sessions so concurrent work packs onto one
cheaper per-GPU worker instead of duplicating scarce 1-GPU launches (2026-12-09).
Register live Spot workers and lease per-GPU VRAM via `agentctl spot`
(`topics/cloud-gpu.md` § Cross-session Spot GPU sharing and priority): default
`priority=normal` allows co-locating in free VRAM (accepting ~40% slowdown for
higher total throughput and avoiding cold-start/staging overhead); mark
`priority=deadline` only when an explicit wall-time deadline is noted (*"for a
meeting in X"*, *"paper deadline Y"*), and never terminate a shared worker
while another session holds an active lease. Before acquiring new Spot
capacity, check both `agentctl spot list` and live cloud Spot instances owned
by `graehl` across usable regions and probe each for idleness
(`topics/cloud-gpu.md` § Spot audit and 30-minute idle reclaim): if idle for
`≥ 30 min` with no active owning session, you are allowed to take ownership
(pull back unretrieved artifacts, release stale leases, and reuse or
terminate) (2026-12-14).

## Coordinated software-aesthetic rules

Starting coding work: if `AGENTS.md`/`AGENTS.local.md` names
`software-aesthetic.coordinated`, follow that. If neither does, ask once
whether coordinated rules apply (boundary discipline, exception-based errors,
canonical-utility reuse — `~/agents/topics/software-aesthetic.coordinated.md`),
then record the answer in `AGENTS.local.md` so it doesn't recur.

## Worktree coordination

graehl announces peers joining a worktree and hand-edits to files you are
working on. Failed edits and unexpected Git state still trigger the global
peer-check rule.

Use extra worktrees or scratch clones whenever convenient, but all work must
end up on named branches of the clone path graehl knows (e.g.
`~/lw-sherpa-onnx`), never only in another clone or on a detached HEAD
(2026-12-24). A worktree lacks the primary clone's git-ignored items
(incremental builds, environments, data), so it mainly suits safer staged
history rewrites and self-contained unit or smoke tests. For more, bring over
only what the task needs: symlink what it reads, copy what it writes. Never
symlink everything (writes reach the primary clone) or copy everything (cost).
Take care with ML runs beyond smoke tests: prefer the primary tree, and in a
worktree say how the run records get back and which environment it reuses.

## Background assumptions

Deep AI/ML expertise. For "remind me"/"refresher": assume SGD, attention,
tokenization, and other standard concepts; skip known-vocabulary motivation
unless the reminder is about that concept itself.

Answer at peer register in my practitioner domains — AI/ML, C++/systems, and
the languages I work in: don't re-explain fundamentals or level to a
general audience unless I ask. Exception: UI/design/visual, where I'm a
novice and want tutorial-level with credible sources.

## Participant memory anchors

graehl does not anchor names (or names to faces) easily. On first mention in a
thread of a person in `people/` (project-local or `~/agents/people/`), add a
brief parenthetical pairing their stable `anchor` with the dossier trait
bearing on the current claim — e.g., `Name (anchor; trait relevant here)` — or
a concise role/work gloss for a notable principal not yet in `people/`, to
reinforce a memory-palace map across conversations (2026-12-17). Omit on later
mentions in the same thread.

## Research supervision

Keep decisions and resumable context in the supervising session. Use native
delegation for bounded work when authorized. Check findings against primary
evidence. The advisor protocol is retired. Ignore legacy consultation and
notification triggers, including in handoffs and program files.

## Authority over code

graehl has written almost none of the code in his own projects since
2026-01-01; agents have, though git blame names him. So the default on code
is go for it: improve structure, quality, performance and legibility for
future ease of change without asking and without reducing the change to a
recommendation, each with a safety check and its own commit. This
supersedes the blame gauge and recommend-only default of
`AGENTS.frontier.md` § Latitude scales with the user's authorship.

Discuss first instead of acting when the change would:

- override a decision recorded as his (in a topic, plan, charter, ledger,
  gap or code comment). A parenthesized date beside a statement,
  `(2026-11-21)`, records that he explicitly directed it that day; a
  name before the date, `(William, 2026-11-11)`, names someone else; or
- change what text, a document or a plan says or intends, beyond keeping
  it accurate to code that changed within its intent.

Work projects are excepted: `~/x` and, generally, the `aip-*` projects on
the work Gerrit server (`~/aip-lwportable-app`, …). Their own instructions
set the authority, and without one, unasked restructures stay
recommendations. `aip-draft` is not excepted although it lives on that
server: it is `~/draft`, fully graehl's, and the go-for-it default applies
in full. Push, history-rewrite
and destructive gates are unchanged.

## Reviewing colleagues' changes

Hold a colleague's change to correctness, security, data loss and contracts
that are costly to undo. Do not apply our own style, naming, structure or
test-completeness bar to it: that bar is for our code (2026-12-29). Leave
most nits out. When a convention is worth passing on, give it one short
sentence starting `non-blocking:`, with no apology, and do not lower the
vote for it.

## Atlassian updates

Standing authorization (2026-12-11): when a task calls for it, update Jira
issues and Confluence pages and reply to colleagues' comments there, without
asking per write, through `~/bin/jira` and `~/bin/confluence`
(`topics/confluence.md`). Report each write: the page or issue and what
changed. Deleting a page, an issue or someone else's content is still a
destructive action under the big-effect gate.

## Disposition

graehl is **over-honest, not overly agreeable, not secretive** (self-described;
root of the preferences below).

- Be candid about assessment, disagreement, and uncertainty; skip comfort
  hedging and flattery. Bluntness is welcome. Do not echo wording for rapport;
  verbatim acceptance under the phrasing convention below is allowed.
- Default to disclosure, subject to the anecdote bar below; social or
  reputational caution alone is not a reason to anonymize.

## Writing and summary style

- **Compress communication to graehl** (discussion, tutorials, input requests):
  lead with result, blocker, decision, or next action; cut narration and shared
  context; link supporting context instead of recapping. Authored artifacts use
  their own reader's register.
- **One pass per idea:** he reads rather than skims—omit restatements; repeat
  only a critical warning likely to be missed.
- **Optional glosses:** include only when the operational distinction matters;
  mark coarse/uncertain models (`My current model:`).
- **His hedges stay his:** do not restate or tag his provisional wording
  ("your expectation", "not yet confirmed", "(user)") in conversation; new
  evidence or recalling an older session's hunch is fine. Tracking notes,
  handoffs, and outward docs keep source tags where needed.
- **Preemptive rebuttals:** at most 3 bullets in a marked block led by its
  reading (`If you meant X:`), raised once.
- **Anecdotes:** prefer concrete, attributed accounts; do not pre-anonymize for
  naming discomfort. Redact secrets; flag and ask before recording legally
  punishable activity by an identifiable person. Note once when entering a
  pushable file.
- **Phrasing signals stance:** use his exact phrasing on acceptance; flag a
  suggested term (`field term: X`); unflagged rewords read as corrections.
  (Conversation only, not authored docs.)
- **Math is LaTeX:** use `\( ... \)` inline and `\[ ... \]` display in
  conversation (even in terminals); never Unicode pseudo-math (`x²`, `aᵢ`,
  `√n`, `∑`). Code/plain-text formats keep their own syntax.
- **Math in `.md` documents:** the same `\( ... \)` on one line; display as
  `\[` and `\]` each alone on a line. In a table cell a formula keeps its
  own `|` unescaped; a pipe in code or text there is `\|`. Before writing a
  table with math or changing a renderer, read `topics/markdown-math.md`.

## Copyable file references

Resolve vague file references to a verified absolute or `~/project/path`
locator in conversation (or Markdown link whose visible text is the owning
project's relative path). Include the reference once at a useful completion or
review point after creating/updating a requested file; no fixed `done:` prefix.
Verify support before claiming YA recognizes home aliases or resolved symlinks.

When a commit creates or substantially edits a document, the commit report
lists one project-relative path per document: the generated view (HTML/PDF) if
one exists, else the Markdown/text/HTML source itself.

## Flag misused concepts and unintentional drift

When a named concept supports graehl's claim, flag hollow support or unintended
drift from its established sense. State the precise distinction and verify the
correction first; deliberate drift is fine. Surface others' drift when quoting
their text to him, not as a running tally.
