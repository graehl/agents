# Gerrit workflow and affordances

> Gerrit code-review workflow and affordances: one commit per review (no PR
> container), relation chains, hashtags for cosmetic non-blocking grouping, and
> why Gerrit topics (`submitWholeTopic`) are reserved for breaking intermediate
> states.

Topic: `gerrit`
Governs: crafting, stacking, pushing, tagging, or rebasing commits for Gerrit code review

Work projects (`~/x`, `~/lwpc`, `~/lwpa`, `~/fusion`'s Gerrit target, and other
`aip-*` repos on the work Gerrit server) use Gerrit rather than GitHub pull
requests. Read this before shaping a commit series, pushing to `refs/for/*`, or
choosing grouping metadata on Gerrit.

## One commit equals one review (no PR container)

Gerrit has no pull-request container that holds a sequence of micro-progress
commits and merges them together on approval:

- Every commit pushed to `refs/for/<branch>` becomes its own independent review
  change, keyed by its `Change-Id:` trailer.
- Updating an open review means amending that commit (preserving `Change-Id`)
  to upload a new patchset — never stacking follow-up "address review comment"
  micro-commits on top.
- **Default commit workflow:** craft a comfortable number of reasonably sized,
  self-contained commits tailored to the goal (squashing or reshaping local
  progress commits before push), push them as one change or a short stack, and
  rebase local work onto `origin/<branch>` after merge. Because Gerrit creates
  new commit hashes on submit, rebasing keeps local history aligned with what
  landed and avoids accidentally re-uploading already-merged commits.

## Relation chains

Pushing multiple linear commits to `refs/for/<branch>` produces a **relation
chain**: separate dependent Gerrit changes linked purely by Git parent
ancestry.

- **Advantage:** parent changes can merge independently as soon as approved and
  CI-green without waiting for later commits in the stack; child changes simply
  wait on their parent.
- **Limitations:** each commit in the chain is reviewed, voted on, and
  submitted separately; amending an earlier commit requires rebasing and
  re-uploading every descendant (creating new patchsets); there is no shared
  PR-level thread or single merge action for the stack.

## Cosmetic, non-blocking grouping: Hashtags

Use Gerrit **hashtags** (not Gerrit topics) to give a relation chain or
cross-repo series a shared human-readable name without coupling submission.

- **When to tag:** add a hashtag whenever pushing a multi-commit relation chain
  (2+ stacked commits) or coordinated changes across multiple repositories for
  one ticket/aim. Skip it for a standalone single-commit review unless it pairs
  with changes in another repo.
- **Naming:** keep the tag short, lowercase, and hyphenated, anchored to the
  ticket and aim (e.g., `aip-2866-qnn-config`, or `aip-2866` when one ticket
  spans several repos/commits). Reuse the exact same tag across every repo in
  the series so `hashtag:<name>` shows the whole set together.
- **Behavior:** a change can carry multiple hashtags; hashtags are purely
  informational and **never** affect submission or block early merges of
  harmless prefix commits. Hashtags are additive and persist across patchset
  updates, so later amends pushed without `%hashtag=` keep their existing tags.
- **Push syntax:** pass `hashtag=<name>` in the ref spec or as a Git push
  option (`-o`). One push applies the hashtag to every new or updated commit in
  that push, and combines cleanly with reviewers or `wip`:

  ```bash
  git push origin 'HEAD:refs/for/<branch>%hashtag=<name>'
  # combined with reviewers:
  git push origin 'HEAD:refs/for/<branch>%r=alice@example.com,hashtag=<name>'
  # or via push options:
  git push origin HEAD:refs/for/<branch> -o hashtag=<name>
  ```

  Prefer the long form `hashtag=<name>` over shorthand `t=<name>` in commands
  and docs: `gerrit set-topic -t` uses `-t` for *topic*, so `t=` is an easy
  footgun.
- **Querying the series:** `hashtag:<name>` in the Gerrit web UI (or
  `ssh -p <port> <host> gerrit query hashtag:<name>`) gives a PR-like view of
  every change in the group across repos, including early commits that have
  already merged.
- **SSH limit (Gerrit 3.5):** there is no `gerrit set-hashtags` SSH subcommand;
  set hashtags on push (`%hashtag=` / `-o hashtag=`), in the Gerrit web UI, or
  via REST.

## Gerrit Topics (`submitWholeTopic`) — exceptional use only

**Terminology collision:** Gerrit's `topic` metadata field is completely
unrelated to this workspace's `topics/` docs and `Topic:` commit trailers.

- **Behavior:** each change holds at most one topic (`%topic=<name>`,
  `-o topic=<name>`, or `ssh -p <port> <host> gerrit set-topic -t <name> <change>`).
  When `change.submitWholeTopic` is enabled on the Gerrit server, every change
  sharing a topic is **blocked from merging individually** until all changes in
  the topic are approved, then merged atomically via *Submit Whole Topic*.
  (When disabled on a server, a topic acts only as a label, but relying on that
  is server-dependent.)
- **Policy:** do **not** assign a Gerrit topic merely to name a relation chain.
  Blocking harmless early commits from merging independently slows review and
  integration. Reserve Gerrit topics for the exceptional case where
  intermediate states are genuinely breaking (e.g., cross-repo lockstep API
  changes or a multi-commit refactor that cannot safely land piecemeal) and
  all-or-nothing atomic submission is actually desired.

## Related docs

- [`REVIEWS.md`](../REVIEWS.md) — `reviews/` tracking, `reviews sync`, and
  post-push Jira `review-ready` updates.
- [`topics/commits.md`](commits.md) — `Change-Id` preservation on amend,
  commit-message structure, and history-rewrite rules in shared worktrees.
