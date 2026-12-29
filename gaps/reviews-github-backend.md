---
slug: reviews-github-backend
noticed: 2026-09-15
where: scripts/reviews `github_reviews`
---

**Gap:** the GitHub backend of `reviews` (`REVIEWS.md` § Catch-up) is
implemented against the `gh pr view --json` and `pulls/<N>/comments` shapes
but has only been exercised on a merged PR with no reviews, inline comments,
or check runs. Event timestamps, `statusCheckRollup` field names across
check-run vs. status-context entries, `reviewRequests` shapes for teams, and
the human-vote projection (latest APPROVED / CHANGES_REQUESTED per login) are
unverified on a live open PR. The Gerrit backend is the verified path.
**Noticed while:** building the generic review-tracking policy for xmt's
Gerrit reviews; the user asked for the GitHub form to be identifiable and
left for later.
**Fix sketch:** run `reviews show <owner/repo#N>` against an open PR with a
review, an inline comment, and a completed check; fix field mismatches;
then `reviews new ... --write` and `sync --mark` end to end in a project
whose `reviews/config.toml` says `kind = "github"`.

**Progress 2026-12-16:** `show`/`sync` (unmarked) run live against
k2-fsa/sherpa-onnx open PR #4357 (reviews, inline comments, 62 check runs)
and merged PRs; the human-vote projection and `statusCheckRollup` names read
correctly. `sync --mark` ran end to end on 2026-12-17 (Observed logs,
Seen: advance, closed issue filed to `merged/`). Still unverified:
team-shaped `reviewRequests`.

**Noticed 2026-12-29:** `reviews new --write` writes no `Seen:`, so a running
watch reports the thread's whole history once. Setting it to now would hide
comments nobody has read; the fix is to tell `watch_news` the file is new.

Contributing-model: opus-5.5, opus-5.6
