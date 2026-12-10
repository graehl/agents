# Frontier capability review

> A selective register of instruction guidance whose strictness or routing may
> need reevaluation as frontier models improve, reviewed from new evidence or
> on a 60-day backstop without making heavyweight evaluation routine.

Topic: `frontier-capability-review`
Governs: reevaluating a capability-sensitive instruction as models improve

This is the durable landing page for model-capability-sensitive guidance, not
a gap that remains open until every entry disappears. The owning instruction or
topic remains authoritative. This register says why a rule is worth revisiting,
what evidence would change it, and whether experience has already downgraded or
retired an earlier default.

## Admission bar

List an item only when model or harness capability plausibly changes the right
strictness, routing, or ceremony and a future review could materially improve
behavior or reduce prompt cost. Do not index every provisional rule, ordinary
product TODO, or policy whose need is independent of capability.

A review is due after a major frontier-model generation, when the user brings
fresh experience, or on the 60-day scheduled backstop. A due review is allowed
to conclude that no evidence changed and make no wording edits.
The tracked prompt source at
[`at/frontier-capability-review.md`](../at/frontier-capability-review.md) and
its clone-local activation implement that backstop.

## Evidence and disposition

Use the lightest evidence that can change the decision:

1. Start with new user experience and ordinary task/session traces.
2. When a plausible capability improvement is cheap to test, run a bounded
   anecdotal **presumption switch**: temporarily assume the new frontier model
   can supply the formerly missing judgment, relax the selected rule for one
   suitable session, and inspect the outcome.
3. Reserve controlled guidance-A versus guidance-B evaluation—such as the
   paired SWE-bench-style design in
   [`instruction-ablation.md`](instruction-ablation.md)—for explicitly
   high-value items whose likely benefit justifies the substantial compute and
   analysis cost. A calendar review never requires this tier by itself.

For each reviewed item choose `retain`, `narrow`, `relax`, `promote`, or
`retire`. Update the owning guidance first, then this register, and append the
evidence or trace to
[`frontier-capability-review.evidence.md`](frontier-capability-review.evidence.md)
or the owning instruction ledger. Do not churn wording merely to prove that a
review occurred.

## Register

