---
slug: frontier-llm-survey-unsourced-claims
noticed: 2026-12-04
where: surveys/frontier-llm-techniques/frontier.md, surveys/frontier-llm-techniques/concepts/gated-attention.md
---

**Gap:** Two passages on the gated-attention pages state things the survey
holds no source for. Two harsh reviews flagged them
(2026-12-04, ranges ending b762cde0 and c040751b); the wording around them
was softened in 4147b767, and the decision below is graehl's.

- **A local experiment with no run record.** `frontier.md:54` and
  `concepts/gated-attention.md:62` report that post-hoc CPT grafting of the
  gate onto converged `MADLAD-400` and `Gemma 4 E2B-IT` "failed to dislodge
  pretrained sinks". No run directory, ledger row or session is cited, so a
  reader cannot tell what was run or how failure was judged.
- **Architecture comparisons with no fetched source.**
  `concepts/gated-attention.md:59-61` describes `Qwen3.5`
  (`Qwen3_5Attention`, doubled `q_proj`), `Gemma 4` (`v_norm`), `Zipformer`
  (`NonlinAttention`) and Conformer-family gating. None of these has a
  manifest entry or extract in the survey, and the page's status is
  `single-source`.

**Decision needed:** for the local result, cite the run record or remove the
sentence; for the comparisons, fetch the papers or model code they rest on
and cite them, or remove the list.

Contributing-model: fable-5.2
