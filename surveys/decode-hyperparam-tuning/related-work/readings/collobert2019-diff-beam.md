**Source:** *A Fully Differentiable Beam Search Decoder* — [PDF](https://arxiv.org/pdf/1902.06022) · [arXiv](https://arxiv.org/abs/1902.06022)

## 2026-12-05 — 4-neon

**Purpose:** Evaluate embedding beam search (with LM weight and word insertion bonus) directly inside a backprop-capable structure.
**Read:** Sections 1–6 (`extract/collobert2019-diff-beam/html/1902.06022.md:1-250`).

### Claims and evidence
- Replaces final \(\max\) over beam \(\mathcal{B}\) with \(\operatorname{logadd}\) to form a differentiable sequence-level conditional likelihood approximating global normalization (`1902.06022.md:103-135`), jointly learning pretrained LM weight \(\lambda\) and word insertion bonus \(\gamma\) alongside the acoustic model (`1902.06022.md:201-209`).
- **Critical convergence failure (§4.1, `1902.06022.md:136-151`):** approximating the denominator solely over \(\mathcal{B}\) fails to converge when the beam drops target alignments \(\mathcal{T}_\tau\). Successful optimization required explicit target-alignment tracking inside the beam: \((\mathcal{B} \setminus (\mathcal{B} \cap \mathcal{T}_\tau)) \cup \mathcal{T}_\tau\).
- **Implementation warning (§4.2, `1902.06022.md:152-155`):** finite differences are unreliable on deep beam graphs; required a custom scalar C++ autograd to verify a hand-derived backward pass (~10× faster).

### Implications for decode-hyperparam tuning
- Confirms that differentiating directly through a live C++/ONNX beam decoder is high-ceremony and fragile unless the target/high-fitness trajectory is explicitly tracked.
- Motivates our decoupled architecture: keep the production decoder non-differentiable and emit a simple **beam-trie / survival trace** (N-best + high-fitness evictions + optional hope slot), then run **differentiable soft-survival Boltzmann risk backprop** over the recorded trace in Python/PyTorch for the 3–8 scalar decoding weights \(\theta\)!

### Limits / leads
- Tested on WSJ ConvNet+ASG with a word-level lexicon trie (recombining states); modern neural character/subword LMs do not recombine states.
