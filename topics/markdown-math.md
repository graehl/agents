# Math in Markdown documents

> How to write formulas in a `.md` document so that YA and the repository
> web view both typeset them, including inside table cells, and which
> escapes plain text still needs.

Topic: `markdown-math`
Governs: writing a formula, a table cell holding a formula or a pipe, or a literal bracket in a Markdown document, and changing how a renderer reads math in Markdown

Read this before writing math or a table containing math or pipes in a
Markdown document, and before changing a Markdown renderer's math handling.

The contract describes what graehl's renderers do with Markdown as agents
naturally write it. It is not any Markdown dialect's grammar, and where the
two differ the contract wins (graehl, 2026-12-11).

## What to write

- **Inline math:** `\(...\)`, opening and closing on one line.
- **Display math:** `\[` alone on a line, the formula, then `\]` alone on a
  line, with no blank line between. A short one may be one whole line:
  `\[ a = b \]`.
- **In a table cell:** write the formula as anywhere else. A `|` or `\|`
  inside `\(...\)` belongs to the formula and never ends the cell:
  `| \(|x| \le \|v\|\) | next cell |` is two cells.
- **A pipe in a table cell outside math** is written `\|`, also inside a
  code span: `` `a\|b` `` shows `a|b`.
- **Dollar math** (`$...$`, `$$...$$`) is accepted but not preferred: a `$`
  is often a price, so a pipe inside `$...$` in a table still ends the cell.
- **Never Unicode pseudo-math** (`x²`, `aᵢ`, `∑`) in place of a formula.

## What stays plain text

- **Code** is never math: code spans, fenced and indented code, `<pre>`
  blocks, and YAML front matter.
- **`\[` in running text** is an escaped bracket, as Markdown needs before a
  parenthesis (`\[1\](note)`); only the block forms above are display math.
- **`\(` against or across a link label** stays a parenthesis. Paper
  extractors write citations that way:
  `[\(Devlin et al.,](#r) [2019\)](#r)`.
- Otherwise do not escape a parenthesis. Markdown never requires it, and a
  `\(` that finds a `\)` later on its line becomes a formula.

## Renderers

Keep both renderers aligned when changing this contract. They currently
differ on escaped brackets in running text.

- **Repository web view** (`project-templates/bases/repo-view/`):
  `gfm_math` in `files/repo_view.py` rewrites the bracket forms to the
  dollar forms pandoc's GitHub reader accepts, before pandoc runs. Tests:
  `project-templates/test_repo_view.py` (`GfmMathTest`).
- **YA** (`~/ya`): its Markdown renderer reads the bracket and dollar forms
  directly; `packages/server/src/augments/table-math-pipes.ts` keeps a
  formula's pipes inside its table cell. Contract text:
  `~/ya/topics/rich-text-rendering.md` § Math delimiter parity.

Known difference: YA reads `\[...\]` as display math in running text too,
where the web view keeps an escaped bracket.
