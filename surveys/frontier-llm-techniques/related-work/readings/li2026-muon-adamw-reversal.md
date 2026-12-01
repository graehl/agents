**Source:** *Pretraining Data Scale Reverses the Muon-AdamW Fine-Tuning Gap* — [PDF](https://arxiv.org/pdf/2611.03633) · [arXiv](https://arxiv.org/abs/2611.03633)

## 2026-12-01

- **Reader:** 4-neon (`Contributing-model: 4-neon`)
- **Purpose:** Grounded disconfirming evidence on Muon vs. AdamW scaling — whether Muon's pretraining loss speedup persists through downstream fine-tuning and forgetting.
- **Coverage read:** Abstract, §§1–6 (full main body, `extract/li2026-muon-adamw-reversal/li2026-muon-adamw-reversal.md:1-255`).

### Claims and verified numbers

- **Pretraining data scale reverses the Muon–AdamW fine-tuning gap** (`extract/li2026-muon-adamw-reversal/li2026-muon-adamw-reversal.md:19,78`): Across nearly 600 pretraining runs and 29,000 fine-tuning runs on OLMo-style 30M–600M models pretrained on 150M–154B DCLM tokens under a WSD schedule (`:21,59`), Muon consistently reaches lower pretraining loss than AdamW (`:21,27`), yet on the learning–forgetting Pareto frontier (held-out fine-tuning loss \(\mathcal{L}_{\mathrm{FT}}\) vs. held-out DCLM pretraining loss \(\mathcal{L}_{\mathrm{PT}}\), `:37-41`) evaluated on GSM8K, StackMathQA, Alpaca, and MusicPile (`:61`), Muon dominates at small pretraining budgets (e.g., 2.4B tokens on OLMo-60M / StackMathQA, `:27,78`) and **AdamW overtakes Muon beyond a crossover token–parameter ratio (TPR)** (`:78`). The reversal holds in both the *lowest-pretraining-loss* setting and the *best-frontier* setting (`:21,65-72,78`).
- **Crossover TPR shrinks as model size grows** (`extract/li2026-muon-adamw-reversal/li2026-muon-adamw-reversal.md:49,82`): On StackMathQA, the crossover TPR drops from **320 TPR at 30M parameters** to **10 TPR at 600M parameters** (`:82`). Two drivers combine at fixed TPR (`:84`): (1) Muon's pretraining-loss advantage shrinks with model size, and (2) Muon's forgetting degradation \(\mathcal{L}_{\mathrm{PT}}(\theta_{\mathrm{FT}}) - \mathcal{L}_{\mathrm{PT}}(\theta_{\mathrm{PT}})\) grows relative to AdamW.
- **Mechanism — Margin-to-Spread Ratio (MSR)** (`extract/li2026-muon-adamw-reversal/li2026-muon-adamw-reversal.md:29,113-126`): Defines \(\rho := \bar{h}/\bar{\kappa}\), the mean correct-vs-incorrect logit margin normalized by the standard deviation of incorrect logits, which bounds retention under isotropic logit perturbations (`:126`). In a Gaussian linear associative memory with \(N = \gamma d\) facts (`:100-107`), Theorem 4.2 proves that after one step from zero, \(\mathcal{R} := \rho^{\mathrm{GD}} / \rho^{\mathrm{Muon}} = \frac{3\pi}{8}(1 - \frac{9}{10\gamma}) + O(\gamma^{-3/2}) + o_p(1)\) (`:134-142,192`), approaching \(3\pi/8 \approx 1.18 > 1\) as \(\gamma\) grows. Both \(10^4\)-step linear-memory simulations (`:202-206`) and real 30M–100M LMs (`:214-218`) show \(\rho^{\mathrm{AdamW}}/\rho^{\mathrm{Muon}}\) crossing 1 as TPR increases.

### Implications for frontier LLM design

- Pretraining validation loss is a systematically biased proxy for downstream post-training adaptability when comparing optimizers (and potentially architectures). At frontier scales (>1B parameters, high TPR), the shrinking crossover TPR (already 10 TPR at 600M on StackMathQA) warns that pure Muon pretraining may incur a hidden fine-tuning/forgetting tax unless mitigated (e.g., optimizer switching, regularization, or post-training-aware selection).

### What the paper does not show

- **Scale ceiling:** Experiments stop at 600M dense OLMo models (`:21,59`); no multi-billion, MoE, or MuonClip (`kimi2025-k2`) checkpoints are tested, nor is RL post-training (GRPO/PPO) evaluated alongside SFT.
- **Weight decay / hybrid schedule sensitivity:** Uses WSD with standard Muon/AdamW sweeps; does not test whether switching from Muon to AdamW during the decay phase recovers AdamW's MSR while keeping Muon's early speedup.
- **Theory–practice gap:** Theorem 4.2 compares exact polar Muon vs. full-batch GD (not AdamW) after one step on isotropic Gaussian data (`:109,132,198`).

### Leads worth fetching

- Wen et al. (2026a, 2026b) — controlled Muon vs. AdamW / matrix-based optimizer scaling at large data-to-model ratios (`:231`).
- Watts et al. (2026) — sharpness-aware pretraining for fine-tuning forgetting (`:235`).
- Springer et al. (2025) — catastrophic forgetting / weight-perturbation sensitivity from extended pretraining (`:225,235`).
