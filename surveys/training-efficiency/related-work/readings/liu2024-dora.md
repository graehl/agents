**Source:** *DoRA: Weight-Decomposed Low-Rank Adaptation* — [PDF](https://arxiv.org/pdf/2402.09353v6) · [arXiv](https://arxiv.org/abs/2402.09353v6)

## 2026-12-10 — opus (medium)

**Purpose:** decide when DoRA is actually better than plain LoRA for fine-tuning, how, and at what tuning cost; here, establish what the method's own authors claim and under which hyperparameter protocol.

**Read:** extract/liu2024-dora/html/2402.09353v6.md:1-37 (abstract, intro), :100-118 (method), :169-181 (training-overhead reduction), :183-672 (all experiments, broader impacts, conclusion), :684-745 (references, skimmed), :748-1051 (appendix A.1-A.3, hyperparameter tables), :1102-1265 (A.7 data-size and A.8 rank tables). I skimmed the gradient analysis (:120-167) and skipped the example generations (:1080-1100).

### Claims and evidence

- **Method.** A pretrained weight is split into a per-column magnitude \(m\) (a \(1\times k\) vector) and a direction \(V/\|V\|_c\). LoRA updates the direction, and \(m\) is trained directly. The result merges into the weight, so inference costs nothing extra (:9, :104-116, :674). DoRA has 0.01% more trainable parameters than LoRA (:448).
- **Commonsense reasoning, average over 8 tasks (Table 1, :189-447).** LoRA → DoRA, with DoRA† (half the rank) in brackets:
  - LLaMA-7B: 74.7 → 78.4 (77.5)
  - LLaMA-13B: 80.5 → 81.5 (80.8)
  - LLaMA2-7B: 77.6 → 79.7 (80.5)
  - LLaMA3-8B: 80.8 → 85.2 (85.0)

  The text gives +3.7/+1.0/+2.1/+4.4 (:450). The introduction says "+2.9 on LLaMA2-7B" (:29), which is DoRA†'s gain, not DoRA's.
- **Image/video-text, VL-BART.** Image tasks: LoRA 76.5 vs DoRA 77.4 vs FT 77.3. Video tasks: LoRA 83.5 vs DoRA 85.4 vs FT 87.5 (:464-484).
- **LLaVA-1.5-7B visual instruction tuning.** LoRA 66.9 vs DoRA 67.6 vs FT 66.5 (:494-500, :506).
- **Instruction tuning, scored by GPT-4 on MT-Bench (Table 5, :510-556).** Trained on a 10k cleaned-Alpaca subset: LLaMA-7B LoRA 5.1 vs DoRA 5.5; LLaMA2-7B 5.7 vs 6.0. DVoRA (DoRA's magnitude vector on top of VeRA) is 5.0/6.0, against VeRA's 4.3/5.5.
- **Small data (:574, :1104).** With 1000–10000 Alpaca samples, DoRA stays ahead "across all training sample sizes": +0.3 at 7000 and +0.29 at 1000 MT-Bench points over LoRA on LLaMA2-7B. The values are read from a figure. No table is given.
- **Rank robustness (Table 15, :1118-1260; text :586).** LLaMA-7B commonsense average, LoRA / DoRA:

  | Rank | LoRA | DoRA |
  |---|---|---|
  | 4 | 39.5 | 61.9 |
  | 8 | 40.7 | 77.9 |
  | 16 | 70.9 | 77.5 |
  | 32 | 74.7 | 78.4 |
  | 64 | 65.8 | 72.1 |

  LoRA at r=64 has HellaSwag 17.6 (:1194) and at r=8 has HellaSwag 11.8 (:1158). Those are collapse-level numbers. The paper reads them as "the performance gap widens for ranks below 8" (:586).
- **Tuning granularity.** Train direction and magnitude on QKV but only magnitude elsewhere: 77.5 on LLaMA-7B and 81.3 on 13B with fewer than half of LoRA's parameters, against LoRA's 74.7/80.5 (:588-650).
- **QDoRA.** Third-party Answer.AI results on Orca-Math report QDoRA beating QLoRA by 0.19/0.23 exact match on LLaMA2-7B/LLaMA3-8B (:666). Read from a figure.
- **Text-to-image (SDXL DreamBooth).** Qualitative only, with the same hyperparameters for LoRA and DoRA (:670).
- **Training overhead.** Detaching \(\|V+\Delta V\|_c\) from the gradient graph cuts DoRA's training memory by 24.4% on LLaMA-7B (37.3→28.2 GB) and by 12.4% on VL-BART. Accuracy changes by ≤0.2 (:171-181, :764-807). All experiments use this detached version (:181).

### Hyperparameter protocol (how DoRA and LoRA were set)

- **Commonsense.** LoRA baselines for LLaMA-7B/13B are copied from Hu et al. 2023 (LLM-Adapters). LoRA for LLaMA2/3 was run "using the hyperparameters described in" that paper (:189). DoRA follows "the LoRA configuration, maintaining the same rank while adjusting only the learning rate" (:448). So DoRA got a per-model learning-rate adjustment and LoRA did not. No sweep range is stated for either.
- **DoRA's commonsense settings (Table 8, :815-875).**
  - Learning rate, r=16 / r=32: LLaMA-7B 2e-4 / 1e-4; LLaMA-13B 3e-4 / 2e-4; LLaMA2-7B 2e-4 / 2e-4; LLaMA3-8B 1e-4 / 1e-4.
  - Everything else: α=2r (32 or 64), dropout 0.05, AdamW, linear schedule, batch 16, 100 warmup steps, 3 epochs, targets Q,K,V,Up,Down.
  - The LoRA baseline's learning rate is not stated anywhere in the extract.
- **VL-BART, LLaVA, Alpaca and SDXL.** DoRA reuses LoRA's published setup:
  - VL-BART (:490): DoRA learning rate 1e-3 for image tasks, 3e-4 for video (:900-902).
  - LLaVA (:506): one column shared by DoRA and LoRA, learning rate 2e-4, r=128, α=256 (:923-960).
  - Alpaca: DoRA learning rate 4e-4 at r=64, DVoRA learning rate 4e-3 at r=1024 (:964-1046); "identical training settings as VeRA and LoRA" (:564).
  - SDXL: "kept the same" (:670).
- **Rank sweep.** No per-rank learning rate is reported for either method, for LoRA or DoRA.
- **What DoRA adds or does not add.** No magnitude-specific learning rate, initialization knob or extra hyperparameter: \(m\) is initialized to \(\|W_0\|_c\) (:116) and shares the optimizer settings. The paper says nothing about DoRA preferring a different learning-rate range or being less sensitive to learning rate.

### What it means for DoRA vs LoRA

- **Q1.** The authors claim +1 to +4.4 points on commonsense reasoning, +0.7 to +1.9 on vision-language, and +0.3 to +0.4 on MT-Bench. The LoRA baseline is mostly inherited (copied numbers or recipes), while DoRA's learning rate was adjusted. Where both share one setup (VL-BART, LLaVA, Alpaca), that setup was LoRA's, which if anything favours LoRA. The gains there are smaller: +0.7 to +1.9 points and +0.3 to +0.4 MT-Bench.
- **Rank robustness rests on an untuned LoRA.** The rank-robustness evidence (LoRA 39.5 and 40.7 at r=4 and r=8) looks like LoRA training failure at a fixed recipe, not a capacity limit. lee2026-lr-matters cites this figure as a fixed-learning-rate artifact.
- **Overhead.** Zero at inference. Training memory is higher than LoRA's but not quantified against LoRA: only DoRA with and without the detach trick is reported.
- **Q3.** Same hyperparameter set as LoRA; the reported learning rates sit in the same 1e-4 to 4e-4 range.
- **Q4.**
  - Small data: positive but small MT-Bench gains.
  - Low rank: the large claimed gains are probably baseline failure.
  - Generation: MT-Bench, captioning and DreamBooth are qualitative or small.
  - Machine translation: none.

### What the paper does not show

- There is no learning-rate sweep for LoRA, no shared sweep for both methods, and no seeds or variance; all results are single numbers.
- Written by the method's authors (NVIDIA/HKUST), so this is not an independent comparison.
- There is no wall-clock or memory comparison against LoRA.
- Not tested:
  - machine translation;
  - math or code;
  - models above 13B, except the third-party QDoRA result.
- The α=2r convention ties the effective step size to the learning rate, so a fixed-learning-rate rank sweep confounds rank with step size.

### Leads

- Hu et al. 2023, *LLM-Adapters* (EMNLP 2023): source of the LoRA baselines and recipe.
- Kopiczko et al. 2024, *VeRA* (ICLR 2024).
- Sung et al. 2022, *VL-Adapter* (CVPR 2022).
- Turgutlu et al. 2024, Answer.AI FSDP QDoRA blog post.
