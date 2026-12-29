# Publishing and updating Confluence Cloud pages

> Recipe for reading and updating Confluence Cloud pages via `~/bin/confluence`
> without losing existing content or collapsing wide tables.

Topic: `confluence`
Governs: reading, editing, or publishing Confluence Cloud pages and tables

## Freshness check before updating status/results pages

When updating a Confluence status, evaluation, or release page, take a global
view rather than patching only one row in isolation: check whether the page
**and** its underlying published release artifacts are up to date with our best
selected methods — including winning runs or models not yet placed in the
published release directory — and rectify both when either is delinquent
(2026-12-18).

## CLI workflow (`~/bin/confluence`)

`~/bin/confluence` (`~/agents/scripts/confluence`) authenticates via
`CONFLUENCE_SITE` / `CONFLUENCE_EMAIL` / token (defaulting to `~/keys.sh`) and
speaks Confluence Cloud XHTML storage format.

1. **Fetch current page and version:**
   ```bash
   ~/bin/confluence --acli-quiet --json get <PAGE_ID>
   ```
   Read `version` and `body` from the returned JSON.
2. **Edit by splicing, not rewriting:** To prepend a new section/table at the
   top of a page, concatenate `new_section + "<hr />" + old_body` (preserving
   all existing `local-id` attributes and tables verbatim).
3. **Dry-run, then publish with optimistic locking:**
   ```bash
   ~/bin/confluence put <PAGE_ID> --expect-version <V> --body-file /path/to/new.html --dry-run
   ~/bin/confluence put <PAGE_ID> --expect-version <V> --body-file /path/to/new.html \
     --message "Short description of update"
   ```
   `put` aborts on version mismatch and writes a pre-write backup to
   `~/.cache/confluence-backups/<PAGE_ID>/`; recover via `confluence restore`.

## Comments

`~/bin/confluence activity --after <TIME>` lists what other people did on
every page the account created or edited: each comment, with
people's names where it mentions them (`@you` for the account), and each edited
version. It leaves out edits saved as minor, made by an app, or whose
version message says a tool made them (`automated`, `auto-sync`, `bot`, or a
closing `sync)`). Give scheduled writers such a message.

`~/bin/confluence comments <PAGE_ID>` lists a page's footer and inline
comments with their reply threads (`id`, `kind`, `parent`, author account id,
plain text). To answer one, post storage-format HTML under it:

```bash
~/bin/confluence reply <COMMENT_ID> --kind footer --body-file reply.html --dry-run
~/bin/confluence reply <COMMENT_ID> --kind footer --body-file reply.html
```

`--kind` is the parent's kind as `comments` lists it. A reply cannot be
edited or removed through the helper, so read the dry run's `parent_text`
before posting.

## Wide and multi-column tables

A bare `<table>` in Confluence Cloud storage format renders inside the narrow
default page column (~760 px), and even a `full-width` table given a modest
pixel budget (e.g. `1100–1300 px`) crushes multi-word or parenthetical cells
into unreadable 10-character × 6-line vertical stacks. **Default to the full
modern-monitor table width (`1800 px`, Confluence Cloud's maximum table width)
unless the table is proven not to wrap at a narrower width** (graehl,
2026-12-18: reader tablets and laptops reliably provide at least `1920 px`,
usually `2560 px`). Always emit:

1. **Full-width layout and modern-monitor total width (`1800 px` default):**
   ```html
   <table data-table-width="1800" data-layout="full-width">
   ```
   Set `data-table-width` to **`1800`** by default (matching the sum of the
   `<colgroup>` pixel widths); only narrow below `1800` when every cell in
   every column demonstrably fits on 1–2 lines without awkward wrapping.
2. **Explicit `<colgroup>` pixel widths for every column (summing to `data-table-width`):**
   ```html
   <colgroup>
     <col style="width: 340.0px;" />
     <col style="width: 260.0px;" />
     ...
   </colgroup>
   ```
   Size columns to the actual longest cell content (headers + body, including
   parentheticals, units, and CIs) so cells stay 1–2 lines tall rather than
   wrapping to 6 narrow lines; avoid squeezing metric+delta+p-value cells into
   `60–96px` columns (those narrow widths fit only bare 4–5 char numbers).
3. **Storage-format cell markup:** Wrap cell text in `<p>...</p>` inside every
   `<th>` and `<td>`, inside `<tbody>`.
4. **Short headers + glossed lead paragraph:** Keep table headers to 1–2 short
   words (`ER3`, `CER3`, `GPU RTF`, `P11 CPU/TPU`) and define abbreviations,
   scoring view, and clip counts in the `<p>` immediately above the table.
5. **Confirm visually:** Agents without an authenticated Confluence browser
   session cannot verify rendered column widths directly; ask the user to
   refresh the page after a wide-table publish.
