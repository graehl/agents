---
slug: reviews-quick-edit-across-seen
noticed: 2026-12-16
where: scripts/reviews comment events and new_events
---

A GitHub comment created at 12:00:00, synced at 12:00:10 and edited at
12:00:30 produces no event on the next sync. The 60-second edit filter
drops the update before the Seen filter drops the original. Keep quick
edits folded when both fit one catch-up, and surface edits crossing Seen.
Preserve the existing same-batch case in tests/test_reviews.py.

Contributing-model: 6.3-Astra
