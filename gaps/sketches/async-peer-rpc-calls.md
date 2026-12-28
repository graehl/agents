# Sketch: Formal Async Peer RPC Calls (`[YA-CALL]` / `[YA-REPLY]`)

- **Status:** sketch (agent-side protocol; builds directly on Yep Anywhere's proposed HTTP API v0 [session waits](~/ya/topics/http-api-v0.md#session-waits) and `createInput` `resolvesWaitIds`)
- **Date:** 2026-12-28
- **Contributing-model:** 4-neon

## Problem

Today non-subagent cross-session communication (boss ↔ worker requests, peer-to-peer queries, cross-repo reviews, or Spot-handover asks over `ya-v0 send`) is one-way fire-and-forget prompt delivery:

- There is **no correlation ID** tying a later reply back to the specific ask that triggered it (especially when a session has several overlapping peer requests in flight).
- There is **no caller-side record** of which replies are still outstanding—after compaction, a restart, or a multi-hour delay, neither the caller nor a human looking at YA knows whether an idle session is done or awaiting a reply from another session.
- Because callers cannot rely on structured correlation or visible wait tracking, sessions either poll (`ya-v0 read` / `ya-v0 follow` loops) or leave unanswered asks hanging silently.

Meanwhile, Yep Anywhere's proposed v0 `waits` surface (`POST /v0/servers/{serverId}/sessions/{sessionId}/waits`, `ya-v0 wait`, and `createInput` `resolvesWaitIds`) gives any session durable, restart-safe, UI-visible tracking of pending external notifications (`Awaiting N notifications`) with zero polling and zero extra model tokens. A formal async RPC ("call") convention can layer directly on top of that mechanism instead of inventing a parallel wait tracker.

## Proposal: Async Peer RPC Layered on YA v0 `waits`

An async **call** is a correlated message sent to a non-subagent peer session that expects a reply back to the caller session, paired with a caller-owned v0 wait that clears atomically when the reply arrives.

### 1. Lifecycle (4 steps)

1. **Allocate a `callId`** (caller-generated, e.g. `rpc:<8-hex>` or `rpc:<slug>-<4-hex>`). The corresponding caller wait ID uses the exact same string (`waitId = callId`).
2. **Register the caller's pending wait in YA v0** (before or alongside sending):
   ```bash
   ya-v0 wait add \
     --wait-id "rpc:a9f3c120" \
     --source peer-rpc \
     --label "peer:<target-label>: <short purpose>" \
     --summary "Awaiting reply from <targetSessionId> on <question/task>" \
     --eta 15m --expires 24h
   ```
   Now the caller can end its turn cleanly (or keep doing unrelated work); YA's `"Awaiting N notifications"` UI shows the outstanding peer call, and it survives compaction, provider teardown, and YA restarts without retaining an idle provider process.
3. **Send the `[YA-CALL]` envelope** via `ya-v0 send <targetSessionId>` (with `--server <targetServerId>` for cross-host peers):
   ```text
   [YA-CALL id=rpc:a9f3c120 reply-to=<callerSessionId> reply-server=<callerServerId> resolves-wait=rpc:a9f3c120 mode=async eta=15m]
   Intent: <one-line purpose, e.g. "Verify whether Spot worker i-045c is still needed">
   Request: <concise self-contained request + expected reply shape>
   [/YA-CALL]
   ```
   - `reply-to` and `reply-server` tell the callee where to send the reply (`reply-server` defaults to `self` on the same YA host; cross-host calls carry the caller's public `serverId` when bidirectional peering is configured).
   - `resolves-wait` names the exact caller `waitId` the callee passes to `--resolves-wait` on reply.
   - `mode=async` (default) means the callee answers when ready in its normal turn queue (`deferred`); `mode=urgent` hints `steer` or prompt attention when authorized.
4. **Callee replies with `[YA-REPLY]` + atomic wait clear:**
   When the callee finishes, it sends a message back to `reply-to` using `ya-v0 send <callerSessionId> --resolves-wait rpc:a9f3c120` (calling `POST .../inputs` with `resolvesWaitIds: ["rpc:a9f3c120"]`):
   ```text
   [YA-REPLY id=rpc:a9f3c120 status=ok|error|declined|deferred]
   Summary: <one-line answer>
   <concise payload, file paths, or decision>
   [/YA-REPLY]
   ```
   Because `createInput` resolves `resolvesWaitIds` atomically upon admission:
   - The caller wakes reactively with `[YA-REPLY id=rpc:a9f3c120 ...]` in its next turn (zero polling).
   - The caller's pending wait `rpc:a9f3c120` clears automatically at the exact moment the reply is admitted.
   - If the callee cannot answer (missing access, out of scope, needs user input), it replies with `status=declined` or `status=error` so the caller's wait still resolves cleanly instead of hanging until `expiresAt`.

### 2. Fan-out (scatter-gather) and cancellation

- **Scatter-gather:** A coordinator needing input from \(N\) peer sessions (e.g. auditing GPU Spot ownership or collecting SOP feedback across 3 research threads) issues \(N\) `[YA-CALL]` messages with \(N\) distinct `rpc:<id>` waits. As replies arrive asynchronously, `pendingWaitCount` decrements from \(N \to 0\); the caller checks `ya-v0 wait list --source peer-rpc` (or tracks received `id`s) to know when the quorum is complete without polling any peer.
- **Cancellation / timeout:** If the caller no longer needs a reply (or `expectedAt` passes and the caller moves on), it clears its own wait via `ya-v0 wait resolve rpc:<id> --status cancelled --outcome "superseded"` and optionally sends a short `[YA-CALL-CANCEL id=rpc:<id>]` notice so the callee doesn't waste work. Late replies after cancellation still land cleanly because `createInput` treats already-settled `resolvesWaitIds` as no-ops.

### 3. Optional CLI sugar (`ya-v0 call` / `ya-v0 reply`)

Once the underlying `ya-v0 wait` and `ya-v0 send --resolves-wait` primitives land, a thin convenience layer in `ya-v0` can remove boilerplate and eliminate hand-formatting mistakes:

- `ya-v0 call <targetSessionId> --label <short> [--eta <dur>] [--expires <dur>] -- "<request>"`
  1. Generates `rpc:<id>`, reads caller `{serverId, sessionId}` from `GET /v0/me`.
  2. Calls `createWait` on the caller's session.
  3. Sends the formatted `[YA-CALL ...]` message to `<targetSessionId>` via `createInput`.
  4. Prints `{callId, waitId, targetSessionId, receiptId}`.
- `ya-v0 reply <callId> --to <callerSessionId> [--status ok|error|declined] -- "<reply>"`
  1. Sends `[YA-REPLY id=<callId> status=...]` to `<callerSessionId>` with `resolvesWaitIds: [<callId>]`.

### 4. Relationship to existing signals & guardrails

| Mechanism | Direction / Scope | Tracking |
|---|---|---|
| Native subagent (`invoke_subagent`) | Parent → ephemeral child | Harness-owned lifecycle |
| `[YA-ASK]` | Session → User / Boss | Blocking question / async offer |
| `[YA-DONE]` | Worker → Boss / User | Assigned task completion |
| `[YA-CHECKIN]` | Worker → Boss / User | Progress heartbeat ([session-check-in-protocol.md](session-check-in-protocol.md)) |
| **`[YA-CALL]` / `[YA-REPLY]`** | **Peer session ↔ Peer session (non-subagent)** | **Caller-owned YA v0 `wait` cleared atomically by `createInput` `resolvesWaitIds`** |

- **No hidden recursion / storms:** Callees must not chain unbounded `[YA-CALL]` hops; carry an optional `hop=<n>` (default `1`, refuse `> 2` unless user-directed) and keep replies concise so peer context isn't flooded.
- **Authority boundary:** A `[YA-CALL]` carries no extra authority—the callee still enforces its own owned-path, approval, and read-only rules, and only replies if its launch credential is allowed to message `reply-to` (when the callee lacks management authority to call `ya-v0 send` back, see Open Question 1 below).
- **Compaction resilience:** Because pending calls live in YA's durable `session_waits` SQLite table rather than only in chat history, a compacted caller can run `ya-v0 wait list` on resume to recover every outstanding peer call.

## Open Questions

1. **Reply-back capability for non-management callees:** Today `createInput` requires `agentApiManagementEnabled` + a management launch lease. If a read-only peer session receives a `[YA-CALL]` and wants to reply *only* to the caller that called it, should YA eventually support a scoped one-shot `replyToken` (or allow replying to an active pending `waitId` that explicitly names `calleeSessionId`), so non-management sessions can answer `[YA-CALL]` without needing full cross-session management authority?
2. **Wait metadata for peer calls:** Should `createWait` carry an optional structured `peerSessionId` / `peerServerId` link (or encode it as an `inspect` entry `{label: "Peer session", kind: "session", path: ...}`) so the UI's `"Awaiting N notifications"` drawer lets the user jump directly to the callee session in one click?
3. **Batching vs. immediate wake on scatter-gather:** When a caller awaits \(N > 1\) peer calls, each `[YA-REPLY]` currently wakes the caller immediately via `createInput`. Should `createInput` or a future barrier wait support optional `wakeOnLastWait` (holding delivery until all \(N\) waits in a group resolve, or until timeout) to avoid \(N\) intermediate wake turns?
