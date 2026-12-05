**Source:** *On Language Model Integration for RNN Transducer based Speech Recognition* — [PDF](https://arxiv.org/pdf/2110.06841) · [arXiv](https://arxiv.org/abs/2110.06841)

## 2026-12-05 — 4-neon

**Purpose:** Ground ASR LM fusion + ILM scale interactions, cross-domain transfer, and why ILM/prior weight couples directly to length/deletion bias.
**Read:** Sections 1–4.1 (`extract/zhou2022-ilm-rnnt/html/2110.06841.md:1-200`).

### Claims and evidence
- Formalizes log-linear ASR fusion with external LM scale \(\lambda_1\) and ILM subtraction scale \(\lambda_2\): \(P_{\text{LM}}^{\lambda_1} \cdot P_{\text{RNNT}} / P_{\text{ILM}}^{\lambda_2}\) (`2110.06841.md:45-46`).
- Explains **two coupled mechanisms** of ILM subtraction (`2110.06841.md:75-85`): (R1) prior rebalancing toward the external LM; (R2) **boosting non-blank labels against blank**, which directly reduces deletion errors and partially substitutes for heuristic length rewards — yet excessive \(\lambda_2\) triggers insertion/substitution spikes.
- On LibriSpeech (in-domain) and TED-LIUM v2 (out-of-domain), ILM correction reduces test-other WER from 5.5 (SF) to 4.6–4.8 and OOD TLv2 test from 16.4 (SF) to 14.0–14.4 (`2110.06841.md:147-194`), with all scales tuned by dev grid search (`2110.06841.md:112`).

### Implications for decode-hyperparam tuning
- Explains why `lm_weight`, `prior_weight`/`ilm_weight`, and `length_bonus` are **strongly coupled along a ridge** (raising \(\lambda_1\) increases deletions; raising \(\lambda_2\) or \(\beta\) counteracts deletions) — which is why 1D coordinate sweeps stall along diagonal ridges while 2D–3D coupled search or length-projected search finds the basin much faster!
- Also echoes `zeineldeen2021-ilm` (`extract/zeineldeen2021-ilm/html/2104.05544.md:104-198`): AED models exhibit the same \(\lambda_1 / \lambda_2\) coupling.
