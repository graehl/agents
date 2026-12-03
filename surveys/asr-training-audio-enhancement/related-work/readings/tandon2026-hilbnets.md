**Source:** *Consistent Geometric Deep Learning via Hilbert Bundles and Cellular Sheaves* — [PDF](https://arxiv.org/pdf/2605.06395) · [arXiv](https://arxiv.org/abs/2605.06395)

2026-12-03, GPT-6.2 Astra. Read the architecture, convergence conditions,
experimental results and traffic ablations for possible transfer to speech
and translation. [Announcement](https://x.com/SakanaAILabs/status/2128119493897412664) · [authors’ exposition](https://pub.sakana.ai/hilbnets/) · [local full text](../extract/tandon2026-hilbnets/html/2605.06395.md)

In the traffic model, the road graph supplies the neighbors. Each edge
transforms a neighboring sensor’s history into the receiving sensor’s
coordinates before the graph filter combines signals. Both learned
orthogonal variants beat identity transport at all three horizons on both
datasets. At one hour on METR-LA the more flexible variant reached 3.938
mph MAE against 4.059 for the circulant variant (appendix F.2.4,
extract lines 1702–1718). The convergence argument concerns finer samples
of the same underlying bundle and assumes smoothness and a sampling law
(section 7, extract line 636).

For ASR, a microphone pair supplies an edge and the propagation delay
supplies a physically constrained phase map. Moving speakers would need
direction-dependent steering. For text MT, consider two subword
segmentations of the same source. Project each encoder’s lexical alignment
mass onto shared source character spans, then measure agreement there.
Span overlap already supplies the map, so a learned transport would have
to improve over that fixed projection. Across languages, reordering,
omission and fertility make an invertible position map a poor model.
Agreement on bilingual links already has a direct precedent in
[Liang et al.](https://aclanthology.org/N06-1014/). The HilbNets paper
reports neither WER nor translation results.
