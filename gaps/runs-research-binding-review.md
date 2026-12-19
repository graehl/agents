---
slug: runs-research-binding-review
noticed: 2026-12-19
where: RUNS.md, RESEARCH.md, _RUNS/, _RESEARCH/
---

**Gap:** Both routers say their packets "hold the binding rules", and each
packet has a `## Binding rules` heading. `AGENTS.global.md` § Project topics
does not list them as a binding source. graehl does not want them truly
binding until they are reviewed (2026-12-19). Until then they are adopted
conventions: give them weight, but do not follow them blindly.

**First-pass review: harm if promoted as written** (agent judgment from
reading all eight packets; only item 2's incident is observed)

1. **Filling the GPU** (`_RUNS/resources.md` § GPU utilization,
   `_RUNS/monitoring.md` § Waiting on jobs). Launching a second job whenever
   VRAM use is under 50%, and calling idle capacity "the failure", would
   require runs nobody asked for. VRAM is a poor proxy for compute contention:
   a small-memory run can saturate the GPU, so a filler slows an urgent run
   and spoils timing measurements.
2. **Significance and ties as a shipping bar** (`_RESEARCH/evidence.md`
   § Evaluation scale and significance, `_RESEARCH/judgment.md` § Reading a
   tie). N>=200, 10,000 two-tailed resamples, and "don't-land" on a tie suit
   superiority claims. As binding rules they would block releasing the best
   measured system. Agents have already invented such a gate in `~/draft`,
   where the speech program now rules out a p<0.05 selection gate.
3. **Test set used once** (`_RESEARCH/evidence.md`). "Never chooses methods"
   and one full test run conflict with release tables that are rescored as
   models change, and with languages whose only usable set is the test split.
4. **Commit everything before launch** (`_RUNS/provenance.md` § Run records).
   The source gate is repo-wide. In a shared worktree it pushes an agent to
   commit a peer's unfinished code or not launch at all. It also rules out
   rsync-staged workers for tracked runs.
5. **Ablate before building further** (`_RESEARCH/judgment.md` § Component
   checks). Missing factorial cells "take priority over stacking further
   changes", whatever they cost or however little the answer matters.
6. **Closing lines for good** (same file). "A null on the predicted slice
   closes the line; do not search further contexts" and the frozen-protocol
   limits can entrench an early mistake made with a weak recipe.
7. **Advisor on every direction change** (`_RESEARCH/direction.md`
   § Research-advisor handoff). Consultation stays "owed" before a session
   ends, which adds cost and delay to decisions the user already made.
8. **Reproduce every strong variant first** (`_RESEARCH/evidence.md`
   § Reproduce before comparing). Right for a paper's claim, prohibitive for
   an internal choice.
9. **Asking on a timeout** (`_RUNS/monitoring.md` § Long-running commands).
   Asking whether to extend stalls unattended work.
10. **Fixed mechanics** that go stale or vary by host: the PyTorch allocator
    string, the 15-minute and 30-second figures, the 32-row review table,
    free-credit amounts.
11. **Paperwork by default** (`_RESEARCH/artifacts.md`, `workflow.md`): a
    paper, log, and gap per work unit, a Pareto figure at three systems, and
    the full resume reading order, even for small work.

**Better candidates for promotion:** state split and N with every result;
preview a newly wired output before trusting its numbers; check exit status,
row count, and raw rows before a decision-bearing readout; never log a command
that was not run; keep the only copy of an artifact off scratch; keep secrets
out of `agentctl.env`; label partially trained models; give every live run
something that reports its end.

**Fix sketch:**

1. Drop the "binding" wording from both routers and the packet headings while
   the review is open, along with the descriptions that repeat it in
   `README.md`, `topics/agent-instructions.md`, and
   `AGENTS/instruction-system.md`.
2. graehl reviews rule by rule. Index the survivors from a `RULES.md`, each
   with its scope (paper claim, internal choice, or release) and its exception.
3. Leave the rest as conventions, replacing absolute wording with the reason.

Contributing-model: opus-5.5
