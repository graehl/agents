---
slug: agentctl-wait-first-failure
noticed: 2026-12-28
where: agentctl.py wait_for_jobs
---

**Gap:** With two jobs exiting 7 then 0, the multi-job wait reports failure
and returns 7 but records the successful second job's message. The first
failing job should remain visible in the outcome.

**Noticed while:** Automatic review after the optimizer guidance change.

**Fix sketch:** Preserve the first failure message when settling the wait.
Check failure then success, success then failure and all-success cases.

Contributing-model: 6.3-Astra
