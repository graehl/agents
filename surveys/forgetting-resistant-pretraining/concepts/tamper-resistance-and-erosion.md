# tamper-resistance-and-erosion: publisher-only look-ahead and why it erodes

## Sources (read)

- **Zloczower, Lenga, Gressel, & Mirsky**, *A Few Steps Further: Why Defenses Against Malicious Finetuning Erode Under Continued Training*, 2026 — [HTML](https://arxiv.org/html/2605.14605) · [PDF](https://arxiv.org/pdf/2605.14605) · [extract](../related-work/extract/zloczower2026-few-steps-further/html/2605.14605.md).
  - Read: §§1–4 (lines 1–214).
  - **Taxonomy of 15 defenses → 4 loss templates:** T1 robust-alignment basin (Vaccine, T-Vaccine, VAA, SAM-unlearning, LoX), T2 information purging (RepNoise), T3 look-ahead simulated attack (TAR, Booster, MLAC, CTRAP), T4 coupling trap / self-destruction (SEAM, SDD) (`2605.14605.md:49-207`).
  - **Core falsification:** Tested 6 representative defenses across 4 models (Llama-2-7B, Llama-3.1-8B, Qwen3-8B, Zephyr-7B-β) × 3 LRs × 3 epochs (3,375 steps). In **all 72 defended trajectories**, resistance eroded (mean StrongREJECT increase +0.372; on Llama-3.1-8B at highest LR, all 6 defenses finished within 0.013 of undefended) (`2605.14605.md:9,21`).
  - **Root cause:** Every publisher-only defense encodes a finite horizon/radius; once post-release training moves past it, nothing enforces the constraint.

- **Tamirisa et al.**, *Tamper-Resistant Safeguards for Open-Weight LLMs (TAR)*, ICLR 2025 — [HTML](https://arxiv.org/html/2408.00761) · [PDF](https://arxiv.org/pdf/2408.00761) · [extract](../related-work/extract/tamirisa2025-tar/html/2408.00761.md).
  - Read: §§1–4.2 (lines 1–220).
  - First-order MAML / straight-through meta-learning over $K$ simulated SFT steps plus a RepE residual-stream L2 retain loss (`2408.00761.md:84-182`). Strong against fixed 500-step adversaries, but expensive and brittle to trainer/schedule changes.

- **Huang et al.**, *Booster: Tackling Harmful Fine-tuning for Large Language Models via Attenuating Harmful Perturbation*, ICLR 2025 — [HTML](https://arxiv.org/html/2409.01586) · [PDF](https://arxiv.org/pdf/2409.01586) · [extract](../related-work/extract/huang2025-booster/html/2409.01586.md).
  - Read: §§1–5.2 (lines 1–220).
  - Adds a 1-step normalized look-ahead regularizer $\lambda(h(w) - h(w - \alpha \nabla h / \|\nabla h\|))$ (3 forward/backward passes per step, `2409.01586.md:90-143`). Inverts poorly for benign retention: Booster aims to *slow down* learning on $h$, whereas our customer *wants* fast learning on their domain without forgetting pretraining.

- **Glarou & Jaggi**, *DETER: Suppression During Pretraining for Tamper Resistance*, 2026 — [HTML](https://arxiv.org/html/2611.15479) · [PDF](https://arxiv.org/pdf/2611.15479) · [extract](../related-work/extract/glarou2026-deter/html/2611.15479.md).
  - Read: §§1–3.3 (lines 1–220).
  - Interleaves suppression updates (with **separate optimizer states**) *during pretraining* on 113M–1B models; requires **>20×** more PubMed FT tokens to recover at 1B than filtering alone (`2611.15479.md:9,51-68`). Key transferable lesson: **shaping representations during pretraining (with decoupled optimizer states) is far more durable than post-hoc alignment patches.**

- **Nguyen, Le, Phung, & Harandi**, *Model Immunization Beyond Condition Numbers: The Importance of Plateau Regions (BECON)*, 2026 — [HTML](https://arxiv.org/html/2611.20472) · [PDF](https://arxiv.org/pdf/2611.20472) · [extract](../related-work/extract/nguyen2026-plateau-immunization/html/2611.20472.md).
  - Read: §§1–4 (lines 1–220).
  - Shows convergence speed depends jointly on Hessian condition number $\kappa$ and local gradient norm $\|\nabla\mathcal{L}\|$ (`2611.20472.md:99-136`). For benign retention, we want the *inverse* geometry on the predicted SFT task: well-conditioned, non-conflicting descent directions along unused capacity, paired with a flat (low-curvature) basin for pretraining loss.

## Synthesis for benign capability retention

The tamper-resistance literature teaches a sharp negative and a sharp positive:
- **Negative:** Do not expect pure publisher-side look-ahead meta-objectives (TAR/Booster/FOMAML) to hold up under arbitrary unconstrained recipient SFT — they cost ~3× compute, hurt release accuracy, and erode over longer runs (`zloczower2026-few-steps-further`, `draft:albanian-pilot-v1`).
- **Positive:** Interventions during **pretraining** (DETER, SAM) reshape global representation geometry far more durably than post-hoc fine-tuning patches, and when paired with **recipient-side geometric constraints** (shipped subspace/frequency priors), the asymmetry that breaks tamper-resistance disappears because the recipient *cooperates*!
