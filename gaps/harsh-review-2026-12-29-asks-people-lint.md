# Harsh-review findings of 2026-12-29 in asks, people, a survey and the lint

Contributing-model: opus-5.6

From the periodic review of `da70b3def1f2..663fe69a5c94` (full record, untracked:
`harsh-review/da70b3def1f2..663fe69a5c94.verdict.md`). The reviewer reports
reproducing 1-4, 6 and 8. None has been fixed or checked a second time.

1. **Blocker:** `scripts/asks` `verb_ingest`: two `same_as` nudges about one closed
   ask open two asks, so one request can be answered twice. Follow the `renews`
   event to an ask already open and join it.
2. Same place: withdrawing a closed ask leaves its open renewal open.
3. `scripts/people` graph, survey-match, linked people and floorplan text print
   private rolodex anchors without `scope: private`, which `topics/people.md`
   promises.
4. `scripts/people` lint: a private entry sharing a tracked dossier's slug makes
   every tracked link to that dossier an error.
5. `surveys/multi-try-work-organization/survey.md:13,49`: "if and only if" gated
   communication omits Kim 2025's +74.5% for decentralized debate; the -70% on
   PlanCraft belongs to the arm that exchanges no messages.
6. `scripts/asks` `get_ask`: a non-scalar `same_as` ends in a sqlite traceback
   instead of the exit 3 data error.
7. `skills/check-ask/SKILL.md:4`: the argument hint offers `act`; the Mode table
   has no such row.
8. `scripts/commit-msg-lint:27` rejects mid-line mentions of the co-author trailer
   that the push hook allows, and its range mode ignores author identity.
