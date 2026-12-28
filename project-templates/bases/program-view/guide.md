# Program dashboards

`scripts/program_view.py` adds program dashboards to the repository web view
(`instructions/repo-view.md`): one page listing the project's programs, nested
by parent, and a papers page for each program that has papers. It reads the
repository as the project directory conventions lay it out
(`instructions/project-directory.md`): put a document where those
conventions say and the dashboard finds it; there is no registry to update.

## Turn it on

Pass the generator to the view:

```sh
python3 scripts/repo_view.py serve --pages scripts/program_view.py:pages
python3 scripts/repo_view.py enable -- --pages scripts/program_view.py:pages
```

The first serves it once; the second makes it the project's YA app. The
dashboard replaces the root page, and every document it links is served
rendered. `python3 scripts/program_view.py` prints what each program holds,
which checks discovery without a browser.

## What it shows

Per program: the charter's title and first paragraph, the focus heading of
its `ROOT.md`, and links to its charter, glossary, papers page, paper
proposals, newest handout, report, topics, gaps and sketches. Beside the
description sit its last commit (with `Contributing-model:` trailers and the
agentctl session that made it), uncommitted files, newest handoff, and recent
agent sessions whose registered scope lies inside it. Below, a
full-width row of expandable lists shows:
- papers, linked to their built HTML when available, otherwise their source;
  a `papers/<slug>.md` outline is listed with them, marked "(outline)";
- talks (`talk*.md`), linked to the reading page `talk build` wrote
  (`_build/talk.html`), or to the source marked "(not built)";
- field surveys, including those without a program charter;
- sketches (`gaps/sketches/`), with each sketch's title as its tooltip;
- handouts;
- other documents in the program's directory;
- open gaps and private handoffs.

Newest activity comes first, including each program's descendants. Choose
**A–Z** for alphabetical order, and **Flat** for one list of programs without
nesting. Flat programs retain clickable parent breadcrumbs. The TOC follows
the same ordering. Document date labels remain their publication dates when
the filename supplies one; activity uses the last commit, or file modification
time for uncommitted and private files.

The initial age cutoff is seven days. Enter a duration (`7`, `7d`, `12h`,
`2w`) or a UTC date (`MM-DD` in the current year, or `YYYY-MM-DD`), or use the
days slider. Hovering or focusing the age control or the search box shows its
accepted forms beside it (below it on phones). Older items and programs stay available behind counted folds.
The **Show these kinds** checkboxes choose what appears across programs: each
kind of file list, and **Status**, which is a program's description, links,
last change, newest handoff and count chips, and **Sessions**, which is each
program's recent sessions and the project-wide list. With Status off, programs
with nothing of the shown kinds are left out too. Right-click a kind
to select it alone: on Talks, that leaves program names with their talks.
Every item is listed once, under the nearest program whose directory contains
it; one in a directory without its own `PROGRAM.md` belongs to the enclosing
program. **Expand all
items** opens older content and every "N more" list for the selected kinds; **Reapply age cutoff**
restores the selected age and kind settings. All documents remain searchable
and expandable, including those beyond the initial preview limit.

**Recent sessions** includes Done and Unfinished work from `.agentctl/active/`,
`.agentctl/done/` and `.agentctl/stale/`, newest update first. A session's latest
record wins when it occurs in several directories. Sessions use the same age
cutoff as documents. Programs and papers preview the latest session in that
period. The project-wide list previews two. Open the counted folds for more
sessions in the period or for older records. The papers page uses the
seven-day default. These are registered work statuses, not a
query of running processes or YA sessions.

Search filters as you type, including collapsed content. Each word must appear
in a program's name or directory, or in the title, kind or path of an item of a
selected kind; file contents are not searched. A paper or talk is found by its
source path as well as its built page's, and by a pasted absolute path or URL
to either or to another file in its directory. Matching files expand temporarily; clearing
search restores the age and kind settings. `/` focuses search and `Esc`
clears it. A breadcrumb to a parent excluded by search clears the query and
reveals that parent. Hovering or focusing a document link shows a bounded
plain-text source excerpt when available; `Esc` dismisses it.

The kind checkboxes come first in the left rail, then search, sorting, nesting,
the age cutoff and the expand buttons. All of them also change which programs
the outline below them shows, or how. Back and reload return to the same
settings, search, open programs and open "N more" lists; a new visit starts from the defaults.
Each program's summary retains
expand/collapse buttons for its currently displayed branch. An outline link
opens the program it points to and its ancestors. The
repository root is the root program even without a `PROGRAM.md`. The
shallowest `ROOT.md` focus heads the page as the project's current focus.

The papers page lists each `papers/<slug>.md` outline and each
`papers/<slug>/index.qmd` project the program owns: built outputs (or
"outline"), latest `CHANGELOG.md` entry, last commit, open `` `TBD` `` count
in the outline or the project's section fragments, and recent sessions; then
the field
surveys it owns with their manifest sizes.

## Project links

To keep a page one click away, such as a dashboard in an ignored build
directory, commit a `PROJECT-LINKS.md` at the repository root with one link
per bullet:

```markdown
- [Systems and Work](untracked/systems-work/index.html)
```

The links appear as tiles beside the page title whatever the age, kind and
search settings. Each path is relative to the repository root, without `%`,
`?`, `#`, `:`, backslashes, parentheses, spaces, control characters or
dot-directories. Other lines, missing files and paths outside the repository
are skipped.

## Optional sections

Papers, talks, surveys, handouts, documents and recent sessions appear only when the
repository holds them. `.project-template/program-view.json` may give the page
a title and turn sections off:

```json
{ "title": "Research programs", "sections": { "documents": false, "sessions": false } }
```

Under `serve` the pages are regenerated on request once older than the view's
`--pages-max-age`, and at once after `program_view.py` is edited. Keep the
adjacent `program_view.js` and `program_view.css` with the Python generator;
it embeds them into each page so static builds need no additional requests.
