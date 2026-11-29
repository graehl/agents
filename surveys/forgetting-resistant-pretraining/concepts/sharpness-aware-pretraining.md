# sharpness-aware-pretraining: pretraining geometry, LR, and annealing schedules

## Sources (read)

- **Watts, Li, Goyal, Springer, & Raghunathan**, *Sharpness-Aware Pretraining Mitigates Catastrophic Forgetting*, 2026 — [HTML](https://arxiv.org/html/2605.02105) · [PDF](https://arxiv.org/pdf/2605.02105) · [extract](../related-work/extract/watts2026-sharpness-aware-pretraining/html/2605.02105.md).
  - Read: §§1–3.5 (lines 1–267).
  - **Core mechanism:** Forgetting after a small downstream update $\Delta_{\text{FT}}$ is locally $\frac{1}{2}\|\Delta_{\text{FT}}\|^2 \kappa(\Delta_{\text{FT}}; H_{\text{PT}})$ (`2605.02105.md:83-89`). Reducing Hessian curvature during pretraining — explicitly via SAM ($\rho=0.05$) or implicitly via Edge-of-Stability ($\lambda_{\max}(H) \approx 2/\eta$) using larger peak LR or shorter WSD annealing — flattens the basin.
  - **Key results:**
    - OLMo 20M–150M (4B–192B DCLM tokens, 5 SFT datasets): SAM cuts StarCoder forgetting by **80%** at matched FT loss (+0.1 vs. +0.5 NLL); advantage grows with token budget and model size, holds at matched base loss (ruling out early-stopping confounds), and **stacks with EWC** (`2605.02105.md:157-174`).
    - **Scalable late-stage recipe:** Switching from AdamW to SAM only during the 10% WSD decay phase (or 50B-token mid-training on 4T-pretrained OLMo-2-1B) cuts forgetting by **31%** (MetaMath), **22%** (StackMathQA), **35%** (Tülu-3), and **40%** under 4-bit NF4 quantization (`2605.02105.md:235-263`).
    - **Zero-extra-compute levers:** Higher peak LR (even 10× base-loss-optimal) and shorter WSD decay (5% vs. base-loss-optimal 20%) monotonically improve the learning–forgetting and quantization frontiers (`2605.02105.md:193-203,225`).

## Design implications for publisher-side pretraining

- **Evaluating a gradual-anneal-to-0 domain sweep:** If a publisher trains on full data + estimated future SFT domain and gradually anneals the SFT domain share to 0 alongside standard long LR decay, long LR decay actively *sharpens* the basin and increases downstream forgetting. Replacing long AdamW decay with **short decay or late-stage SAM** is a strictly stronger, general-purpose publisher baseline.
- **Composable with shipped priors:** Because SAM flattens the pretraining basin globally and stacks with EWC (`2605.02105.md:173`), it is the natural *Stage 1* partner to *Stage 2* subspace/capacity constraints ([unused-capacity-priors](unused-capacity-priors.md)).
