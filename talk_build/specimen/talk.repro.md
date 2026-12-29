# Specimen reproduction rider

> Canonical sibling reproduction rider (`topics/claim-provenance.md`) for
> `talk_build/specimen/talk.md`. All numbers in the specimen are synthetic;
> this rider demonstrates how reproduction records, commands, SHAs, and
> provenance levels surface in Review mode and the Evidence view.

## Eighteen ferries became four {#headline-numbers}

- Run ref: `ferry-plan/20261225T101500Z` (synthetic specimen run)
- Commit: `deadbeef` (clean worktree)
- Command: `python3 -m ferry.solve --routes 18 --delay-cap 0.5 --time-cap 0.5`
- Provenance level: synthetic specimen (`record-missing` in this checkout)

## One hull design sits on the coastal Pareto frontier {#pareto}

- Run ref: `route-opt/20261225T114000Z` (synthetic specimen run)
- Commit: `cafebabe` (clean worktree)
- Metric: synthetic fuel index (lower↓), crossing time ratio on coastal schedule (36 routes)
- Caveat: `0.13×` foil-tuned time ratio is projected from basin scaling; open-water trial pending.

## Dual-slot dispatch falls back safely when dock match drops {#d2-pipeline}

- Commit: `feedface` (clean worktree)
- Command: `scripts/eval_dispatch --match-floor 0.25 --exact-schedule`
- Provenance level: exact schedule equivalence verified on 10,000 synthetic arrivals.
