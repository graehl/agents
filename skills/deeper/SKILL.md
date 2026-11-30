---
name: deeper
disable-model-invocation: true
description: Rewrite a prompt so it operates at field-expert depth rather than the surface layer (deeper, not bigger). Use when the user invokes /deeper or $deeper.
---

# Deeper (`/deeper [X]`)

Reject literal compliance with a shallow framing and counter-propose a deeper
version of the same task—**deeper, not bigger**. Do not expand scope with
extra deliverables or side analyses; go one layer lower on the same question.

## Resolve the target

- `/deeper <X>` rewrites `<X>`.
- Bare `/deeper` rewrites the most recent substantive request or current plan
  in this conversation, keeping its constraints and context. If none is
  recoverable, ask for it.

## Before rewriting

Answer these four questions concisely, grounded in the actual workspace and
environment (distinguish raw inputs/tools reachable right now from missing
ones that would need fetching or installing):

1. **Field-pro gap:** What would a top professional in this field do here
   that the prompt is not asking for?
2. **Rawest material:** What raw data, artifacts, or primary sources would
   they start from instead of digested summaries or trusting our previous
   analysis?
3. **Instruments and methods:** What specific tools, queries, models, or
   procedures would they use (switching instruments, not just vocabulary)?
4. **External verification:** What—other than you or me (neither model
   self-judgment nor human manual review)—would show the result is right?

## Rewrite and stop

Rewrite the prompt to ask for exactly that, keeping it directly executable
and bounded to the original goal.

Stop after outputting the four answers and the rewritten prompt so the user
can approve or edit before running—unless the user explicitly asks to execute
it immediately.