| Guidance | Current stance | Owning guidance | Why capability-sensitive / what would change it |
|---|---|---|---|
| Outsourcing worker decisions to an advisor | **Retired.** Ask for findings and arguments for and against the worker's proposed choice, then decide independently; do not ask the advisor to choose, rank what the worker should do, grant permission, or accept a rebuttal. | [`_RESEARCH/direction.md`](../_RESEARCH/direction.md) and [`advisor/serve.md`](../advisor/serve.md) | Reconsider only if the user or a governing artifact explicitly delegates a decision, or a later advisor demonstrably has broader relevant context and an agreement loop improves decisions enough to repay its latency. |
| Frontier end-state-over-checklist latitude | **Frontier-only relaxation; explain material deviations, not every satisfied step.** | [`AGENTS.frontier.md`](../AGENTS.frontier.md) | Promote, narrow, or retire based on whether newer tiers reliably infer checklist purpose without bypassing observable gates or compaction refresh. |
| Frontier latitude for opportunistic cleanup in user-authored code | **Frontier-only relaxation.** | [`AGENTS.frontier.md`](../AGENTS.frontier.md) | Revisit when a new tier's scope judgment or blame-aware cleanup quality changes materially. |
| Opus path-trace tightening and empty-search positive control | **Removed from the boot on trial, 2026-12-10.** Verbatim text waits in [`AGENTS/presumed-defaults.md`](../AGENTS/presumed-defaults.md). | [`AGENTS.opus.md`](../AGENTS.opus.md) | All working/research sessions run Opus 5.5+ in first-party harnesses; restore if traces show consequential ungrounded cross-file claims or missed case-folded callers. |
| Opus continuation through long, compacted sessions | **Model-specific tightening (retained; now inlined in `claude` boot).** | [`AGENTS.opus.md`](../AGENTS.opus.md) | Narrow or retire if a successor generation stops inferring false context exhaustion under compaction, or a harness exposes a reliable capacity signal the model uses correctly. |
| Copilot route's strict delegation proof | **Route-specific tightening; dropped from first-party `claude` boot 2026-12-10 (stays in `copilot` boot only).** | [`AGENTS.copilot.md`](../AGENTS.copilot.md) | Relax if Copilot route traces no longer show planning-subagent or overdelegation pressure; retain if the harness tendency persists. |
| Post-compaction routed-packet refresh | **Conservative unknown-capability default; exact harness reconstruction may discharge it.** | [`AGENTS.global.md`](../AGENTS.global.md) and [`agent-instructions.md`](agent-instructions.md) | Adjust only from observed residency/retrieval behavior for the named harness, model, effort, packet, and request class, with a safe fallback. |
| Search needles in the doc-comment site, plus the search-first naming/string/file rules adopted with it | **Provisional adoption, 2026-09-15; unvalidated.** The needle rule is a deliberate departure from "write no redundant comments". | [`software-aesthetic.md`](software-aesthetic.md) § Comments › Search needles in the doc-comment site, § Names are search queries and its marked siblings; [`software-aesthetic.coordinated.md`](software-aesthetic.coordinated.md) § One spelling per concept | Premise is grep-first navigation by agents that search literal phrases. Retire the needle rule when agents demonstrably search a project's camelCase/CamelCase/under_score equivalents of a phrase unprompted; relax the naming-length rules if LSP/semantic navigation becomes the default path; retire the set if traces show cost (verbose names, mechanical doc lines) without found-first-search benefit. Ledger: [`software-aesthetic.evidence.md`](software-aesthetic.evidence.md). |
| Shared procedural scaffolding on Astra and peer frontier models | **First shared reductions applied; Nov 29 single-file triage verified by Slice 4 telemetry (2026-12-10).** | [`AGENTS.global.md`](../AGENTS.global.md), [`AGENTS.user.md`](../AGENTS.user.md), [`AGENTS.codex.md`](../AGENTS.codex.md), and [`agent-instructions.md`](agent-instructions.md) | Post-triage telemetry (135 sessions) showed Codex topic trigger rates rising from ~1% to 54% (`commits`), 30% (`testing`), and 83% (`PROGRAM.md`) with no Claude/`agy` regression. Remaining [candidates](agent-instructions.sketches.md#astra-and-shared-instruction-reductions) and the [deferred testbed](../gaps/instruction-guidance-evolution-testbed.md) do not authorize experiments. |
| Generic engineering coaching: map unfamiliar code and read the whole file before a wide change; no permissive fallbacks to make a trace pass; fix the violated contract, not its symptom. Also two Opus 5 patches (request-verb lookup, self-matching process searches). | **Retired, 2026-12-10.** Trial ran 30 days (since 2026-11-10) with no user-noticed misses; appendix copy deleted from `AGENTS/presumed-defaults.md` (Git retains verbatim text). | [`AGENTS.global.md`](../AGENTS.global.md), [`AGENTS.opus.md`](../AGENTS.opus.md) | Reopen only if future frontier traces regress on these behaviors. |
| Generic read-and-edit technique: reread before editing when content is stale, copy exact-match edit text instead of composing it, widen a repeated anchor with a unique line, skip rereads when solo. | **Generalized to all frontier boots on trial, 2026-12-10** (Claude-only since 2026-11-14). Verbatim text waits in [`AGENTS/presumed-defaults.md`](../AGENTS/presumed-defaults.md); shared-worktree peer check (`agentctl others`/`take`) remains universal in `AGENTS.global.md` § Active sessions. | [`AGENTS.global.md`](../AGENTS.global.md) § Active sessions; [`AGENTS.user.md`](../AGENTS.user.md) § Worktree coordination; [`AGENTS.claude.md`](../AGENTS.claude.md) | Restore if traces show edit-anchor retries rising on Claude, Astra, or Neon, or edits landing on peer changes. |
| Generic verification coaching ("verify cheaply checkable facts", "run a concrete verification pass") and duplicate Anthropic gloss restatement | **Removed from the boot on trial, 2026-12-10.** Verbatim text waits in [`AGENTS/presumed-defaults.md`](../AGENTS/presumed-defaults.md). | [`AGENTS.global.md`](../AGENTS.global.md) § Verification and retrieval; [`AGENTS.anthropic.md`](../AGENTS.anthropic.md) | Working/research sessions use Opus 5.5+ / Astra / Neon in first-party harnesses; `AGENTS.user.md` already carries the optional-gloss preference and `AGENTS.global.md` keeps the `sessions` lookup steer. Restore if unverified assertions, skipped end-of-task checks, or redundant glosses recur. |
| Completion observation for live runs: tracked background wait/watch versus a blocking wait held in the turn | **Relaxed, 2026-12-10.** Any observer that starts a turn on exit qualifies; the announcement protocol, earned wait ladder, and cache-warming cadence are retired. | [`_RUNS/monitoring.md`](../_RUNS/monitoring.md); [`codex-session.md`](codex-session.md) | Depends on the harness reporting background exits and the model acting on them. Restore a blocking-wait requirement for a harness or model whose traces show a finished job left unconsumed with idle capacity. |

## Review output

A useful review records the trigger, model/harness/effort, evidence inspected,
disposition per affected row, and exact owning guidance changed—or `no change`
with the reason. It may add a newly observed high-value item or remove one whose
owner and historical disposition are sufficiently discoverable elsewhere.
