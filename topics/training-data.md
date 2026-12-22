# Training and evaluation data boundaries

> Preserve source identity and meaningful split independence when acquiring, segmenting or partitioning model data.

Topic: `training-data`

Read when acquiring or partitioning training/evaluation data, including
corpus-quality smoke evaluations. This conditional route is reached from
[ML model development](ml-model-development.md); it is not a routine read
for inference on an already frozen, unchanged evaluation set.

## Split the source before its segments

Choose the independence unit for the claim before sampling or segmenting.
Keep a source document, recording, conversation or episode wholly within one
train/dev/test role where that boundary is available. Related sentences or
audio crops share content, voices and recording conditions; random row splits
can overstate generalization. Retain parent identifiers through segmentation,
transcription, translation, augmentation and repackaging, and check that
parent sets do not intersect across roles.

Document/recording separation does not establish speaker, author, site or
domain separation. Add those grouping constraints when the intended claim
requires them, and report unknown identities or unavoidable overlap. Do not
claim unseen-speaker performance from recording-disjoint data alone.

Preserve established benchmark split roles. If a source spans upstream
splits, prevent its training portions from leaking into a custom held-out
comparison; record the exclusion or whole-source reservation. A new internal
split may be useful, but name it as such rather than silently relabeling the
publisher's benchmark. Freeze group assignments, selection rule and seed
before viewing model results, and retain reservations independently of which
files were successfully retrieved. New segments inherit their parent's role.

When boundaries are unavailable, record that limitation and use the strongest
available grouping or overlap check. A tiny smoke may still diagnose decoding
or transcript alignment without supporting a generalization claim; do not
discard useful diagnostics merely because stronger independence is impossible.

## Order, packing, and non-destructive filtering

- **Never pre-shuffle corpora on disk:** keep canonical document/recording
  order and provenance intact on disk, and shuffle only at draw time.
- **Document-boundary-aware packing or length-binned batching:** put `>1`
  sentence or utterance in one training sequence only when preserving in-source
  order and resetting attention/recurrent state at true document or recording
  boundaries. For single-example efficiency without cross-document leakage, use
  length-binned batching rather than unreset concatenation of unrelated items.
- **Non-destructive storage, filtering, and directionality:** keep canonical
  raw/NFC text immutable on disk; store intake, alignment, and QE scores in
  queryable tables/views (e.g., DuckDB) and apply model-specific surface
  transforms on the fly. On parallel or synthetic corpora, preserve original
  human-authored direction (`orig_dir`) and gate reversed/translated directions
  independently rather than assuming symmetric quality.
- **Materialize reusable splits on growing corpora:** a fixed random seed
  changes split membership whenever rows are appended. When a selection or
  early-stopping pool will be reused across corpus updates, materialize the
  group-disjoint stratified split files before the first run and pin their
  hashes.

## Acquire to the decision's scale

For a bounded quality evaluation, retrieve the needed source material and
metadata rather than automatically ingesting the whole corpus. A web article
and its radio recording may be separate aligned-data candidates: retain both
identities and verify transcript correspondence instead of assuming that
co-location implies a verbatim transcript. Keep original references and
provenance when preparing an evaluation view. Follow the source's access
terms. Unless the project says otherwise, a non-commercial license limits what
may be released, not what may be tried in research: record it, and keep models
trained on that data out of commercial releases.

Scoring and selection roles remain governed by
[research evidence](../_RESEARCH/evidence.md); important outputs and row-wise
transform provenance by [RUNS](../RUNS.md). Project-specific split contracts
take precedence over these defaults.
