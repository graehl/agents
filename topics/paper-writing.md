# Paper writing

> Write a selected research paper as a form-led, evidence-traceable argument
> for a cold reader, inheriting the shared technical-writing contract without
> replaying the research program's chronology.

Topic: `paper-writing`
Governs: writing a selected research paper
Mandatory-reread: before continuing a selected research paper, or an artifact whose applicable topic explicitly inherits these authoring rules

<!-- reread:include technical-writing.md -->

## Enter from a selected publication case

Follow [`research-writing`](research-writing.md), which inherits the shared
cold-reader, terminology, display, and synthesis contract from
[`technical-writing`](technical-writing.md) and adds prior-art, attribution,
and citation coverage. The proposal portfolio, evidence ceiling, form
selection, and promotion path remain in
[`paper-drafting`](paper-drafting.md). Start a paper from its promoted proposal
or its outline ([`paper-outline`](paper-outline.md), the phase before this one,
while most evidence is still owed), not by treating every prior handout or
“paper draft” as manuscript prose.

The selected form from
[`successful-paper-forms`](successful-paper-forms.md) controls the abstract
promise, section order, principal comparison, and repeated presentation
cadence. A paper normally has one governing form. A theoretical result may
support the same central empirical claim; an independent reader promise usually
deserves a separate paper.

**Talk-first before drafting or compressing (2026-12-23):** before writing a
venue manuscript—especially when compressing a continually grown long draft or
multi-experiment program into a tight page limit (such as a 4-page conference
submission)—build and troubleshoot a short slide+notes talk
([`paper-talk`](paper-talk.md)) first, leaving any stale draft untouched until
the claim priority, one-comparison visuals, and failure boundaries settle.
Troubleshooting a talk is faster and higher-signal than prolonged outline or
prose editing because its visual bias and audience roleplay ("saying this while
showing this slide") surface misprioritized claims, weak baselines, and missing
controls immediately. Keep the outline as the flat evidence/definition ledger;
use the talk to settle the story before committing to manuscript prose.

<!-- reread:begin -->
Put an abstract at the beginning of every paper, immediately after its front
matter and before the body. Draft it early as part of the evidence-bearing
spine, then revise it after the body stabilizes. It states the problem and
regime, intervention or finding, principal quantitative result, and most
important scope boundary or community asset. A paper outline still begins
with an abstract, held to a few plain sentences taken from its claims;
unsupported quantities remain explicit `TBD`s rather than being omitted or
made fluent.

## Backfill the selected paper case

A serious paper is prospective after theme and form selection: use its outline
to identify research effort that would strengthen both evidence and legitimate
reader interest. Typical backfill includes stronger simple baselines,
uncertainty and replication, breadth or boundary cases, decisive qualitative
examples, cleaner visual comparisons, related-work contrasts, and releasable
community assets.

Every backfill item names the proposal verdict or claim it could change and
remains a `TBD` until its evidence exists. The writing phase may propose this
effort but does not itself authorize runs. When backfill fails, costs too much,
or leaves the evidence ceiling unchanged, narrow the claim or choose another
form instead of defending the selected narrative.
<!-- reread:end -->

## Draft the evidence-bearing spine

Draft the result-bearing spine before explanatory transitions: abstract claim,
principal comparison, one canonical figure or table, section-level takeaways,
and the limitations that bound the claim. Each load-bearing assertion traces to
the proposal's evidence matrix and then to a primary result, run record, or
source. Record that trace in the manuscript source as
[`claim-provenance`](claim-provenance.md) describes: invisible `ref:` comments
beside claims and a `.repro.md` rider per section.

<!-- reread:begin -->
The form cannot raise the evidence ceiling. Keep unsupported assertions
explicitly speculative, and make every `TBD` name the missing measurement and
outcome that would confirm or falsify the surrounding claim. Failed attempts
that affect validity, attribution, generality, or practical cost remain visible
even when routine chronology moves to the log or appendix.
<!-- reread:end -->

Consult [`paper-attractiveness`](paper-attractiveness.md) only after this spine
exists. Use its features to communicate a supported result or real community
asset, not to manufacture importance.

## Calibrate to the target venue and reader

Once a target venue is chosen (and as general good writing even before lock-in),
ground the manuscript's structure, visuals, and register in what that venue's
reviewers actually expect:

- **Load or create the per-venue submission guide
  ([`paper-venue-guide`](paper-venue-guide.md)):** check
  `~/agents/topics/venues/<venue>.md` (e.g.,
  [`venues/interspeech.md`](venues/interspeech.md)). If none exists for the
  target venue—or its verification date predates the current cycle—create or
  refresh it following [`paper-venue-guide`](paper-venue-guide.md) before
  drafting section prose or locking floats.
- **Verify venue rules up front ([`paper-venues`](paper-venues.md)):** check
  the current call for exact page limits (including short/regular vs. long
  tracks), which sections are exempt from the page limit (references,
  acknowledgements, limitations, ethics/AI disclosure, appendices), and any
  mandatory sections or desk-reject checks.
- **Inspect 2–3 published venue exemplars:** locate well-regarded recent papers
  in the target venue on related topics (covering both short and long length
  targets when the venue offers both) and visually inspect their rendered PDFs.
  Calibrate preamble/background length (how much field framing is expected
  before the method), float and visualization conventions (pipeline diagrams,
  compact tables, qualitative specimens), and narrative balance so the paper
  reads like a native venue submission rather than an internal report or wall
  of tables.
- **Use audience-native terms and concrete specimens:** translate internal lab
  metrics and arm codes into the venue's standard public terminology (e.g.,
  normalized WER/CER and descriptive method names), keeping internal provenance
  in footnotes or `.repro.md` riders. Keep abstracts focused on problem,
  intervention, headline result, and operating boundary—leave low-level
  statistical mechanics (such as bootstrap resample counts) in the body or
  captions. For prompt-driven or LLM-in-the-loop methods, include a concrete
  prompt and worked input/output specimen; for corpus/data papers, include a
  corpus/source/license summary (main body or appendix as the venue permits)
  and, when relevant, practical economics vs. reliable human effort.
