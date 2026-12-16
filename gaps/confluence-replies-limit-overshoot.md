---
slug: confluence-replies-limit-overshoot
noticed: 2026-12-16
where: scripts/confluence `_replies`
---

**Gap:** the limit check runs after `append`, so once nested replies fill
`--limit` the next sibling is still fetched and appended, and the `for kind`
loop still issues the inline-comment listing. Output stays correct (final
`rows[: args.limit]`); cost is extra API requests.
**Noticed while:** harsh review of `4e7011a972e9..2a1eabba` (inferred).
**Fix sketch:** check the limit at the top of each loop.

Contributing-model: opus-5.5
