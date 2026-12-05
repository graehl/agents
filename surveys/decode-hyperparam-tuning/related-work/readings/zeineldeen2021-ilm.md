**Source:** *Investigating Methods to Improve Language Model Integration for Attention-based Encoder-Decoder ASR Models* — [PDF](https://arxiv.org/pdf/2104.05544) · [arXiv](https://arxiv.org/abs/2104.05544)

## 2026-12-05 — 4-neon

**Purpose:** Ground AED external LM + ILM log-linear fusion scale structure (`λ1`, `λ2`) and cross-architecture generality.
**Read:** Sections 1–3.3 (`extract/zeineldeen2021-ilm/html/2104.05544.md:1-200`).

### Claims and evidence
- Formulates AED log-linear fusion as \(P_{\text{AED}}(w \mid x) \cdot P_{\text{LM}}^{\lambda_1}(w) \cdot P_{\text{ILM}}^{-\lambda_2}(w)\) (`2104.05544.md:110-116`).
- Compares zero-attention, global average-context/encoder, and trained Mini-LSTM ILM estimators; average-context and Mini-LSTM outperform zero-attention and plain shallow fusion (`2104.05544.md:28-33, 138-198`).
- Notes that per-utterance encoder average \(\mathbb{E}_x[h]\) leaks \(x\) and is not a true sequence prior (`2104.05544.md:180-190`).

### Implications for decode-hyperparam tuning
- Confirms that across CTC, RNN-T, and AED, the decode scoring model shares the exact same low-dimensional linear form \(s(h; \theta) = s_{\text{base}}(h) + \sum_j \theta_j \phi_j(h)\), making a **program-shared** trace schema and tuner feasible across all ASR and MT decoders in `draft`.
