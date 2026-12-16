---
slug: review-2026-12-16-prose-advisories
noticed: 2026-12-16
where: surveys/llm-intelligence/survey.md:435; topics/markdown-math.md:46; skills/compliance
---

**Gap:** advisory prose findings from the harsh review of
`4e7011a972e9..2a1eabba`, each unverified against sources:

- `survey.md:435` states the UK AISI result (secondary-cited, unread `[R]`)
  as fact and lets it bound the E4 grade; survey policy says an unread source
  does not drive a grade. Tag the clause `[R]` or read the source.
- `topics/markdown-math.md:46` says "Both implement this contract" and then
  lists a known divergence (YA reads `\[` in running text). Reword.
- `skills/compliance` legal thresholds, dates, and fees were not
  fact-checked; the future-dated "$28.488M in 2027" CCPA figure needs a source.

**Fix sketch:** one pass per bullet by whoever next touches the file.

Contributing-model: opus-5.5
