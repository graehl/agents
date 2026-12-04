**Source:** *A Spectral Perspective on Catastrophic Forgetting* — Kallel, Jamoussi, Tölle, Kountouris, & D'Eramo (2026-11-28) · [PDF](https://arxiv.org/pdf/2611.38717) · [arXiv](https://arxiv.org/abs/2611.38717)

## 2026-12-04 — 4-neon

- **Purpose:** Evaluating whether Marchenko–Pastur spectral decomposition provides a sharper mechanistic lens for forgetting-resistant pretraining / shipped subspace priors (primary) and model-lineage persistence under continued training (secondary).
- **Read scope:** Main text §1–§6 (`extract/kallel2026-spectral-forgetting/html/2611.38717.md:1-255`, 100% block/math/table fidelity).

### What "spectral edge" means (§2.2, lines 44–57)

For any hidden-layer weight matrix $W \in \mathbb{R}^{m \times n}$ with compact SVD $W = \sum_{k=1}^p \sigma_k u_k v_k^\top$ ($p = \min(m, n)$):
1. **Marchenko–Pastur (MP) bulk $[\sigma_-, \sigma_+]$:** Random matrix theory predicts that an initialized random matrix with i.i.d. centered entries has all of its singular values confined to a bounded interval $[\sigma_-, \sigma_+]$ (fitted per matrix and checkpoint via Gavish & Donoho's 2014 median-based scale estimator, following Staats et al. 2025).
2. **Upper edge ($\sigma_k > \sigma_+$):** Outlier singular modes pushed *above* the MP upper bound by training — dominant learned input-to-output directions (typically $\le 20\%$ of modes).
3. **Lower edge ($\sigma_k < \sigma_-$):** Outlier singular modes pushed *below* the MP lower bound. Only exists for **rectangular** matrices ($m \neq n$, e.g., Transformer FFN up/down projections or conv layers); for square matrices, $\sigma_- = 0$.
4. **Spectral edge** = upper edge $\cup$ lower edge. Everything inside $[\sigma_-, \sigma_+]$ is the **MP bulk**. When $m \neq n$, the larger dimension also has **null directions** orthogonal to the compact singular basis.

### What the paper claims and shows

Evaluated across four 4-task sequential settings (5 seeds each): an MLP on MimicGen robot manipulation (SGD), ResNet-18 on CIFAR-100 class splits (SGD), GPT-2 trained from scratch on English $\to$ math $\to$ code $\to$ German (AdamW), and pretrained GPT-2 fine-tuned on 4 text-classification tasks measuring held-out WebText loss erosion (§2.1, line 42).

1. **Learning and forgetting both live disproportionately in the spectral edge (§3.1, lines 90–115):**
   - Undoing the edge-involving part of a task's weight displacement $\Delta W - (I - P_U^E)\Delta W(I - P_V^E)$ damages the newly learned task **$>10\times$** more than removing an equal-rank random bulk slice (holds even at matched Frobenius energy in 11/12 stages), and partially restores earlier tasks in 16/18 comparisons.
2. **The upper edge persists and accumulates across tasks (§3.2, lines 117–150):**
   - Upper-edge subspace persistence $\rho$ across task boundaries is **0.77–0.89** (vs. chance $\le 0.20$); **97%** of T1 edge modes remain in the edge after T4 in ResNet-18 and the MLP (**81%** in GPT-2).
   - Lower-edge persistence is smaller (**0.31–0.48**, chance $<0.015$).
3. **Why later tasks overwrite earlier memory (§4.1–§4.2, lines 152–197):**
   - Even *before* any training step on task $T_2$, $T_2$'s inputs project **$6.3\text{–}7.3\times$** more strongly onto the inherited upper edge ($\mathbb{E}[(v_k^\top h)^2]$) than onto the bulk (because shared earlier layers funnel new-task activations along the same principal directions). Both incoming inputs and incoming errors favor the upper edge in **$\ge 90\%$** of hidden matrices across every network, task boundary, and seed.
   - Because $\nabla_W L = \sum \delta h^\top$ has singular-basis entry $(u_k^\top \delta)(v_l^\top h)$, the incoming gradient lands straight in the upper-edge block $\Delta_{EE}$ (`2.2–8.9×` mean gradient energy per entry), concentrating displacement energy there (e.g., in ResNet-18 block 5 conv1, upper-edge blocks contain **11%** of entries but receive **39%** of displacement energy; $\Delta_{EE}$ has $\ge 2\times$ the energy per entry of any other block).
   - **Important nuance:** In GPT-2's rectangular FFN up-projections, incoming inputs *also* project strongly onto the **lower edge** (line 194).
   - Thus later tasks rewrite the *mapping* ($\Delta_{EE}$, both diagonal singular-value shifts and off-diagonal edge-to-edge couplings) inside the *same* persisting subspaces $(U_E, V_E)$.
4. **Weight-only edge protection slows forgetting without past data (§4.3, lines 198–235):**
   - Projecting *both* the gradient and the optimizer's applied update via $\Delta W \leftarrow (I - P_U)\Delta W(I - P_V)$ using only the weight-derived MP edge (no past data):
     - Cuts final forgetting in ResNet-18 from **54% to 28%** of ordinary learning gain (vs. **51%** for rank-matched bulk protection) at **0.5%** new-task loss cost; cuts forgetting by ~1/3 in the MLP and ~1/10 in from-scratch GPT-2 at $<1\%$ new-task cost.
     - On pretrained GPT-2 fine-tuned across 4 classification tasks, cuts held-out WebText loss rise from **0.31 to 0.24 nats/token** (~20% reduction), whereas bulk protection *increases* WebText erosion by ~10% in every seed. Adding the **lower edge** to upper-edge protection further reduces WebText erosion from T2 onward in every seed (line 222).

### Caveats and limitations

- **Frozen non-matrix parameters (§2.2, line 46):** Input layers, tied GPT-2 embeddings/LM-head, all normalization scales, and all biases outside task heads were **held fixed** from T2 onward (and throughout pretrained GPT-2 fine-tuning). Real unconstrained customization (and our ASR/LLM fine-tuning baselines) updates norms, biases, and embeddings, which can create forgetting channels outside the hidden-matrix spectral edge.
- **No comparison to activation-weighted subspaces or SST:** Edge protection is compared only against ordinary training and random bulk protection — not against `chavan2026-subspace-tuning` (SST, fixed top-99% two-sided projection) or activation-covariance GPM/InfLoRA (`saha2021-gpm`, `liang2024-inflora`).
- **Pretrained-LLM scale is small:** Only GPT-2 (124M) on 4 text-classification tasks; sequential classification-task forgetting was *not* reduced by edge protection (only WebText pretraining retention improved, line 222).

### Alternate lenses suggested

1. **For `forgetting-resistant-pretraining` (primary):**
   - *Data-free, per-layer principled rank cutoff for SST:* Replaces SST's uniform fixed cutoff (top 99% of singular values) with each layer's **MP boundaries $(\sigma_-, \sigma_+)$**, and adds a concrete hypothesis that protecting the **lower edge** ($\sigma_k < \sigma_-$) of rectangular FFN matrices specifically matters for pretrained Transformers (because activations align with lower-edge FFN modes).
   - *Pretraining-side mechanism for Void 1 (spectral shaping):* Because forgetting is triggered by incoming activations projecting $6\text{–}7\times$ onto the inherited upper edge $V_E$, publisher-side spectral shaping should not merely compress rank — it should **pack remembered competence into a compact upper edge while keeping non-edge / bulk directions well-conditioned and reachable by downstream activations**, or else a cooperating fine-tuner must project updates out of $(U_E, V_E)$ via Eq. (5).
   - *Diagnostic for why unconstrained FT forgets even with flat minima:* Measuring $\mathbb{E}[(v_k^\top h_{\text{SFT}})^2]$ (edge-vs-bulk input alignment) on the customer proxy gives a cheap pre-release predictor of how hard unconstrained customer SFT will collide with pretrained upper-edge modes.
2. **For `model-lineage-detection-obfuscation` (secondary):**
   - *Explains spectral-magnitude drift under heavy CPT:* Because downstream updates concentrate in $\Delta_{EE}$, raw singular values inside the upper edge shift rapidly under continued training (`Qwen2.5-Coder`, `DeepSeek-R1-Distill`).
   - *MP-edge subspace persistence & MP-rank profile as a lineage lens:* Despite $\Delta_{EE}$ rewriting the mapping *within* the edge, the **upper-edge subspaces $(U_E, V_E)$ persist at 0.77–0.89** (`81–97%` of T1 edge modes remain in the edge after T4). Tracking per-layer **MP-edge rank / support** ($|\{\sigma_k > \sigma_+\}|$, $|\{\sigma_k < \sigma_-\}|$) and **subspace alignment restricted to the MP upper edge** (rather than an arbitrary fixed top-$k=256$ cutoff as in `chen2026-spectral-lineage`) is a natural scale-normalized, data-free lineage probe worth testing on heavy-CPT pairs.
