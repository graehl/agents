# research-survey — evidence and decisions

Append-only notes supporting the field-survey and frontier-map contracts.

## 2026-07-30 — survey is the effort; map is the product

- **Decision:** retain `surveys/<field>/survey.md`; rename the governing
  supplements from `survey-field.md` / `research-frontier.md` to
  `field-map.md` / `frontier-map.md`.
- **Reason:** “survey” is the recognizable research effort and collection;
  “field map” and “frontier map” are the persistent objects maintained and
  referenced by instruction and personal mastery state.
- **Scope extension:** repurpose the existing specs for addressable concept
  nodes, plausible discovery paths, a provisional claim inbox, and sparse
  mastery references rather than creating a parallel knowledge-map framework.

## 2026-08-22 — surveys default grounded and canonical

- **User decision:** `light`, `recall`, and `ungrounded` are aliases for one
  conversation-only mode: do not download a primary-source corpus and do not
  create or modify survey artifacts. A field- or frontier-survey request with
  no such modifier is grounded and persisted by default.
- **Location:** grounded surveys default to the canonical cross-project tree at
  `~/agents/surveys/<field-slug>/`; a project-local survey requires an explicit
  user location choice.
- **Boundary traces:** `brief grounded survey` stays concise and verified;
  `light frontier survey` returns speculative chat output and writes no
  `frontier.md`; `what is known about X?` remains an ordinary explanation
  unless it actually requests a survey.

## 2026-11-13 — per-paper results are committed

- **User decision:** a grounded survey commits our understanding of each
  paper read, emphasizing the purpose of the read, and not only the
  extracted text. Concept level is sufficient: the summary-level result
  for a paper is saved in sections of the concept page or pages. A reader
  may also produce one per-paper summary whose filename relates to the
  extracted Markdown.
- **Gap this closed:** the contract required concept pages but did not say
  that each reader's per-paper result must land in one. During the
  `punctuation-case-restoration` survey, three delegated readers were first
  briefed to return digests in their final reply, which would have survived
  only as whatever the synthesis kept.
- **Placement of the optional file:** `related-work/readings/<key>.md`,
  outside `extract/`, because the engine treats Markdown inside
  `extract/<key>/` as the extract (it renames a lone `*.md` there to
  `<key>.md` and hashes it).
- **Not done:** `related-work audit` and `status` do not check or count
  per-paper summaries.

## 2026-12-04 — survey tooling environments

Contributing-model: fable-5.2

- **Incident (user-attributed):** a session correcting two surveys after
  a review left `related-work audit` unrun and reported "exits 69 because
  PyYAML is missing from the default Python". graehl: "'pyyaml missing'
  is not an excuse", and for field-survey work "you should have used the
  correct uv or other python env — there are sig requirements to be able
  to extract from pdfs that will not be satisfied by the default python".
- **Tool fix first:** `scripts/related-work` now carries a `uv run
  --script` header declaring PyYAML, like `pdf-figures-svg`, so the
  command provisions itself. PyYAML was also installed into the host's
  default Python, which the tests use through `sys.executable`.
- **Instruction:** one Contracts bullet names the three environments
  (the script's own, `marker-pdf`, `uvx html2text`) and makes repair the
  response to a missing dependency. Traces: an agent running
  `python3 scripts/related-work audit` now gets an error pointing at the
  script's own header; an agent whose `marker_single` is absent is sent
  to `pdf.md` rather than to `pdftotext`; a host without `uv` still
  fails, which is correct, since nothing else there can extract either.

## 2026-12-22 — agent-onboarding packets (Layer 0 / 1 / 2)

Contributing-model: 4-neon

- **User decision:** after initial human browsing, the primary searcher and
  reviewer of field surveys is an agent onboarding post-cutoff research it was
  not trained on. Restructured the three-tier concept-artifact contract in
  `topics/research-survey.md` around tiered, delta-first operational packets:
  Layer 0 triage cards (~150–250 tokens, delta over pretraining prior,
  evidence ceiling, failure boundary, adopt-when trigger), Layer 1 operational
  specs (~1–2k tokens, symbol/shape table, minimal diff-pseudocode,
  load-bearing hyperparameters/gotchas, flat ablation-attributed evidence
  matrix with digitized figure values, composability/skeptics' notes), and
  Layer 2 primary artifact pointers.
- **Committed-extract revisit note:** recorded in `Design decisions` that
  committing full-text extracts under `related-work/extract/` may be dropped
  once Layer 1 operational packets prove reliably complete, since extracts are
  reproducible from Layer 2 provenance (`papers.yaml` + source URLs). Existing
  `related-work` staging and audit contracts remain unchanged in the meantime.
- **Standalone paper reads & indexing (2026-12-22):** extended `Governs:` and
  Contracts so any "extract / read this paper" request (with or without a
  field survey) leaves a durable Layer 0+1+2 packet. Defaults to
  `~/agents/papers/<key>.md` (matching `surveys/`), searching both
  project-local `papers/` and `~/agents/papers/`. Standardized Layer 0 YAML
  frontmatter so `rg` suffices early while keeping a local, uncommitted
  DuckDB index (`fts` + optional `vss`) a trivial stateless add-on later.
  Routine standalone reads do not need to persist a PDF extract, and invoking
  the full figure-preserving `marker-pdf` pipeline is at the agent's
  discretion.
