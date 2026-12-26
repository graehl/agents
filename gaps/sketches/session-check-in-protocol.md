# Sketch: Recurring & Triggered Session Check-Ins (`[YA-CHECKIN]`)

- **Status:** sketch (agent-side protocol; companion runtime/UI sketch at `/local/graehl/yepanywhere/gaps/sketches/session-check-in-delivery-and-tooltip.md`)
- **Date:** 2026-12-26
- **Contributing-model:** 4-neon

## Problem

Today workers have only two structured one-way signals to bosses and Yep Anywhere:
- `[YA-ASK mode=blocking|async]` — needs a decision, approval, or offer response.
- `[YA-DONE scope=step|all]` — a concrete task or milestone finished.

Long-running work (multi-hour GPU training, Spot sweeps, multi-stage builds, or slow monitoring) often sits between milestones where nothing is "done" and nothing needs user input, yet a boss or human wants lightweight visibility: *"check in every 30 min"*, *"check in at step 12k or if loss spikes"*, or *"check in when Spot acquires an instance."* Without a dedicated signal, workers either stay silent (forcing bosses to poll via `ya-v0 read` or `agentctl`) or misuse `[YA-DONE scope=step]` for mere heartbeats, causing spurious boss wakes.

## Proposal: `[YA-CHECKIN]` Signal & Request Convention

### 1. Requesting check-ins (boss or human → worker)

A human or boss brief can request check-ins in plain text using either:
- **Recurring cadence:** e.g., *"check in every 30 min while training runs"* (implemented by the worker via native `schedule` / cron or wake timers — never shell `sleep`).
- **Event / threshold triggers:** e.g., *"check in on Spot acquisition, at every 6k steps, on ETA slip > 30 min, or on any error/retry."*
- **Quiet-on-no-change rule (default):** if a recurring timer fires and nothing meaningful changed since the last check-in (e.g., job still advancing at steady rate), either skip emitting or emit only when TTL is nearing expiry so check-ins stay signal-dense and avoid waking the boss unnecessarily.
- **Stop condition:** cancel recurring check-in schedules as soon as the tracked work reaches `[YA-DONE scope=all]` or pauses for a blocking `[YA-ASK]`.

### 2. Wire format emitted by the worker

```text
[YA-CHECKIN urgency=info|alert ttl=2h]
Summary: <one-line current status, e.g. "Step 18.1k/60k on 2×Blackwell Spot (0.43 s/step, ETA ~5h); dev-12k saved">
Ref: <optional path to live handoff/checkpoint .md, e.g. research/mt/handoffs/madlad-talk-and-runs-triage.md>
Next: <optional next expected event or check-in trigger, e.g. "Step 24k decode ~00:15 UTC">
[/YA-CHECKIN]
```

Fields:
- **`urgency` (default `info`):**
  - `info`: routine status update (delivered to boss on requested cadence / next batch window; refreshes sidebar tooltip without interrupting an idle boss unless boss explicitly subscribed to immediate check-ins).
  - `alert`: unexpected stall, Spot preemption, ETA slip, OOM/retry, or anomalous metric (eligible for prompt boss wake, similar to an unanswered ask).
- **`ttl` (optional, default `2h`):** explicit freshness window (e.g., `30m`, `2h`, `6h`) telling YA how long this check-in stays relevant to display in tooltips/hover cards before aging out as stale.
- **`Summary:` (required, 1 line, ≤ ~140 chars):** concise, standalone status readable out of context in a boss digest or sidebar hover tooltip.
- **`Ref:` (encouraged when maintaining a living doc, optional):** project-relative or absolute path to the session's handoff/checkpoint `.md` (encouraging workers to update a compact durable handoff/checkpoint file and point the check-in at it rather than dumping long state into chat).
- **`Next:` (optional, 1 line):** next milestone, ETA, or trigger.

### 3. Semantics vs. `[YA-DONE]` and `[YA-ASK]`

| Signal | Meaning | Boss wake | Sidebar tooltip |
|---|---|---|---|
| `[YA-ASK]` | Needs decision / input | Immediate / 5 min (`blocking` / `async`) | Question badge |
| `[YA-DONE scope=all]` | Assignment finished | Immediate (5 s) | Last completion |
| `[YA-DONE scope=step]` | Concrete milestone finished | Batched / 30 min | Milestone status |
| `[YA-CHECKIN]` | Progress / health heartbeat (not done, not asking) | Batched / per-policy (`alert` sooner; `info` quiet/piggybacked) | Live hover preview while age ≤ `ttl` |

### 4. Candidate `AGENTS.global.md` / boss-instructions promotion

Once YA parses `[YA-CHECKIN]`:
- Add a 3-line subsection next to `Signaling task completion` in `~/agents/AGENTS.global.md` documenting `[YA-CHECKIN urgency=info|alert ttl=<dur>]` (emit only when requested by the user/boss or during multi-hour autonomous runs where progress visibility was asked for; never emit on short single-turn tasks).
- Mention in YA's boss instructions that bosses may ask workers for recurring or trigger-based `[YA-CHECKIN]` updates instead of polling with `ya-v0 read`.

## Open Questions

1. Should `[YA-CHECKIN]` be purely opt-in (only emitted when requested in the prompt/brief), or also allowed proactively during multi-hour `agentctl`/Spot wakes? (Defaulting to requested-or-long-job avoids noise on short coding turns.)
2. Should `ttl` also auto-expire immediately when the worker starts a new user turn or emits `[YA-DONE scope=all]`? (Yes — a newer `[YA-DONE]` or new user prompt supersedes an older in-flight check-in.)
