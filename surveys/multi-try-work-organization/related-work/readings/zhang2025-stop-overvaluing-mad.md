**Source:** *Stop Overvaluing Multi-Agent Debate -- We Must Rethink Evaluation and Embrace Model Heterogeneity* — [PDF](https://arxiv.org/pdf/2502.08788) · [arXiv](https://arxiv.org/abs/2502.08788)

- 2026-12-27 (Contributing-model: 4-neon): Abstract-depth read from `extract/zhang2025-stop-overvaluing-mad/html/2502.08788.md` (arXiv HTML contains only title, authors, abstract, and bibliography; full PDF not yet parsed).

---

## Layer 0 — Triage Card

- **Provenance:** Hangfan Zhang, Zhiyao Cui, Jianhao Chen, Xinrun Wang, Qiaosheng Zhang, Zhen Wang, Dinghao Wu, Shuyue Hu — arXiv:2502.08788 (Feb 2025).
- **Delta over baseline:** Systematically evaluates **5 representative Multi-Agent Debate (MAD) methods** across **9 benchmarks** and **4 foundation models**, finding that homogeneous MAD **frequently fails to beat simple single-agent baselines (Chain-of-Thought and Self-Consistency)** despite consuming substantially more inference compute. Identifies **model heterogeneity** (debating across *different* model families rather than clones) as the consistent remedy.
- **Evidence ceiling & failure boundary:** Abstract-depth only in this survey pass (per-benchmark numbers and exact compute multipliers not yet extracted from the PDF); paired with full-text reads of `wynn2025-talk-isnt-cheap` and `cemri2025-mast` for mechanistic failure modes.
- **Adopt-when trigger:** Cite as a disconfirming baseline whenever proposing homogeneous multi-agent debate; require matched-compute Self-Consistency / Best-of-\(N\) controls and test heterogeneous model ensembles before crediting debate protocols.
