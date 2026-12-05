**Source:** *Correcting Length Bias in Neural Machine Translation* — [PDF](https://arxiv.org/pdf/1808.10006) · [arXiv](https://arxiv.org/abs/1808.10006)

## 2026-12-05 — 4-neon

**Purpose:** Ground length-bias mechanism and simple 1D length-reward tuning vs multi-parameter fusion search.
**Read:** Sections 1–4.1 (`extract/murray2018-length-bias/html/1808.10006.md:1-250`).

### Claims and evidence
- Links NMT's brevity bias and the beam-width degradation problem ("beam curse") to label bias of locally normalized decoders (`1808.10006.md:19-68`).
- Compares length normalization, GNMT length penalty, and additive per-word reward \(s'(e) = s(e) + \gamma m\), showing the additive word reward works at least as well and decomposes cleanly on partial prefixes during beam search (`1808.10006.md:75-118`).
- Derives the exact 1D globally-normalized NLL gradient for \(\gamma\), \(\partial L/\partial\gamma = -|e^*| + \mathbb{E}[|e|]\), yielding a trivial batch perceptron update \(\gamma \leftarrow \gamma + \eta(|e^*| - |\hat{e}|)\) (`1808.10006.md:135-157`). Batch GD was much more stable than SGD (`1808.10006.md:173`).
- Optimal \(\gamma\) depends strongly on task, language pair, and beam size (e.g., Ru→En \(\gamma = 0.716\) at beam 10 vs \(0.640\) at beam 75; `1808.10006.md:163, 247-250`).

### Implications for decode-hyperparam tuning
- Confirms graehl's practical observation: a single length-bonus parameter is nearly monotone in output length and can be solved cheaply via 1D bracketed binary/secant search or batch perceptron matching `|hyp| ≈ |ref|` (or `INS ≈ DEL`), and can even be **profiled out** as a cheap inner projection inside higher-D fusion tuning!
- Confirms length reward must be retuned whenever beam width or LM scale changes.
