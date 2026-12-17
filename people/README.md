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
- Only Markdown dossiers are committed; a planned auto-synced derived SQLite
  fuzzy/graph index CLI is sketched in
  [`gaps/sketches/people-index-cli.md`](../gaps/sketches/people-index-cli.md).
- Private colleague or referral notes that should not be pushed belong in
  git-excluded `<slug>.local.md` riders (never linked from tracked files).
