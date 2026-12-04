# Frontier: forgetting-resistant pretraining and shipped capacity priors

**Mode:** grounded (built on [survey.md](survey.md), coverage cutoff 2026-12-04).
**Depth:** analysis + ranked capstone candidates (no runs launched).

## Void map

Axes: **Intervention stage** (Pretraining/Mid-training vs. Shipped non-text prior vs. Joint co-design of both) × **What is known about future SFT** (Unknown domain vs. Predicted/proxy SFT domain).

| Intervention / Mechanism | Unknown future SFT domain | Predicted / proxy SFT domain |
|---|---|---|
| **Pretraining flatness (SAM / high peak LR / short WSD decay)** | `filled` (`watts2026-sharpness-aware-pretraining`: 22–80% less forgetting, stacks with EWC) | `untried` (**Void 2**: directional/anisotropic flatness along predicted SFT gradient subspace!) |
| **Publisher look-ahead meta-learning (TAR / Booster / FOMAML)** | `tried-failed` (erodes under continued training: `zloczower2026-few-steps-further`; ties ordinary at 3× compute: `draft:albanian-pilot-v1`) | `tried-failed` (same erosion/tie in `draft:albanian-pilot-v1` matched-proxy arm) |
| **Subspace / unused-capacity constraint at FT time (SST / MP-edge / GPM / InfLoRA)** | `filled` at $\ge$8B (`chavan2026-subspace-tuning` SST) & MP-edge on GPT-2/ResNet (`kallel2026-spectral-forgetting`, norms frozen), `untried` at compact 0.1B–1B ASR/MT with *data-weighted* publisher basis | `untried` (**Void 1**: publisher spectral-shaping + MP-edge/activation-weighted GPM/SST + InfLoRA-$B$ co-design!) |
| **Pretraining rank/sparsity compression to *create* unused capacity** | `untried` (**Void 1** core: deliberate spectral compression during pretraining so a clean tail exists even in 0.6B models) | `untried` (**Void 1 + 3**: reserve explicit low-rank/LoRA or sparse-slot capacity aligned with predicted SFT domain) |
| **Domain-share annealing / KL-support floor before release** | `filled` for standard WSD (`watts2026-sharpness-aware-pretraining`) | `untried` (**Void 4**: keeping a calibrated support floor on predicted SFT domain + short SAM decay vs. annealing share to 0) |
| **Self-labelled public replay + RoD** | `filled` (`thede2026-replay-on-demand` proxy replay; `draft:albanian-pilot-v1` 1h self-labelled audio) | `filled` (strong operational baseline every weight/prior method must beat or stack with) |

---

## Falsification gate

`prior-art-checked:`
- Searched OpenAlex + web (2024–2026) for: `"Subspace Tuning" pretraining spectral compression`, `"GPM" OR "InfLoRA" pretraining "unused capacity" OR "reserved subspace"`, `"Sharpness-Aware Pretraining" directional OR anisotropic`, `"forgetting-resistant pretraining" "future SFT"`, and citers of `watts2026-sharpness-aware-pretraining`, `chavan2026-subspace-tuning`, `liang2024-inflora`, and `lin2025-sparse-memory-ft`.
- Findings:
  - **SST (`chavan2026-subspace-tuning`)** only exploits the *accidentally* small bottom 1% singular tail of an ordinary pretrained model; **Kallel et al. (`kallel2026-spectral-forgetting`, `2611.38717`)** replaces the arbitrary cutoff with per-layer Marchenko–Pastur upper + lower spectral edges (showing incoming inputs project $6.3\text{–}7.3\times$ onto the inherited upper edge and lower-edge FFN protection helps on pretrained GPT-2, though with norms/biases/embeddings frozen). Neither shapes the weight spectrum during pretraining nor uses publisher-side activation covariance on non-redistributable data.
  - **Watts et al. (`2605.02105`)** uses isotropic/batch-SAM during pretraining without using any predicted SFT domain to target directional curvature.
  - **InfLoRA (`liang2024-inflora`)** builds $B_t$ sequentially on ViT vision benchmarks; it has not been paired with publisher-side spectral compression or applied to compact ASR/MT/LLM release bundles with applied-update projection.
  - **DETER (`glarou2026-deter`)** intervenes during pretraining, but for *suppression* (making a domain harder to learn), not for *co-designing unused capacity* for benign adaptation.

---

## Ranked capstone candidates (can we do better than replay or anneal-to-0?)

