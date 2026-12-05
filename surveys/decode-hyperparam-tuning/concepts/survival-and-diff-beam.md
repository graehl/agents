# Beam Survival Traces, Oracle-Informed Exploration, and Differentiable Decoding

This concept page distills how search-aware losses and differentiable beam approximations work when neural hypotheses do not recombine into classical lattices.

## `wiseman2016-bso` — Sequence-to-Sequence Learning as Beam-Search Optimization

Full text: [PDF](https://arxiv.org/pdf/1606.02960) · [arXiv](https://arxiv.org/abs/1606.02960) · [reading](../related-work/readings/wiseman2016-bso.md).

- **Mechanism:** At each step \(t\), checks whether the gold prefix \(y_{1:t}\) beats the \(K\)-th beam hypothesis \(\hat{y}_{1:t}^{(K)}\) by a margin; scales any violation by a mistake-specific partial cost \(\Delta(\hat{y}_{1:t}^{(K)})\) (e.g., inverse partial BLEU). At \(t=T\), compares against the top-scoring incorrect full hypothesis (`extract/wiseman2016-bso/html/1606.02960.md:83-96`).
- **Key empirical finding:** Delayed LaSO-style beam reset after a violation worked; **early-update did not work well** even after pretraining (`1606.02960.md:102`, fn. 2), and random initialization failed without cross-entropy pretraining + beam curriculum (`1606.02960.md:217-219`).
- **Takeaway for shared decode-hyperparam tuning:** For linear decode scores \(s(h; \theta) = \theta^\top \phi(h)\), a step-\(t\) pruning boundary is literally a linear halfspace \(\theta^\top (\phi(h^+) - \phi(b_{t,K})) > 0\). Generalizing \(y_{1:t}\) from *exact* gold prefix to *any high partial-fitness prefix* (by cheap prefix edit distance) avoids brittleness to orthographic variants/paraphrases while keeping the exact same halfspace geometry.

## `collobert2019-diff-beam` — A Fully Differentiable Beam Search Decoder

Full text: [PDF](https://arxiv.org/pdf/1902.06022) · [arXiv](https://arxiv.org/abs/1902.06022) · [reading](../related-work/readings/collobert2019-diff-beam.md).

- **Mechanism:** Replaces the final beam \(\max\) with \(\operatorname{logadd}\) to form a differentiable global conditional likelihood over beam alignments, jointly learning pretrained LM weight \(\lambda\) and word insertion score \(\gamma\) alongside the acoustic model (`extract/collobert2019-diff-beam/html/1902.06022.md:103-135, 201-209`).
- **Critical failure mode (§4.1):** Computing the normalization solely over the natural beam \(\mathcal{B}\) **failed to converge** whenever the beam pruned away the target alignments \(\mathcal{T}_\tau\). Fixing it required explicit target-sequence tracking in the beam: \((\mathcal{B} \setminus (\mathcal{B} \cap \mathcal{T}_\tau)) \cup \mathcal{T}_\tau\) (`1902.06022.md:136-151`).
- **Implementation cost (§4.2):** Finite differences were unreliable across deep beam graphs; required a custom scalar C++ autograd to verify a hand-derived backward pass (`1902.06022.md:152-155`).
- **Takeaway for shared decode-hyperparam tuning:** Embedding a live C++/ONNX/LiteRT neural beam decoder directly inside autograd is high-ceremony and fragile. Instead, log a lightweight **beam-trie / eviction trace** (plus optional `is_oracle_protected` hope slot so high-fitness trajectories are tracked without corrupting the natural beam), and run **soft-survival differentiable backprop** over the recorded trace in Python/PyTorch for the 3–8 scalar weights \(\theta\).

## `liu2014-search-aware` — Search-Aware Tuning over Intermediate Beam Bins

Full text: [ACL PDF](https://aclanthology.org/D14-1209.pdf) · [reading](../related-work/readings/liu2014-search-aware.md).

- **Forced-gold survival fails:** Exact forced decoding (`MAXFORCE`, Yu et al. 2013) reached only 12% of dev sentences / 7% of words due to OOVs and unreachable references, lagging search-aware tuning by ~5 BLEU (`extract/liu2014-search-aware/liu2014-search-aware.md:17-31, 325-339`, Table 6).
- **Partial vs. Potential fitness is load-bearing (§3.1–3.2, Table 2):** Naive prorated *partial* BLEU hurt (`SA-PRO^par` −1.0 to −2.7 BLEU) by rewarding prefixes covering easy spans. *Potential* BLEU (prefix + cheap monotonic future completion) gained across every tuner on 5 NIST Ch→En test sets: `SA-MERT^pot` **+1.2**, **`SA-MIRA^pot` +1.8** (+1.3 to +2.6), `SA-PRO^pot` +1.1, raised oracle BLEU by +1.6 (Table 4), and matched beam-16 MERT at **beam 4** (Fig. 5).
- **Runtime (Table 8):** Intermediate bins slowed exact MERT 17× (`3m → 50m`) while margin/gradient tuners (`SA-MIRA`, `SA-PRO`) stayed fast (`2m → 7m`).
- **Replication caveat (Jonathan Graehl, implementation attempt + Liang Huang personal communication, recorded 2026-12-05):** Independent implementation did not reproduce the paper's claimed `+1.8 BLEU` / beam-4-matches-beam-16 gains, and the impression from discussion with Huang was that the grad-student-reported paper results may have been incorrect/overstated. Retain `liu2014-search-aware` as a conceptual example of jointly considering how feature-weight changes interact with beam search and pruning (rather than as a verified performance benchmark).

## `huang2012-violation` — Structured Perceptron with Inexact Search (verified metadata)

Full text: [ACL PDF](https://aclanthology.org/N12-1015.pdf) (citation verified via ACL BibTeX; full text not extracted in this pass).

- **Role in the map:** Formalized violation-fixing updates (early-update vs. max-violation) proving convergence guarantees for linear weights under inexact beam search when updates occur at the step of maximum score violation rather than only at search end.
