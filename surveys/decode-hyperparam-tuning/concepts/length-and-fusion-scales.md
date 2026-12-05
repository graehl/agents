# Length Bias, Beam Geometry, and Coupled ASR/MT Fusion Scales

This concept page distills why length rewards, beam width/budgets, and external/internal LM weights interact — and when simple 1D calibration suffices versus coupled multi-D search.

## `murray2018-length-bias` — Correcting Length Bias in Neural Machine Translation

Full text: [PDF](https://arxiv.org/pdf/1808.10006) · [arXiv](https://arxiv.org/abs/1808.10006) · [reading](../related-work/readings/murray2018-length-bias.md).

- **Mechanism:** Traces both NMT brevity bias and beam-width degradation to local-normalization label bias (`extract/murray2018-length-bias/html/1808.10006.md:19-68`).
- **Word reward vs length normalization:** An additive per-word reward \(s'(e) = s(e) + \gamma m\) performs at least as well as length division or GNMT length penalty, and decomposes cleanly on partial hypotheses during search (`1808.10006.md:75-118`).
- **Trivial 1D tuning:** Under global NLL, \(\partial L/\partial \gamma = -|e^*| + \mathbb{E}[|e|] \approx -|e^*| + |\hat{e}|\), giving a batch perceptron rule \(\gamma \leftarrow \gamma + \eta(|e^*| - |\hat{e}|)\); batch GD was much more stable than SGD (`1808.10006.md:135-157, 173`).
- **Coupling caveat:** Optimal \(\gamma\) shifts with task, language pair, and beam width (e.g., Ru→En \(\gamma = 0.716\) at beam 10 vs \(0.640\) at beam 75; `1808.10006.md:163, 247-250`).

## `stahlberg2019-search-errors` — On NMT Search Errors and Model Errors

Full text: [PDF](https://arxiv.org/pdf/1908.10090) · [arXiv](https://arxiv.org/abs/1908.10090) · [reading](../related-work/readings/stahlberg2019-search-errors.md).

- **Evidence:** Exact DFS on WMT15 En→De Transformer-Base assigns the global maximum probability to the **empty string** for 51.8% of sentences (25.8% even for Transformer-Big), dropping BLEU from 30.3 (beam-10) to 2.1 (`extract/stahlberg2019-search-errors/html/1908.10090.md:129-145, 179-197`).
- **Takeaway:** When a smaller beam beats a larger beam, treat it as a calibration/search-criterion bug (typically premature `</s>` competing in the same budget as active hypotheses, or uncalibrated length reward), not a reason to skip length/budget hygiene.

## `meister2020-beam-search` — If Beam Search is the Answer, What Was the Question?

Full text: [PDF](https://arxiv.org/pdf/2010.02650) · [arXiv](https://arxiv.org/abs/2010.02650) · [reading](../related-work/readings/meister2020-beam-search.md).

- **Mechanism:** Proves greedy/beam search implicitly solves a regularized MAP objective penalizing local surprisal spikes (Uniform Information Density; `extract/meister2020-beam-search/html/2010.02650.md:49-53, 140-176`).
- **Takeaway:** Beam width \(K\) and active/finished hypothesis budgets are part of the effective decoding objective; every tuning receipt must pin them explicitly.

## `zeineldeen2021-ilm` & `zhou2022-ilm-rnnt` — Coupled External-LM and ILM Scales in ASR

Full texts:
- Zeineldeen et al. 2021 (AED): [PDF](https://arxiv.org/pdf/2104.05544) · [arXiv](https://arxiv.org/abs/2104.05544) · [reading](../related-work/readings/zeineldeen2021-ilm.md)
- Zhou et al. 2022 (RNN-T): [PDF](https://arxiv.org/pdf/2110.06841) · [arXiv](https://arxiv.org/abs/2110.06841) · [reading](../related-work/readings/zhou2022-ilm-rnnt.md)

- **Mechanism:** Both AED and RNN-T share the linear log-score form \(s_{\text{base}} + \lambda_1 \log P_{\text{LM}} - \lambda_2 \log P_{\text{ILM}}\) (`2104.05544.md:110-116`, `2110.06841.md:45-46`).
- **Ridge coupling:** Zhou et al. show ILM subtraction has two effects: prior rebalancing (R1) and **boosting non-blank labels over blank** (R2), which reduces deletions and directly couples \(\lambda_2\) with \(\lambda_1\) and `length_bonus` (`2110.06841.md:75-85`). Raising \(\lambda_1\) pushes deletions up; raising \(\lambda_2\) or length bonus pushes insertions up, creating a **diagonal valley** where 1D coordinate sweeps stall unless length/blank balance is coupled or projected out.
- **Cross-domain gains:** On LibriSpeech → TED-LIUM v2 OOD, ILM correction improves WER from 16.4 (SF) to 14.0–14.4 (`2110.06841.md:147-194`), with scales tuned via dev grid search (`2110.06841.md:112`).