- **Open questions / future work by paper length (2026-12-21):** in long-form
  papers, include a dedicated section naming the concrete questions raised by
  the results but left unexamined (e.g., *Open Questions* or *Future Work*); in
  short-form papers (such as 4-page regular conference submissions), keep that
  discussion inline inside the discussion, limitations, or conclusion rather
  than spending a standalone section on it.

## Account for compute, energy, and dollar cost

Consider a compact compute, energy, and cost section for every empirical paper;
include it when the quantities are material and can be estimated honestly.
Separate the terminal reproduction run, the critical path that produced and
validated the reported result, and the full research program when more than one
is available. For each reported scope, give hardware, accelerator- or
device-hours, elapsed time, the measured or assumed average power in watts,
estimated energy in kilowatt-hours, and the uncertainty or estimation basis.
Do not present thermal design power as a meter reading.

Report actual AWS Spot expenditure separately from a local-compute equivalent.
For local accelerator use, estimate the AWS Spot-equivalent cost from a named
comparable instance, region, price observation date, and per-device allocation;
state hardware mismatches such as L40 versus L40S. Keep that counterfactual
distinct from money actually spent. A useful compact table is `scope | stage |
hardware | device-hours | power basis | kWh | actual cloud spend | local
cloud-equivalent cost`.

Promote efficiency into the abstract or introduction only when the paper has a
fair comparison showing an unusually strong result per critical-path energy or
dollar—not merely a small absolute run. Name the quality, coverage, or other
achievement held in the numerator and the critical-path boundary used in the
denominator. Energy, money, and carbon are different quantities; estimate
carbon only with a sourced time-and-region electricity-intensity assumption.

## Cover the work that determines the claim

Cover the nearest competitive neighborhood completely enough that an informed
reader can audit the novelty, baseline, and alternative interpretation. Always
include the closest competing or alternative work and the most influential or
inspirational intellectual parents. Cite primary sources for borrowed tasks,
data, metrics, methods, code, theorems, and central results, and include
counterevidence that materially bounds the claim.

Appropriate density is an outcome, not a quota. Synthesize broader background
selectively and explain how each cited cluster relates to the paper. A
cite-heavy venue style does not justify bibliography padding, while a short
paper is not excused from the one omitted competitor that would change its
publication case. Use the shared field/frontier survey route in
`research-writing.md` before making novelty or absence claims.

<!-- reread:begin -->
## Gate submission on retrieved citations

No submission, camera-ready, or final revision of a paper proceeds—packaging,
upload, or declaring it final—until every reference the build actually cites
has persisted grounded-retrieval proof or an explicit user approval. Proof is a
record committed beside the bibliography with, per citation key: the URL or DOI
actually fetched, the retrieval date, the bibliographic fields confirmed
against that source (title, authors, year, venue, volume and pages,
identifier), and, for each citing claim, the source passage or number that
supports it.

A citation is unretrieved when its support rests on another paper's
description, a search snippet or index entry, or model memory. Present every
unretrieved citation to the user with what was attempted and what attests it;
proceed only after the user approves that citation, and record the approval and
its date in the same record. An added, corrected, or re-pointed bibliography
entry, or a changed citing claim, needs a fresh record entry before the gate
passes again. While the record is incomplete, stop and report the missing
entries instead of packaging.

A hyperlink is not a citation: it produces no reference-list entry and evades
this gate. The final review pass therefore sweeps the manuscript sources,
including tables, captions, and footnotes, for every link. A link whose target
is a published paper or preprint becomes a bibliography citation, which then
needs its own record entry. A link to a dataset, model, or tool may remain as an
access pointer, but when a paper describes that resource, the paper is also
cited where the resource is used.

Before choosing a venue, configuring a venue PDF build, or uploading a
submission, read [`paper-venues`](paper-venues.md) for current deadlines, page
limits, font/style desk-reject rules, and multi-build compliance checks.
<!-- reread:end -->

## Produce browser and submission artifacts

Follow [`document-writing`](document-writing.md) when the draft first needs a
renderer, bibliography, local assets, or multiple outputs. Start from one
canonical Markdown-plus source; Quarto is the operational default for ordinary
static HTML plus working PDF, while MyST or direct Pandoc may better expose a
future TeX handoff. Direct TeX becomes canonical only through an explicit
source promotion when a venue template cannot be represented repeatably.

Use [`document-writing-printable`](document-writing-printable.md) and
[`paper-venues`](paper-venues.md) for the venue and arXiv package. A browser
companion follows
[`document-writing-browser-interactive`](document-writing-browser-interactive.md)
and supplies a static printable equivalent for every interactive claim.

## Relationship to shorter research artifacts

A handout inherits these authoring rules at the lower cooperative-review proof
bar in `handout-writing.md`; a progress report may preview a paper case. A paper
may cite their recorded decisions or tables, but neither substitutes for a
self-contained manuscript: inherit shared wording and displays deliberately,
then re-establish the evidence chain and reader promise under the selected
form.

Manuscript-pass and attraction-feature candidates remain explicitly untested in
[`paper-writing.sketches.md`](paper-writing.sketches.md). Collaboration
platform, coauthor workflow, and venue-specific final checklists should be
decided for the first real paper rather than guessed globally.
