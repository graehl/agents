---
slug: review-2026-12-07-triage
noticed: 2026-12-07
where: scripts/gcp-credit, surveys/long-form-asr-chunking, surveys/decode-hyperparam-tuning, topics/ml-model-development.md
---

The periodic review through `ab83af78` found open issues in earlier commits.

- `scripts/gcp-credit` can apply an anchor from one billing account to
  another and accepts nonfinite amounts for the ledger or hourly rate.
  Cover account mismatch, two corrections at the same effective second,
  negative hourly rates and a rental whose end lies beyond the query time.
- In `surveys/long-form-asr-chunking/`, correct the SHAS reading and concept
  to distinguish the split criterion from edge trimming. Attribute Flynn's
  measured result to buffering output probabilities. Hidden-state stitching
  still needs its own comparison.
- In `surveys/decode-hyperparam-tuning/`, retain the English-to-Czech
  significance cluster when reporting MIRA's point estimate in WMT16.
  Scope the Bates lower-MSE result to ordinary least squares under the
  homoskedastic linear model.
- Reconcile `topics/ml-model-development.md` with the tokenizer intake
  rule allowing NFC-only pruning with a matching normalizer. Check output
  normalization at token boundaries when the contract requires NFC text.

Contributing-model: 6.2-Astra