### 1. Co-designed Spectral Compression + Shipped Remembered-Subspace Prior (Publisher-SST / Data-Weighted InfLoRA)
- **Grid coordinates:** Joint co-design (Pretraining + Shipped non-text prior) × Both unknown & predicted SFT.
- **Mechanism:**
  1. *During late pretraining / mid-training (publisher side):* Add a mild **spectral-concentration / tail-clearing regularizer** (e.g., penalize the bottom $p\%$ singular values or effective rank of attention/FFN matrices, or apply late-stage SAM) so that pretrained competence packs cleanly into the top $r\%$ singular subspace — deliberately creating a clean, high-capacity unused tail even in compact 0.3B–1B models (where SST's natural 1% tail is cramped).
  2. *At release time (zero text shipped):* Compute the **remembered-population activation covariance** $C_{\text{rem}, l} = \mathbb{E}_{x\sim\mathcal{D}_{\text{rem}}}[h_l(x)h_l(x)^\top]$ on the publisher's non-redistributable data, take its top-$k$ orthonormal basis $M_l$ (GPM) — or combine it with each layer's **Marchenko–Pastur upper + lower spectral edge** (`kallel2026-spectral-forgetting`) as a principled per-layer rank cutoff — and ship $M_l$ (or per-layer `(U_k, V_k)` / pre-built frozen LoRA-$B_l$ matrices lying in $\mathcal{N}_{\text{proxy}} \cap \mathcal{M}_{\text{rem}}^\bot$) alongside $W_0$!
  3. *At customer FT time (cooperating fine-tuner):* Apply **applied-update projection** (`chavan2026-subspace-tuning` Eq. 3, avoiding Adam's 69% gradient-projection leakage!) — or train only LoRA-$A_l$ with the shipped frozen $B_l$ (InfLoRA) — optionally with per-layer LR scaling derived from each layer's remembered-vs-proxy activation overlap.
- **Impact:** High — directly solves the compact-model regime (0.6B ASR, E2B MT, taggers) with zero redistributable text, zero inference overhead (merges cleanly into $W$), and theoretically stacks with self-labelled replay.
- **Tractability:** High — zero architectural changes; `scripts/asr_retention.py` already exists; Step 2+3 alone (Data-Weighted SST / InfLoRA on an existing checkpoint) can be tested in <1 GPU-day on `albanian-pilot-v1` before adding Step 1 spectral shaping!
- **Novelty-confidence:** High — SST (Oct 2026) uses weight-only SVD without publisher activation covariance or pretraining spectral shaping; GPM/InfLoRA haven't been combined with applied-update projection or pretraining tail-clearing.

### 2. Late-Stage Directional SAM + Short Decay (Pretraining-Side Flatness Aligned to Predicted SFT)
- **Grid coordinates:** Pretraining/Mid-training × Predicted SFT domain.
- **Mechanism:** Replace the naive "gradual anneal to 0" sweep with **short WSD decay + late-stage SAM** (`watts2026-sharpness-aware-pretraining`), upgraded using the publisher's proxy SFT distribution: instead of isotropic/pretraining-gradient ascent $\epsilon \propto \nabla\mathcal{L}_{\text{PT}}$, take the SAM perturbation step **in the direction of the predicted SFT gradient** $\epsilon = \rho \frac{\nabla\mathcal{L}_{\text{proxy}}}{\|\nabla\mathcal{L}_{\text{proxy}}\|}$ (or a mix of $\nabla\mathcal{L}_{\text{PT}}$ and $\nabla\mathcal{L}_{\text{proxy}}$), and minimize $\mathcal{L}_{\text{PT}}(\theta + \epsilon)$!
  - *Why this beats TAR / FOMAML / Booster:* Notice the exact mathematical difference! TAR/FOMAML backprop through an inner loop (noisy, 3× compute, hurts release loss). Directional SAM directly minimizes **directional curvature $\kappa(\Delta_{\text{SFT}}; H_{\text{PT}})$** in the exact direction the customer will move, using only 2× compute over the final 5–10% of pretraining, and does *not* impede customer learning (unlike Booster/DETER).
- **Impact:** High — pure weight-only release (works even if the recipient runs unconstrained off-the-shelf AdamW SFT!) and directly tests whether knowing the SFT domain beats isotropic SAM.
- **Tractability:** High — 10-line change to late-stage mid-training; directly testable on `albanian-pilot-v1` (5–10% extra publisher compute, not 3× full training).
- **Novelty-confidence:** Medium-high — `watts2026-sharpness-aware-pretraining` explicitly leaves directional/task-aware curvature reduction as future work (`2605.02105.md:91`).

### 3. Publisher-Shipped Per-Layer / Per-Unit Sensitivity & Routing Priors (TF-IDF / Fisher-Ratio LR Map)
- **Grid coordinates:** Shipped non-text prior × Predicted SFT domain.
- **Mechanism:** Generalize `lin2025-sparse-memory-ft`'s TF-IDF memory-slot score to standard Transformers/Conformers (attention heads, FFN neurons, LoRA layers, or MoE experts). Using the publisher's remembered corpus $\mathcal{D}_{\text{rem}}$ and predicted SFT proxy $\mathcal{D}_{\text{proxy}}$, compute a compact per-layer or per-neuron **specificity score** $s_i = \frac{\text{act/grad}_{i}(\mathcal{D}_{\text{proxy}})}{\text{act/grad}_{i}(\mathcal{D}_{\text{rem}}) + \epsilon}$ and ship it as a **per-parameter / per-layer LR multiplier** (or soft freeze mask) for the customer's fine-tuner (e.g., freeze/0.05× LR on high-remembered-activity heads/layers, 1.0× LR on high-proxy-specificity or low-remembered-activity units).
- **Impact:** Medium-high — directly implements the user's "LR per layer or even more specific frozen for the SFT" idea with minimal engineering complexity and zero pretraining changes.
- **Tractability:** Very high — single forward/backward pass over calibration slices before release; trivial to wire into AdamW/SGD parameter groups.
- **Novelty-confidence:** Medium — closely related to SNIP/EWC/layerwise-LR-decay and Sparse Memory FT's TF-IDF, though computing the *ratio* against a predicted SFT proxy at release time is clean and practical.

### 4. KL-Support-Floor Mid-Training + On-Policy / Self-Distilled Customer SFT
- **Grid coordinates:** Pretraining schedule + Post-training × Predicted SFT domain.
- **Mechanism:** Instead of annealing the predicted SFT domain share down to 0% (which increases the downstream $D_{\text{KL}}(\pi_0 \parallel \pi)$ jump under `shenfeld2025-rls-razor`), maintain a **small calibrated support floor** (e.g., 2–5% of late-stage pretraining/mid-training, or temperature-smoothed synthetic proxy exposure) so $\pi_0$ never assigns near-zero probability to the expected SFT domain's tokens/acoustics, and pair the release with an **on-policy / self-distilled or SST-constrained** customer fine-tuner (plus 1 h self-labelled public replay with RoD weighting where available).
- **Impact:** Medium — directly explains when "gradual anneal to 0" helps vs. hurts, and provides the cleanest data-schedule baseline.
- **Tractability:** Very high — simple mixture-schedule ablation.
- **Novelty-confidence:** Medium — synthesizes `shenfeld2025-rls-razor` + `watts2026-sharpness-aware-pretraining` into a concrete pretraining-schedule prescription.

---

## Equivalence note: reserved capacity vs. width expansion, and variable-strength priors

1. **Adding width / parallel branches at customization time vs. reserving capacity during pretraining:**
   - Appending a zero-initialized parallel branch (extra width, max/sum-merged 2nd layer copy, LoRA, or extra MoE experts) is structurally equivalent to reserving a zeroed/orthogonal subspace inside a fixed-width model.
   - **Where reserving capacity wins:** preserves identical deployment tensor shapes and serving latency (no extra runtime FLOPs/memory) and lets the publisher pre-condition input representations feeding the reserved subspace so it does not cold-start.
   - **Where post-hoc expansion wins:** at tight mobile parameter budgets (e.g., 60–300M ASR) where leaving 10–20% of weights idle during pretraining noticeably hurts base accuracy; linear expansions (LoRA/InfLoRA) still merge back into $W_0$ at zero inference cost.
2. **Per-layer / per-subspace LR ("put new capacity here") as a variable-strength prior:**
   - In MAP/Laplace continual learning, a quadratic prior $\frac{1}{2}(\theta-\theta_0)^\top \Lambda (\theta-\theta_0)$ is dual to a preconditioned step size $\eta_i \propto (1+\lambda\Lambda_{ii})^{-1}$ — so per-layer/per-unit/per-subspace LR scaling is indeed a variable-strength prior in parameter space.
   - **Optimizer caveat:** under AdamW, soft gradient-space rescaling leaks back into protected directions via second-moment normalization (69% leakage in `chavan2026-subspace-tuning` §2.2). Enforcing the variable-strength prior on the **applied update** (post-Adam projection/scaling) or using **SGD on sparse slots** (`lin2025-sparse-memory-ft` §5) avoids this leakage.
   - **Function-space dual (RL):** by `shenfeld2025-rls-razor`, on-policy RL acts as an implicit variable-strength prior in *distribution space* ($\min D_{\text{KL}}(\pi_0\parallel\pi)$), which is orthogonal to a parameter-space subspace prior and stacks with it (`chavan2026-subspace-tuning` SST + SDFT).

