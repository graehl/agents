---
name: people
description: Look up, near-match, or create a participant dossier across project and ~/agents people/ + fields/ directories, then recite a context-appropriate summary with top linked people for memory reinforcement. Use when the user invokes /people <query> or writes "people: <query>".
---

# /people — participant lookup, near-match, and seeding

Resolve `<query>` across both project-local `people/` + `fields/` and global
`~/agents/people/` + `~/agents/fields/` (project-local overrides global on slug
collision), plus the user's private rolodex of colleagues and contacts when
`~/.local/state/agents/rolodex/` exists. Hits marked `private` are for the
user's eyes: never repeat them in tracked files or anything sent or published.

## Workflow

1. **Query first with `people` (`~/agents/scripts/people`, on `PATH` as `people`):**
   ```bash
   people find "<query>"
   ```
   This auto-syncs the derived SQLite index from committed `.md` files and runs
   fuzzy/typo, alias, and FTS5 clue matching across both directories, returning
   each hit's traits, fields, and bidirectional `linked_people`.

2. **Evaluate matches:**
   - **Exact or strong near-match** (including typos or misremembered names):
     use the intended person cleanly (when correcting a typo, state only the
     intended name — never repeat the error). Read the dossier (`people show
     <slug>` or open the `.md` file) if body notes bear on the thread. If the
     user also supplied new context/referrals, update the dossier accordingly.
   - **Ambiguous near-matches:** list the top candidates with their 1-line
     `anchor`s and top links, and ask which one applies (or whether to create a
     new entry).
   - **No match, and the person is a colleague or private contact:** create
     `people/<slug>.md` in the rolodex, never in a repository, under the rules in
     `~/agents/topics/people.md` § Private rolodex: sourced facts only, and no
     traits unless the user states them. If you cannot tell whether someone is
     a public figure, use the rolodex.
   - **No other match (or explicit request to add/seed):** create a new dossier at
     `~/agents/people/<slug>.md` by default (use project-local `people/` only
     when explicitly requested), plus `~/agents/fields/<slug>.md` if adding a
     new field node, following `~/agents/topics/people.md`:
     - Set `origin: user-seeded`, `status: seed` (or `provisional` when
       grounded from live context/sources), `attribution: direct` (or
       `inferred (...)`), and `Contributing-model: <short-name>` on the dated
       note.
     - Wire known `fields` and direct person-to-person `links` (with brief
       `note` asides rather than venue nodes).
     - If the user rejects the created entry ("never mind" or similar), remove
       the newly created person (and any newly created field) file cleanly.

3. **Recite for the conversation (never verbatim):**
   - Synthesize concisely for the active context: `anchor`, relevant traits and
     caveats, anchored fields, and **top linked people** (each with a short
     anchor/relation hook for memory-palace reinforcement).
   - When a file was created or updated, include its clickable path once.
