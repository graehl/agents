---
slug: runs-research-binding-review
noticed: 2026-12-19
where: RUNS.md, RESEARCH.md, _RUNS/, _RESEARCH/
---

**Open decision (2026-12-19).** Does any additional rule earn promotion?
Both routers and their eight packets now describe adopted conventions.
The initial risk inventory is preserved in commit `0e5ad1ad`. The review
removed automatic consultation and separated selection from proof,
available memory from useful throughput, and launcher admission checks
from authority to commit. The user promoted one requirement into
`AGENTS.global.md` § Code quality on 2026-12-19. Commit the run source
and dependencies, with scope limited to what the run uses.

Check the existing coverage first. Shared-worktree protection already
applies globally. Harnesses can impose specific completion obligations.
Actual launcher constraints belong with the launcher. A local RULES file
here alone would not govern consuming projects.

Possible residual risks to test against modern sessions:

- Loss of unique results on ephemeral storage. Check whether the only
  durable copy is recoverable before teardown, including remote workers.
- A successful scorer accepting a truncated or misaligned file. Prefer
  machine checks for identity and coverage, with aligned examples for
  new paths and investigation of suspicious results.
- Owned work silently losing its observer across a turn or restart.
  Check which harnesses still lack reliable completion delivery.

For each, look for misses despite current protections and weigh enforcing
the invariant in tooling against a scoped instruction. Keep reporting style,
statistical recipes and experimental priorities as conventions. Close when
the user decides whether to promote anything further.

Contributing-model: opus-5.5, 6.3-astra
