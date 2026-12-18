# fields/ — broadly construed intellectual fields and problem areas

> Dual of [`people/`](../people/README.md): one file per broadly construed
> research field, problem area, or intellectual lineage (`<slug>.md`). These
> are domain/knowledge nodes — the rooms of the memory palace — distinct from
> agent-policy docs in [`topics/`](../topics/) and grounded literature corpora
> in [`surveys/`](../surveys/).

## Layout

- `<slug>.md` — one file per field (`optimizer-geometry.md`, `ai-futures.md`),
  with compact YAML frontmatter (`name`, `gloss`, `aliases`, `parents`,
  `related`, `reframing_of`, `survey`) and optional notes on open questions,
  competing schools of thought, or reading order.
- A field node does not require a grounded survey; when one exists, link it
  via `survey: surveys/<field-slug>/`.

## Convention

- Schema, lookup, and bipartite person \(\leftrightarrow\) field rules:
  [`topics/people.md`](../topics/people.md).
- Auto-synced fuzzy/graph query CLI across project and `~/agents` directories:
  `scripts/people` (`people --help`, disposable cache under
  `~/.cache/agents/people/`); conversational shortcut via
  [`skills/people/SKILL.md`](../skills/people/SKILL.md).
