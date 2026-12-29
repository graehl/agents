# Participant dossiers and intellectual fields

> Convention for selective, tracked `people/<slug>.md` dossiers, symmetric
> `fields/<slug>.md` intellectual-field nodes, source-prior epistemic weighting
> along five traits, and direct person-to-person relationship links.

Topic: `people`
Glossary: participant dossiers
Governs: evaluating sources by participant track record, maintaining people/ dossiers or fields/ nodes, or resolving people/field relationships

## Contracts

- **Location and resolution.** Global dossiers live in
  `~/agents/people/<slug>.md` with symmetric intellectual-field nodes in
  `~/agents/fields/<slug>.md`. A project may add its own `people/` and
  `fields/` directories for project-specific participants and areas; lookup
  merges project-local files over `~/agents/`, with project-local entries
  winning on slug collision.
- **Tracked Markdown only; visible by default.** `~/agents/people/` and
  `~/agents/fields/` are committed Markdown files; `people/README.md` disclaims
  that dossiers are agent-generated working assessments rather than verified
  biographies or endorsements. Keep genuinely private colleague notes or
  sensitive referrals out of tracked files: a person who should not be public
  at all goes in the private rolodex below; a private note about someone who has
  a tracked dossier goes in a git-excluded `<slug>.local.md` rider
  (`topics/topic-doc-format.md` § Private riders), never linked from it.
- **Private rolodex (optional).** `${AGENTS_ROLODEX:-~/.local/state/agents/rolodex}`
  holds the user's colleagues and contacts in the same `people/<slug>.md`
  format, outside every repository, readable only by the user. When it exists,
  `people` searches it with the other directories, it wins on slug collision,
  and its hits carry `scope: private`.
  - Use private entries to help the user: who someone is, what they work on, how
    to reach them. Never copy their content into a tracked file, commit message,
    public document, web query, or message to someone else. `people --public`
    leaves the rolodex out.
  - Tracked dossiers never link to a private one; `people lint` reports it.
  - An agent records only facts with a source and date: role, contact, current
    work, stated preferences. Traits and other judgments of a colleague come
    from the user, in their words, never inferred from messages or work.
  - The conversational memory cue below is for public figures; skip it for
    colleagues the user works with.
  - Add someone when the user asks. Nothing backs the directory up.
- **Source prior governs investigation budget and prior weight.** Even when a
  claim looks formally scientific and checks out on surface inspection (plausible
  math, clean tables, reasonable ablations), surface checks miss selection bias,
  benchmark overfitting, omitted negative runs, and bad problem framing. It is
  justified to spend more follow-up, reading, and reproduction effort on leads
  from people with strong track records on five traits — and to apply stricter
  disconfirming checks to polished claims from unknown or low-honesty sources.
  Source prior guides attention and skepticism; high-stakes decisions still
  require direct verification.
- **Five evaluation axes (per-axis evidence, not a single prestige score).**
  Record concrete, dated evidence and caveats only for axes with signal:
  1. `sharp` — technical rigor, catches subtle flaws, sound derivations/critiques.
  2. `creative` — generates non-obvious mechanisms, framings, or experiments.
  3. `honest` — reports negative results, states scope/failure modes, resists
     overselling (highest multiplier on trusting surface-checked empirical claims).
  4. `communicator` — high signal-to-noise explanations and transferable mental
     models (high ROI when entering an unfamiliar field).
  5. `intuition` — deep intuition-supporting views, taste, and structural sense
     of what actually matters or scales (distinct from cleverness/creativity;
     strongest weight on problem framing and direction selection).
  Mixed profiles are valuable: e.g., high `creative` + weak `honest` means mine
  for mechanisms, never accept headline numbers without independent checks.
- **Bipartite dual plus direct person-to-person ties.** People anchor into
  broadly construed intellectual fields/areas in `fields/<slug>.md` (distinct
  from agent-policy docs in `topics/`) via typed person-to-field edges
  (`pioneered`, `works_in`, `explainer_for`, `skeptic_of`), with field-to-field
  edges (`parents`, `related`, `reframing_of`, plus `survey` pointers to
  `surveys/<field-slug>/`). Non-field-mediated ties between people (referrals,
  interviews, mentorship, collaboration, intellectual influence, debates) live
  directly as typed `links` edges on dossiers; do not create separate graph
  nodes for venues, interviews, or forums — record those specifics as a brief
  `note` aside on the link itself. A link may be recorded on one dossier or
  reciprocated on both when distinct notes help; readers and graph traversals
  treat `links` bidirectionally.
- **Origin, status, and attribution.** Every dossier distinguishes
  `origin: user-seeded` (explicitly referred or requested by the user) from
  `origin: agent-surfaced` (noticed during research or field surveys), carries
  `status: seed | provisional | vetted`, and marks `attribution: direct` vs
  `attribution: inferred (<signal>)` when credit is guessed from multi-author
  work. Never prune `user-seeded` dossiers unasked.
- **Selectivity bar for `agent-surfaced` entries.** Do not create dossiers for
  every author encountered. During grounded surveys or substantive literature
  reading, auto-create an `origin: agent-surfaced` / `status: provisional`
  dossier only when a person clears at least one bar: (a) recurs across two or
  more notable works in the survey, (b) owns a standout solo/small-author result
  or unusually honest, high-signal critique/exposition, or (c) is a key
  principal of a method being built on directly. Report every auto-created or
  updated dossier in the task summary.
