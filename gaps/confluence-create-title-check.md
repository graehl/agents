---
slug: confluence-create-title-check
noticed: 2026-12-19
where: scripts/confluence
---

**Gap:** `create` looks for a duplicate title only among the parent's first 250
children. Confluence is believed to require unique titles per space, so a dry
run may pass and the real create fail. Not verified against the API. The verb
also has no tests or topic documentation.

**Fix sketch:** Query the space by exact title; add a test and document the
verb in `topics/confluence.md`.

**Noticed while:** harsh review of `76831b8d..12714c41`.

Contributing-model: opus-5.5
