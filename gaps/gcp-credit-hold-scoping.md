---
slug: gcp-credit-hold-scoping
noticed: 2026-12-11
where: scripts/gcp-credit
---

**Gap:** `check --reserve` holds in `start-budgets.json` over-reserve in
three ways. All err conservative (credit is under-reported, never
over-approved):

- a hold records no billing account, so a hold made against account A
  also reduces what `gate` and `status --advisory` report for account B,
  although anchors are now chosen per account;
- once the reserved cluster is running, its accrued cost is subtracted
  as well as its hold, so it is counted twice until the hold expires;
- nothing releases a hold after a failed or cancelled launch; it lasts
  the full `--minutes`.

**Noticed while:** periodic harsh review of `997a5d868012..4e7011a972e9`.

**Fix sketch:** store the billing account with each hold and filter by
it; drop a hold once its cluster appears in SkyPilot cost history; add a
`release NAME` verb (or have `sky-start` release on a failed launch).

Contributing-model: fable-5.2
