---
slug: cloud-gpu-reclaim-vs-lease-rule
noticed: 2026-12-16
where: topics/cloud-gpu.md:236 vs AGENTS.user.md § GPU Spot workers
---

**Gap:** the topic lets an agent reclaim a worker whose lease-holding
session "does not respond"; the user rule (2026-12-14) says never terminate
a shared worker while another session holds an active lease and allows
takeover only with "no active owning session". A live but busy session
that ignores messages satisfies the topic and violates the rule.
**Noticed while:** harsh review of `4e7011a972e9..2a1eabba` (prose, inferred).
**Fix sketch:** drop "or does not respond", or require the owner be absent
from `agentctl others`. The user rule is dated, so this needs graehl's
call before rewording either side.

Contributing-model: opus-5.5
