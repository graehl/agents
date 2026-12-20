---
slug: paper-multi-form-section-reuse
noticed: 2026-12-20
where: topics/document-writing.md; topics/paper-writing.md; topics/paper-outline.md
---

**Outcome:** one paper source builds more than one independent form of the
same work, for example a result-first paper and a narrative of discovery,
by reusing whole sections the way code reuses factored functions. Not
practiced yet: every paper so far has one form, with at most a long and a
short version of it. graehl proposed the mechanism on 2026-12-20 and judged
it straightforward.

**Approach:** the fragment layout in `document-writing` § Assemble very long
documents from ordered fragments already separates content from order. A
root file owns the reading order and each section is an included fragment.
Multi-form reuse adds one root per form over a shared fragment pool:

```text
index.qmd                  # form A: its abstract and its include order
index-narrative.qmd        # form B: its abstract and its include order
sections/
  _method.qmd              # shared: included by both roots
  _results-main.qmd        # shared
  _a-introduction.qmd      # form A only
  _b-introduction.qmd      # form B only
```

- A shared fragment is written to stand in either order. It does not say
  "as shown above" about material the other form places later, and it opens
  with its own heading.
- Each root owns what a form controls: abstract, introduction, section order,
  and the transitions between shared fragments.
- A passage that only one form needs inside a shared fragment uses the
  build's conditional content, the same switch the long and short versions
  use.
- Each root builds with its own output name, so both forms render from one
  commit.

**Unresolved:**

- Review edits are given with one built form in view. An edit that moves or
  rewrites a shared fragment changes the other form without anyone having
  read it. A check that lists which roots include a changed fragment would
  say which forms need a reread after an edit; nothing does this today.
- Where the sequence prefixes go. The current `_NN-` prefixes encode one
  reading order, which shared fragments do not have.
- Whether cross-references and figure numbering stay correct when the same
  fragment sits at different positions.
- How claim-provenance riders (`.repro.md` per section) attach to a fragment
  used by two roots.
- Whether two forms of one result are worth maintaining past submission, or
  whether this is a drafting aid for choosing the form before one is dropped.

Contributing-model: fable-5.2
