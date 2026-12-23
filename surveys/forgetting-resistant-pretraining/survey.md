# Survey: forgetting-resistant pretraining and future-training-compatible weights

**Mode:** grounded (fetch, then read). Each claim below names its source's
citation key in [related-work/papers.yaml](related-work/papers.yaml); full
texts are under `related-work/extract/<key>/`.

**Coverage cutoff:** 2026-12-04. **Search scope:** OpenAlex citation
snowballing (both `cited_by_count:desc` and `publication_date:desc`) and web
search across arXiv, ICLR, NeurIPS, ICML, and CVPR (2021–2026). **Anchors:**
Tamirisa et al. 2025 (TAR), Huang et al. 2024 (Vaccine), Huang et al. 2025
(Booster), Saha et al. 2021 (GPM), Liang & Li 2024 (InfLoRA), Javed & White
2019 (OML), Shenfeld et al. 2025 (RL's Razor). **Disconfirming pass:**
actively searched for critiques, bypasses, and scaling failures of
alignment-stage tamper-resistance and subspace projection; surfaced Zloczower
et al. 2026 (*A Few Steps Further*), TamperBench (2026), and SST's controlled
comparison against gradient-only projection (Sculpting) and OPLoRA.
Targeted addition on 2026-12-23 only — arXiv:2612.34081 and its released scores.

**Question this survey serves:** When a model publisher has some prediction of
the downstream SFT or RL domain a released checkpoint will face (e.g.,
similar-domain private customer speech or text), how can the publisher prepare
weights — and optionally ship **non-text prior artifacts** (subspace bases,
per-layer/per-parameter freeze masks, curvature or access-frequency priors) —
so downstream adaptation learns efficiently while minimizing catastrophic
forgetting of broad pretrained capabilities, without redistributing
non-redistributable pretraining data? Serves
`draft:research/speech-recognition/future-training-compatible-asr/PROGRAM.md`
and `draft:research/gaps/sketches/public-forgetting-resistant-releases.md`.

**Scope boundary (excluding magic-trigger backdoors):** Backdoor-persistence
papers relying on rare, input-conditional magic trigger phrases (e.g., Hubinger
et al. 2024 *Sleeper Agents*) are intentionally excluded from this map (see
[open-weight-model-censorship/concepts/backdoor-persistence.md](../open-weight-model-censorship/concepts/backdoor-persistence.md)
for that literature). A rare trigger occupies an isolated corner of input space
that benign SFT rarely activates, so its survival dynamics do not transfer to
preserving *broad* pretrained capabilities whose representations overlap with
the downstream domain.

Vocabulary is in [GLOSSARY.md](GLOSSARY.md). Concept pages:
[sharpness-aware-pretraining](concepts/sharpness-aware-pretraining.md),
[unused-capacity-priors](concepts/unused-capacity-priors.md),
[tamper-resistance-and-erosion](concepts/tamper-resistance-and-erosion.md),
[rls-razor-and-replay](concepts/rls-razor-and-replay.md).
The void map and ranked novel directions are in [frontier.md](frontier.md).

## Reading depth

All 16 manifest entries were fetched cleanly via `arxiv-html` (99.7–100%
block fidelity).
- **Read through method, experiments, and limitations:** `watts2026-sharpness-aware-pretraining`,
  `chavan2026-subspace-tuning`, `kallel2026-spectral-forgetting` ([reading](related-work/readings/kallel2026-spectral-forgetting.md)), `zloczower2026-few-steps-further`,
  `shenfeld2025-rls-razor`, `lin2025-sparse-memory-ft`, `liang2024-inflora`,
  `thede2026-replay-on-demand`, [`wu2026-catalyzed`](related-work/readings/wu2026-catalyzed.md).
- **Read through method and core setup/results:** `tamirisa2025-tar`,
  `huang2025-booster`, `glarou2026-deter`, `nguyen2026-plateau-immunization`.
- **Fetched for citation verification and reference checks:** `huang2024-vaccine`,
  `saha2021-gpm`, `lai2026-rft-forgetting`.

## Bottom line

1. **Pure publisher-side look-ahead / tamper-resistance objectives (TAR, Booster, Vaccine) delay forgetting locally but erode under continued training.** Every such defense encodes a finite horizon or perturbation ball; once downstream training steps past it, resistance collapses (`zloczower2026-few-steps-further`). This matches our own Albanian ASR pilot (`albanian-pilot-v1`), where a first-order look-ahead retention objective tied ordinary training at ~3× compute.
2. **Pretraining optimization geometry is a real, scalable publisher-side lever.** Biasing late-stage pretraining toward flat minima — via **annealing-phase SAM** (only 5–10% of pretraining compute), **higher peak LR**, or **shorter WSD LR annealing** — cuts downstream forgetting by 22–80% at matched target loss (`watts2026-sharpness-aware-pretraining`), and **stacks** with downstream continual-learning constraints. Conversely, slowly annealing LR down (as in a naive gradual-anneal-to-0 domain sweep) can *sharpen* the basin and worsen forgetting.
3. **Shipping non-text "unused capacity" priors is the highest-leverage under-explored lever.** Confining **applied optimizer updates** (not raw gradients!) to the non-principal singular subspace (`chavan2026-subspace-tuning`, SST), pre-designing LoRA-$B$ in the activation null space (`liang2024-inflora`, `saha2021-gpm`), or updating only TF-IDF-rare memory slots relative to a shipped background access-count vector (`lin2025-sparse-memory-ft`) achieves near-zero forgetting without shipping a single byte of pretraining text.
4. **Downstream KL shift on the new task governs forgetting.** `shenfeld2025-rls-razor` shows forgetting is tightly predicted by $\mathbb{E}_{x\sim\tau}[D_{\text{KL}}(\pi_0 \parallel \pi)]$ ($R^2 = 0.96$ toy, $0.71$ LLM). If the publisher predicts the downstream domain $\tau$, keeping non-trivial probability mass on $\tau$ (rather than annealing $\tau$'s share to 0 before release) minimizes the downstream KL jump required during SFT or RL.

## Map

| Region | Section | Concept page |
|---|---|---|
| Pretraining flatness, LR & annealing schedules | [Pretraining geometry and annealing schedules](#pretraining-geometry-and-annealing-schedules) | [sharpness-aware-pretraining](concepts/sharpness-aware-pretraining.md) |
| Shipping non-text capacity / subspace / frequency priors | [Shipping unused-capacity priors](#shipping-unused-capacity-priors) | [unused-capacity-priors](concepts/unused-capacity-priors.md) |
| Look-ahead, perturbation & pretraining-stage tamper resistance | [Tamper-resistance and immunization objectives](#tamper-resistance-and-immunization-objectives) | [tamper-resistance-and-erosion](concepts/tamper-resistance-and-erosion.md) |
| Why SFT vs. RL forgets differently; emergent & self-labelled replay | [Post-training dynamics and replay baselines](#post-training-dynamics-and-replay-baselines) | [rls-razor-and-replay](concepts/rls-razor-and-replay.md) |
| Disagreements, failures & baseline confounds | [Contested, negative, and baseline-sensitive findings](#contested-negative-and-baseline-sensitive-findings) | |

---

## Pretraining geometry and annealing schedules

**Mechanism.** Around a converged pretrained checkpoint $\theta_{\text{PT}}$,
forgetting under a downstream update $\Delta_{\text{FT}}$ is locally governed
by directional curvature $\frac{1}{2}\Delta_{\text{FT}}^\top H_{\text{PT}} \Delta_{\text{FT}}$
(`watts2026-sharpness-aware-pretraining`). Standard pretraining recipes tune
peak LR and long cosine/WSD annealing solely for lowest base pretraining loss,
which drives weights into sharp basins ("catastrophic overtraining") that
fracture under SFT or 4-bit quantization.

**Nearest confusable alternative:** early stopping pretraining (leaving the
model under-trained). `watts2026-sharpness-aware-pretraining` rules this out by
comparing at *matched base pretraining loss*: SAM and high-LR/short-anneal
checkpoints still forget substantially less than AdamW at identical base loss.

| Technique | Source | Regime | Effect vs. baseline | Grade |
|---|---|---|---|---|
| Full-run SAM pretraining ($\rho=0.05$) | `watts2026-sharpness-aware-pretraining` | OLMo 20M–150M, 4B–192B DCLM tokens, 5 SFT datasets | Up to **80% less forgetting** on StarCoder at matched FT loss (+0.1 vs. +0.5 NLL); advantage *grows* with token budget and model scale; stacks with EWC | single-source |
| Late-stage / annealing-phase SAM | `watts2026-sharpness-aware-pretraining` | OLMo-2-1B (4T base) + 50B SAM mid-training; MetaMath, StackMathQA, Tülu-3, MusicPile | **31% less forgetting** on MetaMath, **22%** on StackMathQA, **35%** on Tülu-3, **40%** under 4-bit NF4 quantization — at ~1–10% extra pretraining compute | single-source |
| Higher peak LR & shorter WSD decay (5% vs. 20%) | `watts2026-sharpness-aware-pretraining` | OLMo-60M, 192B tokens, WSD schedule | Monotonically better learning–forgetting and 4-bit quantization frontiers at **zero extra compute**, even when base pretraining loss is slightly higher | single-source |

**Direct implication for gradual-annealing-to-0 sweeps:** Training on full data
and gradually annealing the estimated SFT domain share down to 0 faces two
distinct hazards:
1. If paired with standard long LR decay, late-stage annealing *sharpens* the
   basin (`watts2026-sharpness-aware-pretraining`).
2. Driving the predicted SFT domain share to 0 lets $\pi_0$ lose probability
   mass on the expected SFT distribution $\tau$, increasing the downstream
   forward KL shift $\mathbb{E}_{x\sim\tau}[D_{\text{KL}}(\pi_0\parallel\pi)]$
   required when the recipient adapts — which directly increases forgetting
   under RL's Razor (`shenfeld2025-rls-razor`).

## Shipping unused-capacity priors

**Mechanism.** Rather than shipping redistributable pretraining text, the
publisher ships (or lets the recipient derive from $W_0$) a **compact geometric
or statistical specification of where pretrained competence lives vs. where
unused capacity lives**, and constrains the recipient's fine-tuner (LoRA or
full-weight) to update only the unused capacity.

**Nearest confusable alternatives:**
- *Gradient projection before Adam* (e.g., Sculpting): **fails under stateful
  optimizers.** Adam's per-coordinate moment rescaling does not commute with
  subspace projection; `chavan2026-subspace-tuning` shows **69% of the applied
  update leaks back into protected directions** when projecting raw gradients
  instead of applied updates.
- *Plain EWC / L2-SP*: penalizes coordinate distance rather than functional
  subspace; `shenfeld2025-rls-razor` finds Fisher-weighted L2 explains only
  $R^2=0.58$ of forgetting vs. $0.96$ for forward KL, and our Albanian pilot
  found an importance-weighted anchor tied ordinary training on speech.

| Technique | Shipped non-text artifact | Source | Regime | Effect vs. baseline | Grade |
|---|---|---|---|---|---|
| **Subspace Tuning (SST)** — two-sided projection of applied update $\Pi(\Delta W)=(I-U_kU_k^\top)\Delta W(I-V_kV_k^\top)$ | None (derived from $W_0$ SVD) or publisher-supplied $(U_k,V_k)$ | `chavan2026-subspace-tuning` | Qwen3 1.7B–32B, Olmo-3-7B-Think; Science, Finance, Pathology, Medicine, Tool Use; SFT, SDFT, Muon | Protects top **99%** of singular directions; stays within ~1% of base capability at $\ge$8B while matching/beating SFT on target task; 2–4× lower WikiText-2 KL drift; makes 3-stage sequential SFT cumulative | single-source |
| **MP Spectral-Edge Protection** — two-sided projection of gradient + applied update out of Marchenko–Pastur upper & lower edges ($\sigma_k > \sigma_+$, $\sigma_k < \sigma_-$) | None (per-layer MP fit on $W_0$ SVD) | `kallel2026-spectral-forgetting` ([reading](related-work/readings/kallel2026-spectral-forgetting.md)) | MLP (MimicGen), ResNet-18 (CIFAR-100), GPT-2 from scratch & pretrained (WebText + 4 text-cls tasks); norms/biases/embeddings frozen | Cuts ResNet-18 forgetting **54% $\to$ 28%** (0.5% new-task cost) and pretrained GPT-2 WebText loss rise **0.31 $\to$ 0.24 nats/tok** (~20%; bulk protection worsens it by ~10%); lower-edge protection helps in every GPT-2 seed; explains *why* FT overwrites memory (new-task inputs project **6.3–7.3×** onto inherited upper edge) | single-source |
| **GPM / DualGPM** — activation-covariance SVD basis $M_l$ | Per-layer orthonormal basis $M_l$ (MBs, zero text) | `saha2021-gpm` | Vision / CNN / MLP continual learning | Zero first-order interference on prior-task activations without storing data | reproduced (widely built on, e.g., InfLoRA) |
| **InfLoRA** — frozen LoRA-$B_t$ in $\mathcal{N}_t \cap \mathcal{M}_t^\bot$, train only $A_t$ | DualGPM basis $M_t$ (or pre-built $B_t$ for anticipated domain) | `liang2024-inflora` | ViT class-incremental learning (ImageNet-R, CIFAR-100, DomainNet) | Eliminates LoRA cross-task interference with zero replay; merges cleanly into $W_t = W_{t-1}+A_tB_t$ | single-source |
| **Sparse Memory Finetuning** — TF-IDF slot selection against background corpus | Static 1D background access-count vector (MBs, zero text) | `lin2025-sparse-memory-ft` | 1.3B memory-layer LM (1M slots); TriviaQA facts, SimpleQA docs | NaturalQuestions F1 drop cut from **89%** (full FT) and **71%** (LoRA) to **11%** at matched learning; SGD beats AdamW on sparse slots | single-source |

**Design decision it changes:** If the recipient uses a publisher-supplied
fine-tuner (exact setup of `future-training-compatible-asr`), shipping a
non-text **subspace/frequency prior** plus **applied-update projection** (SST
or activation-weighted GPM+SST) is dramatically more durable than trying to
make *unconstrained* recipient SGD forget less by meta-learning alone.

## Tamper-resistance and immunization objectives

**Mechanism.** Safety tamper-resistance asks the mirror-image question: make
pretrained/aligned behavior persist under downstream fine-tuning *without*
controlling the recipient's optimizer. `zloczower2026-few-steps-further`
reduces 15 recent defenses to four templates:
- **T1 (Robust-alignment basin):** min-max flatness around weights or hidden
  states (`huang2024-vaccine`, T-Vaccine, SAM-unlearning, LoX).
- **T2 (Information purging):** push unwanted-domain representations to noise
  (RepNoise) — not applicable to benign retention.
- **T3 (Look-ahead simulated fine-tuning):** simulate $1$ to $K$ downstream
  steps and penalize loss/refusal degradation at $\theta'$ (`tamirisa2025-tar`,
  `huang2025-booster`, `albanian-pilot-v1` retention arm).
- **T4 (Coupling trap / self-destruction):** force downstream updates to
  destroy general utility (SEAM, CTRAP, SDD) — actively harmful for our use
  case.

Two newer 2026 pretraining/geometry variants stand out:
- **DETER (`glarou2026-deter`):** interleaves periodic suppression steps
  (with separate optimizer states!) *during pretraining* rather than post-hoc;
  at 1B scale, increases fine-tuning tokens needed to recover PubMed loss by
  **>20×** over data filtering alone. Relevant here mainly as proof that
  *pretraining-stage* interventions with decoupled optimizer states have far
  more leverage than post-hoc fine-tuning patches.
- **BECON (`nguyen2026-plateau-immunization`):** proves condition number alone
  is insufficient; durability depends jointly on **Hessian condition number
  and local gradient norm (plateau regions)**.

| Technique | Source | Regime | Effect vs. baseline | Grade |
|---|---|---|---|---|
| **TAR** (meta-learning over $K$-step simulated FT + residual-stream L2 retain) | `tamirisa2025-tar` | 8B LLMs, WMDP & HarmBench, up to 500-step FT attacks | Strong resistance across 26 fixed-budget attacks at matched MMLU; **but** sensitive to seed/trainer/schedule (`zloczower2026-few-steps-further` citing Qi et al.) | contested |
| **Booster** (1-step normalized look-ahead loss-drop attenuation) | `huang2025-booster` | Llama2-7B, Gemma2-9B, Qwen2-7B, LoRA $r=32$ | −22.6% harmful score vs. SFT at +2.6% FT acc in fixed 20-epoch LoRA; **but** erodes under 3-epoch higher-LR continued training | contested |
| **First-order look-ahead retention** (publisher-side) | `draft:albanian-pilot-v1` | w2v-BERT 2.0 (606M) Albanian ASR + char-LSTM | Tied ordinary training (−0.03 / +0.05 CER) at ~3× compute; raised first-step gradient compatibility but started worse by the same margin | single-source (internal) |

## Post-training dynamics and replay baselines

**Mechanism.** Even without publisher-side weight engineering, *how* the
recipient adapts determines most of the forgetting budget:
- **RL's Razor (`shenfeld2025-rls-razor`):** Across LLMs (Qwen2.5-3B-Instruct
  on Math, Science, Tool Use) and robotics (OpenVLA-7B), online RL (GRPO,
  1–0 Reinforce) forgets far less than SFT or offline SimPO at matched target
  accuracy — even *without* an explicit KL penalty. The governing law is
  forward KL shift on the new task: $\mathbb{E}_{x\sim\tau}[D_{\text{KL}}(\pi_0\parallel\pi)]$
  ($R^2=0.96$ ParityMNIST, $R^2=0.71$ LLM). An "oracle KL-minimal SFT"
  distribution beats even RL.
- **Reinforcement Fine-Tuning (`lai2026-rft-forgetting`):** independently
  confirms RFT mitigates forgetting in continual post-training (disputed
  mechanism: attributes gain to negative examples, which `shenfeld2025-rls-razor`
  §5.1 falsifies by showing 1–0 Reinforce without negatives matches GRPO while
  offline SimPO with negatives matches SFT).
- **Replay on Demand (`thede2026-replay-on-demand`):** dynamically selects
  adaptation vs. replay examples by source-specific reducible loss ($\ell_{\theta_t}-\ell_{\theta_0}$
  for replay). Reduces validation-loss forgetting by **43–60%** at matched
  adaptation on 4B–35B models, and works even with **proxy replay** when
  original pretraining data is unavailable.
- **Self-labelled public replay (`draft:albanian-pilot-v1`):** 1 hour of
  public broadcast audio labelled by the released checkpoint itself preserved
  **100%** of Common Voice read-speech accuracy (3.33 vs. 4.89 ER2 ordinary)
  at 1.2× customer compute, with zero publisher training data shipped.

### Learn the update on a disposable copy

[Catalyzed finetuning](concepts/rls-razor-and-replay.md#wu2026-catalyzed)
(`single-source`) gives recipients with only post-trained weights another
use for public text. Train a copy on 300M general tokens, run task SFT
there and transfer only the SFT delta. For Qwen3-4B-Thinking-2507 the best
IMO-ProofBench mean grade at or above starting AIME 2025 accuracy rose
from about 26% with replay and merging to 31.83%. Grafting from the
released base missed the AIME floor throughout. Try this when learning
from fixed demonstrations may itself require post-trained skills. Budget
for tuning the donor and merge scale. The paper measures retention on
one math exam after one adaptation.

## Contested, negative, and baseline-sensitive findings

### Contested results
- **Why RL forgets less than SFT:** `lai2026-rft-forgetting` credits negative
  gradients; `shenfeld2025-rls-razor` §5.1 directly refutes this via a 2×2
  ablation (on-policy 1–0 Reinforce without negatives beats offline SimPO with
  negatives) and attributes the gain to on-policy sampling inducing KL-minimal
  updates.
- **Are alignment-stage look-ahead defenses (TAR, Booster, Vaccine) durable?**
  Original papers report strong resistance at fixed fine-tuning budgets;
  `zloczower2026-few-steps-further` (72 trajectories, 4 models, 3 epochs × 3 LRs)
  and Qi et al. show resistance erodes monotonically once training extends
  beyond the simulated horizon or learning rate increases.
- **Does RL produce sparse weight updates?** Mukherjee et al. 2025 argued RL
  updates are sparse while SFT is dense; `shenfeld2025-rls-razor` §6 shows the
  apparent sparsity was a **bfloat16 underflow artifact** that vanishes in
  float32 with identical retention.

### Negative and quiet results
- **Gradient-only subspace projection fails under Adam:** `chavan2026-subspace-tuning`
  §2.2 shows projecting raw gradients before Adam leaks 69% of the applied
  update into protected singular directions (and re-projecting cumulative weight
  deltas hurts NLL by +3.28 vs. +0.13 for applied-update projection).
- **Reverse-KL penalty during SFT fails to match SST:** `chavan2026-subspace-tuning`
  §3.3 / App. B.10 reports that weak reverse-KL fails to stop forgetting while
  strong reverse-KL kills target learning.
- **First-order publisher look-ahead retention tied ordinary training in ASR/LM:**
  `draft:albanian-pilot-v1` found ~3× compute bought higher first-step gradient
  compatibility but worse release accuracy, netting zero gain at matched target
  accuracy.
- **Unrelated-domain self-labelled replay fails:** In `draft:albanian-pilot-v1`,
  self-labelling noisy YouTube clips failed to protect read speech, and
  self-labelling customer audio blocked customer learning; replay audio must be
  speech the release already handles well.

### Baseline sensitivity
- **Matched target accuracy is mandatory:** A checkpoint that learns more slowly
  looks like it forgets less at fixed step count (`watts2026-sharpness-aware-pretraining`,
  `draft:albanian-pilot-v1`). All claims must be read on the
  learning–forgetting Pareto frontier.
- **Scale flips subspace-tuning viability:** `chavan2026-subspace-tuning` Fig. 2
  shows SST's forgetting shrinks with model size (near zero at $\ge$8B, larger
  at 1.7B) because over-parameterization widens the usable bottom singular tail.
  At compact ASR/MT scales (0.1B–1B), the natural 1% tail may be too tight
  without **publisher-side spectral shaping** during pretraining (see
  [frontier.md](frontier.md)).
- **Optimizer choice interacts with sparsity:** `lin2025-sparse-memory-ft` §5
  found SGD beat AdamW for sparse memory updates, while AdamW was required for
  dense/LoRA baselines.

### Disconfirming pass record
- Checked: `zloczower2026-few-steps-further` (erodes TAR/Vaccine/Booster over 3
  epochs), TamperBench (KDD 2026, HP sweeps break alignment defenses),
  `chavan2026-subspace-tuning` §2.2 & §4.1 (refutes gradient-only projection
  and low-$k$ OPLoRA), `shenfeld2025-rls-razor` §6 (refutes weight-norm,
  Fisher-L2, activation-L2, and bf16-sparsity hypotheses), and internal
  `albanian-pilot-v1` (negative result on first-order look-ahead retention).
