# Machine Translation Survey Glossary

> Survey-scoped vocabulary for `~/agents/surveys/machine-translation/`.

| Term | Meaning |
|---|---|
| `active parameters (A3B)` | Parameters activated per generated token in a sparse Mixture-of-Experts (MoE) decoder (e.g., `Hy-MT3-30B-A3B` activates ~3B of ~30B parameters per token, yielding <1 TFLOP/sample in non-thinking mode). |
| `Chimera Teacher` | Multi-reference distillation teacher (`Hy-MT2`, built on `Hy3-Preview`) that conditions on multiple candidate translations plus the dataset label \(\mathcal{R}(x)\) to score on-policy student rollouts without training a separate giant MT-only teacher (`zheng2026-hymt2`). |
| `Cross-family OPD` | Final stage of FCPT: reverse-KL on-policy distillation consolidating multiple language-family RL experts (plus an instruction teacher) back into a single unified student initialized from MT mid-training (`zheng2026-hymt2`). |
| `FCPT (Family-Centric Post-training)` | Three-stage multilingual MT post-training (`RG-OPD` → family-specific MQM `GRPO` → unified `Cross-family OPD`) that isolates language families during RL to curb cross-family interference before distilling back into one model (`zheng2026-hymt2`). |
| `fast-thinking / non-thinking MT` | Direct translation generation without long chain-of-thought reasoning traces (`Hy-MT2`/`Hy-MT3` default); trades away test-time token multiplication for 10×+ lower latency while aiming to match thinking-mode flagships. |
| `IFMTBench` | 7,344-item translation instruction-following benchmark (`Simple` single-constraint and `Complex` multi-constraint) covering code tags, inline code, layout, style, glossary, context, and structured data (`zheng2026-hymt2`, `zheng2026-hymt3`). |
| `MASS objective` | Masked Sequence-to-Sequence denoising objective mixed 50/50 with supervised parallel MT in `MADLAD-400` pretraining to build multilingual encoder–decoder capacity across 400+ languages (`kudugunta2023-madlad400`). |
| `multiway n-gram matching` | Creating non-English-centric parallel pairs (`xx↔yy`) by matching identical English sides (`n=8`) across English-centric bitext corpora (expanded MADLAD-400 from 4.1B / 4,124 LPs to 11.9B / 20,742 LPs). |
| `on-policy distillation (strong-to-weak)` | Distilling a strong teacher into a compact student (e.g., 1.8B) on the student's own sampled trajectories rather than static off-policy teacher text (`zheng2025-hymt15`, `zheng2026-hymt2`). |
| `RG-OPD (Reference-Guided OPD)` | First stage of FCPT: forward-KL on-policy distillation on each language-family branch using a multi-reference `Chimera Teacher` (`zheng2026-hymt2`). |
| `Sherry (1.25-bit)` | Fine-grained 3:4 sparse ternary quantization (`{-1, 0, +1}`, 1 zero + 3 signs per 4 weights packed in 5 bits) paired with confidence-weighted FKL+RKL QAT (`zheng2026-hymt2`; `440 MB` for 1.8B, `1.5×` speedup vs. 4-bit on Apple A15). |
| `TransRubric` | Open-source rubric-based LLM-as-a-judge MT evaluation suite (0–100 scale, MQM-style error typing across completeness, accuracy, terminology, instruction following) released with `Hy-MT3` (`zheng2026-hymt3`). |
| `UniMax sampling` | Character/token-budget-aware multilingual language sampling that caps maximum epochs (`N=10` in MADLAD-400) for low-resource languages to limit memorization/overfitting while allocating remaining budget uniformly. |
| `WildMTBench` | 5,000-sample reference-free in-the-wild MT benchmark spanning 10 domains (politics, finance, tech, medical, legal, education, culture & ent., sports, life & social, others) scored by `TransRubric` (`zheng2026-hymt3`). |
