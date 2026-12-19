# Research discovery and direction decisions

> Guidance for field surveys, frontier mapping and choice of direction.

## Practice

### Field surveys and frontier mapping

For field survey, prior-art, or direction-ranking work, load in order:

1. `literature-search.md` — retrieval and citation snowballing;
2. `field-map.md` — field organization and maintenance; and
3. `frontier-map.md` — provisional claims, voids, and capstone questions.

Resolve repo-root files first, then `~/agents/`; report a missing trigger target
once and continue. Search shared `~/agents/surveys/<field>/` before extracting a
field afresh from any repo. A survey's `survey.md` is the map and
`concepts/<short>.md` holds read-backed per-concept understanding. A paper
references and extends the shared survey rather than duplicating its extraction
cache, except for paper-specific overlap material. The full survey schema is
`topics/research-survey.md`.

When the current repo has no `surveys/`, resolve bare survey paths against
`~/agents/surveys/`. Cite the shared map or concept path so another reader can
find it. Keep paper-local related work only when no shared survey covers the
field or the material belongs to that paper's overlap tier.

An explicit field- or frontier-survey request defaults to grounded: fetch and
read sources, verify citations, and maintain
`~/agents/surveys/<field-slug>/`. Only explicit `light`, `recall`, or
`ungrounded` wording selects a conversation-only pass that downloads no
primary-source corpus and persists nothing. An ordinary explanation that does
not request a survey is not promoted into persistent survey work.

### Choosing a direction

Keep the objective, strongest alternative, decisive evidence and what would
change the choice in the supervising session. On a consequential change,
check the strongest objection against the underlying artifacts. If using
an independent reviewer, supply the question and evidence before your
preferred answer when anchoring could matter. Verify proposed corrections
and own the decision. Carry unresolved uncertainties into the existing
program record when future work depends on them.
