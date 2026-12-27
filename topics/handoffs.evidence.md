# Working handoffs — evidence

## 2026-12-27 — `[YA-DONE]` notifications for user/boss-directed handoffs and plans

Contributing-model: 4-neon

When graehl directs multiple parallel sessions (under a Yep Anywhere project
boss) to create and maintain working handoff/triage docs (e.g.
`consolidation-talk.md`, `label-new-speech.md`,
`madlad-talk-and-runs-triage.md`), the supervising boss and user need a clean
signal both when the directed doc first appears and when its plan or findings
materially change.

Keeping this as a convention in `topics/handoffs.md` (distinct
`Handoff created: <path> — ...` vs. `Handoff updated: <path> — ...` prefixes
inside the existing `[YA-DONE]` `Summary:` line) reuses YA's built-in
`[YA-DONE]` delivery channel without adding nonstandard YA server
configuration, while scoping it to directed handoffs/plans avoids noisy wakes
from routine private continuity saves.
