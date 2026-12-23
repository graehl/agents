# rls-razor-and-replay: KL-minimal post-training and demand-driven replay

## Sources (read)

- **Shenfeld, Pari, & Agrawal**, *RL's Razor: Why Online Reinforcement Learning Forgets Less*, NeurIPS 2025 — [HTML](https://arxiv.org/html/2509.04259) · [PDF](https://arxiv.org/pdf/2509.04259) · [extract](../related-work/extract/shenfeld2025-rls-razor/html/2509.04259.md).
  - Read: §§1–7 (lines 1–300).
  - **Empirical forgetting law:** Across LLMs (Qwen2.5-3B-Instruct on Math, Science Q&A, Tool Use), OpenVLA-7B robotics, and ParityMNIST, forgetting is predicted by forward KL on the *new* task, $\mathbb{E}_{x\sim\tau}[D_{\text{KL}}(\pi_0 \parallel \pi)]$ ($R^2 = 0.96$ ParityMNIST, $R^2 = 0.71$ LLM), beating L1 weight change ($0.34$), Fisher-weighted L2 ($0.58$), spectral norm ($0.58$), and activation L2 ($0.55$) (`2509.04259.md:140,261-288`).
  - **Why RL beats SFT:** On-policy sampling (both GRPO and negative-free 1–0 Reinforce) implicitly converges to the KL-minimal optimal policy (Theorem 5.2, `2509.04259.md:237-249`), whereas offline SFT and SimPO pull toward arbitrary external target distributions. An "oracle KL-minimal SFT" distribution beats RL itself (`2509.04259.md:142-144`).
  - **Refutes bf16-sparsity claim:** Apparent sparsity of RL updates disappears in float32 with identical retention (`2509.04259.md:265`).

- **Thede et al.**, *Replay on Demand: An Emergent Curriculum for Balancing Adaptation and Forgetting in Continued Pretraining*, 2026 — [HTML](https://arxiv.org/html/2609.40089) · [PDF](https://arxiv.org/pdf/2609.40089) · [extract](../related-work/extract/thede2026-replay-on-demand/html/2609.40089.md).
  - Read: §§1–4.2 (lines 1–200).
  - **Core mechanism:** Jointly rank adaptation candidates by remaining reducible loss ($\ell_{\theta_t} - \ell_{\theta_{\text{ref}}^A}$) and replay candidates by observed forgetting ($\ell_{\theta_t} - \ell_{\theta_0}$); pick global Top-$k$ (`2609.40089.md:88-118`).
  - **Key results:** On Nemotron-12B/30B and Qwen3.5-4B/9B/35B (Legal & German CPT), cuts forgetting by **43–60%** at matched adaptation without pre-specifying a replay ratio, and still works with **proxy replay** when original pretraining data is unavailable (`2609.40089.md:146-154`).

- **Lai et al.**, *Reinforcement Fine-Tuning Naturally Mitigates Forgetting in Continual Post-Training*, ICML 2026 — [HTML](https://arxiv.org/html/2507.05386) · [PDF](https://arxiv.org/pdf/2507.05386) · [extract](../related-work/extract/lai2026-rft-forgetting/html/2507.05386.md).
  - Independent empirical confirmation that RFT forgets less than SFT in continual post-training (its negative-example explanation is contested by `shenfeld2025-rls-razor` §5.1).

## wu2026-catalyzed

[Full text](https://arxiv.org/html/2612.34081) ·
[Recipe, scores and controls](../related-work/readings/wu2026-catalyzed.md)
· `single-source`

Replay changes the examples contributing to the task gradient. Here public
text changes **where the gradient is evaluated**. Ordinary SFT with merging,
base grafting and catalyzed finetuning differ only in which checkpoint
learns the delta. In Fig. 5 the authors even reuse the same trained
checkpoints. Keeping the public-text displacement as well as the task
delta gives a worse frontier on all four tasks at the chosen donor rates.

The practical reason to keep multiple donors is Fig. 6. On the same Qwen3
4B checkpoint a tiny FineWeb-Edu step size works best for proofs, while
installing a welfare preference favors much larger steps. A publisher
could distribute a reusable donor alongside the original weights, but
selecting one by minimum sharpness would favor the wrong end for proofs.
Validate on the target task and independent retention probes before reuse.

## Design implications for publisher-side preparation

1. **Do not anneal the predicted SFT domain share to 0 before shipping:** By RL's Razor, if the base checkpoint $\pi_0$ already places non-trivial probability mass on the expected SFT domain's vocabulary/acoustics/formatting, the recipient can solve the downstream task with a much smaller $D_{\text{KL}}(\pi_0 \parallel \pi)$ — causing far less forgetting! Keeping a **small, calibrated support floor** (not 0%) on the predicted SFT distribution during late pretraining directly shrinks the downstream KL jump.
2. **Self-labelled public replay + RoD:** When the publisher cannot redistribute its proprietary training mix, shipping a small **public/synthetic unlabeled replay pool** (or pointing the recipient's fine-tuner to 1 hour of clean public audio/text that $\theta_0$ already handles well, as proven in `draft:albanian-pilot-v1`) and weighting it by RoD forgetting score ($\ell_{\theta_t} - \ell_{\theta_0}$) is a strong, data-rights-clean baseline that any weight-only method must beat.
