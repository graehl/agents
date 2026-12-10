**Source:** *Learning Rate Scaling across LoRA Ranks and Transfer to Full Finetuning* — [PDF](https://arxiv.org/pdf/2602.06204v1) · [arXiv](https://arxiv.org/abs/2602.06204v1)

## 2026-12-10 — opus (medium)

**Purpose:** decide when DoRA is actually better than plain LoRA for fine-tuning, how, and at what tuning cost; here, find how LoRA's optimal learning rate moves with rank, initialization and the scaling multiplier α. That tells us whether a fixed-learning-rate rank sweep, like DoRA's, is a fair comparison.

**Read:** extract/chen2026-lr-scaling/chen2026-lr-scaling.md:1-50 (abstract, intro, related work), :124-306 (μA rules, experiments, conclusion), :981-1178 (implementation, sweep protocol, appendix C), plus the reference entries at :332-418. I skipped the proofs (:420-960).

### Claims and evidence

- **DoRA is not evaluated.** It appears only as reference [53] among "efficiency" variants (:43, :374). All experiments are plain LoRA, in three configurations, plus full fine-tuning.
- **μA scaling rules (SignSGD as a stand-in for Adam, joint limit of width n and rank r → ∞).**
  - Init[A] (A random, B=0) with multiplier \(\alpha=r^{-\gamma}\): optimal \(\eta \propto n^{-1/2} r^{-1/2}\) for constant α; \(n^{-1/2}r^{-1/4}\) for \(\alpha=r^{-1/2}\) (rsLoRA); \(n^{-1/2}\), rank-invariant, for \(\alpha=r^{-1}\) (Table 1, :156-166).
  - Practical reading for constant α: 4× the rank needs half the learning rate (:180).
  - Init[B] (B random, A=0) with α=1: \(\eta \propto n^{-1}\), rank-invariant, and the same scaling as full fine-tuning (:196-212).
- **Mapping to PEFT's `lora_alpha`.** The multiplier is \(\alpha = s/r\) where \(s\) is `lora_alpha`. Constant α=1 means lora_alpha=r; \(\alpha=r^{-1}\) means lora_alpha=1 (:1000-1010).
  - So the common α=2r convention used by DoRA (liu2024-dora :836-844) is the constant-α, Init[A] regime. There the learning rate should fall as \(r^{-1/2}\).
- **Empirical support, all from figures.** Swept on a log2 grid (2× steps) over:
  - Llama-3.2-1B on Tulu-3, Qwen2.5-3B on OpenThoughts, Qwen3-VL-2B, RoBERTa-large on ANLI, ViT-H on ImageNet;
  - RL with verifiable rewards (GRPO) on Llama-3.1-8B GSM8K;
  - Stable Diffusion 1.5 (:234-246, :1103-1119).

  Findings:
  - Under Init[A] with α=1, "as rank increases, the best-performing learning rate monotonically shifts toward smaller values" (:270). The same holds for α=2 and α=4 (:1162).
  - Under \(\alpha=r^{-1}\), optima stay within about 2× across ranks (:276).
  - Under Init[B] with α=1, optima "cluster tightly" and match the full fine-tuning optimum (:278-282).
- **Sensitivity.**
  - Init[A] with α=1: raising the learning rate 2× past the optimum "can substantially degrade training loss or cause divergence" (:270).
  - Init[A] with \(\alpha=r^{-1}\): narrow stable range, "small increases above the optimum cause divergence" (:29).
  - Init[B] with α=1: "more tolerant of larger learning rates" (:278).
  - Init[B]'s optimal learning rate is more than 10× smaller than Init[A]'s with \(\alpha=r^{-1}\) (:29).
- **RL with verifiable rewards.** More learning-rate sensitive than SFT. A suboptimal learning rate increases wall-clock time 2–4× (:288). Full fine-tuning uses more than 2× the GPU memory of LoRA at r=256 (:290).
- **Learning rate vs selection metric.** Training-loss optima are in the main text. Optima selected on validation metrics show "a consistent pattern" (:1160, :1166).

### What it means for DoRA vs LoRA

- **Q1: DoRA's rank-robustness evidence.**
  - Under constant α (DoRA's α=2r), LoRA's optimal learning rate should fall about 2× per 4× in rank.
  - A sweep over r ∈ {4…64} with one learning rate is therefore off-optimum at most ranks for LoRA.
  - So DoRA's Table 15 rank comparison is confounded unless the learning rate was re-tuned per rank, and the DoRA extract reports no per-rank learning rates. This supports lee2026-lr-matters' reading (:1573 there).
- **Q3: DoRA's own learning rate.**
  - The paper says nothing about DoRA's learning-rate scaling.
  - DoRA renormalizes the direction column-wise and learns the magnitude, so it plausibly changes these update-scale rules. The μA analysis does not cover it. Open question.
- **Practical recipe for fair comparisons.**
  - Fix a configuration with rank-invariant learning rate: Init[A] with lora_alpha constant (\(\alpha=r^{-1}\)), or Init[B] with α=1.
  - Tune the learning rate once per method.
  - Then compare across ranks.
- **Q4.** Nothing on machine translation or small data. The diffusion run is the only small dataset (1.1k images, :1030). RL with verifiable rewards uses 500 GSM8K problems with ranks down to r=1 (:1031, :1117).

### What the paper does not show

- No DoRA or other variant: plain LoRA only.
- No downstream-accuracy tables. Results are figures of training loss, NLL, accuracy, FID or reward against log2 learning rate, so I could not extract per-rank optimal learning-rate values.
- The theory is asymptotic and gives only a necessary condition for learning-rate transfer (:306).
- On decoder models, LoRA sits in the MLP layers only (:1016). That differs from the all-linear placement of the lr-matters paper and the QKV+Up+Down placement of DoRA.
- Independent of DoRA. The last author (Hayou) also authored LoRA+ and the LoRA initialization-dynamics paper.

### Leads

- [27] Hayou, Ghosh & Yu, *The Impact of Initialization on LoRA Finetuning Dynamics* (NeurIPS 2024).
- [28] Hayou, Ghosh & Yu 2024, *LoRA+*, arXiv:2402.12354.
- [38] Kalajdzievski 2023, *rsLoRA*, arXiv:2312.03732.
- [59] Milsom, Anson & Aitchison 2025, *Function-space Learning Rates*, arXiv:2502.17405: an empirical rule for learning-rate transfer across LoRA ranks.
- [70] Schulman 2025, *LoRA Without Regret* (Thinking Machines blog): heuristic learning-rate transfer, LoRA learning rate ≈ 10× full fine-tuning.
- [93] Zhang et al. 2025, *The Primacy of Magnitude in Low-Rank Adaptation* (NeurIPS 2025): relevant to DoRA's magnitude component.
