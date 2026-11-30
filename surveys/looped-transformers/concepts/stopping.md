# Choosing recurrent depth

## banino2021-pondernet

The conditional hazard induces an exit-depth distribution. Marginalizing
the loss over a bounded unroll gives the hazard a differentiable objective.
A geometric prior regularizes the exit distribution. This still requires
computing outputs used by the objective during training. Inference samples
until an exit or the cap. [PonderNet, §§2.2–2.5](https://arxiv.org/pdf/2107.05407)

## zhu2025-ouro

Ouro pretrains looped causal LMs and fits an entropy-regularized exit rule.
Reported Q-exit uses a threshold on cumulative exit mass. The point at
which logits are selected and the number of rounds the serving engine
executes can differ if it still needs later-round KV.
[Ouro, §3.4 and inference appendix](https://arxiv.org/html/2510.25741v1) · [MELT, Appendix E.2](https://arxiv.org/pdf/2605.07721)

## song2026-adaponderlm

AdaPonderLM learns iteration-specific token gates. After a token halts, its
cached KV is reused in later iterations. The paper compares token gating to
fixed pruning under equal FLOPs, providing a direct test of adaptive
allocation within its implementation. [AdaPonderLM](https://arxiv.org/html/2603.01914v2)

## popescu2026-halting

A learned exit distribution may do double duty as a training loss weight
and a serving policy. Popescu et al. vary these roles separately and
compare gates on frozen trajectories. Their controlled tasks show that
uniform or fixed-prior supervision plus post-hoc confidence can be a
strong baseline. The result on pretrained Ouro is budget dependent.
[Adaptive Depth in Looped Transformers](https://arxiv.org/html/2607.20519v1)
