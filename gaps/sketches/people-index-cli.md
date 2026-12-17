---
slug: people-index-cli
noticed: 2026-12-17
where: topics/people.md, people/, fields/
---

**Sketch (intended future implementation, not a current defect):** Build an
`acli` helper (`scripts/people`, installed at `~/bin/people`) backed by an
auto-rebuilt, disposable SQLite index over committed `people/<slug>.md` and
`fields/<slug>.md` Markdown files (plus read-only joins against
`surveys/*/related-work/papers.yaml`).

**Why deferred:** At initial low entry counts, filenames and `rg` suffice; the
YAML frontmatter contract in `topics/people.md` is already structured so this
tool can be added later with zero file migration once dossier/field counts make
approximate matching or multi-hop graph traversal worth the code.

## Desired capabilities

1. **Markdown-authoritative, auto-built cache:**
   - Committed `.md` files in `people/` and `fields/` (merging project-local
     dirs over `~/agents/`) remain the sole source of truth.
   - Store the derived SQLite DB under
     `${XDG_CACHE_HOME:-~/.cache}/agents/people/<workspace-hash>.sqlite` (with
     `--db` override for tests) so no repo ever gets untracked DB files.
   - On every query, check file mtimes/sizes and incrementally re-index changed
     or deleted `.md` files before executing — eliminating manual rebuild steps
     and index drift.
2. **Approximate / clue-based recall (`people find <query>`):**
   - SQLite FTS5 + trigram / edit-distance matching over names,
     ASCII/diacritic-folded `aliases`, handles, `anchor`, `gloss`, body text,
     and field `reframing_of` names.
   - Dual output: matching a person includes their anchored fields and direct
     `links`; matching a field includes its anchored people and parent/related
     fields.
3. **Graph traversals (`people graph <slug> [--hops N]`):**
   - `WITH RECURSIVE` traversal across:
     - `person` \(\leftrightarrow\) `person` (`links` with `rel` and `note`
       aside — non-field-mediated ties like referrals, interviews, mentorship),
     - `person` \(\leftrightarrow\) `field` (`pioneered`, `works_in`,
       `explainer_for`, `skeptic_of`),
     - `field` \(\leftrightarrow\) `field` (`parents`, `related`,
       `reframing_of`),
     - optional read-only `person` \(\leftrightarrow\) `paper`
       \(\leftrightarrow\) `co-author` edges derived from
       `surveys/*/related-work/papers.yaml` (disambiguated by `openalex_id`
       where present).
4. **Room & memory-palace views:**
   - `people field <slug>` — room gloss, parent/related/reframing links, survey
     pointer, and anchored people grouped by role and the five traits.
   - `people floorplan` — field hierarchy with each room's anchored people's
     1-line `anchor` hooks for study/review.
5. **Survey integration & hygiene:**
   - `people survey-match <papers.yaml-or-survey-dir>` — fuzzy/alias match paper
     authors against `people/` (+ 1-hop neighbors) to flag high-prior authors
     on fresh pre-citation papers.
   - `people list [--origin ...] [--status ...] [--trait ...]` — review
     `agent-surfaced` / `provisional` entries for promotion or pruning.
   - `people lint` — validate YAML frontmatter, unknown field slugs, dangling
     `links` targets, and colliding aliases.

## Open decisions when implementing

- Whether to rely purely on stdlib `sqlite3` (FTS5 + Python trigram/difflib
  rescoring) or add optional vector embeddings later if purely conceptual
  clues outgrow lexical + alias + neighborhood search.
- Whether `people survey-match` should optionally query OpenAlex author IDs on
  request (network opt-in) or stay strictly offline by default.

Contributing-model: 4-neon-high
