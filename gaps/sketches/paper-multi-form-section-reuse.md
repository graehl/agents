---
slug: paper-multi-form-section-reuse
noticed: 2026-12-20
where: topics/document-writing.md; topics/paper-venues.md; topics/paper-writing.md; topics/paper-outline.md
---

**Outcome:** one paper source builds more than one independent form of the
same work, for example a result-first paper and a narrative of discovery,
by reusing whole sections the way code reuses factored functions. Not
practiced yet: every paper so far has one form, with at most a long and a
short version of it. graehl proposed the mechanism on 2026-12-20 and judged
it straightforward.

## What already exists

Most of the machinery is in use for a narrower purpose.

- `document-writing` § Assemble very long documents from ordered fragments:
  one fragment per section, and a root file that owns the reading order
  through Quarto `include` directives.
- `paper-venues` § Multi-build setup, short-vs-full content switching:
  a second root beside `index.qmd` (such as `_short.qmd`) that includes only
  the fragments the short build keeps, selected by pointing the build
  config's `root` at it.
- Quarto conditional blocks (`.content-visible when-profile="..."`) with
  `_quarto.yml` profiles, so one fragment can serve two builds.
- Quarto cross-references (`@sec-`, `@fig-`, `@tbl-`) resolve by label, so
  numbering follows whatever order a root gives.

A second form is the same arrangement used for a different purpose. The
short build drops fragments from one order. A second form reorders them and
supplies its own framing.

## Design

**Roots.** One root per form, each a short file: front matter, then the
include list.

```text
index.qmd                  # form A (result-first)
_narrative.qmd             # form B (narrative of discovery)
sections/
  _method.qmd              # shared
  _results-main.qmd        # shared
  _results-ablation.qmd    # shared
  _a-00-abstract.qmd       # form A only
  _a-10-introduction.qmd
  _b-00-abstract.qmd       # form B only
  _b-10-introduction.qmd
  _b-25-first-attempt.qmd  # form B only: the overturned hypothesis
```

A root owns what a form controls: title if it differs, abstract,
introduction, section order, conclusion, and any bridge between two shared
sections. A bridge is a form-only fragment of a few sentences, placed between
two includes. It is not text inside either shared fragment.

**Shared fragments.** The contract that makes a fragment reusable is close to
the one a function needs:

- It opens with its own heading and label, and states what it establishes in
  its first sentences without relying on the preceding section.
- It refers to other sections and displays by label, never by position
  ("above", "the previous section", "as we will see").
- It defines a term it introduces, or cites the labelled section that does.
  Each root must include that section before the first fragment that uses
  the term; this is the dependency order, and it is the one ordering
  constraint a form cannot change.
- It does not announce results as surprising or expected. That framing
  belongs to the form.

Form-only fragments carry a form prefix and sequence number, since they have
one order. Shared fragments carry no number, because no single order applies.

**Switches inside a shared fragment.** A sentence only one form needs uses a
profile-conditional block, with one profile per form. Long and short versions
use the same mechanism, so the profiles combine: `a-full`, `a-short`,
`b-full`. If conditional blocks in a shared fragment grow past a few
sentences, the fragment is not really shared and should be split into a
shared core and form-only pieces.

**Builds.** One build config per root, each with its own output name, so both
forms render from one commit and can be compared side by side.

**Provenance.** A `ref:` comment sits beside its claim, so it travels with a
shared fragment. A section's `.repro.md` rider is a sibling of the fragment
file, not tied to its position, so one rider serves both forms.

**Outline.** An outline that keeps two forms open
(`paper-outline`) can mark, per claim and per matrix row, which forms would
use it. That marking is the first draft of the two include lists.

## Keeping the unread form honest

Review edits are given with one built form in view. An edit to a shared
fragment changes the other form without anyone having read it, and a moved
passage can break the dependency order there.

Two checks would contain this. Neither exists.

- **Impact listing.** Given a diff, list each changed fragment and the roots
  that include it, so the session knows which other forms need a reread. The
  include lists make this a lookup.
- **Contract lint.** For each root, walk the include order and flag a label
  cited before the fragment that defines it, and flag positional phrases in
  shared fragments.

A lighter rule in the meantime: an edit requested against one form goes into
a form-only fragment or a conditional block when it changes framing, and into
the shared fragment only when it changes content both forms should carry.

## A trial that would settle whether it is worth it

Take one finished single-form paper with fragments already split. Write a
second root and only the form-only fragments it needs, without editing any
shared fragment. Count the shared fragments that had to be edited anyway to
satisfy the contract, and the share of the second form's text that is
form-only. If most sections reuse untouched, the mechanism holds. If most
need conditional blocks, two forms are two papers that share tables.

## Unresolved

- Whether two forms are kept past submission, or whether this is a drafting
  aid for comparing forms before one is dropped.
- Whether a venue's dual-submission rules treat two forms of one result as
  the same paper.
- How review comments anchored to a built form map back to shared fragments
  when the same fragment appears at different positions.
- Whether figures need form-specific captions, since a caption often carries
  framing.
- Whether a narrative form needs sections with no counterpart at all in the
  result-first form, which would shrink the shared pool.

Contributing-model: fable-5.2
