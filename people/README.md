# people/ — participant dossiers

> **Disclaimer:** Dossiers in this directory are **agent-generated and personal
> working assessments** maintained as memory anchors and research-triage priors
> (sharpness, creativity, honesty, communication, and intuition-supporting
> views). They are provisional, may contain inferred multi-author attributions
> or calibration errors, and are not verified biographies, credentials, or
> formal endorsements.

## Layout

- `<slug>.md` — one dossier per tracked person (`first-last.md`), with compact
  YAML frontmatter (`name`, `anchor`, `aliases`, `origin`, `status`,
  `attribution`, `fields`, `links`, `traits`) and dated evidence notes.
- Dual intellectual-field nodes live symmetrically in
  [`../fields/`](../fields/README.md) (`fields/<slug>.md`, distinct from
  agent-policy docs in `../topics/`).

## Convention

- Authoring rules, source-prior policy, non-field-mediated links, and
  multi-author attribution heuristics: [`topics/people.md`](../topics/people.md).
- Only Markdown dossiers are committed; `scripts/people` (`people --help`)
  auto-builds a disposable SQLite fuzzy/graph cache under
  `~/.cache/agents/people/` across project and `~/agents` directories.
- Conversational shortcut: `/people <query>` or `people: <query>`
  ([`skills/people/SKILL.md`](../skills/people/SKILL.md)).
- Private colleague or referral notes that should not be pushed belong in
  git-excluded `<slug>.local.md` riders (never linked from tracked files).
