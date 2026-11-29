# Glossary: forgetting-resistant-pretraining

Survey-scoped terms for `surveys/forgetting-resistant-pretraining/`.

- **Applied-update projection (SST):** Projecting the optimizer's *post-preconditioning step* $\Delta W$ (not the raw gradient $g$) onto the complement of a protected singular subspace, $(I-U_kU_k^\top)\Delta W(I-V_kV_k^\top)$, to avoid Adam moment-rescaling leakage (`chavan2026-subspace-tuning`).
- **Catastrophic overtraining:** Extending pretraining with standard AdamW + long LR decay until base loss still improves slightly but post-training forgetting and quantization sensitivity worsen sharply (`watts2026-sharpness-aware-pretraining`).
- **Directional curvature:** $\kappa(u; H) = (u^\top H u) / \|u\|^2$, the quadratic sensitivity of pretraining loss to a downstream perturbation $u = \Delta_{\text{FT}}$.
- **Empirical forgetting law (RL's Razor):** The finding that catastrophic forgetting on prior tasks is tightly predicted by the forward KL divergence from base to fine-tuned policy evaluated on the *new* task, $\mathbb{E}_{x\sim\tau}[D_{\text{KL}}(\pi_0 \parallel \pi)]$ (`shenfeld2025-rls-razor`).
- **Gradient Projection Memory (GPM):** A compact per-layer orthonormal basis $M_l$ extracted via SVD of prior-task layer input activations; projecting future updates into $I - M_l M_l^\top$ enforces zero first-order interference on prior activations without storing data (`saha2021-gpm`).
- **Look-ahead / Template-3 defense:** A publisher-side objective that simulates $1$ to $K$ downstream fine-tuning steps ($\theta' = \text{SimFT}(\theta)$) and optimizes a retention or safeguard loss at $\theta'$ (`tamirisa2025-tar`, `huang2025-booster`).
- **Non-text capacity prior:** A compact, non-redistributable-data-free artifact shipped beside weights $W_0$ — such as a per-layer SVD basis $(U_k, V_k)$, GPM activation basis $M_l$, pre-built LoRA-$B$ matrix, per-layer/per-block LR mask, or background memory-access frequency vector — specifying where downstream updates may write without overwriting pretrained competence.
- **Replay on Demand (RoD):** Online data selection that lets adaptation examples (scored by remaining reducible loss) and replay examples (scored by forgetting $\ell_{\theta_t} - \ell_{\theta_0}$) compete for the same batch budget (`thede2026-replay-on-demand`).
- **Spectral shaping (proposed):** Publisher-side regularization during pretraining/mid-training that concentrates pretrained competence into a smaller principal singular subspace so a larger, cleaner low-energy tail is available for downstream SST/LoRA adaptation.