- **Multi-author principal attribution heuristics.** On large-author papers, do
  not assume uniform credit:
  1. Check the paper's Author Contributions and Acknowledgments sections first.
  2. Check external ownership signals (blog post or thread author, talk
     presenter, primary reference-repo maintainer/committer).
  3. Weight cross-paper recurrence across the subfield (especially a solo or
     small-author precursor leading into a larger lab paper) above raw slot
     order.
  4. Fallback when signals 1–3 are absent: first/co-first authors for execution
     and mechanism; last/senior author for framing and lab taste (strongest
     signal for `intuition` when the lab consistently ships sharp work across
     different first authors). Do not infer principal credit from middle slots
     of large industrial author lists without an explicit signal.
- **Conversational memory cue.** On first mention in a thread of a person in
  `people/`, add a compact parenthetical pairing their stable `anchor` with the
  dossier trait bearing on the current claim — e.g., `Name (anchor; trait
  relevant here)` — or a concise role/work gloss when introducing a notable
  principal not yet in `people/`. Reuse the file's stable `anchor` phrase
  across conversations rather than inventing biographical trivia (degrees,
  dates) so repetition reinforces memory. Omit on subsequent mentions in the
  same thread.
- **Conversational lookup (`people: <query>` / `/people <query>`).** Handled by
  `skills/people/SKILL.md`: run `people find "<query>"` across both
  project-local and `~/agents/` directories as the first pass, evaluate
  near-matches/typos, recite a concise context-appropriate synthesis (never
  verbatim) mentioning top linked people for memory reinforcement, or create a
  new dossier in `~/agents/people/<slug>.md` by default (reversible if the user
  says "never mind").
- **Markdown is sole authority; `scripts/people` auto-syncs a derived index.**
  Committed `.md` files in `people/` and `fields/` are the only tracked state.
  `scripts/people` (installed at `~/bin/people`, `acli: 1 complete`) builds and
  incrementally updates a disposable SQLite FTS5/fuzzy/graph cache under
  `${XDG_CACHE_HOME:-~/.cache}/agents/people/` from file mtimes on every query
  (`find`, `show`, `graph`, `list`, `floorplan`, `lint`, `survey-match`; see
  `topics/helper-scripts.md` § `people`). Keep frontmatter flat and
  deterministic so the pure-stdlib parser handles every file cleanly.

## Dossier format (`people/<slug>.md`)

Filename: lowercase ASCII kebab-case `first-last.md` (add a middle initial or
disambiguator only on collision). Start with a compact YAML frontmatter block
followed by Markdown sections; omit empty optional fields and sections.

```markdown
---
name: Full Name
anchor: "<10-15 word stable hook: signature idea/work + cognitive archetype>"
aliases: [Handle, "Alternate Spelling"]
affiliation: "Org or Lab (YYYY-MM)"
openalex_id: A0000000000
origin: user-seeded   # or agent-surfaced
origin_note: "Referred by ... / noticed in surveys/<slug> (YYYY-MM-DD)"
status: seed          # seed | provisional | vetted
attribution: direct   # or inferred (<reason>)
fields:
  - field: <field-slug>
    role: works_in    # pioneered | works_in | explainer_for | skeptic_of
    note: "<optional brief aside>"
links:
  - target: <person-slug>
    rel: referred_by  # referred_by | interviewed | interviewed_by | recommended_by | advisor | influenced_by | collaborates_with | colleague | debates (any concise snake_case rel)
    note: "<optional brief aside: specific interview, venue, or context>"
traits:
  # Include only axes with signal (sharp, creative, honest, communicator, intuition); omit unknown axes.
  sharp: "<brief 1-line calibrated note>"
  honest: "<brief 1-line calibrated note>"
---

# Full Name

> <anchor repeated or expanded to one crisp sentence>

## Signal & caveats
- **Sharp / Creative / Honest / Communicator / Intuition:** concrete evidence
  and calibration caveats (e.g., where to trust vs verify independently).

## Key works & notes
- YYYY-MM-DD (Contributing-model: <short-name> or user): ...
```

Keep frontmatter flat and predictable: scalar values, simple string lists,
lists of `{field, role, note?}` / `{target, rel, note?}` mappings, and flat
`traits` notes. Entries added or updated by an agent carry
`Contributing-model: <short-name>` on the dated note line (matching global
provenance rules).

## Field node format (`fields/<slug>.md`)

Filename: lowercase ASCII kebab-case `<field-slug>.md` (matching
`surveys/<field-slug>/` when a grounded survey exists). Symmetric with
`people/<slug>.md`: compact YAML frontmatter followed by optional Markdown
notes (open questions, schools of thought, reading order). Omit empty optional
fields.

```markdown
---
name: Field Display Name
gloss: "<one-sentence statement of what this intellectual area covers>"
aliases: [Synonym, "Older Name"]
parents: [<broader-field-slug>]
related: [<adjacent-field-slug>]
reframing_of: [<older-or-dormant-field-slug>]
survey: surveys/<field-slug>/
---

# Field Display Name

> <gloss repeated>
```

Keep `fields/` distinct from `topics/` (agent-policy docs) and `surveys/`
(grounded full-text literature corpora). A field node exists as soon as it is
useful for anchoring people or connecting ideas; it links to `surveys/` only
when a grounded survey exists.
